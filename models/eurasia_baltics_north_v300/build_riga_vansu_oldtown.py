#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1:1 photorealistic PolyHaven PBR landmark:
  lv_riga_vansu_oldtown.glb
  Riga Vansu Bridge (asymmetric inverted-Y harp-stayed cable-stayed tower over the Daugava)
  + iconic red-brick House of the Blackheads (Dutch Renaissance stepped scroll gable & blue clock)
  + Schwab House + St. Peter's Church 3-tiered oxidized-copper Baroque spire + Latvian E67 signage.

Grounded to Wikimedia Commons references:
  01_riga_vansu_bridge.jpg, 02_riga_daugava_skyline.jpg, 03_riga_blackheads_stpeter.jpg
Zero baked geometric trees. Zero literal Cyrillic in source.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from bn_common import (
    WIN_GRID_UVS,
    MeshBuilder,
    clear_scene,
    export_landmark_glb,
    make_pbr_tex_mat,
    make_solid_mat,
)

UV_LV_GANTRY = (0.004, 0.996, 0.684, 0.996)
UV_BLACKHEADS_CLK = (0.006, 0.494, 0.186, 0.674)
UV_BLACKHEADS_BAND = (0.504, 0.996, 0.434, 0.676)
UV_LV_FLAG = (0.504, 0.996, 0.184, 0.426)
UV_RIGA_PLAQUE = (0.004, 0.996, 0.004, 0.176)


def make_materials():
    return [
        make_pbr_tex_mat("Riga_Asphalt", "ph_asphalt_diff.jpg", "ph_asphalt_nor.jpg", rough=0.84, nor_strength=0.95),          # 0
        make_pbr_tex_mat("Riga_Cobble", "ph_cobble_diff.jpg", "ph_cobble_nor.jpg", rough=0.84, nor_strength=0.95),             # 1
        make_pbr_tex_mat("Riga_Concrete", "ph_concrete_diff.jpg", "ph_concrete_nor.jpg", rough=0.76, nor_strength=0.75),       # 2
        make_pbr_tex_mat("Riga_Granite", "ph_granite_diff.jpg", "ph_granite_nor.jpg", rough=0.76, nor_strength=0.85),          # 3
        make_pbr_tex_mat("Riga_Brick", "ph_riga_brick_diff.jpg", "ph_riga_brick_nor.jpg", rough=0.82, nor_strength=1.05),      # 4
        make_pbr_tex_mat("Riga_Copper", "ph_copper_patina_diff.jpg", "ph_copper_patina_nor.jpg", rough=0.46, metal=0.68, nor_strength=0.95),  # 5
        make_pbr_tex_mat("Riga_Cream", "ph_cream_plaster_diff.jpg", "ph_stucco_nor.jpg", rough=0.80, nor_strength=0.45),       # 6
        make_pbr_tex_mat("Riga_ClayRoof", "ph_clay_roof_diff.jpg", "ph_clay_roof_nor.jpg", rough=0.76, nor_strength=0.95),     # 7
        make_pbr_tex_mat("Riga_SlateRoof", "ph_slate_roof_diff.jpg", "ph_slate_roof_nor.jpg", rough=0.70, nor_strength=0.85),  # 8
        make_pbr_tex_mat("Riga_WinDark", "ph_window_dark.jpg", None, rough=0.12, metal=0.18),                                  # 9
        make_pbr_tex_mat("Riga_Atlas", "atlas_riga_vansu.jpg", None, rough=0.42, metal=0.08),                                  # 10
        make_solid_mat("Riga_DaugavaWater", (0.04, 0.11, 0.18, 1.0), rough=0.07, metal=0.14),                                  # 11
        make_solid_mat("Riga_WhiteStone", (0.91, 0.89, 0.84, 1.0), rough=0.72, metal=0.0),                                     # 12
        make_solid_mat("Riga_CableSteel", (0.82, 0.85, 0.88, 1.0), rough=0.32, metal=0.86),                                    # 13
        make_solid_mat("Riga_DarkIron", (0.14, 0.16, 0.19, 1.0), rough=0.42, metal=0.78),                                      # 14
        make_solid_mat("Riga_Gold", (0.88, 0.69, 0.22, 1.0), rough=0.24, metal=0.90),                                          # 15
        make_solid_mat("Riga_WhitePaint", (0.94, 0.95, 0.95, 1.0), rough=0.68, metal=0.0),                                     # 16
        make_solid_mat("Riga_RedBeacon", (0.92, 0.12, 0.12, 1.0), rough=0.20, emit_rgba=(1.0, 0.15, 0.12, 1.0), emit_strength=2.5),  # 17
        make_solid_mat("Riga_LampGlow", (0.98, 0.94, 0.82, 1.0), rough=0.20, emit_rgba=(1.0, 0.94, 0.82, 1.0), emit_strength=1.8),   # 18
    ]


