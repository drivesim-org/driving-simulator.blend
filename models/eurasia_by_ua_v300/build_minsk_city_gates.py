#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build 1:1 photorealistic PolyHaven PBR landmark:
  by_minsk_city_gates_station.glb
  Iconic twin-towered Gates of Minsk (Vorota Minska, 1953, Privokzalnaya Square / Kirova St 1-2)
  with Stalinist neoclassical obelisk spires, 3.5 m West Tower trophy clock, East Tower BSSR emblem,
  8 corner rooftop statues, 5-storey flanking wings, trolleybus catenary & Minsktrans transit stop.

Grounded to Wikimedia Commons reference: 04_minsk_gates_ensemble.jpg
Zero baked geometric trees. Zero literal Cyrillic in source.
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)
from by_ua_common import (
    MeshBuilder,
    clear_scene,
    export_landmark_glb,
    make_pbr_tex_mat,
    make_solid_mat,
)

# UV rects on atlas_minsk_gates.jpg (Blender V=0 bottom, V=1 top)
UV_CLOCK_DIAL = (0.004, 0.496, 0.504, 0.996)
UV_BSSR_EMBLEM = (0.504, 0.996, 0.504, 0.996)
UV_MINSK_TRANSIT = (0.004, 0.496, 0.004, 0.496)
UV_MINSK_STREET = (0.504, 0.996, 0.254, 0.496)
UV_MINSK_SHOP = (0.504, 0.996, 0.004, 0.246)


def make_materials():
    return [
        make_pbr_tex_mat("Minsk_Limestone", "ph_minsk_limestone_diff.jpg", "ph_minsk_limestone_nor.jpg", rough=0.80, nor_strength=0.40),  # 0
        make_pbr_tex_mat("Minsk_Ashlar", "ph_minsk_ashlar_diff.jpg", "ph_minsk_ashlar_nor.jpg", rough=0.86, nor_strength=0.88),           # 1
        make_pbr_tex_mat("Minsk_Granite", "ph_granite_diff.jpg", "ph_granite_nor.jpg", rough=0.72, nor_strength=0.85),                    # 2
        make_pbr_tex_mat("Minsk_Asphalt", "ph_asphalt_diff.jpg", "ph_asphalt_nor.jpg", rough=0.84, nor_strength=0.95),                    # 3
        make_pbr_tex_mat("Minsk_RoofSlate", "ph_slate_roof_diff.jpg", "ph_slate_roof_nor.jpg", rough=0.74, nor_strength=0.85),            # 4
        make_pbr_tex_mat("Minsk_Atlas", "atlas_minsk_gates.jpg", None, rough=0.42, metal=0.10),                                           # 5
        make_solid_mat("Minsk_TrimStone", (0.83, 0.78, 0.69, 1.0), rough=0.76, metal=0.0),                                                # 6
        make_solid_mat("Minsk_StatueStone", (0.48, 0.46, 0.43, 1.0), rough=0.76, metal=0.05),                                             # 7
        make_solid_mat("Minsk_DarkIron", (0.14, 0.15, 0.17, 1.0), rough=0.45, metal=0.78),                                                # 8
        make_pbr_tex_mat("Minsk_Glass", "ph_window_dark.jpg", None, rough=0.12, metal=0.18),                                              # 9
        make_solid_mat("Minsk_Gold", (0.82, 0.64, 0.22, 1.0), rough=0.28, metal=0.86),                                                    # 10
        make_solid_mat("Minsk_PoleGrey", (0.68, 0.71, 0.74, 1.0), rough=0.44, metal=0.68),                                                # 11
        make_solid_mat("Minsk_MinskBlue", (0.03, 0.30, 0.64, 1.0), rough=0.38, metal=0.12),                                               # 12
        make_solid_mat("Minsk_White", (0.93, 0.94, 0.95, 1.0), rough=0.68, metal=0.0),                                                    # 13
        make_solid_mat("Minsk_LampGlow", (0.98, 0.93, 0.80, 1.0), rough=0.20, emit_rgba=(1.0, 0.94, 0.80, 1.0), emit_strength=1.8),       # 14
    ]


