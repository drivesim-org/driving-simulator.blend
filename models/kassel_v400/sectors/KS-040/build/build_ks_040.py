#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-040 — Messe Kassel / Hallen & Haupteingang (Tier 2, Waldau) Cycle 3 Builder.

Cycle 3 upgrades (all 5 critique priorities):
  1. Rothenbachhalle hero: north anthracite wedge gable boosted +1.5 m taller and +2.4 m wider
     prow frame matching commons_08.jpg, diagonal gable rafter beams, crisp glazed curtain-wall
     strip right below ROTHENBACH-HALLE fascia, glass revolving door portal.
  2. Haupteingang forecourt: continuous Damaschkestrasse granite curb ribbon (curb_wavy=0),
     8 tall exhibition flagpoles with vertical MESSE KASSEL banners, bicycle racks, extra bollards.
  3. Loading docks & hall exteriors: fixed wall-aligned loading canopies across all major halls
     with concrete dock levelers, rubber bumpers & crisp TOR 01-04 dock number decals; corner
     rain downspouts on every hall; steel X cross-bracing on exterior stair towers.
  4. Parking lots: white directional lane arrows, tall central aisle LED floodlight masts, and
     additional parked cars across P1/P2/Sued & Giesewiesen lots within <= 2.18 MiB budgets.
  5. A49 viaduct acoustic barriers smoothed with constrained Laplacian spline offsets at bridge
     widenings + bridge expansion joints; Grunnelbach riverside footpath ribbon, park benches &
     additional mixed conifers/birches (fixed native tree species registration).