M_ASPHALT, M_COBBLE, M_CONC, M_GRANITE, M_BRICK, M_COPPER, M_CREAM, M_CLAY, M_SLATE = range(9)
M_WIN, M_ATLAS, M_WATER, M_WSTONE, M_CABLE, M_DARK, M_GOLD, M_WHITE, M_BEACON, M_GLOW = range(9, 19)


def build_daugava_and_quays(mb):
    """Daugava River channel (y=-26..+26) flanked by Old Riga & Pardaugava granite quays."""
    mb.box(-62.0, 66.0, -26.5, 26.5, -5.0, -3.6, M_CONC, M_WATER, 14.0)
    # South Old Riga granite quay & cobblestone Ratslaukums / Krastmala plaza (y=-72..-25.5)
    mb.box(-62.0, 66.0, -28.0, -25.2, -5.0, 0.10, M_GRANITE, M_GRANITE, 4.0)
    mb.box(-62.0, 66.0, -72.0, -28.0, -5.0, 0.0, M_CONC, M_COBBLE, 6.0)
    # 11. novembra krastmala riverside asphalt boulevard (y=-37..-28.2)
    mb.box(-60.0, 64.0, -37.0, -28.2, -0.02, 0.06, M_CONC, M_ASPHALT, 7.0)
    # North Pardaugava embankment quay (y=+25.5..+44)
    mb.box(-62.0, 66.0, 25.2, 28.0, -5.0, 0.10, M_GRANITE, M_GRANITE, 4.0)
    mb.box(-62.0, 66.0, 28.0, 46.0, -5.0, 0.0, M_CONC, M_ASPHALT, 8.0)