M_LIME, M_ASHLAR, M_GRANITE, M_ASPHALT, M_ROOF, M_ATLAS = range(6)
M_TRIM, M_STATUE, M_IRON, M_GLASS, M_GOLD, M_POLE, M_BLUE, M_WHITE, M_GLOW = range(6, 15)


def add_balcony(mb, center, normal, width, depth=0.82):
    c = Vector(center)
    n = Vector(normal).normalized()
    u = Vector((0, 0, 1))
    r = u.cross(n).normalized()
    hw = width * 0.5
    # Molded stone balcony slab + corbels
    p0 = c - r * hw + n * 0.02
    p1 = c + r * hw + n * 0.02
    p2 = p1 + n * depth
    p3 = p0 + n * depth
    mb.beam(0.5 * (p0 + p3), 0.5 * (p1 + p2), depth, 0.22, M_TRIM)
    # Wrought-iron top handrail & vertical balusters
    mb.beam(p3 + u * 0.95, p2 + u * 0.95, 0.06, 0.06, M_IRON)
    mb.beam(p0 + u * 0.95, p3 + u * 0.95, 0.06, 0.06, M_IRON)
    mb.beam(p1 + u * 0.95, p2 + u * 0.95, 0.06, 0.06, M_IRON)
    nb = max(3, int(width / 0.56))
    for k in range(nb + 1):
        t = k / nb
        bp = p3 * (1 - t) + p2 * t
        mb.beam(bp + u * 0.08, bp + u * 0.95, 0.04, 0.04, M_IRON)


def add_heroic_statue(mb, x, y, z0):
    """Monumental Stalinist corner terrace statue on stone pedestal (4 per tower, ref 04)."""
    mb.box(x - 0.72, x + 0.72, y - 0.72, y + 0.72, z0, z0 + 1.15, M_TRIM, M_TRIM, 2.0)
    mb.box(x - 0.58, x + 0.58, y - 0.58, y + 0.58, z0 + 1.15, z0 + 1.48, M_STATUE, M_STATUE, 1.5)
    # Sculpted neoclassical heroic standing figure profile (draped base -> torso -> shoulders -> head)
    profile = [
        (0.46, 1.48),
        (0.42, 2.35),
        (0.36, 3.05),
        (0.48, 3.65),
        (0.24, 3.92),
        (0.26, 4.28),
        (0.14, 4.46),
        (0.02, 4.52),
    ]
    mb.lathe((x, y, z0), profile, 10, M_STATUE, uv_scale=2.0, smooth=True)


def add_obelisk_spire(mb, x, y, z0, h=4.4, w=0.95):
    """Neoclassical Stalinist rooftop pinnacle turret/obelisk crowning the tower parapet."""
    hw = w * 0.5
    mb.box(x - hw, x + hw, y - hw, y + hw, z0, z0 + h * 0.48, M_TRIM, M_TRIM, 2.0)
    mb.box(x - hw * 1.16, x + hw * 1.16, y - hw * 1.16, y + hw * 1.16, z0 + h * 0.44, z0 + h * 0.54, M_TRIM, M_TRIM, 2.0)
    mb.lathe(
        (x, y, z0 + h * 0.54),
        [(hw * 0.72, 0.0), (hw * 0.42, h * 0.28), (hw * 0.14, h * 0.42), (0.02, h * 0.48)],
        4, M_TRIM, uv_scale=2.0, smooth=False, phase=math.pi * 0.25,
    )
    mb.cyl((x, y, z0 + h * 0.96), (x, y, z0 + h * 1.24), 0.05, 0.02, 6, M_GOLD, M_GOLD)


