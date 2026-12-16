# -*- coding: utf-8 -*-
"""
Messe Kassel Phase 2 — Extended ~560 m x 360 m Hero Corridor Generator.
Builds 3 modular GLB sectors seamlessly extending Phase 1 (245 x 165 m) across tiles
411..414 x 390..393, calibrated to exact TileManager::heightAt terrain, OSM building
footprints, w/51_48.json.gz roads, rails.json.gz tracks, and verified Google Maps aerials:

  1. kassel_messe_halls_east.glb       @ world (6655.0, -3985.0)  (<= 3.5 MB)
     Hall 3/4, Hall 5/6, Hall 7, Hall 8/9, Rothenbach-Halle (Hall 10/11), inner loading
     courtyard, 3D truck loading docks (Laderampen), Tor B & Tor C gates, Damaschkestrasse East.
  2. kassel_messe_west_corridor.glb    @ world (6290.0, -3965.0)  (<= 3.5 MB)
     Damaschkestrasse west bend & south perimeter toward A49/Waldau, expanded Parkplatz A
     south bays, west elevated railway embankment + Fuldabruecke Lossetalbahn east abutment
     & approach truss, riverside Fuldaaue path, and riparian deciduous woodland.
  3. kassel_messe_north_fuldaaue.glb   @ world (6420.0, -4155.0)  (<= 3.5 MB)
     Damaschkestrasse north beyond viaduct, Fuldaaue park road, curved Buga-See terraced
     parking lot, Parkplatz P & Parkplatz 2, pedestrian/cycle paths, park meadows, trail
     benches, wooden bollards, directional park signage, and multi-species oak/linden/birch groves.

Strictly baseline JPEG/PNG textures, 0 WebP, 0 Draco, 0 Cyrillic.
"""

import os
import sys
import json
import math
import random
import shutil
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures")
OUT_LOCAL = os.path.join(SCRIPT_DIR, "exports")
OUT_GAME = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
TERRAIN_P2_JSON = os.path.join(SCRIPT_DIR, "kassel_messe_phase2_terrain_grid.json")
BAU_SCRIPTS = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"

# Exact Phase 2 modular landmark anchors (wx, wz) matching landmarks.json groundAnchor
ANCHORS_P2 = {
    "kassel_messe_halls_east":     (6655.0, -3985.0),
    "kassel_messe_west_corridor":  (6290.0, -3965.0),
    "kassel_messe_north_fuldaaue": (6420.0, -4155.0),
}

# Shared geometric axes (identical to Phase 1 for millimeter-exact continuity!)
DAM_X0, DAM_Z0 = 6403.37, -4038.99
DAM_ANG_W = math.atan2(-4059.95 - (-4038.99), 6531.37 - 6403.37)  # -9.30 deg
DAM_UX, DAM_UZ = math.cos(DAM_ANG_W), math.sin(DAM_ANG_W)
DAM_NX, DAM_NZ = -DAM_UZ, DAM_UX  # South-SSE perpendicular

RAIL_X0, RAIL_Z0 = 6407.60, -4063.00
RAIL_ANG_W = math.atan2(-4071.90 - (-4054.00), 6468.20 - 6351.50)  # -8.72 deg
RAIL_UX, RAIL_UZ = math.cos(RAIL_ANG_W), math.sin(RAIL_ANG_W)
RAIL_NX, RAIL_NZ = -RAIL_UZ, RAIL_UX

# Hall campus basis anchored at Hall 1 north ridge (6476.00, -4012.72)
HALL_X0, HALL_Z0 = 6476.00, -4012.72
HALL_UX, HALL_UZ = 0.9827, -0.1854   # East-ENE along hall north front
HALL_VX, HALL_VZ = 0.1854, 0.9827    # South-SSE along hall ridges

# Phase 2 Signage & Loading-Dock Atlas UV map (2048x1024 -> crisp, compact ~110 KB PNG!)
P2_UVS = {}


def _uv_rect(x0, y0, x1, y1, w=2048.0, h=1024.0):
    pad = 4.0
    return (
        (x0 + pad) / w,
        1.0 - (y1 - pad) / h,
        (x1 - pad) / w,
        1.0 - (y0 + pad) / h,
    )


def _init_p2_uvs():
    # Row 0 (y = 0..512): Hall number signs & Rothenbach-Halle fascia & dock door
    P2_UVS["halle_34"]    = _uv_rect(0,    0, 512,  256)
    P2_UVS["halle_56"]    = _uv_rect(512,  0, 1024, 256)
    P2_UVS["halle_7"]     = _uv_rect(0,    256, 512,  512)
    P2_UVS["halle_89"]    = _uv_rect(512,  256, 1024, 512)
    P2_UVS["halle_1011"]  = _uv_rect(1024, 0, 1664, 256)
    P2_UVS["tor_b"]       = _uv_rect(1024, 256, 1344, 512)
    P2_UVS["tor_c"]       = _uv_rect(1344, 256, 1664, 512)
    P2_UVS["dock_door"]   = _uv_rect(1664, 0, 2048, 512)
    # Row 1 (y = 512..1024): Park directional signs, A49/Waldau signs, Tor F, Bus H, Hazard stripes
    P2_UVS["fuldaaue_dir"]= _uv_rect(0,    512, 640,  768)
    P2_UVS["bugasee_dir"] = _uv_rect(0,    768, 640,  1024)
    P2_UVS["a49_waldau"]  = _uv_rect(640,  512, 1280, 768)
    P2_UVS["tor_f"]       = _uv_rect(640,  768, 1280, 1024)
    P2_UVS["park_p2"]     = _uv_rect(1280, 512, 1664, 768)
    P2_UVS["bus_h"]       = _uv_rect(1280, 768, 1536, 1024)
    P2_UVS["speed_50"]    = _uv_rect(1536, 768, 1792, 1024)
    P2_UVS["hazard_yb"]   = _uv_rect(1664, 512, 2048, 768)
    P2_UVS["park_west"]   = _uv_rect(1792, 768, 2048, 1024)


_init_p2_uvs()


def _font(sz, bold=True):
    from PIL import ImageFont
    paths = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]
        if bold else
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"]
    )
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