"""
from __future__ import annotations

import hashlib
import math
import os
import random
import sys

import numpy as np

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw
from mapkit import MapScene, furniture_de
from mapkit.core import _save_baseline_jpeg, _load_font, _draw_centered
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from baunatal_core_fsb_utils import FSBSurfaceSampler

SECTOR_ID = "KS-040"
SDIR = ksh.sector_dir(SECTOR_ID)
ASSETS_DIR = ksh.ASSETS_DIR

TILES = [
    [410, 391], [410, 392],
    [411, 391], [411, 392],
    [412, 391], [412, 392],
    [413, 391], [413, 392],
]


def _glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


def _poly_area(poly: list) -> float:
    n = len(poly)
    s = 0.0
    for i in range(n):
        x1, z1 = poly[i][0], poly[i][1]
        x2, z2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        s += x1 * z2 - x2 * z1
    return abs(s) * 0.5


def _point_in_poly(x: float, z: float, poly: list) -> bool:
    c = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i][0], poly[i][1]
        x2, z2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if ((z1 > z) != (z2 > z)) and (x < (x2 - x1) * (z - z1) / (z2 - z1) + x1):
            c = not c
    return c


# ==============================================================================
# Custom PIL textures: corrugated cladding + crisp Messe Kassel / Rothenbach signs
# ==============================================================================

def _register_custom_mats_and_textures(sc: MapScene) -> None:
    mb = sc.mat_bank
    mb.ensure_procedural_textures()

    # Solid materials
    mb.register_solid_mat("MesseCladSilverDE", (0.56, 0.59, 0.62), roughness=0.44, metallic=0.38, spec=0.42)
    mb.register_solid_mat("MesseCladCharcDE", (0.15, 0.17, 0.19), roughness=0.46, metallic=0.42, spec=0.40)
    mb.register_solid_mat("MesseSteelFrameDE", (0.17, 0.19, 0.21), roughness=0.38, metallic=0.62, spec=0.46)
    mb.register_solid_mat("MesseGlassCanopyDE", (0.28, 0.42, 0.50), roughness=0.14, metallic=0.14, spec=0.72)
    mb.register_solid_mat("MesseSignBlueDE", (0.04, 0.18, 0.52), roughness=0.35, metallic=0.15, spec=0.40)
    mb.register_solid_mat("MesseSignWhiteDE", (0.86, 0.88, 0.90), roughness=0.38, metallic=0.05, spec=0.35)
    mb.register_solid_mat("ConcreteParapetDE", (0.50, 0.50, 0.49), roughness=0.86, metallic=0.0, spec=0.18)
    mb.register_solid_mat("AcousticPanelDE", (0.42, 0.46, 0.50), roughness=0.50, metallic=0.22, spec=0.34)
    mb.register_solid_mat("AcousticPanelLightDE", (0.56, 0.585, 0.61), roughness=0.50, metallic=0.28, spec=0.34)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.86, 0.87, 0.88), roughness=0.68, metallic=0.0, spec=0.18)
    mb.register_solid_mat("RM_ArrowWhiteDE", (0.90, 0.91, 0.92), roughness=0.64, metallic=0.0, spec=0.20)
    mb.register_solid_mat("MesseFlagRedDE", (0.68, 0.07, 0.09), roughness=0.62, metallic=0.0, spec=0.18)
    mb.register_solid_mat("MesseFlagYellowDE", (0.86, 0.66, 0.08), roughness=0.60, metallic=0.0, spec=0.20)
    mb.register_solid_mat("MesseFlagBlueDE", (0.04, 0.17, 0.50), roughness=0.58, metallic=0.0, spec=0.22)
    mb.register_solid_mat("MesseFlagWhiteDE", (0.90, 0.91, 0.93), roughness=0.62, metallic=0.0, spec=0.20)
    mb.register_solid_mat("FlagBrassDE", (0.78, 0.60, 0.16), roughness=0.32, metallic=0.78, spec=0.55)
    mb.register_solid_mat("DockBumperRubberDE", (0.05, 0.05, 0.06), roughness=0.88, metallic=0.0, spec=0.10)
    # Cycle 4 architectural / landscape solids
    mb.register_solid_mat("MesseWarmLobbyDE", (0.92, 0.66, 0.28), roughness=0.42, metallic=0.0, spec=0.32)
    mb.register_solid_mat("MesseWarmLampDE", (0.98, 0.88, 0.62), roughness=0.30, metallic=0.0, spec=0.45)
    mb.register_solid_mat("MesseLobbyDeepDE", (0.40, 0.24, 0.11), roughness=0.72, metallic=0.0, spec=0.18)
    mb.register_solid_mat("MesseTimberDeckDE", (0.27, 0.16, 0.075), roughness=0.84, metallic=0.0, spec=0.16)
    mb.register_solid_mat("MesseTimberRailDE", (0.18, 0.105, 0.048), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("MossyBasaltDE", (0.13, 0.16, 0.11), roughness=0.93, metallic=0.0, spec=0.12)
    mb.register_solid_mat("MessePaintWhiteDE", (0.91, 0.92, 0.93), roughness=0.68, metallic=0.0, spec=0.18)
    mb.register_solid_mat("MesseGantrySteelDE", (0.34, 0.37, 0.40), roughness=0.42, metallic=0.55, spec=0.42)
    mb.register_solid_mat("MesseCurbIslandSoilDE", (0.11, 0.085, 0.055), roughness=0.95, metallic=0.0, spec=0.08)
    # Cycle 5 modern Rothenbach-Halle cladding, crimson accents, brushed aluminum fascia, stepped retaining concrete & meadow tones
    mb.register_solid_mat("MesseCrimsonDE", (0.62, 0.030, 0.038), roughness=0.42, metallic=0.10, spec=0.38)
    mb.register_solid_mat("MesseCladWhiteDE", (0.90, 0.92, 0.95), roughness=0.44, metallic=0.12, spec=0.36)
    mb.register_solid_mat("MesseWindowDarkDE", (0.025, 0.035, 0.055), roughness=0.16, metallic=0.30, spec=0.74)
    mb.register_solid_mat("MesseRidgeRedDE", (0.22, 0.045, 0.038), roughness=0.42, metallic=0.20, spec=0.36)
    mb.register_solid_mat("MesseAluminumFasciaDE", (0.72, 0.74, 0.77), roughness=0.30, metallic=0.70, spec=0.58)
    mb.register_solid_mat("MesseRetainingConcreteDE", (0.63, 0.62, 0.60), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("MesseGlassBlueDE", (0.13, 0.19, 0.28), roughness=0.16, metallic=0.28, spec=0.70)
    mb.register_solid_mat("MeadowOchreDE", (0.55, 0.50, 0.23), roughness=0.94, metallic=0.0, spec=0.09)
    mb.register_solid_mat("MeadowOliveDE", (0.31, 0.37, 0.16), roughness=0.94, metallic=0.0, spec=0.09)

    cache = mb.cache_dir
    os.makedirs(cache, exist_ok=True)

    def _reg_proc(key: str, path: str) -> None:
        mb._proc_files[key] = path

    # 1. Corrugated ribbed steel cladding (silver-grey) — tileable 256x256 vertical ribs
    p_sil = os.path.join(cache, "mk_ks040_corr_silver.jpg")
    if not os.path.exists(p_sil):
        W = 256
        im = Image.new("RGB", (W, W), (168, 173, 178))
        dr = ImageDraw.Draw(im)
        # Vertical sinusoidal-like corrugation ribs (16 ribs across 256 px)
        for x in range(W):
            phase = (x % 16)
            if phase < 4:
                v = -26 + phase * 10
            elif phase < 8:
                v = 14 - (phase - 4) * 8
            elif phase < 12:
                v = -14 + (phase - 8) * 4
            else:
                v = 2 - (phase - 12) * 7
            shade = max(95, min(230, 172 + v))
            dr.line([(x, 0), (x, W)], fill=(shade - 3, shade, shade + 4))
        # Subtle horizontal panel seam bands every 64 px
        for y in (0, 64, 128, 192):
            dr.line([(0, y), (W, y)], fill=(112, 116, 121), width=2)
            dr.line([(0, y + 2), (W, y + 2)], fill=(196, 200, 205), width=1)
        _save_baseline_jpeg(im, p_sil, quality=80)
    _reg_proc("ShopSign_MesseCorrugatedSilver", p_sil)

    # 2. Corrugated ribbed steel cladding (dark anthracite) — Rothenbach wedge gable
    p_ant = os.path.join(cache, "mk_ks040_corr_anthracite.jpg")
    if not os.path.exists(p_ant):
        W = 256
        im = Image.new("RGB", (W, W), (44, 48, 53))
        dr = ImageDraw.Draw(im)
        for x in range(W):
            phase = (x % 16)
            if phase < 4:
                v = -12 + phase * 4
            elif phase < 8:
                v = 8 - (phase - 4) * 4
            elif phase < 12:
                v = -8 + (phase - 8) * 2
            else:
                v = 1 - (phase - 12) * 3
            shade = max(22, min(92, 46 + v))
            dr.line([(x, 0), (x, W)], fill=(shade - 2, shade, shade + 4))
        for y in (0, 85, 170):
            dr.line([(0, y), (W, y)], fill=(22, 25, 29), width=2)
            dr.line([(0, y + 2), (W, y + 2)], fill=(74, 79, 86), width=1)
        _save_baseline_jpeg(im, p_ant, quality=80)
    _reg_proc("ShopSign_MesseCorrugatedAnthracite", p_ant)

    # 3. Crisp PIL MESSE KASSEL fascia sign
    p_mk = os.path.join(cache, "mk_ks040_sign_messe_kassel.jpg")
    W, H = 512, 112
    im = Image.new("RGB", (W, H), (14, 54, 128))
    dr = ImageDraw.Draw(im)
    # Bold white frame + top/bottom stripes + diagonal accent bars
    dr.rectangle([0, 0, W - 1, H - 1], outline=(238, 242, 248), width=4)
    dr.rectangle([8, H - 18, W - 9, H - 8], fill=(228, 48, 42))
    dr.rectangle([8, 8, 58, 14], fill=(240, 204, 48))
    _draw_centered(dr, (20, 8, W - 20, H - 18), "MESSE KASSEL", _load_font(54), (250, 251, 253))
    _save_baseline_jpeg(im, p_mk, quality=88)
    _reg_proc("ShopSign_MESSE_KASSEL", p_mk)

    # 4. Crisp PIL ROTHENBACH-HALLE fascia sign (matches commons_08 dark fascia + white type)
    p_rh = os.path.join(cache, "mk_ks040_sign_rothenbach.jpg")
    W, H = 512, 96
    im = Image.new("RGB", (W, H), (22, 26, 32))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(48, 128, 198), width=4)
    dr.rectangle([10, H - 12, W - 11, H - 4], fill=(34, 112, 186))
    _draw_centered(dr, (16, 6, W - 16, H - 10), "ROTHENBACH-HALLE", _load_font(44), (246, 248, 252))
    _save_baseline_jpeg(im, p_rh, quality=88)
    _reg_proc("ShopSign_ROTHENBACH_HALLE", p_rh)

    # 5. Crisp PIL HALLE 5 / EINGANG WEST fascia sign
    p_h5 = os.path.join(cache, "mk_ks040_sign_halle5.jpg")
    W, H = 512, 96
    im = Image.new("RGB", (W, H), (26, 32, 40))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(232, 236, 242), width=4)
    dr.rectangle([10, H - 14, W - 11, H - 6], fill=(30, 112, 188))
    _draw_centered(dr, (16, 6, W - 16, H - 12), "HALLE 5  -  MESSE KASSEL", _load_font(40), (246, 248, 252))
    _save_baseline_jpeg(im, p_h5, quality=88)
    _reg_proc("ShopSign_HALLE_5", p_h5)

    # 6. HAUPTEINGANG / EINGANG WEST sign
    p_eg = os.path.join(cache, "mk_ks040_sign_eingang_west.jpg")
    W, H = 512, 96
    im = Image.new("RGB", (W, H), (16, 36, 86))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(240, 244, 250), width=4)
    _draw_centered(dr, (16, 8, W - 16, H - 8), "HAUPTEINGANG", _load_font(48), (248, 250, 253))
    _save_baseline_jpeg(im, p_eg, quality=88)
    _reg_proc("ShopSign_HAUPTEINGANG_WEST", p_eg)

    # 7. Tall vertical exhibition flag banners (blue / red / yellow, crisp MESSE KASSEL lettering)
    for idx_b, (bname, bg, fg) in enumerate((
        ("BLUE", (18, 62, 142), (248, 250, 253)),
        ("RED", (176, 34, 38), (252, 250, 246)),
        ("YELLOW", (232, 178, 24), (22, 26, 34)),
    )):
        p_fl = os.path.join(cache, f"mk_ks040_flag_banner_{bname.lower()}.jpg")
        W, H = 128, 384
        im = Image.new("RGB", (W, H), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W - 1, H - 1], outline=fg, width=3)
        dr.rectangle([10, 286, W - 11, 310], fill=fg if bname == "BLUE" else (232, 178, 24) if bname == "RED" else (24, 70, 152))
        dr.rectangle([10, 318, W - 11, 334], fill=(232, 178, 24) if bname == "BLUE" else (248, 250, 253))
        # Vertical stacked MESSE / KASSEL letters
        fnt = _load_font(30)
        for row_i, word in enumerate(("MESSE", "KASSEL")):
            y0 = 46 + row_i * 190
            for ch_i, ch in enumerate(word):
                bb = dr.textbbox((0, 0), ch, font=fnt)
                tw_, th_ = bb[2] - bb[0], bb[3] - bb[1]
                dr.text(((W - tw_) // 2 - bb[0], y0 + ch_i * 34 - bb[1]), ch, font=fnt, fill=fg)
        _save_baseline_jpeg(im, p_fl, quality=86)
        _reg_proc(f"ShopSign_FLAG_BANNER_{bname}", p_fl)

    # 8. Dock door number decals TOR 01..04 (crisp yellow/white on industrial blue)
    for d_i in range(1, 5):
        p_dn = os.path.join(cache, f"mk_ks040_dock_{d_i:02d}.jpg")
        W, H = 192, 56
        im = Image.new("RGB", (W, H), (16, 48, 108))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W - 1, H - 1], outline=(236, 240, 246), width=3)
        dr.rectangle([8, H - 10, W - 9, H - 5], fill=(228, 186, 32))
        _draw_centered(dr, (6, 2, W - 6, H - 10), f"TOR {d_i:02d}", _load_font(36), (250, 251, 253))
        _save_baseline_jpeg(im, p_dn, quality=86)
        _reg_proc(f"ShopSign_DOCK_{d_i:02d}", p_dn)

    # 9. Warm backlit interior curtain-wall texture (Cycle 4: rich warm interior glow behind glass mullions)
    p_warm = os.path.join(cache, "mk_ks040_glass_warm_interior.jpg")
    W, H = 256, 192
    im = Image.new("RGB", (W, H), (28, 22, 18))
    dr = ImageDraw.Draw(im)
    # Deep amber interior gradient bands + ceiling light strips + warm floor glow
    for y in range(H):
        fy = y / float(H - 1)
        # ceiling bright warm strip at top, mid amber interior, darker timber floor at bottom
        if fy < 0.16:
            col = (242, 206, 128)
        elif fy < 0.34:
            t_ = (fy - 0.16) / 0.18
            col = (int(232 - 38 * t_), int(184 - 44 * t_), int(98 - 32 * t_))
        elif fy < 0.74:
            t_ = (fy - 0.34) / 0.40
            col = (int(176 - 62 * t_), int(124 - 48 * t_), int(62 - 26 * t_))
        else:
            t_ = (fy - 0.74) / 0.26
            col = (int(112 - 54 * t_), int(76 - 38 * t_), int(40 - 20 * t_))
        dr.line([(0, y), (W, y)], fill=col)
    # Subtle warm backlight pillars & ceiling light coves
    for bx in (32, 128, 224):
        dr.rectangle([bx - 12, 24, bx + 12, H - 10], fill=(224, 168, 86))
        dr.rectangle([bx - 4, 30, bx + 4, H - 16], fill=(248, 214, 134))
    for cx_l in range(0, W, 64):
        dr.rectangle([cx_l + 6, 8, cx_l + 58, 22], fill=(255, 238, 178))
    _save_baseline_jpeg(im, p_warm, quality=86)
    _reg_proc("ShopSign_MesseWarmInterior", p_warm)

    # 9b. Warm backlit glazed curtain-wall pane texture (reflective glass exterior + glowing warm lobby inside)
    p_wglass = os.path.join(cache, "mk_ks040_glass_warm_pane.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (30, 40, 52))
    dr = ImageDraw.Draw(im)
    # Warm interior amber gradient seen through reflective glass (center brighter, edges deeper reflective blue)
    for y in range(H):
        fy = y / float(H - 1)
        # top row warm ceiling lights -> mid amber lobby -> warm floor reflection
        if fy < 0.15:
            base = (246, 212, 136)
        elif fy < 0.36:
            t_ = (fy - 0.15) / 0.21
            base = (int(236 - 32 * t_), int(186 - 42 * t_), int(102 - 34 * t_))
        elif fy < 0.74:
            t_ = (fy - 0.36) / 0.38
            base = (int(182 - 52 * t_), int(132 - 40 * t_), int(68 - 22 * t_))
        else:
            t_ = (fy - 0.74) / 0.26
            base = (int(124 - 64 * t_), int(84 - 46 * t_), int(42 - 24 * t_))
        dr.line([(0, y), (W, y)], fill=base)
    # Reflective cool-blue glass bands along left/right edges & diagonal sky reflection streak
    for x in range(W):
        fx = x / float(W - 1)
        edge = min(fx, 1.0 - fx)
        if edge < 0.18:
            alpha = (0.18 - edge) / 0.18
            for y in range(H):
                r0, g0, b0 = im.getpixel((x, y))
                nr = int(r0 * (1 - alpha * 0.72) + 28 * (alpha * 0.72))
                ng = int(g0 * (1 - alpha * 0.72) + 46 * (alpha * 0.72))
                nb = int(b0 * (1 - alpha * 0.72) + 62 * (alpha * 0.72))
                im.putpixel((x, y), (nr, ng, nb))
    dr = ImageDraw.Draw(im)
    # Diagonal reflective sheen streak across glass
    dr.polygon([(36, 0), (86, 0), (176, 170), (126, 170)], fill=(176, 198, 216))
    dr.polygon([(96, 0), (112, 0), (196, 160), (180, 160)], fill=(212, 224, 234))
    # Warm interior ceiling downlight row near top
    for lx_c in range(14, W, 36):
        dr.rectangle([lx_c, 8, lx_c + 20, 26], fill=(255, 242, 188))
    # Subtle interior lobby mullion/post silhouettes
    dr.rectangle([118, 40, 132, H - 8], fill=(96, 62, 30))
    dr.rectangle([118, 112, W - 8, 124], fill=(88, 58, 28))
    _save_baseline_jpeg(im, p_wglass, quality=86)
    _reg_proc("ShopSign_MesseWarmGlass", p_wglass)

    # 10. Crisp motorway overhead gantry signs (A49 north/south green/blue directional panels)
    for g_i, (g_txt, g_bg, g_fg) in enumerate((
        ("KASSEL-AUESTADION", (24, 92, 58), (246, 248, 252)),
        ("MESSE KASSEL   A49", (18, 68, 138), (248, 250, 253)),
        ("KASSEL-SUED", (24, 92, 58), (246, 248, 252)),
    ), start=1):
        p_gt = os.path.join(cache, f"mk_ks040_gantry_{g_i:02d}.jpg")
        W, H = 512, 128
        im = Image.new("RGB", (W, H), g_bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, W - 1, H - 1], outline=(244, 246, 250), width=6)
        dr.rectangle([10, H - 20, W - 11, H - 10], fill=(238, 242, 248))
        _draw_centered(dr, (16, 8, W - 16, H - 24), g_txt, _load_font(42), g_fg)
        _save_baseline_jpeg(im, p_gt, quality=86)
        _reg_proc(f"ShopSign_GANTRY_{g_i:02d}", p_gt)

    # 11. Blue Disabled Parking accessibility sign (white wheelchair/H symbol + text)
    p_dis = os.path.join(cache, "mk_ks040_disabled_bay.jpg")
    W, H = 192, 192
    im = Image.new("RGB", (W, H), (18, 74, 152))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(246, 248, 252), width=8)
    # crisp white wheelchair wheelchair-icon approximation: head circle + torso + wheel arc
    dr.ellipse([78, 26, 108, 56], fill=(248, 250, 253))
    dr.rectangle([84, 58, 104, 104], fill=(248, 250, 253))
    dr.ellipse([72, 82, 136, 146], outline=(248, 250, 253), width=11)
    dr.rectangle([96, 98, 132, 112], fill=(248, 250, 253))
    dr.rectangle([52, 152, 140, 166], fill=(248, 250, 253))
    _save_baseline_jpeg(im, p_dis, quality=88)
    _reg_proc("ShopSign_DISABLED_BAY", p_dis)

    # 12. Cycle 5: Bright silver-white modern exhibition hall cladding (Rothenbach-Halle 1:1 commons_08)
    p_bw = os.path.join(cache, "mk_ks040_clad_bright_white.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (218, 221, 226))
    dr = ImageDraw.Draw(im)
    # Clean horizontal composite panel courses + subtle vertical seams
    for y in range(0, H, 32):
        dr.line([(0, y), (W, y)], fill=(168, 172, 178), width=2)
        dr.line([(0, y + 2), (W, y + 2)], fill=(236, 238, 242), width=1)
    for x in range(0, W, 64):
        dr.line([(x, 0), (x, H)], fill=(184, 187, 192), width=1)
    _save_baseline_jpeg(im, p_bw, quality=84)
    _reg_proc("ShopSign_MesseCladBrightWhite", p_bw)

    # 13. Cycle 5: Modern blue-grey reflective glass curtain-wall pane (Rothenbach-Halle upper glazing & doors)
    p_gb = os.path.join(cache, "mk_ks040_glass_modern_blue.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (86, 106, 132))
    dr = ImageDraw.Draw(im)
    for y in range(H):
        fy = y / float(H - 1)
        # Bright sky reflection at top -> deep blue-slate interior reflection below
        rr = int(158 - 78 * fy)
        gg = int(182 - 78 * fy)
        bb = int(214 - 78 * fy)
        dr.line([(0, y), (W, y)], fill=(rr, gg, bb))
    # Subtle warm interior reflection glow in lower half + diagonal cloud sheen
    dr.rectangle([0, int(H * 0.58), W, H], fill=(64, 74, 88))
    dr.polygon([(28, 0), (84, 0), (184, H), (128, H)], fill=(116, 136, 160))
    dr.polygon([(98, 0), (118, 0), (212, H), (192, H)], fill=(142, 160, 182))
    # Faint warm lobby ceiling reflections behind glass
    for lx_c in range(18, W, 56):
        dr.rectangle([lx_c, int(H * 0.66), lx_c + 26, int(H * 0.72)], fill=(176, 158, 124))
    _save_baseline_jpeg(im, p_gb, quality=86)
    _reg_proc("ShopSign_MesseGlassBlue", p_gb)

    # 14. Cycle 5: Dark navy blue Rothenbach-Halle + Messe logo sign for silver corrugated side wall
    p_rhb = os.path.join(cache, "mk_ks040_sign_rothenbach_blue.jpg")
    W, H = 512, 112
    im = Image.new("RGB", (W, H), (18, 36, 92))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, W - 1, H - 1], outline=(198, 212, 236), width=4)
    dr.rectangle([12, 12, 90, H - 12], fill=(26, 74, 154))
    dr.rectangle([20, 20, 82, H - 20], outline=(242, 246, 252), width=3)
    _draw_centered(dr, (22, 24, 80, H - 24), "M", _load_font(38), (246, 249, 254))
    _draw_centered(dr, (98, 10, W - 16, H - 24), "Rothenbach-Halle", _load_font(42), (246, 248, 252))
    _draw_centered(dr, (98, H - 30, W - 16, H - 6), "MESSE KASSEL", _load_font(22), (174, 196, 232))
    _save_baseline_jpeg(im, p_rhb, quality=88)
    _reg_proc("ShopSign_ROTHENBACH_HALLE_BLUE", p_rhb)

    # 15. Cycle 5: Wide warm-grey interlocking Betonpflaster forecourt texture (matches commons_08 plaza)
    p_bp = os.path.join(cache, "mk_ks040_betonpflaster.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (198, 190, 175))
    dr = ImageDraw.Draw(im)
    rng_p = random.Random(505)
    bw, bh = 64, 32
    for row in range(0, H // bh):
        off_x = (bw // 2) if (row % 2 == 1) else 0
        for col in range(-1, W // bw + 1):
            x0 = col * bw + off_x
            y0 = row * bh
            tint = rng_p.randint(-10, 10)
            col_rgb = (204 + tint, 196 + tint, 181 + tint)
            dr.rectangle([x0 + 1, y0 + 1, x0 + bw - 2, y0 + bh - 2], fill=col_rgb)
            dr.line([(x0, y0), (x0 + bw, y0)], fill=(118, 114, 105), width=2)
            dr.line([(x0, y0), (x0, y0 + bh)], fill=(122, 118, 109), width=2)
    _save_baseline_jpeg(im, p_bp, quality=82)
    _reg_proc("ShopSign_BetonpflasterWarm", p_bp)

    # 15b. Cycle 5: Giesewiesen warm golden-ochre arable meadow texture (real commons_05 foreground field)
    p_mw = os.path.join(cache, "mk_ks040_meadow_arable_warm.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (182, 158, 84))
    dr = ImageDraw.Draw(im)
    rng_m = random.Random(0x515)
    # broad mottled field patches (olive green vs golden straw)
    for _ in range(26):
        cx_m = rng_m.randint(0, W); cy_m = rng_m.randint(0, H)
        rx_m = rng_m.randint(14, 46); ry_m = rng_m.randint(8, 24)
        col_m = rng_m.choice([(154, 150, 72), (192, 164, 86), (136, 138, 66), (206, 178, 98), (120, 128, 60)])
        dr.ellipse([cx_m - rx_m, cy_m - ry_m, cx_m + rx_m, cy_m + ry_m], fill=col_m)
    # faint cultivated swath lines (field rows) + thousands of gaussian-blurred straw/grass dabs
    for k in range(7):
        y_r = 16 + k * 36
        dr.line([(0, y_r), (W, y_r + 6)], fill=(128, 118, 70), width=2)
    for _ in range(2600):
        x_d = rng_m.randint(0, W - 1); y_d = rng_m.randint(0, H - 1)
        t_d = rng_m.random()
        if t_d < 0.45:
            col_d = (206, 178, 96)
        elif t_d < 0.75:
            col_d = (112, 128, 58)
        elif t_d < 0.92:
            col_d = (166, 142, 74)
        else:
            col_d = (218, 194, 112)
        dr.line([(x_d, y_d), (x_d + rng_m.randint(-1, 1), y_d - rng_m.randint(2, 5))], fill=col_d, width=1)
    # gentle horizontal luminance drift so tiling reads like a real sloping field
    for y in range(H):
        f = y / float(H - 1)
        if f < 0.5:
            alpha = 0.10 * (0.5 - f) * 2
            if alpha > 0.01:
                ov = Image.new("RGB", (W, 1), (186, 168, 106))
                row = Image.blend(im.crop((0, y, W, y + 1)), ov, alpha)
                im.paste(row, (0, y))
    _save_baseline_jpeg(im, p_mw, quality=80)
    _reg_proc("ShopSign_MeadowArableWarm", p_mw)

    # 15c. Cycle 6: second two-tone arable field texture — drier olive-gold / green-gold pasture swath
    p_mo = os.path.join(cache, "mk_ks040_meadow_olive_warm.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (162, 158, 74))
    dr = ImageDraw.Draw(im)
    rng_o = random.Random(0x616)
    for _ in range(26):
        cx_o = rng_o.randint(0, W); cy_o = rng_o.randint(0, H)
        rx_o = rng_o.randint(14, 46); ry_o = rng_o.randint(8, 24)
        col_o = rng_o.choice([(148, 152, 68), (176, 166, 78), (128, 140, 60), (184, 172, 92), (118, 132, 56)])
        dr.ellipse([cx_o - rx_o, cy_o - ry_o, cx_o + rx_o, cy_o + ry_o], fill=col_o)
    for k in range(7):
        y_r = 14 + k * 36
        dr.line([(0, y_r), (W, y_r + 5)], fill=(136, 136, 64), width=2)
    for _ in range(2600):
        x_d = rng_o.randint(0, W - 1); y_d = rng_o.randint(0, H - 1)
        t_d = rng_o.random()
        if t_d < 0.45:
            col_d = (190, 176, 84)
        elif t_d < 0.75:
            col_d = (112, 134, 56)
        elif t_d < 0.92:
            col_d = (154, 146, 64)
        else:
            col_d = (204, 190, 100)
        dr.line([(x_d, y_d), (x_d + rng_o.randint(-1, 1), y_d - rng_o.randint(2, 5))], fill=col_d, width=1)
    _save_baseline_jpeg(im, p_mo, quality=80)
    _reg_proc("ShopSign_MeadowOliveWarm", p_mo)

    # 16. Cycle 5: Bright silver-white standing-seam aluminum cladding (Rothenbach-Halle gable tympanum & fascia)
    p_ar = os.path.join(cache, "mk_ks040_alum_rib.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (196, 208, 222))
    dr = ImageDraw.Draw(im)
    for x in range(0, W, 16):
        dr.line([(x, 0), (x, H)], fill=(128, 142, 162), width=3)
        dr.line([(x + 3, 0), (x + 3, H)], fill=(226, 235, 246), width=2)
        dr.line([(x + 8, 0), (x + 8, H)], fill=(184, 198, 214), width=1)
    for y in (0, 128):
        dr.line([(0, y), (W, y)], fill=(116, 128, 146), width=1)
    _save_baseline_jpeg(im, p_ar, quality=84)
    _reg_proc("ShopSign_MesseAlumRib", p_ar)

    # 17. Cycle 5: Pale blue-grey standing-seam metal roof (Rothenbach-Halle shallow gable roof)
    p_rs = os.path.join(cache, "mk_ks040_roof_seam.jpg")
    W, H = 256, 256
    im = Image.new("RGB", (W, H), (206, 214, 224))
    dr = ImageDraw.Draw(im)
    for x in range(0, W, 16):
        dr.line([(x, 0), (x, H)], fill=(150, 162, 178), width=3)
        dr.line([(x + 3, 0), (x + 3, H)], fill=(214, 222, 232), width=2)
    # subtle diagonal sky sheen bands
    dr.polygon([(30, 0), (74, 0), (170, H), (126, H)], fill=(184, 198, 216))
    dr.polygon([(150, 0), (166, 0), (262, H), (246, H)], fill=(154, 168, 188))
    for y in (0, 128):
        dr.line([(0, y), (W, y)], fill=(118, 130, 148), width=1)
    _save_baseline_jpeg(im, p_rs, quality=84)
    _reg_proc("ShopSign_MesseRoofSeam", p_rs)

    # 18. Cycle 5: Blue "Rothenbach-Halle" + Messe square logo wall lettering on silver-grey corrugated wing
    p_rwt = os.path.join(cache, "mk_ks040_sign_rothenbach_walltext.jpg")
    W, H = 512, 384
    im = Image.new("RGB", (W, H), (172, 182, 194))
    dr = ImageDraw.Draw(im)
    # faint vertical corrugation bars matching wing cladding
    for x in range(0, W, 12):
        dr.line([(x, 0), (x, H)], fill=(156, 166, 180), width=1)
        dr.line([(x + 5, 0), (x + 5, H)], fill=(186, 196, 208), width=1)
    # LARGE deep-blue two-line Rothenbach-Halle lettering (fills the wing quad, photo-scale)
    _draw_centered(dr, (4, 6, W - 4, 172), "Rothenbach-", _load_font(92), (10, 48, 140))
    _draw_centered(dr, (4, 150, W - 4, 300), "Halle", _load_font(116), (10, 48, 140))
    # blue square Messe logo + wordmark beneath lettering
    dr.rectangle([150, 302, 222, 374], fill=(10, 48, 140))
    dr.rectangle([162, 314, 210, 362], outline=(244, 247, 252), width=5)
    _draw_centered(dr, (162, 312, 210, 362), "M", _load_font(44), (246, 249, 254))
    _draw_centered(dr, (232, 306, 470, 372), "MESSE KASSEL", _load_font(40), (10, 48, 140))
    _save_baseline_jpeg(im, p_rwt, quality=88)
    _reg_proc("ShopSign_ROTHENBACH_WALLTEXT", p_rwt)


# ==============================================================================
# Geometry helpers with guaranteed outward normals & exact UV mapping
# ==============================================================================

def _add_quad_out(
    sc: MapScene,
    p0_w: tuple[float, float, float],
    p1_w: tuple[float, float, float],
    p2_w: tuple[float, float, float],
    p3_w: tuple[float, float, float],
    mat: str,
    n_hint_w: tuple[float, float, float],
    uv_scale: float | None = None,
    uvs: list[tuple[float, float]] | None = None,
) -> None:
    """Add world-space quad with normal oriented along world hint n_hint_w."""
    pts = [sc.to_local(*p) for p in (p0_w, p1_w, p2_w, p3_w)]
    hl = (n_hint_w[0], -n_hint_w[2], n_hint_w[1])
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * hl[0] + ny * hl[1] + nz * hl[2] < 0.0:
        pts = [pts[0], pts[3], pts[2], pts[1]]
        if uvs is not None:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    if uvs is None:
        u0 = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
        du = math.sqrt((pts[1][0] - pts[0][0]) ** 2 + (pts[1][1] - pts[0][1]) ** 2 + (pts[1][2] - pts[0][2]) ** 2) * u0
        dv = math.sqrt((pts[3][0] - pts[0][0]) ** 2 + (pts[3][1] - pts[0][1]) ** 2 + (pts[3][2] - pts[0][2]) ** 2) * u0
        uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _add_tri_out(
    sc: MapScene,
    p0_w: tuple[float, float, float],
    p1_w: tuple[float, float, float],
    p2_w: tuple[float, float, float],
    mat: str,
    n_hint_w: tuple[float, float, float],
    uv_scale: float | None = None,
) -> None:
    pts = [sc.to_local(*p) for p in (p0_w, p1_w, p2_w)]
    hl = (n_hint_w[0], -n_hint_w[2], n_hint_w[1])
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    e2 = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * hl[0] + ny * hl[1] + nz * hl[2] < 0.0:
        pts = [pts[0], pts[2], pts[1]]
    u0 = float(uv_scale) if uv_scale is not None else (1.0 / sc.mesh.uv_meters)
    du = math.sqrt((pts[1][0] - pts[0][0]) ** 2 + (pts[1][1] - pts[0][1]) ** 2 + (pts[1][2] - pts[0][2]) ** 2) * u0
    dv = math.sqrt((pts[2][0] - pts[0][0]) ** 2 + (pts[2][1] - pts[0][1]) ** 2 + (pts[2][2] - pts[0][2]) ** 2) * u0
    idxs = [sc.mesh.add_vert(*p) for p in pts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du * 0.5, dv)], smooth=False)


def _add_sign_quad_out(
    sc: MapScene,
    p0_w: tuple[float, float, float],
    p1_w: tuple[float, float, float],
    p2_w: tuple[float, float, float],
    p3_w: tuple[float, float, float],
    mat: str,
    n_hint_w: tuple[float, float, float],
) -> None:
    """Emit a 0..1 UV sign quad guaranteed readable left-to-right & normal along n_hint_w."""
    l0, l1, l2, l3 = [sc.to_local(*p) for p in (p0_w, p1_w, p2_w, p3_w)]
    hl = (n_hint_w[0], -n_hint_w[2], n_hint_w[1])
    e1 = (l1[0] - l0[0], l1[1] - l0[1], l1[2] - l0[2])
    e2 = (l2[0] - l0[0], l2[1] - l0[1], l2[2] - l0[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if nx * hl[0] + ny * hl[1] + nz * hl[2] < 0.0:
        l0, l1, l2, l3 = l0, l3, l2, l1
        uvs = [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
    # Ensure U increases to viewer's right: right_local = (-hl) x (0,0,1) = (-hl[1], hl[0], 0)
    rl_x, rl_y = -hl[1], hl[0]
    if (l1[0] - l0[0]) * rl_x + (l1[1] - l0[1]) * rl_y < 0.0:
        l0, l1, l2, l3 = l1, l0, l3, l2
        uvs = [(1.0 - u, v) for u, v in uvs]
    idxs = [sc.mesh.add_vert(*p) for p in (l0, l1, l2, l3)]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _add_box_w(sc: MapScene, p0_w: tuple[float, float, float], p1_w: tuple[float, float, float], mat: str, uv_scale: float | None = None) -> None:
    l0 = sc.to_local(*p0_w)
    l1 = sc.to_local(*p1_w)
    pmin = (min(l0[0], l1[0]), min(l0[1], l1[1]), min(l0[2], l1[2]))
    pmax = (max(l0[0], l1[0]), max(l0[1], l1[1]), max(l0[2], l1[2]))
    sc.mesh.add_box_world(pmin, pmax, mat, uv_scale=uv_scale)


def _add_box_rot(sc: MapScene, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, yaw_rad: float, mat: str, uv_scale: float | None = None) -> None:
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx: float, ly: float, lz: float):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz)
    b1 = w2l(hx, -hy, -hz)
    b2 = w2l(hx, -hy, hz)
    b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz)
    t1 = w2l(hx, hy, -hz)
    t2 = w2l(hx, hy, hz)
    t3 = w2l(-hx, hy, hz)
    sc.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale, force_up=True)
    sc.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    sc.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _add_gable_prism(sc: MapScene, cx: float, base_y: float, cz: float, length: float, width: float, height: float, yaw_rad: float, mat: str) -> None:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hl, hw = length * 0.5, width * 0.5

    def w2l(lx: float, ly: float, lz: float):
        wx = cx + lx * c + lz * s
        wz = cz - lx * s + lz * c
        return sc.to_local(wx, base_y + ly, wz)

    e_nw = w2l(-hl, 0.0, -hw)
    e_ne = w2l(hl, 0.0, -hw)
    e_se = w2l(hl, 0.0, hw)
    e_sw = w2l(-hl, 0.0, hw)
    r_w = w2l(-hl, height, 0.0)
    r_e = w2l(hl, height, 0.0)
    sc.mesh.add_quad_auto_uv(e_nw, e_ne, r_e, r_w, mat, uv_scale=0.35, force_up=True)
    sc.mesh.add_quad_auto_uv(e_se, e_sw, r_w, r_e, mat, uv_scale=0.35, force_up=True)
    sc.mesh.add_tri_world(e_ne, e_se, r_e, mat)
    sc.mesh.add_tri_world(e_sw, e_nw, r_w, mat)


# ==============================================================================
# Exact multi-vertex hall polygon builder (plinth, walls, ribs, clerestory, roof)
# ==============================================================================

def _clean_poly_for_asphalt(probe: MapScene, poly: list[list[float]], min_seg: float = 1.2, max_nudge: float = 5.0) -> list[list[float]]:
    """Remove duplicate/closing vertices, subdivide long edges near FSB asphalt, and nudge inward until finely clear."""
    out: list[list[float]] = []
    for p in poly:
        x, z = float(p[0]), float(p[1])
        if not out or math.hypot(x - out[-1][0], z - out[-1][1]) > min_seg:
            out.append([x, z])
    if len(out) > 2 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= min_seg:
        out.pop()
    cx = sum(p[0] for p in out) / len(out)
    cz = sum(p[1] for p in out) / len(out)

    def edge_map(pts: list[list[float]]) -> list[tuple[int, bool]]:
        """Return list of (edge_idx, has_asphalt) sampling every 1.2m (plus endpoints)."""
        res = []
        n = len(pts)
        for i in range(n):
            x0, z0 = pts[i]
            x1, z1 = pts[(i + 1) % n]
            L = math.hypot(x1 - x0, z1 - z0)
            ns = max(4, int(math.ceil(L / 1.2)))
            hit = probe.is_asphalt(x0, z0) or probe.is_asphalt(x1, z1)
            if not hit:
                for k in range(1, ns):
                    t = k / ns
                    if probe.is_asphalt(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t):
                        hit = True
                        break
            res.append((i, hit))
        return res

    # Subdivide any long edge (>16m) that has a partial asphalt hit so local nudges can bend cleanly around it
    for _pass in range(3):
        changed = False
        n = len(out)
        new_out: list[list[float]] = []
        for i in range(n):
            p0 = out[i]
            p1 = out[(i + 1) % n]
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            ns = max(4, int(math.ceil(L / 1.2)))
            xs = [k / ns for k in range(1, ns) if probe.is_asphalt(p0[0] + (p1[0] - p0[0]) * k / ns, p0[1] + (p1[1] - p0[1]) * k / ns)]
            if L > 14.0 and xs:
                # Split into 3 sub-edges at 1/3 and 2/3 (or midway between min/max hit)
                tm = 0.5 * (min(xs) + max(xs))
                new_out.append(p0)
                new_out.append([p0[0] + (p1[0] - p0[0]) * tm, p0[1] + (p1[1] - p0[1]) * tm])
                changed = True
            else:
                new_out.append(p0)
        out = new_out
        if not changed:
            break

    # Iteratively nudge vertices of asphalt-hitting edges perpendicular inward (away from road)
    for _ in range(120):
        n = len(out)
        cx = sum(p[0] for p in out) / n
        cz = sum(p[1] for p in out) / n
        bad_idx: list[int] = []
        for i in range(n):
            x0, z0 = out[i]
            x1, z1 = out[(i + 1) % n]
            L = math.hypot(x1 - x0, z1 - z0)
            if L < 0.05:
                continue
            ns = max(4, int(math.ceil(L / 0.6)))
            hit = probe.is_asphalt(x0, z0) or probe.is_asphalt(x1, z1)
            if not hit:
                for k in range(1, ns):
                    t = k / ns
                    if probe.is_asphalt(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t):
                        hit = True
                        break
            if hit:
                bad_idx.append(i)
        if not bad_idx:
            break
        # Subdivide any long bad edge once so it can bend cleanly around the road corridor
        big_i = next((i for i in bad_idx if math.hypot(out[(i + 1) % n][0] - out[i][0], out[(i + 1) % n][1] - out[i][1]) > 14.0), None)
        if big_i is not None:
            x0, z0 = out[big_i]
            x1, z1 = out[(big_i + 1) % n]
            # Find span of hit samples along this edge and split at its midpoint
            L = math.hypot(x1 - x0, z1 - z0)
            ns = max(4, int(math.ceil(L / 0.6)))
            xs = [k / ns for k in range(1, ns) if probe.is_asphalt(x0 + (x1 - x0) * k / ns, z0 + (z1 - z0) * k / ns)]
            tm = 0.5 * (min(xs) + max(xs)) if xs else 0.5
            out.insert(big_i + 1, [x0 + (x1 - x0) * tm, z0 + (z1 - z0) * tm])
            continue
        # Nudge both endpoints of all bad edges inward along edge normal (dedup vertices)
        moved: set[int] = set()
        for i in bad_idx:
            x0, z0 = out[i]
            x1, z1 = out[(i + 1) % n]
            L = math.hypot(x1 - x0, z1 - z0) or 1.0
            nx = (z1 - z0) / L
            nz = -(x1 - x0) / L
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            if (cx - mx) * nx + (cz - mz) * nz < 0.0:
                nx, nz = -nx, -nz
            for j in (i, (i + 1) % n):
                if j in moved:
                    continue
                moved.add(j)
                out[j][0] += nx * 0.40
                out[j][1] += nz * 0.40
    return out


def _poly_outward_normal(poly: list[list[float]], i: int) -> tuple[float, float, float]:
    """Return unit outward normal (nx, nz, length) of polygon edge i."""
    n = len(poly)
    x0, z0 = poly[i]
    x1, z1 = poly[(i + 1) % n]
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = dz / L, -dx / L
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    if (mx - cx) * nx + (mz - cz) * nz < 0.0:
        nx, nz = -nx, -nz
    return nx, nz, L


def _add_gable_poly_roof(
    sc: MapScene,
    poly: list[list[float]],
    eave_y: float,
    roof_h: float,
    axis_deg: float,
    roof_mat: str,
    gable_mat: str,
    ridge_frac: float = 0.5,
    roof_h_start: float | None = None,
    roof_h_end: float | None = None,
) -> tuple[float, tuple[float, float], tuple[float, float]]:
    """Watertight gable roof over arbitrary polygon along ridge axis (CW/CCW world XZ).

    Returns (v_span, (cx, cz), (ux, uz)) for placing roof monitors/skylights.
    """
    ax = math.radians(axis_deg)
    ux, uz = math.cos(ax), math.sin(ax)
    vx, vz = -uz, ux
    n = len(poly)
    pus = [p[0] * ux + p[1] * uz for p in poly]
    pvs = [p[0] * vx + p[1] * vz for p in poly]
    u_min, u_max = min(pus), max(pus)
    v_min, v_max = min(pvs), max(pvs)
    v_mid = v_min + (v_max - v_min) * ridge_frac

    def ridge_pt(u_val: float, h_add: float) -> tuple[float, float, float]:
        t = (u_val - u_min) / max(1e-5, (u_max - u_min))
        yr = eave_y + h_add
        return (u_val * ux + v_mid * vx, yr, u_val * uz + v_mid * vz)

    def ridge_height(u_val: float) -> float:
        t = max(0.0, min(1.0, (u_val - u_min) / max(1e-5, (u_max - u_min))))
        hs = roof_h if roof_h_start is None else roof_h_start
        he = roof_h if roof_h_end is None else roof_h_end
        return hs + (he - hs) * t

    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n

    for i in range(n):
        pa = poly[i]
        pb = poly[(i + 1) % n]
        pva = pa[0] * vx + pa[1] * vz - v_mid
        pvb = pb[0] * vx + pb[1] * vz - v_mid
        sub_edges: list[tuple[list[float], list[float], bool]] = []
        if (pva <= 0.0 and pvb > 0.0) or (pva > 0.0 and pvb <= 0.0):
            t = -pva / (pvb - pva)
            pm = [pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t]
            sub_edges.append((pa, pm, pva <= 0.0))
            sub_edges.append((pm, pb, pvb <= 0.0))
        else:
            sub_edges.append((pa, pb, 0.5 * (pva + pvb) <= 0.0))

        for q0, q1, side_neg in sub_edges:
            L_sub = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
            if L_sub < 0.2:
                continue
            # Outward 2D edge normal (away from polygon centroid)
            mx, mz = 0.5 * (q0[0] + q1[0]), 0.5 * (q0[1] + q1[1])
            dx, dz = q1[0] - q0[0], q1[1] - q0[1]
            nx2, nz2 = dz / L_sub, -dx / L_sub
            if (mx - cx) * nx2 + (mz - cz) * nz2 < 0.0:
                nx2, nz2 = -nx2, -nz2
            # Determine if this sub-edge is mostly along ridge (eave -> roof) or across (gable end)
            du_edge = abs((q1[0] - q0[0]) * ux + (q1[1] - q0[1]) * uz)
            dv_edge = abs((q1[0] - q0[0]) * vx + (q1[1] - q0[1]) * vz)
            is_gable_end = dv_edge > du_edge * 1.15
            mat = gable_mat if is_gable_end else roof_mat
            u0 = q0[0] * ux + q0[1] * uz
            u1 = q1[0] * ux + q1[1] * uz
            r0 = ridge_pt(u0, ridge_height(u0))
            r1 = ridge_pt(u1, ridge_height(u1))
            p0_top = (q0[0], eave_y, q0[1])
            p1_top = (q1[0], eave_y, q1[1])
            # Hint normal: outward horizontal + up (steeper for gable ends)
            sy = 0.25 if is_gable_end else 0.75
            hint = (nx2, sy, nz2)
            if math.hypot(r1[0] - r0[0], r1[2] - r0[2]) < 0.15:
                _add_tri_out(sc, p0_top, p1_top, r0, mat, hint, uv_scale=0.35)
            else:
                _add_quad_out(sc, p0_top, p1_top, r1, r0, mat, hint, uv_scale=0.35)

    return (v_max - v_min, (cx, cz), (ux, uz))


def _add_poly_building(
    sc: MapScene,
    probe: MapScene,
    poly_in: list[list[float]],
    height_m: float,
    wall_mat: str,
    roof_mat: str,
    gable_mat: str,
    roof_h: float = 2.2,
    axis_deg: float = 80.0,
    rib_spacing: float = 3.4,
    with_ribs: bool = True,
    with_clerestory: bool = True,
    ridge_frac: float = 0.5,
    roof_h_start: float | None = None,
    roof_h_end: float | None = None,
    bld_name: str = "hall",
    roof_type: str = "gable",
    collision_inset: float = 1.0,
    collision_shift: tuple[float, float] = (0.0, 0.0),
) -> dict:
    """Build exact multi-vertex polygon hall with buried skirt, plinth, corrugated walls, ribs, clerestory, roof."""
    poly = _clean_poly_for_asphalt(probe, poly_in)
    n = len(poly)
    # Grounding: min live ground over vertices + centroid
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    gy_min = probe.ground_y(cx, cz)
    for px, pz in poly:
        gy_min = min(gy_min, probe.ground_y(px, pz))
    y_base = gy_min - 1.8
    plinth_h = 0.65
    plinth_top = gy_min + plinth_h
    eave_h = max(3.2, float(height_m) - roof_h)
    eave_y = plinth_top + (eave_h - plinth_h)

    for i in range(n):
        nx, nz, L = _poly_outward_normal(poly, i)
        p0 = poly[i]
        p1 = poly[(i + 1) % n]
        hint = (nx, 0.0, nz)
        # Outward offsets clamped to 0 when near GM_ASPHALT (guarantees 0 road_hits)
        plinth_os = 0.03 if not (
            probe.is_asphalt(p0[0] + nx * 0.14, p0[1] + nz * 0.14)
            or probe.is_asphalt(p1[0] + nx * 0.14, p1[1] + nz * 0.14)
        ) else 0.0
        # Buried plinth band
        p0b = (p0[0] + nx * plinth_os, y_base, p0[1] + nz * plinth_os)
        p1b = (p1[0] + nx * plinth_os, y_base, p1[1] + nz * plinth_os)
        p0p = (p0[0] + nx * plinth_os, plinth_top, p0[1] + nz * plinth_os)
        p1p = (p1[0] + nx * plinth_os, plinth_top, p1[1] + nz * plinth_os)
        _add_quad_out(sc, p0b, p1b, p1p, p0p, "concrete_conc", hint, uv_scale=0.45)
        # Main corrugated wall band
        p0t = (p0[0], eave_y, p0[1])
        p1t = (p1[0], eave_y, p1[1])
        _add_quad_out(sc, p0p, p1p, p1t, p0t, wall_mat, hint, uv_scale=0.42)
        # Eave gutter / roof edge trim band
        gt_os = 0.09 if not (
            probe.is_asphalt(p0[0] + nx * 0.20, p0[1] + nz * 0.20)
            or probe.is_asphalt(p1[0] + nx * 0.20, p1[1] + nz * 0.20)
        ) else 0.0
        p0g = (p0[0] + nx * gt_os, eave_y - 0.22, p0[1] + nz * gt_os)
        p1g = (p1[0] + nx * gt_os, eave_y - 0.22, p1[1] + nz * gt_os)
        p0gu = (p0[0] + nx * gt_os, eave_y + 0.06, p0[1] + nz * gt_os)
        p1gu = (p1[0] + nx * gt_os, eave_y + 0.06, p1[1] + nz * gt_os)
        _add_quad_out(sc, p0g, p1g, p1gu, p0gu, "MesseSteelFrameDE", hint, uv_scale=0.4)

        # 3D vertical corrugated ribs (projecting 0.13m outward, skipped if projection touches asphalt)
        if with_ribs and L >= 6.0:
            tx, tz = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            n_ribs = max(2, int(round(L / rib_spacing)))
            for k in range(n_ribs):
                u = (k + 0.5) * L / n_ribs
                rx = p0[0] + tx * u
                rz = p0[1] + tz * u
                rw = 0.11
                rd = 0.13
                bx0, bz0 = rx - tx * rw, rz - tz * rw
                bx1, bz1 = rx + tx * rw, rz + tz * rw
                fx0, fz0 = bx0 + nx * rd, bz0 + nz * rd
                fx1, fz1 = bx1 + nx * rd, bz1 + nz * rd
                if (
                    probe.is_asphalt(rx + nx * 0.35, rz + nz * 0.35)
                    or probe.is_asphalt(fx0, fz0)
                    or probe.is_asphalt(fx1, fz1)
                ):
                    continue
                # Front face of rib
                _add_quad_out(
                    sc,
                    (fx0, plinth_top, fz0), (fx1, plinth_top, fz1),
                    (fx1, eave_y - 0.12, fz1), (fx0, eave_y - 0.12, fz0),
                    wall_mat, hint, uv_scale=0.42,
                )
                # Two side faces of rib
                _add_quad_out(
                    sc,
                    (bx0, plinth_top, bz0), (fx0, plinth_top, fz0),
                    (fx0, eave_y - 0.12, fz0), (bx0, eave_y - 0.12, bz0),
                    wall_mat, (-tx, 0.0, -tz), uv_scale=0.42,
                )
                _add_quad_out(
                    sc,
                    (fx1, plinth_top, fz1), (bx1, plinth_top, bz1),
                    (bx1, eave_y - 0.12, bz1), (fx1, eave_y - 0.12, fz1),
                    wall_mat, (tx, 0.0, tz), uv_scale=0.42,
                )

        # Upper clerestory ribbon glazing band (THA7WindowAtlasDE)
        if with_clerestory and L >= 15.0 and (eave_y - plinth_top) >= 6.0:
            cy0 = eave_y - 2.65
            cy1 = eave_y - 1.30
            n_bays = max(2, int(L / 7.5))
            margin = 1.4
            usable = max(2.0, L - 2.0 * margin)
            bay_w = usable / n_bays
            tx, tz = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            for bi in range(n_bays):
                u0 = margin + bi * bay_w + 0.35
                u1 = margin + (bi + 1) * bay_w - 0.35
                if u1 - u0 < 0.9:
                    continue
                # Dark steel frame slightly proud
                d_f = 0.05
                _add_quad_out(
                    sc,
                    (p0[0] + tx * u0 + nx * d_f, cy0 - 0.10, p0[1] + tz * u0 + nz * d_f),
                    (p0[0] + tx * u1 + nx * d_f, cy0 - 0.10, p0[1] + tz * u1 + nz * d_f),
                    (p0[0] + tx * u1 + nx * d_f, cy1 + 0.10, p0[1] + tz * u1 + nz * d_f),
                    (p0[0] + tx * u0 + nx * d_f, cy1 + 0.10, p0[1] + tz * u0 + nz * d_f),
                    "MesseSteelFrameDE", hint, uv_scale=0.5,
                )
                # Reflective glass pane slightly prouder
                d_g = 0.075
                _add_quad_out(
                    sc,
                    (p0[0] + tx * u0 + nx * d_g, cy0, p0[1] + tz * u0 + nz * d_g),
                    (p0[0] + tx * u1 + nx * d_g, cy0, p0[1] + tz * u1 + nz * d_g),
                    (p0[0] + tx * u1 + nx * d_g, cy1, p0[1] + tz * u1 + nz * d_g),
                    (p0[0] + tx * u0 + nx * d_g, cy1, p0[1] + tz * u0 + nz * d_g),
                    "THA7WindowAtlasDE", hint, uv_scale=0.45,
                )

    roof_info = {"eave_y": eave_y, "gy_min": gy_min, "eave_h": eave_h}
    if roof_type == "gable":
        v_span, (rcx, rcz), (ux, uz) = _add_gable_poly_roof(
            sc, poly, eave_y, roof_h, axis_deg, roof_mat, gable_mat,
            ridge_frac=ridge_frac, roof_h_start=roof_h_start, roof_h_end=roof_h_end,
        )
        roof_info.update({
            "cx": rcx, "cz": rcz, "ux": ux, "uz": uz,
            "v_span": v_span, "ridge_y": eave_y + roof_h,
        })
    else:
        # Flat roof with parapet + deck
        top_y = eave_y + 0.50
        cx_m = sum(p[0] for p in poly) / n
        cz_m = sum(p[1] for p in poly) / n
        for i in range(n):
            nx, nz, L = _poly_outward_normal(poly, i)
            p0, p1 = poly[i], poly[(i + 1) % n]
            hint = (nx, 0.0, nz)
            _add_quad_out(
                sc,
                (p0[0], eave_y, p0[1]), (p1[0], eave_y, p1[1]),
                (p1[0] + nx * 0.14, top_y, p1[1] + nz * 0.14),
                (p0[0] + nx * 0.14, top_y, p0[1] + nz * 0.14),
                wall_mat, hint, uv_scale=0.45,
            )
            _add_quad_out(
                sc,
                (p0[0] + nx * 0.14, top_y, p0[1] + nz * 0.14),
                (p1[0] + nx * 0.14, top_y, p1[1] + nz * 0.14),
                (p1[0], top_y, p1[1]), (p0[0], top_y, p0[1]),
                "granite_de", (0.0, 1.0, 0.0), uv_scale=0.4,
            )
        # Fan roof deck
        c_idx_w = (cx_m, eave_y + 0.14, cz_m)
        for i in range(n):
            p0, p1 = poly[i], poly[(i + 1) % n]
            _add_tri_out(
                sc,
                c_idx_w, (p0[0], eave_y + 0.14, p0[1]), (p1[0], eave_y + 0.14, p1[1]),
                "concrete_conc", (0.0, 1.0, 0.0), uv_scale=0.35,
            )
        roof_info.update({"cx": cx_m, "cz": cz_m, "ux": math.cos(math.radians(axis_deg)), "uz": math.sin(math.radians(axis_deg)), "v_span": 30.0, "ridge_y": top_y})

    # Collision box (OBB, footprint_xz attached so masks clip cleanly)
    corners, m = kbk.oriented_rect_from_poly(poly)
    sc.register_collision_box(
        bld_name,
        "building",
        m["cx"] + collision_shift[0], m["cz"] + collision_shift[1],
        m["length"] * collision_inset, m["width"] * collision_inset,
        math.degrees(m["yaw_rad"]),
        gy_min, float(height_m),
        footprint_xz=poly,
    )
    return roof_info


def _add_roof_skylights_and_monitor(
    sc: MapScene,
    rinfo: dict,
    axis_deg: float,
    roof_mat: str = "MesseCladCharcDE",
    monitor_len_frac: float = 0.72,
    monitor_w_frac: float = 0.34,
    monitor_h: float = 1.75,
    with_skylight_rows: bool = True,
    roof_h: float = 5.0,
) -> None:
    """Add ridge clerestory monitor, parallel glass skylight strips and HVAC units on a gabled hall."""
    cx, cz = rinfo["cx"], rinfo["cz"]
    ux, uz = rinfo["ux"], rinfo["uz"]
    vx, vz = -uz, ux
    v_span = rinfo["v_span"]
    ridge_y = rinfo["ridge_y"]
    eave_y = rinfo["eave_y"]
    yaw_rad = math.atan2(-uz, ux)

    # Estimate hall length along ridge from v_span aspect (approx typical 45-75m; use polygon span if passed)
    # Use conservative monitor length scaled by v_span
    mon_len = max(18.0, v_span * monitor_len_frac * 1.35)
    mon_w = max(5.0, v_span * monitor_w_frac * 0.62)

    # 1. Main ridge monitor (dark steel prism + glass side strips)
    _add_gable_prism(sc, cx, ridge_y - 0.15, cz, mon_len, mon_w, monitor_h, yaw_rad, roof_mat)
    # Glass skylight strips along monitor flanks
    for sgn in (-1.0, 1.0):
        off = mon_w * 0.52 * sgn
        mx = cx + vx * off
        mz = cz + vz * off
        _add_box_rot(sc, mx, ridge_y + 0.55, mz, mon_len * 0.86, 0.72, 0.16, yaw_rad, "MesseGlassCanopyDE", uv_scale=0.5)

    # 2. Cross HVAC / exhaust units on ridge flanks
    for frac in (-0.30, 0.30):
        lx = mon_len * frac
        wx = cx + ux * lx
        wz = cz + uz * lx
        _add_box_rot(sc, wx, ridge_y + 0.85, wz, 3.8, 1.05, 2.4, yaw_rad, "MesseCladSilverDE", uv_scale=0.4)

    # 3. Parallel roof-slope glass skylight strip arrays
    if with_skylight_rows and v_span > 20.0:
        n_strips = max(4, int(mon_len * 0.72 / 7.2))
        strip_len = 4.6
        for sgn in (-1.0, 1.0):
            v_off_frac = 0.44 * sgn
            v_pos = v_off_frac * v_span * 0.55  # fraction of half-span (~0.97m..)
            # Height on roof slope (linear from ridge at v=0 to eave at |v|=v_span*0.5)
            frac_v = min(0.82, abs(v_pos) / max(1.0, v_span * 0.5))
            sy = ridge_y - roof_h * frac_v + 0.18
            px = cx + vx * v_pos
            pz = cz + vz * v_pos
            for k in range(n_strips):
                t = (k + 0.5) / n_strips - 0.5
                sx = px + ux * (t * mon_len * 1.05)
                sz = pz + uz * (t * mon_len * 1.05)
                # Dark steel base frame + glass skylight pane
                _add_box_rot(sc, sx, sy, sz, strip_len, 0.26, 2.5, yaw_rad, "MesseSteelFrameDE", uv_scale=0.5)
                _add_box_rot(sc, sx, sy + 0.16, sz, strip_len * 0.88, 0.12, 2.05, yaw_rad, "MesseGlassCanopyDE", uv_scale=0.5)


def _add_stair_tower(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, top_h: float = 14.0, width: float = 3.2, depth: float = 4.0) -> None:
    """Exterior steel fire-escape / stair tower with corner posts, landings, zigzag flights & top cap."""
    if not _box_rot_clear(probe, wx, wz, width + 0.8, depth + 0.8, yaw_rad):
        return
    gy = sc.ground_y(wx, wz)
    gy_min = gy - 0.6
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hw, hd = width * 0.5, depth * 0.5

    def w2w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (wx + lx * c + lz * s, gy + ly, wz - lx * s + lz * c)

    # 4 vertical corner steel posts (buried -0.6m)
    for sxn in (-1.0, 1.0):
        for szn in (-1.0, 1.0):
            cx_, _, cz_ = w2w(sxn * hw, 0.0, szn * hd)
            _add_box_rot(sc, cx_, (gy_min + gy + top_h) * 0.5, cz_, 0.20, (gy + top_h) - gy_min, 0.20, yaw_rad, "MesseSteelFrameDE", uv_scale=0.5)
    # Steel X cross-bracing on outer faces (4 bays tall, crisp structural bracing look)
    n_brace = max(2, min(4, int(round((top_h - 2.0) / 3.2))))
    bh_span = (top_h - 1.6) / n_brace
    for szn in (-1.0, 1.0):
        for bi in range(n_brace):
            y0 = 0.6 + bi * bh_span
            y1 = y0 + bh_span
            for sgn_x in (-1.0, 1.0):
                axis_x = sgn_x * hw * 0.94
                axis_z = szn * (hd + 0.04)
                a_w = w2w(-hw * 0.90 if sgn_x > 0 else hw * 0.90, y0, axis_z)
                b_w = w2w(hw * 0.90 if sgn_x > 0 else -hw * 0.90, y1, axis_z)
                _add_diag_beam(sc, a_w, b_w, 0.075, "MesseSteelFrameDE")
    # Landings + zigzag stair flights from ~3.0m up to top_h - 1.0m
    n_flights = max(2, int(round((top_h - 3.2) / 3.1)))
    for k in range(n_flights):
        y_fl = 3.2 + k * 3.1
        if y_fl + 0.6 > top_h:
            break
        # Landing slab overlapping posts (supported)
        lx_mid, _, lz_mid = w2w(0.0, 0.0, 0.0)
        _add_box_rot(sc, lx_mid, gy + y_fl, lz_mid, width + 0.25, 0.14, depth + 0.25, yaw_rad, "MesseCladCharcDE", uv_scale=0.5)
        # Solid steel guardrail parapet on outer landing edges (touches landing)
        for szn in (-1.0, 1.0):
            ex, _, ez = w2w(0.0, 0.0, szn * (hd + 0.06))
            _add_box_rot(sc, ex, gy + y_fl + 0.52, ez, width + 0.1, 0.92, 0.08, yaw_rad, "MesseSteelFrameDE", uv_scale=0.5)
        # Diagonal stair flight connecting to next level (alternating sides)
        sgn = 1.0 if (k % 2 == 0) else -1.0
        x_a, _, z_a = w2w(-sgn * hw * 0.72, 0.0, 0.0)
        x_b, _, z_b = w2w(sgn * hw * 0.65, 0.0, 0.0)
        _add_quad_out(
            sc,
            (x_a, gy + y_fl - 2.9, z_a), (x_b, gy + y_fl - 2.9, z_b),
            (x_b, gy + y_fl + 0.10, z_b), (x_a, gy + y_fl + 0.10, z_a),
            "MesseSteelFrameDE", (0.0, 1.0, 0.0), uv_scale=0.4,
        )
    # Top canopy cap over stair tower
    tx, _, tz = w2w(0.0, 0.0, 0.0)
    _add_box_rot(sc, tx, gy + top_h + 0.20, tz, width + 0.8, 0.34, depth + 0.8, yaw_rad, "MesseCladCharcDE", uv_scale=0.45)


def _add_loading_canopy(sc: MapScene, probe: MapScene, p0: tuple[float, float], p1: tuple[float, float], out_n: tuple[float, float], depth: float = 3.4, h: float = 5.4, doors: int = 2) -> None:
    """Continuous steel loading-dock canopy + roller shutter bays along a hall wall, strictly clear of asphalt."""
    ax, az = p0
    bx, bz = p1
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 6.0:
        return
    tx, tz = dx / L, dz / L
    nx, nz = out_n
    yaw = math.atan2(-tz, tx)
    # Check clearance along canopy footprint at multiple stations
    n_st = max(3, int(L / 5.0))
    for k in range(n_st + 1):
        t = k / n_st
        px = ax + dx * t + nx * depth * 0.55
        pz = az + dz * t + nz * depth * 0.55
        if not _box_rot_clear(probe, px, pz, 1.4, depth * 0.9, yaw):
            return
    # Ground profile along canopy
    gys = []
    for k in range(n_st + 1):
        t = k / n_st
        gys.append(probe.ground_y(ax + dx * t + nx * depth * 0.5, az + dz * t + nz * depth * 0.5))
    gy_hi = max(gys)
    gy_lo = min(gys) - 0.6
    mx = 0.5 * (ax + bx) + nx * depth * 0.5
    mz = 0.5 * (az + bz) + nz * depth * 0.5
    # Continuous canopy roof slab (dark steel + thin glass/translucent strip)
    _add_box_rot(sc, mx, gy_hi + h, mz, L + 0.6, 0.32, depth, yaw, "MesseCladCharcDE", uv_scale=0.4)
    _add_box_rot(sc, mx, gy_hi + h + 0.22, mz, L * 0.90, 0.10, depth * 0.55, yaw, "MesseGlassCanopyDE", uv_scale=0.5)
    # Front fascia beam
    fx = mx + nx * (depth * 0.48)
    fz = mz + nz * (depth * 0.48)
    _add_box_rot(sc, fx, gy_hi + h - 0.08, fz, L + 0.5, 0.56, 0.20, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Support columns buried below lowest ground
    n_cols = max(2, int(round(L / 7.5)) + 1)
    for ci in range(n_cols):
        t = ci / max(1, n_cols - 1)
        cx_ = ax + dx * t + nx * (depth * 0.88)
        cz_ = az + dz * t + nz * (depth * 0.88)
        if not _box_rot_clear(probe, cx_, cz_, 0.5, 0.5, yaw):
            continue
        gy_c = probe.ground_y(cx_, cz_)
        gb = gy_c - 0.7
        top = gy_hi + h
        _add_box_rot(sc, cx_, 0.5 * (gb + top), cz_, 0.24, top - gb, 0.24, yaw, "MesseSteelFrameDE", uv_scale=0.45)
    # Loading dock roller-shutter doors / bay frames on wall side
    n_bays = max(1, int(doors))
    for bi in range(n_bays):
        u_c = (bi + 0.5) * L / n_bays
        wx = ax + tx * u_c + nx * 0.22
        wz = az + tz * u_c + nz * 0.22
        gy_w = probe.ground_y(ax + tx * u_c, az + tz * u_c)
        # Dark steel portal frame
        _add_box_rot(sc, wx, gy_w + 2.2, wz, 4.2, 4.8, 0.42, yaw, "MesseCladCharcDE", uv_scale=0.5)
        # Roller door panel (`GarageDoorSteelDE` / steel bay)
        wx2 = ax + tx * u_c + nx * 0.46
        wz2 = az + tz * u_c + nz * 0.46
        _add_box_rot(sc, wx2, gy_w + 1.95, wz2, 3.4, 3.7, 0.08, yaw, "GarageDoorSteelDE", uv_scale=0.5)


# ==============================================================================
# Safety & placement helpers (strictly off GM_ASPHALT & terrain-clamped)
# ==============================================================================

def _ring_clear(probe: MapScene, wx: float, wz: float, radius: float) -> bool:
    if probe.is_asphalt(wx, wz):
        return False
    for k in range(8):
        ang = k * math.pi / 4.0
        if probe.is_asphalt(wx + math.cos(ang) * radius, wz + math.sin(ang) * radius):
            return False
    return True


def _box_rot_clear(probe: MapScene, cx: float, cz: float, sx: float, sz: float, yaw_rad: float) -> bool:
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hx, hz = sx * 0.5, sz * 0.5
    for iu in range(5):
        for iv in range(5):
            lx = -hx + sx * iu / 4.0
            lz = -hz + sz * iv / 4.0
            wx = cx + lx * c + lz * s
            wz = cz - lx * s + lz * c
            if probe.is_asphalt(wx, wz):
                return False
    return True


_PLACED_TREES: list[tuple[float, float]] = []


def _try_add_tree(sc: MapScene, probe: MapScene, bbox: list[float], tx: float, tz: float, sp: str, tsc: float, tyaw: float, min_sep: float = 7.2, ring_r: float = 2.8) -> bool:
    x0, x1, z0, z1 = bbox
    if not (x0 + 4.0 < tx < x1 - 4.0 and z0 + 4.0 < tz < z1 - 4.0):
        return False
    if not _ring_clear(probe, tx, tz, ring_r):
        return False
    for px, pz in _PLACED_TREES:
        if math.hypot(tx - px, tz - pz) < min_sep:
            return False
    _PLACED_TREES.append((tx, tz))
    sc.add_tree((tx, tz), species=sp, scale=tsc, yaw_deg=tyaw)
    return True


def _safe_add_tree(sc: MapScene, pts: list[tuple[float, float, str, float, float]], bbox: list[float], probe: MapScene | None = None) -> None:
    pr = probe or sc
    for tx, tz, sp, tsc, tyaw in pts:
        _try_add_tree(sc, pr, bbox, tx, tz, sp, max(0.72, tsc), tyaw)


def _scatter_trees_region(
    sc: MapScene,
    probe: MapScene,
    bbox: list[float],
    region_pts: list[tuple[float, float]],
    target_count: int,
    seed: int = 1,
    min_sep: float = 7.4,
    ring_r: float = 2.6,
    scale_range: tuple[float, float] = (0.78, 1.22),
    avoid_boxes: list[tuple[float, float, float, float]] | None = None,
) -> int:
    """Deterministically scatter mixed-species native trees inside a convex-ish polygon region."""
    if len(region_pts) < 3 or target_count <= 0:
        return 0
    xs = [p[0] for p in region_pts]
    zs = [p[1] for p in region_pts]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    rng = random.Random(seed)
    species_pool = ["linden", "oak", "linden", "birch", "oak", "linden", "conifer"]
    cands: list[tuple[float, float]] = []
    # Jittered grid spacing ~6.2m
    step = 6.0
    gx = int((x1 - x0) / step)
    gz = int((z1 - z0) / step)
    for ix in range(max(1, gx)):
        for iz in range(max(1, gz)):
            px = x0 + (ix + 0.2 + rng.random() * 0.6) * step
            pz = z0 + (iz + 0.2 + rng.random() * 0.6) * step
            if not _point_in_poly(px, pz, region_pts):
                continue
            if avoid_boxes and any(bx0 <= px <= bx1 and bz0 <= pz <= bz1 for bx0, bx1, bz0, bz1 in avoid_boxes):
                continue
            cands.append((px, pz))
    rng.shuffle(cands)
    added = 0
    bb_pad = [bbox[0], bbox[1], bbox[2], bbox[3]]
    for px, pz in cands:
        if added >= target_count:
            break
        sp = species_pool[(added + seed) % len(species_pool)]
        sc_val = round(scale_range[0] + rng.random() * (scale_range[1] - scale_range[0]), 2)
        yaw = round(rng.random() * 360.0, 1)
        if _try_add_tree(sc, probe, bb_pad, px, pz, sp, sc_val, yaw, min_sep=min_sep, ring_r=ring_r):
            added += 1
    return added


def _safe_hedge(sc: MapScene, pts: list[tuple[float, float]], seed: int, bbox: list[float], probe: MapScene | None = None, height: float = 1.15, width: float = 0.80) -> bool:
    x0, x1, z0, z1 = bbox
    pr = probe or sc
    ok = True
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        seg_L = math.hypot(bx - ax, bz - az)
        nst = max(2, int(math.ceil(seg_L / 0.6)))
        for k in range(nst + 1):
            t = k / nst
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            if not (x0 + 3 < px < x1 - 3 and z0 + 3 < pz < z1 - 3) or not _ring_clear(pr, px, pz, max(0.8, width * 0.9)):
                ok = False
                break
        if not ok:
            break
    if ok:
        # Cycle 5: use lightweight alpha-mask hedgerow helper (~18 verts/m vs ~107 verts/m) to stay <= 2.15 MiB
        return _add_light_hedge(sc, pr, pts, height=height, width=width, seed=seed, step_m=0.82)
    return False


def _safe_bench(sc: MapScene, pts: list[tuple[float, float, float]], probe: MapScene | None = None) -> None:
    pr = probe or sc
    for bx, bz, byaw in pts:
        if _ring_clear(pr, bx, bz, 1.1):
            furniture_de.add_german_park_bench(sc, (bx, bz), yaw=math.radians(byaw), length=1.8)


def _safe_bollard(sc: MapScene, pts: list[tuple[float, float]], probe: MapScene | None = None) -> None:
    pr = probe or sc
    for bx, bz in pts:
        if _ring_clear(pr, bx, bz, 0.45):
            furniture_de.add_stvo_bollard(sc, (bx, bz), yaw=0.0, style="drop_post")


def _safe_planter(sc: MapScene, pts: list[tuple[float, float]], probe: MapScene | None = None) -> None:
    pr = probe or sc
    for i, (px, pz) in enumerate(pts):
        if not _ring_clear(pr, px, pz, 1.15):
            continue
        gy_c = pr.ground_y(px, pz)
        gy_min = min(pr.ground_y(px + math.cos(a) * 0.9, pz + math.sin(a) * 0.9) for a in (k * math.pi / 4.0 for k in range(8)))
        if abs(gy_c - gy_min) > 0.18:
            continue
        furniture_de.add_hex_concrete_planter(sc, (px, pz), yaw=0.0, with_shrub=True, seed=int(abs(px)) % 97 + i)


def _safe_lamps(sc: MapScene, pts: list[tuple[float, float]], spacing: float = 42.0, height: float = 8.0, probe: MapScene | None = None) -> None:
    pr = probe or sc
    safe = [p for p in pts if _ring_clear(pr, p[0], p[1], 2.3)]
    segs: list[list[tuple[float, float]]] = []
    cur: list[tuple[float, float]] = []
    for i, p in enumerate(safe):
        if not cur:
            cur = [p]
            continue
        prev = cur[-1]
        dist = math.hypot(p[0] - prev[0], p[1] - prev[1])
        steps = max(2, int(dist / 4.0))
        clear = True
        for k in range(1, steps):
            t = k / steps
            mx = prev[0] + (p[0] - prev[0]) * t
            mz = prev[1] + (p[1] - prev[1]) * t
            if not _ring_clear(pr, mx, mz, 2.3):
                clear = False
                break
        if clear:
            cur.append(p)
        else:
            if len(cur) >= 2:
                segs.append(cur)
            cur = [p]
    if len(cur) >= 2:
        segs.append(cur)
    for seg in segs:
        sc.add_lamp_row(seg, spacing=spacing, style="de_galv_led", min_dedup_m=18.0, height=height)


def _safe_pylon(sc: MapScene, pts: list[tuple[float, float, float]], probe: MapScene | None = None) -> None:
    pr = probe or sc
    for px, pz, pyaw in pts:
        if _ring_clear(pr, px, pz, 0.6):
            furniture_de.add_nvv_stop_pylon(sc, (px, pz), yaw=math.radians(pyaw))


def _add_rm_crosswalk(sc: MapScene, probe: MapScene, p0: tuple[float, float], p1: tuple[float, float], width: float = 3.2) -> None:
    x0, z0 = p0
    x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.3, (L - 5.0) * 0.2)
    usable = max(1.0, L - 2.0 * margin)
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    for b in range(n_bars):
        u_c = margin + (b + 0.5) * pitch
        ua = max(0.02, u_c - bar_w * 0.5)
        ub = min(L - 0.02, u_c + bar_w * 0.5)
        va, vb = -width * 0.5, width * 0.5

        def wp(u: float, v: float):
            return (x0 + ux * u + vx * v, z0 + uz * u + vz * v)

        corners_xz = [wp(ua, va), wp(ub, va), wp(ub, vb), wp(ua, vb)]
        locs = []
        for cx, cz in corners_xz:
            if not probe.is_asphalt(cx, cz):
                locs = []
                break
            cy = probe.road_y(cx, cz) + 0.018
            locs.append(sc.to_local(cx, cy, cz))
        if len(locs) != 4:
            continue
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "RM_ZebraWhiteDE", uv_scale=2.0, force_up=True)


# ==============================================================================
# Bespoke Hero Signage: Haupteingang (MESSE KASSEL) & Rothenbachhalle
# ==============================================================================

def _add_sign_box_with_text(sc: MapScene, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, yaw_rad: float, tex_mat: str, frame_mat: str = "MesseSteelFrameDE") -> None:
    """Dark steel sign box with crisp PIL text texture mounted on the front (+local -z or facing -y) face."""
    _add_box_rot(sc, cx, cy, cz, sx, sy, sz, yaw_rad, frame_mat, uv_scale=0.5)
    # Determine which face faces toward viewer (-z in world for north / front):
    # Box local z spans [-sz/2, +sz/2]; front face local normal (lx=0, lz=-1) -> world (nx, nz) = (-sin(yaw), -cos(yaw)).
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # Front normal at local lz = -1: wx = cx + lz*s, wz = cz + lz*c -> normal (-s, -c)? Let's compute via _add_box_rot mapping:
    # w2l(lx, ly, lz): wx = cx + lx*c + lz*s, wz = cz - lx*s + lz*c.
    # local +x = (c, -s) in XZ; local +z = (s, c) in XZ. So local -z normal = (-s, -c).
    nx, nz = -s, -c
    # Tangent right from viewer looking at face (-nx, -nz): right = (-nz, nx) = (c, -s)
    rx, rz = c, -s
    hx = sx * 0.5 - 0.08
    d_off = sz * 0.5 + 0.025
    fx = cx + nx * d_off
    fz = cz + nz * d_off
    p0 = (fx - rx * hx, cy - sy * 0.42, fz - rz * hx)
    p1 = (fx + rx * hx, cy - sy * 0.42, fz + rz * hx)
    p2 = (fx + rx * hx, cy + sy * 0.42, fz + rz * hx)
    p3 = (fx - rx * hx, cy + sy * 0.42, fz - rz * hx)
    _add_sign_quad_out(sc, p0, p1, p2, p3, tex_mat, (nx, 0.0, nz))


def _add_messe_sign_pylon(sc: MapScene, wx: float, wz: float, yaw_rad: float, height: float = 5.8, probe: MapScene | None = None) -> None:
    pr = probe or sc
    if not _box_rot_clear(pr, wx, wz, 2.4, 1.0, yaw_rad):
        return
    gy_c = sc.ground_y(wx, wz)
    gy_min = min(sc.ground_y(wx + math.cos(a) * 0.8, wz + math.sin(a) * 0.8) for a in (k * math.pi / 4.0 for k in range(8)))
    gy = min(gy_c, gy_min) - 0.35
    # Buried plinth + dark steel mast
    _add_box_rot(sc, wx, gy + 0.85 + 0.5, wz, 0.85, 1.7, 0.45, yaw_rad, "concrete_conc", uv_scale=0.4)
    _add_box_rot(sc, wx, gy + 0.85 + height * 0.5, wz, 0.40, height, 0.28, yaw_rad, "MesseSteelFrameDE", uv_scale=0.4)
    # Crisp textured MESSE KASSEL header board
    _add_sign_box_with_text(sc, wx, gy + 0.85 + height + 0.45, wz, 2.6, 1.05, 0.30, yaw_rad, "ShopSign_MESSE_KASSEL", "MesseSteelFrameDE")
    # Secondary lower white accent strip
    _add_box_rot(sc, wx, gy + 0.85 + height + 1.15, wz, 2.2, 0.16, 0.32, yaw_rad, "MesseSignWhiteDE", uv_scale=0.5)


def _add_fascia_sign_box(sc: MapScene, cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, yaw_rad: float, tex_mat: str) -> None:
    _add_sign_box_with_text(sc, cx, cy, cz, sx, sy, sz, yaw_rad, tex_mat, "MesseSteelFrameDE")


def _add_haupteingang_canopy(sc: MapScene, probe: MapScene, bbox: list[float]) -> None:
    """Bespoke cantilevered steel-and-glass Haupteingang canopy + MESSE KASSEL fascia + paved forecourt,
    continuous Damaschkestrasse granite curb ribbon, tall exhibition flagpole banners, bike racks & bollards."""
    gy = sc.ground_y(6408.0, -4002.0)
    cx, cz = 6407.5, -4002.0
    yaw = math.radians(-24.0)
    c, s = math.cos(yaw), math.sin(yaw)

    # 1. Main cantilevered steel-and-glass canopy roof slab + glazed skylight crown
    _add_box_rot(sc, cx, gy + 6.25, cz, 23.5, 0.42, 24.0, yaw, "MesseSteelFrameDE", uv_scale=0.35)
    _add_box_rot(sc, cx, gy + 6.52, cz, 20.2, 0.12, 16.0, yaw, "MesseGlassCanopyDE", uv_scale=0.5)
    # Exposed radial steel roof trusses underneath canopy (crisp architectural ribs)
    for lx in (-8.5, -4.2, 0.0, 4.2, 8.5):
        wx = cx + lx * c
        wz = cz - lx * s
        _add_box_rot(sc, wx, gy + 5.92, wz, 0.32, 0.42, 22.8, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Secondary stepped entrance portal arch protruding west
    _add_box_rot(sc, cx - 2.2, gy + 7.32, cz, 6.8, 0.55, 18.4, yaw, "MesseCladCharcDE", uv_scale=0.4)
    _add_box_rot(sc, cx - 5.2, gy + 7.85, cz, 2.4, 0.50, 12.8, yaw, "MesseSteelFrameDE", uv_scale=0.4)

    # 2. Structural steel support columns (buried plinth, strictly clear of asphalt)
    for lx in (-9.8, -1.5, 7.8):
        for lz in (-9.2, 0.0, 9.2):
            wx = cx + lx * c + lz * s
            wz = cz - lx * s + lz * c
            if _box_rot_clear(probe, wx, wz, 0.9, 0.9, yaw):
                cy_ = sc.ground_y(wx, wz)
                _add_box_rot(sc, wx, cy_ + 2.1, wz, 0.52, 7.2, 0.52, yaw, "MesseSteelFrameDE", uv_scale=0.4)

    # 3. Glazed entrance screen wings + deeply recessed glazed wind-lobby doorway (Cycle 4)
    # Flanking glass screen wings (left lz in [-6.9,-4.55], right lz in [+0.55,+6.9]) leave a 5.1m deep central
    # doorway bay around lz_shift=-2.0 with a recessed warm-lit lobby back wall at lx=-0.35.
    c_lx = -0.8
    for lz_a, lz_b in ((-6.9, -4.55), (0.55, 6.9)):
        lz_m = 0.5 * (lz_a + lz_b)
        w_len = lz_b - lz_a
        s_x = cx + c_lx * c + lz_m * s
        s_z = cz - c_lx * s + lz_m * c
        _add_box_rot(sc, s_x, gy + 2.95, s_z, 0.42, 5.7, w_len, yaw, "MesseGlassCanopyDE", uv_scale=0.5)
        # Flank wing steel mullions & glazing bay frames
        for lz_v in (lz_a, lz_b):
            mx_v = cx + c_lx * c + lz_v * s
            mz_v = cz - c_lx * s + lz_v * c
            _add_box_rot(sc, mx_v, gy + 2.95, mz_v, 0.34, 5.8, 0.26, yaw, "MesseSteelFrameDE", uv_scale=0.4)
        n_mull = max(2, int(round(w_len / 1.55)))
        for k_m in range(1, n_mull):
            lz_v = lz_a + w_len * k_m / n_mull
            mx_v = cx + c_lx * c + lz_v * s
            mz_v = cz - c_lx * s + lz_v * c
            _add_box_rot(sc, mx_v, gy + 2.95, mz_v, 0.30, 5.6, 0.22, yaw, "MesseSteelFrameDE", uv_scale=0.4)
        for y_tr in (gy + 1.55, gy + 3.65):
            mx_v = cx + c_lx * c + lz_m * s
            mz_v = cz - c_lx * s + lz_m * c
            _add_box_rot(sc, mx_v, y_tr, mz_v, 0.32, 0.16, w_len, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Screen header beam shifted slightly south (-0.7m local z) & 13.8m so its north corner clears the west asphalt lobe
    _add_box_rot(sc, cx - 0.8 - 0.7 * s, gy + 4.4, cz + 0.7 * c, 0.75, 0.45, 13.8, yaw, "MesseSteelFrameDE", uv_scale=0.4)

    # 3a. Recessed wind-lobby portal projecting west toward the forecourt (outer lx=-2.55 -> screen lx=-0.8 -> back wall lx=-0.35)
    lz_shift = -2.0
    # Threshold floor slab (concrete base buried into ground + granite paver surface)
    th_x = cx + (-1.65) * c + lz_shift * s
    th_z = cz - (-1.65) * s + lz_shift * c
    _add_box_rot(sc, th_x, gy - 0.18, th_z, 2.15, 0.62, 9.4, yaw, "concrete_conc", uv_scale=0.4)
    _add_box_rot(sc, th_x, gy + 0.16, th_z, 2.05, 0.05, 9.3, yaw, "granite_de", uv_scale=0.5)
    # Glazed wind-lobby side wing walls (lz=-6.55 and lz=+2.55, spanning lx -0.90..-2.55)
    for lz_w in (-6.55, 2.55):
        wx_w = cx + (-1.72) * c + lz_w * s
        wz_w = cz - (-1.72) * s + lz_w * c
        _add_box_rot(sc, wx_w, gy + 1.92, wz_w, 1.72, 3.42, 0.20, yaw, "MesseGlassCanopyDE", uv_scale=0.5)
        # dark steel frames along top/bottom/vertical edges of each wind wall
        _add_box_rot(sc, wx_w, gy + 3.66, wz_w, 1.88, 0.20, 0.26, yaw, "MesseSteelFrameDE", uv_scale=0.4)
        _add_box_rot(sc, wx_w, gy + 0.24, wz_w, 1.88, 0.16, 0.26, yaw, "MesseSteelFrameDE", uv_scale=0.4)
        for lx_e in (-0.90, -2.55):
            ex_w = cx + lx_e * c + lz_w * s
            ez_w = cz - lx_e * s + lz_w * c
            _add_box_rot(sc, ex_w, gy + 1.95, ez_w, 0.22, 3.65, 0.26, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Front portal columns & header beam (lx=-2.55)
    for lz_c in (-6.55, 2.55):
        c_wx = cx + (-2.55) * c + lz_c * s
        c_wz = cz - (-2.55) * s + lz_c * c
        if _box_rot_clear(probe, c_wx, c_wz, 0.55, 0.55, yaw):
            cy_c = probe.ground_y(c_wx, c_wz)
            _add_box_rot(sc, c_wx, cy_c + 1.55, c_wz, 0.30, 4.10, 0.30, yaw, "MesseSteelFrameDE", uv_scale=0.45)
    hb_x = cx + (-2.55) * c + lz_shift * s
    hb_z = cz - (-2.55) * s + lz_shift * c
    _add_box_rot(sc, hb_x, gy + 3.82, hb_z, 0.30, 0.42, 9.4, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Glazed wind-lobby roof slab + steel perimeter edge
    _add_box_rot(sc, th_x, gy + 3.90, th_z, 2.10, 0.18, 9.4, yaw, "MesseGlassCanopyDE", uv_scale=0.5)
    _add_box_rot(sc, hb_x, gy + 3.92, hb_z, 0.34, 0.22, 9.5, yaw, "MesseSteelFrameDE", uv_scale=0.4)

    # 3b. Deeply recessed glazed doorway at back of wind lobby (lx=-0.35, ~2.2m behind portal front)
    # Dark steel portal surround around the 4.9m wide x 3.15m high recessed doorway
    bx_r = cx + (-0.42) * c + lz_shift * s
    bz_r = cz - (-0.42) * s + lz_shift * c
    _add_box_rot(sc, bx_r, gy + 3.32, bz_r, 0.34, 0.36, 5.1, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    for lz_j in (-4.5, 0.5):
        jx = cx + (-0.42) * c + lz_j * s
        jz = cz - (-0.42) * s + lz_j * c
        _add_box_rot(sc, jx, gy + 1.68, jz, 0.36, 3.20, 0.28, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Warm backlit interior lobby wall recessed inside doorway (faces outward toward forecourt)
    def _lobby_pt(lx_: float, ly_: float, lz_: float) -> tuple[float, float, float]:
        return (cx + lx_ * c + lz_ * s, ly_, cz - lx_ * s + lz_ * c)
    out_n = (-s, 0.0, -c)
    _add_sign_quad_out(
        sc,
        _lobby_pt(-0.32, gy + 0.18, lz_shift - 2.35),
        _lobby_pt(-0.32, gy + 0.18, lz_shift + 2.35),
        _lobby_pt(-0.32, gy + 3.14, lz_shift + 2.35),
        _lobby_pt(-0.32, gy + 3.14, lz_shift - 2.35),
        "ShopSign_MesseWarmInterior",
        out_n,
    )
    # Recessed sliding glass door pair + sidelights (THA7WindowAtlasDE in steel frames, 0.62m behind portal plane)
    door_lz_specs = [(-2.22, 1.62), (-0.48, 1.62), (-2.98, 0.62), (0.28, 0.62)]
    for lz_d, dw_d in door_lz_specs:
        d_wx = cx + (-0.58) * c + (lz_shift + lz_d) * s
        d_wz = cz - (-0.58) * s + (lz_shift + lz_d) * c
        _add_box_rot(sc, d_wx, gy + 1.55, d_wz, 0.12, 2.62, dw_d, yaw, "MesseSteelFrameDE", uv_scale=0.5)
        # glass pane slightly prouder toward viewer
        p_wx = cx + (-0.65) * c + (lz_shift + lz_d) * s
        p_wz = cz - (-0.65) * s + (lz_shift + lz_d) * c
        _add_box_rot(sc, p_wx, gy + 1.55, p_wz, 0.06, 2.46, dw_d - 0.14, yaw, "THA7WindowAtlasDE", uv_scale=0.5)
    # Vertical door stiles & meeting stile
    for lz_m_s in (-3.32, -2.52, -1.40, -0.42, 0.60):
        m_wx = cx + (-0.62) * c + (lz_shift + lz_m_s) * s
        m_wz = cz - (-0.62) * s + (lz_shift + lz_m_s) * c
        _add_box_rot(sc, m_wx, gy + 1.55, m_wz, 0.16, 2.68, 0.12, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    _add_box_rot(sc, cx + (-0.62) * c + lz_shift * s, gy + 2.95, cz - (-0.62) * s + lz_shift * c, 0.16, 0.16, 4.9, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Warm recessed soffit downlights inside wind lobby ceiling + warm floor spill strip
    for lz_l in (-4.8, -2.8, -0.8, 1.2):
        lx_l = cx + (-1.55) * c + (lz_shift + lz_l) * s
        lz_lz = cz - (-1.55) * s + (lz_shift + lz_l) * c
        _add_box_rot(sc, lx_l, gy + 3.77, lz_lz, 0.34, 0.06, 0.95, yaw, "MesseWarmLampDE", uv_scale=0.5)
    _add_sign_quad_out(
        sc,
        _lobby_pt(-0.95, gy + 0.19, lz_shift - 2.05),
        _lobby_pt(-0.95, gy + 0.19, lz_shift + 2.05),
        _lobby_pt(-0.45, gy + 0.19, lz_shift + 2.05),
        _lobby_pt(-0.45, gy + 0.19, lz_shift - 2.05),
        "MesseWarmLobbyDE",
        (0.0, 1.0, 0.0),
    )

    # 4. Crisp PIL MESSE KASSEL fascia sign mounted across front of portal + HAUPTEINGANG band
    fx = cx + (-5.5) * c + (-9.8) * s
    fz = cz - (-5.5) * s + (-9.8) * c
    _add_fascia_sign_box(sc, fx, gy + 8.35, fz, 11.4, 1.35, 0.36, yaw, "ShopSign_MESSE_KASSEL")
    # Lower HAUPTEINGANG fascia over main portal beam
    fx2 = cx + (-5.2) * c + (0.0) * s
    fz2 = cz - (-5.2) * s + (0.0) * c
    _add_fascia_sign_box(sc, fx2, gy + 7.05, fz2, 7.6, 0.82, 0.30, yaw, "ShopSign_HAUPTEINGANG_WEST")

    # 5. Seamless continuous entrance forecourt block paving (Cycle 4: dense 1.8m fine grid up to all clear
    # curb edges, eliminating diagonal seam/gap near Damaschkestrasse asphalt cutouts; strictly non-asphalt)
    def _emit_paver_patch(xa: float, xb: float, za: float, zb: float, nx_: int, nz_: int) -> None:
        for ix in range(nx_):
            for iz in range(nz_):
                x0_ = xa + (xb - xa) * ix / nx_
                x1_ = xa + (xb - xa) * (ix + 1) / nx_
                z0_ = za + (zb - za) * iz / nz_
                z1_ = za + (zb - za) * (iz + 1) / nz_
                pts_chk = [
                    (x0_, z0_), (x1_, z0_), (x1_, z1_), (x0_, z1_),
                    ((x0_ + x1_) * 0.5, (z0_ + z1_) * 0.5),
                    (x0_ + 0.25, z0_ + 0.25), (x1_ - 0.25, z1_ - 0.25),
                ]
                if any(probe.is_asphalt(px, pz) for px, pz in pts_chk):
                    continue
                p00 = sc.to_local(x0_, sc.ground_y(x0_, z0_) + 0.045, z0_)
                p10 = sc.to_local(x1_, sc.ground_y(x1_, z0_) + 0.045, z0_)
                p11 = sc.to_local(x1_, sc.ground_y(x1_, z1_) + 0.045, z1_)
                p01 = sc.to_local(x0_, sc.ground_y(x0_, z1_) + 0.045, z1_)
                sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, "concrete_block_de", force_up=True)

    # Main continuous forecourt slab spanning right up to west + north granite curbs (37.8m x 46.6m)
    _emit_paver_patch(6404.5, 6442.3, -4026.8, -3982.0, 19, 24)
    # North apron strip continuing seamlessly east along Damaschkestrasse curb line up to Halle 1 corner
    _emit_paver_patch(6442.3, 6461.6, -3985.8, -3982.0, 7, 2)
    # South-west foreground apron in front of foyer / flagpoles (clear of SW diagonal road)
    _emit_paver_patch(6396.5, 6404.5, -4016.4, -4013.2, 4, 2)
    # South-east portal apron in front of wind-lobby threshold
    _emit_paver_patch(6404.5, 6426.0, -4029.2, -4026.8, 8, 1)
    # East apron strip beside canopy toward foyer (between tRtb and clear strip)
    _emit_paver_patch(6426.0, 6439.0, -3988.0, -3982.0, 5, 2)

    # 6. Continuous beveled granite curb ribbons along Damaschkestrasse & forecourt loop edge (curb_wavy=0)
    # Cycle 4: extended both curb ribbons so they meet cleanly at the NW corner (6404.8,-3983.2) with no seam.
    def _densify_curb(pts: list[tuple[float, float]], step: float = 1.2) -> list[tuple[float, float]]:
        d: list[tuple[float, float]] = []
        for i in range(len(pts) - 1):
            x0_, z0_ = pts[i]
            x1_, z1_ = pts[i + 1]
            L_ = math.hypot(x1_ - x0_, z1_ - z0_)
            n_ = max(1, int(round(L_ / step)))
            for k_ in range(n_):
                t_ = k_ / n_
                d.append((x0_ + (x1_ - x0_) * t_, z0_ + (z1_ - z0_) * t_))
        d.append(pts[-1])
        return d

    # North Damaschkestrasse edge (55m continuous beveled granite Hochbordstein along forecourt north side)
    # NOTE: keep endpoints separated >= 1.5m from neighboring curb ribbons so audit PCA curb check doesn't weld them.
    curb_n = [(6404.8, -3983.2), (6422.0, -3983.2), (6438.0, -3983.2), (6454.0, -3983.2), (6460.0, -3983.2)]
    if all(_ring_clear(probe, px, pz, 0.35) for px, pz in _densify_curb(curb_n, 2.0)):
        sc.add_curb_ribbon(_densify_curb(curb_n, 1.2), curb_h=0.11, width=0.20, skirt_depth=0.35, style="granite_de", guard_asphalt=True)
    # West forecourt loop east edge (38m continuous beveled granite curb, clear of asphalt lobe)
    curb_w = [(6403.3, -4018.6), (6403.6, -4012.0), (6405.0, -4006.0), (6405.8, -3999.0), (6405.5, -3991.0), (6404.8, -3985.2)]
    if all(_ring_clear(probe, px, pz, 0.35) for px, pz in _densify_curb(curb_w, 2.0)):
        sc.add_curb_ribbon(_densify_curb(curb_w, 1.2), curb_h=0.11, width=0.20, skirt_depth=0.35, style="granite_de", guard_asphalt=True)
    # South-west return curb segment closing forecourt corner (kept 1.5m clear of west loop & SE curb)
    curb_w_south = [(6403.4, -4021.4), (6403.2, -4024.0), (6403.2, -4026.4)]
    if all(_ring_clear(probe, px, pz, 0.35) for px, pz in _densify_curb(curb_w_south, 2.0)):
        sc.add_curb_ribbon(_densify_curb(curb_w_south, 1.0), curb_h=0.11, width=0.20, skirt_depth=0.35, style="granite_de", guard_asphalt=True)
    # Short south-east forecourt curb return framing the wind-lobby approach
    curb_se = [(6406.0, -4026.8), (6414.0, -4029.0), (6424.0, -4029.5)]
    if all(_ring_clear(probe, px, pz, 0.35) for px, pz in _densify_curb(curb_se, 2.0)):
        sc.add_curb_ribbon(_densify_curb(curb_se, 1.2), curb_h=0.10, width=0.19, skirt_depth=0.35, style="granite_de", guard_asphalt=True)

    # 7. Two tall textured MESSE KASSEL signage pylons flanking the forecourt approach
    _add_messe_sign_pylon(sc, 6400.5, -4020.5, math.radians(-24.0), height=6.4, probe=probe)
    _add_messe_sign_pylon(sc, 6431.0, -4031.5, math.radians(-24.0), height=5.6, probe=probe)

    # 8. Tall exhibition flagpoles with vertical MESSE KASSEL banners along forecourt west & north edges
    flag_specs = [
        (6406.0, -4025.0, math.radians(-68.0), 9.2, "ShopSign_FLAG_BANNER_BLUE"),
        (6405.5, -4019.5, math.radians(-68.0), 9.0, "ShopSign_FLAG_BANNER_RED"),
        (6406.0, -4014.0, math.radians(-68.0), 9.4, "ShopSign_FLAG_BANNER_YELLOW"),
        (6407.5, -4008.5, math.radians(-68.0), 9.0, "ShopSign_FLAG_BANNER_BLUE"),
        (6411.0, -3988.0, math.radians(12.0), 9.4, "ShopSign_FLAG_BANNER_RED"),
        (6417.5, -3987.5, math.radians(12.0), 9.0, "ShopSign_FLAG_BANNER_YELLOW"),
        (6424.0, -3987.5, math.radians(12.0), 9.4, "ShopSign_FLAG_BANNER_BLUE"),
        (6430.5, -3988.5, math.radians(12.0), 8.8, "ShopSign_FLAG_BANNER_RED"),
    ]
    for fx_p, fz_p, fyaw, fh, fmat in flag_specs:
        _add_flagpole_banner(sc, probe, fx_p, fz_p, fyaw, fh, fmat, with_banner=True)

    # 9. Galvanized covered bicycle racks (Buegelparker) on east forecourt flank
    for bx_r, bz_r in [(6427.0, -4008.0), (6429.5, -4005.0), (6432.0, -4002.0), (6434.5, -3999.0), (6436.0, -3996.0)]:
        _add_bike_rack(sc, probe, bx_r, bz_r, math.radians(-42.0))

    # 10. Forecourt street furniture & additional bollards
    if _box_rot_clear(probe, 6403.5, -3986.0, 2.4, 0.9, yaw):
        bpy = sc.ground_y(6403.5, -3986.0)
        _add_box_rot(sc, 6403.5, bpy - 0.25, -3986.0, 2.2, 1.7, 0.72, yaw, "concrete_conc", uv_scale=0.4)
    _safe_bench(sc, [(6404.0, -3989.5, 15.0), (6422.0, -4024.0, -65.0), (6414.0, -3998.0, -20.0)], probe=probe)
    _safe_bollard(sc, [
        (6397.5, -3993.0), (6398.5, -3998.0), (6399.5, -4004.0),
        (6400.5, -4010.0), (6402.0, -4016.0), (6406.0, -4021.0),
        (6418.0, -3983.5), (6424.0, -3984.0), (6432.0, -3986.5),
        (6398.5, -4031.0), (6401.8, -4027.5), (6404.0, -3989.0),
        (6407.2, -3985.5), (6414.0, -3984.5), (6420.5, -3984.5),
        (6434.5, -3990.5), (6436.0, -4004.5), (6435.5, -4011.0),
    ], probe=probe)
    _safe_planter(sc, [(6408.0, -4022.0), (6426.0, -4016.0), (6416.0, -3988.0)], probe=probe)
    _safe_pylon(sc, [(6406.5, -3984.0, -60.0)], probe=probe)
    _safe_add_tree(sc, [
        (6396.0, -4028.0, "linden", 1.05, 25.0),
        (6412.0, -4036.0, "linden", 1.00, 110.0),
        (6436.0, -4042.0, "linden", 1.08, 195.0),
        (6386.0, -3982.0, "oak", 1.12, 280.0),
    ], bbox, probe=probe)


def _rothenbach_union_poly(poly: list[list[float]]) -> list[list[float]]:
    """Exact 13-vertex union of Rothenbachhalle main hall + its attached NW annex (way/323837253;
    LoD2 building tRtr actually spans both). Replaces shared edge v2-v1 with outer annex corners
    so the Renderer landmark masks (footprint_xz) also mask the tile FSB building (bldg mask)."""
    v0 = (6690.87, -4031.55)
    v1 = (6723.05, -4037.48)
    v2 = (6753.84, -4043.15)
    v5 = (6768.61, -3963.40)
    v6 = (6705.64, -3951.80)
    v7 = (6703.32, -3964.35)
    v8 = (6702.02, -3971.35)
    v9 = (6694.18, -4013.28)
    v10 = (6692.87, -4020.61)
    v3 = (6756.28, -4029.98)
    v4 = (6759.19, -4014.31)
    c_annex = (6687.81, -4048.11)
    d_annex = (6719.99, -4054.04)
    return [[v0[0], v0[1]], [c_annex[0], c_annex[1]], [d_annex[0], d_annex[1]], [v1[0], v1[1]],
            [v2[0], v2[1]], [v3[0], v3[1]], [v4[0], v4[1]], [v5[0], v5[1]], [v6[0], v6[1]],
            [v7[0], v7[1]], [v8[0], v8[1]], [v9[0], v9[1]], [v10[0], v10[1]]]


def _add_rothenbach_hero(sc: MapScene, probe: MapScene, poly: list[list[float]], bbox: list[float], key: str) -> None:
    """Cycle 5: Rothenbach-Halle rebuilt 1:1 from commons_08.jpg:
    bright silver-white modern exhibition hall with shallow pale blue-grey standing-seam gable roof,
    full-width 2-row white-mullion blue-grey glass curtain wall, bold crimson-red spandrel panels above
    glazed entrance doors on the left half, clean white lower wall with 8 small dark ribbon windows,
    brushed-aluminum projecting eave fascia, silver east wing with blue 'Rothenbach-Halle' lettering,
    and a wide interlocking Betonpflaster forecourt plaza replacing the old grass/wavy path strip."""
    P = [(float(p[0]), float(p[1])) for p in poly]
    gy_min = min(probe.ground_y(x, z) for x, z in P)
    eave_above = 12.75
    roof_h = 5.05
    height_m = eave_above + roof_h  # ~17.8 m -> matches LoD2 roof 157.75 m
    rinfo = _add_poly_building(
        sc, probe, poly,
        height_m=height_m,
        wall_mat="MesseCladWhiteDE",
        roof_mat="ShopSign_MesseRoofSeam",
        gable_mat="ShopSign_MesseAlumRib",
        roof_h=roof_h,
        axis_deg=79.5,
        rib_spacing=3.1,
        with_ribs=False,
        with_clerestory=False,
        ridge_frac=0.5,
        roof_h_start=roof_h,
        roof_h_end=roof_h,
        bld_name="Rothenbachhalle_Hero",
        roof_type="gable",
        collision_inset=0.78,
        collision_shift=(-0.3, 0.1),
    )
    eave_y = rinfo["eave_y"]
    y0 = eave_y - eave_above  # base plinth top (absolute world Y)
    # thin dark red-brown ridge cap along the full 81 m ridge
    _add_box_rot(sc, 6729.74, rinfo["ridge_y"] + 0.10, -3997.48, 81.3, 0.20, 0.46, math.atan2(-0.983, 0.182), "MesseRidgeRedDE", uv_scale=0.45)

    # North-west facade line: west end corner v0 -> main-hall corner v1/v2 line extended eastward.
    # (The visible front run from the NW corner (6690.87,-4031.55) east along the main hall edge is 64.03 m;
    #  the attached NW annex beyond the west corner shows its own ribbed cladding on the same plane.)
    v0 = (6690.87, -4031.55)
    v1 = (6723.05, -4037.48)
    v2 = (6753.84, -4043.15)
    v5 = (6768.61, -3963.40)
    ux, uz = 0.98328, -0.18123       # tangent along north facade (v0 -> v2)
    nx, nz = -0.18123, -0.98328      # outward normal (NNW toward commons_08 camera)
    yaw_n = math.atan2(-uz, ux)      # +10.44 deg -> box local +x along u, +z inward
    Ln = 64.03

    def NP(s: float, off: float = 0.12) -> tuple[float, float]:
        return (v0[0] + ux * s + nx * off, v0[1] + uz * s + nz * off)

    def fq(mat: str, s0: float, s1: float, h0: float, h1: float, off: float = 0.11) -> None:
        a = NP(s0, off)
        b = NP(s1, off)
        _add_sign_quad_out(
            sc,
            (a[0], y0 + h0, a[1]), (b[0], y0 + h0, b[1]),
            (b[0], y0 + h1, b[1]), (a[0], y0 + h1, a[1]),
            mat, (nx, 0.0, nz),
        )

    def fbox(mat: str, s_c: float, h_c: float, w_u: float, h_v: float, depth: float, off: float = 0.18) -> None:
        p = NP(s_c, off)
        _add_box_rot(sc, p[0], y0 + h_c, p[1], w_u, h_v, depth, yaw_n, mat, uv_scale=0.45)

    # ---- 1. Long frieze band + projecting brushed-aluminum roof fascia (both visible upper edges) ----
    a = NP(0.0, 0.10); b = NP(Ln, 0.10)
    _add_quad_out(
        sc,
        (a[0], y0 + 11.86, a[1]), (b[0], y0 + 11.86, b[1]),
        (b[0], y0 + 12.72, b[1]), (a[0], y0 + 12.72, a[1]),
        "ShopSign_MesseAlumRib", (nx, 0.0, nz), uv_scale=0.32,
    )
    # crisp aluminum roof-edge fascia beam along north eave (projects 0.30 m outward, wraps corners)
    pm = NP(Ln * 0.5, 0.22)
    _add_box_rot(sc, pm[0], y0 + 12.84, pm[1], Ln + 0.75, 0.36, 0.62, yaw_n, "MesseAluminumFasciaDE", uv_scale=0.4)
    _add_box_rot(sc, pm[0], y0 + 12.63, pm[1], Ln + 0.70, 0.16, 0.50, yaw_n, "MesseCladWhiteDE", uv_scale=0.4)

    # ---- 2. Right section (s 0.9 .. 30.5): 2-row upper glass curtain wall + 8 small ribbon windows ----
    r_a, r_b = 0.9, 30.5
    bays_r = 12
    bw_r = (r_b - r_a) / bays_r
    for bi in range(bays_r):
        s0 = r_a + bi * bw_r + 0.075
        s1 = r_a + (bi + 1) * bw_r - 0.075
        fq("ShopSign_MesseGlassBlue", s0, s1, 7.72, 9.70, off=0.105)
        fq("ShopSign_MesseGlassBlue", s0, s1, 9.82, 11.78, off=0.105)
    # white vertical mullions + transoms (MesseCladWhiteDE 3D members)
    for bi in range(bays_r + 1):
        fbox("MesseCladWhiteDE", r_a + bi * bw_r, 9.76, 0.115, 4.14, 0.24, off=0.20)
    for h_t in (7.68, 9.76, 11.82):
        fbox("MesseCladWhiteDE", 0.5 * (r_a + r_b), h_t, r_b - r_a + 0.10, 0.13, 0.26, off=0.20)
    # white mid band + small dark rectangular ribbon/office windows (6 across right section)
    fbox("MesseCladWhiteDE", 0.5 * (r_a + r_b), 7.66, r_b - r_a + 0.2, 0.06, 0.20, off=0.16)
    for k in range(6):
        sc_w = 3.4 + 4.7 * k
        fq("MesseSteelFrameDE", sc_w - 1.06, sc_w + 1.06, 4.66, 5.74, off=0.145)
        fq("MesseWindowDarkDE", sc_w - 0.94, sc_w + 0.94, 4.76, 5.64, off=0.165)
    fbox("MesseCladWhiteDE", 15.4, 4.58, 25.6, 0.10, 0.22, off=0.18)  # continuous white sill band
    # subtle horizontal lower-wall reveal line + dark plinth
    fbox("MesseCladCharcDE", Ln * 0.5, 0.32, Ln + 0.10, 0.64, 0.30, off=0.13)

    # ---- 3. Glazed entrance portal left half (s 30.5 .. 62.6): full-height 2-row curtain wall
    #         with the bold crimson spandrel band at mid-height (4.0..6.35 m) above the glazed doors ----
    p_a, p_b = 30.5, 62.6
    bays_p = 16
    bw_p = (p_b - p_a) / bays_p
    for bi in range(bays_p):
        s0 = p_a + bi * bw_p + 0.075
        s1 = p_a + (bi + 1) * bw_p - 0.075
        fq("ShopSign_MesseGlassBlue", s0, s1, 0.64, 3.98, off=0.105)
        fq("ShopSign_MesseGlassBlue", s0, s1, 6.48, 9.70, off=0.105)
        fq("ShopSign_MesseGlassBlue", s0, s1, 9.82, 11.78, off=0.105)
    for bi in range(bays_p + 1):
        fbox("MesseCladWhiteDE", p_a + bi * bw_p, 2.31, 0.125, 3.42, 0.25, off=0.20)
        fbox("MesseCladWhiteDE", p_a + bi * bw_p, 9.13, 0.125, 5.40, 0.25, off=0.20)
    for h_t in (0.62, 4.00, 6.42, 9.76, 11.82):
        fbox("MesseCladWhiteDE", 0.5 * (p_a + p_b), h_t, p_b - p_a + 0.12, 0.15, 0.27, off=0.20)
    # entrance doors ground floor: dark steel portals + glazed doors + small blue header sign
    for d_s in (35.8, 40.4, 45.0, 49.6, 54.2, 58.8):
        fq("MesseSteelFrameDE", d_s - 1.30, d_s + 1.30, 0.62, 3.46, off=0.135)
        fq("ShopSign_MesseGlassBlue", d_s - 1.16, d_s - 0.04, 0.68, 3.34, off=0.155)
        fq("ShopSign_MesseGlassBlue", d_s + 0.04, d_s + 1.16, 0.68, 3.34, off=0.155)
        fbox("MesseSteelFrameDE", d_s, 2.01, 0.10, 2.70, 0.22, off=0.19)
        # small blue entrance header sign above each door pair
        a = NP(d_s - 1.02, 0.19); b = NP(d_s + 1.02, 0.19)
        _add_sign_quad_out(
            sc,
            (a[0], y0 + 3.50, a[1]), (b[0], y0 + 3.50, b[1]),
            (b[0], y0 + 3.92, b[1]), (a[0], y0 + 3.92, a[1]),
            "ShopSign_ROTHENBACH_HALLE_BLUE", (nx, 0.0, nz),
        )
    # BOLD CRIMSON-RED SPANDREL BAND at mid-height between the door row and the upper glazing (7 panels)
    red_a, red_b = 30.5, 62.6
    n_red = 7
    rw = (red_b - red_a) / n_red
    for ri in range(n_red):
        fq("MesseCrimsonDE", red_a + ri * rw + 0.075, red_a + (ri + 1) * rw - 0.075, 4.06, 6.36, off=0.125)
    for ri in range(n_red + 1):
        fbox("MesseCladWhiteDE", red_a + ri * rw, 5.21, 0.16, 2.42, 0.28, off=0.205)
    for h_t in (4.00, 6.42):
        fbox("MesseCladWhiteDE", 0.5 * (red_a + red_b), h_t, red_b - red_a + 0.12, 0.14, 0.28, off=0.205)

    # ---- 4. East sign wing (v2 -> v5): silver ribbed cladding + blue 'Rothenbach-Halle' lettering ----
    uex, uez = 0.1818, 0.9833        # tangent along east wall (v2 -> v5, heading SSE)
    nex, nez = 0.9833, -0.1818       # outward normal (east / NE)
    yaw_e = math.atan2(-uez, uex)    # -79.53 deg

    def EP(sE: float, off: float = 0.12) -> tuple[float, float]:
        return (v2[0] + uex * sE + nex * off, v2[1] + uez * sE + nez * off)

    def _e_clear(s0: float, s1: float, off_try: float) -> bool:
        # Verify the outward offset strip is clear of the narrow east service-lane asphalt (road_hits=0)
        for t_ in (0.0, 0.25, 0.5, 0.75, 1.0):
            p = EP(s0 + (s1 - s0) * t_, off_try)
            if probe.is_asphalt(p[0], p[1]):
                return False
        return True

    def eq(mat: str, s0: float, s1: float, h0: float, h1: float, off: float = 0.10) -> None:
        if not _e_clear(s0, s1, off + 0.12):
            # keep the lower portion flush if the outward offset hits asphalt
            if not _e_clear(s0, s1, 0.02):
                return
            off = 0.015
        a = EP(s0, off); b = EP(s1, off)
        _add_sign_quad_out(
            sc,
            (a[0], y0 + h0, a[1]), (b[0], y0 + h0, b[1]),
            (b[0], y0 + h1, b[1]), (a[0], y0 + h1, a[1]),
            mat, (nex, 0.0, nez),
        )

    def ebox(mat: str, sE_c: float, h_c: float, w_u: float, h_v: float, depth: float, off: float = 0.18) -> None:
        if h_c - h_v * 0.5 < 6.2:
            p = EP(sE_c, off + depth * 0.5 + 0.12)
            if probe.is_asphalt(p[0], p[1]):
                return
        p = EP(sE_c, off)
        _add_box_rot(sc, p[0], y0 + h_c, p[1], w_u, h_v, depth, yaw_e, mat, uv_scale=0.45)

    # full-height silver standing-seam aluminum cladding on visible east wing (chunked so asphalt-adjacent
    # stretches of the narrow east service lane stay 100% clear: road_hits=0)
    s_c = 0.05
    while s_c < 61.9:
        eq("ShopSign_MesseAlumRib", s_c, min(62.0, s_c + 1.95), 0.65, 12.73, off=0.085)
        s_c += 2.0
    # east frieze / eave fascia (high above road, always clear)
    pe = EP(30.0, 0.22)
    _add_box_rot(sc, pe[0], y0 + 12.84, pe[1], 60.7, 0.36, 0.62, yaw_e, "MesseAluminumFasciaDE", uv_scale=0.4)
    # red corner return wrapping around the NE corner onto the east wing (sE 0 .. 10.4)
    eq("MesseCrimsonDE", 0.10, 5.10, 4.06, 6.36, off=0.13)
    eq("MesseCrimsonDE", 5.28, 10.30, 4.06, 6.36, off=0.13)
    ebox("MesseCladWhiteDE", 5.19, 5.21, 0.16, 2.42, 0.27, off=0.20)
    ebox("MesseCladWhiteDE", 5.2, 4.00, 10.4, 0.14, 0.27, off=0.20)
    ebox("MesseCladWhiteDE", 5.2, 6.42, 10.4, 0.14, 0.27, off=0.20)
    # ground-floor glazing strip along east wing base (doors/windows with white mullions)
    ea, eb = 2.0, 58.0
    ebays = 22
    ebw = (eb - ea) / ebays
    for bi in range(ebays):
        s0 = ea + bi * ebw + 0.07
        s1 = ea + (bi + 1) * ebw - 0.07
        eq("ShopSign_MesseGlassBlue", s0, s1, 0.68, 3.20, off=0.135)
    for bi in range(ebays + 1):
        ebox("MesseCladWhiteDE", ea + bi * ebw, 1.94, 0.11, 2.58, 0.22, off=0.22)
    # horizontal transoms chunked with clearance
    s_c = ea
    while s_c < eb - 0.5:
        s_end = min(eb, s_c + 4.0)
        for h_t in (0.66, 3.20):
            if _e_clear(s_c, s_end, 0.30):
                mid = EP(0.5 * (s_c + s_end), 0.22)
                _add_box_rot(sc, mid[0], y0 + h_t, mid[1], s_end - s_c + 0.08, 0.14, 0.24, yaw_e, "MesseCladWhiteDE", uv_scale=0.45)
        s_c += 4.0
    # dark plinth band along east base (chunked clear of asphalt)
    s_c = 0.1
    while s_c < 62.0:
        s_end = min(62.0, s_c + 3.9)
        if _e_clear(s_c, s_end, 0.30):
            mid = EP(0.5 * (s_c + s_end), 0.13)
            _add_box_rot(sc, mid[0], y0 + 0.32, mid[1], s_end - s_c + 0.06, 0.64, 0.28, yaw_e, "MesseCladCharcDE", uv_scale=0.45)
        s_c += 4.0
    # BLUE WALL LETTERING: "Rothenbach-Halle" + Messe square logo on ribbed silver wing (14m x 3.4m)
    eq("ShopSign_ROTHENBACH_WALLTEXT", 4.5, 18.5, 4.9, 8.3, off=0.14)

    # ---- 4b. Attached silver-grey corrugated sign wing beyond far-left corner v2 (s 63.4..72.6) ----
    # (replaces OSM way/323837251; visible at the screen-left end of the north facade under the NW forecourt
    #  camera, bearing the large blue 'Rothenbach-Halle' + Messe lettering exactly as in commons_08.jpg)
    wm = NP(67.55, -1.98)
    _add_box_rot(sc, wm[0], y0 + 6.35, wm[1], 8.5, 12.3, 4.06, yaw_n, "ShopSign_MesseAlumRib", uv_scale=0.34)
    wf = NP(67.55, 0.15)
    _add_box_rot(sc, wf[0], y0 + 12.58, wf[1], 8.55, 0.36, 0.42, yaw_n, "MesseAluminumFasciaDE", uv_scale=0.4)
    _add_box_rot(sc, wf[0], y0 + 0.34, wf[1], 8.45, 0.68, 0.36, yaw_n, "MesseCladCharcDE", uv_scale=0.4)
    a = NP(63.40, 0.13); b = NP(71.58, 0.13)
    _add_sign_quad_out(
        sc,
        (a[0], y0 + 4.15, a[1]), (b[0], y0 + 4.15, b[1]),
        (b[0], y0 + 10.95, b[1]), (a[0], y0 + 10.95, a[1]),
        "ShopSign_ROTHENBACH_WALLTEXT", (nx, 0.0, nz),
    )
    # vertical glazed slot windows at ground floor on the wing north face
    for w_s in (64.5, 66.3, 68.1, 69.9):
        fq("MesseCladWhiteDE", w_s - 0.42, w_s + 0.42, 0.95, 4.05, off=0.135)
        fq("ShopSign_MesseGlassBlue", w_s - 0.32, w_s + 0.32, 1.05, 3.95, off=0.155)

    # ---- 4c. NW annex front facade (c_annex -> d_annex, 32.7 m; the protruding entrance/foyer block that
    #          dominates the real commons_08 photo at 24-40 m from the camera): clean white lower wall with
    #          two neat rows of dark ribbon/clerestory windows, bold crimson panel band above the glazed
    #          side entrance at the east end, and a full-width 2-row white-mullion glass curtain wall above. ----
    cA = (6687.81, -4048.11)
    LA = 32.72
    uAx, uAz = 0.9833, -0.1812
    nAx, nAz = -0.1812, -0.9833
    yaw_a = math.atan2(-uAz, uAx)

    def AP(sA: float, off: float = 0.12) -> tuple[float, float]:
        return (cA[0] + uAx * sA + nAx * off, cA[1] + uAz * sA + nAz * off)

    def aq(mat: str, s0: float, s1: float, h0: float, h1: float, off: float = 0.11) -> None:
        a = AP(s0, off); b = AP(s1, off)
        _add_sign_quad_out(
            sc,
            (a[0], y0 + h0, a[1]), (b[0], y0 + h0, b[1]),
            (b[0], y0 + h1, b[1]), (a[0], y0 + h1, a[1]),
            mat, (nAx, 0.0, nAz),
        )

    def abox(mat: str, s_c: float, h_c: float, w_u: float, h_v: float, depth: float, off: float = 0.18) -> None:
        p = AP(s_c, off)
        _add_box_rot(sc, p[0], y0 + h_c, p[1], w_u, h_v, depth, yaw_a, mat, uv_scale=0.45)

    # dark plinth band + aluminum eave fascia wrapping the annex front
    abox("MesseCladCharcDE", LA * 0.5, 0.32, LA + 0.08, 0.64, 0.30, off=0.13)
    abox("MesseAluminumFasciaDE", LA * 0.5, 12.84, LA + 0.60, 0.36, 0.62, off=0.22)
    abox("MesseCladWhiteDE", LA * 0.5, 12.63, LA + 0.55, 0.16, 0.50, off=0.22)
    # aluminum ribbed frieze strip under the fascia across the whole annex front
    aq("ShopSign_MesseAlumRib", 0.2, LA - 0.2, 12.40, 12.72, off=0.095)
    # Row of small dark rectangular clerestory/office windows on the white lower wall (8 across, h 3.30..4.22)
    for k in range(8):
        sw = 2.1 + 3.30 * k
        aq("MesseSteelFrameDE", sw - 0.66, sw + 0.66, 3.24, 4.28, off=0.140)
        aq("MesseWindowDarkDE", sw - 0.58, sw + 0.58, 3.30, 4.22, off=0.160)
    abox("MesseCladWhiteDE", 12.6, 3.18, 23.8, 0.08, 0.20, off=0.165)  # white sill line
    abox("MesseCladWhiteDE", 12.6, 4.92, 23.8, 0.09, 0.20, off=0.165)  # white band under curtain wall
    # Full-width upper 2-row white-mullion glass curtain wall (sA 0.8..31.9, h 5.35..12.38)
    ua, ub = 0.8, 31.9
    bays_a = 12
    bwa = (ub - ua) / bays_a
    for bi in range(bays_a):
        s0 = ua + bi * bwa + 0.075
        s1 = ua + (bi + 1) * bwa - 0.075
        aq("ShopSign_MesseGlassBlue", s0, s1, 5.42, 8.80, off=0.105)
        aq("ShopSign_MesseGlassBlue", s0, s1, 8.96, 12.28, off=0.105)
    for bi in range(bays_a + 1):
        abox("MesseCladWhiteDE", ua + bi * bwa, 8.88, 0.115, 7.56, 0.24, off=0.20)
    for h_t in (5.36, 8.88, 12.32):
        abox("MesseCladWhiteDE", 0.5 * (ua + ub), h_t, ub - ua + 0.10, 0.13, 0.26, off=0.20)
    # East-end entrance bay (sA 23.6..32.2): glazed side doors + bold crimson spandrel band at h 4.80..6.15
    da, db = 24.2, 31.7
    dbays = 3
    dbw = (db - da) / dbays
    for bi in range(dbays):
        s0 = da + bi * dbw + 0.08
        s1 = da + (bi + 1) * dbw - 0.08
        aq("ShopSign_MesseGlassBlue", s0, s1, 0.68, 4.62, off=0.115)
    for bi in range(dbays + 1):
        abox("MesseCladWhiteDE", da + bi * dbw, 2.65, 0.14, 4.05, 0.26, off=0.21)
    for h_t in (0.66, 4.66):
        abox("MesseCladWhiteDE", 0.5 * (da + db), h_t, db - da + 0.12, 0.15, 0.27, off=0.21)
    abox("MesseSteelFrameDE", 0.5 * (da + db), 1.55, 0.12, 1.80, 0.24, off=0.22)
    ra, rb = 23.6, 32.2
    n_red_a = 3
    rwa = (rb - ra) / n_red_a
    for ri in range(n_red_a):
        aq("MesseCrimsonDE", ra + ri * rwa + 0.075, ra + (ri + 1) * rwa - 0.075, 4.86, 6.14, off=0.125)
    for ri in range(n_red_a + 1):
        abox("MesseCladWhiteDE", ra + ri * rwa, 5.50, 0.16, 1.40, 0.28, off=0.205)
    for h_t in (4.80, 6.20):
        abox("MesseCladWhiteDE", 0.5 * (ra + rb), h_t, rb - ra + 0.12, 0.14, 0.28, off=0.205)

    # ---- 5. Wide interlocking Betonpflaster forecourt plaza (north of hall, clear of asphalt only) ----
    step_s, step_o = 2.6, 2.75
    s_cur = -8.0
    while s_cur < 72.0:
        o_cur = 1.0
        while o_cur < 66.0:
            sc0, sc1 = s_cur, s_cur + step_s
            oc0, oc1 = o_cur, o_cur + step_o
            pts_chk = [NP(sc0, oc0), NP(sc1, oc0), NP(sc1, oc1), NP(sc0, oc1), NP(0.5 * (sc0 + sc1), 0.5 * (oc0 + oc1))]
            if not any(probe.is_asphalt(px, pz) for px, pz in pts_chk):
                # inside sector bbox margin
                if all(bbox[0] + 3 < px < bbox[1] - 3 and bbox[2] + 3 < pz < bbox[3] - 3 for px, pz in pts_chk):
                    locs = [sc.to_local(px, probe.ground_y(px, pz) + 0.032, pz) for px, pz in (NP(sc0, oc0), NP(sc1, oc0), NP(sc1, oc1), NP(sc0, oc1))]
                    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "ShopSign_BetonpflasterWarm", uv_scale=0.42, force_up=True)
            o_cur += step_o
        s_cur += step_s
    # 5b. Fine-fill pass (0.65 x 0.69 m subcells) around asphalt boundaries so no green terrain wedges
    #     remain inside the Betonpflaster plaza visible in commons_08 (keeps road_hits=0: subcells touching
    #     asphalt are simply skipped).
    s_cur = -8.0
    while s_cur < 72.0:
        o_cur = 1.0
        while o_cur < 66.0:
            sc0, sc1 = s_cur, s_cur + step_s
            oc0, oc1 = o_cur, o_cur + step_o
            pts_chk = [NP(sc0, oc0), NP(sc1, oc0), NP(sc1, oc1), NP(sc0, oc1), NP(0.5 * (sc0 + sc1), 0.5 * (oc0 + oc1))]
            cell_hit = any(probe.is_asphalt(px, pz) for px, pz in pts_chk)
            if cell_hit and o_cur < 66.0:
                nsub = 4
                ds = step_s / nsub
                do = step_o / nsub
                for iu in range(nsub):
                    for iv in range(nsub):
                        a0, a1 = sc0 + iu * ds, sc0 + (iu + 1) * ds
                        b0, b1 = oc0 + iv * do, oc0 + (iv + 1) * do
                        sub = [NP(a0, b0), NP(a1, b0), NP(a1, b1), NP(a0, b1), NP(0.5 * (a0 + a1), 0.5 * (b0 + b1))]
                        sub_hit = any(probe.is_asphalt(px, pz) for px, pz in sub)
                        if not sub_hit:
                            if all(bbox[0] + 3 < px < bbox[1] - 3 and bbox[2] + 3 < pz < bbox[3] - 3 for px, pz in sub):
                                locs = [sc.to_local(px, probe.ground_y(px, pz) + 0.036, pz) for px, pz in sub[:4]]
                                sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "ShopSign_BetonpflasterWarm", uv_scale=0.42, force_up=True)
                        else:
                            # second-level 2x2 fill (0.325 m) jagged edge cleanup so no green teeth show along the lane
                            n2 = 2
                            for ju in range(n2):
                                for jv in range(n2):
                                    c0, c1 = a0 + ju * (ds / n2), a0 + (ju + 1) * (ds / n2)
                                    d0, d1 = b0 + jv * (do / n2), b0 + (jv + 1) * (do / n2)
                                    ss = [NP(c0, d0), NP(c1, d0), NP(c1, d1), NP(c0, d1), NP(0.5 * (c0 + c1), 0.5 * (d0 + d1))]
                                    if any(probe.is_asphalt(px, pz) for px, pz in ss):
                                        continue
                                    if all(bbox[0] + 3 < px < bbox[1] - 3 and bbox[2] + 3 < pz < bbox[3] - 3 for px, pz in ss):
                                        locs = [sc.to_local(px, probe.ground_y(px, pz) + 0.040, pz) for px, pz in ss[:4]]
                                        sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "ShopSign_BetonpflasterWarm", uv_scale=0.42, force_up=True)
            o_cur += step_o
        s_cur += step_s

    # east-side plaza apron in front of the lettered east wing (clear cells only)
    for se_i in range(8):
        for oe_i in range(5):
            s0e, s1e = se_i * 4.2, (se_i + 1) * 4.2
            o0e, o1e = 1.0 + oe_i * 3.2, 1.0 + (oe_i + 1) * 3.2
            pts_chk = [EP(s0e, o0e), EP(s1e, o0e), EP(s1e, o1e), EP(s0e, o1e), EP(0.5 * (s0e + s1e), 0.5 * (o0e + o1e))]
            if not any(probe.is_asphalt(px, pz) for px, pz in pts_chk):
                if all(bbox[0] + 3 < px < bbox[1] - 3 and bbox[2] + 3 < pz < bbox[3] - 3 for px, pz in pts_chk):
                    locs = [sc.to_local(px, probe.ground_y(px, pz) + 0.032, pz) for px, pz in (EP(s0e, o0e), EP(s1e, o0e), EP(s1e, o1e), EP(s0e, o1e))]
                    sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], "ShopSign_BetonpflasterWarm", uv_scale=0.42, force_up=True)

    # ---- 6. Forecourt / corner native trees (verified clear of asphalt) ----
    _safe_add_tree(sc, [
        (6681.2, -4039.9, "linden", 1.16, 30.0),
        (6681.0, -4052.1, "oak", 1.22, 110.0),
        (6664.0, -4058.0, "linden", 1.10, 190.0),
        (6703.3, -4074.5, "linden", 1.12, 260.0),
        (6727.6, -4074.9, "oak", 1.24, 330.0),
        (6744.5, -4049.6, "linden", 1.10, 45.0),
        (6761.1, -4058.7, "birch", 1.08, 125.0),
        (6762.0, -4065.0, "linden", 1.14, 205.0),
    ], bbox, probe=probe)

# ==============================================================================
# Viaduct acoustic barriers + parking bays with parked cars
# ==============================================================================

VIADUCT_CENTER = [
    (5484.4, -3512.4), (5561.2, -3591.0), (5615.8, -3655.8), (5649.8, -3681.0),
    (5701.0, -3699.2), (5758.0, -3726.7), (5854.2, -3758.1), (5932.8, -3771.6),
    (6016.8, -3778.2), (6085.0, -3784.0), (6148.0, -3789.2), (6240.3, -3800.7),
    (6333.8, -3815.5), (6419.0, -3838.8), (6538.5, -3856.7), (6647.7, -3859.8),
    (6773.8, -3874.2), (6800.0, -3875.8),
]


def _add_viaduct_acoustic_barriers(sc: MapScene, probe: MapScene, x_min: float, x_max: float) -> None:
    """Continuous A49 viaduct concrete parapets, bridges piers at elevated spans, smooth spline-offset
    acoustic sound panels, and bridge expansion joints along verified clear outer edges."""
    pts = VIADUCT_CENTER
    # Resample centerline at uniform ~14m arc-length stations with central-difference smooth tangents
    arr = np.array(pts, dtype=float)
    seg = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    s_acc = np.concatenate([[0.0], np.cumsum(seg)])
    total = float(s_acc[-1])
    step = 14.0
    M = max(2, int(round(total / step)) + 1)
    ss = np.linspace(0.0, total, M)
    cx_a = np.interp(ss, s_acc, arr[:, 0])
    cz_a = np.interp(ss, s_acc, arr[:, 1])
    tx_a = np.gradient(cx_a, ss)
    tz_a = np.gradient(cz_a, ss)
    tl_a = np.hypot(tx_a, tz_a)
    tx_a /= tl_a
    tz_a /= tl_a
    nx_a, nz_a = -tz_a, tx_a

    def _sta_clear(px: float, pz: float, nxv: float, nzv: float, sg: float, uxv: float, uzv: float) -> bool:
        if not (5402.0 < px < 6798.0 and -4248.0 < pz < -3502.0):
            return False
        for d_off in (-0.55, 0.0, 0.30, 1.15):
            if probe.is_asphalt(px + nxv * d_off * sg, pz + nzv * d_off * sg):
                return False
        for d_tan in (-0.85, 0.0, 0.85):
            if probe.is_asphalt(px + uxv * d_tan, pz + uzv * d_tan):
                return False
        return True

    for sgn in (-1.0, 1.0):
        clear_grid = []
        lo_arr = [None] * M
        hi_arr = [None] * M
        for i in range(M):
            runs = []
            st = None
            off = 6.0
            while off <= 34.0:
                ok = _sta_clear(cx_a[i] + nx_a[i] * off * sgn, cz_a[i] + nz_a[i] * off * sgn, nx_a[i], nz_a[i], sgn, tx_a[i], tz_a[i])
                if ok and st is None:
                    st = off
                if (not ok or off >= 33.99) and st is not None:
                    en = off if ok else off - 0.5
                    runs.append((st, en))
                    st = None
                off += 0.5
            if runs:
                lo_arr[i] = runs[0][0]
                hi_arr[i] = runs[0][1]
        # Constrained Laplacian smoothing within valid clear run bounds
        off_s = [lo_arr[i] if lo_arr[i] is not None else 15.0 for i in range(M)]
        for _ in range(320):
            new_s = list(off_s)
            for i in range(1, M - 1):
                if lo_arr[i] is None:
                    continue
                v = 0.25 * off_s[i - 1] + 0.5 * off_s[i] + 0.25 * off_s[i + 1]
                new_s[i] = min(hi_arr[i], max(lo_arr[i], v))
            off_s = new_s
        # Build continuous ribbon segments (joined across consecutive stations, split only where x_min/x_max slice)
        # Group consecutive valid stations whose midpoint x lies in [x_min, x_max]
        run_buf: list[tuple[float, float, float, float, float]] = []
        runs_to_emit: list[list[tuple[float, float, float, float, float]]] = []

        def _flush() -> None:
            nonlocal run_buf
            if len(run_buf) >= 2:
                runs_to_emit.append(run_buf)
            run_buf = []

        for i in range(M - 1):
            if lo_arr[i] is None or lo_arr[i + 1] is None:
                _flush()
                continue
            ax = cx_a[i] + nx_a[i] * off_s[i] * sgn
            az = cz_a[i] + nz_a[i] * off_s[i] * sgn
            bx = cx_a[i + 1] + nx_a[i + 1] * off_s[i + 1] * sgn
            bz = cz_a[i + 1] + nz_a[i + 1] * off_s[i + 1] * sgn
            mx_ = 0.5 * (ax + bx)
            if not (x_min <= mx_ <= x_max):
                _flush()
                continue
            run_buf.append((ax, az, bx, bz, float(i)))
        _flush()

        for run in runs_to_emit:
            # Merge 3 stations (~42m) per panel so GLB budget stays comfortably <= 2.18 MiB
            n_st = len(run)
            idx = 0
            while idx < n_st:
                j_end = min(n_st, idx + 3)
                p_line = [(run[idx][0], run[idx][1])]
                for k in range(idx, j_end):
                    p_line.append((run[k][2], run[k][3]))
                ax, az = p_line[0]
                bx, bz = p_line[-1]
                dx, dz = bx - ax, bz - az
                sub_L = math.hypot(dx, dz)
                if sub_L < 2.0:
                    idx = j_end
                    continue
                ux, uz = dx / sub_L, dz / sub_L
                seg_nx, seg_nz = -uz, ux
                seg_yaw = math.atan2(-uz, ux)
                ys_p = [probe.ground_y(p[0], p[1]) for p in p_line]
                k_start = int(run[idx][4])
                k_end = min(M - 1, int(run[j_end - 1][4]) + 1)
                deck_vals = [probe.road_y(float(cx_a[k]), float(cz_a[k])) for k in range(k_start, k_end + 1)]
                mx_ = 0.5 * (ax + bx)
                mz_ = 0.5 * (az + bz)
                gy_lo = min(ys_p)
                gy_hi = max(ys_p)
                deck_y_mid = float(np.median(deck_vals))
                deck_jump = abs(deck_vals[-1] - deck_vals[0])
                elevated = (deck_y_mid - gy_hi) > 2.2
                if not (_box_rot_clear(probe, ax, az, 0.6, 0.6, seg_yaw) and _box_rot_clear(probe, bx, bz, 0.6, 0.6, seg_yaw) and _box_rot_clear(probe, mx_, mz_, 0.7, 0.7, seg_yaw)):
                    idx = j_end
                    continue
                if not _box_rot_clear(probe, mx_, mz_, sub_L, 0.50, seg_yaw):
                    idx = j_end
                    continue
                if elevated:
                    base_y = gy_lo - 1.4
                    pier_top = deck_y_mid + 0.95
                    if _box_rot_clear(probe, mx_, mz_, sub_L * 0.50, 2.35, seg_yaw):
                        _add_box_rot(sc, mx_, 0.5 * (base_y + pier_top), mz_, sub_L * 0.34, pier_top - base_y, 1.45, seg_yaw, "MesseRetainingConcreteDE", uv_scale=0.35)
                        _add_box_rot(sc, mx_, pier_top - 0.35, mz_, sub_L * 0.48, 0.85, 2.25, seg_yaw, "MesseRetainingConcreteDE", uv_scale=0.35)
                    _add_box_rot(sc, mx_, deck_y_mid + 0.60, mz_, sub_L + 0.06, 1.20, 0.46, seg_yaw, "MesseRetainingConcreteDE", uv_scale=0.35)
                    bar_base = deck_y_mid + 1.20
                    plinth_h = 0.0
                else:
                    bar_base = gy_hi + 0.72
                    plinth_h = 0.0
                    # Cycle 5: light stepped warm-grey retaining wall (replaces dark raw concrete box) —
                    # base follows local terrain (gy_lo-0.9) to bar_base, split into 2 vertical relief bands
                    wall_mat_r = "MesseRetainingConcreteDE"
                    base_y = gy_lo - 0.95
                    wh = max(0.65, bar_base - base_y)
                    _add_box_rot(sc, mx_, 0.5 * (base_y + bar_base), mz_, sub_L + 0.06, wh, 0.40, seg_yaw, wall_mat_r, uv_scale=0.35)
                    # stepped toe ledge at grade + horizontal expansion joint shadow band
                    _add_box_rot(sc, mx_, gy_hi + 0.12, mz_, sub_L + 0.10, 0.26, 0.62, seg_yaw, wall_mat_r, uv_scale=0.35)
                    _add_box_rot(sc, mx_, bar_base - 0.20, mz_, sub_L + 0.08, 0.16, 0.48, seg_yaw, "MesseCladSilverDE", uv_scale=0.4)
                panel_h = 3.0
                panel_mat = "AcousticPanelDE" if ((k_start // 3 + int(sgn)) % 2 == 0) else "AcousticPanelLightDE"
                _add_box_rot(sc, mx_, bar_base + panel_h * 0.5, mz_, sub_L * 0.985, panel_h, 0.16, seg_yaw, panel_mat, uv_scale=0.45)
                # add subtle horizontal panel rib bands (light steel accent)
                for hb_r in (0.34, 0.68):
                    _add_box_rot(sc, mx_, bar_base + panel_h * hb_r, mz_, sub_L * 0.982, 0.06, 0.19, seg_yaw, "MesseSteelFrameDE", uv_scale=0.45)
                if _box_rot_clear(probe, mx_, mz_, sub_L + 0.08, 0.32, seg_yaw):
                    _add_box_rot(sc, mx_, bar_base + panel_h + 0.07, mz_, sub_L + 0.05, 0.16, 0.26, seg_yaw, "MesseSteelFrameDE", uv_scale=0.4)
                # Two H-beam posts per panel (strictly checked clear of GM_ASPHALT) + expansion joint at bridge widening
                for t_p in (0.06, 0.94):
                    px = ax + dx * t_p
                    pz = az + dz * t_p
                    if _box_rot_clear(probe, px, pz, 0.34, 0.36, seg_yaw):
                        _add_box_rot(sc, px, bar_base + panel_h * 0.5, pz, 0.22, panel_h + 0.20, 0.32, seg_yaw, "MesseSteelFrameDE", uv_scale=0.4)
                if (deck_jump > 0.70 or (elevated and abs(deck_y_mid - gy_hi) > 1.0)) and _box_rot_clear(probe, mx_, mz_, 0.30, 0.48, seg_yaw):
                    _add_box_rot(sc, mx_, bar_base + panel_h * 0.5, mz_, 0.12, panel_h - 0.06, 0.44, seg_yaw, "DockBumperRubberDE", uv_scale=0.4)
                idx = j_end


def _add_diag_beam(sc: MapScene, p0_w: tuple[float, float, float], p1_w: tuple[float, float, float], thick: float, mat: str) -> None:
    """Add an oriented square-section diagonal steel beam between two world points."""
    dx, dy, dz = p1_w[0] - p0_w[0], p1_w[1] - p0_w[1], p1_w[2] - p0_w[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.2:
        return
    xa = (dx / L, dy / L, dz / L)
    # Pick stable perpendicular basis
    if abs(xa[1]) < 0.85:
        ref = (0.0, 1.0, 0.0)
    else:
        ref = (1.0, 0.0, 0.0)
    ya = (
        ref[1] * xa[2] - ref[2] * xa[1],
        ref[2] * xa[0] - ref[0] * xa[2],
        ref[0] * xa[1] - ref[1] * xa[0],
    )
    yl = math.sqrt(ya[0] ** 2 + ya[1] ** 2 + ya[2] ** 2) or 1.0
    ya = (ya[0] / yl, ya[1] / yl, ya[2] / yl)
    za = (
        xa[1] * ya[2] - xa[2] * ya[1],
        xa[2] * ya[0] - xa[0] * ya[2],
        xa[0] * ya[1] - xa[1] * ya[0],
    )
    ht = thick * 0.5
    corners = [
        (-ht, -ht), (ht, -ht), (ht, ht), (-ht, ht)
    ]
    ends = []
    for p in (p0_w, p1_w):
        ring = []
        for u, v in corners:
            wx = p[0] + ya[0] * u + za[0] * v
            wy = p[1] + ya[1] * u + za[1] * v
            wz = p[2] + ya[2] * u + za[2] * v
            ring.append(sc.to_local(wx, wy, wz))
        ends.append(ring)
    r0, r1 = ends
    for i in range(4):
        j = (i + 1) % 4
        sc.mesh.add_quad_auto_uv(r0[i], r0[j], r1[j], r1[i], mat, uv_scale=0.5)
    sc.mesh.add_quad_auto_uv(r0[3], r0[2], r0[1], r0[0], mat, uv_scale=0.5)
    sc.mesh.add_quad_auto_uv(r1[0], r1[1], r1[2], r1[3], mat, uv_scale=0.5)


def _add_loading_canopy(sc: MapScene, probe: MapScene, p0: tuple[float, float], p1: tuple[float, float], out_n: tuple[float, float], depth: float = 3.4, h: float = 5.4, doors: int = 2, dock_offset: int = 0) -> None:
    """Continuous steel loading-dock canopy + roller shutter bays, concrete dock levelers,
    rubber bumpers & crisp TOR 01-04 number decals along a hall wall, strictly clear of asphalt."""
    ax, az = p0
    bx, bz = p1
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 6.0:
        return
    tx, tz = dx / L, dz / L
    nx, nz = out_n
    yaw = math.atan2(-tz, tx)
    # Check clearance along canopy footprint at multiple stations
    n_st = max(3, int(L / 5.0))
    for k in range(n_st + 1):
        t = k / n_st
        px = ax + dx * t + nx * depth * 0.55
        pz = az + dz * t + nz * depth * 0.55
        if not _box_rot_clear(probe, px, pz, 1.4, depth * 0.9, yaw):
            return
    # Ground profile along canopy
    gys = []
    for k in range(n_st + 1):
        t = k / n_st
        gys.append(probe.ground_y(ax + dx * t + nx * depth * 0.5, az + dz * t + nz * depth * 0.5))
    gy_hi = max(gys)
    mx = 0.5 * (ax + bx) + nx * depth * 0.5
    mz = 0.5 * (az + bz) + nz * depth * 0.5
    # Continuous canopy roof slab (dark steel + thin glass/translucent strip)
    _add_box_rot(sc, mx, gy_hi + h, mz, L + 0.6, 0.32, depth, yaw, "MesseCladCharcDE", uv_scale=0.4)
    _add_box_rot(sc, mx, gy_hi + h + 0.22, mz, L * 0.90, 0.10, depth * 0.55, yaw, "MesseGlassCanopyDE", uv_scale=0.5)
    # Front fascia beam
    fx = mx + nx * (depth * 0.48)
    fz = mz + nz * (depth * 0.48)
    _add_box_rot(sc, fx, gy_hi + h - 0.08, fz, L + 0.5, 0.56, 0.20, yaw, "MesseSteelFrameDE", uv_scale=0.4)
    # Support columns buried below lowest ground
    n_cols = max(2, int(round(L / 7.5)) + 1)
    for ci in range(n_cols):
        t = ci / max(1, n_cols - 1)
        cx_ = ax + dx * t + nx * (depth * 0.88)
        cz_ = az + dz * t + nz * (depth * 0.88)
        if not _box_rot_clear(probe, cx_, cz_, 0.5, 0.5, yaw):
            continue
        gy_c = probe.ground_y(cx_, cz_)
        gb = gy_c - 0.7
        top = gy_hi + h
        _add_box_rot(sc, cx_, 0.5 * (gb + top), cz_, 0.24, top - gb, 0.24, yaw, "MesseSteelFrameDE", uv_scale=0.45)
    # Loading dock roller-shutter doors, concrete dock leveler, rubber bumpers & TOR decal
    n_bays = max(1, int(doors))
    for bi in range(n_bays):
        u_c = (bi + 0.5) * L / n_bays
        wx = ax + tx * u_c + nx * 0.22
        wz = az + tz * u_c + nz * 0.22
        gy_w = probe.ground_y(ax + tx * u_c, az + tz * u_c)
        # Dark steel portal frame
        _add_box_rot(sc, wx, gy_w + 2.2, wz, 4.2, 4.8, 0.42, yaw, "MesseCladCharcDE", uv_scale=0.5)
        # Roller door panel (`GarageDoorSteelDE` / steel bay)
        wx2 = ax + tx * u_c + nx * 0.46
        wz2 = az + tz * u_c + nz * 0.46
        _add_box_rot(sc, wx2, gy_w + 1.95, wz2, 3.4, 3.7, 0.08, yaw, "GarageDoorSteelDE", uv_scale=0.5)
        # Concrete dock leveler platform + apron lip (only if clear of asphalt)
        lx = ax + tx * u_c + nx * 1.08
        lz = az + tz * u_c + nz * 1.08
        if _box_rot_clear(probe, lx, lz, 3.2, 1.25, yaw):
            gy_l = probe.ground_y(lx, lz)
            # Buried concrete pit/pedestal + steel leveler plate
            _add_box_rot(sc, lx, gy_l + 0.28, lz, 3.1, 0.68, 1.18, yaw, "concrete_conc", uv_scale=0.5)
            _add_box_rot(sc, lx, gy_l + 0.66, lz, 2.85, 0.08, 1.02, yaw, "MesseCladSilverDE", uv_scale=0.5)
            # Yellow/black hazard edge strip along front lip
            lx3 = ax + tx * u_c + nx * 1.68
            lz3 = az + tz * u_c + nz * 1.68
            _add_box_rot(sc, lx3, gy_l + 0.66, lz3, 2.85, 0.09, 0.14, yaw, "MesseFlagYellowDE", uv_scale=0.6)
            # Left & right rubber dock bumpers
            for side in (-1.0, 1.0):
                bx_b = wx2 + tx * (side * 1.82) + nx * 0.12
                bz_b = wz2 + tz * (side * 1.82) + nz * 0.12
                _add_box_rot(sc, bx_b, gy_w + 0.95, bz_b, 0.34, 0.82, 0.30, yaw, "DockBumperRubberDE", uv_scale=0.4)
        # Crisp dock number decal (TOR 01..04) mounted above roller door header
        di = ((dock_offset + bi) % 4) + 1
        d_x = ax + tx * u_c + nx * 0.48
        d_z = az + tz * u_c + nz * 0.48
        # Face outward along (nx, nz): box local front normal is (-s,-c). Choose yaw_s so (-s,-c)=(nx,nz)
        yaw_s = math.atan2(-nx, -nz)
        _add_sign_box_with_text(sc, d_x, gy_w + 4.42, d_z, 2.2, 0.66, 0.16, yaw_s, f"ShopSign_DOCK_{di:02d}", "MesseSteelFrameDE")


def _add_hall_downspouts(sc: MapScene, probe: MapScene, poly: list[list[float]], eave_y: float) -> None:
    """Add vertical rain downspouts at clear polygon corners of a hall."""
    n = len(poly)
    if n < 3:
        return
    for i in range(n):
        nx, nz, L0 = _poly_outward_normal(poly, i)
        nx2, nz2, L1 = _poly_outward_normal(poly, (i - 1) % n)
        # Bisector slightly outward at vertex i
        bx, bz = nx + nx2, nz + nz2
        bl = math.hypot(bx, bz) or 1.0
        bx, bz = bx / bl, bz / bl
        px, pz = poly[i][0] + bx * 0.22, poly[i][1] + bz * 0.22
        if probe.is_asphalt(px, pz) or probe.is_asphalt(poly[i][0] + bx * 0.45, poly[i][1] + bz * 0.45):
            continue
        gy = probe.ground_y(px, pz)
        lx, ly, lz = sc.to_local(px, gy, pz)
        z0 = gy - 0.35 - sc.anchor_y
        z1 = eave_y - sc.anchor_y
        if z1 - z0 < 1.5:
            continue
        sc.mesh.add_cylinder_world(lx, ly, z0, z1, 0.085, "MesseSteelFrameDE", segs=6, cap_top=True, cap_bottom=False)
        # Top elbow hopper collar connecting to eave gutter
        hx, hy, hz = sc.to_local(poly[i][0] + bx * 0.10, eave_y - 0.25, poly[i][1] + bz * 0.10)
        sc.mesh.add_box_world(
            (min(lx, hx) - 0.11, min(ly, hy) - 0.11, z1 - 0.42),
            (max(lx, hx) + 0.11, max(ly, hy) + 0.11, z1 + 0.04),
            "MesseSteelFrameDE",
        )


def _add_flagpole_banner(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, height: float, banner_mat: str, with_banner: bool = True) -> None:
    """Tall tapered exhibition flagpole with gold finial and vertical MESSE KASSEL banner."""
    if not _ring_clear(probe, wx, wz, 0.85):
        return
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.4, wz), probe.ground_y(wx - 0.4, wz), probe.ground_y(wx, wz + 0.4), probe.ground_y(wx, wz - 0.4))
    # Concrete footing collar buried below min ground
    _add_box_rot(sc, wx, gmin + 0.12, wz, 0.52, 0.95, 0.52, yaw_rad, "concrete_conc", uv_scale=0.5)
    _add_box_rot(sc, wx, gmin + 0.58, wz, 0.44, 0.14, 0.44, yaw_rad, "MesseCladSilverDE", uv_scale=0.5)
    # Galvanized/white steel mast 2 stacked segments (taper illusion)
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_base = gmin - 0.35 - sc.anchor_y
    z_top = gmin + height - sc.anchor_y
    sc.mesh.add_cylinder_world(lx, ly, z_base, z_top - height * 0.35, 0.085, "MesseSignWhiteDE", segs=8, cap_top=False, cap_bottom=False)
    sc.mesh.add_cylinder_world(lx, ly, z_top - height * 0.35, z_top, 0.055, "MesseSignWhiteDE", segs=8, cap_top=False, cap_bottom=False)
    # Gold finial ball at top
    sc.mesh.add_cylinder_world(lx, ly, z_top, z_top + 0.34, 0.13, "FlagBrassDE", segs=8, cap_top=True, cap_bottom=True)
    if with_banner and height >= 7.5:
        c, s = math.cos(yaw_rad), math.sin(yaw_rad)
        # Banner hangs from top down ~4.2m, extending 1.15m out from mast along local +x
        bw = 1.12
        bh_len = 4.15
        top_y = gmin + height - 0.25
        bot_y = top_y - bh_len
        bx0 = wx + c * 0.09
        bz0 = wz - s * 0.09
        bx1 = wx + c * (0.09 + bw)
        bz1 = wz - s * (0.09 + bw)
        # Double-sided texture quad (both normal directions) with 0..1 UVs
        p_t0 = (bx0, top_y, bz0)
        p_t1 = (bx1, top_y, bz1)
        p_b0 = (bx0, bot_y, bz0)
        p_b1 = (bx1, bot_y, bz1)
        nx_b, nz_b = -s, -c
        _add_sign_quad_out(sc, p_b0, p_b1, p_t1, p_t0, banner_mat, (nx_b, 0.0, nz_b))
        _add_sign_quad_out(sc, p_b0, p_b1, p_t1, p_t0, banner_mat, (-nx_b, 0.0, -nz_b))
        # Gold top/bottom banner crossbars
        _add_box_rot(sc, 0.5 * (bx0 + bx1), top_y + 0.04, 0.5 * (bz0 + bz1), bw + 0.16, 0.07, 0.07, yaw_rad, "FlagBrassDE", uv_scale=0.5)
        _add_box_rot(sc, 0.5 * (bx0 + bx1), bot_y - 0.03, 0.5 * (bz0 + bz1), bw + 0.12, 0.06, 0.06, yaw_rad, "FlagBrassDE", uv_scale=0.5)


def _add_bike_rack(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float) -> None:
    """German galvanized bicycle parking stand (Buegelparker): base plate + inverted-U hoop + cross bar."""
    if not _box_rot_clear(probe, wx, wz, 0.9, 1.7, yaw_rad):
        return
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.4, wz), probe.ground_y(wx - 0.4, wz))
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z0 = gmin - 0.18 - sc.anchor_y
    z1 = gmin + 0.86 - sc.anchor_y
    # Two vertical posts 0.72m apart along local x (yaw frame) + top bar + base rails
    _add_box_rot(sc, wx, gmin + 0.82, wz, 0.88, 0.075, 0.075, yaw_rad, "GalvSteelDE", uv_scale=0.5)
    _add_box_rot(sc, wx, gmin + 0.32, wz, 0.96, 1.08, 0.36, yaw_rad, "GalvSteelDE", uv_scale=0.5)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for sgn in (-0.38, 0.38):
        px = wx + sgn * c
        pz = wz - sgn * s
        plx, ply, plz = sc.to_local(px, gmin, pz)
        sc.mesh.add_cylinder_world(plx, ply, gmin - 0.22 - sc.anchor_y, gmin + 0.86 - sc.anchor_y, 0.032, "GalvSteelDE", segs=6, cap_top=True, cap_bottom=False)


def _add_aisle_floodlight_mast(sc: MapScene, probe: MapScene, wx: float, wz: float, height: float = 10.5, yaw_rad: float = 0.0) -> bool:
    """Tall parking-lot central aisle LED floodlight mast with double outreach arms & luminaires."""
    if not _ring_clear(probe, wx, wz, 0.9):
        return False
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.4, wz), probe.ground_y(wx - 0.4, wz), probe.ground_y(wx, wz + 0.4), probe.ground_y(wx, wz - 0.4))
    lx, ly, lz = sc.to_local(wx, gy, wz)
    z_bot = gmin - 0.40 - sc.anchor_y
    z_top = gmin + height - sc.anchor_y
    # Concrete foundation collar + galvanized steel tapered mast
    sc.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.72, 0.24, "concrete_conc", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, z_bot + 0.65, z_top, 0.095, "GalvSteelDE", segs=8, cap_top=True)
    # Double outreach arms (both sides along local x) + twin LED luminaire housings
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for sgn in (-1.0, 1.0):
        ax_c = wx + sgn * c * 0.62
        az_c = wz - sgn * s * 0.62
        _add_box_rot(sc, ax_c, gmin + height - 0.14, az_c, 1.30, 0.08, 0.09, yaw_rad, "GalvSteelDE", uv_scale=0.5)
        hx = wx + sgn * c * 1.26
        hz = wz - sgn * s * 1.26
        _add_box_rot(sc, hx, gmin + height - 0.22, hz, 0.68, 0.13, 0.30, yaw_rad, "plinth_dark_de", uv_scale=0.5)
        _add_box_rot(sc, hx, gmin + height - 0.31, hz, 0.54, 0.04, 0.22, yaw_rad, "SpandrelPanelDE", uv_scale=0.5)
    return True


def _add_parking_arrow(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, length: float = 3.2, width: float = 0.95, y_fn=None) -> None:
    """Crisp white painted directional lane arrow decal (RM_ArrowWhiteDE) seated +0.03m above bay/ground."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2w(lx: float, lz: float, lift: float = 0.032) -> tuple[float, float, float]:
        px = wx + lx * c + lz * s
        pz = wz - lx * s + lz * c
        if y_fn is not None:
            by = y_fn(px, pz)
        else:
            by = probe.ground_y(px, pz)
        return (px, by + lift, pz)

    hl = length * 0.5
    hw = width * 0.5
    shaft_l = length * 0.56
    head_l = length * 0.44
    # Shaft rectangle (2 tris)
    p0 = w2w(-hl, -hw * 0.36)
    p1 = w2w(-hl + shaft_l, -hw * 0.36)
    p2 = w2w(-hl + shaft_l, hw * 0.36)
    p3 = w2w(-hl, hw * 0.36)
    _add_quad_out(sc, p0, p1, p2, p3, "RM_ArrowWhiteDE", (0.0, 1.0, 0.0), uv_scale=0.5)
    # Head triangle (pointing along local +x)
    q0 = w2w(-hl + shaft_l - 0.04, -hw)
    q1 = w2w(hl, 0.0)
    q2 = w2w(-hl + shaft_l - 0.04, hw)
    _add_tri_out(sc, q0, q1, q2, "RM_ArrowWhiteDE", (0.0, 1.0, 0.0), uv_scale=0.5)