def build_single_minsk_tower(mb, cx, cy, is_west_clock=True):
    """
    Build one full 11-storey Vorota Minska Stalinist Empire tower (base 18x18 m, top ~47.5 m)
    faithful to 04_minsk_gates_ensemble.jpg.
    """
    hx, hy = 9.0, 9.0
    # Deep foundation granite plinth + rusticated ashlar ground floor (z = -1.5..6.0 m)
    mb.box(cx - hx - 0.35, cx + hx + 0.35, cy - hy - 0.35, cy + hy + 0.35, -1.5, 1.05, M_GRANITE, M_GRANITE, 3.0)
    mb.box(cx - hx - 0.12, cx + hx + 0.12, cy - hy - 0.12, cy + hy + 0.12, 1.0, 6.0, M_ASHLAR, M_TRIM, 3.8)
    # Heavy molded ground-floor entablature belt course
    mb.box(cx - hx - 0.42, cx + hx + 0.42, cy - hy - 0.42, cy + hy + 0.42, 5.85, 6.45, M_TRIM, M_TRIM, 3.0)

    # Floors 2-4 main limestone shaft (z = 6.4..17.2 m)
    mb.box(cx - hx, cx + hx, cy - hy, cy + hy, 6.4, 17.2, M_LIME, M_TRIM, 4.4)
    # Mid-level decorative stringcourse
    mb.box(cx - hx - 0.30, cx + hx + 0.30, cy - hy - 0.30, cy + hy + 0.30, 16.95, 17.45, M_TRIM, M_TRIM, 3.0)

    # Floors 5-6 recessed Monumental Giant-Order Colonnade Loggia (z = 17.4..26.0 m)
    mb.box(cx - hx + 0.72, cx + hx - 0.72, cy - hy + 0.72, cy + hy - 0.72, 17.4, 26.0, M_LIME, M_ROOF, 4.4)
    # Giant corner piers + intermediate fluted pilasters framing the loggia on all 4 sides!
    pil_offsets = (-8.5, -3.1, 3.1, 8.5)
    for ox in pil_offsets:
        for sy in (-1, 1):
            px = cx + ox
            py = cy + sy * (hy - 0.12)
            mb.box(px - 0.58, px + 0.58, py - 0.55, py + 0.55, 17.35, 25.95, M_TRIM, M_TRIM, 3.2)
            # Classical capital block
            mb.box(px - 0.72, px + 0.72, py - 0.68, py + 0.68, 25.35, 25.98, M_TRIM, M_TRIM, 2.5)
    for oy in (-3.1, 3.1):
        for sx in (-1, 1):
            px = cx + sx * (hx - 0.12)
            py = cy + oy
            mb.box(px - 0.55, px + 0.55, py - 0.58, py + 0.58, 17.35, 25.95, M_TRIM, M_TRIM, 3.2)
            mb.box(px - 0.68, px + 0.68, py - 0.72, py + 0.72, 25.35, 25.98, M_TRIM, M_TRIM, 2.5)

    # Projecting heavy 7th-floor dentil cornice (+1.05 m overhang!) + classical rooftop stone balustrade
    mb.box(cx - hx - 0.95, cx + hx + 0.95, cy - hy - 0.95, cy + hy + 0.95, 25.85, 26.85, M_TRIM, M_ROOF, 3.2)
    # Balustrade parapet walls around the 7th-floor terrace
    par_h0, par_h1 = 26.85, 28.05
    mb.box(cx - hx - 0.55, cx + hx + 0.55, cy - hy - 0.55, cy - hy - 0.15, par_h0, par_h1, M_TRIM, M_TRIM, 2.5)
    mb.box(cx - hx - 0.55, cx + hx + 0.55, cy + hy + 0.15, cy + hy + 0.55, par_h0, par_h1, M_TRIM, M_TRIM, 2.5)
    mb.box(cx - hx - 0.55, cx - hx - 0.15, cy - hy - 0.55, cy + hy + 0.55, par_h0, par_h1, M_TRIM, M_TRIM, 2.5)
    mb.box(cx + hx + 0.15, cx + hx + 0.55, cy - hy - 0.55, cy + hy + 0.55, par_h0, par_h1, M_TRIM, M_TRIM, 2.5)

    # 4 Heroic Corner Statues standing proudly on pedestals at the 7th-floor shoulders!
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_heroic_statue(mb, cx + sx * (hx - 0.15), cy + sy * (hy - 0.15), 26.85)

    # Recessed Fenestration on all 4 podium faces (3 bays wide)
    bays = (-5.4, 0.0, 5.4)
    faces = [
        ("S", (0, -1, 0), -hy),
        ("N", (0, 1, 0), hy),
        ("W", (-1, 0, 0), -hx),
        ("E", (1, 0, 0), hx),
    ]
    WIN_UVS = [
        (0.01, 0.49, 0.51, 0.99),
        (0.51, 0.99, 0.51, 0.99),
        (0.01, 0.49, 0.01, 0.49),
        (0.51, 0.99, 0.01, 0.49),
    ]
    for f_idx, (fcode, nrm, wall_off) in enumerate(faces):
        for b_idx, b in enumerate(bays):
            def fpt(pos, zval, inset=0.0):
                if fcode in ("S", "N"):
                    return (cx + pos, cy + wall_off - math.copysign(inset, wall_off), zval)
                return (cx + wall_off - math.copysign(inset, wall_off), cy + pos, zval)

            w_uv0 = WIN_UVS[(f_idx + b_idx) % 4]
            # Ground floor tall semicircular arched arcade windows/portals (offset +0.13 outside rusticated ashlar!)
            mb.arched_window(fpt(b, 3.25, inset=-0.13), nrm, (0, 0, 1), 2.85, 4.15, M_TRIM, M_GLASS, M_GRANITE, 0.28, True, segs=8, uv_rect=w_uv0)
            # Floors 2, 3, 4 neoclassical windows with pediments & Juliette balconies on Floor 3
            for fl, wz in enumerate((8.3, 11.7, 15.0)):
                w_uv = WIN_UVS[(f_idx + b_idx + fl) % 4]
                mb.rect_window(fpt(b, wz), nrm, (0, 0, 1), 2.15, 2.25, M_IRON, M_GLASS, M_TRIM, 0.22, mullions=(fcode != "N"), pediment=(fl == 0), uv_rect=w_uv)
                if fl == 1 and b == 0.0 and fcode != "N":
                    add_balcony(mb, fpt(b, wz - 1.25), nrm, 2.9, 0.85)
            # Floors 5 & 6 deep loggia windows inside giant-order colonnade
            for fl2, wz in enumerate((19.6, 23.2)):
                w_uv = WIN_UVS[(f_idx + b_idx + fl2 + 2) % 4]
                mb.rect_window(fpt(b, wz, inset=0.72), nrm, (0, 0, 1), 2.35, 2.55, M_IRON, M_GLASS, M_TRIM, 0.20, mullions=(fcode != "N"), uv_rect=w_uv)
                if fcode != "N":
                    add_balcony(mb, fpt(b, wz - 1.38, inset=0.68), nrm, 2.75, 0.55)

    # Set-back Upper 4-Storey Tower Lantern (12.4 x 12.4 m, z = 26.8..40.4 m)
    ux, uy = 6.2, 6.2
    mb.box(cx - ux, cx + ux, cy - uy, cy + uy, 26.8, 40.4, M_LIME, M_ROOF, 4.0)
    # Corner vertical pilasters & intermediate ribs on upper lantern
    for ox in (-5.9, -2.1, 2.1, 5.9):
        for sy in (-1, 1):
            mb.box(cx + ox - 0.34, cx + ox + 0.34, cy + sy * uy - 0.34, cy + sy * uy + 0.34, 26.8, 40.5, M_TRIM, M_TRIM, 2.5)
    for oy in (-2.1, 2.1):
        for sx in (-1, 1):
            mb.box(cx + sx * ux - 0.34, cx + sx * ux + 0.34, cy + oy - 0.34, cy + oy + 0.34, 26.8, 40.5, M_TRIM, M_TRIM, 2.5)

    # Upper lantern arched & narrow vertical windows (3 bays x 3 floors)
    u_bays = (-3.85, 0.0, 3.85)
    u_faces = [
        ("S", (0, -1, 0), -uy),
        ("N", (0, 1, 0), uy),
        ("W", (-1, 0, 0), -ux),
        ("E", (1, 0, 0), ux),
    ]
    for f_idx, (fcode, nrm, wall_off) in enumerate(u_faces):
        for b_idx, b in enumerate(u_bays):
            for fl, wz in enumerate((29.5, 33.2, 37.0)):
                pt = (cx + b, cy + wall_off, wz) if fcode in ("S", "N") else (cx + wall_off, cy + b, wz)
                w_uv = WIN_UVS[(f_idx + b_idx + fl) % 4]
                if fl == 2:
                    mb.arched_window(pt, nrm, (0, 0, 1), 1.55, 2.35, M_IRON, M_GLASS, M_TRIM, 0.22, True, segs=6, uv_rect=w_uv)
                else:
                    mb.rect_window(pt, nrm, (0, 0, 1), 1.55, 2.15, M_IRON, M_GLASS, M_TRIM, 0.20, True, uv_rect=w_uv)

    # Stepped Neoclassical Attic Crown (z = 40.4..44.4 m)
    mb.box(cx - ux - 0.65, cx + ux + 0.65, cy - uy - 0.65, cy + uy + 0.65, 40.25, 41.05, M_TRIM, M_TRIM, 2.8)
    mb.box(cx - ux + 0.45, cx + ux - 0.45, cy - uy + 0.45, cy + uy - 0.45, 41.0, 44.3, M_LIME, M_ROOF, 3.2)
    mb.box(cx - ux + 0.10, cx + ux - 0.10, cy - uy + 0.10, cy + uy - 0.10, 44.15, 44.75, M_TRIM, M_ROOF, 2.6)

    # Iconic Row of Ornate Stalinist Obelisk Pinnacle Spires crowning all 4 sides of the tower!
    for ox in (-6.0, -3.0, 0.0, 3.0, 6.0):
        for sy in (-1, 1):
            is_corner = abs(ox) > 5.0
            add_obelisk_spire(mb, cx + ox, cy + sy * 6.0, 41.05 if not is_corner else 41.05, h=4.9 if is_corner else 3.8, w=1.05 if is_corner else 0.78)
    for oy in (-3.0, 0.0, 3.0):
        for sx in (-1, 1):
            add_obelisk_spire(mb, cx + sx * 6.0, cy + oy, 41.05, h=3.8, w=0.78)

    # Central Rooftop Pediment housing the Giant 3.8 m Trophy Clock (West) OR Sculpted BSSR Emblem (East)!
    uv_med = UV_CLOCK_DIAL if is_west_clock else UV_BSSR_EMBLEM
    rim_mat = M_GOLD if is_west_clock else M_TRIM
    # Projecting sculpted stone attic cartouche on Privokzalnaya Square front (-Y) AND North (+Y)
    mb.box(cx - 2.6, cx + 2.6, cy - uy - 0.45, cy - uy + 0.65, 39.8, 45.2, M_TRIM, M_TRIM, 2.5)
    mb.disc_medallion((cx, cy - uy - 0.45, 42.45), (0, -1, 0), (0, 0, 1), 1.98, 0.24, uv_med, M_ATLAS, rim_mat, segs=24)
    mb.box(cx - 2.6, cx + 2.6, cy + uy - 0.65, cy + uy + 0.45, 39.8, 45.2, M_TRIM, M_TRIM, 2.5)
    mb.disc_medallion((cx, cy + uy + 0.45, 42.45), (0, 1, 0), (0, 0, 1), 1.98, 0.24, uv_med, M_ATLAS, rim_mat, segs=24)