def build_vansu_bridge(mb):
    """
    Riga Vansu Bridge (Vansu tilts, 1981): iconic asymmetric inverted-Y concrete cable-stayed pylon
    with dramatic parallel harp stay cables spanning the Daugava River (refs 01 & 02).
    """
    bx = -6.0  # Bridge centerline X
    # Concrete river pier supporting the asymmetric pylon near the North bank (y=+15.0)
    py = 15.0
    mb.box(bx - 12.2, bx + 12.2, py - 3.2, py + 3.2, -5.2, 2.2, M_GRANITE, M_CONC, 4.0)
    # South & North concrete bridge abutments & approach ramps
    for ay in (-31.0, 34.0):
        mb.box(bx - 10.6, bx + 10.6, ay - 3.0, ay + 3.0, -5.0, 2.4, M_CONC, M_CONC, 4.0)

    # Bridge deck spanning y=-40..+44 at z=+2.8 m with subtle arch camber
    n_seg = 24
    y0, y1 = -40.0, 44.0

    def deck_z(y):
        t = (y - 2.0) / 42.0
        return max(0.08, 2.75 + 0.95 * (1.0 - t * t) - (0.0 if abs(y) < 30.0 else (abs(y) - 30.0) * 0.16))

    for k in range(n_seg):
        ya = y0 + (y1 - y0) * k / n_seg
        yb = y0 + (y1 - y0) * (k + 1) / n_seg
        za, zb = deck_z(ya), deck_z(yb)
        # Concrete underside box deck
        mb.beam((bx, ya, za - 0.65), (bx, yb, zb - 0.65), 18.6, 1.25, M_CONC, 5.0)
        # 4-lane asphalt roadway (bx-7.4 .. bx+7.4)
        mb.quad((bx - 7.4, ya, za), (bx + 7.4, ya, za), (bx + 7.4, yb, zb), (bx - 7.4, yb, zb), [(0, 0), (2.4, 0), (2.4, 0.7), (0, 0.7)], M_ASPHALT)
        # Raised concrete pedestrian walkways & outer steel parapets
        for sx in (-1, 1):
            x_in = bx + sx * 7.4
            x_out = bx + sx * 9.8
            mb.quad((min(x_in, x_out), ya, za + 0.16), (max(x_in, x_out), ya, za + 0.16),
                    (max(x_in, x_out), yb, zb + 0.16), (min(x_in, x_out), yb, zb + 0.16), [(0, 0), (0.8, 0), (0.8, 0.8), (0, 0.8)], M_CONC)
            rx = bx + sx * 9.65
            mb.beam((rx, ya, za + 1.15), (rx, yb, zb + 1.15), 0.10, 0.10, M_DARK)
            mb.beam((rx, ya, za + 0.68), (rx, yb, zb + 0.68), 0.08, 0.12, M_DARK)
            mb.box(rx - 0.06, rx + 0.06, ya - 0.06, ya + 0.06, za + 0.14, za + 1.20, M_DARK, M_DARK, 1.0)
        # White center double line & lane dashes
        mb.beam((bx - 0.14, ya, za + 0.025), (bx - 0.14, yb, zb + 0.025), 0.10, 0.03, M_WHITE)
        mb.beam((bx + 0.14, ya, za + 0.025), (bx + 0.14, yb, zb + 0.025), 0.10, 0.03, M_WHITE)
        if k % 2 == 0:
            mb.beam((bx - 3.6, ya, za + 0.025), (bx - 3.6, yb, zb + 0.025), 0.10, 0.03, M_WHITE)
            mb.beam((bx + 3.6, ya, za + 0.025), (bx + 3.6, yb, zb + 0.025), 0.10, 0.03, M_WHITE)

    # Iconic Asymmetric Inverted-Y / A-Frame White Concrete Cable-Stayed Pylon (z = 2.0..55.5 m!)
    for sx in (-1, 1):
        # Tapered angled legs rising from pier (bx +/- 10.6, z=2.0) to junction (bx +/- 1.5, z=27.5)
        mb.beam((bx + sx * 10.6, py, 2.0), (bx + sx * 1.45, py, 27.5), 2.2, 2.6, M_CONC, 4.0)
    # Cross portal beam above roadway at z = 11.2 m & z = 25.5 m
    mb.beam((bx - 7.8, py, 11.2), (bx + 7.8, py, 11.2), 1.8, 1.6, M_CONC, 4.0)
    # Slender twin-fluted upper mast tower rising from z=26.5 to z=55.5 m (signature Vansu profile!)
    mb.box(bx - 1.95, bx + 1.95, py - 1.35, py + 1.35, 26.5, 42.0, M_CONC, M_CONC, 4.0)
    mb.box(bx - 1.45, bx + 1.45, py - 1.15, py + 1.15, 42.0, 55.2, M_CONC, M_WSTONE, 4.0)
    # Red aviation warning beacon atop pylon (visible in ref 01!)
    mb.cyl((bx, py, 55.2), (bx, py, 56.6), 0.22, 0.14, 10, M_BEACON, M_BEACON)

    # Harp-Arranged Parallel White-Steel Stay Cables (longer dramatic main river span Southward, denser backstays Northward!)
    # Main South harp fan (10 parallel cables per side from mast z=27..53.5 down to y=+4..-28!)
    for i in range(10):
        t = i / 9.0
        z_top = 27.5 + t * 26.0
        y_bot = 3.5 - t * 31.5
        z_bot = deck_z(y_bot) + 0.15
        for sx in (-1, 1):
            p_top = (bx + sx * 1.15, py - 0.8, z_top)
            p_bot = (bx + sx * 9.45, y_bot, z_bot)
            mb.cyl(p_top, p_bot, 0.085, 0.085, 6, M_CABLE)
    # North backstay harp fan (8 steeper parallel cables per side from z=28..53.5 down to y=+22..+39!)
    for i in range(8):
        t = i / 7.0
        z_top = 28.5 + t * 25.0
        y_bot = 22.0 + t * 17.0
        z_bot = deck_z(y_bot) + 0.15
        for sx in (-1, 1):
            p_top = (bx + sx * 1.15, py + 0.8, z_top)
            p_bot = (bx + sx * 9.45, y_bot, z_bot)
            mb.cyl(p_top, p_bot, 0.085, 0.085, 6, M_CABLE)

    # Bridge lampposts along both walkways
    for ly in (-26.0, -14.0, -2.0, 10.0, 24.0):
        lz = deck_z(ly) + 0.16
        mb.lamp_post(bx - 9.4, ly, lz, 7.6, (1, 0, 0), M_DARK, M_GLOW, dual=False)
        mb.lamp_post(bx + 9.4, ly, lz, 7.6, (-1, 0, 0), M_DARK, M_GLOW, dual=False)

    # Latvian Blue/White A2/E67 Via Baltica & Vansu Tilts Overhead Portal at Old Town approach (y=-33)
    gy = -33.5
    gz = deck_z(gy)
    for gx in (bx - 10.6, bx + 10.6):
        mb.cyl((gx, gy, gz - 0.5), (gx, gy, gz + 8.6), 0.20, 0.18, 10, M_CABLE, M_CABLE)
    mb.beam((bx - 10.8, gy, gz + 7.1), (bx + 10.8, gy, gz + 7.1), 0.30, 0.30, M_CABLE)
    mb.beam((bx - 10.8, gy, gz + 8.4), (bx + 10.8, gy, gz + 8.4), 0.30, 0.30, M_CABLE)
    mb.sign_plate((bx, gy + 0.20, gz + 7.75), (0, 1, 0), (0, 0, 1), 12.2, 3.1, UV_LV_GANTRY, M_ATLAS, M_CABLE, 0.12)
    mb.sign_plate((bx, gy - 0.20, gz + 7.75), (0, -1, 0), (0, 0, 1), 12.2, 3.1, UV_LV_GANTRY, M_ATLAS, M_CABLE, 0.12)

    # Heritage embankment plaque on Old Riga promenade
    mb.box(bx + 12.0, bx + 14.4, -27.2, -26.2, 0.0, 1.1, M_GRANITE, M_GRANITE, 2.0)
    mb.sign_plate((bx + 13.2, -26.15, 1.65), (0, 1, 0), (0, 0, 1), 2.6, 0.95, UV_RIGA_PLAQUE, M_ATLAS, M_DARK, 0.08)


