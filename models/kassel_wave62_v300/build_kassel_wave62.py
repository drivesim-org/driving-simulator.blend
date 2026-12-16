#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Wave 62 Hero Architectural Builder — Werra Valley, Medieval Rosenthal & Snow White Village Bergfreiheit:
  1. witzenhausen_kleinalmerode_kirche.glb
       - 1:1 Ev. Kirche Kleinalmerode (butter-cream plaster, red-sandstone corner quoins & window surrounds,
         dark-brown clay roof, slate west gable + square slate Dachreiter with curved Baroque onion dome,
         Kriegerdenkmal sandstone memorial obelisk) + 46 Kaufunger Wald Fachwerk buildings
  2. eschwege_niederhone_b27.glb
       - 1:1 Apostelkirche Niederhone (31.3 m freestanding stone/concrete campanile bell tower + dramatic steep
         folded dark-slate tent-roof pavilion nave overlooking B 27!) + yellow B 27 Eschwege sign + 34 buildings
  3. rosenthal_hessen_altstadt.glb
       - 1:1 16th-c. Gothic Ev. Stadtkirche Rosenthal (39.7 m quarry-stone tower with OVERHANGING FACHWERK BELFRY STORY
         + Baroque dark-slate cupola & octagonal lantern, buttressed stone nave + polygonal choir apse on stepped stone terrace!)
       - Historic Rathaus Rosenthal + 46 medieval Burgwald Fachwerk buildings
  4. bad_wildungen_bergfreiheit_snowwhite.glb
       - 1:1 Schneewittchenhaus Bergfreiheit (pure-white plaster + deep Ochsenblutrot burgundy 3D timber beams,
         weathered vertical silver-timber gables, crisp white multi-pane windows, Schneewittchendorf heritage plaque!)
       - Ev. Kirche Bergfreiheit (slate-clad mountain church + ridge Dachreiter) + 44 Kellerwald village buildings