def build_flanking_wings(mb):
    """5-storey symmetrical Stalinist neoclassical residential wings flanking West & East towers."""
    for side in (-1, 1):
        x0 = -53.5 if side < 0 else 30.5
        x1 = -30.5 if side < 0 else 53.5
        y0, y1 = 2.6, 15.4
        # Granite plinth + rusticated ground floor + 4 limestone upper stories
        mb.box(x0 - 0.2, x1 + 0.2, y0 - 0.2, y1 + 0.2, -1.5, 0.95, M_GRANITE, M_GRANITE, 3.0)
        mb.box(x0, x1, y0, y1, 0.9, 5.2, M_ASHLAR, M_TRIM, 3.8)
        mb.box(x0 - 0.25, x1 + 0.25, y0 - 0.25, y1 + 0.25, 5.05, 5.50, M_TRIM, M_TRIM, 3.0)
        mb.box(x0, x1, y0, y1, 5.45, 19.2, M_LIME, M_ROOF, 4.4)
        # Crown cornice & parapet balustrade
        mb.box(x0 - 0.55, x1 + 0.55, y0 - 0.55, y1 + 0.55, 19.0, 19.75, M_TRIM, M_ROOF, 3.0)
        mb.box(x0 - 0.30, x1 + 0.30, y0 - 0.30, y0 + 0.15, 19.75, 20.65, M_TRIM, M_TRIM, 2.5)
        # Decorative end-pavilion pediment crest (matching 04_minsk_gates_ensemble.jpg far left/right!)
        ex = x0 + 3.2 if side < 0 else x1 - 3.2
        mb.box(ex - 2.6, ex + 2.6, y0 - 0.45, y0 + 1.2, 20.6, 23.2, M_TRIM, M_TRIM, 2.5)
        add_obelisk_spire(mb, ex - 2.3, y0 + 0.2, 20.6, h=3.2, w=0.72)
        add_obelisk_spire(mb, ex + 2.3, y0 + 0.2, 20.6, h=3.2, w=0.72)

        # 5 rhythmic window bays along each wing front (-Y) and rear (+Y)
        WING_UVS = [
            (0.01, 0.49, 0.51, 0.99),
            (0.51, 0.99, 0.51, 0.99),
            (0.01, 0.49, 0.01, 0.49),
            (0.51, 0.99, 0.01, 0.49),
        ]
        for k in range(5):
            wx = x0 + 2.5 + k * 4.5
            # Ground-floor shopfront windows
            mb.rect_window((wx, y0, 2.95), (0, -1, 0), (0, 0, 1), 2.25, 2.9, M_IRON, M_GLASS, M_GRANITE, 0.22, True, uv_rect=WING_UVS[k % 4])
            for fl, wz in enumerate((7.5, 10.7, 13.9, 17.0)):
                w_uv = WING_UVS[(k + fl) % 4]
                mb.rect_window((wx, y0, wz), (0, -1, 0), (0, 0, 1), 1.85, 2.15, M_IRON, M_GLASS, M_TRIM, 0.20, True, pediment=(fl == 0), uv_rect=w_uv)
                mb.rect_window((wx, y1, wz), (0, 1, 0), (0, 0, 1), 1.85, 2.15, M_IRON, M_GLASS, M_TRIM, 0.16, False, uv_rect=w_uv)
                if fl == 1 and k in (1, 3):
                    add_balcony(mb, (wx, y0, wz - 1.18), (0, -1, 0), 2.5, 0.78)

        # Historic red/gold ground-floor arcade fascia sign (matches photo!)
        sx = x0 + 11.5
        mb.sign_plate((sx, y0 - 0.08, 4.75), (0, -1, 0), (0, 0, 1), 6.2, 0.92, UV_MINSK_SHOP, M_ATLAS, M_IRON, 0.08)