# ==============================================================================
# PHASE 2 COMPACT PBR TEXTURE & SIGNAGE GENERATOR (BASELINE JPEG/PNG ONLY!)
# ==============================================================================
def generate_phase2_textures():
    """Generates Phase 2 PBR maps (bronze-grey Hall 3/4 roof, park gravel path, birch bark, meadow grass, signage atlas)."""
    import numpy as np
    from PIL import Image, ImageDraw

    os.makedirs(TEX_DIR, exist_ok=True)
    rng_np = np.random.default_rng(2026077)

    def height_to_normal(h_arr, strength=2.6):
        gx = (np.roll(h_arr, -1, axis=1) - np.roll(h_arr, 1, axis=1)) * 0.5 * strength
        gy = (np.roll(h_arr, -1, axis=0) - np.roll(h_arr, 1, axis=0)) * 0.5 * strength
        nx, ny, nz = -gx, gy, np.ones_like(h_arr)
        inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
        rgb = np.stack([nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5], axis=-1)
        return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")

    def tileable_noise(sz, octaves=(4, 16, 48)):
        acc = np.zeros((sz, sz), dtype=np.float32)
        wsum = 0.0
        for fi, freq in enumerate(octaves):
            w = 0.55 ** fi
            g = rng_np.uniform(0.0, 1.0, size=(freq, freq)).astype(np.float32)
            im = Image.fromarray((g * 255).astype(np.uint8), "L").resize((sz, sz), Image.BICUBIC)
            acc += (np.array(im, dtype=np.float32) / 255.0) * w
            wsum += w
        return acc / wsum

    # 1. Weathered Bronze-Grey Corrugated Roof (Hall 3/4 north-central roof in step_6_shot_2!)
    R = 512
    n_r = tileable_noise(R, (4, 16, 48))
    arr_br = np.stack([
        118 + (n_r - 0.5) * 24,
        104 + (n_r - 0.5) * 20,
        98  + (n_r - 0.5) * 18,
    ], axis=-1)
    h_br = np.full((R, R), 0.35, dtype=np.float32)
    for sx in range(0, R, 32):
        arr_br[:, sx:sx + 4] *= 1.15
        arr_br[:, sx + 4:sx + 7] *= 0.68
        h_br[:, sx:sx + 5] = 0.88
    Image.fromarray(np.clip(arr_br, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_roof_bronzegrey.jpg"), quality=84
    )
    height_to_normal(h_br, strength=3.0).save(
        os.path.join(TEX_DIR, "messe_roof_bronzegrey_nor.jpg"), quality=80
    )

    # 2. Light-Grey Flat Membrane Roof (Hall 5/6 east wing & Rothenbach-Halle foyer strips!)
    n_fl = tileable_noise(R, (4, 12, 32))
    arr_fl = np.stack([
        182 + (n_fl - 0.5) * 22,
        188 + (n_fl - 0.5) * 22,
        194 + (n_fl - 0.5) * 20,
    ], axis=-1)
    for sx in range(0, R, 64):
        arr_fl[:, sx:sx + 2] *= 0.84
    Image.fromarray(np.clip(arr_fl, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_roof_flatgrey.jpg"), quality=84
    )

    # 3. Fuldaaue Light-Grey Crushed-Stone Park Pedestrian & Cycle Path (step_8_shot_1!)
    n_pt = tileable_noise(R, (6, 24, 96))
    grit = rng_np.normal(0.0, 9.0, size=(R, R, 1)).astype(np.float32)
    arr_pt = np.stack([
        186 + (n_pt - 0.5) * 26,
        180 + (n_pt - 0.5) * 24,
        166 + (n_pt - 0.5) * 22,
    ], axis=-1) + grit
    Image.fromarray(np.clip(arr_pt, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_park_path.jpg"), quality=84
    )
    height_to_normal(np.clip(arr_pt.mean(axis=2) / 255.0, 0, 1), strength=2.4).save(
        os.path.join(TEX_DIR, "messe_park_path_nor.jpg"), quality=78
    )

    # 4. Sunlit Fuldaaue Park Meadow Grass (warmer golden-green lawn contrasting deep woodland!)
    n_md = tileable_noise(R, (4, 16, 64))
    arr_md = np.stack([
        106 + (n_md - 0.5) * 30,
        134 + (n_md - 0.5) * 32,
        66  + (n_md - 0.5) * 20,
    ], axis=-1) + rng_np.normal(0.0, 5.5, size=(R, R, 1)).astype(np.float32)
    Image.fromarray(np.clip(arr_md, 0, 255).astype(np.uint8), "RGB").save(
        os.path.join(TEX_DIR, "messe_park_meadow.jpg"), quality=82
    )

    # 5. European Silver Birch Pale White Bark with Dark Horizontal Lenticels
    B = 256
    n_bk = tileable_noise(B, (4, 16))
    arr_bk = np.stack([
        214 + (n_bk - 0.5) * 22,
        210 + (n_bk - 0.5) * 22,
        200 + (n_bk - 0.5) * 20,
    ], axis=-1)
    im_bk = Image.fromarray(np.clip(arr_bk, 0, 255).astype(np.uint8), "RGB")
    dbk = ImageDraw.Draw(im_bk)
    rr = random.Random(4409)
    for _ in range(90):
        x0 = rr.randint(0, B - 28)
        y0 = rr.randint(0, B - 6)
        w_l = rr.randint(12, 42)
        h_l = rr.randint(2, 5)
        dbk.rectangle((x0, y0, x0 + w_l, y0 + h_l), fill=(48, 44, 40))
    # Darker fissured base strip
    dbk.rectangle((0, B - 42, B, B), fill=(68, 62, 56))
    im_bk.save(os.path.join(TEX_DIR, "messe_bark_birch.jpg"), quality=82)

    # 6. Phase 2 2048x1024 Hall Signage, Loading Docks & Fuldaaue Park Atlas (baseline PNG!)
    W_A, H_A = 2048, 1024
    atl = Image.new("RGBA", (W_A, H_A), (238, 240, 242, 255))
    da = ImageDraw.Draw(atl)

    BLUE = (22, 86, 164, 255)
    NAVY = (18, 52, 98, 255)
    RED = (204, 28, 30, 255)
    YEL = (242, 198, 24, 255)
    GRN = (32, 114, 54, 255)
    WHT = (246, 246, 244, 255)
    BLK = (24, 26, 30, 255)
    GRY = (146, 152, 158, 255)

    def draw_hall_badge(x0, y0, w, h, title, sub, bg=BLUE):
        da.rectangle((x0, y0, x0 + w, y0 + h), fill=WHT)
        da.rectangle((x0 + 10, y0 + 10, x0 + w - 10, y0 + h - 10), fill=bg, outline=WHT, width=6)
        da.rectangle((x0 + 10, y0 + h - 42, x0 + w - 10, y0 + h - 10), fill=YEL)
        da.text((x0 + 32, y0 + 28), title, fill=WHT, font=_font(68 if w <= 512 else 62, True))
        da.text((x0 + 34, y0 + 124), sub, fill=(224, 236, 252, 255), font=_font(36, False))

    draw_hall_badge(0,    0,   512, 256, "HALLE 3/4", "Messe Kassel")
    draw_hall_badge(512,  0,   512, 256, "HALLE 5/6", "Messe Kassel")
    draw_hall_badge(0,    256, 512, 256, "HALLE 7",   "Ausstellungshalle")
    draw_hall_badge(512,  256, 512, 256, "HALLE 8/9", "Messe Kassel")
    draw_hall_badge(1024, 0,   640, 256, "HALLE 10/11", "ROTHENBACH-HALLE", bg=NAVY)

    # Tor B & Tor C gate boards
    for x0, lbl, sub in [(1024, "TOR B", "Anlieferung"), (1344, "TOR C", "Halle 8-11")]:
        da.rectangle((x0, 256, x0 + 320, 512), fill=WHT)
        da.rectangle((x0 + 12, 268, x0 + 308, 500), fill=WHT, outline=BLUE, width=10)
        da.rectangle((x0 + 12, 268, x0 + 308, 390), fill=BLUE)
        da.text((x0 + 46, 294), lbl, fill=WHT, font=_font(64, True))
        da.text((x0 + 44, 418), sub, fill=BLK, font=_font(36, True))

    # Corrugated steel industrial truck loading dock roll-up door (1664..2048, 0..512)
    da.rectangle((1664, 0, 2048, 512), fill=(154, 160, 166, 255))
    for gy in range(12, 504, 22):
        da.rectangle((1676, gy, 2036, gy + 14), fill=(176, 182, 188, 255))
        da.line([(1676, gy + 16), (2036, gy + 16)], fill=(112, 118, 124, 255), width=3)
    # Two small glazed vision lites on dock door
    for vx in (1736, 1884):
        da.rectangle((vx, 198, vx + 96, 248), fill=(36, 48, 58, 255), outline=(72, 76, 82, 255), width=5)
    da.rectangle((1664, 0, 2048, 512), outline=(82, 86, 92, 255), width=12)

    # Row 1: Fuldaaue / Buga-See park directional signboards
    # [0..640, 512..768] fuldaaue_dir
    da.rectangle((0, 512, 640, 768), fill=WHT)
    da.rounded_rectangle((14, 526, 626, 754), radius=20, fill=WHT, outline=GRN, width=12)
    da.rectangle((14, 526, 626, 606), fill=GRN)
    da.text((38, 540), "FULDAAUE  KASSEL", fill=WHT, font=_font(44, True))
    da.text((38, 626), "\u2191  Buga-See  \u00b7  Wasserspielplatz", fill=BLK, font=_font(28, True))
    da.text((38, 686), "\u2190  Fuldaradweg R1   |   Messe  \u2192", fill=NAVY, font=_font(28, True))

    # [0..640, 768..1024] bugasee_dir
    da.rectangle((0, 768, 640, 1024), fill=WHT)
    da.rounded_rectangle((14, 782, 626, 1010), radius=20, fill=WHT, outline=BLK, width=10)
    da.text((38, 804), "\u2191  Buga-See / Parkplatz", fill=BLK, font=_font(40, True))
    da.text((38, 874), "\u2192  Parkplatz 2  \u00b7  Grillplatz", fill=GRN, font=_font(36, True))
    da.text((38, 938), "\u2193  Messe Kassel  \u00b7  A 49", fill=BLUE, font=_font(36, True))

    # [640..1280, 512..768] a49_waldau (German yellow federal directional sign Zeichen 434!)
    da.rectangle((640, 512, 1280, 768), fill=YEL)
    da.rounded_rectangle((654, 526, 1266, 754), radius=20, fill=YEL, outline=BLK, width=12)
    da.rectangle((684, 554, 834, 628), fill=BLUE, outline=WHT, width=4)
    da.text((706, 566), "A 49", fill=WHT, font=_font(44, True))
    da.text((860, 562), "Kassel-Waldau", fill=BLK, font=_font(44, True))
    da.text((680, 662), "\u2193  B 83  \u00b7  Marburg  \u00b7  G\u00f6ttingen", fill=BLK, font=_font(28, True))

    # [640..1280, 768..1024] tor_f
    da.rectangle((640, 768, 1280, 1024), fill=WHT)
    da.rectangle((654, 782, 1266, 1010), fill=WHT, outline=BLUE, width=12)
    da.rectangle((654, 782, 920, 1010), fill=BLUE)
    da.text((682, 852), "TOR F", fill=WHT, font=_font(58, True))
    da.text((944, 822), "Technik-", fill=BLK, font=_font(44, True))
    da.text((944, 884), "zufahrt", fill=BLK, font=_font(44, True))
    da.text((944, 946), "Halle 1 - 7", fill=BLUE, font=_font(34, True))

    # [1280..1664, 512..768] park_p2
    da.rectangle((1280, 512, 1664, 768), fill=BLUE)
    da.rounded_rectangle((1294, 526, 1650, 754), radius=18, fill=BLUE, outline=WHT, width=10)
    da.text((1320, 562), "P  Parkplatz 2", fill=WHT, font=_font(38, True))
    da.text((1330, 646), "Buga-See / Messe", fill=(220, 236, 252, 255), font=_font(30, False))

    # [1280..1536, 768..1024] bus_h: German yellow/green H bus stop sign
    da.rectangle((1280, 768, 1536, 1024), fill=WHT)
    da.ellipse((1298, 786, 1518, 1006), fill=YEL, outline=GRN, width=18)
    da.text((1358, 816), "H", fill=GRN, font=_font(142, True))

    # [1536..1792, 768..1024] speed_50: StVO 274-50
    da.rectangle((1536, 768, 1792, 1024), fill=WHT)
    da.ellipse((1554, 786, 1774, 1006), fill=RED)
    da.ellipse((1588, 820, 1740, 972), fill=WHT)
    da.text((1608, 848), "50", fill=BLK, font=_font(86, True))

    # [1664..2048, 512..768] hazard_yb: Yellow/black dock safety stripes
    hz = Image.new("RGBA", (384, 256), YEL)
    dhz = ImageDraw.Draw(hz)
    for sx in range(-256, 512, 64):
        dhz.polygon([(sx, 0), (sx + 32, 0), (sx + 160, 256), (sx + 128, 256)], fill=BLK)
    atl.paste(hz, (1664, 512))

    # [1792..2048, 768..1024] park_west: Blue P with right arrow
    da.rectangle((1792, 768, 2048, 1024), fill=BLUE)
    da.rounded_rectangle((1806, 782, 2034, 1010), radius=18, fill=BLUE, outline=WHT, width=10)
    da.text((1872, 800), "P", fill=WHT, font=_font(132, True))
    da.rectangle((1848, 954, 1954, 972), fill=WHT)
    da.polygon([(1948, 936), (1992, 963), (1948, 990)], fill=WHT)

    atl.save(os.path.join(TEX_DIR, "messe_phase2_atlas.png"), optimize=True)
    print(f"[TEX-P2] Generated Phase 2 textures & atlas in {TEX_DIR}")


if __name__ == "__main__" and "--gen-tex" in sys.argv:
    generate_phase2_textures()
    sys.exit(0)


# ==============================================================================
# BLENDER PHASE 2 BUILDER ENVIRONMENT
# ==============================================================================
import bpy
from mathutils import Vector

sys.path.insert(0, BAU_SCRIPTS)
sys.path.insert(0, SCRIPT_DIR)
from build_baunatal_buildings import clear_scene, ArchBuilder, make_solid_mat
from build_kassel_messe import (
    make_pbr_mat, make_glass_mat, add_ribbon_quad_strip, add_curb_strip,
    add_w_beam_guardrail, add_white_picket_fence, add_cobra_street_lamp,
    add_deciduous_tree, add_bush_cluster, add_boulder
)


def ensure_p2_textures():
    req = [
        "messe_roof_bronzegrey.jpg",
        "messe_roof_flatgrey.jpg",
        "messe_park_path.jpg",
        "messe_park_meadow.jpg",
        "messe_bark_birch.jpg",
        "messe_phase2_atlas.png",
    ]
    if not all(os.path.exists(os.path.join(TEX_DIR, f)) for f in req):
        subprocess.run(["python3", os.path.abspath(__file__), "--gen-tex"], check=True)


# Load full 720m x 500m terrain height grid sampled from 16 DriveSim tiles (411..414 x 390..393)
with open(TERRAIN_P2_JSON, "r") as _f:
    _TGRID2 = json.load(_f)


def terrain_h2(wx, wz):
    """Exact bilinear interpolation of DriveSim TileManager::heightAt across full 720x500 m corridor."""
    fx = (wx - _TGRID2["x0"]) / _TGRID2["step"]
    fz = (wz - _TGRID2["z0"]) / _TGRID2["step"]
    i = max(0, min(_TGRID2["nx"] - 2, int(math.floor(fx))))
    j = max(0, min(_TGRID2["nz"] - 2, int(math.floor(fz))))
    tx = max(0.0, min(1.0, fx - i))
    tz = max(0.0, min(1.0, fz - j))
    H = _TGRID2["heights"]
    return (
        H[j][i] * (1.0 - tx) * (1.0 - tz)
        + H[j][i + 1] * tx * (1.0 - tz)
        + H[j + 1][i] * (1.0 - tx) * tz
        + H[j + 1][i + 1] * tx * tz
    )


def road_y2(wx, wz):
    """Smooth road surface elevation matching DriveSim +0.255 m road embankment offset."""
    return terrain_h2(wx, wz) + 0.255


class LocalFrame2:
    def __init__(self, ax, az):
        self.ax = ax
        self.az = az
        self.ay = terrain_h2(ax, az)

    def pt(self, wx, wz, wy):
        return Vector((wx - self.ax, -(wz - self.az), wy - self.ay))

    def terrain_pt(self, wx, wz, extra=0.0):
        return self.pt(wx, wz, terrain_h2(wx, wz) + extra)

    def road_pt(self, wx, wz, extra=0.0):
        return self.pt(wx, wz, road_y2(wx, wz) + extra)


def dam_wxz(u, v):
    return (DAM_X0 + u * DAM_UX + v * DAM_NX,
            DAM_Z0 + u * DAM_UZ + v * DAM_NZ)


def hall_wxz(u, v):
    return (HALL_X0 + u * HALL_UX + v * HALL_VX,
            HALL_Z0 + u * HALL_UZ + v * HALL_VZ)


def add_p2_sign(ab, center, face_dir, up_vec, w, h, key, mat_atlas, mat_back, thickness=0.025, double_sided=False):
    """Adds a crisp UV-mapped Phase 2 sign plate facing strictly along +face_dir."""
    n = face_dir.normalized()
    u = up_vec.normalized()
    r = u.cross(n).normalized() * (w * 0.5)
    uh = u * (h * 0.5)
    u0, v0, u1, v1 = P2_UVS[key]
    f0 = center - r - uh + n * (thickness * 0.5)
    f1 = center + r - uh + n * (thickness * 0.5)
    f2 = center + r + uh + n * (thickness * 0.5)
    f3 = center - r + uh + n * (thickness * 0.5)
    ab.add_quad(f0, f1, f2, f3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    b0 = center + r - uh - n * (thickness * 0.5)
    b1 = center - r - uh - n * (thickness * 0.5)
    b2 = center - r + uh - n * (thickness * 0.5)
    b3 = center + r + uh - n * (thickness * 0.5)
    if double_sided:
        ab.add_quad(b0, b1, b2, b3, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mat_atlas)
    else:
        ab.add_quad(b0, b1, b2, b3, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)
    for a0, a1, c0, c1 in [(f0, f1, b1, b0), (f1, f2, b3, b0), (f2, f3, b2, b3), (f3, f0, b1, b2)]:
        ab.add_quad(a0, c0, c1, a1, [(0, 0), (1, 0), (1, 1), (0, 1)], mat_back)


def _subdivide_polyline(wpts, max_seg=8.0):
    """Subdivides a world (wx, wz) polyline so every segment is <= max_seg m for zero terrain clipping."""
    out = [wpts[0]]
    for i in range(len(wpts) - 1):
        ax, az = wpts[i]
        bx, bz = wpts[i + 1]
        d = math.hypot(bx - ax, bz - az)
        n = max(1, int(math.ceil(d / max_seg)))
        for k in range(1, n + 1):
            f = k / float(n)
            out.append((ax + (bx - ax) * f, az + (bz - az) * f))
    return out


def add_road_polyline(ab, fr, wpts, half_w_l, half_w_r, mat_asph, mat_mark=None,
                      uv_sc=6.2, skirt=0.28, dash_center=True, edge_lines=False,
                      feather_start=False, feather_end=False, extra_y=0.0, max_seg=8.0):
    """Builds a smooth terrain-following asphalt road strip along world (wx, wz) polyline with crisp StVO markings."""
    if len(wpts) < 2:
        return
    wpts = _subdivide_polyline(wpts, max_seg=max_seg)
    pts_l, pts_r = [], []
    n_pts = len(wpts)
    for i, (wx, wz) in enumerate(wpts):
        if i == 0:
            dx, dz = wpts[1][0] - wx, wpts[1][1] - wz
        elif i == n_pts - 1:
            dx, dz = wx - wpts[i - 1][0], wz - wpts[i - 1][1]
        else:
            dx, dz = wpts[i + 1][0] - wpts[i - 1][0], wpts[i + 1][1] - wpts[i - 1][1]
        ln = math.hypot(dx, dz) + 1e-8
        tx, tz = dx / ln, dz / ln
        lx, lz = wx + tz * half_w_l, wz - tx * half_w_l
        rx, rz = wx - tz * half_w_r, wz + tx * half_w_r
        ez = extra_y + (-0.025 if ((i == 0 and feather_start) or (i == n_pts - 1 and feather_end)) else 0.0)
        pts_l.append(fr.road_pt(lx, lz, ez))
        pts_r.append(fr.road_pt(rx, rz, ez))
    add_ribbon_quad_strip(ab, pts_l, pts_r, mat_asph, uv_u_scale=uv_sc, uv_v_scale=uv_sc, skirt_drop=skirt)

    if mat_mark is not None:
        acc = 0.0
        for i in range(n_pts - 1):
            ax, az = wpts[i]
            bx, bz = wpts[i + 1]
            seg_l = math.hypot(bx - ax, bz - az)
            if seg_l < 0.1:
                continue
            tx, tz = (bx - ax) / seg_l, (bz - az) / seg_l
            # Right vector in Blender: (-tz, -tx, 0); Left vector in Blender: (+tz, +tx, 0)
            # Counter-clockwise UP normal (+Z): (p0 + right) -> (p1 + right) -> (p1 - right) -> (p0 - right)!
            n_r = Vector((-tz, -tx, 0.0)).normalized()
            if dash_center:
                s = 0.0
                while s < seg_l:
                    phase = (acc + s) % 6.0
                    if phase < 3.0:
                        s_end = min(seg_l, s + (3.0 - phase))
                        f0, f1 = s / seg_l, s_end / seg_l
                        p0 = fr.road_pt(ax + (bx - ax) * f0, az + (bz - az) * f0, extra_y + 0.015)
                        p1 = fr.road_pt(ax + (bx - ax) * f1, az + (bz - az) * f1, extra_y + 0.015)
                        ab.add_quad(p0 + n_r * 0.075, p1 + n_r * 0.075, p1 - n_r * 0.075, p0 - n_r * 0.075,
                                    [(0, 0), (1, 0), (1, 1), (0, 1)], mat_mark)
                        s = s_end + 0.05
                    else:
                        s += (6.0 - phase) + 0.05
            if edge_lines:
                for off_w in (-(half_w_l - 0.28), +(half_w_r - 0.28)):
                    p0 = fr.road_pt(ax - tz * off_w, az + tx * off_w, extra_y + 0.015)
                    p1 = fr.road_pt(bx - tz * off_w, bz + tx * off_w, extra_y + 0.015)
                    ab.add_quad(p0 + n_r * 0.06, p1 + n_r * 0.06, p1 - n_r * 0.06, p0 - n_r * 0.06,
                                [(0, 0), (1, 0), (1, 1), (0, 1)], mat_mark)
            acc += seg_l


def export_p2_glb(ab, mats, obj_name, stem, image_fmt="AUTO", jpeg_q=84):
    """Exports baseline GLB (0 Draco, 0 WebP, <= 3.5 MB) to both local exports/ and docs/game_assets/landmarks/."""
    os.makedirs(OUT_LOCAL, exist_ok=True)
    os.makedirs(OUT_GAME, exist_ok=True)
    glb_local = os.path.join(OUT_LOCAL, f"{stem}.glb")
    glb_game = os.path.join(OUT_GAME, f"{stem}.glb")
    blend_local = os.path.join(OUT_LOCAL, f"{stem}.blend")

    mesh = bpy.data.meshes.new(obj_name)
    ab.bm.to_mesh(mesh)
    ab.bm.free()

    used = sorted({p.material_index for p in mesh.polygons})
    remap = {old: new for new, old in enumerate(used)}
    for idx in used:
        mesh.materials.append(mats[idx])
    for p in mesh.polygons:
        p.material_index = remap[p.material_index]

    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    obj = bpy.data.objects.new(obj_name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=blend_local)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.gltf(
        filepath=glb_game,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format=image_fmt,
        export_image_quality=jpeg_q,
        export_draco_mesh_compression_enable=False,
        export_apply=True,
    )
    shutil.copy2(glb_game, glb_local)
    kb = os.path.getsize(glb_game) / 1024.0
    print(f"[EXPORT-P2] {stem:32s}: {tris:6d} tris | {len(used):2d} mats | {kb:7.1f} KB ({kb/1024.0:.2f} MB) -> {glb_game}")
    assert kb <= 3584.0, f"{stem}.glb exceeded 3.5 MB budget ({kb:.1f} KB)!"
    return tris, kb


# ==============================================================================
# SECTOR A: kassel_messe_halls_east.glb (Halls 3/4, 5/6, 7, 8/9, Rothenbach-Halle 10/11 + Docks + Tor B/C)
# ==============================================================================
def build_halls_east():
    """
    Exact 1:1 Eastern Messe Kassel Exhibition Campus (U in [58..292], X in [6530..6795]):
    - Hall 3/4 (weathered bronze-grey roof + 2 skylight stripes + rooftop HVAC)
    - Hall 5/6 (reddish-brown roof + 1 skylight stripe + bright silver-grey flat east bay)
    - Central inner logistics courtyard (Innenhof) + north-south Tor B/Tor F service lane
    - Hall 8/9 (tall +17.5 m reddish-brown roof with 3 N-S rows of segmented rectangular skylights)
    - Hall 7 (south twin reddish-brown roof with 2 continuous white skylight stripes)
    - Rothenbach-Halle / Hall 10/11 (tall +17.5 m reddish-brown roof with 2 rows segmented skylights
      + light-grey flat NW foyer & south gallery strips)
    - 3D truck loading docks (Laderampen) with recessed roll-up doors, concrete dock ledges, black
      rubber dock bumpers, yellow/black safety bollards & overhead dock canopies!
    - Damaschkestrasse East continuation curving around Rothenbach-Halle + Tor B, Tor C & Tor F gates,
      Stabgitterzaun fencing, cobra LED lamp masts, and deciduous verge trees!
    """
    clear_scene()
    ensure_p2_textures()
    fr = LocalFrame2(*ANCHORS_P2["kassel_messe_halls_east"])

    mats = [
        make_pbr_mat("East_Trapezblech",
                     os.path.join(TEX_DIR, "messe_hall_trapezblech.jpg"),
                     os.path.join(TEX_DIR, "messe_hall_trapezblech_nor.jpg"),
                     normal_str=0.95, rough_val=0.48, metallic=0.44, spec=0.42),            # 0: M_SIDING
        make_pbr_mat("East_RoofRed",
                     os.path.join(TEX_DIR, "messe_roof_redmetal.jpg"),
                     os.path.join(TEX_DIR, "messe_roof_redmetal_nor.jpg"),
                     normal_str=0.95, rough_val=0.48, metallic=0.30, spec=0.42),            # 1: M_ROOF_R
        make_pbr_mat("East_RoofBronze",
                     os.path.join(TEX_DIR, "messe_roof_bronzegrey.jpg"),
                     os.path.join(TEX_DIR, "messe_roof_bronzegrey_nor.jpg"),
                     normal_str=0.92, rough_val=0.54, metallic=0.32, spec=0.38),            # 2: M_ROOF_B
        make_pbr_mat("East_RoofFlatGrey",
                     os.path.join(TEX_DIR, "messe_roof_flatgrey.jpg"),
                     rough_val=0.72, spec=0.22),                                            # 3: M_ROOF_F
        make_solid_mat("East_YellowStripe", (0.90, 0.72, 0.12), roughness=0.40, spec=0.38), # 4: M_YELLOW
        make_solid_mat("East_Skylight", (0.88, 0.91, 0.94), roughness=0.26, spec=0.55),     # 5: M_SKY
        make_solid_mat("East_Concrete", (0.64, 0.65, 0.63), roughness=0.84, spec=0.18),     # 6: M_CONC
        make_solid_mat("East_DarkSteel", (0.16, 0.18, 0.21), roughness=0.44, metallic=0.48, spec=0.40), # 7: M_DARK
        make_solid_mat("East_RubberBumper", (0.08, 0.08, 0.09), roughness=0.88, spec=0.14), # 8: M_RUBBER
        make_glass_mat("East_Glass", (0.10, 0.16, 0.22), alpha=0.68, roughness=0.08, metallic=0.20), # 9: M_GLASS
        make_solid_mat("East_WhiteFence", (0.85, 0.86, 0.87), roughness=0.42, spec=0.36),   # 10: M_WHITE
        make_solid_mat("East_Galv", (0.52, 0.55, 0.57), roughness=0.42, metallic=0.62, spec=0.42), # 11: M_GALV
        make_pbr_mat("East_Asphalt",
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar_nor.jpg"),
                     normal_str=0.82, rough_val=0.84, spec=0.28),                           # 12: M_ASPH
        make_solid_mat("East_MarkWhite", (0.86, 0.85, 0.82), roughness=0.72, spec=0.22),    # 13: M_MARK
        make_pbr_mat("East_P2Atlas",
                     os.path.join(TEX_DIR, "messe_phase2_atlas.png"),
                     rough_val=0.40, spec=0.38),                                            # 14: M_ATLAS
        make_solid_mat("East_Bulb", (0.98, 0.96, 0.88), roughness=0.20, spec=0.40),         # 15: M_BULB
        make_pbr_mat("East_Bark", os.path.join(TEX_DIR, "messe_bark.jpg"), rough_val=0.92, spec=0.10), # 16: M_BARK
        make_pbr_mat("East_LeafDeep", os.path.join(TEX_DIR, "messe_leaf_deep.png"),
                     rough_val=0.74, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 17: M_LEAF1
        make_pbr_mat("East_LeafSun", os.path.join(TEX_DIR, "messe_leaf_sun.png"),
                     rough_val=0.72, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 18: M_LEAF2
    ]
    (M_SIDING, M_ROOF_R, M_ROOF_B, M_ROOF_F, M_YELLOW, M_SKY, M_CONC, M_DARK, M_RUBBER,
     M_GLASS, M_WHITE, M_GALV, M_ASPH, M_MARK, M_ATLAS, M_BULB, M_BARK, M_LEAF1, M_LEAF2) = range(len(mats))

    ab = ArchBuilder()
    rng = random.Random(3412102)

    # Hall local basis in Blender XY:
    # World U_east = (+0.9827, -0.1854) -> Blender U_H = (+0.9827, +0.1854)
    # World V_south = (+0.1854, +0.9827) -> Blender V_S = (+0.1854, -0.9827)
    U_H = Vector((HALL_UX, -HALL_UZ, 0.0)).normalized()
    V_S = Vector((HALL_VX, -HALL_VZ, 0.0)).normalized()  # Points South-SSE!
    V_N = -V_S                                           # Points North-NNW toward Damaschkestrasse!
    Z_UP = Vector((0.0, 0.0, 1.0))
    h_yaw = math.atan2(U_H.y, U_H.x)

    # Floor reference elevation across eastern campus (Y = 140.20 m)
    FLOOR_WY = 140.20
    Z_FLOOR = FLOOR_WY - fr.ay

    def hpt(u, v, dz=0.0):
        wx, wz = hall_wxz(u, v)
        return fr.pt(wx, wz, FLOOR_WY + dz)

    def add_hall_block(u0, u1, v0, v1, z_eave, z_ridge, mat_roof,
                       n_bays=1, continuous_skylights=True, seg_sky_cols=0,
                       yellow_stripe=True, ribbon_north=True, ribbon_south=False,
                       ribbon_east=False, add_hvac=False):
        """Builds a hero Messe Kassel hall block with corrugated siding, yellow trim, windows, skylights & pitched/flat roof."""
        w_tot = u1 - u0
        l_tot = v1 - v0
        uc = 0.5 * (u0 + u1)
        vc = 0.5 * (v0 + v1)

        # 1. Foundation concrete plinth (-1.40 .. +1.05 m)
        ab.add_oriented_box(hpt(uc, vc, -0.175), Vector((w_tot, l_tot, 2.45)), (0.0, 0.0, h_yaw), M_CONC)

        # 2. Corrugated silver-grey Trapezblech perimeter walls (+1.05 .. z_eave)
        #    North wall (v = v0, faces +V_N)
        ab.add_quad(hpt(u1, v0, 1.05), hpt(u0, v0, 1.05), hpt(u0, v0, z_eave), hpt(u1, v0, z_eave),
                    [(0, 0), (w_tot / 3.2, 0), (w_tot / 3.2, (z_eave - 1.05) / 3.2), (0, (z_eave - 1.05) / 3.2)], M_SIDING)
        #    South wall (v = v1, faces +V_S)
        ab.add_quad(hpt(u0, v1, 1.05), hpt(u1, v1, 1.05), hpt(u1, v1, z_eave), hpt(u0, v1, z_eave),
                    [(0, 0), (w_tot / 3.2, 0), (w_tot / 3.2, (z_eave - 1.05) / 3.2), (0, (z_eave - 1.05) / 3.2)], M_SIDING)
        #    West wall (u = u0, faces -U_H)
        ab.add_quad(hpt(u0, v0, 1.05), hpt(u0, v1, 1.05), hpt(u0, v1, z_eave), hpt(u0, v0, z_eave),
                    [(0, 0), (l_tot / 3.2, 0), (l_tot / 3.2, (z_eave - 1.05) / 3.2), (0, (z_eave - 1.05) / 3.2)], M_SIDING)
        #    East wall (u = u1, faces +U_H)
        ab.add_quad(hpt(u1, v1, 1.05), hpt(u1, v0, 1.05), hpt(u1, v0, z_eave), hpt(u1, v1, z_eave),
                    [(0, 0), (l_tot / 3.2, 0), (l_tot / 3.2, (z_eave - 1.05) / 3.2), (0, (z_eave - 1.05) / 3.2)], M_SIDING)

        # 3. Signature Messe Kassel bright YELLOW horizontal structural stripe (+3.65 .. +4.08 m)
        if yellow_stripe:
            ab.add_oriented_box(hpt(uc, v0 - 0.08, 3.86), Vector((w_tot + 0.18, 0.18, 0.42)), (0.0, 0.0, h_yaw), M_YELLOW)
            ab.add_oriented_box(hpt(uc, v1 + 0.08, 3.86), Vector((w_tot + 0.18, 0.18, 0.42)), (0.0, 0.0, h_yaw), M_YELLOW)
            ab.add_oriented_box(hpt(u0 - 0.08, vc, 3.86), Vector((0.18, l_tot + 0.18, 0.42)), (0.0, 0.0, h_yaw), M_YELLOW)
            ab.add_oriented_box(hpt(u1 + 0.08, vc, 3.86), Vector((0.18, l_tot + 0.18, 0.42)), (0.0, 0.0, h_yaw), M_YELLOW)

        # 4. Ground-floor recessed ribbon windows (matching Hall 1/2 architectural rhythm!)
        if ribbon_north:
            n_w = max(3, int(w_tot / 7.5))
            for wi in range(n_w):
                wu = u0 + 3.5 + (w_tot - 7.0) * (wi / max(1, n_w - 1))
                ab.add_oriented_box(hpt(wu, v0 - 0.06, 2.35), Vector((3.8, 0.14, 1.75)), (0.0, 0.0, h_yaw), M_DARK)
                ab.add_quad(hpt(wu + 1.75, v0 - 0.14, 1.58), hpt(wu - 1.75, v0 - 0.14, 1.58),
                            hpt(wu - 1.75, v0 - 0.14, 3.12), hpt(wu + 1.75, v0 - 0.14, 3.12),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
        if ribbon_south:
            n_w = max(3, int(w_tot / 8.0))
            for wi in range(n_w):
                wu = u0 + 3.5 + (w_tot - 7.0) * (wi / max(1, n_w - 1))
                ab.add_oriented_box(hpt(wu, v1 + 0.06, 2.35), Vector((3.8, 0.14, 1.75)), (0.0, 0.0, h_yaw), M_DARK)
                ab.add_quad(hpt(wu - 1.75, v1 + 0.14, 1.58), hpt(wu + 1.75, v1 + 0.14, 1.58),
                            hpt(wu + 1.75, v1 + 0.14, 3.12), hpt(wu - 1.75, v1 + 0.14, 3.12),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)
        if ribbon_east:
            n_w = max(4, int(l_tot / 10.5))
            for wi in range(n_w):
                wv = v0 + 5.0 + (l_tot - 10.0) * (wi / max(1, n_w - 1))
                ab.add_oriented_box(hpt(u1 + 0.06, wv, 2.35), Vector((0.14, 4.4, 1.75)), (0.0, 0.0, h_yaw), M_DARK)
                ab.add_quad(hpt(u1 + 0.14, wv + 2.05, 1.58), hpt(u1 + 0.14, wv - 2.05, 1.58),
                            hpt(u1 + 0.14, wv - 2.05, 3.12), hpt(u1 + 0.14, wv + 2.05, 3.12),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], M_GLASS)

        # 5. Roof geometry: pitched gable bay(s) OR flat parapet roof
        if z_ridge <= z_eave + 0.25:
            # Flat roof with silver parapet coping
            ab.add_quad(hpt(u0, v1, z_eave), hpt(u1, v1, z_eave), hpt(u1, v0, z_eave), hpt(u0, v0, z_eave),
                        [(0, 0), (w_tot / 6.0, 0), (w_tot / 6.0, l_tot / 6.0), (0, l_tot / 6.0)], mat_roof)
            # Crisp perimeter parapet rim (+0.45 m)
            ab.add_oriented_box(hpt(uc, v0 + 0.18, z_eave + 0.22), Vector((w_tot + 0.2, 0.36, 0.46)), (0.0, 0.0, h_yaw), M_GALV)
            ab.add_oriented_box(hpt(uc, v1 - 0.18, z_eave + 0.22), Vector((w_tot + 0.2, 0.36, 0.46)), (0.0, 0.0, h_yaw), M_GALV)
            ab.add_oriented_box(hpt(u0 + 0.18, vc, z_eave + 0.22), Vector((0.36, l_tot + 0.2, 0.46)), (0.0, 0.0, h_yaw), M_GALV)
            ab.add_oriented_box(hpt(u1 - 0.18, vc, z_eave + 0.22), Vector((0.36, l_tot + 0.2, 0.46)), (0.0, 0.0, h_yaw), M_GALV)
        else:
            bay_w = w_tot / float(n_bays)
            ov = 0.55
            for bi in range(n_bays):
                bu0 = u0 + bi * bay_w
                bu1 = bu0 + bay_w
                bm = 0.5 * (bu0 + bu1)
                # North & South triangular corrugated gables
                ab.add_poly([hpt(bu1, v0, z_eave), hpt(bu0, v0, z_eave), hpt(bm, v0, z_ridge)],
                            [(bay_w / 3.2, 0), (0, 0), (bay_w / 6.4, (z_ridge - z_eave) / 3.2)], M_SIDING)
                ab.add_poly([hpt(bu0, v1, z_eave), hpt(bu1, v1, z_eave), hpt(bm, v1, z_ridge)],
                            [(0, 0), (bay_w / 3.2, 0), (bay_w / 6.4, (z_ridge - z_eave) / 3.2)], M_SIDING)
                # West & East roof slopes
                ab.add_quad(hpt(bu0, v0 - ov, z_eave), hpt(bu0, v1 + ov, z_eave),
                            hpt(bm, v1 + ov, z_ridge), hpt(bm, v0 - ov, z_ridge),
                            [(0, 0), (l_tot / 5.5, 0), (l_tot / 5.5, bay_w / 11.0), (0, bay_w / 11.0)], mat_roof)
                ab.add_quad(hpt(bm, v0 - ov, z_ridge), hpt(bm, v1 + ov, z_ridge),
                            hpt(bu1, v1 + ov, z_eave), hpt(bu1, v0 - ov, z_eave),
                            [(0, 0), (l_tot / 5.5, 0), (l_tot / 5.5, bay_w / 11.0), (0, bay_w / 11.0)], mat_roof)
                if continuous_skylights:
                    ab.add_oriented_box(hpt(bm, vc, z_ridge + 0.24),
                                        Vector((3.2, l_tot - 5.0, 0.50)), (0.0, 0.0, h_yaw), M_SKY)
            # Segmented white skylight panels across wide pitched roofs (exact match to Hall 8/9 & Rothenbach-Halle in step_6_shot_2!)
            if seg_sky_cols > 0:
                n_rows = max(4, int(l_tot / 12.5))
                for ci in range(seg_sky_cols):
                    su = u0 + w_tot * ((ci + 0.5) / float(seg_sky_cols))
                    # Height on gable slope at su
                    dist_r = abs(su - uc) / max(1.0, w_tot * 0.5)
                    sz = z_ridge * (1.0 - dist_r) + z_eave * dist_r + 0.28
                    for ri in range(n_rows):
                        sv = v0 + 6.5 + (l_tot - 13.0) * (ri / max(1, n_rows - 1))
                        ab.add_oriented_box(hpt(su, sv, sz), Vector((2.6, 5.2, 0.36)), (0.0, 0.0, h_yaw), M_SKY)

        # Rooftop HVAC air-handling boxes & exhaust vents (visible on Hall 3/4 in step_6_shot_2!)
        if add_hvac:
            for hx, hy in [(u0 + w_tot * 0.25, v0 + l_tot * 0.35),
                           (u0 + w_tot * 0.72, v0 + l_tot * 0.62),
                           (u0 + w_tot * 0.50, v0 + l_tot * 0.22)]:
                ab.add_oriented_box(hpt(hx, hy, z_eave + 2.2), Vector((4.2, 2.8, 1.8)), (0.0, 0.0, h_yaw), M_GALV)
                ab.add_oriented_box(hpt(hx, hy + 2.0, z_eave + 2.0), Vector((1.6, 1.4, 1.2)), (0.0, 0.0, h_yaw), M_DARK)

    def add_loading_dock_row(u_start, v_wall, n_docks, pitch, face_south=True, east_wall=False):
        """
        Adds authentic German 3D industrial truck loading docks (Laderampen):
        - Raised 1.20 m concrete loading dock ledge & recessed truck well apron
        - Corrugated steel roll-up sectional doors (UV-mapped dock_door)
        - Black rubber dock seal bumpers flanking every bay
        - Yellow/black safety steel bollards & cantilevered dark-steel rain canopy!
        """
        for di in range(n_docks):
            if not east_wall:
                du = u_start + di * pitch
                sgn = 1.0 if face_south else -1.0  # +1 facing South (+V_S), -1 facing North (+V_N)
                f_dir = V_S if face_south else V_N
                # Raised concrete dock deck platform (+0.0 .. +1.22 m) + yellow/black hazard bumper strip!
                ab.add_oriented_box(hpt(du, v_wall + sgn * 0.85, 0.52),
                                    Vector((pitch - 0.15, 1.75, 1.35)), (0.0, 0.0, h_yaw), M_CONC)
                add_p2_sign(ab, hpt(du, v_wall + sgn * 1.74, 1.05), f_dir, Z_UP, pitch - 0.50, 0.24, "hazard_yb", M_ATLAS, M_CONC, 0.02)
                # Corrugated sectional dock roll-up door (3.1 m wide x 3.2 m tall above dock!)
                add_p2_sign(ab, hpt(du, v_wall + sgn * 0.12, 2.75), f_dir, Z_UP, 3.05, 3.05, "dock_door", M_ATLAS, M_DARK, 0.06)
                # Black rubber dock seal frame & twin lower truck bumpers
                for side_u in (-1.62, 1.62):
                    ab.add_oriented_box(hpt(du + side_u, v_wall + sgn * 0.24, 2.75),
                                        Vector((0.22, 0.34, 3.15)), (0.0, 0.0, h_yaw), M_RUBBER)
                    ab.add_oriented_box(hpt(du + side_u * 0.82, v_wall + sgn * 1.75, 0.95),
                                        Vector((0.26, 0.22, 0.56)), (0.0, 0.0, h_yaw), M_RUBBER)
                # Overhead rubber dock cushion header + cantilevered rain canopy
                ab.add_oriented_box(hpt(du, v_wall + sgn * 0.24, 4.35),
                                    Vector((3.45, 0.36, 0.28)), (0.0, 0.0, h_yaw), M_RUBBER)
                ab.add_oriented_box(hpt(du, v_wall + sgn * 1.45, 4.65),
                                    Vector((pitch - 0.20, 2.85, 0.14)), (0.0, 0.0, h_yaw), M_DARK)
                # Yellow/black safety steel bollards protecting dock corners
                for side_u in (-pitch * 0.45, pitch * 0.45):
                    bp = hpt(du + side_u, v_wall + sgn * 2.15, 0.0)
                    ab.add_cyl(bp - Z_UP * 0.2, bp + Z_UP * 1.15, 0.095, 0.095, 8, M_YELLOW)
                    ab.add_cyl(bp + Z_UP * 0.65, bp + Z_UP * 0.88, 0.100, 0.100, 8, M_DARK)
            else:
                # Docks along EAST wall (u_wall = u_start, advancing southward along v_wall + di*pitch)
                dv = v_wall + di * pitch
                f_dir = U_H
                ab.add_oriented_box(hpt(u_start + 0.85, dv, 0.52),
                                    Vector((1.75, pitch - 0.15, 1.35)), (0.0, 0.0, h_yaw), M_CONC)
                add_p2_sign(ab, hpt(u_start + 1.74, dv, 1.05), f_dir, Z_UP, pitch - 0.50, 0.24, "hazard_yb", M_ATLAS, M_CONC, 0.02)
                add_p2_sign(ab, hpt(u_start + 0.12, dv, 2.75), f_dir, Z_UP, 3.05, 3.05, "dock_door", M_ATLAS, M_DARK, 0.06)
                for side_v in (-1.62, 1.62):
                    ab.add_oriented_box(hpt(u_start + 0.24, dv + side_v, 2.75),
                                        Vector((0.34, 0.22, 3.15)), (0.0, 0.0, h_yaw), M_RUBBER)
                    ab.add_oriented_box(hpt(u_start + 1.75, dv + side_v * 0.82, 0.95),
                                        Vector((0.22, 0.26, 0.56)), (0.0, 0.0, h_yaw), M_RUBBER)
                ab.add_oriented_box(hpt(u_start + 1.45, dv, 4.65),
                                    Vector((2.85, pitch - 0.20, 0.14)), (0.0, 0.0, h_yaw), M_DARK)
                for side_v in (-pitch * 0.45, pitch * 0.45):
                    bp = hpt(u_start + 2.15, dv + side_v, 0.0)
                    ab.add_cyl(bp - Z_UP * 0.2, bp + Z_UP * 1.15, 0.095, 0.095, 8, M_YELLOW)
                    ab.add_cyl(bp + Z_UP * 0.65, bp + Z_UP * 0.88, 0.100, 0.100, 8, M_DARK)

    # ------------------------------------------------------------------
    # 1. ALL EASTERN EXHIBITION HALLS (EXACT OSM FOOTPRINTS & STEP_6_SHOT_2 ROOFS!)
    # ------------------------------------------------------------------
    # A. HALL 3/4 (North-Central: weathered bronze-grey twin-bay gable + 2 skylight stripes + HVAC!)
    add_hall_block(66.0, 142.0, -4.5, 47.0, z_eave=7.2, z_ridge=13.2, mat_roof=M_ROOF_B,
                   n_bays=2, continuous_skylights=True, yellow_stripe=True, ribbon_north=True, add_hvac=True)
    # West low connector strip between Hall 1/2 & Hall 3/4 north side (flat grey)
    add_hall_block(56.0, 66.0, -3.5, 36.0, z_eave=5.2, z_ridge=5.2, mat_roof=M_ROOF_F,
                   yellow_stripe=False, ribbon_north=True)
    # Signboard HALLE 3/4 on north Damaschkestrasse facade & inner courtyard!
    add_p2_sign(ab, hpt(104.0, -4.72, 6.2), V_N, Z_UP, 6.8, 2.8, "halle_34", M_ATLAS, M_SIDING, 0.06)
    add_p2_sign(ab, hpt(104.0, 47.22, 6.0), V_S, Z_UP, 6.2, 2.6, "halle_34", M_ATLAS, M_SIDING, 0.06)
    # 4 truck loading docks on Hall 3/4 south courtyard wall!
    add_loading_dock_row(84.0, 47.0, 4, 8.2, face_south=True)

    # B. HALL 5/6 (South-Central: reddish-brown gable west + bright silver-grey flat east bay!)
    add_hall_block(74.0, 124.0, 66.0, 111.5, z_eave=5.8, z_ridge=10.8, mat_roof=M_ROOF_R,
                   n_bays=1, continuous_skylights=True, yellow_stripe=True, ribbon_north=False, ribbon_south=True)
    add_hall_block(124.0, 146.0, 66.0, 111.5, z_eave=6.4, z_ridge=6.4, mat_roof=M_ROOF_F,
                   yellow_stripe=True, ribbon_north=False, ribbon_south=True)
    add_p2_sign(ab, hpt(104.0, 65.78, 5.2), V_N, Z_UP, 6.2, 2.6, "halle_56", M_ATLAS, M_SIDING, 0.06)
    add_p2_sign(ab, hpt(104.0, 111.72, 5.4), V_S, Z_UP, 6.6, 2.8, "halle_56", M_ATLAS, M_SIDING, 0.06)
    # 3 truck loading docks on Hall 5/6 north courtyard wall facing Hall 3/4!
    add_loading_dock_row(88.0, 66.0, 3, 8.5, face_south=False)

    # C. HALL 8/9 (Tall Central-East North Flagship Hall: +17.5 m reddish-brown roof + 3 cols segmented skylights!)
    add_hall_block(148.0, 206.0, -13.0, 60.0, z_eave=10.6, z_ridge=17.6, mat_roof=M_ROOF_R,
                   n_bays=1, continuous_skylights=False, seg_sky_cols=3, yellow_stripe=True, ribbon_north=False)
    add_p2_sign(ab, hpt(177.0, -13.22, 8.6), V_N, Z_UP, 7.6, 3.2, "halle_89", M_ATLAS, M_SIDING, 0.06)
    # 4 prominent north-facing truck loading docks along Hall 8/9 Damaschkestrasse logistics front!
    add_loading_dock_row(160.0, -13.0, 4, 9.5, face_south=False)

    # D. HALL 7 (South-East Twin Bay directly south of Hall 8/9: reddish-brown roof + 2 continuous skylights!)
    add_hall_block(148.0, 206.0, 60.0, 106.5, z_eave=6.6, z_ridge=11.6, mat_roof=M_ROOF_R,
                   n_bays=2, continuous_skylights=True, yellow_stripe=True, ribbon_north=False, ribbon_south=True)
    add_p2_sign(ab, hpt(177.0, 106.72, 5.8), V_S, Z_UP, 6.4, 2.7, "halle_7", M_ATLAS, M_SIDING, 0.06)

    # E. ROTHENBACH-HALLE / HALL 10/11 (Far-East Flagship Hall: +17.4 m reddish-brown roof + 2 cols segmented skylights
    #    + bright light-grey flat NW foyer wing & south gallery strip — 1:1 match to step_6_shot_2!)
    add_hall_block(214.0, 285.0, 10.0, 99.0, z_eave=10.4, z_ridge=17.4, mat_roof=M_ROOF_R,
                   n_bays=1, continuous_skylights=False, seg_sky_cols=2, yellow_stripe=True,
                   ribbon_north=True, ribbon_south=False, ribbon_east=True)
    # NW flat-roofed entrance/service wing & South flat-roofed gallery strip
    add_hall_block(212.0, 246.0, -4.0, 10.0, z_eave=5.6, z_ridge=5.6, mat_roof=M_ROOF_F,
                   yellow_stripe=True, ribbon_north=True)
    add_hall_block(216.0, 285.0, 99.0, 106.0, z_eave=5.4, z_ridge=5.4, mat_roof=M_ROOF_F,
                   yellow_stripe=False, ribbon_north=False, ribbon_south=True)
    # Signature ROTHENBACH-HALLE / HALLE 10/11 large signage on North & East facades!
    add_p2_sign(ab, hpt(250.0, 9.76, 8.8), V_N, Z_UP, 10.5, 3.4, "halle_1011", M_ATLAS, M_SIDING, 0.06)
    add_p2_sign(ab, hpt(285.26, 54.0, 8.8), U_H, Z_UP, 10.5, 3.4, "halle_1011", M_ATLAS, M_SIDING, 0.06)
    # 5 3D truck loading docks along the EAST logistics yard of Rothenbach-Halle (Tor C courtyard!)
    add_loading_dock_row(285.0, 24.0, 5, 11.0, east_wall=True)

    # ------------------------------------------------------------------
    # 2. PAVED LOGISTICS COURTYARDS, SERVICE ALLEYS & DAMASCHKESTRASSE EAST RING
    # ------------------------------------------------------------------
    # Continuous asphalt paving across Tor B/F north-south alley, central Innenhof courtyard,
    # Hall 8/9 & 10/11 north apron, east Tor C truck yard, and south service road!
    # Subdivided cleanly into ~12 m cells slightly above terrain (+0.18 m) so ZERO grass pokes through!
    def add_paved_pad(u_min, u_max, v_min, v_max, extra=0.20):
        nu = max(2, int((u_max - u_min) / 14.0))
        nv = max(2, int((v_max - v_min) / 14.0))
        us = [u_min + (u_max - u_min) * (i / float(nu)) for i in range(nu + 1)]
        vs = [v_min + (v_max - v_min) * (j / float(nv)) for j in range(nv + 1)]
        for j in range(nv):
            r_n = [fr.terrain_pt(*hall_wxz(u, vs[j]), extra) for u in us]
            r_s = [fr.terrain_pt(*hall_wxz(u, vs[j + 1]), extra) for u in us]
            add_ribbon_quad_strip(ab, r_n, r_s, M_ASPH, uv_u_scale=7.5, uv_v_scale=7.5,
                                  skirt_drop=0.35 if (j == 0 or j == nv - 1) else 0.0)

    # Central N-S courtyard between Hall 1/2 & Hall 3/4-5/6 (Tor B -> Tor F)
    add_paved_pad(54.0, 74.0, -24.0, 120.0, 0.22)
    # Central E-W inner loading courtyard (Innenhof) between Hall 3/4 & Hall 5/6
    add_paved_pad(72.0, 148.0, 46.5, 66.5, 0.22)
    # Northern logistics apron in front of Hall 3/4, Hall 8/9 & Rothenbach-Halle (south of Damaschkestrasse)
    add_paved_pad(64.0, 294.0, -26.0, 12.0, 0.22)
    # Narrow N-S service lane between Hall 7/8/9 & Rothenbach-Halle
    add_paved_pad(205.5, 214.5, -14.0, 108.0, 0.22)
    # Wide East Tor C truck maneuvering courtyard east of Rothenbach-Halle
    add_paved_pad(284.5, 312.0, -8.0, 108.0, 0.22)
    # South service apron along Hall 5/6, Hall 7 & Rothenbach-Halle down to Damaschkestrasse south
    add_paved_pad(64.0, 304.0, 105.0, 122.0, 0.22)

    # Damaschkestrasse EAST carriageway continuation (seamless flush handoff from Phase 1 at X=6535 -> East bend -> South!)
    dam_east_pts = [
        (6535.0, -4060.5), (6565.0, -4065.3), (6595.0, -4070.1), (6625.0, -4074.8),
        (6655.0, -4079.2), (6685.0, -4083.0), (6715.0, -4083.8), (6736.0, -4079.0),
        (6752.0, -4068.5), (6768.0, -4052.0), (6784.0, -4030.0), (6796.0, -4006.0),
        (6802.0, -3982.0), (6792.0, -3956.0), (6766.0, -3936.0), (6726.0, -3922.0),
        (6676.0, -3908.0), (6626.0, -3897.0), (6570.0, -3887.0), (6520.0, -3878.0),
    ]
    add_road_polyline(ab, fr, dam_east_pts, 3.65, 3.65, M_ASPH, M_MARK,
                      uv_sc=6.2, skirt=0.30, dash_center=True, edge_lines=True,
                      feather_start=True, feather_end=True)

    # ------------------------------------------------------------------
    # 3. PERIMETER WHITE STABGITTERZAUN FENCE, TOR B / TOR C / TOR F GATES, LAMPS & TREES
    # ------------------------------------------------------------------
    # North perimeter fence along Damaschkestrasse East (Tor B -> Tor C)
    f_pts = [
        fr.terrain_pt(*hall_wxz(64.0, -25.0), 0.22),
        fr.terrain_pt(*hall_wxz(142.0, -25.0), 0.22),
        fr.terrain_pt(*hall_wxz(218.0, -25.0), 0.22),
        fr.terrain_pt(*hall_wxz(288.0, -18.0), 0.22),
    ]
    add_white_picket_fence(ab, f_pts[0], f_pts[1], M_WHITE, height=1.85, picket_pitch=0.30, gate_brace=True)
    add_white_picket_fence(ab, f_pts[1], f_pts[2], M_WHITE, height=1.85, picket_pitch=0.30)
    add_white_picket_fence(ab, f_pts[2], f_pts[3], M_WHITE, height=1.85, picket_pitch=0.30, gate_brace=True)

    # Gate portal signboards: TOR B (north central), TOR C (northeast Rothenbach-Halle), TOR F (south Technikzufahrt!)
    def add_gate_sign(wx, wz, face_v, key, w=2.2, h=1.8):
        p = fr.terrain_pt(wx, wz, 0.20)
        r_v = Z_UP.cross(face_v).normalized()
        for ds in (-w * 0.42, w * 0.42):
            ab.add_cyl(p + r_v * ds - Z_UP * 0.3, p + r_v * ds + Z_UP * 3.85, 0.048, 0.042, 6, M_GALV)
        add_p2_sign(ab, p + Z_UP * 2.85, face_v, Z_UP, w, h, key, M_ATLAS, M_GALV, 0.06, double_sided=True)

    add_gate_sign(*hall_wxz(60.0, -24.0), V_N, "tor_b", 2.0, 1.65)
    add_gate_sign(*hall_wxz(264.0, -20.0), V_N, "tor_c", 2.1, 1.75)
    add_gate_sign(*hall_wxz(64.0, 118.0), V_S, "tor_f", 2.8, 1.55)

    # Tall galvanized cobra LED streetlamps along Damaschkestrasse East & loading yards
    for (lx, lz) in dam_east_pts[1::2]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz - 4.4, 0.0), Vector((0.16, -0.98, 0.0)), M_GALV, M_DARK, M_BULB, height=8.4)
    # Courtyard floodlight masts in Innenhof & East Tor C truck yard
    for cu, cv in [(106.0, 56.0), (132.0, 56.0), (298.0, 32.0), (298.0, 74.0)]:
        add_cobra_street_lamp(ab, fr.terrain_pt(*hall_wxz(cu, cv), 0.20), -U_H, M_GALV, M_DARK, M_BULB, height=9.2)

    # Verge corridors kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).

    return export_p2_glb(ab, mats, "Kassel_Messe_Halls_East", "kassel_messe_halls_east")


# ==============================================================================
# SECTOR B: kassel_messe_west_corridor.glb (Damaschkestrasse West/South, Parkplatz A South, Fulda Rail Approach)
# ==============================================================================
def build_west_corridor():
    """
    Extends Messe Kassel ~200 m West & South toward Fulda river & A49/Waldau:
    - Damaschkestrasse west bend (seamless handoff at X=6314) turning 90 deg south along Parkplatz A
      and curving east along south Messe perimeter parallel to A49 (X=6310..6525, Z=-4024..-3866)
    - Expanded Parkplatz A south bays (3 more parallel asphalt aisles, painted stalls, 3 green tree islands!)
    - Elevated west railway embankment continuing seamlessly from Phase 1 (X=6320) to East Fulda Bridge
      sandstone abutment (X=6234) + riveted olive-green steel approach span over east Fulda bank (X=6195..6234)
    - Straight N-S Fuldaaue riverside pedestrian/cycle path passing under the railway bridge approach!
    - StVO signs (A49 Kassel-Waldau, speed 50, Parkplatz P->), W-beam guardrails, cobra LED lamps,
      and lush riparian deciduous woodland!
    """
    clear_scene()
    ensure_p2_textures()
    fr = LocalFrame2(*ANCHORS_P2["kassel_messe_west_corridor"])

    mats = [
        make_pbr_mat("West_AsphaltCoarse",
                     os.path.join(TEX_DIR, "messe_asphalt_coarse.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_coarse_nor.jpg"),
                     normal_str=0.95, rough_val=0.88, spec=0.22),                           # 0: M_ASPH
        make_pbr_mat("West_ParkAsphalt",
                     os.path.join(TEX_DIR, "messe_park_asphalt.jpg"),
                     os.path.join(TEX_DIR, "messe_park_asphalt_nor.jpg"),
                     normal_str=0.78, rough_val=0.88, spec=0.20),                           # 1: M_PASP
        make_solid_mat("West_MarkWhite", (0.86, 0.85, 0.82), roughness=0.72, spec=0.22),    # 2: M_MARK
        make_solid_mat("West_Galv", (0.50, 0.53, 0.55), roughness=0.44, metallic=0.62, spec=0.42), # 3: M_GALV
        make_solid_mat("West_Dark", (0.18, 0.20, 0.23), roughness=0.46, metallic=0.45, spec=0.38), # 4: M_DARK
        make_solid_mat("West_Bulb", (0.98, 0.96, 0.88), roughness=0.20, spec=0.40),         # 5: M_BULB
        make_pbr_mat("West_Grass",
                     os.path.join(TEX_DIR, "messe_grass_verge.jpg"),
                     os.path.join(TEX_DIR, "messe_grass_verge_nor.jpg"),
                     normal_str=0.65, rough_val=0.92, spec=0.10),                           # 6: M_GRASS
        make_pbr_mat("West_Ballast",
                     os.path.join(TEX_DIR, "messe_ballast.jpg"),
                     os.path.join(TEX_DIR, "messe_ballast_nor.jpg"),
                     normal_str=1.05, rough_val=0.92, spec=0.14),                           # 7: M_BAL
        make_solid_mat("West_Sleeper", (0.20, 0.16, 0.12), roughness=0.90, spec=0.12),      # 8: M_SLEEP
        make_solid_mat("West_Rail", (0.36, 0.31, 0.28), roughness=0.42, metallic=0.72, spec=0.52), # 9: M_RAIL
        make_pbr_mat("West_OliveSteel",
                     os.path.join(TEX_DIR, "messe_viaduct_steel.jpg"),
                     os.path.join(TEX_DIR, "messe_viaduct_steel_nor.jpg"),
                     normal_str=1.05, rough_val=0.56, metallic=0.38, spec=0.40),            # 10: M_STEEL
        make_pbr_mat("West_Sandstone",
                     os.path.join(TEX_DIR, "messe_sandstone_pier.jpg"),
                     os.path.join(TEX_DIR, "messe_sandstone_pier_nor.jpg"),
                     normal_str=1.20, rough_val=0.86, spec=0.20),                           # 11: M_STONE
        make_pbr_mat("West_ParkPath",
                     os.path.join(TEX_DIR, "messe_park_path.jpg"),
                     os.path.join(TEX_DIR, "messe_park_path_nor.jpg"),
                     normal_str=0.80, rough_val=0.88, spec=0.16),                           # 12: M_PATH
        make_pbr_mat("West_P2Atlas", os.path.join(TEX_DIR, "messe_phase2_atlas.png"), rough_val=0.40, spec=0.38), # 13: M_ATLAS
        make_pbr_mat("West_Bark", os.path.join(TEX_DIR, "messe_bark.jpg"), rough_val=0.92, spec=0.10), # 14: M_BARK
        make_pbr_mat("West_LeafDeep", os.path.join(TEX_DIR, "messe_leaf_deep.png"),
                     rough_val=0.74, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 15: M_LEAF1
        make_pbr_mat("West_LeafSun", os.path.join(TEX_DIR, "messe_leaf_sun.png"),
                     rough_val=0.72, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 16: M_LEAF2
    ]
    (M_ASPH, M_PASP, M_MARK, M_GALV, M_DARK, M_BULB, M_GRASS, M_BAL, M_SLEEP,
     M_RAIL, M_STEEL, M_STONE, M_PATH, M_ATLAS, M_BARK, M_LEAF1, M_LEAF2) = range(len(mats))

    ab = ArchBuilder()
    rng = random.Random(3412103)
    Z_UP = Vector((0.0, 0.0, 1.0))

    # ------------------------------------------------------------------
    # 1. DAMASCHKESTRASSE WEST BEND + SOUTH PERIMETER ROAD (E10752 bend -> E278382..278387 -> South -> E278391!)
    #    Seamless flush handoff from Phase 1 at (6318, -4023.5) and to Sector A at (6525, -3878)!
    # ------------------------------------------------------------------
    dam_west_pts = [
        (6320.0, -4023.9), (6316.0, -4021.3), (6312.5, -4017.2), (6310.1, -4011.5),
        (6310.6, -3997.2), (6314.1, -3979.9), (6317.7, -3962.1), (6321.3, -3944.4),
        (6324.9, -3926.3), (6328.5, -3908.9), (6332.2, -3891.5), (6336.5, -3875.5),
        (6344.0, -3867.5), (6360.0, -3866.0), (6390.0, -3869.0), (6425.0, -3872.0),
        (6465.0, -3874.5), (6500.0, -3876.5), (6528.0, -3879.0),
    ]
    add_road_polyline(ab, fr, dam_west_pts, 3.60, 3.60, M_ASPH, M_MARK,
                      uv_sc=5.8, skirt=0.30, dash_center=True, edge_lines=True,
                      feather_start=True, feather_end=True)

    # W-beam steel guardrail along the outer west/south shoulder of Damaschkestrasse curve!
    gr_west_curve = [
        (6305.5, -4012.0), (6306.0, -3996.0), (6309.5, -3978.0), (6313.1, -3960.0),
        (6316.7, -3942.0), (6320.3, -3924.0), (6324.0, -3906.0), (6328.0, -3888.0),
        (6333.5, -3871.0), (6343.0, -3862.5), (6368.0, -3861.0), (6410.0, -3865.5),
        (6460.0, -3869.0), (6510.0, -3872.0),
    ]
    add_w_beam_guardrail(ab, lambda x, z: fr.road_pt(x, z, 0.0), gr_west_curve, M_GALV, face_sign=1.0)

    # Cobra LED streetlamps every ~32 m along Damaschkestrasse West & South!
    for i in range(1, len(dam_west_pts) - 1, 2):
        lx, lz = dam_west_pts[i]
        is_south = (lz > -3876.0)
        off_x, off_z = (0.0, 4.4) if is_south else (-4.4, 0.0)
        arm = Vector((0.0, 1.0, 0.0)) if is_south else Vector((1.0, 0.0, 0.0))
        add_cobra_street_lamp(ab, fr.road_pt(lx + off_x, lz + off_z, 0.0), arm, M_GALV, M_DARK, M_BULB, height=8.2)

    # StVO signs on west bend & south approach toward A49/Waldau:
    # 1. Yellow German directional sign A49 Kassel-Waldau / B83 at south bend (6332, -3894) facing North!
    p_a49 = fr.road_pt(6323.5, -3895.0, 0.0)
    for ds in (-0.65, 0.65):
        ab.add_cyl(p_a49 + Vector((ds, 0, -0.3)), p_a49 + Vector((ds, 0, 3.1)), 0.042, 0.038, 6, M_GALV)
    add_p2_sign(ab, p_a49 + Vector((0, 0, 2.35)), Vector((0.18, 0.98, 0.0)), Z_UP, 1.95, 0.95, "a49_waldau", M_ATLAS, M_GALV)
    # 2. Speed 50 & Parkplatz P-> sign at west entrance bend (6306.5, -4006)
    p_50 = fr.road_pt(6306.5, -4006.0, 0.0)
    ab.add_cyl(p_50 - Z_UP * 0.3, p_50 + Z_UP * 2.85, 0.034, 0.034, 6, M_GALV)
    add_p2_sign(ab, p_50 + Vector((0.05, 0, 2.45)), Vector((0.20, 0.98, 0.0)), Z_UP, 0.62, 0.62, "speed_50", M_ATLAS, M_GALV)
    add_p2_sign(ab, p_50 + Vector((0.05, 0, 1.75)), Vector((0.20, 0.98, 0.0)), Z_UP, 0.56, 0.56, "park_west", M_ATLAS, M_GALV)

    # ------------------------------------------------------------------
    # 2. EXPANDED PARKPLATZ "A" SOUTH BAYS (Completing all 7 parallel parking aisles, v = 70 .. 142!)
    #    Seamless flush join to Phase 1 Parkplatz A at v = 72!
    # ------------------------------------------------------------------
    us_pa = list(range(-82, -6, 8)) + [-9.5]
    for v_a, v_b in [(71.5, 81.0), (81.0, 91.0), (91.0, 102.0), (102.0, 113.0),
                     (113.0, 124.0), (124.0, 134.0), (134.0, 144.0)]:
        r_n = [fr.terrain_pt(*dam_wxz(u, v_a), 0.34) for u in us_pa]
        r_s = [fr.terrain_pt(*dam_wxz(u, v_b), 0.34) for u in us_pa]
        add_ribbon_quad_strip(ab, r_n, r_s, M_PASP, uv_u_scale=7.5, uv_v_scale=7.5,
                              skirt_drop=0.50 if v_b == 144.0 else 0.0)
    # 4 raised green grass tree-divider islands (v = 83.5, 99.5, 115.5, 131.5) + shade trees!
    for v_is in (83.5, 99.5, 115.5, 131.5):
        isl_u = list(range(-78, -10, 8)) + [-12.0]
        r_n = [fr.terrain_pt(*dam_wxz(u, v_is - 1.55), 0.48) for u in isl_u]
        r_s = [fr.terrain_pt(*dam_wxz(u, v_is + 1.55), 0.48) for u in isl_u]
        add_ribbon_quad_strip(ab, r_n, r_s, M_GRASS, uv_u_scale=5.0, uv_v_scale=5.0, skirt_drop=0.28)
        # Divider islands kept clear of legacy baked trees (DriveSim spawns real instanced PBR trees).
    # Crisp white parking bay dividers across the expanded bays
    for v_row in (75.5, 86.2, 96.8, 102.2, 112.8, 118.2, 128.8):
        for u_st in range(-76, -14, 3):
            p0 = fr.terrain_pt(*dam_wxz(u_st, v_row), 0.358)
            p1 = fr.terrain_pt(*dam_wxz(u_st, v_row + (4.2 if v_row in (86.2, 102.2, 118.2) else -4.2)), 0.358)
            d = p1 - p0
            n = Vector((-d.y, d.x, 0.0)).normalized() * 0.06
            ab.add_quad(p0 - n, p1 - n, p1 + n, p0 + n, [(0, 0), (1, 0), (1, 1), (0, 1)], M_MARK)

    # ------------------------------------------------------------------
    # 3. WEST ELEVATED RAILWAY EMBANKMENT -> FULDABRUECKE LOSSETALBAHN APPROACH (s = -220 .. -88!)
    #    Seamless flush handoff from Phase 1 viaduct at s = -88 (X = 6320) west to Fulda bridge (X = 6190)!
    # ------------------------------------------------------------------
    U_R = Vector((RAIL_UX, -RAIL_UZ, 0.0)).normalized()
    V_R = Vector((RAIL_NX, -RAIL_NZ, 0.0)).normalized()  # South-SSE
    rail_yaw = math.atan2(U_R.y, U_R.x)
    RAIL_Y_W = 144.90  # Exact rails.json.gz elevation!

    def rpt(s, t, wy):
        wx = RAIL_X0 + s * RAIL_UX + t * RAIL_NX
        wz = RAIL_Z0 + s * RAIL_UZ + t * RAIL_NZ
        return fr.pt(wx, wz, wy)

    # A. Embankment ballast & grass slopes (s = -176 [East Fulda Abutment at X=6234] .. -88 [Phase 1 join])
    ss_w = list(range(-176, -86, 8)) + [-88.0]
    for i in range(len(ss_w) - 1):
        s0, s1 = ss_w[i], ss_w[i + 1]
        zb = RAIL_Y_W - 0.16
        ab.add_quad(rpt(s0, 1.90, zb), rpt(s1, 1.90, zb), rpt(s1, -1.90, zb), rpt(s0, -1.90, zb),
                    [(s0 / 4.0, 0), (s1 / 4.0, 0), (s1 / 4.0, 1), (s0 / 4.0, 1)], M_BAL)
        for tsgn in (-1.0, 1.0):
            p0_i, p1_i = rpt(s0, tsgn * 1.90, zb), rpt(s1, tsgn * 1.90, zb)
            p0_o, p1_o = rpt(s0, tsgn * 3.20, zb - 0.55), rpt(s1, tsgn * 3.20, zb - 0.55)
            wx0 = RAIL_X0 + s0 * RAIL_UX + tsgn * 10.5 * RAIL_NX
            wz0 = RAIL_Z0 + s0 * RAIL_UZ + tsgn * 10.5 * RAIL_NZ
            wx1 = RAIL_X0 + s1 * RAIL_UX + tsgn * 10.5 * RAIL_NX
            wz1 = RAIL_Z0 + s1 * RAIL_UZ + tsgn * 10.5 * RAIL_NZ
            g0, g1 = fr.terrain_pt(wx0, wz0, -0.35), fr.terrain_pt(wx1, wz1, -0.35)
            if tsgn > 0:
                ab.add_quad(p0_o, p1_o, p1_i, p0_i, [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], M_BAL)
                ab.add_quad(g0, g1, p1_o, p0_o, [(0, 0), (2, 0), (2, 1.5), (0, 1.5)], M_GRASS)
            else:
                ab.add_quad(p0_i, p1_i, p1_o, p0_o, [(0, 0), (2, 0), (2, 0.5), (0, 0.5)], M_BAL)
                ab.add_quad(p0_o, p1_o, g1, g0, [(0, 0), (2, 0), (2, 1.5), (0, 1.5)], M_GRASS)

    # B. Rusticated Sandstone East Fulda Bridge Abutment at s = -176 (X = 6234) + Steel Approach Span (s = -216 .. -176)
    def add_uv_rbox(s0, s1, t0, t1, wy0, wy1, mat_idx, uv_sc=3.0):
        p000 = rpt(s0, t0, wy0); p100 = rpt(s1, t0, wy0)
        p110 = rpt(s1, t1, wy0); p010 = rpt(s0, t1, wy0)
        p001 = rpt(s0, t0, wy1); p101 = rpt(s1, t0, wy1)
        p111 = rpt(s1, t1, wy1); p011 = rpt(s0, t1, wy1)
        ds, dt, dz = abs(s1 - s0), abs(t1 - t0), abs(wy1 - wy0)
        ab.add_quad(p010, p110, p111, p011, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        ab.add_quad(p100, p000, p001, p101, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        ab.add_quad(p110, p100, p101, p111, [(0, 0), (dt/uv_sc, 0), (dt/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        ab.add_quad(p000, p010, p011, p001, [(0, 0), (dt/uv_sc, 0), (dt/uv_sc, dz/uv_sc), (0, dz/uv_sc)], mat_idx)
        ab.add_quad(p011, p111, p101, p001, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dt/uv_sc), (0, dt/uv_sc)], mat_idx)
        ab.add_quad(p000, p100, p110, p010, [(0, 0), (ds/uv_sc, 0), (ds/uv_sc, dt/uv_sc), (0, dt/uv_sc)], mat_idx)

    # Sandstone abutment & river-bank pier (X=6234 and X=6196)
    add_uv_rbox(-179.0, -172.0, -3.5, 3.5, 136.5, 144.0, M_STONE, 3.2)
    add_uv_rbox(-218.0, -214.0, -3.1, 3.1, 135.5, 144.0, M_STONE, 3.2)
    # Riveted olive-green steel plate-girder approach span of Fuldabruecke Lossetalbahn (s = -216 .. -176)
    for t_g in (-2.35, 2.35):
        add_uv_rbox(-216.0, -175.0, t_g - 0.25, t_g + 0.25, 143.8, 146.1, M_STEEL, 2.2)
    add_uv_rbox(-216.0, -175.0, -2.30, 2.30, 143.9, 144.65, M_STEEL, 2.2)

    # Sleepers, twin rails & DB catenary masts from s = -215 .. -88!
    s_cur = -214.0
    while s_cur <= -88.0:
        add_uv_rbox(s_cur - 0.13, s_cur + 0.13, -1.25, 1.25, RAIL_Y_W - 0.24, RAIL_Y_W - 0.12, M_SLEEP, 2.0)
        s_cur += 1.35
    for t_rl in (-0.75, 0.75):
        ab.add_cyl(rpt(-215.0, t_rl, RAIL_Y_W - 0.06), rpt(-88.0, t_rl, RAIL_Y_W - 0.06), 0.065, 0.065, 4, M_RAIL)
    for sm in (-208.0, -174.0, -142.0, -112.0):
        add_uv_rbox(sm - 0.14, sm + 0.14, -3.0, -2.7, RAIL_Y_W - 1.2, RAIL_Y_W + 6.9, M_GALV, 2.0)
        ab.add_cyl(rpt(sm, -2.75, RAIL_Y_W + 5.65), rpt(sm, 0.45, RAIL_Y_W + 5.65), 0.045, 0.045, 5, M_GALV)
        ab.add_cyl(rpt(sm, -2.75, RAIL_Y_W + 6.70), rpt(sm, 0.20, RAIL_Y_W + 5.65), 0.032, 0.032, 4, M_GALV)
    ab.add_cyl(rpt(-212.0, 0.0, RAIL_Y_W + 5.32), rpt(-82.0, 0.0, RAIL_Y_W + 5.32), 0.022, 0.022, 4, M_DARK)
    ab.add_cyl(rpt(-212.0, 0.0, RAIL_Y_W + 6.25), rpt(-82.0, 0.0, RAIL_Y_W + 6.25), 0.018, 0.018, 4, M_DARK)

    # ------------------------------------------------------------------
    # 4. STRAIGHT N-S FULDAAUE RIVERSIDE CYCLE/PEDESTRIAN PATH (X ~ 6238..6245, step_8_shot_1!)
    #    Loops under the west railway bridge approach & runs south along the Fulda embankment!
    # ------------------------------------------------------------------
    riv_path = [
        (6236.0, -4080.0), (6238.5, -4055.0), (6241.0, -4032.0), (6244.5, -4005.0),
        (6250.0, -3975.0), (6256.0, -3945.0), (6262.0, -3915.0), (6268.0, -3885.0),
    ]
    add_road_polyline(ab, fr, riv_path, 1.55, 1.55, M_PATH, None, uv_sc=4.5, skirt=0.20,
                      dash_center=False, feather_start=True, feather_end=True)

    # ------------------------------------------------------------------
    # 5. LUSH RIPARIAN FULDA WOODLAND & RAILWAY EMBANKMENT GROVES (step_6_shot_1 & step_8_shot_1!)
    # ------------------------------------------------------------------
    # Dense woodland framing west side of Damaschkestrasse & south of railway embankment (X = 6210..6300)
    west_woods = [
        (6296, -4022), (6280, -4018), (6264, -4016), (6248, -4012), (6228, -4010),
        (6295, -4002), (6278, -3996), (6262, -3992), (6298, -3982), (6280, -3976),
        (6264, -3970), (6296, -3960), (6276, -3954), (6262, -3948), (6302, -3938),
        (6282, -3930), (6268, -3922), (6306, -3916), (6286, -3908), (6272, -3900),
        (6310, -3894), (6290, -3886), (6276, -3880),
        # Trees along north side of west railway embankment
        (6298, -4064), (6280, -4061), (6262, -4058), (6244, -4055), (6222, -4052),
        # Riparian east-bank Fulda trees
        (6226, -3995), (6228, -3970), (6232, -3942), (6236, -3914), (6240, -3888),
        # South A49 buffer trees
        (6355, -3855), (6382, -3857), (6412, -3859), (6445, -3861), (6480, -3863), (6512, -3865),
    ]
    # West woods kept clear of legacy baked trees/card bushes (DriveSim spawns real instanced PBR trees).

    return export_p2_glb(ab, mats, "Kassel_Messe_West_Corridor", "kassel_messe_west_corridor")


# ==============================================================================
# SECTOR C: kassel_messe_north_fuldaaue.glb (Fuldaaue Park, Damaschkestrasse North, Buga-See Lots, Paths & Groves)
# ==============================================================================
def build_north_fuldaaue():
    """
    Authentic North Fuldaaue Park & Damaschkestrasse North beyond the Railway Viaduct (step_6 & step_8!):
    - Damaschkestrasse North continuation (seamless handoff at Fuldaaue junction Z=-4086 -> Z=-4232)
    - Fuldaaue Eastbound park road (seamless handoff at X=6450 -> X=6685)
    - Iconic Curved Terraced Buga-See Parking Lot (west of Damaschkestrasse, 5 curved concentric aisles!)
    - Parkplatz "P" North Visitor Lot (east of Damaschkestrasse, twin N-S bays) + Parkplatz "2" Messe Kassel
    - Light-grey crushed-stone park pedestrian & cycle paths, sunlit open park meadows, wooden trail benches,
      wooden park bollards, directional Fuldaaue / Buga-See / Messe Kassel & Bus (H) signage,
      and varied multi-species European oak, linden, maple, and silver birch tree groves!
    """
    clear_scene()
    ensure_p2_textures()
    fr = LocalFrame2(*ANCHORS_P2["kassel_messe_north_fuldaaue"])

    mats = [
        make_pbr_mat("North_Asphalt",
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar.jpg"),
                     os.path.join(TEX_DIR, "messe_asphalt_smooth_tar_nor.jpg"),
                     normal_str=0.80, rough_val=0.85, spec=0.26),                           # 0: M_ASPH
        make_pbr_mat("North_ParkAsphalt",
                     os.path.join(TEX_DIR, "messe_park_asphalt.jpg"),
                     os.path.join(TEX_DIR, "messe_park_asphalt_nor.jpg"),
                     normal_str=0.76, rough_val=0.88, spec=0.20),                           # 1: M_PASP
        make_solid_mat("North_MarkWhite", (0.86, 0.85, 0.82), roughness=0.72, spec=0.22),   # 2: M_MARK
        make_pbr_mat("North_ParkPath",
                     os.path.join(TEX_DIR, "messe_park_path.jpg"),
                     os.path.join(TEX_DIR, "messe_park_path_nor.jpg"),
                     normal_str=0.82, rough_val=0.88, spec=0.16),                           # 3: M_PATH
        make_pbr_mat("North_Meadow",
                     os.path.join(TEX_DIR, "messe_park_meadow.jpg"),
                     rough_val=0.92, spec=0.10),                                            # 4: M_MEADOW
        make_pbr_mat("North_Grass",
                     os.path.join(TEX_DIR, "messe_grass_verge.jpg"),
                     os.path.join(TEX_DIR, "messe_grass_verge_nor.jpg"),
                     normal_str=0.62, rough_val=0.92, spec=0.10),                           # 5: M_GRASS
        make_solid_mat("North_WoodTimber", (0.34, 0.24, 0.16), roughness=0.88, spec=0.14),  # 6: M_WOOD
        make_solid_mat("North_Galv", (0.50, 0.53, 0.55), roughness=0.44, metallic=0.62, spec=0.42), # 7: M_GALV
        make_solid_mat("North_Dark", (0.18, 0.20, 0.23), roughness=0.48, metallic=0.45, spec=0.38), # 8: M_DARK
        make_solid_mat("North_Bulb", (0.98, 0.96, 0.88), roughness=0.20, spec=0.40),        # 9: M_BULB
        make_pbr_mat("North_P2Atlas", os.path.join(TEX_DIR, "messe_phase2_atlas.png"), rough_val=0.40, spec=0.38), # 10: M_ATLAS
        make_pbr_mat("North_BarkDark", os.path.join(TEX_DIR, "messe_bark.jpg"), rough_val=0.92, spec=0.10),        # 11: M_BARK
        make_pbr_mat("North_BarkBirch", os.path.join(TEX_DIR, "messe_bark_birch.jpg"), rough_val=0.86, spec=0.14), # 12: M_BIRCH
        make_pbr_mat("North_LeafDeep", os.path.join(TEX_DIR, "messe_leaf_deep.png"),
                     rough_val=0.74, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 13: M_LEAF1
        make_pbr_mat("North_LeafSun", os.path.join(TEX_DIR, "messe_leaf_sun.png"),
                     rough_val=0.72, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 14: M_LEAF2
        make_pbr_mat("North_LeafGold", os.path.join(TEX_DIR, "messe_leaf_gold.png"),
                     rough_val=0.76, spec=0.14, alpha_clip=True, cutoff=0.42, double_sided=True), # 15: M_LEAF3
        make_pbr_mat("North_Ballast",
                     os.path.join(TEX_DIR, "messe_ballast.jpg"),
                     os.path.join(TEX_DIR, "messe_ballast_nor.jpg"),
                     normal_str=1.05, rough_val=0.92, spec=0.14),                           # 16: M_BAL
        make_solid_mat("North_Sleeper", (0.20, 0.16, 0.12), roughness=0.90, spec=0.12),     # 17: M_SLEEP
        make_solid_mat("North_Rail", (0.36, 0.31, 0.28), roughness=0.42, metallic=0.72, spec=0.52), # 18: M_RAIL
    ]
    (M_ASPH, M_PASP, M_MARK, M_PATH, M_MEADOW, M_GRASS, M_WOOD, M_GALV, M_DARK,
     M_BULB, M_ATLAS, M_BARK, M_BIRCH, M_LEAF1, M_LEAF2, M_LEAF3, M_BAL, M_SLEEP, M_RAIL) = range(len(mats))

    ab = ArchBuilder()
    rng = random.Random(3412104)
    Z_UP = Vector((0.0, 0.0, 1.0))

    # ------------------------------------------------------------------
    # 1. DAMASCHKESTRASSE NORTH + FULDAAUE PARK ROAD (Exact w/51_48 nodes!)
    # ------------------------------------------------------------------
    # Damaschkestrasse north (seamless flush handoff from Phase 1 Fuldaaue T-junction at Z=-4088.5 -> Z=-4244)
    dam_north_pts = [
        (6395.6, -4088.5), (6393.5, -4101.0), (6390.6, -4118.0), (6388.0, -4134.0),
        (6384.6, -4155.0), (6381.0, -4176.0), (6377.6, -4196.0), (6374.8, -4212.9),
        (6368.5, -4228.0), (6358.0, -4244.0),
    ]
    add_road_polyline(ab, fr, dam_north_pts, 3.85, 3.85, M_ASPH, M_MARK,
                      uv_sc=6.0, skirt=0.28, dash_center=True, edge_lines=True,
                      feather_start=False, feather_end=True, extra_y=0.015)

    # Fuldaaue eastbound park road (seamless handoff from Phase 1 at X=6450 -> X=6685)
    fulda_east_pts = [
        (6449.0, -4093.1), (6481.4, -4097.9), (6508.6, -4101.6), (6540.0, -4106.2),
        (6575.0, -4111.5), (6610.0, -4116.7), (6645.0, -4121.9), (6685.0, -4127.6),
    ]
    add_road_polyline(ab, fr, fulda_east_pts, 3.10, 3.10, M_ASPH, M_MARK,
                      uv_sc=6.0, skirt=0.28, dash_center=False, edge_lines=True,
                      feather_start=False, feather_end=True, extra_y=0.008)

    # ------------------------------------------------------------------
    # 2. ICONIC CURVED TERRACED BUGA-SEE PARKING LOT WEST OF DAMASCHKESTRASSE (step_8_shot_1!)
    #    5 gracefully curving concentric asphalt aisles (X=6255..6374, Z=-4225..-4092)
    # ------------------------------------------------------------------
    # Perimeter loop road along south & west edge of curved lot
    curved_loop = [
        (6386.0, -4110.0), (6365.0, -4108.0), (6340.0, -4094.0), (6312.0, -4092.0),
        (6282.0, -4098.0), (6262.0, -4114.0), (6255.8, -4136.8), (6256.6, -4154.9),
        (6260.0, -4178.0), (6266.0, -4202.0), (6274.0, -4226.0), (6302.0, -4236.0),
        (6334.0, -4234.0), (6355.0, -4216.0), (6366.0, -4186.0), (6370.0, -4148.0),
        (6368.0, -4116.0),
    ]
    add_road_polyline(ab, fr, curved_loop, 2.85, 2.85, M_PASP, None, uv_sc=6.5, skirt=0.24, dash_center=False)
    # 5 interior curving parking rows sweeping WNW -> ESE across the terraced lot
    for row_i, z_base in enumerate((-4114.0, -4134.0, -4154.0, -4174.0, -4196.0)):
        row_pts = []
        for k in range(7):
            f = k / 6.0
            rx = 6260.0 + f * (102.0 - row_i * 4.5)
            # Gentle S-curve bow matching step_8_shot_1!
            rz = z_base - 9.5 * math.sin(math.pi * f) + f * 6.0
            row_pts.append((rx, rz))
        add_road_polyline(ab, fr, row_pts, 4.4, 4.4, M_PASP, None, uv_sc=7.0, skirt=0.22, dash_center=False)
        # Lawn strips between curved aisles kept clear of legacy baked trees (DriveSim spawns PBR trees).

    # ------------------------------------------------------------------
    # 3. PARKPLATZ "P" (NORTH CENTRAL, X=6420..6480, Z=-4202..-4106) & PARKPLATZ "2" (X=6525..6615)
    # ------------------------------------------------------------------
    # Parkplatz P twin N-S rectangular parking aisles (step_8_shot_1 right side!)
    for px0, px1 in [(6420.0, 6448.0), (6452.0, 6480.0)]:
        zs_p = list(range(-4202, -4104, 14)) + [-4106.0]
        r_w = [fr.terrain_pt(px0, z, 0.24) for z in zs_p]
        r_e = [fr.terrain_pt(px1, z, 0.24) for z in zs_p]
        # Traveling South (+Z in world = -Y in Blender): Left=East (r_e), Right=West (r_w)!
        add_ribbon_quad_strip(ab, r_e, r_w, M_PASP, uv_u_scale=7.0, uv_v_scale=7.0, skirt_drop=0.35)
    # Center green divider island of Parkplatz P kept clear of legacy baked trees.
    # Access apron connecting Parkplatz P to Fuldaaue road at (6480, -4098)
    add_road_polyline(ab, fr, [(6481.4, -4097.9), (6479.0, -4116.0), (6450.0, -4114.0), (6426.0, -4112.0)],
                      3.2, 3.2, M_ASPH, None, uv_sc=6.5, skirt=0.25, dash_center=False)

    # Parkplatz 2 Messe Kassel raised bays (X=6525..6610, Z=-4156..-4122, dense 6 m contour-hugging!)
    add_road_polyline(ab, fr, [(6508.6, -4101.6), (6538.9, -4123.6), (6576.8, -4129.6), (6607.6, -4135.2), (6633.9, -4120.2)],
                      3.2, 3.2, M_PASP, None, uv_sc=6.5, skirt=0.45, dash_center=False, extra_y=0.14, max_seg=6.0)
    for px_c in (6540.0, 6562.0, 6584.0):
        add_road_polyline(ab, fr, [(px_c, -4127.0), (px_c - 4.0, -4154.0)], 5.8, 5.8, M_PASP, None,
                          uv_sc=7.0, skirt=0.45, dash_center=False, extra_y=0.14, max_seg=6.0)

    # ------------------------------------------------------------------
    # 4. FULDAAUE PARK PEDESTRIAN/CYCLE PATHS, SUNLIT MEADOWS, TRAIL BENCHES, BOLLARDS & SIGNAGE!
    # ------------------------------------------------------------------
    # Light-grey crushed-stone park paths (subdivided every 6 m, +0.16 m over road_y so ZERO grass pokes through!)
    p_rail_n = [
        (6236.0, -4064.0), (6252.0, -4076.0), (6280.0, -4080.0), (6320.0, -4082.0),
        (6360.0, -4083.0), (6393.0, -4085.0),
    ]
    add_road_polyline(ab, fr, p_rail_n, 1.55, 1.55, M_PATH, None, uv_sc=4.5, skirt=0.28,
                      dash_center=False, feather_start=True, feather_end=True, extra_y=0.08, max_seg=6.0)
    p_riv_n = [
        (6236.0, -4080.0), (6233.0, -4115.0), (6230.0, -4155.0), (6228.0, -4195.0), (6225.0, -4235.0),
    ]
    add_road_polyline(ab, fr, p_riv_n, 1.55, 1.55, M_PATH, None, uv_sc=4.5, skirt=0.28,
                      dash_center=False, feather_start=True, feather_end=True, extra_y=0.08, max_seg=6.0)
    p_buga_e = [
        (6382.0, -4175.0), (6398.0, -4192.0), (6420.0, -4212.0), (6460.0, -4218.0),
        (6505.0, -4202.0), (6545.0, -4182.0), (6590.0, -4174.0), (6635.0, -4165.0),
    ]
    add_road_polyline(ab, fr, p_buga_e, 1.75, 1.75, M_PATH, None, uv_sc=4.8, skirt=0.32,
                      dash_center=False, feather_start=True, feather_end=True, extra_y=0.14, max_seg=6.0)

    # Continuous East Railway Embankment Extension (s = +112 .. +345, X=6520..6750, connecting seamlessly to Phase 1 viaduct!)
    def rpt_e(s, t, wy):
        wx = RAIL_X0 + s * RAIL_UX + t * RAIL_NX
        wz = RAIL_Z0 + s * RAIL_UZ + t * RAIL_NZ
        return fr.pt(wx, wz, wy)

    def rail_y_e(s):
        return max(142.30, 144.84 - 0.0085 * (s - 35.0))

    ss_e = list(range(112, 348, 12)) + [348.0]
    for i in range(len(ss_e) - 1):
        s0, s1 = ss_e[i], ss_e[i + 1]
        z0, z1 = rail_y_e(s0) - 0.16, rail_y_e(s1) - 0.16
        ab.add_quad(rpt_e(s0, 2.0, z0), rpt_e(s1, 2.0, z1), rpt_e(s1, -2.0, z1), rpt_e(s0, -2.0, z0),
                    [(0, 0), (3, 0), (3, 1), (0, 1)], M_BAL)
        for tsgn in (-1.0, 1.0):
            p0_i, p1_i = rpt_e(s0, tsgn * 2.0, z0), rpt_e(s1, tsgn * 2.0, z1)
            wx0 = RAIL_X0 + s0 * RAIL_UX + tsgn * 8.5 * RAIL_NX
            wz0 = RAIL_Z0 + s0 * RAIL_UZ + tsgn * 8.5 * RAIL_NZ
            wx1 = RAIL_X0 + s1 * RAIL_UX + tsgn * 8.5 * RAIL_NX
            wz1 = RAIL_Z0 + s1 * RAIL_UZ + tsgn * 8.5 * RAIL_NZ
            g0, g1 = fr.terrain_pt(wx0, wz0, -0.30), fr.terrain_pt(wx1, wz1, -0.30)
            if tsgn > 0:
                ab.add_quad(g0, g1, p1_i, p0_i, [(0, 0), (2, 0), (2, 1), (0, 1)], M_GRASS)
            else:
                ab.add_quad(p0_i, p1_i, g1, g0, [(0, 0), (2, 0), (2, 1), (0, 1)], M_GRASS)
    # Cross-sleepers every 2.4 m matching west & viaduct track bed!
    rail_yaw_e = math.atan2(-RAIL_UZ, RAIL_UX)
    s_sl = 113.0
    while s_sl <= 346.0:
        zsl = rail_y_e(s_sl) - 0.10
        ab.add_oriented_box(rpt_e(s_sl, 0.0, zsl), Vector((0.26, 2.55, 0.13)), (0.0, 0.0, rail_yaw_e), M_SLEEP)
        s_sl += 2.4
    for t_rl in (-0.75, 0.75):
        ab.add_cyl(rpt_e(112.0, t_rl, rail_y_e(112.0) + 0.02), rpt_e(348.0, t_rl, rail_y_e(348.0) + 0.02), 0.065, 0.065, 4, M_RAIL)
    for sm in (128.0, 168.0, 208.0, 248.0, 288.0, 328.0):
        zm = rail_y_e(sm)
        ab.add_cyl(rpt_e(sm, -2.8, zm - 1.2), rpt_e(sm, -2.8, zm + 6.8), 0.12, 0.10, 6, M_GALV)
        ab.add_cyl(rpt_e(sm, -2.8, zm + 5.6), rpt_e(sm, 0.4, zm + 5.6), 0.045, 0.045, 5, M_GALV)
    ab.add_cyl(rpt_e(90.0, 0.0, rail_y_e(90.0) + 5.32), rpt_e(340.0, 0.0, rail_y_e(340.0) + 5.32), 0.022, 0.022, 4, M_DARK)

    # Open sunlit Fuldaaue park meadow patches flanking the paths (subtle elevation +0.08 m)
    for (mx0, mx1, mz0, mz1) in [(6232, 6256, -4225, -4084), (6490, 6535, -4215, -4112)]:
        zs_m = [mz0 + (mz1 - mz0) * (k / 6.0) for k in range(7)]
        r_w = [fr.terrain_pt(mx0, z, 0.08) for z in zs_m]
        r_e = [fr.terrain_pt(mx1, z, 0.08) for z in zs_m]
        add_ribbon_quad_strip(ab, r_e, r_w, M_MEADOW, uv_u_scale=10.0, uv_v_scale=10.0, skirt_drop=0.18)

    # Wooden park trail benches along Fuldaaue paths & Buga-See promenade!
    def add_park_bench(wx, wz, yaw_rad):
        p = fr.terrain_pt(wx, wz, 0.08)
        ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
        # Twin dark cast-iron side leg frames + warm timber seat & backrest slats
        for sx in (-0.70, 0.70):
            lp = p + Vector((sx * ca, sx * sa, 0.22))
            ab.add_oriented_box(lp, Vector((0.08, 0.48, 0.46)), (0.0, 0.0, yaw_rad), M_DARK)
            ab.add_oriented_box(lp + Vector((-0.20 * sa, 0.20 * ca, 0.34)), Vector((0.07, 0.08, 0.56)), (0.0, 0.0, yaw_rad), M_DARK)
        ab.add_oriented_box(p + Vector((0, 0, 0.46)), Vector((1.72, 0.44, 0.06)), (0.0, 0.0, yaw_rad), M_WOOD)
        ab.add_oriented_box(p + Vector((-0.20 * sa, 0.20 * ca, 0.76)), Vector((1.72, 0.06, 0.32)), (0.0, 0.0, yaw_rad), M_WOOD)

    for bx, bz, byaw in [
        (6386.0, -4106.0, 0.15), (6362.0, -4086.0, 0.05), (6295.0, -4083.0, 0.0),
        (6239.0, -4135.0, 1.55), (6428.0, -4214.0, -0.15), (6512.0, -4198.0, 0.45),
        (6495.0, -4104.0, -0.15), (6560.0, -4114.0, -0.15),
    ]:
        add_park_bench(bx, bz, byaw)

    # Wooden rustic park bollards (Holzpoller, ~0.88 m tall with reflective white band) lining Fuldaaue verges!
    for u_b in range(0, 11):
        f = u_b / 10.0
        wx = 6406.0 + f * 245.0
        wz = -4082.0 - f * 37.5
        bp = fr.terrain_pt(wx, wz, 0.05)
        ab.add_cyl(bp - Z_UP * 0.25, bp + Z_UP * 0.88, 0.085, 0.080, 8, M_WOOD)
        ab.add_cyl(bp + Z_UP * 0.68, bp + Z_UP * 0.76, 0.084, 0.084, 8, M_MARK)
    for z_b in range(-4205, -4095, 16):
        wx = 6401.0 + (z_b + 4095) * 0.165
        bp = fr.terrain_pt(wx, z_b, 0.05)
        ab.add_cyl(bp - Z_UP * 0.25, bp + Z_UP * 0.88, 0.085, 0.080, 8, M_WOOD)
        ab.add_cyl(bp + Z_UP * 0.68, bp + Z_UP * 0.76, 0.084, 0.084, 8, M_MARK)

    # Directional Fuldaaue / Buga-See / Messe Kassel signage + Bus (H) stop sign + cobra LED lamps!
    # 1. Prominent Fuldaaue/Buga-See welcome & trail board at Fuldaaue junction (posts cleanly framing outer edges!)
    p_fd = fr.road_pt(6404.5, -4092.5, 0.0)
    for ds in (-0.93, 0.93):
        ab.add_cyl(p_fd + Vector((ds, 0, -0.3)), p_fd + Vector((ds, 0, 2.75)), 0.055, 0.052, 8, M_WOOD)
    add_p2_sign(ab, p_fd + Vector((0, 0, 2.10)), Vector((0.0, -1.0, 0.0)), Z_UP, 1.75, 0.85, "fuldaaue_dir", M_ATLAS, M_WOOD, 0.04, double_sided=True)

    # 2. Buga-See / Parkplatz 2 directional board along Damaschkestrasse North (6394.5, -4138)
    p_bg = fr.road_pt(6394.5, -4138.0, 0.0)
    for ds in (-0.82, 0.82):
        ab.add_cyl(p_bg + Vector((ds, 0, -0.3)), p_bg + Vector((ds, 0, 2.75)), 0.045, 0.042, 6, M_GALV)
    add_p2_sign(ab, p_bg + Vector((0, 0, 2.15)), Vector((-0.16, -0.98, 0.0)), Z_UP, 1.55, 0.80, "bugasee_dir", M_ATLAS, M_GALV, 0.03, double_sided=True)

    # 3. Parkplatz 2 blue sign at east entrance (6514, -4106)
    p_p2 = fr.road_pt(6514.0, -4106.5, 0.0)
    ab.add_cyl(p_p2 - Z_UP * 0.3, p_p2 + Z_UP * 2.85, 0.040, 0.038, 6, M_GALV)
    add_p2_sign(ab, p_p2 + Vector((0, 0, 2.25)), Vector((-0.85, -0.52, 0.0)), Z_UP, 1.35, 0.78, "park_p2", M_ATLAS, M_GALV, 0.03, double_sided=True)

    # 4. German yellow/green Bus Stop (H) sign along Damaschkestrasse North near Wasserspielplatz (6383, -4182)
    p_bh = fr.road_pt(6386.5, -4182.0, 0.0)
    ab.add_cyl(p_bh - Z_UP * 0.3, p_bh + Z_UP * 3.15, 0.036, 0.036, 8, M_GALV)
    add_p2_sign(ab, p_bh + Vector((0, 0, 2.72)), Vector((-0.15, -0.98, 0.0)), Z_UP, 0.56, 0.56, "bus_h", M_ATLAS, M_GALV, 0.03, double_sided=True)

    # Cobra LED streetlamps along Damaschkestrasse North & Fuldaaue road
    for (lx, lz) in [(6386.5, -4115.0), (6381.0, -4150.0), (6375.5, -4185.0), (6368.0, -4218.0)]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.0), Vector((0.98, 0.16, 0.0)), M_GALV, M_DARK, M_BULB, height=8.0)
    for (lx, lz) in [(6468.0, -4092.5), (6518.0, -4099.5), (6568.0, -4107.0), (6622.0, -4115.0)]:
        add_cobra_street_lamp(ab, fr.road_pt(lx, lz, 0.0), Vector((0.15, -0.98, 0.0)), M_GALV, M_DARK, M_BULB, height=7.8)

    # ------------------------------------------------------------------
    # 5. MULTI-SPECIES EUROPEAN DECIDUOUS PARK GROVES (Oaks, Lindens, Maples & Silver Birches!)
    # ------------------------------------------------------------------
    park_groves = [
        # West park buffer & riverside meadow edge (X=6220..6258)
        (6218, -4100, "oak"), (6218, -4130, "birch"), (6216, -4165, "linden"), (6215, -4200, "oak"),
        (6248, -4096, "birch"), (6246, -4170, "linden"), (6252, -4215, "oak"),
        # Avenue lining Damaschkestrasse North (both sides!)
        (6404, -4112, "linden"), (6402, -4136, "oak"), (6399, -4160, "birch"), (6396, -4184, "linden"),
        (6392, -4208, "oak"),    (6382, -4228, "birch"),
        (6376, -4126, "oak"),    (6372, -4156, "linden"), (6366, -4188, "birch"),
        # Parkplatz P east woodland & Grillplatz 01 park meadow groves (X=6488..6645)
        (6492, -4126, "oak"),    (6494, -4156, "birch"), (6490, -4188, "linden"), (6486, -4215, "oak"),
        (6516, -4150, "birch"),  (6522, -4182, "oak"),   (6535, -4206, "linden"), (6558, -4194, "oak"),
        (6585, -4186, "birch"),  (6615, -4176, "linden"),(6642, -4162, "oak"),
        # North Fuldaaue treeline directly north of railway embankment (X=6440..6660)
        (6460, -4084, "linden"), (6495, -4090, "oak"),   (6532, -4095, "linden"), (6570, -4101, "oak"),
        (6608, -4107, "birch"),  (6648, -4112, "oak"),
    ]
    # Fuldaaue groves & meadow verges kept clear of legacy baked trees/card bushes (DriveSim spawns PBR trees).

    return export_p2_glb(ab, mats, "Kassel_Messe_North_Fuldaaue", "kassel_messe_north_fuldaaue")


# ==============================================================================
# MAIN BUILD ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    ensure_p2_textures()
    builders = [
        ("kassel_messe_halls_east",     build_halls_east),
        ("kassel_messe_west_corridor",  build_west_corridor),
        ("kassel_messe_north_fuldaaue", build_north_fuldaaue),
    ]
    only_arg = None
    for a in sys.argv:
        if a.startswith("--only="):
            only_arg = a.split("=", 1)[1].split(",")

    print("\n=== BUILDING MESSE KASSEL PHASE 2 (3 MODULAR HERO SECTORS) ===")
    tot_tris = 0
    for stem, fn in builders:
        if only_arg and stem not in only_arg:
            continue
        tris, kb = fn()
        tot_tris += tris
    print(f"=== PHASE 2 COMPLETE: {tot_tris} total triangles exported to {OUT_GAME} ===\n")