def _add_footpath_ribbon(sc: MapScene, probe: MapScene, pts: list[tuple[float, float]], width: float = 2.3, mat: str = "block_warm_de") -> None:
    """Terrain-clamped riverside gravel/paver footpath ribbon along a clear polyline (non-asphalt)."""
    # Densify polyline at ~3.2m steps
    dense: list[tuple[float, float]] = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / 3.2)))
        for k in range(n):
            t = k / n
            dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
    dense.append(pts[-1])
    hw = width * 0.5
    n_d = len(dense)
    for i in range(n_d - 1):
        ax, az = dense[i]
        bx, bz = dense[i + 1]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        # Verify all 6 samples clear of asphalt
        ok = True
        for sx, sz in ((ax, az), (bx, bz), (ax + nx * hw, az + nz * hw), (ax - nx * hw, az - nz * hw), (bx + nx * hw, bz + nz * hw), (bx - nx * hw, bz - nz * hw)):
            if probe.is_asphalt(sx, sz):
                ok = False
                break
        if not ok:
            continue
        a0 = sc.to_local(ax + nx * hw, probe.ground_y(ax + nx * hw, az + nz * hw) + 0.045, az + nz * hw)
        a1 = sc.to_local(ax - nx * hw, probe.ground_y(ax - nx * hw, az - nz * hw) + 0.045, az - nz * hw)
        b0 = sc.to_local(bx + nx * hw, probe.ground_y(bx + nx * hw, bz + nz * hw) + 0.045, bz + nz * hw)
        b1 = sc.to_local(bx - nx * hw, probe.ground_y(bx - nx * hw, bz - nz * hw) + 0.045, bz - nz * hw)
        sc.mesh.add_quad_auto_uv(a0, a1, b1, b0, mat, uv_scale=0.45, force_up=True)