def build_privokzalnaya_boulevard_and_transit(mb):
    """Privokzalnaya Square asphalt avenue, granite sidewalks, trolleybus catenary & Minsktrans stop."""
    # Broad Privokzalnaya Square boulevard (-Y) & Kirova St portal avenue between twin towers (x=-12.5..+12.5)
    mb.box(-58.0, 58.0, -24.0, 22.0, -1.5, 0.0, M_GRANITE, M_ASPHALT, 8.0)
    # Raised granite pedestrian promenades in front of both wings & towers
    mb.box(-56.0, -11.6, -4.8, 22.0, 0.0, 0.18, M_GRANITE, M_GRANITE, 3.8)
    mb.box(11.6, 56.0, -4.8, 22.0, 0.0, 0.18, M_GRANITE, M_GRANITE, 3.8)
    # Foreground Privokzalnaya Square station-side island curb
    mb.box(-56.0, 56.0, -24.0, -19.2, 0.0, 0.18, M_GRANITE, M_GRANITE, 3.8)

    # Crisp white Minsk boulevard lane markings & zebra crosswalk across Kirova St!
    for y_mark in (-12.0, -11.75):
        mb.box(-54.0, 54.0, y_mark - 0.08, y_mark + 0.08, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    for dy in (-15.6, -8.4):
        for dx in range(-52, 52, 7):
            mb.box(dx, dx + 3.4, dy - 0.07, dy + 0.07, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    # Kirova St central double line + zebra crossing between towers
    mb.box(-0.22, -0.06, -4.0, 21.0, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    mb.box(0.06, 0.22, -4.0, 21.0, 0.01, 0.03, M_WHITE, M_WHITE, 2.0)
    for zx in range(-10, 11, 2):
        mb.box(zx - 0.45, zx + 0.45, -4.2, -1.2, 0.01, 0.035, M_WHITE, M_WHITE, 1.0)

    # Classic Minsk pale-grey steel streetlamp & trolleybus catenary posts + overhead cross-wires!
    cat_xs = (-38.0, -13.2, 13.2, 38.0)
    for px in cat_xs:
        mb.lamp_post(px, -4.2, 0.16, 9.6, (0, -1, 0), M_POLE, M_GLOW, dual=False)
        mb.lamp_post(px, -19.8, 0.16, 9.6, (0, 1, 0), M_POLE, M_GLOW, dual=False)
        # Overhead trolleybus cross-span wire & twin contact wires
        mb.beam((px, -4.2, 6.4), (px, -19.8, 6.4), 0.04, 0.04, M_IRON)
    for wy in (-15.2, -14.6, -9.4, -8.8):
        mb.beam((-40.0, wy, 6.15), (40.0, wy, 6.15), 0.03, 0.03, M_IRON)

    # Authentic Minsktrans Blue/White Glazed Transit Shelter + Timetable Sign on West Tower Promenade!
    sx, sy = -22.0, -3.2
    mb.box(sx - 3.2, sx + 3.2, sy - 0.9, sy + 0.9, 2.75, 2.98, M_BLUE, M_POLE, 2.5, skip_bottom=False)
    for dx in (-3.0, -1.0, 1.0, 3.0):
        mb.cyl((sx + dx, sy + 0.72, 0.16), (sx + dx, sy + 0.72, 2.80), 0.06, 0.06, 8, M_IRON, M_IRON)
    mb.box(sx - 2.95, sx + 2.95, sy + 0.65, sy + 0.74, 0.35, 2.72, M_GLASS, M_IRON, 2.0)
    mb.box(sx - 2.2, sx + 2.2, sy + 0.18, sy + 0.62, 0.56, 0.64, M_TRIM, M_TRIM, 1.5)
    # Crisp Minsktrans blue/white Privokzalnaya Square transit sign box facing street (-Y)
    mb.cyl((sx - 4.1, sy - 0.35, 0.16), (sx - 4.1, sy - 0.35, 3.45), 0.07, 0.07, 8, M_POLE, M_BLUE)
    mb.sign_plate((sx - 4.1, sy - 0.45, 2.45), (0, -1, 0), (0, 0, 1), 1.55, 1.65, UV_MINSK_TRANSIT, M_ATLAS, M_BLUE, 0.09)

    # Classic Minsk Blue Boulevard Signage Board on East Tower corner (`VULICA KIRAVA 1-2 / GATES OF MINSK`)
    mb.sign_plate((15.5, -0.22, 4.15), (0, -1, 0), (0, 0, 1), 3.4, 1.45, UV_MINSK_STREET, M_ATLAS, M_IRON, 0.09)
    mb.sign_plate((-15.5, -0.22, 4.15), (0, -1, 0), (0, 0, 1), 3.4, 1.45, UV_MINSK_STREET, M_ATLAS, M_IRON, 0.09)


def main():
    clear_scene()
    mats = make_materials()
    mb = MeshBuilder()
    build_privokzalnaya_boulevard_and_transit(mb)
    build_single_minsk_tower(mb, -21.5, 9.0, is_west_clock=True)
    build_single_minsk_tower(mb, 21.5, 9.0, is_west_clock=False)
    build_flanking_wings(mb)
    export_landmark_glb(mb, mats, "BY_Minsk_City_Gates_Station", "by_minsk_city_gates_station", jpeg_q=78)


if __name__ == "__main__":
    main()