def build_house_of_blackheads(mb):
    """
    Iconic red-brick Dutch Renaissance House of the Blackheads (Melngalvju nams) + Schwab House
    facing North/West toward Daugava & Ratslaukums (grounded to ref 03_riga_blackheads_stpeter.jpg!).
    """
    cx, cy = 28.0, -52.0
    hx, hy = 10.2, 11.5
    # Main red-brick hall (z = -1.2..15.2 m)
    mb.box(cx - hx, cx + hx, cy - hy, cy + hy, -1.2, 15.2, M_BRICK, M_CLAY, 3.8)
    # Steep gabled clay-tile roof behind the iconic stepped Dutch Renaissance frontispiece
    mb.gabled_roof_y(cx - hx + 0.2, cx + hx - 0.2, cy - hy + 0.4, cy + hy - 0.6, 15.0, 13.2, M_CLAY, M_BRICK, 0.35)

    # Ornate Stepped Dutch Renaissance Red-Brick & White-Limestone Scroll Gable on North (+Y) front!
    gy = cy + hy
    # White limestone corner quoins
    for sx in (-1, 1):
        for kz in range(10):
            z0 = 1.2 + kz * 1.38
            mb.box(cx + sx * hx - 0.55, cx + sx * hx + 0.55, gy - 0.45, gy + 0.24, z0, z0 + 0.72, M_WSTONE, M_WSTONE, 1.5)
    # 6 stepped scroll tiers climbing from z=15.0 to z=29.2 m!
    steps = [
        (10.0, 15.0, 17.4),
        (8.4, 17.4, 19.8),
        (6.8, 19.8, 22.2),
        (5.2, 22.2, 24.6),
        (3.4, 24.6, 27.0),
        (1.8, 27.0, 29.0),
    ]
    for hw, z0, z1 in steps:
        mb.box(cx - hw, cx + hw, gy - 0.9, gy + 0.15, z0, z1, M_BRICK, M_WSTONE, 3.5)
        # Sculpted white limestone scroll volutes & cornices at each step edge (ref 03!)
        mb.box(cx - hw - 0.38, cx + hw + 0.38, gy - 0.95, gy + 0.32, z1 - 0.32, z1 + 0.12, M_WSTONE, M_WSTONE, 2.0)
        for sx in (-1, 1):
            vx = cx + sx * (hw + 0.35)
            mb.cyl((vx, gy - 0.1, z0 + 0.3), (vx, gy - 0.1, z1 + 0.65), 0.34, 0.18, 8, M_WSTONE, M_GOLD)
            mb.cyl((vx, gy - 0.1, z1 + 0.65), (vx, gy - 0.1, z1 + 1.35), 0.06, 0.03, 6, M_GOLD, M_GOLD)
    # Central decorative ironwork & golden weathervane finial at apex
    mb.cyl((cx, gy - 0.1, 29.0), (cx, gy - 0.1, 33.4), 0.10, 0.04, 8, M_GOLD, M_GOLD)

    # Signature Cobalt-Blue Gilded Motto Frieze (`ANNO 1334 / MELNGALVJU NAMS`) across facade!
    mb.sign_plate((cx, gy + 0.18, 10.6), (0, 1, 0), (0, 0, 1), 17.2, 1.85, UV_BLACKHEADS_BAND, M_ATLAS, M_WSTONE, 0.12)
    # Iconic Deep-Blue & Gold Astronomical Clock Medallion centered high on the gable!
    mb.disc_medallion((cx, gy + 0.22, 21.8), (0, 1, 0), (0, 0, 1), 2.05, 0.24, UV_BLACKHEADS_CLK, M_ATLAS, M_GOLD, segs=24)

    # Tall Gothic-Renaissance arched windows & white vertical pilaster ribs on the red-brick facade
    for wx in (-7.2, -3.6, 0.0, 3.6, 7.2):
        mb.box(cx + wx - 0.22, cx + wx + 0.22, gy - 0.1, gy + 0.34, 11.6, 20.4 if abs(wx) < 5 else 17.5, M_WSTONE, M_WSTONE, 2.5)
    for i, wx in enumerate((-5.4, -1.8, 1.8, 5.4)):
        mb.arched_window((cx + wx, gy + 0.10, 15.0), (0, 1, 0), (0, 0, 1), 2.1, 4.4, M_WSTONE, M_WIN, M_WSTONE, 0.26, True, 8, WIN_GRID_UVS[i % 4])
        # Golden sculpted Renaissance niche statue on console below each upper arch!
        mb.lathe_smooth((cx + wx, gy + 0.42, 12.2), [(0.32, 0.0), (0.28, 0.8), (0.36, 1.4), (0.18, 1.75), (0.04, 1.9)], 8, M_GOLD, 1.5, True)

    # Ornate Limestone Ground-Floor Arcade Loggia + Twin Heraldic Portal Piers projecting forward (+Y)
    mb.box(cx - hx - 0.4, cx + hx + 0.4, gy, gy + 4.4, -1.0, 5.8, M_CREAM, M_WSTONE, 3.6)
    mb.box(cx - hx - 0.65, cx + hx + 0.65, gy - 0.1, gy + 4.65, 5.55, 6.25, M_WSTONE, M_WSTONE, 2.5)
    for i, wx in enumerate((-6.4, -2.2, 2.2, 6.4)):
        mb.arched_window((cx + wx, gy + 4.38, 2.95), (0, 1, 0), (0, 0, 1), 2.65, 4.1, M_WSTONE, M_WIN, M_GRANITE, 0.28, True, 8, WIN_GRID_UVS[(i + 1) % 4])
    # Twin Latvian flags flanking entrance
    for fx in (cx - 12.2, cx + 12.2):
        mb.cyl((fx, gy + 4.8, 0.0), (fx, gy + 4.8, 11.2), 0.10, 0.06, 8, M_CABLE, M_GOLD)
        mb.sign_plate((fx + 1.35, gy + 4.8, 9.9), (0, 1, 0), (0, 0, 1), 2.5, 1.3, UV_LV_FLAG, M_ATLAS, M_ATLAS, 0.03)

    # Charming adjacent Schwab House stepped-gable brick wing (x=+40..+51, ref 03 left wing!)
    sx0, sx1, sy0, sy1 = cx + hx + 0.2, cx + hx + 11.4, cy - 9.0, cy + 10.5
    mb.box(sx0, sx1, sy0, sy1, -1.2, 11.8, M_BRICK, M_SLATE, 3.6)
    mb.gabled_roof_y(sx0 + 0.1, sx1 - 0.1, sy0 + 0.2, sy1 - 0.2, 11.7, 7.6, M_SLATE, M_BRICK, 0.35)
    # Stepped white gable trim on Schwab House
    for hw, z0, z1 in ((5.2, 11.8, 14.2), (3.4, 14.2, 16.6), (1.8, 16.6, 18.8)):
        scx = 0.5 * (sx0 + sx1)
        mb.box(scx - hw - 0.25, scx + hw + 0.25, sy1 - 0.5, sy1 + 0.25, z1 - 0.28, z1 + 0.10, M_WSTONE, M_WSTONE, 2.0)
    for fl, wz in enumerate((3.0, 7.2, 10.4)):
        for k, wx in enumerate((sx0 + 2.4, sx0 + 5.6, sx0 + 8.8)):
            mb.rect_window((wx, sy1, wz), (0, 1, 0), (0, 0, 1), 1.6, 2.2, M_WSTONE, M_WIN, M_WSTONE, 0.20, True, (fl == 1), WIN_GRID_UVS[(k + fl) % 4])