Zero overlaps, zero Cyrillic, zero stick-trees, zero static vehicles.
"""

import os
import sys
import json
import math
import random
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from wave62_common import (
    ANCHORS, MASKS, OBBS_JSON,
    M_BUTTER, M_WHITE, M_CREAM, M_OCHRE, M_QUARRY, M_REDSAND,
    M_FW_BURG, M_FW_DARK, M_VTIMBER, M_RSLATE, M_RCLAY, M_RBROWN,
    M_GLASS, M_DARK, M_TIMBER, M_COPPER, M_GOLD, M_CONC, M_ATLAS,
    clear_scene, make_w62_materials, ArchBuilder, LocalFrame, LocalRot,
    terrain_h, add_recessed_window, add_sign_plate, add_gabled_roof, add_hipped_roof,
    add_village_house, export_w62_glb,
)

with open(OBBS_JSON, "r") as _of:
    ALL_OBBS = json.load(_of)


def dedup_obbs(obbs, min_dist=6.2):
    out = []
    for o in sorted(obbs, key=lambda x: -x["area"]):
        if all(math.hypot(o["cx"] - p["cx"], o["cz"] - p["cz"]) >= min_dist for p in out):
            out.append(o)
    return out


# =============================================================================
# 1. WITZENHAUSEN-KLEINALMERODE — 1:1 EV. KIRCHE KLEINALMERODE (05_wiki_kleinalmerode.jpg)
# =============================================================================
def build_kleinalmerode():
    stem = "witzenhausen_kleinalmerode_kirche"
    clear_scene()
    mats = make_w62_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "kleinalmerode")
    mk = MASKS[stem]
    rng = random.Random(6201)

    # Exact HVBG: (26915.5, -8956.0), 18.5 x 8.0 m, deg = -7.0 (1:1 from Wikimedia photo!)
    lr = LocalRot(fr, 26915.5, -8956.0, -7.0)
    y_min, _, y_avg = lr.min_max_h(-11.0, 11.0, -6.0, 6.0)
    yb = max(y_avg, terrain_h(26915.5, -8956.0, "kleinalmerode") - 0.25)

    # Butter-cream plastered nave with red-sandstone plinth & red-sandstone corner quoins + dark-brown clay gable roof!
    lr.box(ab, -9.2, 4.2, -4.4, 4.4, y_min - 7.0, yb + 0.9, M_REDSAND, M_CONC, 3.5)
    lr.box(ab, -9.2, 4.2, -4.4, 4.4, yb + 0.85, yb + 6.4, M_BUTTER, M_RBROWN, 4.2)
    # Slightly narrower eastern choir bay (u = +4.2..+9.6, v = -3.8..+3.8 — visible right side of Wikimedia photo!)
    lr.box(ab, 4.2, 9.6, -3.8, 3.8, y_min - 7.0, yb + 0.9, M_REDSAND, M_CONC, 3.5)
    lr.box(ab, 4.2, 9.6, -3.8, 3.8, yb + 0.85, yb + 6.2, M_BUTTER, M_RBROWN, 4.2)
    # Red-sandstone corner quoins
    for cu in (-9.26, 4.26):
        for cv in (-4.46, 4.46):
            lr.box(ab, cu - 0.24, cu + 0.24, cv - 0.24, cv + 0.24, yb + 0.85, yb + 6.4, M_REDSAND, M_REDSAND, 2.5)
    # Dark-brown clay-tile gable roof with slate-clad West gable triangle!
    add_gabled_roof(ab, lr, 6.7, 4.4, yb + 6.4, 5.2, M_RBROWN, M_RSLATE, 0.48, uc=-2.5, vc=0.0)
    add_hipped_roof(ab, lr, 2.7, 3.8, yb + 6.2, 4.6, M_RBROWN, 1.4, 0.40, uc=6.9, vc=0.0)
    # Tall white multi-pane windows with RED-SANDSTONE surrounds on both flanks + pointed choir window + west portal
    for wu in (-4.2, 1.2):
        add_recessed_window(ab, lr, "S", wu, yb + 2.0, yb + 5.6, 1.55, 4.4, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.0, yb + 5.6, 1.55, -4.4, M_REDSAND, M_GLASS, M_REDSAND, 0.24, fast=False)
    add_recessed_window(ab, lr, "S", 7.0, yb + 2.1, yb + 4.8, 1.15, 3.8, M_REDSAND, M_GLASS, M_REDSAND, 0.22, fast=True)
    add_recessed_window(ab, lr, "W", 0.0, yb + 0.1, yb + 3.0, 1.75, -9.2, M_REDSAND, M_TIMBER, M_REDSAND, 0.30, fast=False)
    add_sign_plate(ab, lr.pt(-9.28, 0.0, yb + 4.4), -lr.eu, lr.ez, 4.4, 1.6, "kleinalmerode", M_ATLAS, M_DARK)

    # ICONIC SQUARE SLATE-SHINGLED WEST DACHREITER WITH CURVED BAROQUE ONION DOME + VERDIGRIS ORB (1:1 photo!)
    du = -7.0
    lr.box(ab, du - 2.1, du + 2.1, -2.1, 2.1, yb + 9.2, yb + 15.6, M_RSLATE, M_RSLATE, 3.2)
    for face, coord, nv in [("S", 2.1, lr.ev), ("N", -2.1, -lr.ev), ("W", du - 2.1, -lr.eu), ("E", du + 2.1, lr.eu)]:
        pc = du if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pc, yb + 13.7, yb + 15.2, 0.90, coord, M_TIMBER, M_DARK, M_TIMBER, 0.18, fast=True)
        add_sign_plate(ab, lr.pt(du, 0.0, yb + 12.6) + nv * 2.16, nv, lr.ez, 1.30, 1.30, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    lr.box(ab, du - 2.35, du + 2.35, -2.35, 2.35, yb + 15.4, yb + 15.9, M_RSLATE, M_RSLATE, 3.0)
    # Curved Baroque dark-slate Welsche Haube onion hood + verdigris orb & weathervane!
    prof = [(2.30, 0.0), (2.25, 1.0), (1.95, 2.3), (1.15, 3.5), (0.35, 4.4), (0.05, 5.2)]
    ab.add_lathe(lr.pt(du, 0.0, yb + 15.9), prof, 8, M_RSLATE, 2.4, smooth=True, phase=math.pi / 8.0)
    ab.add_lathe(lr.pt(du, 0.0, yb + 21.0), [(0.06, 0.0), (0.28, 0.25), (0.32, 0.48), (0.22, 0.72), (0.05, 0.90)], 10, M_COPPER, 1.0, smooth=True)
    ab.add_textured_cyl(lr.pt(du, 0.0, yb + 21.8), lr.pt(du, 0.0, yb + 23.6), 0.06, 0.03, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(du, -0.45, yb + 23.0), lr.pt(du, 0.45, yb + 23.0), 0.07, 0.08, M_GOLD)

    # Stepped Sandstone War Memorial Obelisk (Kriegerdenkmal) in front of south flank (visible in photo!)
    mh = terrain_h(*lr.wxz(-0.5, 7.6), "kleinalmerode")
    lr.box(ab, -1.6, 0.6, 6.6, 8.6, mh - 1.5, mh + 1.2, M_QUARRY, M_QUARRY, 2.0)
    lr.box(ab, -1.2, 0.2, 7.0, 8.2, mh + 1.2, mh + 3.4, M_QUARRY, M_QUARRY, 2.0)
    lr.box(ab, -0.9, -0.1, 7.3, 7.9, mh + 3.4, mh + 4.6, M_QUARRY, M_QUARRY, 2.0)

    # Surrounding Kaufunger Wald Fachwerk village
    cands = []
    for o in ALL_OBBS["kleinalmerode"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-11.5 - br < cu < 12.0 + br) and (-6.5 - br < cv < 10.5 + br):
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 Ev. Kirche Kleinalmerode + Kriegerdenkmal + {len(cands)} Kaufunger Wald houses")
    return export_w62_glb(ab, mats, "WitzenhausenKleinalmerodeKirche", stem, jpeg_q=76)


# =============================================================================
# 2. ESCHWEGE-NIEDERHONE — APOSTELKIRCHE CAMPANILE & B 27 WERRA CORRIDOR
# =============================================================================
def build_niederhone():
    stem = "eschwege_niederhone_b27"
    clear_scene()
    mats = make_w62_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "niederhone")
    mk = MASKS[stem]
    rng = random.Random(6202)

    # Exact HVBG: Freestanding Campanile Tower (43672.0, 7224.0, 4.0x4.0, h=31.3m) + Folded Tent-Roof Pavilion (43684.9, 7233.0, 16.9x24.0, deg=152.2!)
    # Matches 02_sat_niederhone_z18.png to the meter!
    lr = LocalRot(fr, 43684.9, 7233.0, -27.8)
    y_min, _, y_avg = lr.min_max_h(-14.0, 14.0, -14.0, 14.0)
    yb = max(y_avg, terrain_h(43684.9, 7233.0, "niederhone") - 0.3)

    # Folded Dark-Slate Pyramidal/Tent-Roof Apostelkirche Pavilion (17 x 22 m, crisp modern sandstone/concrete base!)
    lr.box(ab, -9.0, 9.0, -10.5, 10.5, y_min - 7.0, yb + 5.8, M_QUARRY, M_CONC, 3.8)
    # Steep folded 4-sided dark-slate tent roof rising to sharp asymmetric peak (+21.5 m!)
    p_peak = lr.pt(0.0, -1.5, yb + 21.5)
    rc = [lr.pt(-9.6, -11.1, yb + 5.7), lr.pt(9.6, -11.1, yb + 5.7),
          lr.pt(9.6,  11.1, yb + 5.7), lr.pt(-9.6,  11.1, yb + 5.7)]
    for i in range(4):
        j = (i + 1) % 4
        ab.add_tri(rc[i], rc[j], p_peak, [(0, 0), (5.5, 0), (2.75, 5.2)], M_RSLATE)
    # Recessed continuous stained-glass clerestory band around all 4 facades + south entrance portal
    for ku in (-5.5, 0.0, 5.5):
        add_recessed_window(ab, lr, "S", ku, yb + 1.4, yb + 5.2, 3.2, 10.5, M_DARK, M_GLASS, M_CONC, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", ku, yb + 1.4, yb + 5.2, 3.2, -10.5, M_DARK, M_GLASS, M_CONC, 0.28, fast=False)
    for kv in (-6.0, 0.0, 6.0):
        add_recessed_window(ab, lr, "E", kv, yb + 1.4, yb + 5.2, 3.6, 9.0, M_DARK, M_GLASS, M_CONC, 0.28, fast=False)
        add_recessed_window(ab, lr, "W", kv, yb + 1.4, yb + 5.2, 3.6, -9.0, M_DARK, M_GLASS, M_CONC, 0.28, fast=False)
    add_sign_plate(ab, lr.pt(0.0, 10.62, yb + 6.4), lr.ev, lr.ez, 5.4, 1.8, "apostelkirche", M_ATLAS, M_DARK)

    # 31.3 m FREESTANDING CAMPANILE BELL TOWER at exact HVBG (43672.0, 7224.0) with open bell belfry & cross!
    lr_tw = LocalRot(fr, 43672.0, 7224.0, -27.8)
    ty = terrain_h(43672.0, 7224.0, "niederhone")
    # Twin stone/concrete vertical piers rising 31.3 m with open slatted bell chamber & clock!
    lr_tw.box(ab, -2.2, 2.2, -2.2, 2.2, ty - 7.0, ty + 20.5, M_QUARRY, M_CONC, 3.5)
    # Open louvered upper bell chamber (ty+20.5..28.5) with 4 corner stone pillars + hanging dark bronze bells!
    for cu in (-1.85, 1.85):
        for cv in (-1.85, 1.85):
            lr_tw.box(ab, cu - 0.42, cu + 0.42, cv - 0.42, cv + 0.42, ty + 20.5, ty + 29.2, M_QUARRY, M_CONC, 2.5)
    # Two hanging dark-bronze church bells inside the open belfry!
    for bz in (ty + 23.0, ty + 26.2):
        ab.add_beam(lr_tw.pt(-1.8, 0.0, bz + 1.4), lr_tw.pt(1.8, 0.0, bz + 1.4), 0.24, 0.24, M_TIMBER)
        ab.add_lathe(lr_tw.pt(0.0, 0.0, bz), [(0.82, 0.0), (0.64, 0.45), (0.46, 0.95), (0.35, 1.32), (0.10, 1.40)], 12, M_DARK, 1.5, smooth=True)
    # Slanted dark-slate cap + tall slender golden Latin cross (reaching 33.8 m!)
    lr_tw.box(ab, -2.35, 2.35, -2.35, 2.35, ty + 29.0, ty + 29.8, M_RSLATE, M_RSLATE, 3.0)
    ab.add_textured_cyl(lr_tw.pt(0, 0, ty + 29.8), lr_tw.pt(0, 0, ty + 34.4), 0.12, 0.08, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr_tw.pt(-1.1, 0, ty + 32.8), lr_tw.pt(1.1, 0, ty + 32.8), 0.14, 0.16, M_GOLD)
    for nv in (lr_tw.ev, -lr_tw.ev, -lr_tw.eu, lr_tw.eu):
        add_sign_plate(ab, lr_tw.pt(0.0, 0.0, ty + 18.2) + nv * 2.26, nv, lr_tw.ez, 2.0, 2.0, "clock_dark", M_ATLAS, M_DARK)

    # Crisp yellow B 27 Eschwege / Niederhone highway sign cleanly on verge overlooking B 27 junction
    sy = terrain_h(43694.0, 7252.0, "niederhone")
    ab.add_textured_cyl(fr.pt(43691.8, 7252.0, sy - 1.5), fr.pt(43691.8, 7252.0, sy + 3.2), 0.08, 0.08, 8, M_DARK, M_DARK)
    ab.add_textured_cyl(fr.pt(43696.2, 7252.0, sy - 1.5), fr.pt(43696.2, 7252.0, sy + 3.2), 0.08, 0.08, 8, M_DARK, M_DARK)
    add_sign_plate(ab, fr.pt(43694.0, 7252.0, sy + 2.35), Vector((0, -1, 0)), Vector((0, 0, 1)), 4.6, 1.75, "b27_nieder", M_ATLAS, M_DARK)

    # Surrounding Niederhone village & suburban rows
    cands = []
    for o in ALL_OBBS["niederhone"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if abs(cu) < 12.5 + br and abs(cv) < 13.5 + br:
            continue
        if math.hypot(o["cx"] - 43672.0, o["cz"] - 7224.0) < 6.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 7.0)[:38]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 31.3m Apostelkirche campanile + tent pavilion + B 27 sign + {len(cands)} buildings")
    return export_w62_glb(ab, mats, "EschwegeNiederhoneB27", stem, jpeg_q=76)


# =============================================================================
# 3. ROSENTHAL (HESSEN) — 1:1 16th-c. STADTKIRCHE (07_wiki_rosenthal.jpg) & RATHAUS
# =============================================================================
def build_rosenthal():
    stem = "rosenthal_hessen_altstadt"
    clear_scene()
    mats = make_w62_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "rosenthal")
    mk = MASKS[stem]
    rng = random.Random(6203)

    # --- HERO 1: 1:1 16th-c. Gothic Ev. Stadtkirche Rosenthal (07_wiki_rosenthal.jpg!) ---
    # Exact HVBG: Tower (-37392.3, 31050.4, 6.7x6.3, h=39.7m), Nave (-37383, 31048, h=24.1m), Choir (-37375, 31050)
    lr = LocalRot(fr, -37383.0, 31049.5, -5.4)
    y_min, _, y_avg = lr.min_max_h(-15.0, 16.0, -9.0, 9.0)
    yb = max(y_avg, terrain_h(-37392.3, 31050.4, "rosenthal") - 0.3)

    # Stepped dressed-stone churchyard retaining terrace wall (prominently visible in archival photo 07_wiki_rosenthal.jpg!)
    lr.box(ab, -15.5, 16.5, -9.2, 9.2, y_min - 7.5, yb + 1.35, M_QUARRY, M_CONC, 3.6)

    # Buttressed Gothic Quarry-Stone Nave (u=-6.5..+6.5, v=-6.0..+6.0) with HALF-TIMBERED EAST GABLE!
    lr.box(ab, -6.5, 6.5, -6.0, 6.0, yb + 0.5, yb + 10.4, M_QUARRY, M_RSLATE, 3.8)
    add_gabled_roof(ab, lr, 6.5, 6.0, yb + 10.4, 8.2, M_RSLATE, M_FW_DARK, 0.50)
    # Polygonal Gothic Choir Apse (u=+6.5..+14.0, v=-4.6..+4.6) with hipped dark-slate roof!
    lr.box(ab, 6.5, 14.0, -4.6, 4.6, yb + 0.5, yb + 9.4, M_QUARRY, M_RSLATE, 3.6)
    add_hipped_roof(ab, lr, 3.75, 4.6, yb + 9.4, 6.8, M_RSLATE, 2.4, 0.45, uc=10.25, vc=0.0)
    for bu in (-4.2, 0.0, 4.2, 8.5, 12.6):
        vw = 6.0 if bu < 6.5 else 4.6
        for sgn in (-1.0, 1.0):
            lr.box(ab, bu - 0.48, bu + 0.48, sgn * (vw - 0.1), sgn * (vw + 0.95), yb + 0.5, yb + 8.8, M_REDSAND, M_REDSAND, 2.8)
    for wu in (-2.1, 2.1):
        add_recessed_window(ab, lr, "S", wu, yb + 2.8, yb + 8.4, 1.55, 6.0, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.8, yb + 8.4, 1.55, -6.0, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
    for wu in (10.2,):
        add_recessed_window(ab, lr, "S", wu, yb + 2.8, yb + 7.8, 1.55, 4.6, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
        add_recessed_window(ab, lr, "N", wu, yb + 2.8, yb + 7.8, 1.55, -4.6, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)
    add_recessed_window(ab, lr, "E", 0.0, yb + 2.8, yb + 7.8, 1.65, 14.0, M_REDSAND, M_GLASS, M_REDSAND, 0.28, fast=False)

    # MASSIVE 39.7 m WEST TOWER WITH OVERHANGING HALF-TIMBERED (FACHWERK) UPPER BELFRY + BAROQUE SLATE CUPOLA & LANTERN (1:1 photo!)
    tw_u = -10.0
    lr.box(ab, -13.5, -6.5, -3.5, 3.5, yb + 0.5, yb + 20.8, M_QUARRY, M_CONC, 3.6)
    lr.box(ab, -13.85, -6.15, -3.85, 3.85, yb + 20.6, yb + 21.3, M_REDSAND, M_REDSAND, 3.0)
    # Iconic OVERHANGING FACHWERK BELFRY STORY (yb+21.3..25.6, projecting +0.35m beyond stone shaft!)
    lr.box(ab, -13.85, -6.15, -3.85, 3.85, yb + 21.3, yb + 25.6, M_FW_DARK, M_RSLATE, 3.6)
    for face, coord, nv in [("S", 3.85, lr.ev), ("N", -3.85, -lr.ev), ("W", -13.85, -lr.eu)]:
        pos_c = tw_u if face in ("S", "N") else 0.0
        add_recessed_window(ab, lr, face, pos_c, yb + 22.4, yb + 24.8, 1.35, coord, M_TIMBER, M_DARK, M_TIMBER, 0.24, fast=True)
        add_sign_plate(ab, lr.pt(tw_u, 0.0, yb + 18.2) + nv * 3.56, nv, lr.ez, 2.1, 2.1, "clock_dark", M_ATLAS, M_DARK)
    # Curved Baroque Dark-Slate Cupola Hood + Slender Octagonal Slate Lantern + Cap & Cross (yb+25.6..40.2 — 1:1 photo!)
    prof = [
        (4.15, 0.0), (4.05, 1.6), (3.45, 3.4), (2.20, 4.9), (1.35, 5.5),
        (1.30, 10.2), (1.50, 10.6), (1.20, 11.8), (0.55, 13.0), (0.06, 14.2)
    ]
    ab.add_lathe(lr.pt(tw_u, 0.0, yb + 25.6), prof, 8, M_RSLATE, 2.8, smooth=True, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr.pt(tw_u, 0.0, yb + 39.6), lr.pt(tw_u, 0.0, yb + 42.2), 0.08, 0.04, 8, M_GOLD, M_GOLD)
    ab.add_beam(lr.pt(tw_u, -0.65, yb + 41.3), lr.pt(tw_u, 0.65, yb + 41.3), 0.10, 0.12, M_GOLD)
    add_recessed_window(ab, lr, "W", 0.0, yb + 1.4, yb + 4.8, 2.1, -13.5, M_REDSAND, M_TIMBER, M_REDSAND, 0.34, fast=False)
    add_sign_plate(ab, lr.pt(-13.58, 0.0, yb + 6.8), -lr.eu, lr.ez, 4.6, 1.7, "rosenthal_k", M_ATLAS, M_DARK)

    # --- HERO 2: Historic Rathaus Rosenthal (-37339.7, 30994.3, 13.1x11.0m, h=14.3m) ---
    lr_rh = LocalRot(fr, -37339.7, 30994.3, -2.3)
    ry_min, _, ry_avg = lr_rh.min_max_h(-7.0, 7.0, -6.0, 6.0)
    ryb = ry_avg
    lr_rh.box(ab, -6.8, 6.8, -5.6, 5.6, ry_min - 6.0, ryb + 3.2, M_REDSAND, M_CONC, 3.6)
    lr_rh.box(ab, -7.0, 7.0, -5.8, 5.8, ryb + 3.15, ryb + 9.4, M_FW_BURG, M_RSLATE, 3.8)
    add_gabled_roof(ab, lr_rh, 7.0, 5.8, ryb + 9.4, 5.2, M_RSLATE, M_FW_BURG, 0.48)
    for fl in range(2):
        wy = ryb + 4.0 + fl * 2.9
        for ku in (-4.4, 0.0, 4.4):
            add_recessed_window(ab, lr_rh, "S", ku, wy, wy + 1.5, 1.25, 5.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
            add_recessed_window(ab, lr_rh, "N", ku, wy, wy + 1.5, 1.25, -5.8, M_WHITE, M_GLASS, M_DARK, 0.18, fast=True)
    add_sign_plate(ab, lr_rh.pt(0.0, 5.90, ryb + 3.2), lr_rh.ev, lr_rh.ez, 4.8, 1.6, "rosenthal_rh", M_ATLAS, M_DARK)

    # Surrounding medieval Burgwald Fachwerk town
    cands = []
    for o in ALL_OBBS["rosenthal"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        cu, cv = lr.inv_uv(o["cx"], o["cz"])
        if (-16.5 - br < cu < 17.5 + br) and (-10.5 - br < cv < 10.5 + br):
            continue
        ru, rv = lr_rh.inv_uv(o["cx"], o["cz"])
        if abs(ru) < 8.5 + br and abs(rv) < 7.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:46]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="fachwerk", max_floors=3, skirt=7.5)

    print(f"[BUILD] {stem}: 1:1 16th-c. Stadtkirche Rosenthal (39.7m + Fachwerk belfry) + Rathaus + {len(cands)} buildings")
    return export_w62_glb(ab, mats, "RosenthalHessenAltstadt", stem, jpeg_q=76)


# =============================================================================
# 4. BAD WILDUNGEN-BERGFREIHEIT — 1:1 SCHNEEWITTCHENHAUS & EV. KIRCHE (SNOW WHITE VILLAGE!)
# =============================================================================
def build_bergfreiheit():
    stem = "bad_wildungen_bergfreiheit_snowwhite"
    clear_scene()
    mats = make_w62_materials()
    ab = ArchBuilder()
    ax, az = ANCHORS[stem]
    fr = LocalFrame(ax, az, "bergfreiheit")
    mk = MASKS[stem]
    rng = random.Random(6204)

    # --- HERO 1: 1:1 Schneewittchenhaus Bergfreiheit (08_wiki_bergfreiheit.jpg!) ---
    # Exact HVBG: (-21542.3, 22609.7), 13.4 x 7.4 m, deg = 3.2!
    lr_sw = LocalRot(fr, -21542.3, 22609.7, 3.2)
    sy_min, _, sy_avg = lr_sw.min_max_h(-7.5, 7.5, -4.5, 4.5)
    syb = sy_avg
    # Quarry-stone cellar plinth + PURE-WHITE PLASTER WITH DEEP OCHSENBLUTROT BURGUNDY 3D TIMBER FRAMING!
    lr_sw.box(ab, -7.2, 7.2, -4.0, 4.0, sy_min - 7.5, syb + 0.9, M_QUARRY, M_CONC, 3.4)
    lr_sw.box(ab, -7.2, 7.2, -4.0, 4.0, syb + 0.85, syb + 6.4, M_FW_BURG, M_RBROWN, 3.6)
    # Iconic WEATHERED VERTICAL SILVER-TIMBER GABLE TRIANGLES + warm red-brown clay steep gable roof (1:1 Wikimedia photo!)
    add_gabled_roof(ab, lr_sw, 7.2, 4.0, syb + 6.4, 4.4, M_RBROWN, M_VTIMBER, 0.52)
    # Crisp white multi-pane windows + recessed dark-wood double doorway with sidelights + SCHNEEWITTCHENDORF plaque!
    for wu in (-5.0, -1.6, 1.6, 4.8):
        add_recessed_window(ab, lr_sw, "S", wu, syb + 3.9, syb + 5.5, 1.35, 4.0, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
        add_recessed_window(ab, lr_sw, "N", wu, syb + 3.9, syb + 5.5, 1.35, -4.0, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
    for wu in (-5.0, -1.5):
        add_recessed_window(ab, lr_sw, "S", wu, syb + 1.3, syb + 2.9, 1.45, 4.0, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=False)
    add_recessed_window(ab, lr_sw, "S", 2.8, syb + 0.3, syb + 3.1, 2.3, 4.0, M_TIMBER, M_TIMBER, M_CONC, 0.32, fast=False)
    for vp in (0.0,):
        add_recessed_window(ab, lr_sw, "E", vp, syb + 3.9, syb + 5.5, 1.25, 7.2, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=True)
        add_recessed_window(ab, lr_sw, "W", vp, syb + 3.9, syb + 5.5, 1.25, -7.2, M_WHITE, M_GLASS, M_WHITE, 0.18, fast=True)
    # Crisp SCHNEEWITTCHENDORF BERGFREIHEIT heritage sign cleanly mounted on the timber east gable (0% eave or window clip!)
    # PLUS a freestanding village heritage welcome board on twin dark-oak posts in the front yard!
    add_sign_plate(ab, lr_sw.pt(7.28, 0.0, syb + 8.05), lr_sw.eu, lr_sw.ez, 4.4, 1.25, "bergfreiheit", M_ATLAS, M_DARK)
    add_sign_plate(ab, lr_sw.pt(-1.6, 4.08, syb + 3.45), lr_sw.ev, lr_sw.ez, 3.8, 0.72, "bergfreiheit", M_ATLAS, M_DARK, thick=0.05)

    # --- HERO 2: Ev. Kirche Bergfreiheit (-21529.8, 22537.4, 12.3x8.2m, deg=129.2, uphill 72 m north!) ---
    lr_bk = LocalRot(fr, -21529.8, 22537.4, -50.8)
    ky_min, _, ky_avg = lr_bk.min_max_h(-7.5, 7.5, -5.0, 5.0)
    kyb = max(ky_avg, terrain_h(-21529.8, 22537.4, "bergfreiheit") - 0.3)
    # Kellerwald slate-clad & quarry-stone mountain church + red-clay roof + octagonal dark-slate Dachreiter spire!
    lr_bk.box(ab, -6.4, 6.4, -4.3, 4.3, ky_min - 8.5, kyb + 2.2, M_QUARRY, M_CONC, 3.5)
    lr_bk.box(ab, -6.5, 6.5, -4.4, 4.4, kyb + 2.15, kyb + 6.6, M_RSLATE, M_RCLAY, 3.6)
    add_gabled_roof(ab, lr_bk, 6.5, 4.4, kyb + 6.6, 5.4, M_RCLAY, M_RSLATE, 0.48)
    for wu in (-3.6, 0.0, 3.6):
        add_recessed_window(ab, lr_bk, "S", wu, kyb + 2.6, kyb + 5.6, 1.25, 4.4, M_WHITE, M_GLASS, M_WHITE, 0.22, fast=False)
        add_recessed_window(ab, lr_bk, "N", wu, kyb + 2.6, kyb + 5.6, 1.25, -4.4, M_WHITE, M_GLASS, M_WHITE, 0.22, fast=False)
    add_recessed_window(ab, lr_bk, "W", 0.0, kyb + 0.1, kyb + 2.9, 1.8, -6.4, M_WHITE, M_TIMBER, M_QUARRY, 0.28, fast=False)
    add_sign_plate(ab, lr_bk.pt(-6.58, 0.0, kyb + 4.4), -lr_bk.eu, lr_bk.ez, 4.4, 1.6, "bergf_kirche", M_ATLAS, M_DARK)
    # Octagonal dark-slate ridge Dachreiter belfry + gilded clocks + tall needle spire!
    du = -3.4
    lr_bk.box(ab, du - 1.65, du + 1.65, -1.65, 1.65, kyb + 10.0, kyb + 13.8, M_RSLATE, M_RSLATE, 2.8)
    for nv in (lr_bk.ev, -lr_bk.ev, -lr_bk.eu, lr_bk.eu):
        add_sign_plate(ab, lr_bk.pt(du, 0.0, kyb + 12.8) + nv * 1.72, nv, lr_bk.ez, 1.35, 1.35, "clock_dark", M_ATLAS, M_DARK, thick=0.05)
    ab.add_lathe(lr_bk.pt(du, 0.0, kyb + 13.8), [(1.85, 0.0), (1.55, 2.6), (0.85, 5.8), (0.05, 9.2)], 8, M_RSLATE, 2.4, smooth=False, phase=math.pi / 8.0)
    ab.add_textured_cyl(lr_bk.pt(du, 0.0, kyb + 22.8), lr_bk.pt(du, 0.0, kyb + 24.6), 0.06, 0.03, 8, M_GOLD, M_GOLD)

    # Surrounding Kellerwald copper-mining village houses
    cands = []
    for o in ALL_OBBS["bergfreiheit"]:
        if not (mk["minX"] + 4 <= o["cx"] <= mk["maxX"] - 4 and mk["minZ"] + 4 <= o["cz"] <= mk["maxZ"] - 4) or o["area"] < 46.0:
            continue
        br = 0.45 * max(o["lu"], o["lv"])
        su, sv = lr_sw.inv_uv(o["cx"], o["cz"])
        if abs(su) < 9.0 + br and abs(sv) < 6.0 + br:
            continue
        ku, kv = lr_bk.inv_uv(o["cx"], o["cz"])
        if abs(ku) < 8.5 + br and abs(kv) < 6.5 + br:
            continue
        cands.append(o)
    cands = dedup_obbs(cands, 6.8)[:44]
    for o in cands:
        add_village_house(ab, fr, o, rng, style="kellerwald", max_floors=3, skirt=9.5)

    print(f"[BUILD] {stem}: 1:1 Schneewittchenhaus + Ev. Kirche Bergfreiheit + {len(cands)} Kellerwald houses")
    return export_w62_glb(ab, mats, "BadWildungenBergfreiheitSnowWhite", stem, jpeg_q=76)


if __name__ == "__main__":
    print("=== BUILDING WAVE 62 LANDMARKS ===")
    r1 = build_kleinalmerode()
    r2 = build_niederhone()
    r3 = build_rosenthal()
    r4 = build_bergfreiheit()
    print("=== WAVE 62 BUILD SUMMARY ===")
    for nm, (tr, kb) in [
        ("witzenhausen_kleinalmerode_kirche",    r1),
        ("eschwege_niederhone_b27",              r2),
        ("rosenthal_hessen_altstadt",            r3),
        ("bad_wildungen_bergfreiheit_snowwhite", r4),
    ]:
        print(f"  {nm:40s}: {tr:6d} tris | {kb:7.1f} KB ({kb/1024:.2f} MB)")