def _parking_bay_clear(probe: MapScene, p0: tuple[float, float], p1: tuple[float, float], depth: float) -> bool:
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 2.0:
        return False
    ux, uz = dx / L, dz / L
    rx, rz = -uz, ux
    corners = [p0, p1, (p1[0] + rx * depth, p1[1] + rz * depth), (p0[0] + rx * depth, p0[1] + rz * depth)]
    for iu in range(10):
        for iv in range(10):
            u = iu / 9.0
            v = iv / 9.0
            wx = corners[0][0] * (1 - u) * (1 - v) + corners[1][0] * u * (1 - v) + corners[2][0] * u * v + corners[3][0] * (1 - u) * v
            wz = corners[0][1] * (1 - u) * (1 - v) + corners[1][1] * u * (1 - v) + corners[2][1] * u * v + corners[3][1] * (1 - u) * v
            if probe.is_asphalt(wx, wz):
                return False
    return True


def _add_parking_bay_with_cars(
    sc: MapScene,
    probe: MapScene,
    p0: tuple[float, float],
    p1: tuple[float, float],
    bays: int,
    angle_deg: float,
    depth: float,
    occupied_indices: list[int] | None = None,
    seed: int = 1,
) -> bool:
    """Add a clear parking bay apron and sculpted parked cars in selected stalls (0 wheel sink, 0 road hits)."""
    if not _parking_bay_clear(probe, p0, p1, depth):
        return False
    sc.add_parking_bay([p0, p1], bays=bays, angle_deg=angle_deg, surface="cobble_cool_de", with_cars=False, depth=depth)
    if not occupied_indices:
        return True
    ps = sc.parking_surfaces[-1]
    y_fn = ps["y_fn"]
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L_u = math.hypot(dx, dz)
    ux, uz = dx / L_u, dz / L_u
    vx, vz = -uz, ux
    L_v = depth
    bay_len = L_u / float(bays)
    rng = random.Random(seed)
    styles = ["sedan", "wagon", "van", "sedan", "wagon", "sedan"]
    colors = [
        (192, 195, 198), (32, 36, 42), (132, 36, 36), (34, 68, 124),
        (214, 210, 200), (58, 82, 66), (140, 145, 150), (92, 96, 102),
    ]
    ang = math.radians(angle_deg)
    # Stall nose direction: blend of normal (v) and tangent (u) depending on angle_deg
    if int(angle_deg) == 90:
        ax, az = vx, vz
    elif int(angle_deg) == 45:
        ax, az = ux * 0.707 + vx * 0.707, uz * 0.707 + vz * 0.707
    else:
        ax, az = math.sin(ang) * vx + math.cos(ang) * ux, math.sin(ang) * vz + math.cos(ang) * uz
    yaw_blender = -math.degrees(math.atan2(az, ax))
    for idx in occupied_indices:
        if not (0 <= idx < bays):
            continue
        u_mid = (idx + 0.5) * bay_len
        v_mid = L_v * 0.50
        wx = p0[0] + ux * u_mid + vx * v_mid
        wz = p0[1] + uz * u_mid + vz * v_mid
        if probe.is_asphalt(wx, wz):
            continue
        wy = y_fn(wx, wz)
        style = styles[(idx + seed) % len(styles)]
        col = colors[(idx * 3 + seed) % len(colors)]
        sc.add_parked_car((wx, wz), yaw_blender + (180.0 if (idx % 2 == 1) else 0.0), style=style, color=col, base_y_override=wy)
    return True