def build_st_peters_church(mb):
    """
    St. Peter's Church (Sveta Petera baznica) Gothic red-brick bell tower + world-famous
    3-tiered dark oxidized-copper Baroque onion/lantern spire & golden Rooster (ref 03 left!).
    """
    tx, ty = -30.0, -56.0
    # Gothic red-brick basilica nave extending East from bell tower
    mb.box(tx + 5.2, tx + 26.0, ty - 9.5, ty + 9.5, -1.2, 19.5, M_BRICK, M_CLAY, 4.2)
    mb.hipped_roof(tx + 5.2, tx + 26.0, ty - 9.5, ty + 9.5, 19.4, 7.2, M_CLAY, hip_in=4.5, overhang=0.55)
    # Tall Gothic arched clerestory lancet windows along nave facade
    for k, wx in enumerate((tx + 9.5, tx + 14.5, tx + 19.5, tx + 23.5)):
        mb.arched_window((wx, ty + 9.5, 11.5), (0, 1, 0), (0, 0, 1), 2.3, 7.6, M_WSTONE, M_WIN, M_WSTONE, 0.30, True, 8, WIN_GRID_UVS[k % 4])

    # Massive square red-brick Gothic Bell Tower (11.6 x 11.6 m, z = -1.2..34.5 m)
    ht = 5.8
    mb.box(tx - ht, tx + ht, ty - ht, ty + ht, -1.2, 34.5, M_BRICK, M_COPPER, 4.2)
    # Corner stepped buttresses & white cornice trim
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box(tx + sx * ht - 0.85, tx + sx * ht + 0.85, ty + sy * ht - 0.85, ty + sy * ht + 0.85, -1.2, 26.0, M_BRICK, M_WSTONE, 3.8)
    mb.box(tx - ht - 0.55, tx + ht + 0.55, ty - ht - 0.55, ty + ht + 0.55, 33.8, 34.8, M_WSTONE, M_COPPER, 3.0)
    # Tall Gothic arched portal & belfry lancets
    mb.arched_window((tx, ty + ht, 5.2), (0, 1, 0), (0, 0, 1), 3.6, 7.8, M_WSTONE, M_WIN, M_GRANITE, 0.35, True, 8, WIN_GRID_UVS[0])
    for wz in (16.5, 26.5):
        mb.arched_window((tx, ty + ht, wz), (0, 1, 0), (0, 0, 1), 2.6, 6.2, M_WSTONE, M_WIN, M_WSTONE, 0.32, True, 8, WIN_GRID_UVS[1])
        mb.arched_window((tx - ht, ty, wz), (-1, 0, 0), (0, 0, 1), 2.6, 6.2, M_WSTONE, M_WIN, M_WSTONE, 0.32, True, 8, WIN_GRID_UVS[2])

    # Signature 3-Tiered Dark Oxidized-Copper Baroque Spire (z = 34.5..74.5 m, smooth 24-seg lathe!)
    spire_profile = [
        (6.1, 0.0),    # Base eave skirt
        (5.5, 1.4),
        (5.8, 4.6),    # Tier 1 bulbous Baroque copper dome (houses church clock!)
        (4.8, 7.6),
        (3.5, 9.6),
        (3.8, 10.2),   # Lower observation gallery balcony
        (3.1, 10.6),
        (3.0, 14.2),   # Open gallery lantern drum 1
        (3.6, 15.2),
        (4.1, 17.6),   # Tier 2 bulbous copper dome
        (3.2, 20.2),
        (2.3, 22.0),
        (2.5, 22.6),   # Upper gallery balcony
        (2.0, 23.0),
        (1.9, 26.2),   # Upper gallery lantern drum 2
        (2.3, 27.6),   # Tier 3 copper onion dome
        (1.6, 29.8),
        (1.15, 31.8),  # Slender copper needle spire rising to golden rooster
        (0.55, 36.2),
        (0.14, 39.8),
        (0.03, 40.5),
    ]
    mb.lathe_smooth((tx, ty, 34.5), spire_profile, 24, M_COPPER, uv_scale=4.5, smooth=True)
    # Dark lantern gallery columns around both observation decks
    for r_col, z_c0, z_c1 in ((3.25, 44.8, 48.8), (2.15, 57.2, 60.8)):
        for i in range(8):
            a = 2.0 * math.pi * i / 8.0
            mb.cyl((tx + r_col * math.cos(a), ty + r_col * math.sin(a), z_c0),
                   (tx + r_col * math.cos(a), ty + r_col * math.sin(a), z_c1), 0.18, 0.16, 6, M_DARK)
    # Golden tower clock on Tier 1 copper dome & iconic Golden Rooster atop spire (z=75..78.5 m!)
    mb.disc_medallion((tx, ty + 5.75, 39.2), (0, 1, 0), (0, 0, 1), 1.65, 0.22, UV_BLACKHEADS_CLK, M_ATLAS, M_GOLD, segs=20)
    mb.cyl((tx, ty, 74.8), (tx, ty, 78.2), 0.12, 0.06, 8, M_GOLD, M_GOLD)
    mb.lathe_smooth((tx, ty, 76.2), [(0.05, 0.0), (0.65, 0.55), (0.05, 1.10)], 12, M_GOLD, 1.0, True)


def main():
    clear_scene()
    mats = make_materials()
    mb = MeshBuilder()
    build_daugava_and_quays(mb)
    build_vansu_bridge(mb)
    build_house_of_blackheads(mb)
    build_st_peters_church(mb)
    export_landmark_glb(mb, mats, "LV_Riga_Vansu_OldTown", "lv_riga_vansu_oldtown", jpeg_q=78)


if __name__ == "__main__":
    main()