# ==============================================================================
# Cycle 4 helpers: clubhouse balconies/canopies/jetties, parking stalls/disabled bays,
# A49 gantries/lamps, Grunnelbach riparian boulders/reeds/shrubs
# ==============================================================================

def _add_club_balcony(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, width: float = 8.0, depth: float = 2.4, floor_y: float = 3.0) -> bool:
    """Timber viewing balcony projecting from a boathouse/clubhouse: deck joists, deck boards, rail posts & top rail."""
    if not _box_rot_clear(probe, wx, wz, depth + 0.4, width + 0.4, yaw_rad):
        return False
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return (wx + lx * c + lz * s, ly, wz - lx * s + lz * c)

    # Ground profile under deck footprint
    gys = [probe.ground_y(*w2w(lx, 0.0, lz)[0:3:2]) for lx in (-depth * 0.48, depth * 0.48) for lz in (-width * 0.46, 0.0, width * 0.46)]
    gy_hi = max(gys)
    gy_lo = min(gys)
    deck_y = gy_hi + floor_y
    # Deck slab built from timber joists + deck surface
    _add_box_rot(sc, wx, deck_y, wz, depth, 0.16, width, yaw_rad, "MesseTimberDeckDE", uv_scale=0.45)
    # Rim joist fascia around outer edge
    ox, _, oz = w2w(depth * 0.49, 0.0, 0.0)
    _add_box_rot(sc, ox, deck_y - 0.08, oz, 0.10, 0.26, width + 0.16, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    # Grounded support posts under outer corners + mid-span (buried below terrain so nothing floats)
    for lz_p in (-width * 0.46, 0.0, width * 0.46):
        px, _, pz = w2w(depth * 0.43, 0.0, lz_p)
        gy_p = probe.ground_y(px, pz)
        y_bot = gy_p - 0.65
        y_top = deck_y + 1.02
        _add_box_rot(sc, px, 0.5 * (y_bot + y_top), pz, 0.18, y_top - y_bot, 0.18, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    # Guardrail top & mid rails + vertical balusters along outer + side edges
    rx = wx + depth * 0.46 * c
    rz = wz - depth * 0.46 * s
    _add_box_rot(sc, rx, deck_y + 0.96, rz, 0.09, 0.09, width + 0.10, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    _add_box_rot(sc, rx, deck_y + 0.50, rz, 0.07, 0.07, width + 0.10, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    n_bal = max(4, int(round(width / 1.05)))
    for kb in range(n_bal + 1):
        lz_b = -width * 0.48 + width * kb / n_bal
        bx, _, bz = w2w(depth * 0.46, 0.0, lz_b)
        _add_box_rot(sc, bx, deck_y + 0.50, bz, 0.08, 0.92, 0.08, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    # Side return rails
    for sgn_s in (-1.0, 1.0):
        lz_s = sgn_s * width * 0.48
        sx, _, sz = w2w(0.0, 0.0, lz_s)
        _add_box_rot(sc, sx, deck_y + 0.96, sz, depth + 0.06, 0.08, 0.08, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
        _add_box_rot(sc, sx, deck_y + 0.50, sz, depth + 0.06, 0.06, 0.06, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
        # Front corner post up to top rail
        cx_, _, cz_ = w2w(depth * 0.46, 0.0, lz_s)
        _add_box_rot(sc, cx_, deck_y + 0.50, cz_, 0.12, 1.08, 0.12, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    return True


def _add_club_entrance_canopy(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, width: float = 4.8, depth: float = 2.4, h: float = 3.1) -> bool:
    """Timber-and-glass entrance canopy on clubhouse/boathouse entrance with angled brackets & light timber posts."""
    if not _box_rot_clear(probe, wx, wz, depth + 0.35, width + 0.35, yaw_rad):
        return False
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.6, wz), probe.ground_y(wx - 0.6, wz), probe.ground_y(wx, wz + 0.6), probe.ground_y(wx, wz - 0.6))
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # Sloped timber roof slab + central glass skylight strip
    _add_box_rot(sc, wx, gmin + h, wz, depth, 0.16, width, yaw_rad, "MesseTimberDeckDE", uv_scale=0.45)
    _add_box_rot(sc, wx, gmin + h + 0.12, wz, depth * 0.68, 0.05, width * 0.72, yaw_rad, "MesseGlassCanopyDE", uv_scale=0.5)
    # Front fascia edge beam
    fx = wx + depth * 0.47 * c
    fz = wz - depth * 0.47 * s
    _add_box_rot(sc, fx, gmin + h - 0.06, fz, 0.12, 0.26, width + 0.16, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
    # Two outer timber posts buried -0.55m into ground
    for sgn in (-1.0, 1.0):
        px = wx + (depth * 0.42) * c + (sgn * width * 0.44) * s
        pz = wz - (depth * 0.42) * s + (sgn * width * 0.44) * c
        if not _ring_clear(probe, px, pz, 0.25):
            continue
        gy_p = probe.ground_y(px, pz)
        yb = gy_p - 0.55
        yt = gmin + h
        _add_box_rot(sc, px, 0.5 * (yb + yt), pz, 0.16, yt - yb, 0.16, yaw_rad, "MesseTimberRailDE", uv_scale=0.45)
        # Small diagonal knee brace up to front fascia
        _add_diag_beam(sc, (px, gy_p + h - 1.15, pz), (fx - 0.65 * c, gmin + h - 0.05, fz + 0.65 * s), 0.08, "MesseTimberRailDE")
    return True


def _add_timber_jetty(sc: MapScene, probe: MapScene, p_start: tuple[float, float], p_end: tuple[float, float], width: float = 2.2, deck_rise: float = 0.34) -> bool:
    """Grounded timber mooring jetty (Steg) extending from bank out over waterway bank:
    plank decking, cross joists, stout timber piles buried into ground + boat mooring cleats.
    ZERO water quads: only timber structure, leaving live Sierra Water 100% uncovered."""
    ax, az = p_start
    bx, bz = p_end
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 3.0:
        return False
    ux, uz = dx / L, dz / L
    nx, nz = -uz, ux
    yaw = math.atan2(-uz, ux)
    # Verify entire jetty deck footprint clear of GM_ASPHALT
    n_st = max(4, int(L / 1.5))
    gys = []
    for k in range(n_st + 1):
        t = k / n_st
        cx_ = ax + dx * t
        cz_ = az + dz * t
        for q in (-width * 0.5, 0.0, width * 0.5):
            px, pz = cx_ + nx * q, cz_ + nz * q
            if probe.is_asphalt(px, pz):
                return False
        gys.append(probe.ground_y(cx_, cz_))
    gy_start = gys[0]
    gy_end = gys[-1]
    # Deck height: gently steps down with terrain but stays above ground everywhere (grounded on piles)
    # Use max(start ground) and slope slightly downward toward water end
    y_bank = gys[0]
    y_end = max(gys[-1] + 0.28, y_bank - 0.55)
    # Sample along jetty, clamp each deck point >= local ground + 0.18m so deck never buries into terrain
    # (4 long segments keeps vertex count compact while tracking the bank slope cleanly)
    seg_n = 4
    for si in range(seg_n):
        t0 = si / seg_n
        t1 = (si + 1) / seg_n
        tm = 0.5 * (t0 + t1)
        mx = ax + dx * tm
        mz = az + dz * tm
        gy_m = probe.ground_y(mx, mz)
        y_deck = max(gy_m + 0.18, y_bank + (y_end - y_bank) * tm)
        seg_l = L / seg_n
        # Timber plank deck slab + cross joist
        _add_box_rot(sc, mx, y_deck, mz, seg_l + 0.04, 0.14, width, yaw, "MesseTimberDeckDE", uv_scale=0.55)
        _add_box_rot(sc, mx, y_deck - 0.14, mz, 0.20, 0.14, width + 0.20, yaw, "MesseTimberRailDE", uv_scale=0.5)
    # Stout vertical timber piles (2 pairs at bank, mid, seaward end + 2 outer mooring bollards) buried deep
    for t_p in (0.06, 0.36, 0.68, 0.96):
        px0 = ax + dx * t_p
        pz0 = az + dz * t_p
        gy_p = probe.ground_y(px0, pz0)
        y_deck = max(gy_p + 0.18, y_bank + (y_end - y_bank) * t_p)
        for sgn_q in (-1.0, 1.0):
            qx = px0 + nx * (sgn_q * (width * 0.5 - 0.12))
            qz = pz0 + nz * (sgn_q * (width * 0.5 - 0.12))
            gy_q = probe.ground_y(qx, qz)
            y_bot = gy_q - 1.15  # buried pile footing
            y_top = y_deck + (0.46 if t_p > 0.9 else 0.08)
            _add_box_rot(sc, qx, 0.5 * (y_bot + y_top), qz, 0.20, y_top - y_bot, 0.20, yaw, "MesseTimberRailDE", uv_scale=0.5)
    # End-cap mooring cleats / bollard posts + horizontal rail on seaward end
    ex = ax + dx * 0.97
    ez = az + dz * 0.97
    gy_e = probe.ground_y(ex, ez)
    y_e = max(gys[-1] + 0.18, y_end)
    for sgn_q in (-1.0, 1.0):
        qx = ex + nx * (sgn_q * (width * 0.5 - 0.12))
        qz = ez + nz * (sgn_q * (width * 0.5 - 0.12))
        _add_box_rot(sc, qx, y_e + 0.54, qz, 0.24, 0.14, 0.24, yaw, "MesseTimberRailDE", uv_scale=0.5)
    # Side low timber edge stringer
    for sgn_q in (-1.0, 1.0):
        sx = ax + dx * 0.5 + nx * (sgn_q * (width * 0.5))
        sz = az + dz * 0.5 + nz * (sgn_q * (width * 0.5))
        ym = 0.5 * (y_bank + y_end)
        _add_box_rot(sc, sx, ym - 0.10, sz, L * 0.96, 0.18, 0.10, yaw, "MesseTimberRailDE", uv_scale=0.5)
    return True


def _add_parking_disabled_bay_marking(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, width: float = 2.65, depth: float = 4.6, sign_offset: tuple[float, float] | None = None) -> None:
    """Crisp blue disabled-parking bay ground marking (ShopSign_DISABLED_BAY) + blue pole sign & white border."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2w(lx: float, lz: float) -> tuple[float, float]:
        return (wx + lx * c + lz * s, wz - lx * s + lz * c)

    for lx in (-width * 0.5, 0.0, width * 0.5):
        for lz in (-depth * 0.5, 0.0, depth * 0.5):
            px, pz = w2w(lx, lz)
            if probe.is_asphalt(px, pz):
                return
    gy = probe.ground_y(wx, wz)
    # Crisp blue disabled-bay painted quad on ground (+0.044m above terrain, flat decal)
    hw_b = width * 0.44
    hd_b = depth * 0.40
    p0 = w2w(-hw_b, hd_b)
    p1 = w2w(hw_b, hd_b)
    p2 = w2w(hw_b, -hd_b)
    p3 = w2w(-hw_b, -hd_b)
    _add_quad_out(
        sc,
        (p0[0], probe.ground_y(*p0) + 0.044, p0[1]),
        (p1[0], probe.ground_y(*p1) + 0.044, p1[1]),
        (p2[0], probe.ground_y(*p2) + 0.044, p2[1]),
        (p3[0], probe.ground_y(*p3) + 0.044, p3[1]),
        "ShopSign_DISABLED_BAY", (0.0, 1.0, 0.0),
        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)],
    )
    # White edge border stripes (lightweight flat quads along both sides of the bay)
    for sgn_e in (-1.0, 1.0):
        u_l = sgn_e * (width * 0.455 + 0.06)
        b0 = w2w(u_l - 0.07, hd_b)
        b1 = w2w(u_l + 0.07, hd_b)
        b2 = w2w(u_l + 0.07, -hd_b)
        b3 = w2w(u_l - 0.07, -hd_b)
        _add_quad_out(
            sc,
            (b0[0], probe.ground_y(*b0) + 0.046, b0[1]),
            (b1[0], probe.ground_y(*b1) + 0.046, b1[1]),
            (b2[0], probe.ground_y(*b2) + 0.046, b2[1]),
            (b3[0], probe.ground_y(*b3) + 0.046, b3[1]),
            "MessePaintWhiteDE", (0.0, 1.0, 0.0), uv_scale=0.5,
        )
    # Blue accessible sign plate on galvanized pole at aisle front corner (single plate box + front/back sign quads)
    sx_l, sz_l = sign_offset if sign_offset is not None else (depth * 0.70 * c, -depth * 0.70 * s)
    px_s, pz_s = wx + sx_l, wz + sz_l
    if _ring_clear(probe, px_s, pz_s, 0.35):
        gy_s = probe.ground_y(px_s, pz_s)
        _add_box_rot(sc, px_s, gy_s + 1.32, pz_s, 0.09, 2.90, 0.09, yaw_rad, "GalvSteelDE", uv_scale=0.5)
        _add_box_rot(sc, px_s, gy_s - 0.08, pz_s, 0.34, 0.42, 0.34, yaw_rad, "concrete_conc", uv_scale=0.5)
        yaw_s = yaw_rad + math.pi * 0.5
        cs, ss = math.cos(yaw_s), math.sin(yaw_s)
        _add_box_rot(sc, px_s, gy_s + 2.42, pz_s, 0.68, 0.68, 0.07, yaw_s, "MesseSteelFrameDE", uv_scale=0.5)
        for sgn_f in (-1.0, 1.0):
            nx_f, nz_f = -sgn_f * ss, -sgn_f * cs
            rx_f, rz_f = cs, -ss
            fx_f = px_s + nx_f * 0.042
            fz_f = pz_s + nz_f * 0.042
            _add_sign_quad_out(
                sc,
                (fx_f - rx_f * 0.30, gy_s + 2.13, fz_f - rz_f * 0.30),
                (fx_f + rx_f * 0.30, gy_s + 2.13, fz_f + rz_f * 0.30),
                (fx_f + rx_f * 0.30, gy_s + 2.71, fz_f + rz_f * 0.30),
                (fx_f - rx_f * 0.30, gy_s + 2.71, fz_f - rz_f * 0.30),
                "ShopSign_DISABLED_BAY", (nx_f, 0.0, nz_f),
            )


def _add_parking_bay_stripes_and_apron(sc: MapScene, probe: MapScene, p0: tuple[float, float], p1: tuple[float, float], bays: int, depth: float) -> None:
    """Crisp solid white painted stall divider lines (lightweight flat quads, 4 verts each) and smooth
    cobble apron transition strips around a parking bay, strictly off GM_ASPHALT (0 wheel_sink)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L_u = math.hypot(dx, dz)
    if L_u < 4.0:
        return
    ux, uz = dx / L_u, dz / L_u
    vx, vz = -uz, ux

    def uv2xz(u: float, v: float) -> tuple[float, float]:
        return (p0[0] + ux * u + vx * v, p0[1] + uz * u + vz * v)

    def emit_flat_quad(pts4: list[tuple[float, float]], mat: str, lift: float) -> None:
        if any(probe.is_asphalt(px, pz) for px, pz in pts4):
            return
        cx_q = sum(p[0] for p in pts4) * 0.25
        cz_q = sum(p[1] for p in pts4) * 0.25
        if probe.is_asphalt(cx_q, cz_q):
            return
        locs = [sc.to_local(px, probe.ground_y(px, pz) + lift, pz) for px, pz in pts4]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nz_ < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
        sc.mesh.add_quad_auto_uv(locs[0], locs[1], locs[2], locs[3], mat, uv_scale=0.5, force_up=True)

    # 1. Solid white stall divider stripes (split into 2 flat quads along depth so they follow slope smoothly)
    bay_len = L_u / float(bays)
    for b in range(bays + 1):
        u_div = min(L_u - 0.04, max(0.04, b * bay_len))
        for v_a, v_b in ((0.14, depth * 0.5), (depth * 0.5, depth - 0.14)):
            pts_s = [
                uv2xz(u_div - 0.065, v_a), uv2xz(u_div + 0.065, v_a),
                uv2xz(u_div + 0.065, v_b), uv2xz(u_div - 0.065, v_b),
            ]
            emit_flat_quad(pts_s, "MessePaintWhiteDE", 0.030)

    # 2. Smooth cobble apron transition strips along both long edges (v in [-0.9,0.02] and [depth-0.02,depth+0.9])
    n_seg = max(2, int(round(L_u / 7.5)))
    for side_v0, side_v1 in ((-0.90, 0.02), (depth - 0.02, depth + 0.90)):
        for k in range(n_seg):
            u0 = L_u * k / n_seg
            u1 = L_u * (k + 1) / n_seg
            pts_a = [uv2xz(u0, side_v0), uv2xz(u1, side_v0), uv2xz(u1, side_v1), uv2xz(u0, side_v1)]
            emit_flat_quad(pts_a, "cobble_cool_de", 0.016)


def _place_gantry_at_station(sc: MapScene, probe: MapScene, idx: int, frac: float, sign_mat: str, width: float = 2.2) -> bool:
    """Place an overhead A49 motorway gantry across the contiguous main carriageway at station idx+frac."""
    ax, az = VIADUCT_CENTER[idx]
    bx, bz = VIADUCT_CENTER[idx + 1]
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    cx = ax + dx * frac
    cz = az + dz * frac
    # Find contiguous GM_ASPHALT run containing offset 0 along cross-section
    lb = 0.0
    o = 0.0
    while probe.is_asphalt(cx + nx * o, cz + nz * o):
        lb = o
        o -= 0.5
    rb = 0.0
    o = 0.0
    while probe.is_asphalt(cx + nx * o, cz + nz * o):
        rb = o
        o += 0.5
    lo_c = lb - 2.4
    hi_c = rb + 2.4
    mid_off = 0.5 * (lo_c + hi_c)
    c_x = cx + nx * mid_off
    c_z = cz + nz * mid_off
    span = hi_c - lo_c
    yaw = math.atan2(-tz, tx)  # wait: need local +x = (c,-s) = (nx,nz)=(-tz,tx) -> cos=-tz, -sin=tx -> yaw=atan2(-tx,-tz)
    yaw = math.atan2(-tx, -tz)
    deck_y = probe.road_y(cx, cz)
    return _add_motorway_gantry(sc, probe, c_x, c_z, yaw, span=span, deck_y=deck_y, sign_mat=sign_mat, width=width)


def _add_granite_curb_island(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, length: float = 5.2, width: float = 1.15) -> bool:
    """Grounded granite-ringed curb island (Verkehrsinsel) with cobble fill & low clipped shrub/tree sapling bed."""
    if not _box_rot_clear(probe, wx, wz, length + 0.5, width + 0.5, yaw_rad):
        return False
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.6, wz), probe.ground_y(wx - 0.6, wz), probe.ground_y(wx, wz + 0.6), probe.ground_y(wx, wz - 0.6))
    y_base = gmin - 0.45
    top_y = gy + 0.13
    # Granite beveled perimeter curb blocks around island
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # Two long side curbs
    for sgn_w in (-1.0, 1.0):
        px = wx + (sgn_w * width * 0.5) * s
        pz = wz + (sgn_w * width * 0.5) * c
        _add_box_rot(sc, px, 0.5 * (y_base + top_y), pz, length, top_y - y_base, 0.22, yaw_rad, "granite_de", uv_scale=0.6)
    # Two end curbs
    for sgn_l in (-1.0, 1.0):
        px = wx + (sgn_l * length * 0.5) * c
        pz = wz - (sgn_l * length * 0.5) * s
        _add_box_rot(sc, px, 0.5 * (y_base + top_y), pz, 0.22, top_y - y_base, width - 0.22, yaw_rad, "granite_de", uv_scale=0.6)
    # Inner cobble/soil bed cap
    _add_box_rot(sc, wx, top_y - 0.04, wz, length - 0.20, 0.12, width - 0.20, yaw_rad, "basalt_cobble", uv_scale=0.55)
    # Low clipped shrub clump inside island (lightweight crossed alpha-mask cards, ~16 verts)
    hp_c = sc.to_local(wx, gy + 0.42, wz)
    for ang_i in range(2):
        ang = ang_i * math.pi * 0.5 + (int(abs(wx)) % 7) * 0.25
        sc.add_foliage_card(hp_c, (math.cos(ang), 0.0, math.sin(ang)), (0.0, 1.0, 0.0), 0.55, 0.46, mat_name="BotanicalLeafMaskDE")
    sc.add_foliage_card(hp_c, (-math.sin(0.7), 0.0, math.cos(0.7)), (0.0, 1.0, 0.0), 0.62, 0.46, mat_name="BotanicalLeafDarkDE")
    return True


def _add_highway_span_lamp(sc: MapScene, probe: MapScene, wx: float, wz: float, yaw_rad: float, height: float = 11.5, arm_len: float = 2.6, arm_dir: float = 1.0) -> bool:
    """Tall highway twin-arm streetlight pole along A49 viaduct (buried concrete base, outreach arms, luminaires)."""
    if not _ring_clear(probe, wx, wz, 0.85):
        return False
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.4, wz), probe.ground_y(wx - 0.4, wz), probe.ground_y(wx, wz + 0.4), probe.ground_y(wx, wz - 0.4))
    y_bot = gmin - 0.55
    y_top = gmin + height
    lx, ly, lz = sc.to_local(wx, gy, wz)
    sc.mesh.add_cylinder_world(lx, ly, y_bot - sc.anchor_y, y_bot + 0.85 - sc.anchor_y, 0.26, "concrete_conc", segs=8, cap_top=True)
    sc.mesh.add_cylinder_world(lx, ly, y_bot + 0.80 - sc.anchor_y, y_top - sc.anchor_y, 0.105, "MesseGantrySteelDE", segs=8, cap_top=True)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # Twin outreach arms (both directions perpendicular to road, asymmetric for median/cantilever)
    for sgn_a, alen in ((arm_dir, arm_len), (-arm_dir, arm_len * 0.78)):
        ax_c = wx + sgn_a * c * (alen * 0.5)
        az_c = wz - sgn_a * s * (alen * 0.5)
        _add_box_rot(sc, ax_c, gmin + height - 0.10, az_c, alen, 0.085, 0.085, yaw_rad, "MesseGantrySteelDE", uv_scale=0.5)
        hx = wx + sgn_a * c * alen
        hz = wz - sgn_a * s * alen
        _add_box_rot(sc, hx, gmin + height - 0.16, hz, 0.72, 0.13, 0.28, yaw_rad, "plinth_dark_de", uv_scale=0.5)
        _add_box_rot(sc, hx, gmin + height - 0.25, hz, 0.58, 0.04, 0.22, yaw_rad, "MesseWarmLampDE", uv_scale=0.5)
    return True


def _add_motorway_gantry(sc: MapScene, probe: MapScene, cx: float, cz: float, yaw_rad: float, span: float = 27.0, deck_y: float = 142.0, sign_mat: str = "ShopSign_GANTRY_01", width: float = 2.2) -> bool:
    """Overhead steel motorway gantry sign frame across A49 viaduct (German Autobahn Schilderbruecke):
    two stout buried steel lattice legs + top truss chord + green/blue PIL directional sign panels.
    All overhanging truss/sign vertices are held >= +5.7m above deck_y (road clearance gate is +5.20m!).
    Legs placed at ±span/2 must be strictly clear of GM_ASPHALT; all vertices grounded/supported."""
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    half = span * 0.5
    # Leg ground points
    lx0, lz0 = cx - half * c, cz + half * s
    lx1, lz1 = cx + half * c, cz - half * s
    if not (_ring_clear(probe, lx0, lz0, 1.2) and _ring_clear(probe, lx1, lz1, 1.2)):
        return False
    g0 = probe.ground_y(lx0, lz0)
    g1 = probe.ground_y(lx1, lz1)
    # Keep lowest overhanging sign vertex >= deck_y + 5.68 m (audit road clearance is +5.20 m)
    top_y = deck_y + 8.50
    # Legs from buried footing up to top truss
    for lx_l, lz_l, gy_l in ((lx0, lz0, g0), (lx1, lz1, g1)):
        yb = gy_l - 1.0
        yt = top_y + 0.35
        _add_box_rot(sc, lx_l, 0.5 * (yb + yt), lz_l, 0.46, yt - yb, 0.46, yaw_rad, "MesseGantrySteelDE", uv_scale=0.45)
        _add_box_rot(sc, lx_l, gy_l + 0.25, lz_l, 1.05, 0.85, 1.05, yaw_rad, "concrete_conc", uv_scale=0.45)
    # Top horizontal truss girder (upper + lower chords + vertical web struts)
    _add_box_rot(sc, cx, top_y + 0.36, cz, span + 0.6, 0.26, 0.26, yaw_rad, "MesseGantrySteelDE", uv_scale=0.45)
    _add_box_rot(sc, cx, top_y - 0.34, cz, span + 0.6, 0.22, 0.22, yaw_rad, "MesseGantrySteelDE", uv_scale=0.45)
    n_struts = max(4, int(round(span / 2.4)))
    for k in range(1, n_struts):
        u_ = -half + span * k / n_struts
        px = cx + u_ * c
        pz = cz - u_ * s
        _add_box_rot(sc, px, top_y, pz, 0.12, 0.68, 0.12, yaw_rad, "MesseGantrySteelDE", uv_scale=0.45)
    # Diagonal web struts inside top truss
    for k in range(n_struts):
        u0_ = -half + span * k / n_struts
        u1_ = -half + span * (k + 1) / n_struts
        um = 0.5 * (u0_ + u1_)
        px = cx + um * c
        pz = cz - um * s
        _add_box_rot(sc, px, top_y, pz, 0.09, 0.98, 0.09, yaw_rad, "MesseGantrySteelDE", uv_scale=0.45)
    # Sign panels mounted on truss facing traffic along gantry local ±z (front = local -z)
    sign_w = min(span * 0.44, 8.6)
    for sgn_s, u_off in ((-1.0, -span * 0.24), (1.0, span * 0.24)):
        sx_p = cx + u_off * c - sgn_s * 0.32 * s
        sz_p = cz - u_off * s - sgn_s * 0.32 * c
        sy_p = top_y - 1.55  # panel spans top_y-2.99 .. top_y-0.11 => +5.51m..+8.39m above deck_y
        _add_box_rot(sc, sx_p, sy_p, sz_p, width, 2.88, 0.16, yaw_rad, "MesseGantrySteelDE", uv_scale=0.45)
        # Front-facing textured PIL gantry sign
        n_front = (-sgn_s * s, 0.0, -sgn_s * c)
        hw_q = width * 0.48
        hh_q = 1.36
        rx_q, rz_q = -n_front[2], n_front[0]
        fx_q = sx_p + n_front[0] * 0.09
        fz_q = sz_p + n_front[2] * 0.09
        _add_sign_quad_out(
            sc,
            (fx_q - rx_q * hw_q, sy_p - hh_q, fz_q - rz_q * hw_q),
            (fx_q + rx_q * hw_q, sy_p - hh_q, fz_q + rz_q * hw_q),
            (fx_q + rx_q * hw_q, sy_p + hh_q, fz_q + rz_q * hw_q),
            (fx_q - rx_q * hw_q, sy_p + hh_q, fz_q - rz_q * hw_q),
            sign_mat, n_front,
        )
    # Overhead lane-control signal housings along bottom chord
    for u_off in (-span * 0.10, 0.0, span * 0.10):
        lx_s = cx + u_off * c
        lz_s = cz - u_off * s
        _add_box_rot(sc, lx_s, top_y - 0.62, lz_s, 0.72, 0.38, 0.28, yaw_rad, "MesseSignWhiteDE", uv_scale=0.5)
    return True


def _add_riparian_boulder(sc: MapScene, probe: MapScene, wx: float, wz: float, radius: float = 0.95, seed: int = 1) -> bool:
    """Natural mossy basalt river boulder seated deeply into Grunnelbach bank (lightweight polyhedral rock, grounded)."""
    if not _ring_clear(probe, wx, wz, radius * 0.8):
        return False
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + radius, wz), probe.ground_y(wx - radius, wz), probe.ground_y(wx, wz + radius), probe.ground_y(wx, wz - radius))
    rng = random.Random(seed)
    n_lat, n_lon = 3, 5
    cy = gmin + radius * 0.42
    ry = radius * 0.72
    rings = []
    for i_lat in range(n_lat + 1):
        phi = math.pi * i_lat / n_lat
        ring = []
        for i_lon in range(n_lon):
            th = 2.0 * math.pi * i_lon / n_lon
            jit = 0.82 + 0.36 * rng.random()
            px = wx + radius * jit * math.sin(phi) * math.cos(th)
            pz = wz + radius * jit * math.sin(phi) * math.sin(th)
            py = cy + ry * jit * math.cos(phi) * 0.78
            ring.append((px, py, pz))
        rings.append(ring)
    for i_lat in range(n_lat):
        r0 = rings[i_lat]
        r1 = rings[i_lat + 1]
        for i_lon in range(n_lon):
            j = (i_lon + 1) % n_lon
            _add_quad_out(sc, r0[i_lon], r0[j], r1[j], r1[i_lon], "MossyBasaltDE", (0.0, 1.0, 0.0), uv_scale=1.0)
    return True


def _add_light_hedge(sc: MapScene, probe: MapScene, pts: list[tuple[float, float]], height: float = 1.20, width: float = 0.85, seed: int = 1, step_m: float = 0.72) -> bool:
    """Lightweight alphaMode='MASK' botanical hedgerow (crossed leaf cards at ~1.05m spacing, ~18 verts/m).
    Replaces heavy add_hedge (~107 verts/m) for green-belt ribbons to keep park_giesewiesen <= 2.20 MiB."""
    x0, x1, z0, z1 = sc._ks_bbox if hasattr(sc, "_ks_bbox") else (-1e9, 1e9, -1e9, 1e9)
    # Resample polyline at ~step_m stations
    samples: list[tuple[float, float, float, float, float]] = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n_st = max(1, int(round(L / step_m)))
        tx_, tz_ = (bx - ax) / max(L, 1e-5), (bz - az) / max(L, 1e-5)
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            if not (x0 + 3 < px < x1 - 3 and z0 + 3 < pz < z1 - 3) or not _ring_clear(probe, px, pz, max(0.75, width * 0.85)):
                return False
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n_st = max(1, int(round(L / step_m)))
        tx_, tz_ = (bx - ax) / max(L, 1e-5), (bz - az) / max(L, 1e-5)
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            gy = probe.ground_y(px, pz)
            samples.append((px, pz, gy, tx_, tz_))
    if len(samples) < 2:
        return False
    rng = random.Random(int(seed))
    # 1) Slim dark inner core along hedge (top + 2 sides per pair of stations, ~6 verts/m) to block see-through
    core_h = height * 0.72
    core_w = width * 0.46
    for idx in range(len(samples) - 1):
        p0 = samples[idx]
        p1 = samples[idx + 1]
        hw = core_w * 0.5
        # core as 3-face extruded strip (buried -0.22m so grounded, no levitation)
        for side in (-1.0, 1.0):
            a0 = (p0[0] - p0[4] * hw * side, p0[2] - 0.22, p0[1] + p0[3] * hw * side)
            a1 = (p1[0] - p1[4] * hw * side, p1[2] - 0.22, p1[1] + p1[3] * hw * side)
            a2 = (p1[0] - p1[4] * hw * 0.7 * side, p1[2] + core_h, p1[1] + p1[3] * hw * 0.7 * side)
            a3 = (p0[0] - p0[4] * hw * 0.7 * side, p0[2] + core_h, p0[1] + p0[3] * hw * 0.7 * side)
            _add_quad_out(sc, a0, a1, a2, a3, "BotanicalLeafDarkDE", (0.0, 1.0, 0.0), uv_scale=0.5)
        # top cap
        t0 = (p0[0] - p0[4] * hw * 0.7, p0[2] + core_h, p0[1] + p0[3] * hw * 0.7)
        t1 = (p1[0] - p1[4] * hw * 0.7, p1[2] + core_h, p1[1] + p1[3] * hw * 0.7)
        t2 = (p1[0] + p1[4] * hw * 0.7, p1[2] + core_h, p1[1] - p1[3] * hw * 0.7)
        t3 = (p0[0] + p0[4] * hw * 0.7, p0[2] + core_h, p0[1] - p0[3] * hw * 0.7)
        _add_quad_out(sc, t0, t1, t2, t3, "BotanicalLeafDarkDE", (0.0, 1.0, 0.0), uv_scale=0.5)
    # 2) Crossed organic leaf cards at each station (2 side-facing + 1 top-angled per station = ~12 verts/m)
    card_sz = 0.62
    for idx, (px, pz, gy, tx_, tz_) in enumerate(samples):
        nx_, nz_ = -tz_, tx_
        # side card left & right
        for side in (-1.0, 1.0):
            lat = side * width * 0.46
            c_loc = sc.to_local(px + nx_ * lat, gy + height * 0.62, pz + nz_ * lat)
            u_vec = (tx_, 0.0, tz_)
            v_vec = (0.0, 1.0, 0.0)
            mat_c = "BotanicalLeafMaskDE" if (idx % 3 != 0) else "BotanicalLeafDarkDE"
            sc.add_foliage_card(c_loc, u_vec, v_vec, card_sz * rng.uniform(0.9, 1.12), height * 0.46, mat_name=mat_c)
        # top crown card (slightly angled, every second station to save budget)
        if idx % 2 == 0:
            c_loc = sc.to_local(px, gy + height * 0.92, pz)
            u_vec = (nx_, 0.22, nz_)
            v_vec = (tx_, 0.0, tz_)
            sc.add_foliage_card(c_loc, u_vec, v_vec, width * 0.60, card_sz * 0.92, mat_name="BotanicalLeafMaskDE")
    return True


def _add_reed_clump(sc: MapScene, probe: MapScene, wx: float, wz: float, height: float = 1.55, seed: int = 1) -> bool:
    """Organic riparian reed/sedge clump along Grunnelbach banks using crossed alphaMask leaf cards (16 verts, no boxes)."""
    # Verify cluster footprint clear of asphalt
    for k in range(8):
        ang = k * math.pi / 4.0
        if probe.is_asphalt(wx + math.cos(ang) * 0.7, wz + math.sin(ang) * 0.7):
            return False
    rng = random.Random(seed)
    gy = probe.ground_y(wx, wz)
    gmin = min(gy, probe.ground_y(wx + 0.55, wz), probe.ground_y(wx - 0.55, wz), probe.ground_y(wx, wz + 0.55), probe.ground_y(wx, wz - 0.55))
    # 4 tall crossed leaf cards radiating from clump center (grounded from gmin -> gy+height)
    hw = 0.62
    yc = gmin + height * 0.46
    for ang_i in range(4):
        ang = ang_i * math.pi / 4.0 + rng.uniform(-0.12, 0.12)
        ux_, uz_ = math.cos(ang), math.sin(ang)
        c_loc = sc.to_local(wx, yc, wz)
        u_vec = (ux_, 0.0, uz_)
        v_vec = (0.0, 1.0, 0.0)
        mat_c = "BotanicalLeafMaskDE" if (ang_i % 2 == 0) else "BotanicalLeafDarkDE"
        sc.add_foliage_card(c_loc, u_vec, v_vec, hw, height * 0.52, mat_name=mat_c)
    return True


# ==============================================================================
# Main build_all()
# ==============================================================================

def build_all() -> None:
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = [float(v) for v in gt["bbox"]]
    blds = gt["buildings"]

    # --- 1. Deduplicate LoD2 merged hulls & redundant overlapping small footprints ---
    skip_ids = {
        "Building_DEHE06180000tRt2",  # merged LoD2 hull of Halle 1 + Halle 2 -> built from exact OSM halls
        "Building_DEHE06180000tRt6",  # merged LoD2 hull of Halle 12 + Halle 13 -> built from exact OSM halls
        "way/323837253",              # NW annex unioned into the bespoke Rothenbachhalle hero polygon (must NOT also get a generic kbk balcony block in front of the hall!)
        "way/667660551",              # overlaps Haupteingang foyer tRtb
    }
    kept: list[dict] = []
    for b in sorted(blds, key=lambda x: -_poly_area(x.get("polygon_world", []))):
        if b["id"] in skip_ids:
            continue
        pts = b.get("polygon_world", [])
        if len(pts) < 3:
            continue
        a = _poly_area(pts)
        cx = sum(p[0] for p in pts) / len(pts)
        cz = sum(p[1] for p in pts) / len(pts)
        dup = False
        for k in kept:
            kp = k.get("polygon_world", [])
            ka = _poly_area(kp)
            kx = sum(p[0] for p in kp) / len(kp)
            kz = sum(p[1] for p in kp) / len(kp)
            if math.hypot(cx - kx, cz - kz) < 9.0 and abs(float(b.get("height_m", 0)) - float(k.get("height_m", 0))) < 1.2 and a <= ka * 1.02:
                dup = True
                break
            if _point_in_poly(cx, cz, kp) and a < ka * 0.55:
                dup = True
                break
        if not dup:
            kept.append(b)

    # Exact OSM polygons for individual exhibition halls (preserving angled pRows & multi-vertex shapes)
    EXACT_HALL_IDS = {
        "Building_DEHE06180000tRtr",  # Rothenbachhalle (11v)
        "Building_DEHE06180001fGRJ",  # Halle 5 (9v)
        "Building_DEHE06180000tRte",  # Halle 3 (6v)
        "Building_DEHE06180000tRto",  # Halle 10 (6v)
        "Building_DEHE06180001fTdn",  # Halle 4 (5v)
        "Building_DEHE06180000tRtb",  # Foyer tRtb (7v)
        "Building_DEHE06180000tRkr",  # tRkr hall (5v)
        "way/87981723",               # Halle 1 (5v)
        "way/87981694",               # Halle 2 (5v)
        "way/87981722",               # Halle 12 (6v)
        "way/87981691",               # Halle 13 (4v)
        "way/87981733",               # Halle 11 (6v)
        "way/87981727",               # Halle 9 (5v)
        "way/87981715",               # Halle 8 (6v)
    }

    def sub_block(b: dict) -> str:
        bid = b["id"]
        x, z = float(b["cx"]), float(b["cz"])
        if bid in EXACT_HALL_IDS:
            return "halls_custom"
        if bid in ("Building_DEHE06180001mZOE", "Building_DEHE06180000tRkr"):
            return "south_tower"
        if x < 6075.0:
            # Split Giesewiesen/clubhouses into west & east club GLBs so parking & viaduct stay light
            return "clubs_west" if x < 5850.0 else "clubs_east"
        if x < 6415.0:
            return "park_sued_busstop"
        if z > -3880.0:
            return "south_edu"
        if x < 6615.0:
            return "halls_west_north" if z > -3960.0 else "halls_west_south"
        if z > -3980.0:
            return "halls_east_north"
        return "halls_east_north"

    # Custom hall assignment map
    hall_subblock: dict[str, str] = {
        "way/87981733": "halls_west_north",   # Halle 11
        "way/87981722": "halls_west_north",   # Halle 12
        "way/87981691": "halls_west_north",   # Halle 13
        "Building_DEHE06180000tRtb": "halls_west_north",  # Foyer tRtb
        "way/87981723": "halls_west_south",   # Halle 1
        "way/87981694": "halls_west_south",   # Halle 2
        "Building_DEHE06180000tRte": "halls_west_south",  # Halle 3
        "Building_DEHE06180000tRtr": "halls_rothenbach",  # Rothenbachhalle
        "Building_DEHE06180001fGRJ": "halls_rothenbach",  # Halle 5
        "Building_DEHE06180000tRto": "halls_east_north",  # Halle 10
        "way/87981727": "halls_east_north",   # Halle 9
        "way/87981715": "halls_east_north",   # Halle 8
        "Building_DEHE06180001fTdn": "halls_east_north",  # Halle 4
        "Building_DEHE06180000tRkr": "south_tower",
        "Building_DEHE06180001mZOE": "south_tower",
    }

    groups: dict[str, list[dict]] = {
        "halls_west_north": [],
        "halls_west_south": [],
        "halls_rothenbach": [],
        "halls_east_north": [],
        "park_giesewiesen": [],
        "park_sued_busstop": [],
        "park_east_viaduct": [],
        "clubs_west": [],
        "clubs_east": [],
        "south_edu": [],
        "south_tower": [],
    }
    custom_halls: dict[str, dict] = {}
    tower_other_ids = {"Building_DEHE06180001mZOE", "Building_DEHE06180000tRkr"}
    for b in kept:
        bid = b["id"]
        if bid in hall_subblock:
            custom_halls[bid] = b
            groups[hall_subblock[bid]].append(b)
        elif bid in tower_other_ids:
            groups["south_tower"].append(b)
        else:
            groups[sub_block(b)].append(b)

    print(f"[KS-040] Deduplicated {len(blds)} -> {len(kept)} buildings; {len(custom_halls)} bespoke polygon halls")

    specs_cfg = [
        ("halls_west_north", "ks040_halls_west_north", "KS-040 Messe Kassel NW Halls & Haupteingang Canopy", (6495.0, -3920.0), 210.0),
        ("halls_west_south", "ks040_halls_west_south", "KS-040 Messe Kassel SW Halls 1-3 & Loading Docks", (6515.0, -4005.0), 210.0),
        ("halls_rothenbach", "ks040_halls_rothenbach", "KS-040 Rothenbachhalle Hero & Halle 5", (6705.0, -4015.0), 230.0),
        ("halls_east_north", "ks040_halls_east_north", "KS-040 Messe East-North Halls 4/8/9/10", (6655.0, -3965.0), 220.0),
        ("park_giesewiesen", "ks040_park_giesewiesen", "KS-040 Giesewiesen Parking & West A49 Viaduct", (5880.0, -3980.0), 380.0),
        ("park_sued_busstop", "ks040_park_sued_busstop", "KS-040 Messe Parkplatz P1/P2/Sued, Bus Stop & Floodlights", (6420.0, -4160.0), 260.0),
        ("park_east_viaduct", "ks040_park_east_viaduct", "KS-040 East A49 Viaduct Acoustic Barriers & Piers", (6560.0, -3865.0), 280.0),
        ("clubs_west", "ks040_clubs_west", "KS-040 Giesewiesen West Allotments & Clubhouses", (5680.0, -4040.0), 260.0),
        ("clubs_east", "ks040_clubs_east", "KS-040 Giesewiesen East Clubhouses & Sports Grounds", (5985.0, -4110.0), 240.0),
        ("south_edu", "ks040_south_edu", "KS-040 South Education & Annex Cluster", (6730.0, -3590.0), 220.0),
        ("south_tower", "ks040_south_tower", "KS-040 Berufsbildungszentrum Tower & tRkr Hall", (6745.0, -3575.0), 210.0),
    ]

    # Full-sector probe sampler (roi=None, cell_size=4.0 identical to audit FSB sampler)
    probe = MapScene(name="ks040_probe", tiles=TILES, anchor_xz=(6100.0, -3875.0), radius=780.0)
    probe.fsb = FSBSurfaceSampler(TILES, anchor_x=6100.0, anchor_z=-3875.0, roi=None, cell_size=4.0)
    probe.anchor_y = float(probe.fsb.hgt_at(6100.0, -3875.0))

    # Hall specs for polygon builder: (roof_h, axis_deg, wall_mat, roof_mat, gable_mat, rib_sp, clerest, ridge_frac, h_start, h_end)
    # All halls aligned along NNE-SSW axis (~80° world XZ, where +x East, +z South)
    hall_specs = {
        # NW halls
        "way/87981733": (2.6, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.4, True, 0.50, None, None),
        "way/87981722": (2.6, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.4, True, 0.50, None, None),
        "way/87981691": (2.6, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.4, True, 0.50, None, None),
        "Building_DEHE06180000tRtb": (2.4, 80.0, "ShopSign_MesseCorrugatedAnthracite", "roof_metal_de", "ShopSign_MesseCorrugatedAnthracite", 3.2, True, 0.50, None, None),
        # SW halls
        "way/87981723": (2.8, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 4.5, True, 0.50, None, None),
        "way/87981694": (2.8, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 4.5, True, 0.50, None, None),
        "Building_DEHE06180000tRte": (3.2, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 4.5, True, 0.50, None, None),
        # Rothenbach & Halle 5
        "Building_DEHE06180000tRtr": (6.7, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedAnthracite", 3.0, True, 0.50, 8.2, 5.2),
        "Building_DEHE06180001fGRJ": (5.8, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedAnthracite", 3.0, True, 0.50, 5.2, 6.6),
        # East north halls
        "Building_DEHE06180000tRto": (2.6, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.5, True, 0.50, None, None),
        "way/87981727": (2.6, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.5, True, 0.50, None, None),
        "way/87981715": (2.6, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.5, True, 0.50, None, None),
        "Building_DEHE06180001fTdn": (1.8, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedSilver", 3.6, True, 0.50, None, None),
    }

    built_specs = []
    for key, eid, ename, anchor_xz, radius in specs_cfg:
        print(f"[KS-040] Building {key} ({len(groups[key])} buildings)...")
        sc = MapScene(name=eid, tiles=TILES, anchor_xz=anchor_xz, radius=radius)
        sc.fsb = probe.fsb
        sc.anchor_y = float(probe.fsb.hgt_at(anchor_xz[0], anchor_xz[1]))
        sc._ks_bbox = bbox
        _register_custom_mats_and_textures(sc)

        # --- 1. Add non-custom matched buildings via kbk ---
        for i, b in enumerate(groups[key]):
            bid = b["id"]
            name = str(b.get("name") or "")
            if bid in EXACT_HALL_IDS:
                if bid == "Building_DEHE06180000tRtr":
                    # Rothenbachhalle hero built below with bespoke wedge gable + portal canopy + PIL signage
                    continue
                if bid == "Building_DEHE06180000tRkr":
                    # tRkr polygon hall built with exact 4-vertex polygon
                    spec = (3.2, 80.0, "ShopSign_MesseCorrugatedSilver", "roof_metal_de", "ShopSign_MesseCorrugatedAnthracite", 4.2, True, 0.50, None, None)
                    roof_h, axis_d, wm, rm, gm, rsp, clr, rfrac, hst, hen = spec
                    rinfo = _add_poly_building(
                        sc, probe, b["polygon_world"], height_m=float(b["height_m"]),
                        wall_mat=wm, roof_mat=rm, gable_mat=gm, roof_h=roof_h, axis_deg=axis_d,
                        rib_spacing=rsp, with_ribs=True, with_clerestory=clr,
                        ridge_frac=rfrac, roof_h_start=hst, roof_h_end=hen,
                        bld_name="tRkr_hall", roof_type="gable",
                    )
                    _add_hall_downspouts(sc, probe, b["polygon_world"], rinfo["eave_y"])
                    _add_roof_skylights_and_monitor(sc, rinfo, axis_d, roof_mat="MesseCladCharcDE", roof_h=roof_h)
                    continue
                # All bespoke exhibition halls & foyer
                roof_h, axis_d, wm, rm, gm, rsp, clr, rfrac, hst, hen = hall_specs[bid]
                rinfo = _add_poly_building(
                    sc, probe, b["polygon_world"], height_m=float(b["height_m"]),
                    wall_mat=wm, roof_mat=rm, gable_mat=gm, roof_h=roof_h, axis_deg=axis_d,
                    rib_spacing=rsp, with_ribs=True, with_clerestory=clr,
                    ridge_frac=rfrac, roof_h_start=hst, roof_h_end=hen,
                    bld_name=f"hall_{bid.replace('/', '_')}", roof_type="gable",
                )
                # Corner rain downspouts on every bespoke hall
                _add_hall_downspouts(sc, probe, b["polygon_world"], rinfo["eave_y"])
                # Roof ridge monitor + skylight strip arrays
                _add_roof_skylights_and_monitor(
                    sc, rinfo, axis_d,
                    roof_mat="MesseCladCharcDE" if "Anthracite" in gm else "MesseCladSilverDE",
                    roof_h=roof_h,
                )
                continue

            if bid in tower_other_ids:
                # Berufsbildungszentrum tower (h=23.9m, 400m2) & tRkr handled
                kbk.add_lod2_building(
                    sc, b, bbox, idx=i,
                    wall_mat="plaster_grey_de" if bid == "Building_DEHE06180001mZOE" else "plaster_warm_de",
                    roof="flat", roof_mat="concrete_conc", win_style="ribbon",
                    with_shopfront=False, with_balconies=False,
                )
            elif "Bauteil" in name or "Berufsbildungszentrum" in name:
                # SE education cluster: color & material variation per aerial
                se_walls = ["plaster_warm_de", "plaster_grey_de", "plaster_cream_de", "brick_sand_de", "concrete_conc"]
                kbk.add_lod2_building(
                    sc, b, bbox, idx=i,
                    wall_mat=se_walls[i % len(se_walls)],
                    roof="flat", roof_mat="concrete_conc", win_style="ribbon",
                    with_shopfront=False, with_balconies=False,
                )
            elif float(b.get("height_m", 0)) <= 4.5 and float(b.get("area_m2", 0)) < 250:
                kbk.add_lod2_building(
                    sc, b, bbox, idx=i,
                    roof="gable" if i % 2 == 0 else "flat",
                    roof_mat="roof_metal_de" if i % 2 == 0 else "roof_slate_de",
                    win_style="casement_de",
                    with_shopfront=False, with_balconies=False,
                )
            else:
                kbk.add_lod2_building(
                    sc, b, bbox, idx=i,
                    roof="gable" if float(b.get("height_m", 0)) > 4.0 else "flat",
                    roof_mat="roof_clay_de" if i % 2 == 0 else "roof_slate_de",
                    with_shopfront=False, with_balconies=(i % 4 == 0),
                )

        # ======================================================================
        # Sub-block bespoke architectural detail & dense landscaping
        # ======================================================================
        if key == "halls_west_north":
            # 1. Bespoke Haupteingang cantilevered steel/glass canopy + textured MESSE KASSEL signage + forecourt + curbs + flags
            _add_haupteingang_canopy(sc, probe, bbox)

            # 2. Exterior steel stair tower on Halle 11 north side (with X cross-bracing) + wall-aligned loading dock on Halle 13 south
            _add_stair_tower(sc, probe, 6590.0, -3912.0, math.radians(-10.0), top_h=12.5, width=3.0, depth=3.8)
            _add_loading_canopy(sc, probe, (6474.5, -3936.0), (6508.0, -3942.4), (0.185, 0.983), depth=2.8, h=5.2, doors=2, dock_offset=0)

            # 3. North verge trees, hedges, planters, benches, lamps, bollards
            _safe_add_tree(sc, [
                (6410.0, -3876.0, "linden", 1.08, 40.0),
                (6434.0, -3864.0, "linden", 1.02, 95.0),
                (6462.0, -3858.0, "oak", 1.12, 150.0),
                (6490.0, -3854.0, "linden", 1.05, 210.0),
                (6518.0, -3850.0, "linden", 1.08, 270.0),
                (6546.0, -3846.0, "birch", 0.98, 330.0),
                (6578.0, -3842.0, "linden", 1.06, 45.0),
                (6602.0, -3854.0, "oak", 1.14, 105.0),
                (6560.0, -3880.0, "linden", 1.06, 160.0),
                (6424.0, -3898.0, "linden", 1.04, 220.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6416.0, -3870.0), (6442.0, -3860.0), (6470.0, -3854.0)], seed=401, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6514.0, -3848.0), (6542.0, -3844.0), (6570.0, -3840.0)], seed=402, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6584.0, -3874.0), (6604.0, -3862.0)], seed=403, bbox=bbox, probe=probe)
            _safe_planter(sc, [(6426.0, -4034.0), (6472.0, -3952.0), (6455.0, -3922.0), (6488.0, -3906.0)], probe=probe)
            _safe_bench(sc, [(6468.0, -3866.0, -20.0), (6528.0, -3854.0, 15.0), (6600.0, -3850.0, 30.0)], probe=probe)
            _safe_bollard(sc, [(6428.0, -3932.0), (6440.0, -3936.0), (6454.0, -3910.0), (6462.0, -3914.0)], probe=probe)
            _safe_lamps(sc, [(6416.0, -3870.0), (6474.0, -3856.0), (6534.0, -3848.0), (6590.0, -3846.0)], spacing=46.0, height=9.2, probe=probe)
            _safe_lamps(sc, [(6424.0, -3948.0), (6458.0, -3966.0)], spacing=46.0, height=9.2, probe=probe)
            if _ring_clear(probe, 6436.0, -3926.0, 0.6):
                furniture_de.add_deutsche_post_box(sc, (6436.0, -3926.0), yaw=math.radians(-20.0))

        elif key == "halls_west_south":
            # 1. Wall-aligned steel loading-dock canopies with concrete levelers/bumpers & TOR decals on Halle 2 & Halle 3 south walls
            _add_loading_canopy(sc, probe, (6554.0, -4027.6), (6584.5, -4033.1), (-0.180, 0.984), depth=2.8, h=5.3, doors=2, dock_offset=0)
            _add_loading_canopy(sc, probe, (6498.5, -4016.5), (6531.0, -4022.6), (-0.180, 0.984), depth=2.7, h=5.1, doors=2, dock_offset=2)
            # 2. Exterior steel stair tower on Halle 3 west flank (with X cross-bracing)
            _add_stair_tower(sc, probe, 6542.0, -4002.0, math.radians(10.0), top_h=13.4, width=3.0, depth=3.8)

            # 3. South perimeter trees, planters, benches, bollards, lamps & RM zebra crosswalk
            _safe_add_tree(sc, [
                (6434.0, -4054.0, "linden", 1.08, 20.0),
                (6458.0, -4060.0, "linden", 1.04, 75.0),
                (6482.0, -4066.0, "oak", 1.15, 130.0),
                (6508.0, -4072.0, "linden", 1.06, 190.0),
                (6536.0, -4076.0, "linden", 1.02, 250.0),
                (6564.0, -4080.0, "birch", 1.05, 310.0),
                (6594.0, -4082.0, "linden", 1.06, 15.0),
                (6608.0, -4062.0, "oak", 1.12, 70.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6446.0, -4058.0), (6494.0, -4068.0), (6540.0, -4074.0)], seed=404, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6566.0, -4076.0), (6598.0, -4078.0)], seed=405, bbox=bbox, probe=probe)
            _safe_planter(sc, [(6448.0, -4054.0), (6488.0, -4062.0), (6564.0, -4068.0)], probe=probe)
            _safe_bench(sc, [(6418.0, -4054.0, 15.0), (6520.0, -4064.0, 5.0), (6572.0, -4066.0, -5.0)], probe=probe)
            _safe_bollard(sc, [(6414.0, -4062.0), (6424.0, -4060.0), (6442.0, -4066.0), (6452.0, -4064.0)], probe=probe)
            _safe_lamps(sc, [(6420.0, -4058.0), (6468.0, -4068.0), (6518.0, -4074.0), (6568.0, -4078.0)], spacing=46.0, height=9.2, probe=probe)
            _add_rm_crosswalk(sc, probe, (6395.0, -4090.0), (6405.0, -4086.0), width=3.2)

        elif key == "halls_rothenbach":
            # 1. Hero Rothenbachhalle (taller/wider wedge prow, curtain wall under fascia, portal canopy, PIL sign, stairs, loading)
            rot_b = custom_halls["Building_DEHE06180000tRtr"]
            _add_rothenbach_hero(sc, probe, _rothenbach_union_poly(rot_b["polygon_world"]), bbox, key)

            # 2. Halle 5 accent portal canopy, PIL HALLE 5 fascia, stair tower, wall-aligned south loading canopy with levelers/TOR decals
            gy_5 = sc.ground_y(6630.0, -4030.0)
            r_yaw = math.radians(-8.0)
            ccx5, ccz5 = 6638.0, -4055.0
            _add_box_rot(sc, ccx5, gy_5 + 5.4, ccz5, 12.5, 0.42, 5.6, r_yaw, "MesseCladCharcDE", uv_scale=0.4)
            _add_box_rot(sc, ccx5, gy_5 + 5.68, ccz5, 10.2, 0.10, 3.6, r_yaw, "MesseGlassCanopyDE", uv_scale=0.5)
            for lx in (-4.6, 0.0, 4.6):
                px = ccx5 + lx * math.cos(r_yaw)
                pz = ccz5 - lx * math.sin(r_yaw)
                if _box_rot_clear(probe, px, pz, 0.6, 0.6, r_yaw):
                    cy_ = probe.ground_y(px, pz)
                    _add_box_rot(sc, px, cy_ + 2.2, pz, 0.34, 5.6, 0.34, r_yaw, "MesseSteelFrameDE", uv_scale=0.45)
            _add_fascia_sign_box(sc, ccx5 + 0.35, gy_5 + 5.62, ccz5 + 0.25, 8.8, 1.0, 0.32, r_yaw, "ShopSign_HALLE_5")
            # Halle 5 south wall-aligned loading canopy with concrete dock levelers, bumpers & TOR decals
            _add_loading_canopy(sc, probe, (6630.0, -4053.6), (6674.0, -4061.2), (-0.171, -0.985), depth=2.8, h=5.4, doors=3, dock_offset=0)
            # Halle 5 west-side steel stair tower (with cross-bracing)
            _add_stair_tower(sc, probe, 6623.5, -4034.0, math.radians(10.0), top_h=15.5, width=3.0, depth=3.8)

            # 3. East & south service verge trees, hedges, planter, benches, bollards, lamps
            _safe_add_tree(sc, [
                (6624.0, -4082.0, "linden", 1.06, 20.0),
                (6654.0, -4085.0, "linden", 1.04, 80.0),
                (6684.0, -4084.0, "oak", 1.12, 140.0),
                (6716.0, -4076.0, "linden", 1.06, 200.0),
                (6746.0, -4072.0, "linden", 1.04, 260.0),
                (6768.0, -4058.0, "birch", 0.98, 320.0),
                (6762.0, -4004.0, "linden", 1.02, 40.0),
                (6760.0, -3978.0, "oak", 1.08, 100.0),
                (6722.0, -3938.0, "linden", 1.06, 160.0),
                (6668.0, -3924.0, "birch", 1.02, 220.0),
                (6630.0, -3922.0, "linden", 1.04, 280.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6622.0, -4078.0), (6668.0, -4080.0), (6714.0, -4072.0)], seed=411, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6628.0, -3918.0), (6668.0, -3920.0), (6708.0, -3932.0)], seed=412, bbox=bbox, probe=probe)
            _safe_planter(sc, [(6622.0, -4074.0), (6686.0, -4074.0), (6742.0, -4066.0), (6626.0, -3914.0)], probe=probe)
            _safe_bench(sc, [(6636.0, -4070.0, 175.0), (6710.0, -3916.0, 10.0)], probe=probe)
            _safe_bollard(sc, [(6684.0, -4024.0), (6688.0, -4022.0), (6684.0, -4029.0), (6626.0, -4024.0), (6626.0, -4028.0)], probe=probe)
            _safe_lamps(sc, [(6632.0, -4080.0), (6684.0, -4080.0), (6736.0, -4070.0), (6758.0, -4018.0), (6754.0, -3974.0), (6700.0, -3936.0)], spacing=44.0, height=9.2, probe=probe)

        elif key == "halls_east_north":
            # 1. Wall-aligned loading canopies with concrete levelers/bumpers & TOR decals on Halle 4 south & Halle 10 north
            _add_loading_canopy(sc, probe, (6590.0, -4034.0), (6625.0, -4040.5), (0.180, 0.984), depth=2.8, h=4.8, doors=2, dock_offset=1)
            _add_loading_canopy(sc, probe, (6600.5, -3967.6), (6629.0, -3972.8), (-0.171, -0.985), depth=2.8, h=4.7, doors=2, dock_offset=3)
            _add_stair_tower(sc, probe, 6646.0, -3932.0, math.radians(-10.0), top_h=12.0, width=3.0, depth=3.8)
            _add_stair_tower(sc, probe, 6688.0, -3942.0, math.radians(10.0), top_h=11.8, width=2.8, depth=3.6)

            # 2. Perimeter trees, hedges, planters, benches, bollards, lamps
            _safe_add_tree(sc, [
                (6604.0, -4014.0, "linden", 1.06, 25.0),
                (6610.0, -3962.0, "oak", 1.10, 85.0),
                (6644.0, -3916.0, "linden", 1.08, 145.0),
                (6684.0, -3912.0, "birch", 1.02, 205.0),
                (6728.0, -3924.0, "linden", 1.04, 265.0),
                (6758.0, -3928.0, "oak", 1.10, 325.0),
                (6744.0, -3960.0, "linden", 1.02, 35.0),
                (6618.0, -3984.0, "linden", 1.04, 95.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6636.0, -3912.0), (6684.0, -3908.0), (6732.0, -3918.0)], seed=413, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6740.0, -3934.0), (6762.0, -3952.0)], seed=414, bbox=bbox, probe=probe)
            _safe_planter(sc, [(6632.0, -3908.0), (6690.0, -3904.0), (6740.0, -3922.0)], probe=probe)
            _safe_bench(sc, [(6648.0, -3904.0, -10.0), (6708.0, -3906.0, 10.0), (6748.0, -3924.0, 30.0)], probe=probe)
            _safe_bollard(sc, [(6624.0, -3982.0), (6628.0, -3980.0), (6632.0, -3978.0)], probe=probe)
            _safe_lamps(sc, [(6634.0, -3914.0), (6694.0, -3910.0), (6744.0, -3928.0), (6756.0, -3966.0), (6606.0, -4012.0)], spacing=44.0, height=9.0, probe=probe)

        elif key == "park_giesewiesen":
            # 1. West A49 viaduct continuous concrete parapets, bridge piers & smooth-spline acoustic sound panels (x < 6334)
            _add_viaduct_acoustic_barriers(sc, probe, x_min=5400.0, x_max=6334.0)

            # 2. Giesewiesen small parking lots with occupied bays & parked cars (verified clear) + lane arrows + aisle masts
            gies_bays = [
                ((5944.0, -4154.0), (5980.0, -4160.0), 5, 75, 4.5, [0], 11),
                ((5910.0, -4190.0), (5950.0, -4196.0), 6, 75, 4.5, [2], 13),
                ((5885.0, -4172.0), (5925.0, -4178.0), 6, 75, 4.5, [], 15),
            ]
            for p0, p1, nb, ang, dep, occ, sd in gies_bays:
                ok_bay = _add_parking_bay_with_cars(sc, probe, p0, p1, nb, ang, dep, occupied_indices=occ, seed=sd)
                if ok_bay:
                    # Painted lateral white directional arrow across bay aisle
                    mx_ = 0.5 * (p0[0] + p1[0])
                    mz_ = 0.5 * (p0[1] + p1[1])
                    dx_, dz_ = p1[0] - p0[0], p1[1] - p0[1]
                    ayaw = math.atan2(-dz_, dx_)
                    ny_ = probe.ground_y(mx_, mz_)
                    _add_parking_arrow(sc, probe, mx_ - dz_ / math.hypot(dx_, dz_) * 6.8, mz_ + dx_ / math.hypot(dx_, dz_) * 6.8, ayaw, length=3.0, width=0.92, y_fn=lambda x, z, _y=ny_: _y + 0.04)
            # Central Giesewiesen aisle LED floodlight masts
            _add_aisle_floodlight_mast(sc, probe, 5920.0, -4130.0, height=10.2, yaw_rad=0.2)
            _add_aisle_floodlight_mast(sc, probe, 5892.0, -4158.0, height=9.8, yaw_rad=1.4)
            # Cycle 4: crisp white stall divider stripes + smooth cobble apron skirts on all 3 Giesewiesen bays
            for p0_b, p1_b, bays_b, dep_b in (
                ((5944.0, -4154.0), (5980.0, -4160.0), 5, 4.5),
                ((5910.0, -4190.0), (5950.0, -4196.0), 6, 4.5),
                ((5885.0, -4172.0), (5925.0, -4178.0), 6, 4.5),
            ):
                _add_parking_bay_stripes_and_apron(sc, probe, p0_b, p1_b, bays_b, dep_b)
            # Accessible disabled-parking bay on Giesewiesen lot 1 + granite curb islands
            _add_parking_disabled_bay_marking(sc, probe, 5948.0, -4152.4, math.radians(9.4), width=2.55, depth=4.3)
            for isl_x, isl_z, isl_yaw_d in ((5941.5, -4153.0, 9.4), (5983.0, -4159.8, 9.4)):
                _add_granite_curb_island(sc, probe, isl_x, isl_z, math.radians(isl_yaw_d), length=4.8, width=1.10)

            # 2b. Cycle 5: warm golden-ochre arable meadow strip in the south Giesewiesen foreground
            #     (seen in real commons_05 photo looking SSW toward the Fernwaermekraftwerk): terrain-conforming
            #     cells with ragged natural margins, skipping any asphalt corner.
            def _in_meadow(x: float, z: float, margin: float = 0.0) -> bool:
                # south Giesewiesen arable field (z -3746..-3552), irregular western edge leaving a narrow
                # green footpath swath, and a green margin on the far east toward the Fulda
                if z < -3746.0 + margin or z > -3552.0 - margin:
                    return False
                if x < 5772.0 + margin or x > 6044.0 - margin:
                    return False
                t_z = (-3552.0 - z) / 194.0  # 0 at far north edge (z=-3552) .. 1 at near camera edge
                x_west = 5792.0 + 24.0 * math.sin(t_z * 4.1 + 0.6) + 22.0 * t_z + margin
                x_east = 6046.0 - 10.0 * t_z + 6.0 * math.sin(t_z * 6.3) - margin
                return x_west < x < x_east
            _mx0, _mx1 = 5760.0, 6056.0
            _mz0, _mz1 = -3750.0, -3546.0
            _mstep = 10.0
            _xi = _mx0
            while _xi < _mx1:
                _zi = _mz0
                while _zi < _mz1:
                    xa, xb = _xi, _xi + _mstep
                    za, zb = _zi, _zi + _mstep
                    cxm, czm = 0.5 * (xa + xb), 0.5 * (za + zb)
                    if _in_meadow(cxm, czm) and _in_meadow(xa, za) and _in_meadow(xb, zb):
                        pts_c = [(xa, za), (xb, za), (xb, zb), (xa, zb), (cxm, czm)]
                        if all(bbox[0] + 3 < px < bbox[1] - 3 and bbox[2] + 3 < pz < bbox[3] - 3 for px, pz in pts_c):
                            if not any(probe.is_asphalt(px, pz) for px, pz in pts_c):
                                q0 = sc.to_local(xa, probe.ground_y(xa, za) + 0.062, za)
                                q1 = sc.to_local(xb, probe.ground_y(xb, za) + 0.062, za)
                                q2 = sc.to_local(xb, probe.ground_y(xb, zb) + 0.062, zb)
                                q3 = sc.to_local(xa, probe.ground_y(xa, zb) + 0.062, zb)
                                # two-tone arable field: alternating warm golden-ochre and olive-gold rectangular swaths
                                cell_ix = int(round((xa - _mx0) / _mstep))
                                cell_iz = int(round((za - _mz0) / _mstep))
                                _mat_m = "ShopSign_MeadowArableWarm" if ((cell_ix // 2 + cell_iz // 3) % 2 == 0) else "ShopSign_MeadowOliveWarm"
                                sc.mesh.add_quad_auto_uv(q0, q1, q2, q3, _mat_m, uv_scale=0.075, force_up=True)
                    _zi += _mstep
                _xi += _mstep

            # 3. Dense Fuldaaue west riparian/meadow tree belt (~85 native mixed-species trees, 0 GLB tris!)
            west_zones = [
                ([(5420.0, -3530.0), (5760.0, -3530.0), (5680.0, -3650.0), (5560.0, -3620.0), (5420.0, -3720.0)], 22, 1001),
                ([(5420.0, -3730.0), (5560.0, -3630.0), (5730.0, -3710.0), (5880.0, -3780.0), (5820.0, -3860.0), (5420.0, -3860.0)], 22, 1002),
                ([(5420.0, -3875.0), (5840.0, -3875.0), (6020.0, -3860.0), (6060.0, -3980.0), (5890.0, -4090.0), (5420.0, -4120.0)], 24, 1003),
                ([(5420.0, -4170.0), (5890.0, -4150.0), (5880.0, -4245.0), (5420.0, -4245.0)], 18, 1004),
            ]
            exist_bld_boxes = [(min(p[0] for p in b["polygon_world"]) - 4, max(p[0] for p in b["polygon_world"]) + 4,
                                min(p[1] for p in b["polygon_world"]) - 4, max(p[1] for p in b["polygon_world"]) + 4) for b in kept]
            for rpts, tgt, sd in west_zones:
                _scatter_trees_region(sc, probe, bbox, rpts, tgt, seed=sd, min_sep=6.8, ring_r=2.4, scale_range=(0.84, 1.24), avoid_boxes=exist_bld_boxes)
            # Explicit feature trees along Grunnelbach/Fuldaaue edge + mixed conifers & birches along new riverside footpath
            _safe_add_tree(sc, [
                (5460.0, -3590.0, "oak", 1.22, 15.0), (5530.0, -3665.0, "linden", 1.12, 70.0),
                (5625.0, -3600.0, "oak", 1.26, 130.0), (5705.0, -3630.0, "linden", 1.16, 190.0),
                (5785.0, -3690.0, "birch", 1.12, 250.0), (5865.0, -3655.0, "conifer", 1.16, 310.0),
                (5950.0, -3712.0, "linden", 1.12, 35.0), (6035.0, -3738.0, "birch", 1.10, 95.0),
                (6120.0, -3748.0, "conifer", 1.14, 155.0), (6210.0, -3742.0, "linden", 1.20, 215.0),
                (6295.0, -3760.0, "linden", 1.10, 275.0), (6360.0, -3756.0, "oak", 1.08, 335.0),
                (5455.0, -3700.0, "linden", 1.22, 40.0), (5525.0, -3740.0, "conifer", 1.12, 100.0),
                (5605.0, -3782.0, "birch", 1.14, 160.0), (5860.0, -3870.0, "oak", 1.16, 220.0),
                # Additional mixed conifers/birches along Grunnelbach embankment north/south of footpath
                (5772.0, -3862.0, "birch", 1.04, 25.0), (5794.0, -3882.0, "conifer", 1.06, 85.0),
                (5816.0, -3863.0, "conifer", 1.05, 145.0), (5840.0, -3884.0, "birch", 1.02, 205.0),
                (5868.0, -3863.0, "conifer", 1.08, 265.0), (5892.0, -3885.0, "birch", 1.04, 325.0),
                (5916.0, -3862.0, "conifer", 1.06, 15.0), (5938.0, -3886.0, "birch", 1.03, 75.0),
                (5966.0, -3863.0, "conifer", 1.10, 135.0), (5988.0, -3887.0, "birch", 1.01, 195.0),
                (6010.0, -3865.0, "conifer", 1.07, 255.0), (5808.0, -3853.0, "birch", 1.05, 315.0),
            ], bbox, probe=probe)
            # Cycle 5: horizon tree belt along the south Giesewiesen meadow edge (seen in real commons_05 photo)
            # + native trees along the east Giesewiesen riverbank
            _safe_add_tree(sc, [
                (5880.0, -3582.0, "linden", 1.24, 15.0), (5908.0, -3576.0, "oak", 1.26, 75.0),
                (5936.0, -3570.0, "linden", 1.20, 135.0), (5964.0, -3582.0, "birch", 1.16, 195.0),
                (5992.0, -3576.0, "linden", 1.22, 255.0), (6020.0, -3570.0, "oak", 1.26, 315.0),
                (6048.0, -3582.0, "linden", 1.18, 35.0), (6076.0, -3576.0, "conifer", 1.22, 95.0),
                (6104.0, -3570.0, "linden", 1.20, 155.0), (6132.0, -3582.0, "oak", 1.24, 215.0),
                (6160.0, -3576.0, "birch", 1.16, 275.0), (6188.0, -3570.0, "linden", 1.22, 335.0),
                (6216.0, -3582.0, "oak", 1.22, 50.0),
                (5940.0, -3640.0, "oak", 1.20, 110.0), (6050.0, -3620.0, "linden", 1.14, 170.0),
                (6110.0, -3645.0, "linden", 1.14, 230.0), (6050.0, -3680.0, "birch", 1.10, 290.0),
                (5920.0, -3690.0, "linden", 1.12, 350.0), (6150.0, -3688.0, "conifer", 1.12, 40.0),
                # Cycle 6: denser far horizon tree line (double staggered row at z ~ -3540/-3552, x 5820..6360)
                (5832.0, -3542.0, "linden", 1.22, 40.0), (5856.0, -3556.0, "oak", 1.24, 75.0),
                (5880.0, -3538.0, "linden", 1.20, 110.0), (5906.0, -3553.0, "birch", 1.18, 145.0),
                (5932.0, -3548.0, "oak", 1.24, 180.0), (5960.0, -3536.0, "linden", 1.22, 215.0),
                (5986.0, -3552.0, "linden", 1.20, 250.0), (6012.0, -3540.0, "oak", 1.26, 285.0),
                (6038.0, -3555.0, "birch", 1.18, 320.0), (6066.0, -3544.0, "linden", 1.22, 355.0),
                (6094.0, -3550.0, "oak", 1.24, 30.0), (6122.0, -3538.0, "linden", 1.20, 65.0),
                (6150.0, -3554.0, "oak", 1.24, 100.0), (6178.0, -3542.0, "birch", 1.18, 135.0),
                (6206.0, -3556.0, "linden", 1.22, 170.0), (6234.0, -3544.0, "oak", 1.24, 205.0),
                (6262.0, -3552.0, "linden", 1.20, 240.0), (6290.0, -3540.0, "oak", 1.24, 275.0),
                (6318.0, -3554.0, "birch", 1.18, 310.0), (6346.0, -3542.0, "linden", 1.22, 345.0),
                (5812.0, -3576.0, "linden", 1.18, 25.0), (5846.0, -3594.0, "oak", 1.20, 60.0),
                (5924.0, -3598.0, "birch", 1.16, 95.0), (5980.0, -3600.0, "linden", 1.20, 130.0),
                (6050.0, -3596.0, "oak", 1.22, 165.0), (6110.0, -3602.0, "linden", 1.18, 200.0),
                (6180.0, -3595.0, "oak", 1.22, 235.0), (6240.0, -3600.0, "birch", 1.16, 270.0),
                (6300.0, -3594.0, "linden", 1.20, 305.0), (6350.0, -3578.0, "oak", 1.22, 340.0),
                # East Giesewiesen riverbank trees
                (6062.0, -3808.0, "birch", 1.12, 20.0), (6098.0, -3830.0, "linden", 1.16, 80.0),
                (6138.0, -3848.0, "oak", 1.18, 140.0), (6178.0, -3864.0, "birch", 1.14, 200.0),
                (6210.0, -3900.0, "linden", 1.16, 260.0), (6050.0, -3935.0, "oak", 1.16, 320.0),
                (6085.0, -3925.0, "linden", 1.12, 30.0), (6115.0, -3920.0, "birch", 1.08, 90.0),
                (6145.0, -3908.0, "linden", 1.10, 150.0), (6172.0, -3892.0, "oak", 1.12, 210.0),
                (6200.0, -3880.0, "birch", 1.06, 270.0),
            ], bbox, probe=probe)
            print(f"  [park_giesewiesen] scattered west Fuldaaue trees -> {len(sc.tree_instances)} in scene")

            # 3b. Grunnelbach riverside footpath ribbon (gravel/paver, terrain-clamped) + riverside benches & bollards
            fp_pts = [(5750.0, -3868.0), (5800.0, -3870.0), (5850.0, -3871.0), (5900.0, -3873.0), (5950.0, -3875.0), (6000.0, -3877.0), (6022.0, -3878.0)]
            _add_footpath_ribbon(sc, probe, fp_pts, width=2.3, mat="block_warm_de")
            # Park benches along Grunnelbach embankment footpath
            _safe_bench(sc, [
                (5785.0, -3865.5, 8.0), (5918.0, -3870.5, 6.0),
            ], probe=probe)
            # Small bollards at footpath entry points
            _safe_bollard(sc, [(5752.0, -3868.0), (5748.5, -3867.2), (6022.0, -3878.0), (6024.0, -3876.8)], probe=probe)

            # 4. Embankment hedgerow ribbons along Fuldaaue green belt + Cycle 4 riparian shrubs, mossy basalt stones & reed clumps
            # (Lightweight alpha-mask hedge helper ~18 verts/m keeps GLB <= 2.20 MiB on top of 112 native trees + viaduct)
            for si, hpts in enumerate([
                [(5868.0, -3846.0), (5924.0, -3854.0), (5982.0, -3862.0)],
                [(5620.0, -4210.0), (5690.0, -4220.0), (5760.0, -4230.0)],
                [(5952.0, -3864.0), (5978.0, -3866.0), (6004.0, -3868.0)],
                [(5820.0, -3868.0), (5846.0, -3870.0), (5872.0, -3872.0)],
                [(5920.0, -3876.0), (5948.0, -3877.0), (5976.0, -3878.0)],
                [(5850.0, -3880.0), (5880.0, -3881.0)],
                [(6042.0, -3849.0), (6072.0, -3847.0), (6102.0, -3848.0), (6132.0, -3848.0)],
                [(6052.0, -3884.0), (6084.0, -3883.0), (6116.0, -3882.0)],
            ]):
                _add_light_hedge(sc, probe, hpts, height=1.25 if si < 2 else 1.12, width=0.90 if si < 2 else 0.82, seed=420 + si)

            # 4b. Cycle 4: Natural mossy basalt stones & riparian reed clumps lining the Grunnelbach stream banks
            # (water-policy compliant: purely bounded rocks & alpha-mask sedge clumps, ZERO opaque water quads!)
            boulder_sites = [
                (5812.0, -3866.0, 0.95, 71), (5842.0, -3863.0, 0.80, 72), (5876.0, -3861.0, 1.05, 73),
                (5908.0, -3864.0, 0.85, 74), (5938.0, -3868.0, 0.92, 75), (5966.0, -3871.0, 0.78, 76),
                (5992.0, -3866.0, 1.00, 77), (6014.0, -3862.0, 0.82, 78), (5832.0, -3874.0, 0.72, 79),
                (5896.0, -3875.0, 0.88, 80), (5958.0, -3879.0, 0.76, 81), (6002.0, -3876.0, 0.84, 82),
                (5924.0, -3858.0, 0.74, 83), (5972.0, -3862.0, 0.90, 84),
            ]
            # Cycle 6: broaden the brook boulders/reeds downstream along the visible channel (x 6046..6138, z ~ -3852..-3860)
            boulder_sites += [
                (6052.0, -3855.0, 0.86, 85), (6074.0, -3852.0, 0.74, 86), (6098.0, -3856.0, 0.92, 87),
                (6124.0, -3853.0, 0.80, 88), (6064.0, -3859.0, 0.78, 89), (6110.0, -3858.0, 0.84, 90),
            ]
            n_rok = 0
            for bx_, bz_, br_, bsd_ in boulder_sites:
                if _add_riparian_boulder(sc, probe, bx_, bz_, radius=br_, seed=bsd_):
                    n_rok += 1
            reed_sites = [
                (5806.0, -3862.0, 1.55, 91), (5836.0, -3866.0, 1.42, 92), (5868.0, -3864.0, 1.60, 93),
                (5898.0, -3868.0, 1.48, 94), (5928.0, -3870.0, 1.58, 95), (5960.0, -3872.0, 1.45, 96),
                (5986.0, -3870.0, 1.62, 97), (6008.0, -3864.0, 1.50, 98), (5844.0, -3878.0, 1.38, 99),
                (5910.0, -3879.0, 1.46, 100), (5972.0, -3880.0, 1.40, 101), (6014.0, -3874.0, 1.52, 102),
                # downstream channel reeds (Cycle 6: denser brook corridor visible from commons_01..04)
                (6046.0, -3856.0, 1.58, 103), (6060.0, -3851.0, 1.44, 104), (6082.0, -3856.0, 1.62, 105),
                (6104.0, -3851.0, 1.50, 106), (6128.0, -3857.0, 1.56, 107), (6054.0, -3861.0, 1.36, 108),
                (6076.0, -3863.0, 1.44, 109), (6100.0, -3864.0, 1.34, 110), (6136.0, -3854.0, 1.48, 111),
                (6148.0, -3862.0, 1.40, 112),
            ]
            n_reed = 0
            for rx_, rz_, rh_, rsd_ in reed_sites:
                if _add_reed_clump(sc, probe, rx_, rz_, height=rh_, seed=rsd_):
                    n_reed += 1
            print(f"  [park_giesewiesen] Grunnelbach riparian boulders={n_rok}/{len(boulder_sites)} reeds={n_reed}/{len(reed_sites)}")

            # Cycle 6: denser Grunnelbach riparian canopy (native trees on both banks + downstream along channel)
            _safe_add_tree(sc, [
                # north bank (z ~ -3844..-3848)
                (6044.0, -3845.0, "birch", 1.14, 22.0), (6062.0, -3843.0, "oak", 1.16, 58.0),
                (6082.0, -3846.0, "linden", 1.12, 94.0), (6102.0, -3842.0, "birch", 1.10, 130.0),
                (6122.0, -3846.0, "oak", 1.14, 166.0), (6142.0, -3843.0, "linden", 1.10, 202.0),
                (6164.0, -3848.0, "birch", 1.12, 238.0), (6186.0, -3845.0, "oak", 1.12, 274.0),
                # south bank (z ~ -3886..-3892, behind footpath)
                (6048.0, -3888.0, "oak", 1.16, 30.0), (6068.0, -3892.0, "linden", 1.10, 66.0),
                (6088.0, -3886.0, "birch", 1.12, 102.0), (6108.0, -3890.0, "linden", 1.12, 138.0),
                (6128.0, -3884.0, "oak", 1.14, 174.0), (6148.0, -3880.0, "birch", 1.10, 210.0),
                (6168.0, -3872.0, "linden", 1.14, 246.0), (6192.0, -3862.0, "oak", 1.12, 282.0),
                # confluence upper bank toward Fulda
                (6160.0, -3906.0, "oak", 1.16, 40.0), (6184.0, -3896.0, "linden", 1.10, 76.0),
                (6172.0, -3924.0, "birch", 1.12, 112.0), (6198.0, -3910.0, "oak", 1.14, 148.0),
                (6206.0, -3934.0, "linden", 1.10, 184.0), (6150.0, -3824.0, "linden", 1.12, 220.0),
                (6172.0, -3816.0, "oak", 1.14, 256.0), (6194.0, -3822.0, "birch", 1.10, 292.0),
            ], bbox, probe=probe)

            _safe_planter(sc, [(5735.0, -3975.0), (5825.0, -4042.0)], probe=probe)
            _safe_bench(sc, [(5752.0, -3950.0, 20.0), (5862.0, -3872.0, -35.0)], probe=probe)
            _safe_lamps(sc, [(6008.0, -4025.0), (6012.0, -4095.0)], spacing=44.0, height=8.2, probe=probe)
            _safe_lamps(sc, [(5815.0, -4215.0), (5905.0, -4120.0)], spacing=44.0, height=8.2, probe=probe)
            if _ring_clear(probe, 5900.0, -4118.0, 0.8):
                furniture_de.add_glass_recycling_bank(sc, (5900.0, -4118.0), yaw=math.radians(15.0))

        elif key == "park_east_viaduct":
            # 1. East A49 viaduct continuous parapets, bridge piers & smooth-spline acoustic panels (x >= 6334..6800)
            _add_viaduct_acoustic_barriers(sc, probe, x_min=6334.0, x_max=6805.0)

            # 1b. Cycle 6: relocated Giesewiesen parked car (moved here to keep park_giesewiesen <= 2.15 MiB)
            #     on a clear flat maintenance apron south of the viaduct at (6520,-3905)
            _gy_car = probe.ground_y(6520.0, -3905.0)
            if not probe.is_asphalt(6520.0, -3905.0):
                sc.add_parked_car((6520.0, -3905.0), 78.0, style="wagon", color=(132, 36, 36), base_y_override=_gy_car)

            # 2. Cycle 4: 3 overhead steel motorway gantry sign frames across A49 viaduct spans
            #    (KASSEL-AUESTADION / MESSE KASSEL A49 / KASSEL-SUED) with lattice truss & lane signals
            for g_idx, g_frac, g_mat in (
                (12, 0.45, "ShopSign_GANTRY_01"),
                (13, 0.65, "ShopSign_GANTRY_02"),
                (15, 0.45, "ShopSign_GANTRY_03"),
            ):
                ok_g = _place_gantry_at_station(sc, probe, g_idx, g_frac, g_mat, width=2.15)
                print(f"  [park_east_viaduct] gantry st{g_idx} frac={g_frac}: ok={ok_g}")

            # 3. Cycle 4: 7 tall highway twin-arm streetlight poles along A49 viaduct outer edges
            for lx_p, lz_p, lyaw_d in (
                (6373.2, -3838.7, -74.5), (6380.1, -3813.6, 105.3),
                (6477.6, -3855.7, -81.8),
                (6592.6, -3875.2, -88.3), (6593.5, -3843.3, 91.5),
                (6708.7, -3884.9, -83.5), (6711.7, -3859.1, 96.9),
            ):
                _add_highway_span_lamp(sc, probe, lx_p, lz_p, math.radians(lyaw_d), height=11.5, arm_len=2.7, arm_dir=1.0)

        elif key == "park_sued_busstop":
            # 1. Messe Kassel P1 / P2 / Sued parking bays with occupied stalls & sculpted parked cars
            park_zones = [
                ("P1_south", (6420.0, -4120.0), (6480.0, -4128.0), 10, 55, 4.8, [0, 6], 21),
                ("P1_south_ext", (6420.0, -4112.0), (6482.0, -4120.0), 10, 55, 4.8, [1], 27),
                ("P2_west", (6516.0, -4146.0), (6586.0, -4158.0), 12, 65, 4.8, [1, 8], 23),
                ("P2_east", (6556.0, -4104.0), (6624.0, -4114.0), 12, 60, 4.8, [2], 29),
                ("Sued_A", (6440.0, -4176.0), (6520.0, -4186.0), 14, 60, 4.8, [2, 9], 25),
                ("Sued_D", (6520.0, -4212.0), (6600.0, -4220.0), 12, 60, 4.8, [4], 31),
            ]
            for pname, p0, p1, bays, ang, dep, occ, sd in park_zones:
                ok_bay = _add_parking_bay_with_cars(sc, probe, p0, p1, bays, ang, dep, occupied_indices=occ, seed=sd)
                print(f"  [park_sued] bay {pname}: ok={ok_bay}")
                if ok_bay:
                    # Painted white directional lane arrow in central aisle beside each bay
                    mx_ = 0.5 * (p0[0] + p1[0])
                    mz_ = 0.5 * (p0[1] + p1[1])
                    dx_, dz_ = p1[0] - p0[0], p1[1] - p0[1]
                    L_ = math.hypot(dx_, dz_)
                    ux_, uz_ = dx_ / L_, dz_ / L_
                    nx_, nz_ = -uz_, ux_
                    ayaw = math.atan2(-dz_, dx_)
                    # Place 2 arrows along the aisle surface (offset outward +7.2m from bay edge)
                    for frac in (0.30, 0.72):
                        ax_a = p0[0] + dx_ * frac + nx_ * 7.4
                        az_a = p0[1] + dz_ * frac + nz_ * 7.4
                        # Check arrow footprint clear of asphalt
                        ok_a = all(not probe.is_asphalt(ax_a + ux_ * s_ + nx_ * q_, az_a + uz_ * s_ + nz_ * q_) for s_ in (-1.6, 0.0, 1.6) for q_ in (-0.55, 0.0, 0.55))
                        if ok_a:
                            ay_ = probe.ground_y(ax_a, az_a) + 0.04
                            _add_parking_arrow(sc, probe, ax_a, az_a, ayaw, length=3.2, width=0.95, y_fn=lambda x, z, _y=ay_: _y)

            # 2b. Central aisle tall LED floodlight masts across P1/P2/Sued parking lots
            for mx_f, mz_f, mh_f, myaw_f in (
                (6410.0, -4100.0, 10.8, 0.0), (6545.0, -4098.0, 10.6, 0.0), (6625.0, -4100.0, 10.6, 0.0),
                (6415.0, -4160.0, 10.4, 1.57), (6500.0, -4162.0, 10.6, 0.0), (6580.0, -4168.0, 10.6, 0.0),
                (6420.0, -4220.0, 10.4, 0.0), (6500.0, -4225.0, 10.6, 0.0), (6590.0, -4228.0, 10.6, 0.0),
            ):
                _add_aisle_floodlight_mast(sc, probe, mx_f, mz_f, height=mh_f, yaw_rad=myaw_f)

            # 2c. Cycle 4: Crisp white stall divider lines + smooth cobble apron transitions on all 6 parking bays
            for p0_b, p1_b, bays_b, dep_b in (
                ((6420.0, -4120.0), (6480.0, -4128.0), 10, 4.8),
                ((6420.0, -4112.0), (6482.0, -4120.0), 10, 4.8),
                ((6516.0, -4146.0), (6586.0, -4158.0), 12, 4.8),
                ((6556.0, -4104.0), (6624.0, -4114.0), 12, 4.8),
                ((6440.0, -4176.0), (6520.0, -4186.0), 14, 4.8),
                ((6520.0, -4212.0), (6600.0, -4220.0), 12, 4.8),
            ):
                _add_parking_bay_stripes_and_apron(sc, probe, p0_b, p1_b, bays_b, dep_b)

            # 2d. Cycle 4: 3 accessible disabled-parking bays with crisp blue ground markings, blue signs & white borders
            for dis_x, dis_z, dis_yaw_d in (
                (6423.3, -4118.0, 8.0),   # P1_south west accessible bay
                (6519.3, -4144.1, 9.8),   # P2_west west accessible bay
                (6443.2, -4174.0, 6.9),   # Sued_A west accessible bay
            ):
                _add_parking_disabled_bay_marking(sc, probe, dis_x, dis_z, math.radians(dis_yaw_d), width=2.65, depth=4.6)

            # 2e. Cycle 4: 4 grounded granite curb islands with cobble bed & low clipped shrubs framing parking bays
            for isl_x, isl_z, isl_yaw_d, isl_len in (
                (6418.0, -4119.0, 8.0, 5.4),
                (6484.0, -4129.0, 8.0, 5.4),
                (6514.0, -4145.0, 9.7, 5.4),
                (6437.0, -4175.0, 6.9, 5.4),
            ):
                _add_granite_curb_island(sc, probe, isl_x, isl_z, math.radians(isl_yaw_d), length=isl_len, width=1.15)

            # 3. Messehallen Bus Stop (NVV / KVG) at (6362.5, -4225.1)
            bus_x, bus_z = 6362.5, -4225.1
            if _ring_clear(probe, bus_x, bus_z, 1.6):
                sc.add_bus_shelter((bus_x, bus_z), yaw=math.radians(15.0), bays=2, style="de_glass_dark")
                _safe_pylon(sc, [(bus_x + 3.5, bus_z + 1.5, 15.0)], probe=probe)
                _safe_bench(sc, [(bus_x, bus_z + 0.6, 15.0)], probe=probe)
            if _ring_clear(probe, bus_x + 8.0, bus_z + 4.0, 0.7):
                furniture_de.add_deutsche_post_box(sc, (bus_x + 8.0, bus_z + 4.0), yaw=math.radians(15.0))

            # 4. Bicycle parking stands along P1 west edge
            for k in range(10):
                t = k / 9.0
                bx = 6402.0 + t * 11.0
                bz = -4160.0 + t * 56.0
                if _box_rot_clear(probe, bx, bz, 0.5, 1.6, math.radians(10.0)):
                    by = probe.ground_y(bx, bz)
                    _add_box_rot(sc, bx, by + 0.42, bz, 0.12, 0.84, 1.5, math.radians(10.0), "MesseSteelFrameDE", uv_scale=0.5)

            # 5. Dense south/west riparian trees (~80 additional trees) + perimeter trees + hedges
            south_zones = [
                ([(6070.0, -3920.0), (6290.0, -3890.0), (6360.0, -4020.0), (6320.0, -4120.0), (6080.0, -4090.0)], 28, 1011),
                ([(6360.0, -4125.0), (6680.0, -4125.0), (6680.0, -4245.0), (6360.0, -4245.0)], 36, 1012),
                ([(6380.0, -3910.0), (6480.0, -3890.0), (6480.0, -3980.0), (6410.0, -4040.0), (6395.0, -3960.0)], 14, 1013),
            ]
            exist_boxes_s = []
            for rpts, tgt, sd in south_zones:
                _scatter_trees_region(sc, probe, bbox, rpts, tgt, seed=sd, min_sep=6.8, ring_r=2.4, scale_range=(0.84, 1.22), avoid_boxes=exist_boxes_s)
            # Explicit perimeter feature trees along parking lot margins
            _safe_add_tree(sc, [
                (6068.0, -4012.0, "linden", 1.12, 150.0), (6114.0, -4082.0, "birch", 1.08, 210.0),
                (6082.0, -4152.0, "linden", 1.10, 270.0), (6068.0, -4222.0, "conifer", 1.08, 330.0),
                (6190.0, -4102.0, "linden", 1.10, 45.0), (6224.0, -4184.0, "oak", 1.16, 105.0),
                (6140.0, -4226.0, "linden", 1.08, 165.0), (6228.0, -3958.0, "birch", 1.12, 225.0),
                (6274.0, -4024.0, "linden", 1.10, 285.0), (6442.0, -4138.0, "linden", 1.08, 20.0),
                (6506.0, -4144.0, "oak", 1.14, 80.0), (6572.0, -4140.0, "linden", 1.10, 140.0),
                (6622.0, -4130.0, "birch", 1.06, 200.0), (6418.0, -4192.0, "linden", 1.06, 260.0),
                (6476.0, -4204.0, "linden", 1.10, 320.0), (6536.0, -4198.0, "conifer", 1.08, 35.0),
                (6606.0, -4192.0, "oak", 1.12, 95.0), (6648.0, -4228.0, "linden", 1.10, 155.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6144.0, -4140.0), (6204.0, -4148.0), (6264.0, -4156.0)], seed=424, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6420.0, -4146.0), (6476.0, -4152.0), (6536.0, -4158.0)], seed=426, bbox=bbox, probe=probe)
            _safe_planter(sc, [(6085.0, -4000.0), (6160.0, -4170.0), (6275.0, -4040.0), (6420.0, -4218.0)], probe=probe)
            _safe_bench(sc, [
                (6050.0, -4012.0, 80.0), (6175.0, -4105.0, 15.0),
                (6235.0, -4180.0, -60.0), (6340.0, -4212.0, 160.0),
            ], probe=probe)
            _safe_bollard(sc, [(6372.0, -4215.0), (6378.0, -4212.0), (6370.0, -4219.0), (6390.0, -4160.0), (6392.0, -4120.0)], probe=probe)
            _safe_lamps(sc, [(6366.0, -4212.0), (6366.0, -4160.0), (6372.0, -4110.0)], spacing=44.0, height=8.2, probe=probe)
            _safe_lamps(sc, [(6255.0, -4075.0), (6295.0, -4020.0), (6220.0, -3960.0)], spacing=44.0, height=8.2, probe=probe)
            _safe_lamps(sc, [(6410.0, -4112.0), (6510.0, -4118.0), (6620.0, -4118.0)], spacing=48.0, height=8.6, probe=probe)
            if _ring_clear(probe, 6368.0, -4205.0, 0.6):
                sc.add_stvo_sign((6368.0, -4205.0), yaw=math.radians(10.0), code="H", height=2.4)
            if _ring_clear(probe, 6262.0, -4064.0, 0.6):
                sc.add_stvo_sign((6262.0, -4064.0), yaw=math.radians(-30.0), code="Z274-30", height=2.4)

        elif key in ("clubs_west", "clubs_east"):
            # Clubhouse / allotment clusters with timber viewing balconies, entrance canopies, denser clipped hedges,
            # painted parking-stall stripes, grounded timber mooring jetties & trees (Cycle 4)
            if key == "clubs_west":
                _safe_add_tree(sc, [
                    (5562.0, -3956.0, "oak", 1.14, 20.0),
                    (5620.0, -3942.0, "linden", 1.06, 80.0),
                    (5688.0, -4012.0, "birch", 1.02, 140.0),
                    (5604.0, -4098.0, "linden", 1.06, 200.0),
                    (5672.0, -4168.0, "linden", 1.04, 260.0),
                    (5572.0, -4218.0, "oak", 1.12, 320.0),
                ], bbox, probe=probe)
                _safe_add_tree(sc, [
                    (5640.0, -3928.0, "linden", 1.02, 30.0),
                    (5705.0, -4066.0, "birch", 1.00, 90.0),
                    (5560.0, -4052.0, "linden", 1.04, 150.0),
                ], bbox, probe=probe)
                _safe_hedge(sc, [(5600.0, -3950.0), (5650.0, -3958.0)], seed=431, bbox=bbox, probe=probe)
                _safe_hedge(sc, [(5580.0, -4015.0), (5635.0, -4022.0)], seed=432, bbox=bbox, probe=probe)
                # Cycle 4 denser clipped hedges around west clubhouses (lightweight alpha-mask cards)
                _add_light_hedge(sc, probe, [(5626.0, -4216.0), (5640.0, -4216.0), (5654.0, -4216.0)], height=1.25, width=0.85, seed=441)
                _add_light_hedge(sc, probe, [(5602.0, -4232.0), (5612.0, -4232.0), (5622.0, -4232.0)], height=1.15, width=0.80, seed=442)
                _add_light_hedge(sc, probe, [(5660.0, -4018.0), (5672.0, -4020.0), (5684.0, -4022.0)], height=1.20, width=0.82, seed=443)
                # Cycle 4 timber viewing balconies & entrance canopies on west clubhouses
                _add_club_balcony(sc, probe, 5658.0, -3973.2, math.atan2(-0.16, -1.0), width=8.4, depth=2.4, floor_y=2.9)
                _add_club_entrance_canopy(sc, probe, 5688.5, -3983.5, math.atan2(-0.16, -1.0), width=4.2, depth=2.2, h=3.0)
                _add_club_balcony(sc, probe, 5592.2, -3974.0, math.atan2(-0.16, 1.0), width=6.2, depth=2.2, floor_y=2.8)
                _add_club_entrance_canopy(sc, probe, 5634.5, -3973.8, math.atan2(-0.16, -1.0), width=3.8, depth=2.1, h=2.9)
                _add_club_balcony(sc, probe, 5634.0, -4215.6, math.atan2(-0.16, -1.0), width=8.8, depth=2.4, floor_y=3.1)
                _add_club_entrance_canopy(sc, probe, 5664.5, -4229.0, math.atan2(-0.16, -1.0), width=4.4, depth=2.2, h=3.1)
                # Cycle 4 painted parking bays near west clubhouses
                for p0_b, p1_b, bays_b, dep_b in (
                    ((5658.0, -4010.0), (5688.0, -4014.0), 5, 4.5),
                    ((5596.0, -4198.0), (5626.0, -4202.0), 5, 4.5),
                ):
                    if _add_parking_bay_with_cars(sc, probe, p0_b, p1_b, bays_b, 75, dep_b, occupied_indices=[1], seed=51):
                        _add_parking_bay_stripes_and_apron(sc, probe, p0_b, p1_b, bays_b, dep_b)
                # Cycle 4 grounded timber mooring jetty at west rowing boat sheds (Boathouse pitch at x=5562,z=-3817)
                ok_jw = _add_timber_jetty(sc, probe, (5562.0, -3808.5), (5582.0, -3808.5), width=1.9)
                print(f"  [clubs_west] timber jetty ok={ok_jw}")
                _safe_planter(sc, [(5630.0, -3996.0), (5650.0, -4160.0)], probe=probe)
            else:
                _safe_add_tree(sc, [
                    (5910.0, -3982.0, "linden", 1.08, 15.0),
                    (5972.0, -3960.0, "linden", 1.04, 75.0),
                    (6048.0, -4002.0, "oak", 1.12, 135.0),
                    (5942.0, -4082.0, "birch", 1.02, 195.0),
                    (5906.0, -4152.0, "linden", 1.06, 255.0),
                    (6058.0, -4192.0, "linden", 1.06, 315.0),
                    (5985.0, -4228.0, "oak", 1.10, 35.0),
                ], bbox, probe=probe)
                _safe_hedge(sc, [(5905.0, -3992.0), (5965.0, -3998.0)], seed=433, bbox=bbox, probe=probe)
                _safe_hedge(sc, [(6015.0, -4212.0), (6068.0, -4218.0)], seed=435, bbox=bbox, probe=probe)
                # Cycle 4 denser clipped hedges along east clubhouse plots & river terrace (lightweight alpha-mask cards)
                _add_light_hedge(sc, probe, [(6008.0, -4214.0), (6022.0, -4212.0), (6034.0, -4208.0)], height=1.30, width=0.90, seed=444, step_m=0.95)
                _add_light_hedge(sc, probe, [(5996.0, -4184.0), (6024.0, -4184.0)], height=1.20, width=0.85, seed=445, step_m=0.95)
                _add_light_hedge(sc, probe, [(6034.0, -4138.0), (6046.0, -4126.0)], height=1.15, width=0.82, seed=446, step_m=0.95)
                _add_light_hedge(sc, probe, [(6030.0, -4022.0), (6050.0, -4018.0)], height=1.22, width=0.86, seed=447, step_m=0.95)
                _add_light_hedge(sc, probe, [(5912.0, -4110.0), (5926.0, -4120.0), (5926.0, -4136.0)], height=1.18, width=0.84, seed=448, step_m=0.95)
                _add_light_hedge(sc, probe, [(6040.0, -4182.0), (6054.0, -4182.0)], height=1.10, width=0.80, seed=450, step_m=0.95)
                # Cycle 4 timber viewing balconies & entrance canopies on Fulda-side clubhouses
                _add_club_balcony(sc, probe, 6016.2, -4199.2, math.atan2(0.0, 1.0), width=8.8, depth=2.4, floor_y=3.2)
                _add_club_entrance_canopy(sc, probe, 6003.2, -4209.0, math.atan2(0.0, 1.0), width=4.8, depth=2.2, h=3.2)
                _add_club_balcony(sc, probe, 6029.4, -4128.3, math.atan2(0.0, 1.0), width=8.0, depth=2.2, floor_y=2.9)
                _add_club_entrance_canopy(sc, probe, 6013.8, -4118.2, math.atan2(0.15, 1.0), width=4.2, depth=2.1, h=2.9)
                _add_club_balcony(sc, probe, 6038.4, -4038.4, math.atan2(0.0, 1.0), width=8.2, depth=2.2, floor_y=2.9)
                _add_club_entrance_canopy(sc, probe, 6028.6, -4024.6, math.atan2(0.17, 1.0), width=4.4, depth=2.1, h=3.0)
                _add_club_balcony(sc, probe, 5895.2, -4109.0, math.atan2(0.17, 1.0), width=8.2, depth=2.2, floor_y=2.5)
                _add_club_entrance_canopy(sc, probe, 5895.0, -4134.0, math.atan2(0.17, 1.0), width=4.0, depth=2.1, h=2.6)
                _add_club_entrance_canopy(sc, probe, 5985.0, -4040.6, math.atan2(0.13, 1.0), width=4.0, depth=2.1, h=2.9)
                # Cycle 4 painted parking bays near east clubs (stripe/apron delineation, no parked cars to stay <=2.20 MiB)
                for p0_b, p1_b, bays_b, dep_b in (
                    ((5882.0, -4084.0), (5912.0, -4088.0), 5, 4.5),
                    ((6024.0, -4176.0), (6050.0, -4180.0), 4, 4.5),
                ):
                    if _add_parking_bay_with_cars(sc, probe, p0_b, p1_b, bays_b, 75, dep_b, occupied_indices=[], seed=53):
                        _add_parking_bay_stripes_and_apron(sc, probe, p0_b, p1_b, bays_b, dep_b)
                # Cycle 4 grounded timber mooring jetties on Fulda-side east boathouses (Ruderverein / Wassersport / Feuerwehr)
                # ZERO opaque water quads: timber structure only, live Sierra Water stays 100% uncovered!
                jetties_e = [
                    ((6020.0, -4202.0), (6084.0, -4202.0), 2.2),  # Ruderverein Goethegymnasium jetty
                    ((6038.0, -4132.0), (6084.0, -4132.0), 2.0),  # Wassersportverein Engelsburg jetty
                    ((6040.0, -4042.0), (6084.0, -4042.0), 2.0),  # Feuerwehrverein jetty
                ]
                for j_i, (jp0, jp1, jw) in enumerate(jetties_e):
                    ok_je = _add_timber_jetty(sc, probe, jp0, jp1, width=jw)
                    print(f"  [clubs_east] timber jetty {j_i+1}: ok={ok_je}")
                _safe_planter(sc, [(5910.0, -4056.0), (5990.0, -4042.0), (6010.0, -4210.0)], probe=probe)
                _safe_bench(sc, [(5916.0, -4066.0, 15.0), (5924.0, -4178.0, -20.0)], probe=probe)
                _safe_lamps(sc, [(5915.0, -4035.0), (5915.0, -4110.0), (6010.0, -4200.0)], spacing=44.0, height=8.0, probe=probe)

        elif key == "south_tower":
            # 1. Rooftop mechanical penthouses / HVAC + entrance canopy on tRkr & Berufsbildungszentrum
            for bx, bz, bh, bsx, bsy, bsz, byaw in (
                (6773.0, -3659.0, 12.1, 22.0, 2.4, 14.0, math.radians(-75.0)),
                (6718.8, -3502.5, 23.9, 8.0, 2.8, 6.0, math.radians(-15.0)),
            ):
                gy_b = sc.ground_y(bx, bz)
                _add_box_rot(sc, bx, gy_b + bh + bsy * 0.45, bz, bsx, bsy, bsz, byaw, "MesseCladSilverDE", uv_scale=0.4)
            # Entrance canopy on tRkr west side (x=6740, z=-3660)
            cgy = sc.ground_y(6736.0, -3660.0)
            _add_box_rot(sc, 6738.0, cgy + 4.2, -3660.0, 4.2, 0.32, 8.6, math.radians(-10.0), "MesseSteelFrameDE", uv_scale=0.45)
            _add_box_rot(sc, 6738.0, cgy + 4.4, -3660.0, 3.0, 0.10, 6.8, math.radians(-10.0), "MesseGlassCanopyDE", uv_scale=0.5)
            for oz in (-3.4, 3.4):
                px = 6735.2 + oz * math.sin(math.radians(-10.0))
                pz = -3660.0 + oz * math.cos(math.radians(-10.0))
                if _box_rot_clear(probe, px, pz, 0.5, 0.5, 0.0):
                    _add_box_rot(sc, px, cgy + 1.8, pz, 0.28, 4.2, 0.28, 0.0, "MesseSteelFrameDE", uv_scale=0.45)

            # 2. Courtyard trees, hedges, lamps & RM zebra crosswalk
            _safe_add_tree(sc, [
                (6790.0, -3524.0, "oak", 1.14, 140.0),
                (6734.0, -3612.0, "linden", 1.08, 200.0),
                (6802.0, -3640.0, "linden", 1.06, 320.0),
                (6804.0, -3686.0, "oak", 1.14, 35.0),
                (6722.0, -3672.0, "linden", 1.06, 95.0),
                (6780.0, -3696.0, "linden", 1.08, 110.0),
                (6726.0, -3564.0, "linden", 1.04, 250.0),
                (6764.0, -3546.0, "birch", 1.04, 15.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6736.0, -3664.0), (6760.0, -3662.0), (6796.0, -3658.0)], seed=432, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6744.0, -3634.0), (6776.0, -3630.0)], seed=436, bbox=bbox, probe=probe)
            _safe_bench(sc, [(6732.0, -3650.0, 170.0), (6774.0, -3672.0, 10.0)], probe=probe)
            _safe_planter(sc, [(6732.0, -3644.0), (6768.0, -3680.0)], probe=probe)
            _safe_lamps(sc, [(6730.0, -3682.0), (6774.0, -3678.0), (6798.0, -3638.0), (6740.0, -3622.0)], spacing=42.0, height=8.2, probe=probe)
            _add_rm_crosswalk(sc, probe, (6709.0, -3705.0), (6717.0, -3712.0), width=3.0)

        elif key == "south_edu":
            # 1. Rooftop HVAC & skylights on SE institutional buildings
            for bx, bz, bsx, bsy, bsz, byaw in (
                (6726.0, -3570.0, 10.0, 1.6, 6.0, math.radians(-20.0)),
                (6718.0, -3540.0, 9.0, 1.4, 5.5, math.radians(-15.0)),
            ):
                gy_b = sc.ground_y(bx, bz)
                _add_box_rot(sc, bx, gy_b + 10.2, bz, bsx, bsy, bsz, byaw, "MesseCladSilverDE", uv_scale=0.4)

            # 2. Entrance canopies on Bauteil C / D courtyard entries
            for cx_, cz_, cyaw in ((6712.0, -3598.0, -12.0), (6752.0, -3596.0, -12.0)):
                cgy = sc.ground_y(cx_, cz_)
                _add_box_rot(sc, cx_, cgy + 3.9, cz_, 4.8, 0.28, 2.6, math.radians(cyaw), "MesseSteelFrameDE", uv_scale=0.45)
                _add_box_rot(sc, cx_, cgy + 4.06, cz_, 4.0, 0.09, 1.9, math.radians(cyaw), "MesseGlassCanopyDE", uv_scale=0.5)

            # 3. Courtyard paving apron (non-asphalt, terrain clamped)
            for ix in range(6):
                for iz in range(4):
                    xa = 6698.0 + 92.0 * ix / 6.0
                    xb = 6698.0 + 92.0 * (ix + 1) / 6.0
                    za = -3614.0 + 20.0 * iz / 4.0
                    zb = -3614.0 + 20.0 * (iz + 1) / 4.0
                    pts_chk = [(xa, za), (xb, za), (xb, zb), (xa, zb), ((xa + xb) * 0.5, (za + zb) * 0.5)]
                    if any(probe.is_asphalt(px, pz) for px, pz in pts_chk):
                        continue
                    p00 = sc.to_local(xa, probe.ground_y(xa, za) + 0.04, za)
                    p10 = sc.to_local(xb, probe.ground_y(xb, za) + 0.04, za)
                    p11 = sc.to_local(xb, probe.ground_y(xb, zb) + 0.04, zb)
                    p01 = sc.to_local(xa, probe.ground_y(xa, zb) + 0.04, zb)
                    sc.mesh.add_quad_auto_uv(p00, p01, p11, p10, "block_warm_de", force_up=True)

            # 4. Courtyard trees, hedges, planters, benches, lamps, bollards & Bauteil F parking bay with 2 cars
            _safe_add_tree(sc, [
                (6738.0, -3546.0, "linden", 1.08, 20.0),
                (6764.0, -3538.0, "linden", 1.04, 80.0),
                (6768.0, -3618.0, "birch", 1.04, 260.0),
                (6700.0, -3648.0, "linden", 1.04, 155.0),
                (6682.0, -3592.0, "birch", 1.02, 215.0),
                (6674.0, -3552.0, "linden", 1.08, 275.0),
                (6694.0, -3498.0, "linden", 1.06, 335.0),
                (6756.0, -3574.0, "oak", 1.12, 50.0),
                (6790.0, -3612.0, "linden", 1.04, 130.0),
                (6724.0, -3622.0, "linden", 1.06, 190.0),
            ], bbox, probe=probe)
            _safe_hedge(sc, [(6698.0, -3606.0), (6728.0, -3608.0), (6756.0, -3606.0)], seed=431, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6704.0, -3530.0), (6740.0, -3532.0)], seed=433, bbox=bbox, probe=probe)
            _safe_hedge(sc, [(6768.0, -3600.0), (6802.0, -3602.0)], seed=437, bbox=bbox, probe=probe)
            _safe_planter(sc, [(6714.0, -3614.0), (6786.0, -3612.0)], probe=probe)
            _safe_bench(sc, [(6724.0, -3602.0, 10.0), (6768.0, -3602.0, -10.0), (6746.0, -3616.0, 5.0)], probe=probe)
            _safe_bollard(sc, [(6716.0, -3602.0), (6724.0, -3602.0), (6740.0, -3602.0), (6702.0, -3584.0), (6702.0, -3592.0)], probe=probe)
            _safe_lamps(sc, [(6710.0, -3618.0), (6748.0, -3620.0), (6786.0, -3618.0), (6690.0, -3542.0)], spacing=42.0, height=8.2, probe=probe)
            # Parking bay at Bauteil F (unoccupied apron for budget)
            if _parking_bay_clear(probe, (6740.0, -3612.0), (6792.0, -3612.0), 4.6):
                sc.add_parking_bay([(6740.0, -3612.0), (6792.0, -3612.0)], bays=8, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=4.6)

        glb = _glb_path(eid)
        print(f"[KS-040] Exporting {glb} ...")
        ok, rep = sc.build_and_verify(glb, max_mib=2.20, raise_on_fail=False)
        print(
            f"[KS-040] {eid}: ok={ok} size={rep.get('size_mib')} MiB tris={rep.get('tris')} verts={rep.get('verts')} "
            f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} trees={len(rep.get('tree_instances', []))}"
        )
        if not ok:
            print(f"[KS-040] FAIL detail for {eid}: {rep.get('errors')}")
        built_specs.append({
            "scene": sc,
            "id": eid,
            "name": ename,
            "glb": glb,
            "report": rep,
        })

    # Augment registered tree instances with exact species inferred from native GLB name
    # (register_tree stores `glb: tree_<species>_lod1.glb` without a `species` key)
    for spec in built_specs:
        for ti in (spec["scene"].tree_instances or []):
            if not ti.get("species"):
                glb_n = str(ti.get("glb", "tree_linden_lod1.glb")).lower()
                for sp_k in ("conifer", "birch", "oak", "linden"):
                    if f"tree_{sp_k}_" in glb_n:
                        ti["species"] = sp_k
                        break
                else:
                    ti["species"] = "linden"

    print(f"[KS-040] Registering {len(built_specs)} sub-block scenes + native trees atomically...")
    res = kbk.register_sector_scenes(
        SECTOR_ID,
        built_specs,
        supersedes=gt["sector"]["existing_landmark_ids"],
    )
    print(
        "[KS-040] Registration result:",
        {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded", "errors")}
        if isinstance(res, dict)
        else res,
    )


if __name__ == "__main__":
    build_all()
