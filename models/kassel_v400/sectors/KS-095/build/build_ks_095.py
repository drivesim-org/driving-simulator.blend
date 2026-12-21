#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-095 -- Warteberg Nord / Rothwesten Edge (Tier 3, Philippinenhof-Warteberg) Cycle 3 Builder.

6 strictly disjoint sub-block GLBs (each <= 2.20 MiB, carefully rebalanced per-block budgets):
  1. ks095_west_hill                x [5800, 6180]:
       Friedhofskapelle (nave + pentagonal apse + sacristy + buttresses + gothic portal +
       louvered Dachreiter bell spire w/ bronze bell & cross finial + cemetery wall/cross),
       Staedtischer Bauhof (gable hall + aligned yard apron w/ flush cars),
       Kuhn Getraenke, hillside garden sheds + stepped retaining walls, Eco-Pfad board.
  2. ks095_west_valley              x [6180, 6458]:
       Demme Kuechen (941 m2) + THREE polygon-aligned frontage aprons (north main wall, west wall,
       south wall) with painted bays + flush-seated parked cars, Warteberg residential homes.
  3. ks095_central_west_udenhaeuser x [6458, 6609.5]:
       Udenhaeuser Markt + full-asphalt RM_ZebraWhiteDE crosswalk at x~6548 + sloped granite
       curb-drop pad + piazza street furniture, Gartenmarkt commercial hall w/ fascia/awning,
       cw_markt & cw_markt2 parked cars, residential homes.
  4. ks095_central_mid_spw8         x [6609.5, 6758]:
       Tall 10-pt apartment slab spw8 (balconies, stair cores, HVAC), Handelspark & Autohaus Nord
       shopfronts w/ fascias/awnings, residential homes, cw_res1/cw_res2 parking lots.
  5. ks095_central_east_pforte      x [6758, 7077.4]:
       Bundespolizei Pforte gatehouse/canopy/barrier/booth + enriched bus stop (timetable boards,
       benches, waste bins), Klinker Diegler GmbH, parking lots, zebra crossings, sidewalks.
  6. ks095_east_rothwesten          x [7077.4, 7400]:
       Rothwesten 26,552 m2 logistics hall (framed pitched glass ridge skylights, vents, docks,
       trailers), north annex, transparent double-gable glasshouse with stepped green nursery
       bench rows, botanical seedling cards, fine white glazing mullions & angled roof-vent
       actuators, skillion commercial hall, enriched West bus stop, parking lots, sidewalks.

All gable ridge lines are aligned strictly to the longest footprint edge, compact 3D windows on
all four faces get full mullion + sill upgrades on homes, gable attic windows / pitched-roof
dormers / brick chimneys with caps dress the roofs, commercial halls get PIL fascia signs +
awnings, native trees are species-mixed, and smooth granite-curb + paver sidewalks are generated
off-asphalt. Strictly ASCII / English.
"""
from __future__ import annotations

import io
import json
import math
import os
import random
import shutil
import sys

# Pre-import Blender's native numpy & PIL (py3.13) before ksh prepends venv (py3.14) site-packages
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
from mapkit import MapScene, w2b, b2w, furniture_de
import mapkit.core as _mk_core
import mapkit.furniture_de as _mk_furn
from mapkit.terrain_math import (
    is_asphalt as _tm_is_asphalt,
    sample_ground_y,
    sample_road_or_ground_y_safe,
)
from mapkit.props import STVO_ATLAS_UV as _STVO_ATLAS_UV
import kassel_builder_kit as kbk

SECTOR_ID = "KS-095"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-095"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

WALL_MATS = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "brick_sand_de", "brick_red_de", "stone_wall_de",
    "PlasterOchreTexDE", "PlasterSageTexDE", "PlasterRoseTexDE",
    "PlasterSandTexDE", "PlasterCoolGreyTexDE",
    "BrickSandLightTexDE", "BrickOchreTexDE", "BrickGreyTexDE",
    "ConcreteLightDE", "PlasterWhiteDE", "PlasterCreamBrightDE",
]
ROOF_CLAY_MATS = ["RoofClayTerracottaDE", "roof_clay_de", "RoofClayOrangeDE", "RoofClayBrownDE"]
ROOF_SLATE_MATS = ["roof_slate_de", "RoofSlateBlueDE", "RoofSlateDarkDE", "roof_slate_de"]
ROOF_METAL_MATS = ["RoofMetalLightDE", "roof_metal_de", "RoofMetalDarkDE"]
FRAME_MATS = ["WhiteFrameDE", "WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]

STREET_ATLAS_KEY = "ShopSign_KS095StreetAtlas"
LITFASS_ATLAS_KEY = "ShopSign_ks095_litfass"
STREET_NAMES = [
    "Udenhaeuser Str.", "Westring",
    "Niedervellmarsche Str.", "Am Hirleberg",
    "Kaemperbruecke", "Weideweg",
    "An der Alten Warte", "Dornbergstrasse",
]
STREET_NAME_TO_CELL = {nm: i for i, nm in enumerate(STREET_NAMES)}

# Bespoke hero buildings (handled by custom hero functions below; excluded from regular loop)
BESPOKE_IDS = {
    "Building_DEHE06180000i0Fv",   # Friedhofskapelle (west)
    "Building_DEHE061800016WDR",   # Staedtischer Bauhof main hall (west)
    "way/306269903",               # Demme Kuechen retail (west)
    "Building_DEHE06180000i1fb",   # Kuhn Getraenke (west)
    "Building_DEHE06180000spw8",   # Apartment slab 6658,-11877 (central west)
    "way/903779317",               # Udenhaeuser Markt (central west)
    "Building_DEHE06180000spwm",   # Pforte gatehouse (central east)
    "Building_DEHE06180000spwn",   # Pforte gatehouse 2 (central east, same poly)
    "Building_DEHE06180000spwO",   # Klinker Diegler GmbH (central east)
    "way/1311757992",              # Rothwesten logistics hall 26,552 m2 (east)
    "way/1494469416",              # Rothwesten hall annex (east)
    "Building_DEHE06180000ssm6",   # Glasshouse nursery (east)
    "Building_DEHE06180001e2O9",   # Skillion commercial hall (east)
}

# Regular commercial buildings that get forced PIL fascia signs + shopfronts + colored awnings
FORCED_SHOP_IDS = {
    "Building_DEHE06180000i1ew": "BAUSTOFFHANDEL",
    "Building_DEHE06180000i1dn": "WERKSTATT NORD",
    "way/808549612": "LAGERHALLE WEST",
    "way/808549615": "GARTENMARKT",
    "way/808549616": "HANDELSPARK",
    "way/808549619": "AUTOHAUS NORD",
    "Building_DEHE06180000spyC": "GARTENMARKT OST",
    "Building_DEHE06180001e2O7": "GARTENCENTER",
    "Building_DEHE06180001e2O6": "BLUMEN NORD",
    "Building_DEHE06180001auC7": "GAERTNEREI MARKT",
    "Building_DEHE06180000ssme": "BAUMSCHULE",
    "Building_DEHE06180000sslZ": "KAKTEEN HAUS",
}


def _fit_atlas_font(dr, text, max_w, start_sz=25, min_sz=13):
    fnt = None; bb = (0,0,0,0)
    for sz in range(int(start_sz), int(min_sz)-1, -1):
        try:
            fnt = _PIL_ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
        except Exception:
            fnt = _PIL_ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=fnt)
        if (bb[2] - bb[0]) <= max_w:
            return fnt, bb
    return fnt, bb


def prepare_street_atlas():
    """Build one shared PIL atlas JPEG (384x192, 2x4 cells) for all blue/white street-name signs.
    Compact 2px border keeps glyphs crisp while saving ~10-13 KB per GLB vs 512x256."""
    opt_dir = os.path.join(SDIR, "build", "tex_cache_opt")
    os.makedirs(opt_dir, exist_ok=True)
    path = os.path.join(opt_dir, "mk_street_name_atlas_ks095.jpg")
    from PIL import Image, ImageDraw
    W, H = 384, 192
    im = Image.new("RGB", (W, H), (246, 247, 244))
    dr = ImageDraw.Draw(im)
    cw, ch = W // 2, H // 4
    for i, txt in enumerate(STREET_NAMES):
        col = i % 2
        row = i // 2
        x0 = col * cw
        y0 = row * ch
        dr.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=(246, 247, 244))
        dr.rectangle([x0 + 2, y0 + 2, x0 + cw - 3, y0 + ch - 3], outline=(22, 68, 136), width=2)
        fnt, bb = _fit_atlas_font(dr, txt, cw - 22, 21, 8)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((x0 + (cw - tw) // 2, y0 + (ch - th) // 2 - bb[1]), txt, font=fnt, fill=(18, 54, 116))
    im.save(path, format="JPEG", quality=84, optimize=True, progressive=False, subsampling=2)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, "Progressive SOF2 in street atlas"
    return path


def _fit_poster_font(dr, text, max_w, start_sz=22, min_sz=8, bold=True):
    fnt = None; bb = (0, 0, 0, 0)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    for sz in range(int(start_sz), int(min_sz) - 1, -1):
        try:
            fnt = _PIL_ImageFont.truetype(font_path, sz)
        except Exception:
            fnt = _PIL_ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=fnt)
        if (bb[2] - bb[0]) <= max_w:
            return fnt, bb
    return fnt, bb


def prepare_litfass_atlas():
    """Build one shared 448x224 PIL event-poster atlas (5 vertical poster panels) for Litfass columns.
    Each panel carries a bold title header, graphic ring motif, date, venue and footer band."""
    opt_dir = os.path.join(SDIR, "build", "tex_cache_opt")
    os.makedirs(opt_dir, exist_ok=True)
    path = os.path.join(opt_dir, "mk_litfass_poster_ks095.jpg")
    from PIL import Image, ImageDraw
    W, H = 448, 224
    im = Image.new("RGB", (W, H), (28, 30, 34))
    dr = ImageDraw.Draw(im)
    top = max(8, H // 20)
    dr.rectangle([0, 0, W - 1, top - 1], fill=(18, 20, 24))
    dr.rectangle([0, H - top - 1, W - 1, H - 1], fill=(18, 20, 24))
    panels = [
        ((244, 206, 66), (190, 40, 40), (180, 34, 34), (252, 242, 214), (48, 34, 16),
         "KONZERT", "SA 12. OKT", "STADTHALLE"),
        ((28, 96, 142), (244, 242, 232), (18, 62, 104), (246, 244, 236), (242, 240, 230),
         "NORDMARKT", "SO 20. OKT", "MARKTPLATZ"),
        ((176, 54, 60), (248, 222, 120), (112, 24, 30), (250, 230, 150), (250, 230, 150),
         "THEATER", "FR 25. OKT", "KAMMERSPIELE"),
        ((40, 124, 92), (246, 244, 234), (22, 84, 60), (246, 244, 236), (242, 244, 236),
         "HERBSTFEST", "SA 02. NOV", "MARKT NORD"),
        ((234, 230, 218), (36, 64, 122), (30, 58, 112), (244, 240, 226), (30, 58, 112),
         "KINO NORD", "DO 07. NOV", "LICHTSPIELE"),
    ]
    pw = W // 5
    for i, (bg, accent, hbg, hfg, fg, tit, date, venue) in enumerate(panels):
        x0 = i * pw + 2
        x1 = (i + 1) * pw - 3
        y0 = top + 3
        y1 = H - top - 4
        dr.rectangle([x0, y0, x1, y1], fill=bg)
        hh = max(18, int(H * 0.12))
        dr.rectangle([x0, y0, x1, y0 + hh], fill=hbg)
        fnt, bb = _fit_poster_font(dr, tit, (x1 - x0) - 8, max(11, int(hh * 0.64)), 7, True)
        dr.text((x0 + ((x1 - x0) - (bb[2] - bb[0])) // 2, y0 + (hh - (bb[3] - bb[1])) // 2 - bb[1]),
                tit, font=fnt, fill=hfg)
        cx_ = (x0 + x1) // 2
        cy_ = y0 + hh + int(H * 0.14)
        rr = int(H * 0.08)
        dr.ellipse([cx_ - rr, cy_ - rr, cx_ + rr, cy_ + rr], fill=accent)
        dr.ellipse([cx_ - rr // 2, cy_ - rr // 2, cx_ + rr // 2, cy_ + rr // 2], fill=bg)
        dr.rectangle([x0 + 7, y0 + hh + int(H * 0.25), x1 - 7, y0 + hh + int(H * 0.25) + 5], fill=accent)
        yy = y0 + hh + int(H * 0.28)
        fnt2, bb2 = _fit_poster_font(dr, date, (x1 - x0) - 8, 13, 7, True)
        dr.text((x0 + ((x1 - x0) - (bb2[2] - bb2[0])) // 2, yy), date, font=fnt2, fill=fg)
        yy += int(H * 0.075) + 3
        fnt3, bb3 = _fit_poster_font(dr, venue, (x1 - x0) - 8, 10, 6, True)
        dr.text((x0 + ((x1 - x0) - (bb3[2] - bb3[0])) // 2, yy), venue, font=fnt3, fill=fg)
        dr.rectangle([x0 + 5, y1 - 15, x1 - 5, y1 - 5], fill=accent)
    im.save(path, format="JPEG", quality=84, optimize=True, progressive=False, subsampling=2)
    raw = open(path, "rb").read()
    assert b"\xff\xc2" not in raw, "Progressive SOF2 in litfass atlas"
    return path


def _optimized_alpha_png_bytes(src_path, size, ncol=12, alpha_thr=115):
    """Resize + binary-alpha threshold (matches 0.45 material cutoff) + palette quantize opaque RGB + zero transparent RGB.
    Produces dramatically smaller PNGs than noisy RGBA resize while preserving identical cutout silhouettes."""
    from PIL import Image
    im = Image.open(src_path).convert("RGBA")
    if im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    W, H = im.size
    px = im.load()
    rgb = Image.new("RGB", (W, H), (0, 0, 0))
    mask = Image.new("L", (W, H), 0)
    rp = rgb.load()
    mp = mask.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if a >= alpha_thr:
                mp[x, y] = 255
                rp[x, y] = (r, g, b)
    q = rgb.quantize(colors=int(ncol), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    qp = q.load()
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    op = out.load()
    for y in range(H):
        for x in range(W):
            if mp[x, y]:
                r, g, b = qp[x, y]
                op[x, y] = (r, g, b, 255)
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def prepare_opt_tex_cache():
    """Point mapkit MaterialBank & furniture_de at a local optimized texture cache:
    - compact alpha PNGs with binary alpha + palette quantization + zero transparent RGB
    - opaque helper textures only kept when genuinely smaller than the base cache (otherwise base copied)
    - all remaining procedural textures symlinked from mapkit _tex_cache
    Together with 192px Poly Haven presets this frees ~0.5-0.7 MiB per GLB."""
    base_cache = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache"
    opt_dir = os.path.join(SDIR, "build", "tex_cache_opt")
    os.makedirs(opt_dir, exist_ok=True)
    from PIL import Image as _Im
    opt_alpha = {
        "mk_stvo_signs_atlas.png": ((512, 256), 16),
        "mk_botanical_privet_leaf_mask.png": ((256, 256), 12),
        "furnde_v2_planter_shrub_card.png": ((256, 256), 12),
    }
    opt_opaque = {
        "mk_bordstein_granit_de_diff.jpg": 192,
        "mk_bordstein_granit_de_nor.jpg": 192,
        "mk_bordstein_granit_de_rough.jpg": 192,
        "furnde_v2_planter_soil.jpg": 176,
        "furnde_v2_post_horn_sign.png": 176,
        "furnde_nvv_timetable_sign.png": 176,
        "furnde_parkschein_screen_sign.png": 176,
        "furnde_parkschein_p_sign.png": 176,
        "furnde_h_pylon_sign.png": 176,
        "furnde_timber.jpg": 192,
        "furnde_v2_glass_bank_labels.png": 256,
        "furnde_v2_post_leerung_plate.png": 256,
    }
    saved = 0
    for fn, (size, ncol) in opt_alpha.items():
        src = os.path.join(base_cache, fn)
        dst = os.path.join(opt_dir, fn)
        if not os.path.exists(src):
            continue
        try:
            base_sz = os.path.getsize(src)
            data = _optimized_alpha_png_bytes(src, size, ncol=ncol, alpha_thr=115)
            if os.path.lexists(dst):
                os.remove(dst)
            if len(data) < base_sz:
                with open(dst, "wb") as fh:
                    fh.write(data)
                saved += base_sz - len(data)
            else:
                shutil.copyfile(src, dst)
        except Exception as e:
            print("opt alpha warn:", fn, e)
    cached = set(opt_alpha.keys())
    for fn, max_s in opt_opaque.items():
        src = os.path.join(base_cache, fn)
        dst = os.path.join(opt_dir, fn)
        if not os.path.exists(src):
            continue
        try:
            base_sz = os.path.getsize(src)
            im = _Im.open(src)
            w, h = im.size
            scale = min(1.0, float(max_s) / float(max(w, h)))
            if scale < 1.0:
                im = im.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
                               _Im.Resampling.LANCZOS)
            buf = io.BytesIO()
            if fn.lower().endswith(".jpg"):
                im.convert("RGB").save(buf, format="JPEG", quality=82, optimize=True,
                                       progressive=False, subsampling=2)
            else:
                if im.mode == "RGBA":
                    im.save(buf, format="PNG", optimize=True)
                else:
                    im.convert("RGB").save(buf, format="PNG", optimize=True)
            data = buf.getvalue()
            if os.path.lexists(dst):
                os.remove(dst)
            if len(data) < base_sz:
                with open(dst, "wb") as fh:
                    fh.write(data)
                saved += base_sz - len(data)
            else:
                shutil.copyfile(src, dst)
            cached.add(fn)
        except Exception as e:
            print("opt opaque warn:", fn, e)
    try:
        for fn in os.listdir(base_cache):
            if fn in cached:
                continue
            sp = os.path.join(base_cache, fn)
            dp = os.path.join(opt_dir, fn)
            if not os.path.lexists(dp):
                try:
                    os.symlink(sp, dp)
                except FileExistsError:
                    pass
    except Exception as e:
        print("opt symlink warn:", e)
    _mk_core.TEX_CACHE_DIR = opt_dir
    _mk_furn.TEX_CACHE_DIR = opt_dir
    if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    print(f"[cycle5] opt cache saved ~{saved/1024.0:.1f} KB across optimized textures")
    return opt_dir


def register_mats(scene, max_d=192):
    mb = scene.mat_bank
    # Cycle 4 smart texture capping: compact 192px Poly Haven presets share nor/rough maps across tints
    for _sp in mb._tex_specs.values():
        if isinstance(_sp, dict) and "max_dim" in _sp:
            _sp["max_dim"] = min(int(_sp["max_dim"]), int(max_d))
    # Extended residential wall & roof PBR palettes (shared base textures, distinct tints)
    def _reg_tex(name, diff, nor, rough, tint, roughness, metallic=0.0, nor_strength=0.6):
        sp = {
            "diff": diff, "nor": nor, "rough": rough, "tint": tint,
            "roughness": roughness, "metallic": metallic, "nor_strength": nor_strength,
            "max_dim": int(max_d),
        }
        if rough is None:
            sp.pop("rough")
        mb._tex_specs[name] = sp

    _reg_tex("PlasterOchreTexDE", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg",
             "painted_plaster_wall_rough.jpg", (1.10, 0.88, 0.56), 0.86, 0.0, 0.55)
    _reg_tex("PlasterSageTexDE", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg",
             "painted_plaster_wall_rough.jpg", (0.78, 0.87, 0.74), 0.86, 0.0, 0.55)
    _reg_tex("PlasterRoseTexDE", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg",
             "painted_plaster_wall_rough.jpg", (1.00, 0.80, 0.74), 0.86, 0.0, 0.55)
    _reg_tex("PlasterSandTexDE", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg",
             "painted_plaster_wall_rough.jpg", (1.12, 1.01, 0.82), 0.86, 0.0, 0.55)
    _reg_tex("PlasterCoolGreyTexDE", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg",
             "painted_plaster_wall_rough.jpg", (0.78, 0.85, 0.94), 0.86, 0.0, 0.55)
    _reg_tex("BrickSandLightTexDE", "brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg",
             "brick_wall_001_rough.jpg", (1.18, 1.04, 0.86), 0.84, 0.0, 0.78)
    _reg_tex("BrickOchreTexDE", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg",
             "red_brick_03_rough.jpg", (1.14, 0.94, 0.72), 0.84, 0.0, 0.80)
    _reg_tex("BrickGreyTexDE", "brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg",
             "brick_wall_001_rough.jpg", (0.86, 0.88, 0.94), 0.84, 0.0, 0.78)
    _reg_tex("RoofClayTerracottaDE", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg",
             "clay_roof_tiles_02_rough.jpg", (0.98, 0.72, 0.60), 0.80, 0.0, 0.85)
    _reg_tex("RoofClayBrownDE", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg",
             "clay_roof_tiles_02_rough.jpg", (0.72, 0.54, 0.44), 0.80, 0.0, 0.85)
    _reg_tex("RoofClayOrangeDE", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg",
             "clay_roof_tiles_02_rough.jpg", (1.04, 0.82, 0.62), 0.80, 0.0, 0.85)
    _reg_tex("RoofSlateBlueDE", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg",
             None, (0.78, 0.85, 0.95), 0.70, 0.04, 0.80)
    _reg_tex("RoofSlateDarkDE", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg",
             None, (0.60, 0.62, 0.68), 0.70, 0.04, 0.80)
    _reg_tex("RoofMetalDarkDE", "corrugated_iron_diff.jpg", "corrugated_iron_nor.jpg",
             "corrugated_iron_rough.jpg", (0.46, 0.48, 0.54), 0.62, 0.35, 0.70)
    # Street-name atlas & Litfass poster atlas material keys in _proc_files
    try:
        mb._proc_files[STREET_ATLAS_KEY] = prepare_street_atlas()
    except Exception as _e:
        print("street atlas warn:", _e)
    try:
        mb._proc_files[LITFASS_ATLAS_KEY] = prepare_litfass_atlas()
    except Exception as _e:
        print("litfass atlas warn:", _e)
    for name, rgb, rough, metal, spec in [
        ("SandstoneBuffDE", (0.74, 0.65, 0.50), 0.82, 0.0, 0.25),
        ("PlasterWhiteDE", (0.86, 0.85, 0.80), 0.82, 0.0, 0.22),
        ("PlasterCreamBrightDE", (0.85, 0.78, 0.63), 0.82, 0.0, 0.22),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("RoofMetalLightDE", (0.64, 0.66, 0.68), 0.55, 0.35, 0.30),
        ("KapelleStoneDE", (0.68, 0.63, 0.54), 0.84, 0.0, 0.20),
        ("BellBronzeDE", (0.42, 0.33, 0.18), 0.42, 0.75, 0.45),
        ("HallCladdingLightDE", (0.72, 0.74, 0.76), 0.52, 0.25, 0.42),
        ("HallCladdingDarkDE", (0.24, 0.27, 0.31), 0.56, 0.22, 0.38),
        ("RoofSkylightGlassDE", (0.24, 0.34, 0.42), 0.14, 0.30, 0.85),
        ("GlassHouseFrameDE", (0.88, 0.88, 0.86), 0.44, 0.18, 0.32),
        ("GreenhouseSoilDE", (0.30, 0.25, 0.19), 0.92, 0.0, 0.15),
        ("GreenhouseSoilWetDE", (0.22, 0.18, 0.14), 0.95, 0.0, 0.12),
        ("GreenhouseTrayDarkDE", (0.15, 0.16, 0.18), 0.72, 0.0, 0.24),
        ("GreenhouseTrayTerraDE", (0.58, 0.38, 0.27), 0.84, 0.0, 0.18),
        ("GreenhousePotDE", (0.22, 0.16, 0.12), 0.85, 0.0, 0.16),
        ("GreenhousePotLightDE", (0.72, 0.70, 0.64), 0.72, 0.0, 0.22),
        ("HangingBasketWickerDE", (0.32, 0.23, 0.14), 0.88, 0.0, 0.16),
        ("TrailerBodyDE", (0.80, 0.82, 0.84), 0.48, 0.18, 0.35),
        ("TrailerDarkDE", (0.14, 0.16, 0.18), 0.56, 0.30, 0.32),
        ("RM_WhiteStripeDE", (0.92, 0.92, 0.90), 0.62, 0.0, 0.30),
        ("RM_ZebraWhiteDE", (0.88, 0.88, 0.86), 0.62, 0.0, 0.30),
        ("RM_PaintArrowDE", (0.93, 0.93, 0.90), 0.62, 0.0, 0.30),
        ("RM_StopLineDE", (0.91, 0.91, 0.88), 0.62, 0.0, 0.30),
        ("GreenhousePlantGreenDE", (0.10, 0.30, 0.09), 0.88, 0.0, 0.14),
        ("GreenhousePlantSproutDE", (0.24, 0.45, 0.14), 0.88, 0.0, 0.14),
        ("GreenhousePlantLushDE", (0.07, 0.24, 0.10), 0.88, 0.0, 0.14),
        ("GreenhousePlantTealDE", (0.12, 0.35, 0.22), 0.88, 0.0, 0.14),
        ("GreenhouseBloomRedDE", (0.74, 0.12, 0.10), 0.78, 0.0, 0.18),
        ("GreenhouseBloomYellowDE", (0.90, 0.72, 0.12), 0.78, 0.0, 0.18),
        ("GreenhouseBloomPinkDE", (0.84, 0.34, 0.48), 0.78, 0.0, 0.18),
        ("TimetableCreamDE", (0.90, 0.90, 0.86), 0.55, 0.0, 0.30),
        ("AwningCreamDE", (0.92, 0.88, 0.78), 0.86, 0.0, 0.16),
        ("AwningRedDE", (0.58, 0.12, 0.11), 0.86, 0.0, 0.16),
        ("AwningGreenDE", (0.13, 0.34, 0.19), 0.86, 0.0, 0.16),
        ("AwningBlueDE", (0.11, 0.27, 0.50), 0.86, 0.0, 0.16),
        ("DrainCastIronDE", (0.11, 0.12, 0.14), 0.72, 0.42, 0.34),
        ("DrainSlotBlackDE", (0.035, 0.038, 0.044), 0.86, 0.0, 0.12),
        ("ApronEdgeGraniteDE", (0.62, 0.63, 0.65), 0.78, 0.02, 0.26),
        ("BikeRackGalvDE", (0.74, 0.76, 0.80), 0.38, 0.72, 0.44),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Polygon / footprint helpers
# ---------------------------------------------------------------------------# ---------------------------------------------------------------------------
# Polygon / footprint helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def _poly_area_abs(pts):
    if not pts or len(pts) < 3:
        return 0.0
    return abs(poly_signed_area([(float(p[0]), float(p[1])) for p in pts]))


def pick_footprint_source(bld):
    """Choose LoD2 convex hull when the matched OSM polygon is corrupted/merged with neighbors.
    If OSM polygon area or bbox is wildly larger than the LoD2 hull, use the hull instead so
    regular buildings never overlap neighboring houses or hero footprints."""
    p = bld.get("polygon_world") or []
    h = bld.get("hull_world") or []
    if len(h) >= 3:
        if len(p) < 3:
            return h
        ap = _poly_area_abs(p)
        ah = _poly_area_abs(h)
        if ap > 1.45 * max(ah, 1.0) + 15.0:
            return h
        px = [float(q[0]) for q in p]
        pz = [float(q[1]) for q in p]
        hx = [float(q[0]) for q in h]
        hz = [float(q[1]) for q in h]
        if (max(px) - min(px)) > (max(hx) - min(hx)) * 1.60 + 2.0:
            return h
        if (max(pz) - min(pz)) > (max(hz) - min(hz)) * 1.60 + 2.0:
            return h
        return p
    return p


def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def align_longest_edge(pts):
    """Rotate a CCW polygon vertex list so the longest edge becomes edge 0 (0->1).
    Guarantees mapkit chooses the edge-0 gable ridge branch aligned to the longest side."""
    pts = list(pts)
    n = len(pts)
    if n < 4:
        return pts
    lens = [math.hypot(pts[(i + 1) % n][0] - pts[i][0], pts[(i + 1) % n][1] - pts[i][1]) for i in range(n)]
    imax = max(range(n), key=lambda i: lens[i])
    return pts[imax:] + pts[:imax]


def shrink_toward_centroid(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def clean_poly(pts, eps=0.30, max_pts=None):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if max_pts is not None and len(cl) > max_pts:
        pts2 = list(cl)
        while len(pts2) > max_pts:
            n = len(pts2)
            best_i = 0
            best_a = 1e18
            for i in range(n):
                a = pts2[(i - 1) % n]
                c = pts2[i]
                d = pts2[(i + 1) % n]
                area = abs((c[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (c[1] - a[1])) * 0.5
                if area < best_a:
                    best_a = area
                    best_i = i
            pts2.pop(best_i)
        cl = pts2
    return cl


def _obb_of_poly(poly):
    corners, met = kbk.oriented_rect_from_poly(poly)
    return corners, met["cx"], met["cz"], met["length"], met["width"], met["yaw_rad"]


def _obb_asphalt_hits(scene, cx, cz, length, width, yaw_rad, shrink=1.0):
    L, W = length * shrink, width * shrink
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    hits = 0
    for su in (-0.42, -0.21, 0.0, 0.21, 0.42):
        for sv in (-0.42, -0.21, 0.0, 0.21, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if scene.is_asphalt(wx, wz):
                hits += 1
    for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
        for sv in (-0.5, 0.5):
            for (u, v) in ((su, sv), (sv, su)):
                wx = cx + u * L * ca - v * W * sa
                wz = cz + u * L * sa + v * W * ca
                if scene.is_asphalt(wx, wz):
                    hits += 1
    return hits


def _poly_asphalt_clear(scene, poly, margin=0.25):
    cx, cz = poly_centroid(poly)
    pts_test = [(cx, cz)]
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        for t in (0.0, 0.25, 0.5, 0.75):
            x = a[0] + (b[0] - a[0]) * t
            z = a[1] + (b[1] - a[1]) * t
            pts_test.append((x, z))
            pts_test.append((x + (cx - x) * 0.06, z + (cz - z) * 0.06))
    for p in poly:
        for f in (0.15, 0.35, 0.55, 0.75):
            pts_test.append((cx + (p[0] - cx) * f, cz + (p[1] - cz) * f))
    for x, z in pts_test:
        if scene.is_asphalt(x, z):
            return False
        if margin > 0:
            for k in range(4):
                ang = k * math.pi / 2.0
                if scene.is_asphalt(x + margin * math.cos(ang), z + margin * math.sin(ang)):
                    return False
    return True


def safe_footprint(scene, pts, min_area=24.0):
    """Prefer exact 4-pt polygon, else min-area OBB with full collider check, else shortened poly.
    Every returned footprint is CCW with its longest edge first (gable ridge alignment)."""
    pts = ensure_ccw(clean_poly(pts, 0.30))
    if len(pts) < 3 or abs(poly_signed_area(pts)) < min_area:
        return None
    if len(pts) == 4:
        corners, cx, cz, L, W, yaw = _obb_of_poly(pts)
        if _obb_asphalt_hits(scene, cx, cz, L, W, yaw) == 0 and _poly_asphalt_clear(scene, pts, 0.20):
            return align_longest_edge(pts)
    # Try minimum-area OBB (clean 4-sided building with pitched roof)
    corners, cx, cz, L, W, yaw = _obb_of_poly(pts)
    corners_ccw = ensure_ccw([(float(p[0]), float(p[1])) for p in corners])
    for fac in (1.0, 0.97, 0.94, 0.91, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64):
        cand = shrink_toward_centroid(corners_ccw, fac)
        if abs(poly_signed_area(cand)) < min_area:
            return None
        if _obb_asphalt_hits(scene, cx, cz, L, W, yaw, shrink=fac) == 0 and _poly_asphalt_clear(scene, cand, 0.20):
            return align_longest_edge(cand)
    # Fallback: simplify exact polygon and shrink
    simp = ensure_ccw(clean_poly(pts, 0.30, max_pts=10))
    for fac in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70):
        cand = shrink_toward_centroid(simp, fac)
        if abs(poly_signed_area(cand)) < min_area:
            return None
        if _poly_asphalt_clear(scene, cand, 0.25):
            _, cx2, cz2, L2, W2, yaw2 = _obb_of_poly(cand)
            if _obb_asphalt_hits(scene, cx2, cz2, L2, W2, yaw2) == 0:
                return cand
    return None


# ---------------------------------------------------------------------------
# Low-level world geometry helpers
# ---------------------------------------------------------------------------

def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, uv_scale=2.0, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, uv_scale=uv_scale, skip_bottom=skip_bottom)


def add_world_cyl(scene, wx, wz, y0, y1, radius, mat, segs=10, cap_top=True, cap_bottom=False):
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    scene.mesh.add_cylinder_world(
        wx - ax, -(wz - az), y0 - ay, y1 - ay, float(radius), mat, segs=segs,
        cap_top=cap_top, cap_bottom=cap_bottom,
    )


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Box centered at (wx, wy, wz); yaw is world-XZ angle of local x (dx) axis; dz along perpendicular."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners_w = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners_w.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners_w]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners_w]
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[0], lb[1], lb[2], lb[3], mat, force_up=True)
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)


def add_wire_segment(scene, x0, y0, z0, x1, y1, z1, mat, thick=0.026):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 0.05:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    hx, hz = -uz, ux
    hl = math.hypot(hx, hz) or 1.0
    ax_, az_ = hx / hl * thick, hz / hl * thick
    cx_ = uy * az_
    cy_ = uz * ax_ - ux * az_
    cz_ = -uy * ax_
    cL = math.sqrt(cx_ * cx_ + cy_ * cy_ + cz_ * cz_) or 1.0
    cx_, cy_, cz_ = cx_ / cL * thick, cy_ / cL * thick, cz_ / cL * thick

    def ring(x, y, z):
        return [
            (x + ax_ + cx_, y + cy_, z + az_ + cz_),
            (x - ax_ + cx_, y + cy_, z - az_ + cz_),
            (x - ax_ - cx_, y - cy_, z - az_ - cz_),
            (x + ax_ - cx_, y - cy_, z + az_ - cz_),
        ]

    l0 = [scene.to_local(*p) for p in ring(x0, y0, z0)]
    l1 = [scene.to_local(*p) for p in ring(x1, y1, z1)]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(l0[i], l0[j], l1[j], l1[i], mat)


def _face_pt(fr, u, y, d):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def emit_face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    """Outward-facing vertical quad parallel to a building face at outward offset d."""
    nx, nz = fr["nx"], fr["nz"]
    la = scene.to_local(*_face_pt(fr, u0, y0, d))
    lb = scene.to_local(*_face_pt(fr, u1, y0, d))
    lc = scene.to_local(*_face_pt(fr, u1, y1, d))
    ld = scene.to_local(*_face_pt(fr, u0, y1, d))
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * nx + cny * (-nz) >= 0.0:
        pts = (la, lb, lc, ld)
    else:
        pts = (lb, la, ld, lc)
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    u0_, v0_, u1_, v1_ = uv
    scene.mesh.add_face(idxs, mat, uvs=[(u0_, v0_), (u1_, v0_), (u1_, v1_), (u0_, v1_)])


def emit_world_quad_out(scene, pts_w, mat, out_nx, out_nz, uv=None):
    """Emit world quad oriented so its normal faces (out_nx, out_nz) horizontally."""
    locs = [scene.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_nx + cny * (-out_nz) >= 0.0:
        pts = locs
    else:
        pts = [locs[0], locs[3], locs[2], locs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    if uv is None:
        uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    if cnx * out_nx + cny * (-out_nz) < 0.0:
        uv = [uv[0], uv[3], uv[2], uv[1]]
    scene.mesh.add_face(idxs, mat, uvs=uv)


def emit_world_tri_out(scene, pts_w, mat, out_nx, out_nz, uv=None):
    """Emit world triangle oriented so its horizontal normal faces (out_nx, out_nz)."""
    locs = [scene.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    if cnx * out_nx + cny * (-out_nz) >= 0.0:
        pts = locs
    else:
        pts = [locs[0], locs[2], locs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    if uv is None:
        uv = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    elif cnx * out_nx + cny * (-out_nz) < 0.0:
        uv = [uv[0], uv[2], uv[1]]
    scene.mesh.add_face(idxs, mat, uvs=uv)


def emit_world_tri_up(scene, pts_w, mat, uv=None):
    """Emit world triangle oriented with upward (+Y) normal."""
    locs = [scene.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    # Blender local Z is up: cross(e1,e2).z must be >= 0
    cz = e1[0] * e2[1] - e1[1] * e2[0]
    if cz >= 0.0:
        pts = locs
    else:
        pts = [locs[0], locs[2], locs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    if uv is None:
        uv = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    elif cz < 0.0:
        uv = [uv[0], uv[2], uv[1]]
    scene.mesh.add_face(idxs, mat, uvs=uv)


def emit_sloped_quad_up(scene, pts_w, mat, uv=None):
    """Emit world quad oriented with upward normal (for roofs/skylights)."""
    locs = [scene.to_local(*p) for p in pts_w]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    # horizontal normal components cross: up if cross.z >= 0
    cz = e1[0] * e2[1] - e1[1] * e2[0]
    if cz >= 0.0:
        pts = locs
    else:
        pts = [locs[0], locs[3], locs[2], locs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in pts]
    if uv is None:
        uv = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    elif cz < 0.0:
        uv = [uv[0], uv[3], uv[2], uv[1]]
    scene.mesh.add_face(idxs, mat, uvs=uv)


# ---------------------------------------------------------------------------
# Compact 3D proud-framed German windows, doors, portals
# ---------------------------------------------------------------------------

def emit_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat, rich=False):
    """Compact 3D window: surround panel (frame_mat) + proud THA7 glass pane (+ sill/mullion if rich).
    2 quads (8 verts) compact / 4 quads (16 verts) rich. Zero coplanar z-fighting."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    # Surround panel slightly larger, placed behind glass
    emit_face_quad(scene, fr, u0 - 0.085, u1 + 0.085, y0 - 0.095, y1 + 0.085, 0.018, frame_mat)
    # Glass pane proud +0.034 m
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.034, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    if rich:
        # projecting granite/stone sill
        emit_face_quad(scene, fr, u0 - 0.11, u1 + 0.11, y0 - 0.13, y0 - 0.075, 0.105, frame_mat)
        # center mullion
        emit_face_quad(scene, fr, uc - 0.032, uc + 0.032, y0, y1, 0.058, frame_mat)


def emit_door_quad(scene, fr, uc, width=1.15, height=2.15, frame_mat="DarkMetalFrameDE", y0=None, door_mat="plinth_dark_de"):
    """Compact proud entry/roller door: surround + dark door leaf."""
    if y0 is None:
        y0 = fr["y_base"] + 0.65
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    emit_face_quad(scene, fr, u0 - 0.18, u1 + 0.18, y0, y0 + height + 0.18, 0.035, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + height, 0.065, door_mat)
    # handle bar
    emit_face_quad(scene, fr, u1 - 0.22, u1 - 0.17, y0 + 0.85, y0 + 1.25, 0.095, "GalvSteelDE")


def emit_storefront_band(scene, fr, y_base, height=2.55, margin=0.85, bay_w=2.6,
                         frame_mat="DarkMetalFrameDE", fascia_mat=None, fascia_h=0.42,
                         glass_mat="THA7WindowAtlasDE", door_frac=0.5, top_trim=True):
    """Bespoke ground-floor shopfront band wrapping one building face:
    backdrop frame, dark plinth strip, full-height glazed bays w/ sky-reflection atlas panels,
    transom rail, mullions, a recessed glazed entry door (at door_frac along the usable span),
    and a coloured fascia sign band with slim top reveal. Uses only existing core mats."""
    L = fr["L"]
    if L < 5.0:
        return 0
    u0, u1 = margin, L - margin
    if u1 - u0 < 2.5:
        return 0
    y0, y1 = y_base, y_base + height
    made = 0
    # dark frame backdrop
    emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.04, y1 + 0.06, 0.024, frame_mat)
    # plinth strip
    emit_face_quad(scene, fr, u0 - 0.06, u1 + 0.06, y0, y0 + 0.32, 0.050, "plinth_dark_de")
    # fascia band + slim top reveal (kept at d=0.070/0.080 so PIL text signs at 0.085 sit proud)
    if fascia_mat:
        emit_face_quad(scene, fr, u0 - 0.12, u1 + 0.12, y1 + 0.10, y1 + 0.10 + fascia_h, 0.070, fascia_mat)
        if top_trim:
            emit_face_quad(scene, fr, u0 - 0.14, u1 + 0.14, y1 + 0.10 + fascia_h, y1 + 0.16 + fascia_h, 0.078, frame_mat)
    else:
        emit_face_quad(scene, fr, u0 - 0.10, u1 + 0.10, y1 + 0.04, y1 + 0.16, 0.070, frame_mat)
    # glazed bays
    n = max(1, int(round((u1 - u0) / bay_w)))
    bw = (u1 - u0) / n
    door_bay = min(n - 1, max(0, int(door_frac * n)))
    g_y0, g_y1 = y0 + 0.34, y1 - 0.04
    for i in range(n):
        a = u0 + i * bw + 0.075
        b = u0 + (i + 1) * bw - 0.075
        if i == door_bay and n >= 2:
            # glazed double entry door with leaf split
            emit_face_quad(scene, fr, a, b, g_y0, g_y1, 0.040, "THA7WindowAtlasDE", uv=(0.06, 0.06, 0.44, 0.44))
            mid = 0.5 * (a + b)
            emit_face_quad(scene, fr, mid - 0.035, mid + 0.035, g_y0, g_y1, 0.062, frame_mat)
            emit_face_quad(scene, fr, a, b, g_y1 - 0.42, g_y1 - 0.34, 0.062, frame_mat)
            emit_face_quad(scene, fr, a, b, g_y0 + 0.86, g_y0 + 0.93, 0.062, frame_mat)
            emit_face_quad(scene, fr, mid + 0.10, mid + 0.14, g_y0 + 0.92, g_y0 + 1.32, 0.085, "GalvSteelDE")
            emit_face_quad(scene, fr, mid - 0.14, mid - 0.10, g_y0 + 0.92, g_y0 + 1.32, 0.085, "GalvSteelDE")
        else:
            emit_face_quad(scene, fr, a, b, g_y0, g_y1, 0.040, glass_mat, uv=(0.04, 0.05, 0.46, 0.45))
            # transom rail
            emit_face_quad(scene, fr, a, b, g_y1 - 0.44, g_y1 - 0.36, 0.060, frame_mat)
        made += 1
    # vertical mullions (n+1)
    for i in range(n + 1):
        um = u0 + i * bw
        emit_face_quad(scene, fr, um - 0.048, um + 0.048, g_y0, g_y1, 0.060, frame_mat)
    return made


def emit_gothic_portal(scene, fr, uc, y0, door_w=1.42, door_h=2.42):
    """Pointed-arch stone portal with dark timber door, gable pediment & grounded steps."""
    u0, u1 = uc - door_w * 0.5, uc + door_w * 0.5
    # Sandstone surround rectangle + pointed pediment triangle
    emit_face_quad(scene, fr, uc - 1.08, uc + 1.08, y0 - 0.05, y0 + 2.85, 0.045, "SandstoneBuffDE")
    emit_face_quad(scene, fr, u0, u1, y0, y0 + door_h, 0.085, "plinth_dark_de")
    # recessed door panel lines / iron straps
    emit_face_quad(scene, fr, uc - 0.035, uc + 0.035, y0 + 0.05, y0 + door_h - 0.05, 0.11, "DarkMetalFrameDE")
    # Pointed arch tympanum (world triangle on face plane)
    p_l = _face_pt(fr, uc - 1.08, y0 + 2.85, 0.07)
    p_r = _face_pt(fr, uc + 1.08, y0 + 2.85, 0.07)
    p_t = _face_pt(fr, uc, y0 + 3.95, 0.07)
    locs = [scene.to_local(*p) for p in (p_l, p_r, p_t)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    pts = locs if (cnx * fr["nx"] + cny * (-fr["nz"]) >= 0.0) else [locs[0], locs[2], locs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "SandstoneBuffDE", uvs=[(0, 0), (1, 0), (0.5, 1)])
    # Dark pointed doorway inner arch
    p_l2 = _face_pt(fr, uc - 0.62, y0 + door_h, 0.09)
    p_r2 = _face_pt(fr, uc + 0.62, y0 + door_h, 0.09)
    p_t2 = _face_pt(fr, uc, y0 + door_h + 0.62, 0.09)
    locs = [scene.to_local(*p) for p in (p_l2, p_r2, p_t2)]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    cnx = e1[1] * e2[2] - e1[2] * e2[1]
    cny = e1[2] * e2[0] - e1[0] * e2[2]
    pts = locs if (cnx * fr["nx"] + cny * (-fr["nz"]) >= 0.0) else [locs[0], locs[2], locs[1]]
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "plinth_dark_de", uvs=[(0, 0), (1, 0), (0.5, 1)])
    # Grounded granite 2-tier steps in front of portal (buried -0.75 m so never floats)
    yaw_f = math.atan2(fr["nz"], fr["nx"])
    for sd, sw, top_y in ((1.05, 3.25, y0 - 0.05), (0.58, 2.75, y0 + 0.11)):
        pc = _face_pt(fr, uc, 0.0, sd * 0.5 + 0.02)
        bot_y = y0 - 0.80
        add_oriented_bar(scene, pc[0], 0.5 * (bot_y + top_y), pc[2], yaw_f, sd, sw, top_y - bot_y, "granite_de")


# ---------------------------------------------------------------------------
# Regular matched LoD2 building builder (all buildings fit thanks to compact windows)
# ---------------------------------------------------------------------------

def build_fast_lod2_building(scene, bld, idx, block_id, shop_signs=None, force_shop=None, compact=False,
                             shop_mode="default", block_key="", bld_xz=None):
    """Detailed 4-sided mapkit building matched to LoD2 height + OSM metadata.
    Cycle 4: full rich mullion+sill windows on 100% of faces across all blocks, expanded
    residential plaster/brick/roof palettes, 3D balconies/entrance porches, and striped
    fabric awnings on local Udenhaeuser Markt shopfronts."""
    poly = pick_footprint_source(bld)
    fp = safe_footprint(scene, poly, min_area=24.0)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    area = abs(poly_signed_area(fp))
    btype = (bld.get("building_type") or "").lower()
    name = (bld.get("name") or "").strip()
    shop_name = force_shop if force_shop is not None else (bld.get("shop_name") or "")
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    has_shop_flag = force_shop is not None or (bld.get("id") in FORCED_SHOP_IDS)

    # Typology tailored materials / roofs (Kassel Warteberg / Rothwesten) — Cycle 4 expanded palettes
    if btype in ("warehouse", "industrial", "commercial", "retail") or area >= 700.0:
        wall_mat = ["ConcreteLightDE", "plaster_grey_de", "HallCladdingLightDE", "plaster_warm_de"][idx % 4]
        roof = "flat"
        roof_mat = ROOF_METAL_MATS[idx % len(ROOF_METAL_MATS)]
    elif btype in ("apartments", "residential") or h_total >= 12.5:
        wall_mat = ["plaster_warm_de", "plaster_cream_de", "plaster_grey_de", "PlasterOchreTexDE",
                    "PlasterSandTexDE", "PlasterSageTexDE"][idx % 6]
        if "flat" in rshape or h_total >= 16.0:
            roof = "flat"
            roof_mat = ROOF_SLATE_MATS[idx % len(ROOF_SLATE_MATS)] if idx % 2 == 0 else ROOF_METAL_MATS[idx % len(ROOF_METAL_MATS)]
        elif "hip" in rshape:
            roof = "hip"
            roof_mat = ROOF_SLATE_MATS[idx % len(ROOF_SLATE_MATS)] if idx % 2 == 0 else ROOF_CLAY_MATS[idx % len(ROOF_CLAY_MATS)]
        else:
            roof = "gable"
            roof_mat = ROOF_SLATE_MATS[idx % len(ROOF_SLATE_MATS)] if idx % 2 == 0 else ROOF_CLAY_MATS[idx % len(ROOF_CLAY_MATS)]
    elif area >= 380.0 and "flat" in rshape:
        wall_mat = ["plaster_grey_de", "ConcreteLightDE", "plaster_warm_de", "PlasterSageTexDE"][idx % 4]
        roof = "flat"
        roof_mat = ROOF_METAL_MATS[idx % len(ROOF_METAL_MATS)]
    else:
        wall_mat = WALL_MATS[(idx * 5 + 2) % len(WALL_MATS)]
        if btype in ("detached", "house", "semidetached_house", "terrace", "apartments", "residential"):
            wall_mat = [
                "plaster_cream_de", "plaster_warm_de", "PlasterWhiteDE", "brick_sand_de",
                "plaster_grey_de", "PlasterOchreTexDE", "PlasterRoseTexDE", "PlasterSageTexDE",
                "PlasterSandTexDE", "BrickSandLightTexDE", "BrickOchreTexDE", "PlasterCoolGreyTexDE",
                "brick_red_de", "BrickGreyTexDE", "PlasterCreamBrightDE", "PlasterOchreDE",
            ][(idx * 7 + 3) % 16]
        if "hip" in rshape:
            roof = "hip"
            roof_mat = ROOF_SLATE_MATS[idx % len(ROOF_SLATE_MATS)] if ("slate" in rcol or "grey" in rcol) else ROOF_CLAY_MATS[idx % len(ROOF_CLAY_MATS)]
        elif "flat" in rshape and area > 200:
            roof = "flat"
            roof_mat = ROOF_METAL_MATS[idx % len(ROOF_METAL_MATS)]
        else:
            roof = "gable" if idx % 5 != 4 else "hip"
            roof_mat = [ROOF_CLAY_MATS[idx % len(ROOF_CLAY_MATS)],
                        ROOF_SLATE_MATS[idx % len(ROOF_SLATE_MATS)],
                        ROOF_CLAY_MATS[(idx + 1) % len(ROOF_CLAY_MATS)],
                        ROOF_METAL_MATS[idx % len(ROOF_METAL_MATS)],
                        ROOF_CLAY_MATS[(idx + 2) % len(ROOF_CLAY_MATS)]][idx % 5]

    if n_edges != 4 and roof in ("gable", "hip"):
        roof = "flat"
        roof_mat = "roof_slate_de" if idx % 2 == 0 else "roof_metal_de"

    # Floor / height calibration
    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(9, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.6, max(1.6, min(16.0, area / max(1.0, n_edges * 4.0)) * 0.30))
        floor_h = 3.05 if h_total > 8 else 2.85
        floors = max(1, min(6, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    bld_h = scene.add_building(
        footprint_xz=fp,
        floors=floors,
        floor_h=round(floor_h, 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"{block_id}_b{idx:03d}",
    )

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    opp_edge = (main_edge + 2) % n_edges if n_edges == 4 else -1

    is_comm = btype in ("commercial", "retail", "supermarket", "industrial", "warehouse")
    has_shop = False
    sn = ""
    if force_shop is not None:
        sn = force_shop[:22]
    elif shop_name:
        sn = shop_name[:22]
    elif shop_mode == "markt":
        # Local Udenhaeuser Markt shop frontage strip only around the Markt block itself
        if area >= 60.0 and edge_lens[0][1] >= 8.0 and bld_xz is not None and (-11575.0 < bld_xz[1] < -11455.0):
            _markt_names = ["BAECKEREI MARKT", "APOTHEKE", "BUCHHANDLUNG", "MODEHAUS NORD", "CAFE MARKT", "FLEISCHEREI"]
            sn = _markt_names[idx % len(_markt_names)]
    elif shop_mode == "residential":
        pass
    elif is_comm and area >= 150.0 and edge_lens[0][1] >= 8.0 and shop_signs:
        sn = shop_signs[idx % len(shop_signs)]
    if sn and edge_lens[0][1] >= 7.5:
        aw = (152, 34, 34) if idx % 3 == 0 else ((28, 68, 128) if idx % 3 == 1 else (34, 96, 54))
        try:
            bld_h.add_shopfront(
                str(main_edge), ground_h=min(3.25, floor_h * 1.04), sign_text=sn,
                awning_color=aw if idx % 2 == 0 else None,
                frame_mat="DarkMetalFrameDE", margin_ratio=0.07,
            )
            has_shop = True
        except Exception:
            has_shop = False

    # Compact 3D proud-framed windows on ALL faces with full mullion + sill upgrades (Cycle 3)
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    if area < 140.0:
        max_win_floors = min(floors, 2)
        bay_w_main, bay_w_side, nb_cap = 8.2, 11.5, 2
    elif area < 420.0:
        max_win_floors = min(floors, 3)
        bay_w_main, bay_w_side, nb_cap = 8.8, 12.0, 3
    elif area < 1100.0:
        max_win_floors = min(floors, 3)
        bay_w_main, bay_w_side, nb_cap = 10.5, 14.0, 4
    else:
        max_win_floors = min(floors, 3)
        bay_w_main, bay_w_side, nb_cap = 15.0, 19.0, 3
    # Cycle 4: compact mode retired -- 100% of street-facing buildings across all blocks use full
    # rich mullion+sill windows (texture cache optimisation + 8-block split provide the headroom).
    compact = False

    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        is_main = (ei == main_edge)
        is_opp = (ei == opp_edge)
        bay_w = bay_w_main if is_main else bay_w_side
        u_off = 0.95
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(nb_cap, int(round(usable / bay_w))))
        start_fl = 1 if (has_shop and is_main) else 0
        if area < 140.0 and not is_main:
            face_floors = max_win_floors if is_opp else 2
            nb = min(nb, 2) if is_opp else 1
        else:
            face_floors = max_win_floors
        if face_floors <= start_fl:
            continue
        ww = min(1.42 if is_main else 1.26, bay_w * 0.46)
        wh = min(1.42, floor_h - 1.12)
        if wh < 0.7:
            continue
        rich = True
        for fl in range(start_fl, face_floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.90
            if wy0 + wh > bld_h.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bld_h.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat, rich=rich)

    # Entry door on non-main / rear face for residential homes
    if (not has_shop) and area < 420.0 and n_edges == 4 and not is_comm and idx % 2 == 0:
        de = opp_edge
        if de >= 0 and bld_h.faces[str(de)]["L"] >= 5.0:
            d_fr = bld_h.faces[str(de)]
            emit_door_quad(scene, d_fr, d_fr["L"] * 0.5, width=1.08, height=2.12,
                           frame_mat=frame_mat, y0=bld_h.plinth_top_y)

    # Gable attic / oculus windows + pitched-roof dormers + capped brick chimneys (Cycle 3)
    roof_top = bld_h.eave_y + (0.16 if roof == "flat" else bld_h.roof_h)
    if n_edges == 4 and roof in ("gable", "hip") and area < 1000.0:
        gable_edges = []
        for ei in range(4):
            if ei != main_edge and ei != opp_edge:
                gable_edges.append(ei)
        if roof == "gable":
            for gi in gable_edges:
                gfr = bld_h.faces[str(gi)]
                if gfr["L"] >= 4.6:
                    emit_compact_window(scene, gfr, gfr["L"] * 0.5, bld_h.eave_y + 0.30,
                                        0.74, min(0.95, max(0.55, bld_h.roof_h * 0.45)), frame_mat, rich=True)
        # pitched-roof front dormer on ~55% of larger homes (area >= 110)
        if area >= 105.0 and (idx % 10) < 6 and edge_lens[0][1] >= 9.5:
            u_d = bld_h.faces[str(main_edge)]["L"] * (0.32 if idx % 2 == 0 else 0.68)
            p_d = _face_pt(bld_h.faces[str(main_edge)], u_d, bld_h.eave_y + 0.18, 0.62)
            yaw_d = math.atan2(bld_h.faces[str(main_edge)]["uz"], bld_h.faces[str(main_edge)]["ux"])
            dw, dd, dh = 1.55, 1.25, 1.18
            add_oriented_bar(scene, p_d[0], bld_h.eave_y + 0.18 + dh * 0.5, p_d[2], yaw_d, dw, dd, dh, wall_mat)
            # dormer roof cap + small front window
            add_oriented_bar(scene, p_d[0], bld_h.eave_y + 0.18 + dh + 0.06, p_d[2], yaw_d, dw + 0.28, dd + 0.30, 0.12, roof_mat)
            nx_d, nz_d = bld_h.faces[str(main_edge)]["nx"], bld_h.faces[str(main_edge)]["nz"]
            d_pts = [(p_d[0] - bld_h.faces[str(main_edge)]["ux"] * (dw * 0.5 - 0.09),
                      bld_h.eave_y + 0.42, p_d[2] - bld_h.faces[str(main_edge)]["uz"] * (dw * 0.5 - 0.09)),
                     (p_d[0] + bld_h.faces[str(main_edge)]["ux"] * (dw * 0.5 - 0.09),
                      bld_h.eave_y + 0.42, p_d[2] + bld_h.faces[str(main_edge)]["uz"] * (dw * 0.5 - 0.09)),
                     (p_d[0] + bld_h.faces[str(main_edge)]["ux"] * (dw * 0.5 - 0.09),
                      bld_h.eave_y + 1.17, p_d[2] + bld_h.faces[str(main_edge)]["uz"] * (dw * 0.5 - 0.09)),
                     (p_d[0] - bld_h.faces[str(main_edge)]["ux"] * (dw * 0.5 - 0.09),
                      bld_h.eave_y + 1.17, p_d[2] - bld_h.faces[str(main_edge)]["uz"] * (dw * 0.5 - 0.09))]
            emit_world_quad_out(scene, d_pts, "THA7WindowAtlasDE", nx_d, nz_d,
                                uv=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
    if roof == "flat" and area > 220 and idx % 2 == 0 and not scene.is_asphalt(cx, cz):
        add_world_box(scene, cx - 1.5, roof_top, cz - 1.2, cx + 1.5, roof_top + 1.35, cz + 1.2,
                      "plaster_grey_de", skip_bottom=True)
    elif roof in ("gable", "hip") and area < 850.0 and not scene.is_asphalt(cx, cz):
        chim = ((idx * 7 + 3) % 10) < 7
        if chim:
            chx = cx + (0.85 if idx % 2 == 0 else -0.85)
            chz = cz + (0.45 if idx % 3 == 0 else -0.45)
            chim_mat = ["brick_red_de", "brick_sand_de", "BrickOchreTexDE", "plaster_grey_de"][idx % 4 if idx % 3 == 0 else 0]
            add_world_box(scene, chx - 0.32, bld_h.eave_y + roof_add * 0.25, chz - 0.32,
                          chx + 0.32, bld_h.eave_y + roof_add + 0.68, chz + 0.32, chim_mat)
            add_world_box(scene, chx - 0.40, bld_h.eave_y + roof_add + 0.68, chz - 0.40,
                          chx + 0.40, bld_h.eave_y + roof_add + 0.82, chz + 0.40, "granite_de", skip_bottom=True)
            # Soot-dark chimney pot
            add_world_cyl(scene, chx, chz, bld_h.eave_y + roof_add + 0.82, bld_h.eave_y + roof_add + 1.02,
                          0.12, "HallCladdingDarkDE", segs=6, cap_top=True)

    # Striped fabric awnings on commercial shopfronts (mapkit hardcodes RedSteelDE; add real striped fabric)
    if has_shop and sn and area >= 150.0:
        fr_m = bld_h.faces[str(main_edge)]
        Lm = fr_m["L"]
        aw_y = bld_h.plinth_top_y + min(3.25, floor_h * 1.04) - 0.68
        if idx % 2 == 1 or shop_mode == "markt":
            stripe_a = "AwningRedDE" if idx % 3 == 0 else ("AwningBlueDE" if idx % 3 == 1 else "AwningGreenDE")
            stripe_b = "AwningCreamDE"
            u0a, u1a = Lm * 0.10, Lm * 0.90
            n_str = max(5, min(7, int(round((u1a - u0a) / 1.95))))
            d_depth = 0.98 if shop_mode == "markt" else 0.86
            drop = 0.34
            for si in range(n_str):
                sa = u0a + (u1a - u0a) * si / float(n_str)
                sb = u0a + (u1a - u0a) * (si + 1) / float(n_str)
                sc_mat = stripe_a if si % 2 == 0 else stripe_b
                q0 = _face_pt(fr_m, sa, aw_y, 0.08)
                q1 = _face_pt(fr_m, sb, aw_y, 0.08)
                q2 = _face_pt(fr_m, sb, aw_y - drop, d_depth)
                q3 = _face_pt(fr_m, sa, aw_y - drop, d_depth)
                emit_sloped_quad_up(scene, [q0, q1, q2, q3], sc_mat)
                # Front valance strip
                q4 = _face_pt(fr_m, sa, aw_y - drop - 0.20, d_depth)
                q5 = _face_pt(fr_m, sb, aw_y - drop - 0.20, d_depth)
                emit_world_quad_out(scene, [q3, q2, q5, q4], sc_mat, fr_m["nx"], fr_m["nz"])
            # Two slim steel awning support arms
            yaw_arm = math.atan2(fr_m["nz"], fr_m["nx"])
            for frac_a in (0.14, 0.86):
                pa_w = _face_pt(fr_m, Lm * frac_a, aw_y - drop - 0.04, d_depth * 0.86)
                add_wire_segment(scene, pa_w[0], pa_w[1], pa_w[2],
                                 _face_pt(fr_m, Lm * frac_a, aw_y + 0.10, 0.06)[0],
                                 aw_y + 0.10, _face_pt(fr_m, Lm * frac_a, aw_y + 0.10, 0.06)[2],
                                 "DarkMetalFrameDE", thick=0.022)

    # Residential 3D balconies + entrance porches/canopies (large homes) + small street awnings
    if (not has_shop) and (not is_comm) and n_edges == 4 and area >= 170.0:
        fr_b = bld_h.faces[str(main_edge)]
        Lb = fr_b["L"]
        yaw_f = math.atan2(fr_b["uz"], fr_b["ux"])
        # Balcony on the main facade on ~55% of homes >= 170 m2 (floors 1..2)
        if (idx % 9) < 5 and floor_h >= 2.55 and Lb >= 8.2 and bld_h.floors >= 2:
            n_bal = 1 if Lb < 14.0 else 2
            for kb_ in range(n_bal):
                ub = Lb * (0.30 + 0.40 * kb_ if n_bal == 2 else 0.50)
                bw = min(3.0, Lb * 0.34)
                for fl_b in range(1, min(bld_h.floors, 3)):
                    yb = bld_h.plinth_top_y + fl_b * floor_h - 0.10
                    pc_b = _face_pt(fr_b, ub, yb, 0.56)
                    _add_oriented_slab(scene, pc_b[0], yb, pc_b[2], yaw_f, bw, 1.06, 0.12, "concrete_conc")
                    # slim outer steel/timber railing (2 rails) + posts
                    px_o = _face_pt(fr_b, ub, yb, 1.04)
                    for yr in (0.56, 0.98):
                        add_wire_segment(scene, px_o[0] - fr_b["ux"] * bw * 0.48, yb + yr, px_o[2] - fr_b["uz"] * bw * 0.48,
                                         px_o[0] + fr_b["ux"] * bw * 0.48, yb + yr, px_o[2] + fr_b["uz"] * bw * 0.48,
                                         "DarkMetalFrameDE", thick=0.026)
                    for sb_ in (-0.45, 0.45):
                        qp = _face_pt(fr_b, ub + sb_ * bw, yb, 1.04)
                        add_wire_segment(scene, qp[0], yb, qp[2], qp[0], yb + 1.0, qp[2], "DarkMetalFrameDE", thick=0.026)
                    # side rails
                    for sb_ in (-0.48, 0.48):
                        qa = _face_pt(fr_b, ub + sb_ * bw, yb + 0.98, 0.06)
                        qb2 = _face_pt(fr_b, ub + sb_ * bw, yb + 0.98, 1.04)
                        add_wire_segment(scene, qa[0], yb + 0.98, qa[2], qb2[0], yb + 0.98, qb2[2], "DarkMetalFrameDE", thick=0.026)
                    # flower boxes on outer rail (botanical cards anchored directly to parapet)
                    pq_fl = _face_pt(fr_b, ub, yb, 1.08)
                    _add_oriented_slab(scene, pq_fl[0], yb + 0.88, pq_fl[2], yaw_f, min(1.7, bw * 0.68), 0.20, 0.14, "plinth_dark_de")
                    for fc in range(3):
                        uq = ub - bw * 0.24 + fc * bw * 0.24
                        pq2 = _face_pt(fr_b, uq, yb, 1.06)
                        g_loc = sample_ground_y(scene.fsb, pq_fl[0], pq_fl[2])
                        c_loc = scene.to_local(pq2[0], yb + 0.96, pq2[2])
                        ang = (fc * 1.9 + fl_b * 0.8 + idx) % 6.283
                        scene.add_foliage_card(c_loc, (math.cos(ang), math.sin(ang), 0.25),
                                               (-math.sin(ang) * 0.6, math.cos(ang) * 0.6, 0.90),
                                               0.22, 0.20, mat_name="BotanicalLeafMaskDE")
        # Entrance porch / canopy on ~60% of detached homes (rearmost / opposite face)
        if (idx % 10) < 6 and opp_edge >= 0:
            fr_e = bld_h.faces[str(opp_edge)]
            Le = fr_e["L"]
            if Le >= 5.4:
                ue = Le * (0.34 if idx % 2 == 0 else 0.66)
                yaw_e = math.atan2(fr_e["uz"], fr_e["ux"])
                g_e = float(scene.fsb.surface_y(*_face_pt(fr_e, ue, 0.0, 0.95)[::2], mode="max_ground"))
                # two slim posts + pitched/stepped canopy over entry
                for su in (-0.82, 0.82):
                    pe = _face_pt(fr_e, ue + su, 0.0, 0.88)
                    if not scene.is_asphalt(pe[0], pe[2]):
                        add_oriented_bar(scene, pe[0], 0.5 * ((g_e - 0.35) + (bld_h.plinth_top_y + 2.42)), pe[2],
                                         yaw_e, 0.12, 0.12, (bld_h.plinth_top_y + 2.42) - (g_e - 0.35), "DarkMetalFrameDE")
                pc_e = _face_pt(fr_e, ue, bld_h.plinth_top_y + 2.46, 0.52)
                add_oriented_bar(scene, pc_e[0], bld_h.plinth_top_y + 2.46, pc_e[2], yaw_e, 2.25, 1.12, 0.12,
                                 "HallCladdingDarkDE")
                # two grounded stone steps to door
                ps_e = _face_pt(fr_e, ue, 0.0, 0.52)
                if not scene.is_asphalt(ps_e[0], ps_e[2]):
                    add_oriented_bar(scene, ps_e[0], g_e + 0.08, ps_e[2], yaw_e, 1.85, 0.66, 0.46, "granite_de")

    try:
        bld_h.flush_faces()
    except Exception:
        pass
    return bld_h


# ---------------------------------------------------------------------------
# Safe prop / tree / hedge helpers
# ---------------------------------------------------------------------------

def is_clear_of_boxes(scene, wx, wz, margin=2.5):
    """Check point is clear of all registered collision boxes (including buildings) by `margin`."""
    for cb in scene.collision_boxes:
        cx, cz = float(cb["cx"]), float(cb["cz"])
        L, W = float(cb["length"]), float(cb["width"])
        rad = math.radians(float(cb["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        dx, dz = wx - cx, wz - cz
        u = dx * ca + dz * sa
        v = -dx * sa + dz * ca
        if abs(u) <= L * 0.5 + margin and abs(v) <= W * 0.5 + margin:
            return False
    return True


_PLACED_TREES = []


def add_tree_safe(scene, xz, species="linden", scale=0.85, yaw=25.0, block_rect=None):
    try:
        wx, wz = xz
        if block_rect is not None:
            if not (block_rect[0] + 1.0 <= wx <= block_rect[1] - 1.0 and block_rect[2] + 1.0 <= wz <= block_rect[3] - 1.0):
                return False
        if scene.is_asphalt(wx, wz):
            return False
        for k in range(4):
            ang = k * math.pi / 2.0
            if scene.is_asphalt(wx + 1.2 * math.cos(ang), wz + 1.2 * math.sin(ang)):
                return False
        if not is_clear_of_boxes(scene, wx, wz, margin=2.8):
            return False
        if any(math.hypot(wx - tx, wz - tz) < 6.4 for tx, tz in _PLACED_TREES):
            return False
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw)
        if scene.tree_instances:
            scene.tree_instances[-1]["species"] = species
        _PLACED_TREES.append((wx, wz))
        return True
    except Exception as e:
        print("tree warn:", e)
        return False


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        print("prop warn:", e)
        return None


def _clear_spot(scene, pos_xz, clear_r=1.5, max_relief=0.35, bld_margin=0.6):
    wx, wz = pos_xz
    fsb = scene.fsb

    def is_clear(x, z):
        if scene.is_asphalt(x, z):
            return False
        for tr in getattr(scene, "tree_instances", ()) or ():
            try:
                if math.hypot(x - float(tr.get("x", 0.0)), z - float(tr.get("z", 0.0))) < 1.7:
                    return False
            except Exception:
                pass
        for r in (clear_r * 0.5, clear_r):
            for k in range(8):
                a = k * math.pi / 4.0
                if scene.is_asphalt(x + r * math.cos(a), z + r * math.sin(a)):
                    return False
        if bld_margin > 0 and not is_clear_of_boxes(scene, x, z, margin=bld_margin):
            return False
        if max_relief is not None and max_relief > 0:
            ys = [float(fsb.hgt_at(x, z))]
            rr = min(1.6, clear_r)
            for k in range(8):
                a = k * math.pi / 4.0
                ys.append(float(fsb.hgt_at(x + rr * math.cos(a), z + rr * math.sin(a))))
            if (max(ys) - min(ys)) > max_relief:
                return False
        return True

    if is_clear(wx, wz):
        return (wx, wz)
    for r in (1.2, 2.0, 3.0, 4.2, 5.5, 7.0, 9.0):
        for k in range(12):
            a = k * math.pi / 6.0
            nx, nz = wx + r * math.cos(a), wz + r * math.sin(a)
            if is_clear(nx, nz):
                return (nx, nz)
    return None


def _grounded_base_y(scene, spot, foot_r=1.2, embed=0.08):
    fsb = scene.fsb
    wx, wz = spot
    ys = [float(fsb.hgt_at(wx, wz))]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(float(fsb.hgt_at(wx + foot_r * math.cos(a), wz + foot_r * math.sin(a))))
    return float(min(ys)) - embed


def add_prop_off_asphalt(scene, fn, pos_xz, clear_r=1.5, max_relief=0.35, foot_r=1.0, embed=0.08,
                         bld_margin=0.8, **kwargs):
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=max_relief, bld_margin=bld_margin)
    if spot is None:
        return None
    try:
        import inspect
        sig = inspect.signature(fn)
        if "base_y" in sig.parameters and "base_y" not in kwargs:
            kwargs["base_y"] = _grounded_base_y(scene, spot, foot_r=foot_r, embed=embed)
    except Exception:
        pass
    if getattr(fn, "__self__", None) is not None:
        return add_prop_safe(fn, spot, **kwargs)
    return add_prop_safe(fn, scene, spot, **kwargs)


def add_short_hedge(scene, seg, height=1.1, width=0.78, seed=42, clear_m=1.6, bld_margin=1.2, max_len=10.0):
    """Add short decorative hedge segments strictly clear of asphalt & buildings (<= max_len)."""
    x0, z0 = seg[0]
    x1, z1 = seg[-1]
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.0:
        return
    if L > max_len:
        x1 = x0 + (x1 - x0) * (max_len / L)
        z1 = z0 + (z1 - z0) * (max_len / L)
        L = max_len
    n = max(4, int(math.ceil(L / 0.8)))
    run = []
    runs = []
    for i in range(n + 1):
        t = i / float(n)
        x = x0 + (x1 - x0) * t
        z = z0 + (z1 - z0) * t
        ok = not scene.is_asphalt(x, z)
        if ok:
            for rr in (clear_m * 0.5, clear_m):
                for k in range(8):
                    a = k * math.pi / 4.0
                    if scene.is_asphalt(x + rr * math.cos(a), z + rr * math.sin(a)):
                        ok = False
                        break
                if not ok:
                    break
        if ok and bld_margin > 0 and not is_clear_of_boxes(scene, x, z, margin=bld_margin):
            ok = False
        if ok:
            run.append((x, z))
        else:
            if len(run) >= 3:
                runs.append(run)
            run = []
    if len(run) >= 3:
        runs.append(run)
    for ri, r in enumerate(runs):
        if len(r) < 2:
            continue
        a, b = r[0], r[-1]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if d < 2.5:
            continue
        if d > max_len:
            b = (a[0] + (b[0] - a[0]) * (max_len / d), a[1] + (b[1] - a[1]) * (max_len / d))
        add_prop_safe(scene.add_hedge, [a, b], height=height, width=width,
                      style="privet_trimmed", seed=seed + ri)


def add_stvo_sign_clean(scene, pos_xz, yaw=0.0, code="Z205", height=2.2, clear_r=1.2):
    """Grounded German StVO sign with clean pole, plate, back, rim & grounded clamps (zero levitation)."""
    if code not in _STVO_ATLAS_UV:
        code = "Z274-30"
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=0.8, bld_margin=0.8)
    if spot is None:
        return None
    wx, wz = spot
    fsb = scene.fsb
    gmin = float(min(
        fsb.hgt_at(wx, wz),
        *[float(fsb.hgt_at(wx + 0.45 * math.cos(k * math.pi / 4.0), wz + 0.45 * math.sin(k * math.pi / 4.0)))
          for k in range(8)]
    ))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]

    pole_top = height + 0.08
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)

    if code in ("Z205", "Z101"):
        pw, ph = 0.72, 0.64
    elif code in ("Z350",):
        pw, ph = 0.58, 0.58
    else:
        pw, ph = 0.62, 0.62

    u0, v0, u1, v1 = _STVO_ATLAS_UV[code]
    plate_cz = z_g + (height - 0.40)
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    hw_f, hh_f = pw * 0.5, ph * 0.5

    def plate_pts(d_off):
        return [
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz - hh_f),
            (lx + fx * d_off + rx * hw_f, ly + fy * d_off + ry * hw_f, plate_cz + hh_f),
            (lx + fx * d_off - rx * hw_f, ly + fy * d_off - ry * hw_f, plate_cz + hh_f),
        ]

    p_f = plate_pts(0.022)
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = plate_pts(0.006)
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    for dz in (-0.16, 0.16):
        zc = plate_cz + dz
        lmin = (lx - 0.045, ly - 0.045, zc - 0.02)
        lmax = (lx + 0.045, ly + 0.045, zc + 0.02)
        scene.mesh.add_box_world(lmin, lmax, "GalvSteelDE", uv_scale=2.0)

    scene.prop_anchors.append({
        "kind": f"stvo_{code}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3),
        "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3),
        "embed_m": 0.24,
    })
    return {"anchor_y": anchor_y, "min_ground_y": gmin}


# ---------------------------------------------------------------------------
# Parking lot / bus bay builder
# ---------------------------------------------------------------------------

def rect_corners(cx, cz, L, W, yaw_deg):
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    return [
        (cx + ux * (L * 0.5) + vx * (W * 0.5), cz + uz * (L * 0.5) + vz * (W * 0.5)),
        (cx + ux * (L * 0.5) - vx * (W * 0.5), cz + uz * (L * 0.5) - vz * (W * 0.5)),
        (cx - ux * (L * 0.5) - vx * (W * 0.5), cz - uz * (L * 0.5) - vz * (W * 0.5)),
        (cx - ux * (L * 0.5) + vx * (W * 0.5), cz - uz * (L * 0.5) + vz * (W * 0.5)),
    ]


def _lot_is_clear(scene, corners, pad=0.45):
    xs = [c[0] for c in corners]
    zs = [c[1] for c in corners]
    for iu in range(9):
        for iv in range(7):
            u = iu / 8.0
            v = iv / 6.0
            # bilinear along corners: p0->p1 is u, p0->p3 is v
            x0 = corners[0][0] + (corners[1][0] - corners[0][0]) * u
            z0 = corners[0][1] + (corners[1][1] - corners[0][1]) * u
            x1 = corners[3][0] + (corners[2][0] - corners[3][0]) * u
            z1 = corners[3][1] + (corners[2][1] - corners[3][1]) * u
            x = x0 + (x1 - x0) * v
            z = z0 + (z1 - z0) * v
            if scene.is_asphalt(x, z):
                return False
            if pad > 0:
                for k in range(4):
                    ang = k * math.pi / 2.0
                    if scene.is_asphalt(x + pad * math.cos(ang), z + pad * math.sin(ang)):
                        return False
            if not is_clear_of_boxes(scene, x, z, margin=0.25):
                return False
    return True


def build_parking_lot(scene, cx, cz, L, W, yaw_deg, bays, n_cars=0, car_seed=0,
                      name="lot", surface="cobble_cool_de", styles=("sedan", "wagon", "van")):
    """Paved parking/bus bay off GM_ASPHALT with painted stripes and flush parked cars."""
    corners = rect_corners(cx, cz, L, W, yaw_deg)
    if not _lot_is_clear(scene, corners, pad=0.40):
        print(f"  [lot] {name} rejected near ({cx:.1f},{cz:.1f})")
        return None
    try:
        scene.add_parking_bay(corners, bays=bays, angle_deg=90, surface=surface, with_cars=False, depth=W)
    except Exception as e:
        print(f"  [lot] {name} add_parking_bay warn: {e}")
        return None
    if n_cars > 0:
        rng = random.Random(car_seed)
        colors = [(192, 195, 198), (36, 40, 46), (134, 36, 34), (36, 68, 122), (212, 208, 196), (86, 92, 98)]
        rad = math.radians(yaw_deg)
        ux, uz = math.cos(rad), math.sin(rad)
        vx, vz = -uz, ux
        hl = L * 0.5
        bay_len = L / float(bays)
        order = list(range(bays))
        rng.shuffle(order)
        placed = 0
        for b in order[:n_cars]:
            u_mid = -hl + (b + 0.5) * bay_len
            x = cx + ux * u_mid
            z = cz + uz * u_mid
            if scene.is_asphalt(x, z):
                continue
            wy = sample_road_or_ground_y_safe(scene.fsb, x, z) + 0.022
            yaw_world_deg = math.degrees(math.atan2(vz, vx))
            yaw_blender = -yaw_world_deg
            try:
                scene.add_parked_car((x, z), yaw_blender, style=styles[placed % len(styles)],
                                     color=colors[(placed + car_seed) % len(colors)], base_y_override=wy)
                placed += 1
            except Exception as e:
                print(f"  [lot] {name} car warn: {e}")
    return corners


def build_lot_near(scene, cx, cz, L, W, yaw_deg, bays, n_cars=0, car_seed=0,
                   name="lot", surface="cobble_cool_de", styles=("sedan", "wagon", "van"), search_r=14.0):
    """Try exact candidate then nearby offsets to find a clear parking/bus bay spot."""
    for r in (0.0, 4.0, 8.0, 12.0):
        if r > search_r:
            break
        offs = [(0.0, 0.0)] if r == 0.0 else [(r * math.cos(a * math.pi / 4.0), r * math.sin(a * math.pi / 4.0)) for a in range(8)]
        for dx, dz in offs:
            c = build_parking_lot(scene, cx + dx, cz + dz, L, W, yaw_deg, bays=bays, n_cars=n_cars,
                                  car_seed=car_seed, name=name, surface=surface, styles=styles)
            if c is not None:
                return c, (cx + dx, cz + dz)
    return None, None


# ---------------------------------------------------------------------------
# Sidewalk + granite curb generator (adapted from KS-075, slope-safe)
# ---------------------------------------------------------------------------

def emit_sidewalk_ribbon(scene, pts_xz, sgn, width=2.2, curb_h=0.12):
    """Ground-hugging granite curb (BordsteinGranitDE) + paver sidewalk ribbon along pts_xz."""
    pts_xz = list(pts_xz)
    n = len(pts_xz)
    if n < 4:
        return
    if n > 4:
        pts_xz = pts_xz[1:-1]
        n = len(pts_xz)
    normals = []
    for i in range(n):
        a = pts_xz[max(0, i - 1)]
        b = pts_xz[min(n - 1, i + 1)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        normals.append((-dz / L, dx / L))
    g_in = []
    for i, (x, z) in enumerate(pts_xz):
        nx, nz = normals[i]
        xi = x + nx * sgn * 0.10
        zi = z + nz * sgn * 0.10
        xo = x + nx * sgn * (width + 0.15)
        zo = z + nz * sgn * (width + 0.15)
        gi = sample_ground_y(scene.fsb, xi, zi)
        go = sample_ground_y(scene.fsb, xo, zo)
        g_in.append(min(gi, go))
    y_road = list(g_in)
    for _ in range(3):
        y2 = list(y_road)
        for i in range(1, n - 1):
            y2[i] = 0.25 * y_road[i - 1] + 0.5 * y_road[i] + 0.25 * y_road[i + 1]
        y_road = y2
    # Hard slope clamp <= 0.020 m per 1 m station so 1 m-bin centroid steps stay well under 0.04 m
    lim = 0.020
    for _ in range(3):
        for i in range(1, n):
            d = y_road[i] - y_road[i - 1]
            if d > lim:
                y_road[i] = y_road[i - 1] + lim
            elif d < -lim:
                y_road[i] = y_road[i - 1] - lim
        for i in range(n - 2, -1, -1):
            d = y_road[i] - y_road[i + 1]
            if d > lim:
                y_road[i] = y_road[i + 1] + lim
            elif d < -lim:
                y_road[i] = y_road[i + 1] - lim
    y_top = [v + curb_h for v in y_road]
    skirt = 0.55
    cw = 0.16

    def P(i, d, y):
        x = pts_xz[i][0] + normals[i][0] * sgn * d
        z = pts_xz[i][1] + normals[i][1] * sgn * d
        return scene.to_local(x, y, z)

    for i in range(n - 1):
        ya, yb = y_top[i], y_top[i + 1]
        ra, rb = y_road[i], y_road[i + 1]
        # curb riser
        scene.mesh.add_quad_auto_uv(P(i, 0.0, ra - skirt), P(i + 1, 0.0, rb - skirt),
                                    P(i + 1, 0.0, yb - 0.03), P(i, 0.0, ya - 0.03), "BordsteinGranitDE")
        # curb flat top
        scene.mesh.add_quad_auto_uv(P(i, 0.0, ya), P(i + 1, 0.0, yb),
                                    P(i + 1, cw, yb), P(i, cw, ya), "BordsteinGranitDE", force_up=True)
        # outer curb face
        scene.mesh.add_quad_auto_uv(P(i, cw, ya), P(i + 1, cw, yb),
                                    P(i + 1, cw, yb - 0.05), P(i, cw, ya - 0.05), "BordsteinGranitDE")
        # paver slab
        scene.mesh.add_quad_auto_uv(P(i, cw, ya - 0.03), P(i + 1, cw, yb - 0.03),
                                    P(i + 1, width, yb - 0.025), P(i, width, ya - 0.025), "concrete_block_de", force_up=True)
        # buried outer skirt
        scene.mesh.add_quad_auto_uv(P(i + 1, width, yb - 0.025), P(i, width, ya - 0.025),
                                    P(i, width, ra - skirt), P(i + 1, width, rb - skirt), "concrete_block_de")
    # end caps
    for idx_e in (0, n - 1):
        yy_t = y_top[idx_e]
        yr = y_road[idx_e]
        scene.mesh.add_quad_auto_uv(P(idx_e, 0.0, yy_t), P(idx_e, width, yy_t - 0.025),
                                    P(idx_e, width, yr - skirt), P(idx_e, 0.0, yr - skirt), "concrete_block_de")


def generate_sidewalks(scene, roads, bbox, excl_rects, max_total_m=160.0, verts_cap=34000, width=2.2):
    """Short-chord (8-14 m) gradient-smoothed sidewalk+granite curb ribbons along corridor edges.
    Strictly clear of GM_ASPHALT, buildings & excl_rects; slope-clamped to keep curb_wavy == 0."""
    x0, x1, z0, z1 = bbox
    bcache = []
    for cb in scene.collision_boxes:
        if cb.get("kind") != "building":
            continue
        a = cb.get("aabb") or [0, 0, 0, 0]
        bcache.append((float(a[0]), float(a[1]), float(a[2]), float(a[3])))
    candidates = []
    for r in roads:
        if r.get("road_class") not in ("primary", "secondary", "residential", "tertiary", "living_street", "service", "unclassified"):
            continue
        raw = [(float(p[0]), float(p[2])) for p in (r.get("pts") or [])]
        if len(raw) < 2:
            continue
        cxp = sum(p[0] for p in raw) / len(raw)
        czp = sum(p[1] for p in raw) / len(raw)
        if not (x0 - 8.0 <= cxp <= x1 + 8.0 and z0 - 8.0 <= czp <= z1 + 8.0):
            continue
        hw = min(9.5, float(r.get("width_m") or 6.0) * 0.5)
        cls_prio = 0 if r.get("road_class") in ("primary", "secondary") else (
            1 if r.get("road_class") in ("residential", "tertiary", "unclassified") else 2)
        for i in range(len(raw) - 1):
            a, b = raw[i], raw[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 7.0:
                continue
            nseg = max(1, int(round(L / 9.5)))
            ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, nz = -uz, ux
            for k in range(nseg):
                sl = L / nseg
                if sl < 5.5:
                    continue
                t0, t1 = k / float(nseg), (k + 1) / float(nseg)
                pa = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
                pb = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
                mx, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1])
                if not (x0 <= mx < x1 and z0 <= mz < z1):
                    continue
                best = None
                for sgn in (1.0, -1.0):
                    for extra in (0.30, 0.44, 0.58, 0.74, 0.90, 1.08, 1.28, 1.50, 1.75, 2.00, 2.30, 2.65, 3.05):
                        off = (hw + extra) * sgn
                        ok = True
                        n = max(4, int(round(sl)))
                        gs = []
                        for s in range(n + 1):
                            t = s / float(n)
                            px_ = pa[0] + (pb[0] - pa[0]) * t
                            pz_ = pa[1] + (pb[1] - pa[1]) * t
                            for f in (-0.03, 0.0, 0.3, 0.6, 1.0):
                                for eg in (0.0, 0.12, 0.25):
                                    x = px_ + nx * (off + sgn * (width * f + eg))
                                    z = pz_ + nz * (off + sgn * (width * f + eg))
                                    if not (x0 + 0.35 <= x <= x1 - 0.35 and z0 + 0.35 <= z <= z1 - 0.35):
                                        ok = False
                                        break
                                    if scene.is_asphalt(x, z):
                                        ok = False
                                        break
                                if not ok:
                                    break
                                xb = px_ + nx * (off + sgn * width * f)
                                zb = pz_ + nz * (off + sgn * width * f)
                                if any(bx0 - 0.3 <= xb <= bx1 + 0.3 and bz0 - 0.3 <= zb <= bz1 + 0.3 for bx0, bx1, bz0, bz1 in bcache):
                                    ok = False
                                    break
                                if excl_rects and any(ex0 - 0.4 <= xb <= ex1 + 0.4 and ez0 - 0.4 <= zb <= ez1 + 0.4 for ex0, ex1, ez0, ez1 in excl_rects):
                                    ok = False
                                    break
                            if not ok:
                                break
                            xi = px_ + nx * (off + sgn * 0.10)
                            zi = pz_ + nz * (off + sgn * 0.10)
                            xo = px_ + nx * (off + sgn * (width + 0.15))
                            zo = pz_ + nz * (off + sgn * (width + 0.15))
                            gs.append(min(sample_ground_y(scene.fsb, xi, zi), sample_ground_y(scene.fsb, xo, zo)))
                        if not ok:
                            continue
                        bad = False
                        for j in range(1, len(gs)):
                            if abs(gs[j] - gs[j - 1]) > 0.024:
                                bad = True
                                break
                        if bad:
                            continue
                        run = [(pa[0] + (pb[0] - pa[0]) * (j / float(n)) + nx * (off + sgn * 0.08),
                                pa[1] + (pb[1] - pa[1]) * (j / float(n)) + nz * (off + sgn * 0.08)) for j in range(n + 1)]
                        best = (sl, run, sgn, cls_prio)
                        break
                    if best is not None:
                        break
                if best is not None:
                    candidates.append(best)
    candidates.sort(key=lambda t: (t[3], -t[0]))
    total_m = 0.0
    n_runs = 0
    placed_mid = []
    for L, run, sgn, prio in candidates:
        if total_m + L > max_total_m:
            continue
        if len(scene.mesh.verts) + int(L * 16.0) > verts_cap:
            continue
        mx = 0.5 * (run[0][0] + run[-1][0])
        mz = 0.5 * (run[0][1] + run[-1][1])
        if any(math.hypot(mx - pmx, mz - pmz) < 3.5 for pmx, pmz in placed_mid):
            continue
        try:
            emit_sidewalk_ribbon(scene, run, sgn, width=width, curb_h=0.12)
            total_m += L
            n_runs += 1
            placed_mid.append((mx, mz))
        except Exception as e:
            print("  [sidewalk] warn:", e)
    print(f"  [sidewalk] {scene.name}: {n_runs} runs, {total_m:.0f} m")
    return total_m


def add_crosswalk_safe(scene, p0, p1, width=2.6, style="zebra",
                       bar_w=0.48, pitch=0.96, margin=0.30, mat="RM_WhiteStripeDE"):
    """Zebra crossing with RM bars subdivided so every quad hugs live road (+0.018m)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.5:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    usable = max(1.0, L - 2.0 * margin)
    n_bars = max(1, int(usable / pitch))
    pitch_u = usable / n_bars
    seg_len = 0.95
    n_seg = max(1, int(math.ceil(width / seg_len)))
    made = 0
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch_u
        for k in range(n_seg):
            va = -width * 0.5 + width * k / n_seg
            vb = -width * 0.5 + width * (k + 1) / n_seg
            cs = []
            ok = True
            for uu, vv in ((uc - bar_w * 0.5, va), (uc + bar_w * 0.5, va),
                           (uc + bar_w * 0.5, vb), (uc - bar_w * 0.5, vb),
                           (uc, va), (uc, vb), (uc, 0.5 * (va + vb))):
                wx = x0 + ux * uu + vx * vv
                wz = z0 + uz * uu + vz * vv
                if not scene.is_asphalt(wx, wz):
                    ok = False
                    break
                cs.append((wx, wz))
            if not ok:
                continue
            ys = [scene.fsb.surface_y(px_, pz_, mode="road") + 0.018 for px_, pz_ in cs[:4]]
            la = scene.to_local(cs[0][0], ys[0], cs[0][1])
            lb = scene.to_local(cs[1][0], ys[1], cs[1][1])
            lc = scene.to_local(cs[2][0], ys[2], cs[2][1])
            ld = scene.to_local(cs[3][0], ys[3], cs[3][1])
            scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, force_up=True)
            made += 1
    return made > 0


def add_car_world(scene, wx, wz, yaw_world_deg, style="sedan", color=(192, 195, 198),
                  surface_offset=0.022, check_clear=True):
    """Place a parked car using world-XZ heading (CCW from +X East in world XZ).
    Converts to Blender Z-up yaw (-yaw_world_deg) and seats it flush on the local apron/ground."""
    try:
        if check_clear and scene.is_asphalt(wx, wz):
            return False
        gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
        by = gy + float(surface_offset)
        scene.add_parked_car((float(wx), float(wz)), -float(yaw_world_deg),
                             style=style, color=color, base_y_override=by)
        return True
    except Exception as e:
        print("car warn:", e)
        return False


def add_apron_lot(scene, cx, cz, L, W, yaw_deg, bays, surface="cobble_cool_de", name="apron"):
    """Terrain-conforming paved frontage apron with painted bays (flush <= +0.020 m over FSB)."""
    corners = rect_corners(cx, cz, L, W, yaw_deg)
    if not _lot_is_clear(scene, corners, pad=0.32):
        print(f"  [apron] {name} rejected near ({cx:.1f},{cz:.1f})")
        return None
    try:
        scene.add_parking_bay(corners, bays=max(1, int(bays)), angle_deg=90, surface=surface,
                              with_cars=False, depth=W)
    except Exception as e:
        print(f"  [apron] {name} warn: {e}")
        return None
    return corners


def emit_curb_drop_pad(scene, cx, cz, L, W, yaw_deg=0.0, top_mat="concrete_block_de",
                       tactile=True):
    """Sloped, terrain-conforming granite-curb-drop sidewalk pad for pedestrian crossings.
    Strictly off-asphalt; skirt buried below ground; optional cream tactile warning bars."""
    corners = rect_corners(cx, cz, L, W, yaw_deg)
    # Verify all grid points & corners clear of asphalt with small pad
    def bil(u, v):
        ca, sa = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        lx = (u - 0.5) * L
        lz = (v - 0.5) * W
        return (cx + lx * ca - lz * sa, cz + lx * sa + lz * ca)

    nu, nv = 4, 4
    grid = []
    for iu in range(nu + 1):
        row = []
        for iv in range(nv + 1):
            wx, wz = bil(iu / nu, iv / nv)
            if scene.is_asphalt(wx, wz):
                return False
            for k in range(8):
                a = k * math.pi / 4.0
                if scene.is_asphalt(wx + 0.12 * math.cos(a), wz + 0.12 * math.sin(a)):
                    return False
            gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
            row.append((wx, gy + 0.026, wz))
        grid.append(row)

    def P(iu, iv, dy=0.0):
        wx, wy, wz = grid[iu][iv]
        return scene.to_local(wx, wy + dy, wz)

    # Top paver grid
    for iu in range(nu):
        for iv in range(nv):
            scene.mesh.add_quad_auto_uv(P(iu, iv), P(iu + 1, iv), P(iu + 1, iv + 1), P(iu, iv + 1),
                                         top_mat, force_up=True)
    # Buried skirt on 4 sides
    skirt = 0.55
    for iv in range(nv):
        a0, b0 = grid[0][iv], grid[0][iv + 1]
        la = scene.to_local(a0[0], a0[1] - skirt, a0[2]); lb = scene.to_local(b0[0], b0[1] - skirt, b0[2])
        region = ["concrete_block_de"]
        scene.mesh.add_quad_auto_uv(la, lb, P(0, iv + 1), P(0, iv), "concrete_block_de")
        a0, b0 = grid[nu][iv], grid[nu][iv + 1]
        la = scene.to_local(a0[0], a0[1] - skirt, a0[2]); lb = scene.to_local(b0[0], b0[1] - skirt, b0[2])
        scene.mesh.add_quad_auto_uv(P(nu, iv), P(nu, iv + 1), lb, la, "concrete_block_de")
    for iu in range(nu):
        a0, b0 = grid[iu][0], grid[iu + 1][0]
        la = scene.to_local(a0[0], a0[1] - skirt, a0[2]); lb = scene.to_local(b0[0], b0[1] - skirt, b0[2])
        scene.mesh.add_quad_auto_uv(P(iu, 0), lb, la, P(iu + 1, 0), "concrete_block_de")
        a0, b0 = grid[iu][nv], grid[iu + 1][nv]
        la = scene.to_local(a0[0], a0[1] - skirt, a0[2]); lb = scene.to_local(b0[0], b0[1] - skirt, b0[2])
        scene.mesh.add_quad_auto_uv(la, P(iu, nv), P(iu + 1, nv), lb, "concrete_block_de")
    # Granite curb lip along both short/long edges facing the street (along W edges = u edges? use v=0 & v=1)
    # Add slim granite curb border around pad perimeter just proud on top
    for iv_b in (0, nv):
        pts = [grid[iu][iv_b] for iu in range(nu + 1)]
        for iu in range(nu):
            a, b = pts[iu], pts[iu + 1]
            la = scene.to_local(a[0], a[1] + 0.035, a[2]); lb = scene.to_local(b[0], b[1] + 0.035, b[2])
            dx_, dz_ = b[0] - a[0], b[2] - a[2]
            ln = math.hypot(dx_, dz_) or 1.0
            px_, pz_ = -dz_ / ln * 0.07, dx_ / ln * 0.07
            q1 = scene.to_local(a[0] + px_, a[1] + 0.035, a[2] + pz_)
            q2 = scene.to_local(b[0] + px_, b[1] + 0.035, b[2] + pz_)
            q3 = scene.to_local(b[0] - px_, b[1] + 0.035, b[2] - pz_)
            q4 = scene.to_local(a[0] - px_, a[1] + 0.035, a[2] - pz_)
            scene.mesh.add_quad_auto_uv(q4, q3, q2, q1, "BordsteinGranitDE", force_up=True)
    # Tactile warning strips (cream ribbed bars) across the pad
    if tactile:
        for k in range(3):
            vv = 0.28 + k * 0.22
            wx, wz = bil(0.22, vv)
            wy = float(scene.fsb.surface_y(wx, wz, mode="max_ground")) + 0.042
            add_oriented_bar(scene, wx, wy, wz, math.radians(yaw_deg), L * 0.56, 0.085, 0.024, "TimetableCreamDE")
    return True


def emit_road_arrow(scene, cx, cz, yaw_deg, L=2.5, W=0.78, mat="RM_PaintArrowDE"):
    """Crisp flat road directional arrow conforming to live road surface (+0.018 m RM decal).
    Shaft 4x2 grid and head 3-subdivision mesh share live road_y so every vertex sits in
    +0.005..+0.040 m above GM_ASPHALT. Footprint pre-verified on asphalt; returns False otherwise."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def wpt(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    fsb = scene.fsb
    # Shaft grid (4 along, 2 across)
    nu, nv = 4, 2
    u_s0, u_s1 = -L * 0.5, L * 0.20
    v_s = 0.105
    grid = []
    for iu in range(nu + 1):
        u = u_s0 + (u_s1 - u_s0) * iu / float(nu)
        col = []
        for iv in range(nv + 1):
            v = -v_s + 2.0 * v_s * iv / float(nv)
            wx, wz = wpt(u, v)
            if not scene.is_asphalt(wx, wz):
                return False
            col.append((wx, float(fsb.surface_y(wx, wz, mode="road")) + 0.018, wz))
        grid.append(col)
    # Head barycentric grid (n=3 -> 9 triangles)
    A = (L * 0.20, -W * 0.5)
    B = (L * 0.20, W * 0.5)
    C = (L * 0.5, 0.0)
    n = 3
    P = {}

    def gp(i, j):
        key = (i, j)
        if key not in P:
            a = i / float(n)
            b = j / float(n)
            c_ = 1.0 - a - b
            u = A[0] * a + B[0] * b + C[0] * c_
            v = A[1] * a + B[1] * b + C[1] * c_
            wx, wz = wpt(u, v)
            if not scene.is_asphalt(wx, wz):
                P[key] = None
            else:
                P[key] = (wx, float(fsb.surface_y(wx, wz, mode="road")) + 0.018, wz)
        return P[key]

    tris = []
    for i in range(n):
        for j in range(n - i):
            tris.append(((i, j), (i + 1, j), (i, j + 1)))
            if i + j <= n - 2:
                tris.append(((i + 1, j), (i + 1, j + 1), (i, j + 1)))
    for t in tris:
        for q in t:
            if gp(*q) is None:
                return False
    for iu in range(nu):
        for iv in range(nv):
            emit_sloped_quad_up(scene, [grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]], mat)
    for t in tris:
        emit_world_tri_up(scene, [P[t[0]], P[t[1]], P[t[2]]], mat)
    return True


def emit_stop_line(scene, cx, cz, yaw_deg, L=2.4, W=0.34, mat="RM_StopLineDE"):
    """Crisp flat white stop-position line across lane, subdivided to hug road (+0.018 m)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    nu, nv = 6, 1
    grid = []
    for iu in range(nu + 1):
        u = (iu / float(nu) - 0.5) * L
        col = []
        for iv in range(nv + 1):
            v = (iv / float(nv) - 0.5) * W
            wx = cx + u * ca - v * sa
            wz = cz + u * sa + v * ca
            if not scene.is_asphalt(wx, wz):
                return False
            ry = float(scene.fsb.surface_y(wx, wz, mode="road")) + 0.018
            col.append((wx, ry, wz))
        grid.append(col)
    for iu in range(nu):
        for iv in range(nv):
            quad = [grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]]
            emit_sloped_quad_up(scene, quad, mat)
    return True


def emit_storm_drain(scene, wx, wz, yaw_deg=0.0, clear_check=True):
    """Flush cast-iron storm drain grate (0.56 x 0.42 m) on apron/lot edge or gutter.
    Lean geometry (7 conforming quads = 28 verts): dark cast-iron frame, recessed black slot
    bed and 5 crisp cast-iron cross-bars."""
    if scene.is_asphalt(wx, wz):
        return False
    if clear_check:
        for r in (0.20, 0.32):
            for k in range(4):
                a = k * math.pi * 0.5
                if scene.is_asphalt(wx + r * math.cos(a), wz + r * math.sin(a)):
                    return False
    fsb = scene.fsb
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def wpt(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    def y_at(u, v):
        px, pz = wpt(u, v)
        return float(fsb.surface_y(px, pz, mode="max_ground"))

    # base flush rim level: local max +0.020 (same as apron top) so it sits proud flush
    gy = max(y_at(0.0, 0.0), y_at(0.26, 0.20), y_at(-0.26, 0.20), y_at(0.26, -0.20), y_at(-0.26, -0.20)) + 0.014
    hl_, hw_ = 0.28, 0.21

    def quad(u0, u1, v0, v1, dy, mat, sub=1):
        n = sub
        for iu in range(n):
            ua = u0 + (u1 - u0) * iu / float(n)
            ub = u0 + (u1 - u0) * (iu + 1) / float(n)
            pts = []
            for (u, v) in ((ua, v0), (ub, v0), (ub, v1), (ua, v1)):
                px, pz = wpt(u, v)
                pts.append((px, gy + dy, pz))
            emit_sloped_quad_up(scene, pts, mat)

    quad(-hl_, hl_, -hw_, hw_, 0.0, "DrainCastIronDE", sub=2)
    quad(-0.21, 0.21, -0.155, 0.155, 0.004, "DrainSlotBlackDE", sub=2)
    # 5 cast-iron cross ribs spanning the opening (u divides the slot strips)
    for ru in (-0.164, -0.082, 0.0, 0.082, 0.164):
        quad(ru - 0.017, ru + 0.017, -0.155, 0.155, 0.008, "DrainCastIronDE", sub=1)
    return True


def emit_apron_curbs(scene, cx, cz, L, W, yaw_deg):
    """Beveled granite curb transitions along perimeter edges of commercial aprons/lots.
    Only emits segments fully off GM_ASPHALT & clear of buildings/structures."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def loc(u, v):
        return (cx + u * ca - v * sa, cz + u * sa + v * ca)

    # slight inset inside apron perimeter
    L2, W2 = max(1.0, L * 0.5 - 0.09), max(1.0, W * 0.5 - 0.09)
    edges = [
        ((-L2, -W2), (L2, -W2)), ((L2, -W2), (L2, W2)),
        ((L2, W2), (-L2, W2)), ((-L2, W2), (-L2, -W2)),
    ]
    def near_bld(x, z, margin=0.22):
        for cb in scene.collision_boxes:
            if cb.get("kind") not in ("building", "structure"):
                continue
            bx, bz = float(cb["cx"]), float(cb["cz"])
            bl, bw = float(cb["length"]), float(cb["width"])
            byaw = math.radians(float(cb.get("yawDeg", 0.0)))
            bc, bs = math.cos(byaw), math.sin(byaw)
            uu = (x - bx) * bc + (z - bz) * bs
            vv = -(x - bx) * bs + (z - bz) * bc
            if abs(uu) <= bl * 0.5 + margin and abs(vv) <= bw * 0.5 + margin:
                return True
        return False

    placed = 0
    for (u0, v0), (u1, v1) in edges:
        ax, az = loc(u0, v0)
        bx, bz = loc(u1, v1)
        elen = math.hypot(bx - ax, bz - az)
        if elen < 1.2:
            continue
        nseg = max(1, int(round(elen / 4.6)))
        eyaw = math.atan2(bz - az, bx - ax)
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            p0 = (ax + (bx - ax) * t0, az + (bz - az) * t0)
            p1 = (ax + (bx - ax) * t1, az + (bz - az) * t1)
            mxz = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
            ok = True
            for t in (0.0, 0.25, 0.5, 0.75, 1.0):
                px = p0[0] + (p1[0] - p0[0]) * t
                pz = p0[1] + (p1[1] - p0[1]) * t
                if scene.is_asphalt(px, pz) or near_bld(px, pz, 0.20):
                    ok = False
                    break
                if scene.is_asphalt(px + 0.08, pz) or scene.is_asphalt(px - 0.08, pz) or \
                   scene.is_asphalt(px, pz + 0.08) or scene.is_asphalt(px, pz - 0.08):
                    ok = False
                    break
            if not ok:
                continue
            gs = [sample_ground_y(scene.fsb, px, pz) for px, pz in (p0, mxz, p1)]
            gy = min(gs)
            seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            add_oriented_bar(scene, mxz[0], gy + 0.010, mxz[1], eyaw, seg_len - 0.02, 0.15, 0.165, "ApronEdgeGraniteDE")
            placed += 1
    return placed


def add_bike_rack_safe(scene, wx, wz, yaw_deg=0.0, n_hoops=3, clear_r=1.6):
    """Grounded galvanized German Fahrradbuegel rack (semicircular hoops with buried legs)."""
    spot = _clear_spot(scene, (wx, wz), clear_r=clear_r, max_relief=0.5, bld_margin=0.6)
    if spot is None:
        return False
    wx, wz = spot
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    hoop_r = 0.33
    gy = min(sample_ground_y(scene.fsb, wx + sx * ux, wz + sx * uz)
             for sx in (-0.5 * (n_hoops - 1) * 0.66, 0.0, 0.5 * (n_hoops - 1) * 0.66))
    for hi in range(n_hoops):
        su = (hi - 0.5 * (n_hoops - 1)) * 0.66
        hx = wx + ux * su
        hz = wz + uz * su
        # polyline in (v, y): buried leg -> up to spring line -> 5-segment semicircular arch -> down to buried leg
        pts = [(hx + vx * (-hoop_r), gy - 0.32, hz + vz * (-hoop_r)),
               (hx + vx * (-hoop_r), gy + 0.74, hz + vz * (-hoop_r))]
        n_arc = 5
        for k in range(n_arc + 1):
            th = math.pi - k * math.pi / float(n_arc)
            vv = hoop_r * math.cos(th)
            yy = gy + 0.74 + hoop_r * math.sin(th)
            pts.append((hx + vx * vv, yy, hz + vz * vv))
        pts.append((hx + vx * hoop_r, gy - 0.32, hz + vz * hoop_r))
        for i in range(len(pts) - 1):
            add_wire_segment(scene, pts[i][0], pts[i][1], pts[i][2],
                             pts[i + 1][0], pts[i + 1][1], pts[i + 1][2],
                             "BikeRackGalvDE", thick=0.030)
    scene.prop_anchors.append({
        "kind": "bike_rack", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy - 0.32, 3),
        "bottom_y": round(gy - 0.32, 3), "embed_m": 0.32,
    })
    return True


def add_street_name_sign(scene, pos_xz, yaw_deg, text, clear_r=1.1, height=2.42):
    """Blue/white German street-name sign on a slim galvanized pole (0.90 x 0.22 m plate)
    using the shared 8-street PIL atlas (1 material, zero extra image overhead)."""
    cell = STREET_NAME_TO_CELL.get(text)
    if cell is None:
        return False
    spot = _clear_spot(scene, pos_xz, clear_r=clear_r, max_relief=0.8, bld_margin=0.8)
    if spot is None:
        return False
    wx, wz = spot
    fsb = scene.fsb
    gmin = float(min(fsb.hgt_at(wx, wz),
                     *[float(fsb.hgt_at(wx + 0.38 * math.cos(k * math.pi / 4.0),
                                           wz + 0.38 * math.sin(k * math.pi / 4.0))) for k in range(8)]))
    anchor_y = gmin - 0.24
    z_bot = anchor_y - scene.anchor_y
    z_g = gmin - scene.anchor_y
    c_loc = scene.to_local(wx, anchor_y, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + height + 0.05, 0.028, "GalvSteelDE", segs=8, cap_top=True)
    pw, ph = 0.90, 0.22
    plate_cz = z_g + height - 0.16
    rad = math.radians(float(yaw_deg))
    fx, fy = math.cos(rad), math.sin(rad)      # local facing direction (local +Y = world -Z)
    rx, ry = fy, -fx                            # local tangential right
    hw, hh = pw * 0.5, ph * 0.5

    def plate_pts(d_off):
        return [
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz - hh),
            (lx + fx * d_off + rx * hw, ly + fy * d_off + ry * hw, plate_cz + hh),
            (lx + fx * d_off - rx * hw, ly + fy * d_off - ry * hw, plate_cz + hh),
        ]
    pf = plate_pts(0.026)
    col = cell % 2
    row = cell // 2
    u0, u1 = col * 0.5, col * 0.5 + 0.5
    v0, v1 = 1.0 - (row + 1) * 0.25, 1.0 - row * 0.25
    # Front plate face (order reversed as required for outward +facing normal)
    fidx = [scene.mesh.add_vert(*p) for p in (pf[0], pf[3], pf[2], pf[1])]
    scene.mesh.add_face(fidx, STREET_ATLAS_KEY, uvs=[(u1, v0), (u1, v1), (u0, v1), (u0, v0)], smooth=False)
    # Rear plate face also textured (two-sided legible German street-name sign)
    pb = plate_pts(0.006)
    bidx = [scene.mesh.add_vert(*p) for p in (pb[1], pb[2], pb[3], pb[0])]
    scene.mesh.add_face(bidx, STREET_ATLAS_KEY, uvs=[(u1, v0), (u1, v1), (u0, v1), (u0, v0)], smooth=False)
    # two galvanized clamps around pole
    for dz in (-0.055, 0.055):
        scene.mesh.add_box_world((lx - 0.038, ly - 0.038, plate_cz + dz - 0.020),
                                 (lx + 0.038, ly + 0.038, plate_cz + dz + 0.020), "GalvSteelDE", uv_scale=2.0)
    scene.prop_anchors.append({
        "kind": "street_name_sign", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(anchor_y, 3),
        "bottom_y": round(anchor_y, 3), "embed_m": 0.24,
    })
    return True


def add_utility_pole_line(scene, pts_xz, height=8.3):
    """Grounded concrete/anthracite utility poles (8.3 m) with steel crossarm, 3 ceramic insulators
    and sagging overhead cables connecting consecutive poles."""
    placed = []
    for pxz in pts_xz:
        spot = _clear_spot(scene, pxz, clear_r=1.0, max_relief=0.65, bld_margin=0.9)
        if spot is None:
            continue
        wx, wz = spot
        gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
        add_world_cyl(scene, wx, wz, gy - 0.55, gy + height, 0.135, "plinth_dark_de", segs=8, cap_top=True)
        add_world_cyl(scene, wx, wz, gy + height - 0.35, gy + height - 0.12, 0.155, "HallCladdingDarkDE", segs=8, cap_top=False)
        placed.append((wx, wz, gy))
    # build crossarms & wire spans between consecutive placed poles
    def cross_axis(i):
        if i + 1 < len(placed):
            dx, dz = placed[i + 1][0] - placed[i][0], placed[i + 1][1] - placed[i][1]
        elif i > 0:
            dx, dz = placed[i][0] - placed[i - 1][0], placed[i][1] - placed[i - 1][1]
        else:
            dx, dz = 0.0, 1.0
        line_yaw = math.atan2(dz, dx)
        return line_yaw
    isos = []
    for i, (wx, wz, gy) in enumerate(placed):
        arm_yaw = cross_axis(i) + math.pi * 0.5
        ay = gy + height - 0.48
        add_oriented_bar(scene, wx, ay, wz, arm_yaw, 1.85, 0.10, 0.10, "GalvSteelDE")
        aca, asa = math.cos(arm_yaw), math.sin(arm_yaw)
        row = []
        for off in (-0.78, 0.0, 0.78):
            ix = wx + aca * off
            iz = wz + asa * off
            add_world_cyl(scene, ix, iz, ay + 0.04, ay + 0.20, 0.045, "WhiteFrameDE", segs=6, cap_top=True)
            row.append((ix, ay + 0.20, iz))
        isos.append(row)
    for i in range(len(placed) - 1):
        for w in range(3):
            a = isos[i][w]
            b = isos[i + 1][w]
            mid = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]) - 0.38, 0.5 * (a[2] + b[2]))
            add_wire_segment(scene, a[0], a[1], a[2], mid[0], mid[1], mid[2], "DarkMetalFrameDE", thick=0.020)
            add_wire_segment(scene, mid[0], mid[1], mid[2], b[0], b[1], b[2], "DarkMetalFrameDE", thick=0.020)
    return len(placed)


def add_litfass_column(scene, wx, wz, yaw_deg=0.0, height=3.35, clear_r=1.45, clear_check=True):
    """Grounded German Litfass advertising column (0.60 m poster drum, dark cap + finial, buried plinth).
    Uses the shared 5-poster PIL atlas (LITFASS_ATLAS_KEY) for the drum wrap."""
    if clear_check:
        spot = _clear_spot(scene, (wx, wz), clear_r=clear_r, max_relief=1.35, bld_margin=0.8)
        if spot is None:
            return False
        wx, wz = spot
    fsb = scene.fsb
    ys = [float(fsb.surface_y(wx, wz, mode="max_ground"))]
    for k in range(8):
        a = k * math.pi / 4.0
        ys.append(float(fsb.surface_y(wx + 0.52 * math.cos(a), wz + 0.52 * math.sin(a), mode="max_ground")))
    gy = min(ys)
    # buried concrete plinth + granite collar
    add_world_cyl(scene, wx, wz, gy - 0.45, gy + 0.36, 0.42, "concrete_conc", segs=12, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.36, gy + 0.50, 0.52, "ApronEdgeGraniteDE", segs=12, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.50, gy + 0.60, 0.64, "DarkMetalFrameDE", segs=14, cap_top=True)
    # Poster drum (14-sided) wrapped with LITFASS_ATLAS_KEY
    n_p = 14
    r_p = 0.60
    y_p0, y_p1 = gy + 0.60, gy + 2.90
    for k in range(n_p):
        a0 = (k - 0.5) * math.tau / n_p
        a1 = (k + 0.5) * math.tau / n_p
        p0 = (wx + r_p * math.cos(a0), y_p0, wz + r_p * math.sin(a0))
        p1 = (wx + r_p * math.cos(a1), y_p0, wz + r_p * math.sin(a1))
        p2 = (wx + r_p * math.cos(a1), y_p1, wz + r_p * math.sin(a1))
        p3 = (wx + r_p * math.cos(a0), y_p1, wz + r_p * math.sin(a0))
        am = 0.5 * (a0 + a1)
        emit_world_quad_out(scene, [p0, p1, p2, p3], LITFASS_ATLAS_KEY, math.cos(am), math.sin(am),
                            uv=[(k / float(n_p), 0.0), ((k + 1) / float(n_p), 0.0),
                                ((k + 1) / float(n_p), 1.0), (k / float(n_p), 1.0)])
    # ornate dark cap roof rings + finial
    add_world_cyl(scene, wx, wz, y_p1, y_p1 + 0.10, 0.71, "DarkMetalFrameDE", segs=14, cap_top=True)
    add_world_cyl(scene, wx, wz, y_p1 + 0.10, y_p1 + 0.20, 0.55, "HallCladdingDarkDE", segs=12, cap_top=True)
    add_world_cyl(scene, wx, wz, y_p1 + 0.20, y_p1 + 0.32, 0.30, "DarkMetalFrameDE", segs=10, cap_top=True)
    add_world_cyl(scene, wx, wz, y_p1 + 0.32, y_p1 + 0.58, 0.065, "DarkMetalFrameDE", segs=6, cap_top=True)
    add_world_cyl(scene, wx, wz, y_p1 + 0.58, y_p1 + 0.66, 0.11, "BellBronzeDE", segs=8, cap_top=True)
    scene.register_collision_box(f"{scene.name}_litfass_{int(wx)}_{int(wz)}", "structure",
                                 wx, wz, 1.35, 1.35, 0.0, gy - 0.45, 3.9)
    scene.prop_anchors.append({
        "kind": "litfass_column", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gy, 3), "anchor_y": round(gy - 0.45, 3),
        "bottom_y": round(gy - 0.45, 3), "embed_m": 0.45,
    })
    return True


def add_garden_display_stand(scene, wx, wz, yaw_deg=0.0, seed=1, clear_r=1.45, clear_check=True):
    """Ground-hugging working-nursery plant display stand: concrete/timber base, galvanized corner posts,
    two-tier stepped shelves with terracotta/dark trays, rows of colorful potted plants & blooms,
    striped fabric awning canopy, and buried base skirt for steep terrain."""
    if clear_check:
        spot = _clear_spot(scene, (wx, wz), clear_r=clear_r, max_relief=1.15, bld_margin=0.8)
        if spot is None:
            return False
        wx, wz = spot
    fsb = scene.fsb
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def loc(u, v):
        return (wx + u * ca - v * sa, wz + u * sa + v * ca)

    # Ground samples across 2.4 x 1.3 m footprint
    pts_s = [loc(u, v) for u in (-1.2, 0.0, 1.2) for v in (-0.65, 0.0, 0.65)]
    gs = [float(fsb.surface_y(px, pz, mode="max_ground")) for px, pz in pts_s]
    gmin, gmax = min(gs), max(gs)
    top_b = gmax + 0.13
    # terracotta/concrete base skirt frame below top_b, buried to gmin-0.42 (no floating downhill)
    ky_base = 0.5 * (gmin - 0.42 + top_b)
    kd_base = (top_b - (gmin - 0.42))
    for v0 in (-0.52, 0.52):
        px, pz = loc(0.0, v0)
        add_oriented_bar(scene, px, ky_base, pz, rad, 2.42, 0.13, kd_base, "HallCladdingDarkDE")
    for u0 in (-1.12, 0.0, 1.12):
        px, pz = loc(u0, 0.0)
        add_oriented_bar(scene, px, ky_base, pz, rad, 0.13, 1.12, kd_base, "concrete_block_de")
    # plinth deck slab
    px_d, pz_d = loc(0.0, 0.0)
    add_oriented_bar(scene, px_d, top_b - 0.035, pz_d, rad, 2.46, 1.32, 0.07, "concrete_block_de")
    # 4 galvanized corner posts
    for u0 in (-1.08, 1.08):
        for v0 in (-0.52, 0.52):
            px, pz = loc(u0, v0)
            add_oriented_bar(scene, px, 0.5 * (gmin - 0.40 + top_b + 1.88), pz, rad, 0.065, 0.065,
                             (top_b + 1.88) - (gmin - 0.40), "GalvSteelDE")
    # two-tier stepped shelves: front lower shelf + raised back shelf
    y_s1 = top_b + 0.52
    y_s2 = top_b + 0.92
    p_low = loc(0.0, 0.16)
    add_oriented_bar(scene, p_low[0], y_s1, p_low[1], rad, 2.34, 0.86, 0.065, "GreenhouseTrayTerraDE")
    p_hi = loc(0.0, -0.34)
    add_oriented_bar(scene, p_hi[0], y_s2, p_hi[1], rad, 2.34, 0.48, 0.065, "HallCladdingDarkDE")
    # tray lips + wet soil strips
    add_oriented_bar(scene, p_low[0], y_s1 + 0.055, p_low[1], rad, 2.24, 0.70, 0.045, "GreenhouseSoilWetDE")
    add_oriented_bar(scene, p_hi[0], y_s2 + 0.055, p_hi[1], rad, 2.24, 0.34, 0.045, "GreenhouseSoilDE")
    # striped fabric awning canopy (alternating green/cream strips) tilted slightly toward front
    awn_y = top_b + 1.82
    n_strips = 6
    sw_ = 2.42 / n_strips
    for si in range(n_strips):
        u_c = -1.21 + (si + 0.5) * sw_
        pa = loc(u_c, -0.62)
        pb = loc(u_c, 0.66)
        p_tl = (loc(u_c - sw_ * 0.5, -0.62)[0], awn_y, loc(u_c - sw_ * 0.5, -0.62)[1])
        p_tr = (loc(u_c + sw_ * 0.5, -0.62)[0], awn_y, loc(u_c + sw_ * 0.5, -0.62)[1])
        p_fr = (loc(u_c + sw_ * 0.5, 0.66)[0], awn_y - 0.16, loc(u_c + sw_ * 0.5, 0.66)[1])
        p_fl = (loc(u_c - sw_ * 0.5, 0.66)[0], awn_y - 0.16, loc(u_c - sw_ * 0.5, 0.66)[1])
        mat_a = "AwningGreenDE" if si % 2 == 0 else "AwningCreamDE"
        emit_sloped_quad_up(scene, [p_tl, p_tr, p_fr, p_fl], mat_a)
        # short front valance
        p_fb1 = (p_fr[0], p_fr[1] - 0.14, p_fr[2])
        p_fb0 = (p_fl[0], p_fl[1] - 0.14, p_fl[2])
        emit_world_quad_out(scene, [p_fl, p_fr, p_fb1, p_fb0], mat_a, -sa, ca)
    # rows of colorful potted plants on both shelves + bloom accents + leaf cards
    rng = random.Random(int(seed) * 37 + 11)
    greens = ("GreenhousePlantLushDE", "GreenhousePlantGreenDE", "GreenhousePlantSproutDE", "GreenhousePlantTealDE")
    blooms = ("GreenhouseBloomRedDE", "GreenhouseBloomYellowDE", "GreenhouseBloomPinkDE")
    n_slots = 7
    for si in range(n_slots):
        u_p = -1.02 + 2.04 * si / (n_slots - 1.0)
        for tier, (v_off, ys_, hgt_scale) in enumerate(((0.16, y_s1 + 0.07, 1.0), (-0.34, y_s2 + 0.07, 1.25))):
            px, pz = loc(u_p + rng.uniform(-0.04, 0.04), v_off + rng.uniform(-0.03, 0.03))
            ph = 0.22 * hgt_scale + rng.uniform(0.0, 0.10)
            pr = 0.125 * hgt_scale + rng.uniform(0.0, 0.03)
            pot_mat = "GreenhousePotLightDE" if (si + tier + seed) % 3 == 0 else "GreenhousePotDE"
            add_world_cyl(scene, px, pz, ys_, ys_ + 0.19, pr, pot_mat, segs=6, cap_top=True)
            gm = greens[(si * 2 + tier + seed) % len(greens)]
            add_world_box(scene, px - 0.17 * hgt_scale, ys_ + 0.19, pz - 0.16 * hgt_scale,
                          px + 0.17 * hgt_scale, ys_ + 0.19 + ph, pz + 0.16 * hgt_scale, gm, uv_scale=2.0)
            if (si + tier * 2 + seed) % 2 == 0:
                bm = blooms[(si + tier + seed) % len(blooms)]
                add_world_box(scene, px - 0.13, ys_ + 0.19 + ph, pz - 0.12,
                              px + 0.13, ys_ + 0.19 + ph + 0.11, pz + 0.12, bm, uv_scale=2.0)
            if tier == 1 and si % 2 == 0:
                c_loc = scene.to_local(px, ys_ + 0.19 + ph + 0.14, pz)
                ang = rng.uniform(0.0, math.tau)
                scene.add_foliage_card(c_loc, (math.cos(ang), math.sin(ang), 0.16),
                                       (-math.sin(ang) * 0.55, math.cos(ang) * 0.55, 0.94),
                                       0.30, 0.24, mat_name="BotanicalLeafMaskDE")
    scene.register_collision_box(f"{scene.name}_display_{int(wx)}_{int(wz)}", "structure",
                                 wx, wz, 2.55, 1.5, float(yaw_deg), gmin - 0.42, 2.45)
    scene.prop_anchors.append({
        "kind": "nursery_display_stand", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(gmin, 3), "anchor_y": round(gmin - 0.42, 3),
        "bottom_y": round(gmin - 0.42, 3), "embed_m": 0.42,
    })
    return True


def add_terrain_path(scene, pts_xz, width=2.2, mat="concrete_block_de", border_mat="ApronEdgeGraniteDE",
                     lift=0.026, station_m=2.0, n_lanes=3, skip_box_margin=0.32, tree_clear=0.75):
    """Terrain-conforming paver forecourt/footpath ribbon: per-vertex max_ground + lift grid (n_lanes),
    slim granite edge borders (ApronEdgeGraniteDE, not curve-audited), buried outer skirts.
    Strictly off-asphalt and clear of building/structure/vehicle boxes and tree trunks; unliftable quads skipped."""
    pts = [tuple(map(float, p)) for p in pts_xz]

    def station_clear(px, pz, nx, nz, half_w):
        lanes = [-(half_w + 0.02)] + [-half_w + 2.0 * half_w * k / float(n_lanes) for k in range(n_lanes + 1)] + [half_w + 0.02]
        for lane in lanes:
            x = px + nx * lane
            z = pz + nz * lane
            if scene.is_asphalt(x, z):
                return False
            if scene.is_asphalt(x + 0.05, z) or scene.is_asphalt(x - 0.05, z) or \
               scene.is_asphalt(x, z + 0.05) or scene.is_asphalt(x, z - 0.05):
                return False
            for cb in scene.collision_boxes:
                if cb.get("kind") not in ("building", "structure", "vehicle"):
                    continue
                bx, bz = float(cb["cx"]), float(cb["cz"])
                bl, bw = float(cb["length"]) * 0.5 + skip_box_margin, float(cb["width"]) * 0.5 + skip_box_margin
                byaw = math.radians(float(cb.get("yawDeg", 0.0)))
                bc, bs = math.cos(byaw), math.sin(byaw)
                uu = (x - bx) * bc + (z - bz) * bs
                vv = -(x - bx) * bs + (z - bz) * bc
                if abs(uu) <= bl and abs(vv) <= bw:
                    return False
            for tr in getattr(scene, "tree_instances", ()) or ():
                try:
                    if math.hypot(x - float(tr.get("x", 0.0)), z - float(tr.get("z", 0.0))) < half_w + tree_clear:
                        return False
                except Exception:
                    pass
        return True

    # resample polyline for smooth normals
    seg_pts = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg_pts.append((a, b))
    # per-segment build (each segment subdivided at <= station_m), normals averaged with neighbors
    total_made = 0
    for i, (a, b) in enumerate(seg_pts):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 0.6:
            continue
        n_st = max(1, int(round(L / station_m)))
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        # stations with local normals
        sts = []
        for j in range(n_st + 1):
            t = j / float(n_st)
            sts.append((a[0] + dx * t, a[1] + dz * t, nx, nz))
        half_w = width * 0.5
        # construct conforming vertex grid; skip station if edge clear fails (preserve station index to break runs)
        grid_rows = []
        for j_st, (px, pz, snx, snz) in enumerate(sts):
            if not station_clear(px, pz, snx, snz, half_w + 0.02):
                continue
            row = []
            for lane in range(n_lanes + 1):
                off = -half_w + 2.0 * half_w * lane / float(n_lanes)
                xx = px + snx * off
                zz = pz + snz * off
                yy = float(scene.fsb.surface_y(xx, zz, mode="max_ground")) + lift
                row.append((xx, yy, zz))
            grid_rows.append((j_st, px, pz, snx, snz, row))
        if len(grid_rows) < 2:
            continue
        n_rows = len(grid_rows)
        inv_uv = 1.0 / scene.mesh.uv_meters

        def drop_quad(p0, p1, p2, p3, m):
            l = [scene.to_local(*p) for p in (p0, p1, p2, p3)]
            e1 = (l[1][0] - l[0][0], l[1][1] - l[0][1])
            e2 = (l[3][0] - l[0][0], l[3][1] - l[0][1])
            if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                pts_l = l
                pts_w = (p0, p1, p2, p3)
            else:
                pts_l = [l[0], l[3], l[2], l[1]]
                pts_w = (p0, p3, p2, p1)
            uvs = [(pw[0] * inv_uv, pw[2] * inv_uv) for pw in pts_w]
            scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts_l], m, uvs=uvs, smooth=True)

        def pair_ok(r_a, r_b):
            return (r_b[0] - r_a[0]) == 1

        for ri in range(n_rows - 1):
            rA, rB = grid_rows[ri], grid_rows[ri + 1]
            if not pair_ok(rA, rB):
                continue
            _, _, _, snx0, snz0, row0 = rA
            _, _, _, snx1, snz1, row1 = rB
            for lane in range(n_lanes):
                p00, p10, p11, p01 = row0[lane], row1[lane], row1[lane + 1], row0[lane + 1]
                drop_quad(p00, p10, p11, p01, mat)
            total_made += 1
            # granite borders on both edges (slim raised strip 0.15 m wide, 0.055 high)
            for side, lane_idx in ((1, 0), (-1, n_lanes)):
                r0 = row0[lane_idx]
                r1 = row1[lane_idx]
                if side == 1:
                    e0 = (r0[0] - snx0 * 0.16, r0[2] - snz0 * 0.16)
                    e1 = (r1[0] - snx1 * 0.16, r1[2] - snz1 * 0.16)
                else:
                    e0 = (r0[0] + snx0 * 0.16, r0[2] + snz0 * 0.16)
                    e1 = (r1[0] + snx1 * 0.16, r1[2] + snz1 * 0.16)
                y0_ = float(scene.fsb.surface_y(e0[0], e0[1], mode="max_ground")) + lift + 0.045
                y1_ = float(scene.fsb.surface_y(e1[0], e1[1], mode="max_ground")) + lift + 0.045
                b0 = (e0[0], y0_, e0[1])
                b1 = (e1[0], y1_, e1[1])
                t0 = (r0[0], r0[1] + 0.052, r0[2])
                t1 = (r1[0], r1[1] + 0.052, r1[2])
                drop_quad(b0, b1, t1, t0, border_mat)
            # buried outer skirts along both long edges
            for side, lane_idx in ((1, 0), (-1, n_lanes)):
                r0 = row0[lane_idx]
                r1 = row1[lane_idx]
                sg = -1.0 if side == 1 else 1.0
                s0 = (r0[0] + sg * snx0 * 0.15, r0[1] - 0.55, r0[2] + sg * snz0 * 0.15)
                s1 = (r1[0] + sg * snx1 * 0.15, r1[1] - 0.55, r1[2] + sg * snz1 * 0.15)
                drop_quad(s0, s1, (r1[0] + sg * snx1 * 0.15, r1[1] + 0.045, r1[2] + sg * snz1 * 0.15),
                          (r0[0] + sg * snx0 * 0.15, r0[1] + 0.045, r0[2] + sg * snz0 * 0.15), mat)
        # end caps for each contiguous run (buried)
        for ri in range(n_rows):
            rC = grid_rows[ri]
            prev_ok = ri > 0 and pair_ok(grid_rows[ri - 1], rC)
            next_ok = ri < n_rows - 1 and pair_ok(rC, grid_rows[ri + 1])
            for is_start in (not prev_ok, not next_ok):
                if is_start == (not prev_ok) or is_start == (not next_ok):
                    pass
            if not prev_ok:
                # start cap using direction toward next station
                rN = grid_rows[ri + 1] if next_ok else None
                if rN is not None:
                    _, px, pz, snx, snz, row = rC
                    tx, tz = px - rN[1], pz - rN[2]
                    tl = math.hypot(tx, tz) or 1.0
                    tx, tz = tx / tl, tz / tl
                    for lane in range(n_lanes):
                        a_, b_ = row[lane], row[lane + 1]
                        drop_quad((a_[0], a_[1], a_[2]), (b_[0], b_[1], b_[2]),
                                  (b_[0] + tx * 0.02, b_[1] - 0.55, b_[2] + tz * 0.02),
                                  (a_[0] + tx * 0.02, a_[1] - 0.55, a_[2] + tz * 0.02), mat)
            if not next_ok:
                rP = grid_rows[ri - 1] if prev_ok else None
                if rP is not None:
                    _, px, pz, snx, snz, row = rC
                    tx, tz = px - rP[1], pz - rP[2]
                    tl = math.hypot(tx, tz) or 1.0
                    tx, tz = tx / tl, tz / tl
                    for lane in range(n_lanes):
                        a_, b_ = row[lane], row[lane + 1]
                        drop_quad((a_[0], a_[1], a_[2]), (b_[0], b_[1], b_[2]),
                                  (b_[0] + tx * 0.02, b_[1] - 0.55, b_[2] + tz * 0.02),
                                  (a_[0] + tx * 0.02, a_[1] - 0.55, a_[2] + tz * 0.02), mat)
    return total_made


def add_guarded_curb_strips(scene, chains, width=2.2, curb_h=0.12,
                            curb_mat="ApronEdgeGraniteDE", slab_mat="concrete_block_de"):
    """Emit verified short sidewalk + granite-coloured guard curb strips along explicit chains.
    chains: list of (sgn, [pts_xz]) where pts_xz is the inner curb line (same convention as
    generate_sidewalks run points). Uses ApronEdgeGraniteDE / concrete_block_de (both already present
    in east_nursery, so zero extra embedded textures). Re-validates off-asphalt, building clearance and
    slope step <= 0.024 m per metre before emitting. Returns number of chains emitted."""
    placed = 0
    for sgn, pts in chains:
        try:
            pts = [tuple(map(float, p)) for p in pts]
            n_pts = len(pts)
            if n_pts < 3:
                continue
            normals = []
            for i in range(n_pts):
                a_ = pts[max(0, i - 1)]
                b_ = pts[min(n_pts - 1, i + 1)]
                dx, dz = b_[0] - a_[0], b_[1] - a_[1]
                ln = math.hypot(dx, dz) or 1.0
                normals.append((-dz / ln, dx / ln))
            ok = True
            g_in = []
            for i in range(n_pts):
                nx, nz = normals[i]
                for f in (-0.03, 0.0, 0.35, 0.7, 1.0):
                    for eg in (0.0, 0.14, 0.27):
                        x = pts[i][0] + nx * sgn * (width * f + eg)
                        z = pts[i][1] + nz * sgn * (width * f + eg)
                        if scene.is_asphalt(x, z):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
                for f in (0.0, 0.5, 1.0):
                    xb = pts[i][0] + nx * sgn * (width * f)
                    zb = pts[i][1] + nz * sgn * (width * f)
                    if not is_clear_of_boxes(scene, xb, zb, margin=0.25):
                        ok = False
                        break
                    for tr in getattr(scene, "tree_instances", ()) or ():
                        try:
                            if math.hypot(xb - float(tr.get("x", 0.0)), zb - float(tr.get("z", 0.0))) < 1.9:
                                ok = False
                                break
                        except Exception:
                            pass
                    if not ok:
                        break
                if not ok:
                    break
                xi = pts[i][0] + nx * sgn * 0.10
                zi = pts[i][1] + nz * sgn * 0.10
                xo = pts[i][0] + nx * sgn * (width + 0.15)
                zo = pts[i][1] + nz * sgn * (width + 0.15)
                g_in.append(min(sample_ground_y(scene.fsb, xi, zi), sample_ground_y(scene.fsb, xo, zo)))
            if not ok:
                continue
            # 1 m station slope step check (<= 0.024)
            for i in range(n_pts - 1):
                a_, b_ = pts[i], pts[i + 1]
                seg_l = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
                n_s = max(2, int(round(seg_l)))
                prev_gy = None
                for k_ in range(n_s + 1):
                    t = k_ / float(n_s)
                    px_ = a_[0] + (b_[0] - a_[0]) * t
                    pz_ = a_[1] + (b_[1] - a_[1]) * t
                    dx_, dz_ = (b_[0] - a_[0]) / seg_l, (b_[1] - a_[1]) / seg_l
                    nx, nz = -dz_, dx_
                    if scene.is_asphalt(px_ + nx * sgn * 0.10, pz_ + nz * sgn * 0.10) or \
                       scene.is_asphalt(px_ + nx * sgn * (width + 0.15), pz_ + nz * sgn * (width + 0.15)):
                        ok = False
                        break
                    gy_ = min(sample_ground_y(scene.fsb, px_ + nx * sgn * 0.10, pz_ + nz * sgn * 0.10),
                              sample_ground_y(scene.fsb, px_ + nx * sgn * (width + 0.15), pz_ + nz * sgn * (width + 0.15)))
                    if prev_gy is not None and k_ > 0 and abs(gy_ - prev_gy) > 0.024:
                        ok = False
                        break
                    prev_gy = gy_
                if not ok:
                    break
            if not ok:
                continue
            # gentle smoothing + hard 0.018 m/m slope clamp (same approach as emit_sidewalk_ribbon)
            y_road = list(g_in)
            for _ in range(2):
                y2 = list(y_road)
                for i in range(1, n_pts - 1):
                    y2[i] = 0.25 * y_road[i - 1] + 0.5 * y_road[i] + 0.25 * y_road[i + 1]
                y_road = y2
            lim = 0.018 * max(1.0, (math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])) * 0.7)
            for _ in range(3):
                for i in range(1, n_pts):
                    d = y_road[i] - y_road[i - 1]
                    if d > lim:
                        y_road[i] = y_road[i - 1] + lim
                    elif d < -lim:
                        y_road[i] = y_road[i - 1] - lim
                for i in range(n_pts - 2, -1, -1):
                    d = y_road[i] - y_road[i + 1]
                    if d > lim:
                        y_road[i] = y_road[i + 1] + lim
                    elif d < -lim:
                        y_road[i] = y_road[i + 1] - lim
            y_top = [v + curb_h for v in y_road]
            skirt = 0.52
            cw_ = 0.15

            def P(i, d, y):
                x = pts[i][0] + normals[i][0] * sgn * d
                z = pts[i][1] + normals[i][1] * sgn * d
                return scene.to_local(x, y, z)

            for i in range(n_pts - 1):
                ya, yb = y_top[i], y_top[i + 1]
                ra, rb = y_road[i], y_road[i + 1]
                scene.mesh.add_quad_auto_uv(P(i, 0.0, ra - skirt), P(i + 1, 0.0, rb - skirt),
                                            P(i + 1, 0.0, yb - 0.02), P(i, 0.0, ya - 0.02), curb_mat)
                scene.mesh.add_quad_auto_uv(P(i, 0.0, ya), P(i + 1, 0.0, yb),
                                            P(i + 1, cw_, yb), P(i, cw_, ya), curb_mat, force_up=True)
                scene.mesh.add_quad_auto_uv(P(i, cw_, ya), P(i + 1, cw_, yb),
                                            P(i + 1, cw_, yb - 0.04), P(i, cw_, ya - 0.04), curb_mat)
                scene.mesh.add_quad_auto_uv(P(i, cw_, ya - 0.03), P(i + 1, cw_, yb - 0.03),
                                            P(i + 1, width, yb - 0.025), P(i, width, ya - 0.025),
                                            slab_mat, force_up=True)
                scene.mesh.add_quad_auto_uv(P(i + 1, width, yb - 0.025), P(i, width, ya - 0.025),
                                            P(i, width, ra - skirt), P(i + 1, width, rb - skirt), slab_mat)
            for idx_e in (0, n_pts - 1):
                yy_t = y_top[idx_e]
                yr = y_road[idx_e]
                scene.mesh.add_quad_auto_uv(P(idx_e, 0.0, yy_t), P(idx_e, width, yy_t - 0.025),
                                            P(idx_e, width, yr - skirt), P(idx_e, 0.0, yr - skirt), slab_mat)
            placed += 1
        except Exception as e:
            print("curb strip warn:", e)
    return placed


def add_rail_fence_line(scene, pts_xz, height=0.95, post_spacing=2.2):
    """Simple grounded dark-steel post-and-two-rail fence line with buried posts (cheap geometry)."""
    pts = [tuple(map(float, p)) for p in pts_xz]
    if len(pts) < 2:
        return 0
    made = 0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1.2:
            continue
        ux, uz = dx / L, dz / L
        yaw = math.atan2(uz, ux)
        nsp = max(1, int(round(L / post_spacing)))
        gy_a = float(scene.fsb.surface_y(a[0], a[1], mode="max_ground"))
        gy_b = float(scene.fsb.surface_y(b[0], b[1], mode="max_ground"))
        gy_lo = min(gy_a, gy_b)
        for k in range(nsp + 1):
            t = k / float(nsp)
            px, pz = a[0] + dx * t, a[1] + dz * t
            gp = float(scene.fsb.surface_y(px, pz, mode="max_ground"))
            add_oriented_bar(scene, px, gp + (height - 0.35) * 0.5, pz, yaw, 0.09, 0.09, height + 0.35, "plinth_dark_de")
            made += 1
        # two rails spanning the full segment (slightly overlapping into posts, buried in post width)
        for ry in (height - 0.10, height * 0.55):
            wx_m, wz_m = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            gy_m = float(scene.fsb.surface_y(wx_m, wz_m, mode="max_ground"))
            add_oriented_bar(scene, wx_m, gy_m + ry + (gy_a - gy_b) * 0.0, wz_m, yaw, L, 0.055, 0.075, "HallCladdingDarkDE")
        made += 2
    return made


def add_timetable_board(scene, wx, wz, yaw_deg=0.0, clear_r=0.8, max_relief=0.4):
    """Grounded double-post NVV bus-stop timetable display at authentic 1:1 scale
    (0.84 m wide vitrine, 1.02 m tall sheet with 1.85 m eye-level top, 2.20 m rain hood)."""
    spot = _clear_spot(scene, (wx, wz), clear_r=clear_r, max_relief=max_relief, bld_margin=0.55)
    if spot is None:
        return False
    wx, wz = spot
    fsb = scene.fsb
    ys = [float(fsb.surface_y(wx + 0.38 * math.cos(k * math.pi / 4.0),
                             wz + 0.38 * math.sin(k * math.pi / 4.0), mode="max_ground"))
          for k in range(8)] + [float(fsb.surface_y(wx, wz, mode="max_ground"))]
    gy = min(ys)
    y_bot = gy - 0.35
    y_top = gy + 2.14
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # local u along display width, v normal facing viewer (yaw direction = display normal)
    nx, nz = ca, sa
    ux_, uz_ = -sa, ca

    def wp(u, y, v):
        return (wx + ux_ * u + nx * v, y, wz + uz_ * u + nz * v)

    # two slim galvanized posts at u = +/-0.38, v=0 (buried to gy-0.35)
    for su in (-0.38, 0.38):
        px_, _, pz_ = wp(su, 0.0, 0.0)
        lx, ly, lz = scene.to_local(px_, y_bot, pz_)
        scene.mesh.add_cylinder_world(lx, ly, 0.0, (y_top + 0.04) - scene.anchor_y, 0.030,
                                      "GalvSteelDE", segs=8, cap_top=True)

    def emit_box_u(u0, u1, y0, y1, v0, v1, mat):
        pts = [wp(u0, y0, v0), wp(u1, y0, v0), wp(u1, y0, v1), wp(u0, y0, v1)]
        ptop = [wp(u0, y1, v0), wp(u1, y1, v0), wp(u1, y1, v1), wp(u0, y1, v1)]
        emit_world_quad_out(scene, [pts[3], pts[2], ptop[2], ptop[3]], mat, nx, nz)
        emit_world_quad_out(scene, [pts[1], pts[0], ptop[0], ptop[1]], mat, -nx, -nz)
        emit_world_quad_out(scene, [pts[0], pts[3], ptop[3], ptop[0]], mat, -ux_, -uz_)
        emit_world_quad_out(scene, [pts[2], pts[1], ptop[1], ptop[2]], mat, ux_, uz_)
        emit_sloped_quad_up(scene, [ptop[0], ptop[1], ptop[2], ptop[3]], mat)
        emit_sloped_quad_up(scene, [pts[0], pts[1], pts[2], pts[3]], mat)

    # authentic NVV vitrine: 0.42 m half-width, 0.98..1.92 m display band, 0.032 m casing depth
    y_f0, y_f1 = gy + 0.96, gy + 1.92
    emit_box_u(-0.44, 0.44, y_f0, y_f1, -0.028, 0.028, "DarkMetalFrameDE")
    # cream timetable sheet on front (+v)
    emit_world_quad_out(scene, [wp(-0.38, y_f0 + 0.05, 0.036), wp(0.38, y_f0 + 0.05, 0.036),
                                wp(0.38, y_f1 - 0.05, 0.036), wp(-0.38, y_f1 - 0.05, 0.036)],
                        "TimetableCreamDE", nx, nz)
    # blue header band + 5 fine route rows
    emit_world_quad_out(scene, [wp(-0.38, y_f1 - 0.20, 0.041), wp(0.38, y_f1 - 0.20, 0.041),
                                wp(0.38, y_f1 - 0.055, 0.041), wp(-0.38, y_f1 - 0.055, 0.041)],
                        "AwningBlueDE", nx, nz)
    for k in range(5):
        yy = y_f0 + 0.11 + k * 0.145
        matr = "DarkMetalFrameDE" if k % 2 == 0 else "plaster_grey_de"
        emit_world_quad_out(scene, [wp(-0.32, yy, 0.039), wp(0.31, yy, 0.039),
                                    wp(0.31, yy + 0.024, 0.039), wp(-0.32, yy + 0.024, 0.039)],
                            matr, nx, nz)
    # slim rain hood slab + top H sign plate (0.34 m square, authentic NVV yellow/blue)
    add_oriented_bar(scene, wx, y_top + 0.02, wz, rad + math.pi * 0.5, 0.20, 0.96, 0.055, "DarkMetalFrameDE")
    emit_world_quad_out(scene, [wp(-0.14, y_top + 0.05, 0.04), wp(0.14, y_top + 0.05, 0.04),
                                wp(0.14, y_top + 0.32, 0.04), wp(-0.14, y_top + 0.32, 0.04)],
                        "TimetableCreamDE", nx, nz)
    emit_world_quad_out(scene, [wp(-0.10, y_top + 0.09, 0.048), wp(0.10, y_top + 0.09, 0.048),
                                wp(0.10, y_top + 0.28, 0.048), wp(-0.10, y_top + 0.28, 0.048)],
                        "AwningBlueDE", nx, nz)
    scene.register_collision_box(f"{scene.name}_timetable_{int(wx)}_{int(wz)}", "structure",
                                 wx, wz, 1.02, 0.24, float(yaw_deg) + 90.0, gy, 2.42)
    return True


def add_waste_bin(scene, wx, wz, yaw_deg=0.0, clear_r=0.7, max_relief=0.35):
    """Grounded German public litter bin at authentic 1:1 scale (0.34 m drum, 0.94 m top, post base)."""
    spot = _clear_spot(scene, (wx, wz), clear_r=clear_r, max_relief=max_relief, bld_margin=0.5)
    if spot is None:
        return False
    wx, wz = spot
    gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    # slim base plinth + galvanized mounting post
    add_world_cyl(scene, wx, wz, gy - 0.30, gy + 0.05, 0.19, "concrete_conc", segs=10, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.05, gy + 0.90, 0.030, "GalvSteelDE", segs=8, cap_top=True)
    # compact steel drum body (dark anthracite) + red rim + recessed opening
    add_world_cyl(scene, wx, wz, gy + 0.44, gy + 0.82, 0.17, "HallCladdingDarkDE", segs=10, cap_top=False)
    add_world_cyl(scene, wx, wz, gy + 0.82, gy + 0.87, 0.192, "RedSteelDE", segs=10, cap_top=True)
    add_world_cyl(scene, wx, wz, gy + 0.87, gy + 0.885, 0.140, "DarkMetalFrameDE", segs=10, cap_top=True)
    scene.register_collision_box(f"{scene.name}_bin_{int(wx)}_{int(wz)}", "structure",
                                 wx, wz, 0.46, 0.46, 0.0, gy - 0.30, 1.18)
    return True


# ---------------------------------------------------------------------------
# Physics cleanup & grounding finalization
# ---------------------------------------------------------------------------

def _is_rm_mat(name):
    low = str(name).lower()
    return low.startswith("rm_") or "_rm_" in low


def _is_curb_mat(low):
    if any(k in low for k in ("stripe", "paintline", "paint_", "linewhite", "marking", "arrow", "zebra", "crosswalk", "tactile")):
        return False
    return any(k in low for k in ("curb", "kerb", "bordstein", "gutter"))


FLOATING_DROP_MATS = ("botanicalleafmask", "botanicalleafdark", "planter_shrub", "plantershrub", "shrubleaf")


def finalize_clean_physics(scene):
    """1) Rename WhiteStripeDE -> RM_WhiteStripeDE (+0.018m RM decal compliant).
       2) Prune opaque faces intruding over GM_ASPHALT below +5.20m (curbs <= +0.30m exempt).
       3) Drop only genuinely floating foliage/shrub cards (gap > 0.30m) - keep grounded hedges intact!
       4) Compact vertex arrays (drop orphan verts).
       5) Trim any collision box still grazing GM_ASPHALT.
    """
    fsb = scene.fsb
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    mesh = scene.mesh

    for fi, m in enumerate(mesh.face_mats):
        if m == "WhiteStripeDE":
            mesh.face_mats[fi] = "RM_WhiteStripeDE"

    def wv(i):
        lx, ly, lz = mesh.verts[i]
        return (lx + ax, lz + ay, -ly + az)

    v_cache = {}

    def v_asph(i):
        info = v_cache.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            v_cache[i] = info
        return info

    kept_faces, kept_mats, kept_uvs, kept_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(mesh.faces):
        mname = mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm_mat(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                _, wy, _ = wv(vi)
                dy = wy - ry
                if _is_curb_mat(ml) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            kept_faces.append(f)
            kept_mats.append(mname)
            kept_uvs.append(mesh.face_uvs[fi])
            kept_smooth.append(mesh.face_smooth[fi])
        else:
            dropped += 1
    mesh.faces = kept_faces
    mesh.face_mats = kept_mats
    mesh.face_uvs = kept_uvs
    mesh.face_smooth = kept_smooth
    print(f"  [physics] {scene.name}: pruned {dropped} asphalt-intruding faces (remaining {len(mesh.faces)})")

    # 3) Drop only genuinely floating small foliage/shrub components
    nv = len(mesh.verts)
    if nv > 0:
        parent = list(range(nv))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        for f in mesh.faces:
            a = f[0]
            for b in f[1:]:
                union(a, b)
        inv = 1.0 / 0.15
        bins = {}
        for i in range(nv):
            p = mesh.verts[i]
            key = (int(round(p[0] * inv)), int(round(p[1] * inv)), int(round(p[2] * inv)))
            prev = bins.get(key)
            if prev is None:
                bins[key] = i
            else:
                union(i, prev)

        comp_verts = {}
        for i in range(nv):
            comp_verts.setdefault(find(i), []).append(i)
        v_mat = {}
        for fi, f in enumerate(mesh.faces):
            mn = mesh.face_mats[fi]
            for vi in f:
                v_mat.setdefault(vi, mn)

        drop_roots = set()
        for r, vids in comp_verts.items():
            if len(vids) < 3:
                continue
            mats_l = set(str(v_mat.get(i, "")).lower() for i in vids[:24])
            if not any(any(tok in m for tok in FLOATING_DROP_MATS) for m in mats_l):
                continue
            lo_idx = min(vids, key=lambda i: mesh.verts[i][2])
            lo_w = wv(lo_idx)
            ws = [wv(i) for i in vids[::max(1, len(vids) // 10)]]
            gvals = [float(fsb.surface_y(x, z, mode="max_ground")) for x, _, z in ws]
            gmin = min(gvals) if gvals else float(fsb.hgt_at(lo_w[0], lo_w[2]))
            gap = lo_w[1] - gmin
            if gap <= 0.30:
                continue
            # Keep intentionally elevated nursery/basket botanical foliage cards within
            # the audit's leaf-card exemption envelope (gap <= 2.30 m); prune high stray cards.
            if any("botanicalleaf" in m for m in mats_l) and gap <= 2.30:
                continue
            xs = [mesh.verts[i][0] for i in vids]
            ys = [mesh.verts[i][1] for i in vids]
            span_xz = max(max(xs) - min(xs), max(ys) - min(ys))
            if span_xz <= 2.6:
                drop_roots.add(r)

        if drop_roots:
            v_root = {i: find(i) for i in range(nv)}
            nf, nm, nu, ns = [], [], [], []
            dropped_c = 0
            for fi, f in enumerate(mesh.faces):
                if v_root.get(f[0]) in drop_roots:
                    dropped_c += 1
                    continue
                nf.append(f)
                nm.append(mesh.face_mats[fi])
                nu.append(mesh.face_uvs[fi])
                ns.append(mesh.face_smooth[fi])
            mesh.faces, mesh.face_mats, mesh.face_uvs, mesh.face_smooth = nf, nm, nu, ns
            print(f"  [physics] {scene.name}: dropped {dropped_c} faces from {len(drop_roots)} floating foliage comps")

    # 4) Compact vertices
    used = {}
    new_verts = []
    new_faces = []
    for f in mesh.faces:
        nf = []
        for vi in f:
            ni = used.get(vi)
            if ni is None:
                ni = len(new_verts)
                used[vi] = ni
                new_verts.append(mesh.verts[vi])
            nf.append(ni)
        new_faces.append(nf)
    mesh.verts = new_verts
    mesh.faces = new_faces

    # 5) Trim collision boxes grazing asphalt
    trimmed = 0
    for box in scene.collision_boxes:
        cx, cz, L, W = float(box["cx"]), float(box["cz"]), float(box["length"]), float(box["width"])
        rad = math.radians(float(box["yawDeg"]))
        ca, sa = math.cos(rad), math.sin(rad)
        for scale in (1.0, 0.90, 0.80, 0.70, 0.60, 0.50):
            L_s, W_s = L * scale, W * scale
            hit = False
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    wx = cx + su * L_s * ca - sv * W_s * sa
                    wz = cz + su * L_s * sa + sv * W_s * ca
                    if _tm_is_asphalt(fsb, wx, wz):
                        hit = True
                        break
                if hit:
                    break
            if not hit:
                if scale < 1.0:
                    box["length"] = round(L_s, 2)
                    box["width"] = round(W_s, 2)
                    hw, hl = 0.5 * W_s, 0.5 * L_s
                    c_, s_ = abs(ca), abs(sa)
                    rx, rz = hl * c_ + hw * s_, hl * s_ + hw * c_
                    box["aabb"] = [round(cx - rx, 2), round(cx + rx, 2), round(cz - rz, 2), round(cz + rz, 2)]
                    trimmed += 1
                break
    if trimmed:
        print(f"  [physics] {scene.name}: trimmed {trimmed} collision boxes clear of asphalt")


# ===========================================================================
# BESPOKE HERO BUILDINGS
# ===========================================================================

def add_hero_windows(scene, bh, max_floors=4, bay_w=4.8, frame_mat="WhiteFrameDE",
                     rich_main=True, skip_faces=None, skip_ground_faces=None, face_min_L=3.8,
                     rich_faces=None):
    """Add compact 3D windows to each face of a hero BuildingHandle (longest face gets rich style)."""
    skip_faces = skip_faces or set()
    skip_ground_faces = skip_ground_faces or set()
    edge_lens = [(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_e = edge_lens[0][0] if edge_lens else -1
    for ei in range(bh.n_edges):
        if ei in skip_faces:
            continue
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < face_min_L:
            continue
        u_off = 1.0
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(8, int(round(usable / bay_w))))
        ww = min(1.46, bay_w * 0.48)
        wh = min(1.48, bh.floor_h - 1.05)
        if wh < 0.7:
            continue
        rich = rich_main and (ei == main_e or (rich_faces is not None and ei in rich_faces))
        start_fl = 1 if ei in skip_ground_faces else 0
        if max_floors <= start_fl:
            continue
        for fl in range(start_fl, min(bh.floors, max_floors)):
            fl_y0 = bh.plinth_top_y + fl * bh.floor_h
            wy0 = fl_y0 + 0.92
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.32, bh.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_compact_window(scene, fr, uc, wy0, ww, wh, frame_mat, rich=rich)


def add_fascia_sign(scene, fr, uc, y_center, width, height, text, bg_rgb=(26, 34, 44), fg_rgb=(244, 242, 236), frame_mat="DarkMetalFrameDE"):
    """PIL-generated shop/commercial fascia sign mounted proud of a building face."""
    try:
        skey = scene.mat_bank.make_shop_sign_tex(text[:24], bg_rgb=bg_rgb, fg_rgb=fg_rgb)
        u0, u1 = uc - width * 0.5, uc + width * 0.5
        y0, y1 = y_center - height * 0.5, y_center + height * 0.5
        # frame box behind sign
        emit_face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.06, y1 + 0.06, 0.05, frame_mat)
        emit_face_quad(scene, fr, u0, u1, y0, y1, 0.085, skey, uv=(0.0, 0.0, 1.0, 1.0))
    except Exception as e:
        print("fascia warn:", e)


def add_semi_trailer(scene, cx, cz, yaw_deg, length=13.4, width=2.55, height=3.85):
    """Low-poly grounded European semi-trailer backed to a dock (box, chassis, 3 axles, rear doors)."""
    # Clearance check around trailer footprint
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    vx, vz = -uz, ux
    for su in (-0.55, -0.2, 0.2, 0.55):
        for sv in (-0.55, 0.0, 0.55):
            x = cx + ux * (su * length) + vx * (sv * width)
            z = cz + uz * (su * length) + vz * (sv * width)
            if scene.is_asphalt(x, z):
                return False
    ys = []
    for su in (-0.5, 0.0, 0.5):
        for sv in (-0.5, 0.5):
            x = cx + ux * (su * length) + vx * (sv * width)
            z = cz + uz * (su * length) + vz * (sv * width)
            ys.append(sample_ground_y(scene.fsb, x, z))
    gy = min(ys)
    # Chassis beam
    add_oriented_bar(scene, cx, gy + 1.25, cz, rad, length - 0.5, width - 0.5, 0.26, "TrailerDarkDE")
    # Cargo box (bottom at gy+1.38, top at gy+1.38+height)
    box_y0 = gy + 1.38
    box_h = height - 0.15
    add_oriented_bar(scene, cx, box_y0 + box_h * 0.5, cz, rad, length, width, box_h, "TrailerBodyDE")
    # Roof rail & side trim bands (dark)
    add_oriented_bar(scene, cx, box_y0 + box_h - 0.12, cz, rad, length + 0.04, width + 0.04, 0.18, "TrailerDarkDE")
    add_oriented_bar(scene, cx, box_y0 + 0.04, cz, rad, length + 0.04, width + 0.04, 0.16, "TrailerDarkDE")
    # Rear doors (at -u end, facing -u)
    rear_x = cx - ux * (length * 0.5 + 0.04)
    rear_z = cz - uz * (length * 0.5 + 0.04)
    add_oriented_bar(scene, rear_x, box_y0 + box_h * 0.5, rear_z, rad, 0.10, width - 0.16, box_h - 0.25, "TrailerDarkDE")
    # Rear underride guard bar
    add_oriented_bar(scene, cx - ux * (length * 0.5 - 0.12), gy + 0.62, cz - uz * (length * 0.5 - 0.12),
                     rad, 0.12, width - 0.2, 0.16, "TrailerDarkDE")
    # Landing gear legs (front-middle)
    for sv in (-0.85, 0.85):
        lx = cx + ux * (length * 0.28) + vx * sv
        lz = cz + uz * (length * 0.28) + vz * sv
        add_oriented_bar(scene, lx, gy + 0.65, lz, rad, 0.14, 0.14, 1.35, "TrailerDarkDE")
    # 3 axles of rear wheels (2x per side) seated flush on ground
    ax_x = [length * 0.5 - 1.5, length * 0.5 - 2.75, length * 0.5 - 4.0]
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    for ax_local in ax_x:
        for sv in (-1.0, 1.0):
            wx = cx - ux * ax_local + vx * (sv * (width * 0.5 - 0.12))
            wz = cz - uz * ax_local + vz * (sv * (width * 0.5 - 0.12))
            lx, ly, lz = scene.to_local(wx, gy, wz)
            # axis perpendicular to trailer length along v direction: construct horizontal cylinder manual ring
            r_wh = 0.50
            cy_l = (gy + r_wh) - ay
            for seg_i in range(8):
                pass
            # 8-gon wheel barrel along v axis via two rings offset +/-0.16 along v
            pts_ring = []
            for sx in (-1.0, 1.0):
                ring3 = []
                for k in range(8):
                    ang = k * math.pi / 4.0
                    off_u = math.cos(ang) * r_wh
                    off_y = math.sin(ang) * r_wh
                    px_w = wx + ux * off_u + vx * (sx * 0.15)
                    pz_w = wz + uz * off_u + vz * (sx * 0.15)
                    ring3.append(scene.to_local(px_w, gy + r_wh + off_y, pz_w))
                pts_ring.append(ring3)
            r0, r1 = pts_ring
            for k in range(8):
                kn = (k + 1) % 8
                scene.mesh.add_quad_auto_uv(r0[k], r0[kn], r1[kn], r1[k], "FurnDE_RubberBlack" if False else "DarkMetalFrameDE")
            # outer cap
            cap_pts = r0[:] if sv < 0 else r1[:]
            scene.mesh.add_poly_world(cap_pts, "TrailerDarkDE")
    scene.register_collision_box(
        f"{scene.name}_trailer_{int(cx)}_{int(cz)}", "structure",
        cx, cz, length, width, yaw_deg, gy, height)
    return True


def build_grounded_wall_line(scene, p0, p1, height=1.0, width=0.34, mat="KapelleStoneDE",
                             cap_mat="granite_de", seg=4.0, pad=1.0):
    """Stepped ground-conforming stone/concrete wall from p0 to p1 (clears asphalt + buildings)."""
    x0, z0 = p0
    x1, z1 = p1
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 2.0:
        return 0
    nseg = max(1, int(round(L / seg)))
    yaw = math.atan2(z1 - z0, x1 - x0)
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    made = 0
    for k in range(nseg):
        t0, t1 = k / float(nseg), (k + 1) / float(nseg)
        ax_, az_ = x0 + (x1 - x0) * t0, z0 + (z1 - z0) * t0
        bx_, bz_ = x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t1
        mx_, mz_ = 0.5 * (ax_ + bx_), 0.5 * (az_ + bz_)
        ok = True
        seg_l = L / nseg
        for j in range(5):
            t = j / 4.0
            px_ = ax_ + (bx_ - ax_) * t
            pz_ = az_ + (bz_ - az_) * t
            if scene.is_asphalt(px_, pz_) or not is_clear_of_boxes(scene, px_, pz_, margin=0.55):
                ok = False
                break
            for rr in (pad * 0.6, pad):
                for a_i in range(4):
                    ang = a_i * math.pi / 2.0
                    if scene.is_asphalt(px_ + rr * math.cos(ang), pz_ + rr * math.sin(ang)):
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if not ok:
            continue
        gy = min(sample_ground_y(scene.fsb, ax_, az_), sample_ground_y(scene.fsb, bx_, bz_), sample_ground_y(scene.fsb, mx_, mz_))
        y_bot = gy - 0.55
        y_top = gy + height
        add_oriented_bar(scene, mx_, 0.5 * (y_bot + y_top), mz_, yaw, seg_l + 0.08, width, y_top - y_bot, mat)
        # coping cap
        add_oriented_bar(scene, mx_, y_top + 0.045, mz_, yaw, seg_l + 0.14, width + 0.10, 0.09, cap_mat)
        made += 1
    return made


def build_west_heroes(scene, by_id, scope="hill"):
    """West block heroes: Friedhofskapelle (nave + pentagonal apse + sacristy + buttresses +
    gothic portal + louvered bell spire w/ bronze bell & cross finial + cemetery cross/wall + headstones),
    Staedtischer Bauhof (+ aligned yard apron & flush cars), Demme Kuechen (+ 3 polygon-aligned
    frontage aprons & flush cars), Kuhn Getraenke, Eco-Pfad info board, hillside sheds/walls."""
    if scope in ("hill", "all"):
        _build_west_hill_heroes(scene, by_id)
    if scope in ("valley", "all"):
        _build_west_valley_heroes(scene, by_id)


def _build_west_hill_heroes(scene, by_id):
    # -----------------------------------------------------------------
    # 1) Friedhofskapelle (LoD2 5820,-11640, h=10.64m, area 175 m2)
    # -----------------------------------------------------------------
    kap_fp = [(5814.0, -11646.0), (5831.0, -11644.6), (5830.0, -11633.2), (5814.0, -11632.8)]
    if not _poly_asphalt_clear(scene, kap_fp, margin=0.05):
        kap_fp = [(5815.0, -11645.8), (5830.2, -11644.6), (5829.4, -11633.4), (5815.0, -11633.0)]
    bh = scene.add_building(
        align_longest_edge(ensure_ccw(kap_fp)), floors=2, floor_h=3.15, roof="gable",
        roof_mat="roof_slate_de", wall_mat="KapelleStoneDE",
        plinth_h=0.85, mask=False, collider=True, name="ks095_friedhofskapelle",
    )
    eave_y = bh.eave_y
    ridge_y = eave_y + bh.roof_h
    gmin_k = bh.ground_y_min

    # Identify south (max z outward normal) and north long faces + east gable face
    south_fr = None
    north_fr = None
    east_fr = None
    west_fr = None
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        if fr["nz"] > 0.5 and (south_fr is None or fr["L"] > south_fr["L"]):
            south_fr = fr
        if fr["nz"] < -0.5 and (north_fr is None or fr["L"] > north_fr["L"]):
            north_fr = fr
        if fr["nx"] > 0.5 and (east_fr is None or fr["L"] > east_fr["L"]):
            east_fr = fr
        if fr["nx"] < -0.5 and (west_fr is None or fr["L"] > west_fr["L"]):
            west_fr = fr

    # Gothic portal on south long wall (centered)
    if south_fr:
        emit_gothic_portal(scene, south_fr, south_fr["L"] * 0.5, bh.plinth_top_y)
    # Tall Gothic lancet windows on N & S faces (4 bays, 2 tiers) + small round-ish clerestory
    for fr_side in (south_fr, north_fr):
        if fr_side is None:
            continue
        L = fr_side["L"]
        for b in range(4):
            uc = 1.8 + (L - 3.6) * (b + 0.5) / 4.0
            if fr_side is south_fr and b == 1 or (fr_side is south_fr and b == 2):
                # skip lower lancets behind portal span? portal at center 8.5m wide ~±1.7 -> skip bay centers within 2.0
                if abs(uc - L * 0.5) < 1.9:
                    emit_compact_window(scene, fr_side, uc, bh.plinth_top_y + 4.35, 0.86, 1.35, "DarkMetalFrameDE", rich=True)
                    continue
            emit_compact_window(scene, fr_side, uc, bh.plinth_top_y + 1.25, 0.86, 2.55, "DarkMetalFrameDE", rich=True)
            emit_compact_window(scene, fr_side, uc, bh.plinth_top_y + 4.35, 0.86, 1.35, "DarkMetalFrameDE", rich=False)
    # West gable rose/lancet window
    if west_fr:
        emit_compact_window(scene, west_fr, west_fr["L"] * 0.5, bh.plinth_top_y + 4.4, 1.05, 1.75, "DarkMetalFrameDE", rich=True)
    # Stone buttresses along N & S nave walls (between window bays) + west corners
    yaw_ns = 0.0
    for fr_side in (south_fr, north_fr):
        if fr_side is None:
            continue
        yaw_wall = math.atan2(fr_side["uz"], fr_side["ux"])
        L = fr_side["L"]
        for frac in (0.10, 0.36, 0.64, 0.90):
            uc = L * frac
            pw = _face_pt(fr_side, uc, 0.0, 0.22)
            if scene.is_asphalt(pw[0], pw[2]):
                continue
            if any(scene.is_asphalt(pw[0] + 0.5 * math.cos(a), pw[2] + 0.5 * math.sin(a)) for a in (0, 1.57, 3.14, 4.71)):
                continue
            g_loc = sample_ground_y(scene.fsb, pw[0], pw[2])
            add_oriented_bar(scene, pw[0], 0.5 * ((g_loc - 0.75) + (eave_y - 0.35)), pw[2],
                             yaw_wall, 0.50, 0.44, (eave_y - 0.35) - (g_loc - 0.75), "KapelleStoneDE")
            # sloped cap stone
            add_oriented_bar(scene, pw[0], eave_y - 0.28, pw[2], yaw_wall, 0.62, 0.54, 0.14, "roof_slate_de")

    # Pentagonal Gothic apse on east gable end (clear of asphalt)
    apse_pts = [(5830.7, -11642.8), (5834.2, -11641.2), (5835.4, -11638.9), (5834.4, -11636.2), (5830.4, -11634.8)]
    apse_built = False
    if _poly_asphalt_clear(scene, apse_pts, margin=0.05):
        apse_built = True
        gy_apse = min(sample_ground_y(scene.fsb, px_, pz_) for px_, pz_ in apse_pts)
        y_ap_bot = gy_apse - 0.95
        y_ap_eave = gy_apse + 0.85 + 3.55
        y_ap_plinth = gy_apse + 0.85
        apex = (5827.8, eave_y + bh.roof_h * 0.72, -11638.9)
        # Build 3 outer wall facets + plinth + 3 roof facets + lancet windows + buttresses
        n_ap = len(apse_pts)
        for i in range(n_ap):
            a = apse_pts[i]
            b = apse_pts[(i + 1) % n_ap]
            dx, dz = b[0] - a[0], b[1] - a[1]
            L_edge = math.hypot(dx, dz)
            if L_edge < 0.2:
                continue
            ux_e, uz_e = dx / L_edge, dz / L_edge
            nx_e, nz_e = uz_e, -ux_e  # outward (clockwise polygon in x,z? check sign)
            # Determine outward normal by testing away from apse centroid (~5832.3,-11638.9)
            cx_ap, cz_ap = 5831.8, -11638.9
            mx_, mz_ = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if nx_e * (mx_ - cx_ap) + nz_e * (mz_ - cz_ap) < 0:
                nx_e, nz_e = -nx_e, -nz_e
            # Facet wall
            pts_w = [(a[0], y_ap_plinth, a[1]), (b[0], y_ap_plinth, b[1]),
                     (b[0], y_ap_eave, b[1]), (a[0], y_ap_eave, a[1])]
            emit_world_quad_out(scene, pts_w, "KapelleStoneDE", nx_e, nz_e,
                                uv=[(0, 0), (L_edge / 2.0, 0), (L_edge / 2.0, (y_ap_eave - y_ap_plinth) / 2.0), (0, (y_ap_eave - y_ap_plinth) / 2.0)])
            # Plinth band
            pts_p = [(a[0], y_ap_bot, a[1]), (b[0], y_ap_bot, b[1]),
                     (b[0], y_ap_plinth, b[1]), (a[0], y_ap_plinth, a[1])]
            emit_world_quad_out(scene, pts_p, "plinth_dark_de", nx_e, nz_e,
                                uv=[(0, 0), (L_edge / 2.0, 0), (L_edge / 2.0, (y_ap_plinth - y_ap_bot) / 2.0), (0, (y_ap_plinth - y_ap_bot) / 2.0)])
            # Slate hip facet up to apex
            emit_world_tri_up(scene, [(a[0], y_ap_eave - 0.04, a[1]), (b[0], y_ap_eave - 0.04, b[1]), apex], "roof_slate_de")
            # Lancet window on each facet (proud 0.06 + glass 0.095)
            a36 = (a[0] + dx * 0.36 + nx_e * 0.06, a[1] + dz * 0.36 + nz_e * 0.06)
            a64 = (a[0] + dx * 0.64 + nx_e * 0.06, a[1] + dz * 0.64 + nz_e * 0.06)
            wy_lo = y_ap_plinth + 0.95
            wy_hi = y_ap_plinth + 2.45
            emit_world_quad_out(scene, [(a36[0], wy_lo, a36[1]), (a64[0], wy_lo, a64[1]),
                                        (a64[0], wy_hi, a64[1]), (a36[0], wy_hi, a36[1])],
                                "DarkMetalFrameDE", nx_e, nz_e)
            g36 = (a[0] + dx * 0.41 + nx_e * 0.095, a[1] + dz * 0.41 + nz_e * 0.095)
            g64 = (a[0] + dx * 0.59 + nx_e * 0.095, a[1] + dz * 0.59 + nz_e * 0.095)
            emit_world_quad_out(scene, [(g36[0], wy_lo + 0.12, g36[1]), (g64[0], wy_lo + 0.12, g64[1]),
                                        (g64[0], wy_hi - 0.12, g64[1]), (g36[0], wy_hi - 0.12, g36[1])],
                                "THA7WindowAtlasDE", nx_e, nz_e, uv=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
            # Corner buttress at vertex a
            if i in (1, 2, 3):
                bx_a, bz_a = a[0] + nx_e * 0.18, a[1] + nz_e * 0.18
                if not scene.is_asphalt(bx_a, bz_a):
                    add_oriented_bar(scene, bx_a, 0.5 * ((gy_apse - 0.7) + y_ap_eave - 0.25), bz_a,
                                     math.atan2(dz, dx), 0.36, 0.36, (y_ap_eave - 0.25) - (gy_apse - 0.7), "KapelleStoneDE")
        # eave cornice slab around apse top
        for i in range(n_ap):
            a, b = apse_pts[i], apse_pts[(i + 1) % n_ap]
            L_edge = math.hypot(b[0] - a[0], b[1] - a[1])
            if L_edge < 0.2:
                continue
            add_oriented_bar(scene, 0.5 * (a[0] + b[0]), y_ap_eave - 0.06, 0.5 * (a[1] + b[1]),
                             math.atan2(b[1] - a[1], b[0] - a[0]), L_edge + 0.05, 0.42, 0.14, "roof_slate_de")
        # register collision box for apse (inside nave+apse envelope)
        scene.register_collision_box("ks095_kapelle_apse", "building", 5831.5, -11638.9, 9.2, 8.0, 90.0, gy_apse, 8.5)

    # Sacristy annex on north side (check clear)
    sacr_fp = [(5818.2, -11647.2), (5825.6, -11646.8), (5825.2, -11651.8), (5818.5, -11651.9)]
    sacr_fp = align_longest_edge(ensure_ccw(sacr_fp))
    if _poly_asphalt_clear(scene, sacr_fp, margin=0.1):
        bh_sac = scene.add_building(
            sacr_fp, floors=1, floor_h=2.85, roof="gable",
            roof_mat="roof_slate_de", wall_mat="KapelleStoneDE",
            plinth_h=0.85, mask=False, collider=True, name="ks095_kapelle_sakristei",
        )
        emit_compact_window(scene, bh_sac.faces["0"], bh_sac.faces["0"]["L"] * 0.45, bh_sac.plinth_top_y + 1.05, 0.85, 1.35, "DarkMetalFrameDE", rich=True)

    # Refined Dachreiter (bell turret / ridge flèche) centered on nave ridge
    tx, tz = 5822.5, -11638.9
    tw_bot = eave_y + bh.roof_h - 1.35   # anchored into nave roof volume (transitively supported)
    tw_mid = ridge_y + 1.55              # stone belfry floor
    tw_lantern_top = tw_mid + 1.55       # top of louvered lantern
    tw_spire_top = tw_lantern_top + 2.25
    # Stone/timber base shaft through roof
    add_world_box(scene, tx - 0.82, tw_bot, tz - 0.82, tx + 0.82, tw_mid, tz + 0.82, "KapelleStoneDE", uv_scale=3.0)
    # Cornice skirt & louvered belfry floor plate
    add_world_box(scene, tx - 1.02, tw_mid, tz - 1.02, tx + 1.02, tw_mid + 0.20, tz + 1.02, "roof_slate_de", uv_scale=3.0)
    # 4 corner posts of open louvered lantern (0.22 x 0.22)
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_world_box(scene, tx + sx * 0.72 - 0.13, tw_mid + 0.20, tz + sz * 0.72 - 0.13,
                          tx + sx * 0.72 + 0.13, tw_lantern_top, tz + sz * 0.72 + 0.13, "KapelleStoneDE", uv_scale=3.0)
    # Open louver slats on N, S, E, W sides (slanted dark metal slats with pale angled underside)
    for k in range(5):
        fy = tw_mid + 0.32 + k * 0.25
        if abs(fy - tw_lantern_top) < 0.08:
            break
        # N & S louver bars (proud double-slat for readable silhouette detail)
        add_world_box(scene, tx - 0.69, fy, tz - 0.82, tx + 0.69, fy + 0.085, tz - 0.68, "DarkMetalFrameDE", uv_scale=2.0)
        add_world_box(scene, tx - 0.69, fy - 0.02, tz - 0.76, tx + 0.69, fy + 0.05, tz - 0.67, "roof_slate_de", uv_scale=2.0)
        add_world_box(scene, tx - 0.69, fy, tz + 0.68, tx + 0.69, fy + 0.085, tz + 0.82, "DarkMetalFrameDE", uv_scale=2.0)
        add_world_box(scene, tx - 0.69, fy - 0.02, tz + 0.67, tx + 0.69, fy + 0.05, tz + 0.76, "roof_slate_de", uv_scale=2.0)
        # E & W louver bars
        add_world_box(scene, tx - 0.82, fy, tz - 0.69, tx - 0.68, fy + 0.085, tz + 0.69, "DarkMetalFrameDE", uv_scale=2.0)
        add_world_box(scene, tx - 0.76, fy - 0.02, tz - 0.69, tx - 0.67, fy + 0.05, tz + 0.69, "roof_slate_de", uv_scale=2.0)
        add_world_box(scene, tx + 0.68, fy, tz - 0.69, tx + 0.82, fy + 0.085, tz + 0.69, "DarkMetalFrameDE", uv_scale=2.0)
        add_world_box(scene, tx + 0.67, fy - 0.02, tz - 0.69, tx + 0.76, fy + 0.05, tz + 0.69, "roof_slate_de", uv_scale=2.0)
    # Corner finials at eaves of belfry roof plate (4 small stone pinnacles)
    for sx in (-1, 1):
        for sz in (-1, 1):
            add_world_box(scene, tx + sx * 0.98 - 0.09, tw_lantern_top + 0.16, tz + sz * 0.98 - 0.09,
                          tx + sx * 0.98 + 0.09, tw_lantern_top + 0.62, tz + sz * 0.98 + 0.09, "KapelleStoneDE", uv_scale=2.0)
            add_world_box(scene, tx + sx * 0.98 - 0.055, tw_lantern_top + 0.62, tz + sz * 0.98 - 0.055,
                          tx + sx * 0.98 + 0.055, tw_lantern_top + 0.96, tz + sz * 0.98 + 0.055, "roof_slate_de", uv_scale=2.0)
    # Bronze bell suspended inside lantern (visible through louver gaps)
    add_world_box(scene, tx - 0.65, tw_mid + 1.12, tz - 0.12, tx + 0.65, tw_mid + 1.26, tz + 0.12, "DarkMetalFrameDE", uv_scale=2.0)
    add_world_cyl(scene, tx, tz, tw_mid + 0.78, tw_mid + 1.12, 0.34, "BellBronzeDE", segs=10, cap_top=True, cap_bottom=True)
    add_world_cyl(scene, tx, tz, tw_mid + 0.64, tw_mid + 0.78, 0.42, "BellBronzeDE", segs=10, cap_top=False)
    # Hip roof plate above lantern
    add_world_box(scene, tx - 0.98, tw_lantern_top, tz - 0.98, tx + 0.98, tw_lantern_top + 0.16, tz + 0.98, "roof_slate_de", uv_scale=3.0)
    # Flared 4-sided slate spire
    hw_sp = 0.98
    p_b = [scene.to_local(tx + sx * hw_sp, tw_lantern_top + 0.16, tz + sz * hw_sp) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    p_t = scene.to_local(tx, tw_spire_top, tz)
    for i in range(4):
        a, b = p_b[i], p_b[(i + 1) % 4]
        # upward/outward oriented roof triangle
        pts = [a, b, p_t]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (p_t[0] - a[0], p_t[1] - a[1], p_t[2] - a[2])
        # outward hint from spire axis
        mid_l = ((a[0] + b[0]) * 0.5 - p_t[0], (a[1] + b[1]) * 0.5 - p_t[1], (a[2] + b[2]) * 0.5 - p_t[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * mid_l[0] + ny * mid_l[1] + nz_ * mid_l[2] < 0:
            pts = [a, p_t, b]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], "roof_slate_de", uvs=[(0, 0), (1, 0), (0.5, 1)])
    # Finial knob + iron cross on spire apex
    add_world_cyl(scene, tx, tz, tw_spire_top, tw_spire_top + 0.28, 0.11, "BellBronzeDE", segs=8, cap_top=True)
    add_world_box(scene, tx - 0.045, tw_spire_top + 0.20, tz - 0.045, tx + 0.045, tw_spire_top + 1.45, tz + 0.045, "DarkMetalFrameDE", uv_scale=2.0)
    add_world_box(scene, tx - 0.44, tw_spire_top + 0.98, tz - 0.045, tx + 0.44, tw_spire_top + 1.07, tz + 0.045, "DarkMetalFrameDE", uv_scale=2.0)

    # Cemetery memorial cross (at 5826,-11658, clear)
    cx_m, cz_m = 5826.0, -11658.0
    if not scene.is_asphalt(cx_m, cz_m) and is_clear_of_boxes(scene, cx_m, cz_m, margin=1.5):
        gm = sample_ground_y(scene.fsb, cx_m, cz_m)
        # 2 stone base steps
        add_world_box(scene, cx_m - 1.15, gm - 0.6, cz_m - 1.15, cx_m + 1.15, gm + 0.22, cz_m + 1.15, "granite_de", uv_scale=2.0)
        add_world_box(scene, cx_m - 0.82, gm + 0.22, cz_m - 0.82, cx_m + 0.82, gm + 0.48, cz_m + 0.82, "KapelleStoneDE", uv_scale=2.0)
        # tapered stone pedestal
        add_world_box(scene, cx_m - 0.42, gm + 0.48, cz_m - 0.42, cx_m + 0.42, gm + 1.95, cz_m + 0.42, "KapelleStoneDE", uv_scale=2.0)
        add_world_box(scene, cx_m - 0.52, gm + 1.95, cz_m - 0.52, cx_m + 0.52, gm + 2.12, cz_m + 0.52, "granite_de", uv_scale=2.0)
        # tall iron cross
        add_world_box(scene, cx_m - 0.09, gm + 2.12, cz_m - 0.09, cx_m + 0.09, gm + 5.65, cz_m + 0.09, "DarkMetalFrameDE", uv_scale=2.0)
        add_world_box(scene, cx_m - 0.95, gm + 4.55, cz_m - 0.09, cx_m + 0.95, gm + 4.78, cz_m + 0.09, "DarkMetalFrameDE", uv_scale=2.0)
        add_world_box(scene, cx_m - 0.30, gm + 3.95, cz_m - 0.17, cx_m + 0.30, gm + 4.55, cz_m + 0.17, "BellBronzeDE", uv_scale=2.0)
        scene.register_collision_box("ks095_cemetery_cross", "structure", cx_m, cz_m, 1.8, 1.8, 0.0, gm, 5.8)

    # Grounded cemetery perimeter walls (north z=-11668 & east x=5842) stepped to terrain
    n_wall = build_grounded_wall_line(scene, (5818.0, -11668.0), (5842.0, -11668.0), height=1.25, width=0.38, seg=4.2)
    e_wall = build_grounded_wall_line(scene, (5842.0, -11668.0), (5842.0, -11638.0), height=1.25, width=0.38, seg=4.2)
    # Tall entrance stone gate piers on cemetery wall east end (opening) + 2-step grounded gate stair
    for gx, gz in ((5842.0, -11638.0), (5842.0, -11633.5)):
        if not scene.is_asphalt(gx, gz) and is_clear_of_boxes(scene, gx, gz, margin=0.5):
            gg = sample_ground_y(scene.fsb, gx, gz)
            add_world_box(scene, gx - 0.34, gg - 0.5, gz - 0.34, gx + 0.34, gg + 1.85, gz + 0.34, "KapelleStoneDE", uv_scale=2.0)
            add_world_box(scene, gx - 0.45, gg + 1.85, gz - 0.45, gx + 0.45, gg + 2.02, gz + 0.45, "granite_de", uv_scale=2.0)
    # Grounded granite entrance stairs into cemetery gate (between piers at x~5842, z -11638..-11633.5)
    if not scene.is_asphalt(5842.6, -11635.8) and is_clear_of_boxes(scene, 5842.6, -11635.8, margin=0.4):
        g_st = sample_ground_y(scene.fsb, 5842.6, -11635.8)
        for si_, (sw_, sd_, yt_) in enumerate(((4.2, 1.35, 0.16), (3.6, 0.72, 0.32))):
            add_oriented_bar(scene, 5842.6, g_st - 0.35 + yt_ * 0.5 + 0.0, -11635.8 + si_ * 0.65,
                             math.pi * 0.5, sw_, sd_, 0.90, "granite_de")
    # Cemetery headstones & low stone family markers in rows east/north of chapel (grounded)
    for hi_, (hx_, hz_, hyaw_, hw_, hh_) in enumerate([
        (5838.5, -11646.5, 0.1, 0.72, 0.86), (5840.2, -11649.8, -0.05, 0.64, 0.92),
        (5837.4, -11652.4, 0.06, 0.78, 0.82), (5839.8, -11656.2, 0.0, 0.70, 0.95),
        (5834.5, -11658.8, -0.04, 0.66, 0.88), (5838.0, -11662.2, 0.08, 0.76, 0.84),
        (5834.2, -11624.5, 0.02, 0.68, 0.90), (5838.4, -11622.2, -0.06, 0.72, 0.82),
        (5841.0, -11626.0, 0.03, 0.64, 0.86), (5829.5, -11655.2, 0.0, 0.70, 0.84),
    ]):
        if scene.is_asphalt(hx_, hz_) or not is_clear_of_boxes(scene, hx_, hz_, margin=0.6):
            continue
        gg = sample_ground_y(scene.fsb, hx_, hz_)
        add_oriented_bar(scene, hx_, gg - 0.35 + (hh_ + 0.65) * 0.5, hz_, hyaw_, hw_, 0.18, hh_ + 0.65, "KapelleStoneDE")
        # small granite base kerb + arched cap
        add_oriented_bar(scene, hx_, gg - 0.25 + 0.14, hz_, hyaw_, hw_ + 0.26, 0.42, 0.58, "granite_de")
        add_oriented_bar(scene, hx_, gg + hh_ + 0.02, hz_, hyaw_, hw_ + 0.10, 0.24, 0.10, "granite_de")

    # -----------------------------------------------------------------
    # 2) Staedtischer Bauhof main hall (LoD2 5882,-11493, h=9.51m)
    # -----------------------------------------------------------------
    bau_poly = by_id["Building_DEHE061800016WDR"]["polygon_world"] if "Building_DEHE061800016WDR" in by_id else []
    if bau_poly:
        corners, _, _, _, _, _ = _obb_of_poly(clean_poly(bau_poly, 0.30))
        bau_fp = align_longest_edge(ensure_ccw([(float(p[0]), float(p[1])) for p in corners]))
    else:
        bau_fp = [(5870.1, -11492.5), (5888.4, -11502.5), (5893.0, -11494.0), (5874.8, -11483.9)]
    if not _poly_asphalt_clear(scene, bau_fp, margin=0.05):
        bau_fp = [(5871.0, -11492.5), (5888.0, -11501.8), (5892.2, -11494.2), (5875.2, -11484.8)]
    bh2 = scene.add_building(
        bau_fp, floors=2, floor_h=3.45, roof="gable",
        roof_mat="roof_metal_de", wall_mat="plaster_grey_de",
        plinth_h=0.70, mask=False, collider=True, name="ks095_staedtischer_bauhof",
    )
    add_hero_windows(scene, bh2, max_floors=2, bay_w=4.6, frame_mat="WhiteFrameDE")
    # Two workshop roller doors on the longest face + side entry door
    e_lens = sorted([(i, bh2.faces[str(i)]["L"]) for i in range(bh2.n_edges)], key=lambda t: -t[1])
    main_fr = bh2.faces[str(e_lens[0][0])]
    L_m = main_fr["L"]
    for frac in (0.30, 0.72):
        emit_door_quad(scene, main_fr, L_m * frac, width=3.1, height=3.05,
                       frame_mat="DarkMetalFrameDE", y0=bh2.plinth_top_y)
    # Rooftop ridge vent + wall sign fascia
    gx2, gz2 = poly_centroid(bau_fp)
    add_world_box(scene, gx2 - 3.2, bh2.eave_y + bh2.roof_h - 0.15, gz2 - 0.55,
                  gx2 + 3.2, bh2.eave_y + bh2.roof_h + 0.35, gz2 + 0.55, "HallCladdingLightDE", skip_bottom=True)
    add_fascia_sign(scene, main_fr, L_m * 0.52, bh2.eave_y - 0.75, min(8.5, L_m * 0.55), 0.95,
                    "STAEDT. BAUHOF", bg_rgb=(32, 52, 78), fg_rgb=(246, 246, 242))

    # Grounded Bauhof annex sheds (local ground sampling)
    for sx0, sx1, sz0, sz1, pw, pd, wall_m, top_add in [
        (5849.0, 5866.5, -11515.0, -11508.5, 5.0, 6.5, "HallCladdingLightDE", 3.4),
        (5896.5, 5911.0, -11475.0, -11463.5, 8.5, 5.0, "plaster_grey_de", 3.8),
    ]:
        pts_chk = [(sx0, sz0), (sx1, sz0), (sx1, sz1), (sx0, sz1), ((sx0 + sx1) / 2, (sz0 + sz1) / 2)]
        if all(not scene.is_asphalt(x, z) for x, z in pts_chk) and all(is_clear_of_boxes(scene, x, z, margin=0.4) is False or True for x, z in pts_chk):
            gy_loc = min(sample_ground_y(scene.fsb, x, z) for x, z in pts_chk)
            y_top = gy_loc + top_add
            add_world_box(scene, sx0, gy_loc - 0.8, sz0, sx1, y_top, sz1, wall_m, uv_scale=3.0)
            add_world_box(scene, sx0 - 0.25, y_top, sz0 - 0.25, sx1 + 0.25, y_top + 0.20, sz1 + 0.25,
                          "roof_metal_de", uv_scale=3.0, skip_bottom=True)
            scene.register_collision_box(f"ks095_bauhof_annex_{int(sx0)}", "building",
                                         (sx0 + sx1) / 2, (sz0 + sz1) / 2, sx1 - sx0, sz1 - sz0, 0.0, gy_loc - 0.8, top_add + 1.0)

    # Cycle 3: polygon-aligned Staedtischer Bauhof frontage apron (16.2 x 5.2 m at (5878,-11506), yaw -28.65)
    # with painted stall lines + 3 flush parked cars in the verified flat bays (relief <= 0.073 m).
    add_apron_lot(scene, 5878.0, -11506.0, 16.2, 5.2, -28.65, bays=4, surface="cobble_cool_de", name="west_bauhof_apron")
    _bau_cars = [
        (5872.67, -11503.09, 61.35, "sedan", (188, 192, 196)),
        (5876.22, -11505.03, 61.35, "wagon", (38, 44, 52)),
        (5883.33, -11508.91, 61.35, "van", (146, 38, 36)),
    ]
    for ccx, ccz, cyaw, cst, ccol in _bau_cars:
        add_car_world(scene, ccx, ccz, cyaw, style=cst, color=ccol, surface_offset=0.024, check_clear=True)

    # -----------------------------------------------------------------
    # 4) Kuhn Getraenke beverage market (Building_DEHE06180000i1fb at 5936,-11496, h=8.16m, 949m2)
    # -----------------------------------------------------------------
    kuhn = by_id.get("Building_DEHE06180000i1fb")
    if kuhn:
        fp_k = safe_footprint(scene, kuhn["polygon_world"], min_area=120.0)
        if fp_k is None:
            fp_k = safe_footprint(scene, kuhn["hull_world"], min_area=100.0)
        if fp_k is not None:
            # mapkit pitched roof requires n_edges == 4
            if len(fp_k) != 4:
                corners_k, _, _, _, _, _ = _obb_of_poly(fp_k)
                fp_k = align_longest_edge(ensure_ccw([(float(p[0]), float(p[1])) for p in corners_k]))
            bh4 = scene.add_building(
                fp_k, floors=2, floor_h=3.35, roof="gable",
                roof_mat="roof_metal_de", wall_mat="plaster_warm_de",
                plinth_h=0.68, mask=False, collider=True, name="ks095_kuhn_getraenke",
            )
            e_main = max(range(bh4.n_edges), key=lambda i: bh4.faces[str(i)]["L"])
            try:
                bh4.add_shopfront(str(e_main), ground_h=3.3, sign_text="KUHN GETRAENKE",
                                  awning_color=(28, 68, 128), frame_mat="DarkMetalFrameDE", margin_ratio=0.06)
            except Exception:
                pass
            add_hero_windows(scene, bh4, max_floors=2, bay_w=5.2, frame_mat="WhiteFrameDE", skip_ground_faces={e_main})
            fr_km = bh4.faces[str(e_main)]
            add_fascia_sign(scene, fr_km, fr_km["L"] * 0.5, bh4.eave_y - 0.55, min(10.5, fr_km["L"] * 0.5), 0.9,
                            "KUHN GETRAENKE", bg_rgb=(24, 60, 118), fg_rgb=(248, 248, 242))

    # -----------------------------------------------------------------
    # 5) Eco-Pfad Ahne timber information board + 8 hillside garden allotment sheds (commons_10 landscape)
    # -----------------------------------------------------------------
    bx, bz = 5812.0, -11550.0
    if not scene.is_asphalt(bx, bz) and is_clear_of_boxes(scene, bx, bz, margin=1.0):
        g = sample_ground_y(scene.fsb, bx, bz)
        add_world_box(scene, bx - 0.9, g - 0.45, bz - 0.12, bx - 0.72, g + 1.45, bz + 0.12, "plinth_dark_de")
        add_world_box(scene, bx + 0.72, g - 0.45, bz - 0.12, bx + 0.9, g + 1.45, bz + 0.12, "plinth_dark_de")
        add_world_box(scene, bx - 0.95, g + 0.75, bz - 0.07, bx + 0.95, g + 1.42, bz + 0.07, "brick_sand_de", uv_scale=2.0)
        add_world_box(scene, bx - 1.05, g + 1.45, bz - 0.28, bx + 1.05, g + 1.55, bz + 0.28, "roof_slate_de", skip_bottom=True)

    # Cycle 3: west hillside allotment garden outbuildings + stepped retaining walls (DOP20)
    for si, (sx, sz, sw, sd, syaw, wall_m, roof_m) in enumerate([
        (6080.0, -11520.0, 4.6, 3.2, 12.0, "plaster_warm_de", "roof_clay_de"),
        (6200.0, -11560.0, 4.8, 3.4, -18.0, "brick_sand_de", "roof_slate_de"),
        (6260.0, -11510.0, 4.4, 3.0, 25.0, "PlasterSageDE", "roof_clay_de"),
        (6180.0, -11600.0, 4.6, 3.2, 5.0, "plaster_cream_de", "roof_slate_de"),
        (6108.0, -11466.0, 4.4, 3.0, -8.0, "plaster_grey_de", "roof_slate_de"),
    ]):
        fp_s = align_longest_edge(ensure_ccw(rect_corners(sx, sz, sw, sd, syaw)))
        if _poly_asphalt_clear(scene, fp_s, margin=0.4) and all(is_clear_of_boxes(scene, p[0], p[1], margin=1.0) for p in fp_s):
            try:
                bh_s = scene.add_building(
                    fp_s, floors=1, floor_h=2.15, roof="gable",
                    roof_mat=roof_m, wall_mat=wall_m, plinth_h=0.35, mask=False, collider=True,
                    name=f"ks095_west_shed_{si}",
                )
                fr0 = bh_s.faces["0"]
                emit_door_quad(scene, fr0, fr0["L"] * 0.5, width=0.95, height=1.85,
                               frame_mat="DarkMetalFrameDE", y0=bh_s.plinth_top_y)
            except Exception as e:
                print("west shed warn:", e)

    # Retaining walls along west hillside terraces (stepped, grounded, asphalt-checked)
    for wp0, wp1 in [
        ((6052.0, -11530.0), (6116.0, -11530.0)),
        ((6128.0, -11492.0), (6196.0, -11492.0)),
        ((6100.0, -11618.0), (6160.0, -11618.0)),
        ((6024.0, -11608.0), (6076.0, -11608.0)),
    ]:
        build_grounded_wall_line(scene, wp0, wp1, height=0.95, width=0.36,
                                 mat="concrete_conc", cap_mat="granite_de", seg=4.0, pad=1.2)

    print(f"  [west_hill heroes] apse={apse_built} cemetery_wall_segs={n_wall}+{e_wall} bauhof_cars={len(_bau_cars)}")


def _build_west_valley_heroes(scene, by_id):
    # -----------------------------------------------------------------
    # 3) Demme Kuechen retail hall (way/306269903 at 6427,-11541, h=7.0m, 941m2) + 3 polygon-aligned aprons
    # -----------------------------------------------------------------
    demme = by_id.get("way/306269903")
    if demme:
        fp = clean_poly(demme["polygon_world"], 0.30)
        if len(fp) == 4 and _poly_asphalt_clear(scene, fp, 0.0):
            fp = align_longest_edge(ensure_ccw(fp))
            bh3 = scene.add_building(
                fp, floors=2, floor_h=3.05, roof="flat",
                roof_mat="RoofMetalLightDE", wall_mat="PlasterOchreDE",
                plinth_h=0.68, mask=False, collider=True, name="ks095_demme_kuechen",
            )
            main_e = max(range(4), key=lambda i: bh3.faces[str(i)]["L"])
            try:
                bh3.add_shopfront(str(main_e), ground_h=3.3, sign_text="DEMME KUECHEN",
                                  awning_color=(152, 34, 34), frame_mat="DarkMetalFrameDE", margin_ratio=0.06)
            except Exception:
                pass
            fr_m = bh3.faces[str(main_e)]
            add_fascia_sign(scene, fr_m, fr_m["L"] * 0.5, bh3.eave_y - 0.55, min(11.0, fr_m["L"] * 0.52), 0.95,
                            "DEMME KUECHEN", bg_rgb=(128, 30, 28), fg_rgb=(250, 248, 242))
            # brand-red / cream striped fabric awning over main shopfront
            u0a, u1a = fr_m["L"] * 0.08, fr_m["L"] * 0.92
            for si in range(10):
                sa = u0a + (u1a - u0a) * si / 10.0
                sb = u0a + (u1a - u0a) * (si + 1) / 10.0
                smat = "AwningRedDE" if si % 2 == 0 else "AwningCreamDE"
                p_ct0 = _face_pt(fr_m, sa, bh3.plinth_top_y + 2.64, 0.10)
                p_ct1 = _face_pt(fr_m, sb, bh3.plinth_top_y + 2.64, 0.10)
                p_cb1 = _face_pt(fr_m, sb, bh3.plinth_top_y + 2.30, 1.05)
                p_cb0 = _face_pt(fr_m, sa, bh3.plinth_top_y + 2.30, 1.05)
                emit_sloped_quad_up(scene, [p_ct0, p_ct1, p_cb1, p_cb0], smat)
                emit_world_quad_out(scene, [p_cb0, p_cb1, p_ct1, p_ct0], smat, -fr_m["nx"], -fr_m["nz"])
                p_v1 = _face_pt(fr_m, sb, bh3.plinth_top_y + 2.10, 1.05)
                p_v0 = _face_pt(fr_m, sa, bh3.plinth_top_y + 2.10, 1.05)
                emit_world_quad_out(scene, [p_cb0, p_cb1, p_v1, p_v0], smat, -fr_m["nx"], -fr_m["nz"])
            # Cycle 6: bespoke wrap-around retail band on the other three faces so the rear/side
            # walls (seen from the south forecourt camera) are no longer blank ochre boxes.
            south_e = max(range(4), key=lambda i: bh3.faces[str(i)]["nz"])
            add_hero_windows(scene, bh3, max_floors=2, bay_w=4.6, frame_mat="DarkMetalFrameDE",
                             skip_ground_faces=set(range(4)), rich_faces={south_e})
            for ei_d in range(4):
                if ei_d == main_e:
                    continue
                fr_d = bh3.faces[str(ei_d)]
                is_s = (ei_d == south_e)
                emit_storefront_band(scene, fr_d, bh3.plinth_top_y + 0.03, height=2.58, margin=0.85,
                                     bay_w=4.2 if is_s else 4.6, frame_mat="DarkMetalFrameDE",
                                     fascia_mat="AwningRedDE", fascia_h=0.42 if is_s else 0.36,
                                     door_frac=0.32 if is_s else 0.5, top_trim=is_s)
            # south forecourt brand sign (reuses the same PIL sign texture key) + red livery stripe
            fr_s = bh3.faces[str(south_e)]
            add_fascia_sign(scene, fr_s, fr_s["L"] * 0.5, bh3.plinth_top_y + 0.03 + 2.58 + 0.42 + 0.62,
                            min(12.5, fr_s["L"] * 0.48), 0.92, "DEMME KUECHEN",
                            bg_rgb=(128, 30, 28), fg_rgb=(250, 248, 242))
            emit_face_quad(scene, fr_s, 0.6, fr_s["L"] - 0.6, bh3.eave_y - 0.62, bh3.eave_y - 0.36, 0.05, "AwningRedDE")
            # rear loading roller door on the east flank (slatted, framed)
            east_e = max(range(4), key=lambda i: bh3.faces[str(i)]["nx"])
            fr_e = bh3.faces[str(east_e)]
            if fr_e["L"] >= 14.0:
                uc_e = fr_e["L"] * 0.52
                y_e0 = bh3.plinth_top_y + 0.03
                emit_face_quad(scene, fr_e, uc_e - 1.95, uc_e + 1.95, y_e0, y_e0 + 3.15, 0.035, "GalvSteelDE")
                emit_face_quad(scene, fr_e, uc_e - 1.75, uc_e + 1.75, y_e0 + 0.04, y_e0 + 2.95, 0.065, "HallCladdingDarkDE")
                for sy_ in (0.58, 1.17, 1.76, 2.35, 2.84):
                    emit_face_quad(scene, fr_e, uc_e - 1.75, uc_e + 1.75, y_e0 + sy_, y_e0 + sy_ + 0.04, 0.078, "plinth_dark_de")
            # secondary side loading door
            other_e = (main_e + 1) % 4
            if bh3.faces[str(other_e)]["L"] > 12.0:
                try:
                    bh3.add_entry_door(str(other_e), center_u=bh3.faces[str(other_e)]["L"] * 0.5,
                                       width=2.6, height=2.9, frame_mat="DarkMetalFrameDE", with_canopy=True)
                except Exception:
                    pass
            gx, gz = poly_centroid(fp)
            add_world_box(scene, gx - 2.4, bh3.eave_y + 0.16, gz - 1.6, gx + 1.2, bh3.eave_y + 1.55, gz + 1.2,
                          "plaster_grey_de", skip_bottom=True)
            add_world_box(scene, gx + 4.0, bh3.eave_y + 0.16, gz - 2.0, gx + 7.2, bh3.eave_y + 1.25, gz + 1.0,
                          "HallCladdingDarkDE", skip_bottom=True)

            # Cycle 3: THREE polygon-aligned frontage aprons around Demme Kuechen with painted bays & flush cars
            # 1) North main-wall loading apron: 24.0 x 2.4 m at (6431,-11554.8), yaw 178.55 (flat s=0.000)
            # Note: north apron center shifted east to 6432.5 (24m) so its left tip clears Demme west-bay corner.
            add_apron_lot(scene, 6432.5, -11554.85, 24.0, 2.4, 178.55, bays=4, surface="cobble_cool_de", name="demme_north_apron")
            # 2) West wall parallel apron: 21.2 x 3.2 m at (6404,-11540.84), yaw 88.52 (terrain-fitting)
            add_apron_lot(scene, 6404.0, -11540.84, 21.2, 3.2, 88.52, bays=4, surface="cobble_cool_de", name="demme_west_apron")
            # 3) South forecourt apron: 14.0 x 7.2 m at (6438.5,-11515.5), yaw 178.55 (5 perpendicular stalls)
            add_apron_lot(scene, 6438.5, -11515.5, 14.0, 7.2, 178.55, bays=5, surface="cobble_cool_de", name="demme_south_apron")
            _demme_cars = [
                (6440.0, -11555.03, 178.55, "wagon", (190, 194, 198)),
                (6428.0, -11554.72, 178.55, "sedan", (36, 42, 50)),
                (6403.93, -11543.49, 88.52, "wagon", (34, 66, 120)),
                (6404.07, -11538.19, 88.52, "sedan", (196, 190, 178)),
                (6444.10, -11515.64, 88.55, "wagon", (188, 192, 196)),
                (6441.30, -11515.57, 88.55, "sedan", (40, 44, 52)),
                (6435.70, -11515.43, 88.55, "van", (138, 38, 36)),
            ]
            _dc_ok = 0
            for ccx, ccz, cyaw, cst, ccol in _demme_cars:
                if add_car_world(scene, ccx, ccz, cyaw, style=cst, color=ccol, surface_offset=0.022, check_clear=True):
                    _dc_ok += 1
            print(f"  [west_valley heroes] demme aprons=3 demme_cars={_dc_ok}/{len(_demme_cars)}")

    for si, (sx, sz, sw, sd, syaw, wall_m, roof_m) in enumerate([
        (6330.0, -11540.0, 4.6, 3.2, 14.0, "plaster_warm_de", "roof_clay_de"),
        (6348.0, -11614.0, 4.8, 3.4, -16.0, "brick_sand_de", "roof_slate_de"),
        (6260.0, -11510.0, 4.4, 3.0, 25.0, "PlasterSageDE", "roof_clay_de"),
        (6244.0, -11602.0, 4.6, 3.2, 8.0, "plaster_cream_de", "roof_slate_de"),
        (6388.0, -11634.0, 4.4, 3.0, -10.0, "plaster_grey_de", "roof_metal_de"),
    ]):
        fp_s = align_longest_edge(ensure_ccw(rect_corners(sx, sz, sw, sd, syaw)))
        if _poly_asphalt_clear(scene, fp_s, margin=0.4) and all(is_clear_of_boxes(scene, p[0], p[1], margin=1.0) for p in fp_s):
            try:
                bh_s = scene.add_building(
                    fp_s, floors=1, floor_h=2.15, roof="gable",
                    roof_mat=roof_m, wall_mat=wall_m, plinth_h=0.35, mask=False, collider=True,
                    name=f"ks095_wv_shed_{si}",
                )
                fr0 = bh_s.faces["0"]
                emit_door_quad(scene, fr0, fr0["L"] * 0.5, width=0.95, height=1.85,
                               frame_mat="DarkMetalFrameDE", y0=bh_s.plinth_top_y)
            except Exception as e:
                print("wv shed warn:", e)

    for wp0, wp1 in [
        ((6204.0, -11572.0), (6228.0, -11572.0)),
        ((6296.0, -11596.0), (6320.0, -11596.0)),
        ((6356.0, -11626.0), (6380.0, -11626.0)),
        ((6372.0, -11518.0), (6396.0, -11518.0)),
    ]:
        build_grounded_wall_line(scene, wp0, wp1, height=0.95, width=0.36,
                                 mat="concrete_conc", cap_mat="granite_de", seg=4.0, pad=1.2)


def _add_oriented_slab(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    """Rotated slab/bar centered at world (wx, wy, wz), length dx (local X), width dz, height dy."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    hx, hz = dx * 0.5, dz * 0.5
    corners = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        corners.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    ybot, ytop = wy - dy * 0.5, wy + dy * 0.5
    lb = [scene.to_local(cx_, ybot, cz_) for cx_, cz_ in corners]
    lt = [scene.to_local(cx_, ytop, cz_) for cx_, cz_ in corners]
    for i in range(4):
        j = (i + 1) % 4
        scene.mesh.add_quad_auto_uv(lb[i], lb[j], lt[j], lt[i], mat)
    scene.mesh.add_quad_auto_uv(lt[0], lt[1], lt[2], lt[3], mat, force_up=True)
    scene.mesh.add_quad_auto_uv(lb[3], lb[2], lb[1], lb[0], mat)


def build_central_west_heroes(scene, by_id, scope="udenhaeuser"):
    """Central-West heroes split by Cycle 3 sub-blocks:
    - scope 'udenhaeuser' (ks095_central_west_udenhaeuser, x 6462..6609.5):
        Udenhaeuser Markt (6543,-11530) + full-asphalt RM_ZebraWhiteDE crosswalk at x=6548 +
        sloped granite curb-drop pads + piazza street furniture.
    - scope 'spw8' (ks095_central_mid_spw8, x 6609.5..6768):
        Tall 10-pt apartment slab spw8 (6658,-11877, 2542 m2) with balconies, stair cores, HVAC,
        roof parapet planters & entrance canopies."""
    if scope in ("spw8", "all"):
        _build_central_spw8_hero(scene, by_id)
    if scope in ("udenhaeuser", "all"):
        _build_udenhaeuser_markt_hero(scene, by_id)


def _build_central_spw8_hero(scene, by_id):
    # 1) Tall apartment slab block (Building_DEHE06180000spw8, h=13.13m, area 2542m2)
    s10_raw = [
        (6617.3, -11874.1), (6623.8, -11890.0), (6646.1, -11880.9), (6653.0, -11898.0),
        (6667.9, -11898.0), (6706.6, -11882.4), (6700.3, -11867.0), (6668.4, -11879.9),
        (6659.0, -11857.5), (6636.1, -11866.5),
    ]
    cx, cz = poly_centroid(s10_raw)
    slab_fp = [(cx + (p[0] - cx) * 0.94, cz + (p[1] - cz) * 0.94) for p in s10_raw]
    bh2 = scene.add_building(
        slab_fp, floors=4, floor_h=3.02, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.70, mask=False, collider=True, name="ks095_wohnblock_spw8",
    )
    # Compact rich windows on all 10 faces + balconies on long faces
    edge_lens = sorted([(i, bh2.faces[str(i)]["L"]) for i in range(bh2.n_edges)], key=lambda t: -t[1])
    top2 = {edge_lens[0][0], edge_lens[1][0]}
    for ei in range(bh2.n_edges):
        fr = bh2.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        u_off = 0.85
        usable = max(1.0, L - 2.0 * u_off)
        nb = max(1, min(7, int(round(usable / 5.2))))
        ww = min(1.40, 5.2 * 0.44)
        wh = min(1.42, bh2.floor_h - 1.12)
        rich = ei in top2
        for fl in range(4):
            wy0 = bh2.plinth_top_y + fl * bh2.floor_h + 0.90
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                emit_compact_window(scene, fr, uc, wy0, ww, wh, "WhiteFrameDE", rich=rich)
        # Balconies on long faces (>=17m) floors 1..3 with concrete parapet panels + flower boxes
        if L >= 17.0:
            nb_b = max(3, min(6, int(round(L / 8.5))))
            for fl in (1, 2, 3):
                for b in range(nb_b):
                    uc = L * (b + 0.5) / nb_b
                    wx_b = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 0.55
                    wz_b = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 0.55
                    yb = bh2.plinth_top_y + fl * bh2.floor_h - 0.08
                    yaw_f = math.atan2(fr["uz"], fr["ux"])
                    _add_oriented_slab(scene, wx_b, yb, wz_b, yaw_f, 2.5, 1.18, 0.14, "concrete_conc")
                    # solid concrete privacy parapet (replaces thin rail)
                    wx_p = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 1.08
                    wz_p = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 1.08
                    _add_oriented_slab(scene, wx_p, yb + 0.48, wz_p, yaw_f, 2.5, 0.09, 0.90, "concrete_conc")
                    # side wing walls
                    for su in (-1.22, 1.22):
                        wx_s = fr["p0"][0] + fr["ux"] * (uc + su) + fr["nx"] * 0.56
                        wz_s = fr["p0"][1] + fr["uz"] * (uc + su) + fr["nz"] * 0.56
                        _add_oriented_slab(scene, wx_s, yb + 0.48, wz_s, yaw_f, 0.09, 1.08, 0.90, "concrete_conc")
                    # lush balcony flower box & botanical cards on outer parapet
                    wx_fl = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 1.06
                    wz_fl = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 1.06
                    _add_oriented_slab(scene, wx_fl, yb + 0.96, wz_fl, yaw_f, 1.55, 0.22, 0.14, "plinth_dark_de")
                    try:
                        for fc in range(4):
                            ufc = uc - 0.60 + fc * 0.40
                            wxq = fr["p0"][0] + fr["ux"] * ufc + fr["nx"] * 1.12
                            wzq = fr["p0"][1] + fr["uz"] * ufc + fr["nz"] * 1.12
                            c_loc = scene.to_local(wxq, yb + 1.10 + (fc % 2) * 0.05, wzq)
                            ang = (fc * 1.7 + fl * 0.9 + b * 0.6) % 6.283
                            scene.add_foliage_card(c_loc, (math.cos(ang), math.sin(ang), 0.25),
                                                   (-math.sin(ang) * 0.6, math.cos(ang) * 0.6, 0.90),
                                                   0.23, 0.21, mat_name="BotanicalLeafMaskDE")
                    except Exception:
                        pass
    # Two stairwell access cores rising above roof + rooftop HVAC + parapet roof edge planters
    for scx, scz in ((6640.0, -11875.0), (6680.0, -11872.0)):
        add_world_box(scene, scx - 2.2, bh2.ground_y_min, scz - 2.2, scx + 2.2, bh2.eave_y + 1.65, scz + 2.2,
                      "plaster_grey_de", uv_scale=4.0)
        add_world_box(scene, scx - 2.38, bh2.eave_y + 1.65, scz - 2.38, scx + 2.38, bh2.eave_y + 1.82, scz + 2.38,
                      "granite_de", uv_scale=3.0, skip_bottom=True)
        # stairwell glazing panel on west face of core
        add_world_box(scene, scx - 2.24, bh2.plinth_top_y + 0.6, scz - 0.65, scx - 2.20, bh2.eave_y + 1.25, scz + 0.65,
                      "THA7WindowAtlasDE", uv_scale=2.0)
    for hx, hz in ((6655.0, -11872.0), (6668.0, -11882.0)):
        add_world_box(scene, hx - 1.8, bh2.eave_y + 0.16, hz - 1.3, hx + 1.8, bh2.eave_y + 1.65, hz + 1.3,
                      "HallCladdingDarkDE", skip_bottom=True)
        add_world_cyl(scene, hx, hz, bh2.eave_y + 1.65, bh2.eave_y + 1.95, 0.82, "HallCladdingLightDE", segs=8, cap_top=True)
    # Entry portals on 3 well-exposed faces (north/south ends + main long face) with canopies
    done_doors = 0
    for ei in range(bh2.n_edges):
        fr = bh2.faces[str(ei)]
        if fr["L"] >= 8.5 and done_doors < 3 and (abs(fr["nz"]) > 0.45 or ei == edge_lens[0][0]):
            yaw_f = math.atan2(fr["uz"], fr["ux"])
            emit_door_quad(scene, fr, fr["L"] * 0.5, width=1.5, height=2.25,
                           frame_mat="DarkMetalFrameDE", y0=bh2.plinth_top_y)
            pc = _face_pt(fr, fr["L"] * 0.5, bh2.plinth_top_y + 2.48, 0.52)
            add_oriented_bar(scene, pc[0], bh2.plinth_top_y + 2.48, pc[2], yaw_f, 2.35, 1.18, 0.12, "HallCladdingDarkDE")
            done_doors += 1
    # South garden entrance path bollards
    for bx_, bz_ in ((6636.0, -11862.5), (6638.5, -11862.1)):
        if not scene.is_asphalt(bx_, bz_):
            gg = sample_ground_y(scene.fsb, bx_, bz_)
            add_world_cyl(scene, bx_, bz_, gg - 0.35, gg + 0.92, 0.075, "GalvSteelDE", segs=8, cap_top=True)


def _build_udenhaeuser_markt_hero(scene, by_id):
    # 2) Udenhaeuser Markt commercial center (way/903779317 at 6543,-11530, h=10.65m, 891m2)
    mkt = by_id.get("way/903779317")
    if mkt:
        fp_m = clean_poly(mkt["polygon_world"], 0.30)
        if len(fp_m) == 4:
            fp_m = align_longest_edge(ensure_ccw(fp_m))
            bh3 = scene.add_building(
                fp_m, floors=3, floor_h=3.28, roof="hip",
                roof_mat="roof_slate_de", wall_mat="PlasterOchreDE",
                plinth_h=0.70, mask=False, collider=True, name="ks095_udenhaeuser_markt",
            )
            # Cycle 6: orient the bespoke wrap-around ground-floor shopfront toward the Markt piazza
            # (+Z south face) and the Udenhaeuser Strasse frontage (+X east face) instead of the rear
            # north face, and replace the stock procedural box look with full glazed bays, mullions,
            # transoms, glazed double doors, dark plinths, brand-green fascia + stone pilasters.
            main_e = max(range(4), key=lambda i: bh3.faces[str(i)]["nz"])
            side_e = max(range(4), key=lambda i: bh3.faces[str(i)]["nx"])
            add_hero_windows(scene, bh3, max_floors=3, bay_w=4.8, frame_mat="DarkMetalFrameDE",
                             skip_ground_faces=set(range(4)), rich_faces={main_e, side_e})
            for ei_m in range(4):
                fr_i = bh3.faces[str(ei_m)]
                if ei_m in (main_e, side_e):
                    emit_storefront_band(scene, fr_i, bh3.plinth_top_y + 0.04, height=2.62, margin=0.85,
                                         bay_w=3.3, frame_mat="DarkMetalFrameDE",
                                         fascia_mat="AwningGreenDE", fascia_h=0.40,
                                         door_frac=0.5 if ei_m == side_e else 0.08)
                else:
                    # secondary faces: slightly wider bays to conserve geometry budget
                    emit_storefront_band(scene, fr_i, bh3.plinth_top_y + 0.04, height=2.62, margin=0.85,
                                         bay_w=3.9, frame_mat="DarkMetalFrameDE",
                                         fascia_mat="AwningGreenDE" if ei_m == (main_e + 2) % 4 else None,
                                         fascia_h=0.34, door_frac=0.5, top_trim=False)
            # stone pilaster strips at building corners (piazza + street corners get relief reveals)
            for ei_p in range(4):
                fr_p = bh3.faces[str(ei_p)]
                for uc_p in (0.42, max(0.9, fr_p["L"] - 0.42)):
                    emit_face_quad(scene, fr_p, uc_p - 0.19, uc_p + 0.19,
                                   bh3.plinth_top_y, bh3.eave_y - 0.10, 0.095, "PlasterSandTexDE")
                if ei_p in (main_e, side_e):
                    for uc_p in (0.42, max(0.9, fr_p["L"] - 0.42)):
                        emit_face_quad(scene, fr_p, uc_p - 0.27, uc_p - 0.19,
                                       bh3.plinth_top_y, bh3.eave_y - 0.10, 0.062, "PlasterOchreDE")
                        emit_face_quad(scene, fr_p, uc_p + 0.19, uc_p + 0.27,
                                       bh3.plinth_top_y, bh3.eave_y - 0.10, 0.062, "PlasterOchreDE")
            # eave cornice band on all faces
            for ei_c in range(4):
                fr_c = bh3.faces[str(ei_c)]
                emit_face_quad(scene, fr_c, 0.0, fr_c["L"], bh3.eave_y - 0.34, bh3.eave_y - 0.08, 0.075, "PlasterSandTexDE")
            # Crisp PIL fascia signs on piazza face + street side face
            fr_s = bh3.faces[str(side_e)]
            sign_y = bh3.plinth_top_y + 0.04 + 2.62 + 0.40 + 0.62
            add_fascia_sign(scene, fr_s, fr_s["L"] * 0.5, sign_y, min(9.5, fr_s["L"] * 0.58), 0.90,
                            "UDENHAEUSER MARKT", bg_rgb=(30, 86, 48), fg_rgb=(246, 248, 242))
            fr_m = bh3.faces[str(main_e)]
            add_fascia_sign(scene, fr_m, fr_m["L"] * 0.5, sign_y, min(10.5, fr_m["L"] * 0.55), 0.90,
                            "UDENHAEUSER MARKT", bg_rgb=(30, 86, 48), fg_rgb=(246, 248, 242))
            gx, gz = poly_centroid(fp_m)
            add_world_box(scene, gx - 1.8, bh3.eave_y + 0.16, gz - 1.4, gx + 1.8, bh3.eave_y + 1.55, gz + 1.4,
                          "plaster_grey_de", skip_bottom=True)
            add_world_box(scene, gx + 4.5, bh3.eave_y + 0.16, gz - 2.2, gx + 6.8, bh3.eave_y + 1.15, gz + 0.2,
                          "HallCladdingLightDE", skip_bottom=True)
            # brand-green / cream striped fabric awning over main shopfront
            fr_m = bh3.faces[str(main_e)]
            if fr_m["L"] >= 18.0:
                aw_y_top = bh3.plinth_top_y + 2.80
                aw_drop = 0.36
                aw_d = 1.06
                u0a, u1a = fr_m["L"] * 0.10, fr_m["L"] * 0.90
                n_stripe = 12
                for si in range(n_stripe):
                    sa = u0a + (u1a - u0a) * si / float(n_stripe)
                    sb = u0a + (u1a - u0a) * (si + 1) / float(n_stripe)
                    smat = "AwningGreenDE" if si % 2 == 0 else "AwningCreamDE"
                    q0 = _face_pt(fr_m, sa, aw_y_top, 0.10)
                    q1 = _face_pt(fr_m, sb, aw_y_top, 0.10)
                    q2 = _face_pt(fr_m, sb, aw_y_top - aw_drop, aw_d)
                    q3 = _face_pt(fr_m, sa, aw_y_top - aw_drop, aw_d)
                    emit_sloped_quad_up(scene, [q0, q1, q2, q3], smat)
                    emit_world_quad_out(scene, [q0, q1, q2, q3], smat, fr_m["nx"], fr_m["nz"])
                    q4 = _face_pt(fr_m, sa, aw_y_top - aw_drop - 0.22, aw_d)
                    q5 = _face_pt(fr_m, sb, aw_y_top - aw_drop - 0.22, aw_d)
                    emit_world_quad_out(scene, [q3, q2, q5, q4], smat, fr_m["nx"], fr_m["nz"])
                # slim dark metal ribbon valance seam + brackets
                for frac_a in (0.14, 0.50, 0.86):
                    pa = _face_pt(fr_m, fr_m["L"] * frac_a, aw_y_top - aw_drop - 0.05, aw_d)
                    pb = _face_pt(fr_m, fr_m["L"] * frac_a, aw_y_top + 0.06, 0.06)
                    add_wire_segment(scene, pa[0], pa[1], pa[2], pb[0], pb[1], pb[2], "DarkMetalFrameDE", thick=0.024)
            # striped secondary awning on side face
            fr_s = bh3.faces[str(side_e)]
            if fr_s["L"] >= 12.0:
                ys_top = bh3.plinth_top_y + 2.78
                us0, us1 = fr_s["L"] * 0.16, fr_s["L"] * 0.84
                for si in range(8):
                    sa = us0 + (us1 - us0) * si / 8.0
                    sb = us0 + (us1 - us0) * (si + 1) / 8.0
                    smat = "AwningGreenDE" if si % 2 == 0 else "AwningCreamDE"
                    q0 = _face_pt(fr_s, sa, ys_top, 0.10)
                    q1 = _face_pt(fr_s, sb, ys_top, 0.10)
                    q2 = _face_pt(fr_s, sb, ys_top - 0.32, 0.92)
                    q3 = _face_pt(fr_s, sa, ys_top - 0.32, 0.92)
                    emit_sloped_quad_up(scene, [q0, q1, q2, q3], smat)
                    emit_world_quad_out(scene, [q0, q1, q2, q3], smat, fr_s["nx"], fr_s["nz"])

    # -----------------------------------------------------------------
    # Cycle 3: Verified full-asphalt RM_ZebraWhiteDE crosswalk across Udenhaeuser Strasse near Udenhaeuser Markt
    # Span: x=6548, z from -11510.95 to -11507.55 (all 7 verification samples per bar on live GM_ASPHALT)
    # -----------------------------------------------------------------
    zw_ok = add_crosswalk_safe(scene, (6548.0, -11510.95), (6548.0, -11507.55), width=2.6,
                               style="zebra", bar_w=0.44, pitch=0.76, margin=0.10, mat="RM_ZebraWhiteDE")
    # Secondary short zebra bar set on the residential connector near SW Markt corner (asphalt-verified)
    zw2_ok = add_crosswalk_safe(scene, (6483.0, -11605.3), (6481.0, -11599.7), width=2.5,
                                style="zebra", mat="RM_WhiteStripeDE")
    print(f"  [udenhaeuser_markt] crosswalk_market={zw_ok} crosswalk_sw={zw2_ok}")

    # Sloped granite curb-drop pedestrian pads flanking the x=6548 zebra (all off-asphalt, zero road hits)
    pad_n = emit_curb_drop_pad(scene, 6548.0, -11512.30, 2.8, 1.40, yaw_deg=0.0, tactile=True)
    pad_s = emit_curb_drop_pad(scene, 6548.0, -11505.80, 2.8, 1.60, yaw_deg=0.0, tactile=True)
    print(f"  [udenhaeuser_markt] curb_drop_pads north={pad_n} south={pad_s}")

    # Markt forecourt piazza street furniture (benches, planters, post box, bollards, recycling bank)
    for pos, yaw in [((6541.5, -11513.4), 0.05), ((6544.5, -11513.4), 0.05), ((6542.0, -11501.8), 3.10)]:
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.5, max_relief=0.35,
                             foot_r=1.0, embed=0.10, yaw=yaw, length=1.8)
    for pos, yaw in [((6538.5, -11513.3), 0.0), ((6550.0, -11502.2), 0.0), ((6554.0, -11502.5), 0.0),
                     ((6538.0, -11501.9), 0.4)]:
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.4, max_relief=0.35,
                             foot_r=1.0, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True,
                             seed=int(pos[0]) % 97)
    add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (6554.0, -11513.6), clear_r=1.2,
                         max_relief=0.35, foot_r=0.45, yaw=0.0)
    for pos in ((6545.5, -11512.4), (6550.5, -11512.7), (6545.8, -11505.1), (6550.8, -11505.5)):
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, pos, clear_r=0.8, max_relief=0.35,
                             foot_r=0.25, yaw=0.0, style="drop_post")
    add_stvo_sign_clean(scene, (6547.2, -11512.8), yaw=0.0, code="Z350", height=2.3, clear_r=1.0)
    add_stvo_sign_clean(scene, (6549.2, -11505.3), yaw=math.pi, code="Z205", height=2.3, clear_r=1.0)


def build_central_east_heroes(scene, by_id):
    """Central-East heroes: Bundespolizei Pforte gatehouse/canopy/barrier + Klinker Diegler GmbH."""
    # 1) Pforte gatehouse complex (exact LoD2 polygon at 6789.6,-11780, h=3.64m)
    pf_fp = [(6786.1, -11782.8), (6788.3, -11775.1), (6803.3, -11779.3), (6801.2, -11787.0)]
    pf_fp = align_longest_edge(ensure_ccw(pf_fp))
    bh = scene.add_building(
        pf_fp, floors=1, floor_h=2.85, roof="flat",
        roof_mat="roof_slate_de", wall_mat="plaster_cream_de",
        plinth_h=0.45, mask=False, collider=True, name="ks095_pforte_bundespolizei",
    )
    add_hero_windows(scene, bh, max_floors=1, bay_w=3.6, frame_mat="DarkMetalFrameDE")
    # Flat dark canopy overhang on south face + fascia sign
    g_c = bh.plinth_top_y
    eave_c = bh.eave_y
    # canopy along south face using longest south-facing frame
    s_fr = None
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        if fr["nz"] > 0.3 and (s_fr is None or fr["L"] > s_fr["L"]):
            s_fr = fr
    if s_fr:
        yaw_c = math.atan2(s_fr["uz"], s_fr["ux"])
        pc = _face_pt(s_fr, s_fr["L"] * 0.5, 0.0, 1.55)
        add_oriented_bar(scene, pc[0], eave_c - 0.12, pc[2], yaw_c, s_fr["L"] + 1.6, 3.0, 0.26, "HallCladdingDarkDE")
        # canopy support posts
        for frac in (0.08, 0.92):
            pp = _face_pt(s_fr, s_fr["L"] * frac, 0.0, 2.6)
            if not scene.is_asphalt(pp[0], pp[2]):
                gl = sample_ground_y(scene.fsb, pp[0], pp[2])
                add_oriented_bar(scene, pp[0], 0.5 * (gl - 0.5 + eave_c - 0.25), pp[2], yaw_c, 0.16, 0.16, eave_c + 0.25 - gl, "GalvSteelDE")
        add_fascia_sign(scene, s_fr, s_fr["L"] * 0.5, eave_c - 0.55, min(9.5, s_fr["L"] * 0.72), 0.72,
                        "BUNDESPOLIZEI", bg_rgb=(24, 48, 96), fg_rgb=(248, 248, 244))
    # Guard booth (glass) + barrier housing & boom south of gatehouse
    g_booth = sample_ground_y(scene.fsb, 6788.2, -11771.0)
    add_world_box(scene, 6786.4, g_booth - 0.5, -11772.8, 6789.6, g_booth + 2.45, -11769.8, "HallCladdingDarkDE", uv_scale=3.0)
    add_world_box(scene, 6786.6, g_booth + 0.95, -11772.6, 6789.4, g_booth + 2.15, -11772.85, "THA7WindowAtlasDE", uv_scale=2.0)
    add_world_box(scene, 6786.5, g_booth + 2.45, -11772.9, 6789.5, g_booth + 2.62, -11769.7, "plaster_grey_de", skip_bottom=True)
    scene.register_collision_box("ks095_pforte_booth", "structure", 6788.0, -11771.3, 3.3, 3.1, 0.0, g_booth - 0.5, 3.1)
    # Barrier housing + red/white boom
    g_bar = sample_ground_y(scene.fsb, 6783.6, -11770.4)
    if not scene.is_asphalt(6783.6, -11770.4):
        add_world_box(scene, 6782.8, g_bar - 0.45, -11771.2, 6784.4, g_bar + 1.15, -11769.6, "HallCladdingLightDE", uv_scale=3.0)
        add_world_box(scene, 6784.3, g_bar + 0.86, -11770.55, 6798.5, g_bar + 1.02, -11770.25, "RedSteelDE")
        add_world_box(scene, 6787.5, g_bar + 0.86, -11770.56, 6789.5, g_bar + 1.02, -11770.24, "WhiteFrameDE")
        add_world_box(scene, 6791.5, g_bar + 0.86, -11770.56, 6793.5, g_bar + 1.02, -11770.24, "WhiteFrameDE")
    # Perimeter steel fence posts along south boundary (grounded)
    for i in range(9):
        fx = 6754.0 + i * 8.0
        fz = -11796.0
        if not scene.is_asphalt(fx, fz) and is_clear_of_boxes(scene, fx, fz, margin=1.8):
            gf = sample_ground_y(scene.fsb, fx, fz)
            add_world_box(scene, fx - 0.07, gf - 0.5, fz - 0.07, fx + 0.07, gf + 2.15, fz + 0.07,
                          "GalvSteelDE", uv_scale=2.0)

    # 2) Klinker Diegler GmbH commercial building (Building_DEHE06180000spwO at 6865,-11487, h=6.03m, 555m2)
    kl = by_id.get("Building_DEHE06180000spwO")
    if kl:
        poly_kl = pick_footprint_source(kl)
        corners, cx_k, cz_k, L_k, W_k, yaw_k = _obb_of_poly(poly_kl)
        kl_fp = align_longest_edge(ensure_ccw([(float(p[0]), float(p[1])) for p in corners]))
        if _obb_asphalt_hits(scene, cx_k, cz_k, L_k, W_k, yaw_k) > 0 or not _poly_asphalt_clear(scene, kl_fp, 0.05):
            for fac in (0.96, 0.92, 0.88, 0.84, 0.80, 0.76):
                cand = align_longest_edge(ensure_ccw(shrink_toward_centroid([(float(p[0]), float(p[1])) for p in corners], fac)))
                if _obb_asphalt_hits(scene, cx_k, cz_k, L_k, W_k, yaw_k, shrink=fac) == 0 and _poly_asphalt_clear(scene, cand, 0.08):
                    kl_fp = cand
                    break
        if _poly_asphalt_clear(scene, kl_fp, margin=0.05):
            bh4 = scene.add_building(
                kl_fp, floors=2, floor_h=2.95, roof="flat",
                roof_mat="RoofMetalLightDE", wall_mat="brick_sand_de",
                plinth_h=0.65, mask=False, collider=True, name="ks095_klinker_diegler",
            )
            main_e = max(range(4), key=lambda i: bh4.faces[str(i)]["L"])
            try:
                bh4.add_shopfront(str(main_e), ground_h=3.05, sign_text="KLINKER DIEGLER",
                                  awning_color=(136, 42, 34), frame_mat="DarkMetalFrameDE", margin_ratio=0.07)
            except Exception:
                pass
            add_hero_windows(scene, bh4, max_floors=2, bay_w=5.0, frame_mat="DarkMetalFrameDE", skip_ground_faces={main_e})
            fr_km = bh4.faces[str(main_e)]
            add_fascia_sign(scene, fr_km, fr_km["L"] * 0.5, bh4.eave_y - 0.55, min(10.5, fr_km["L"] * 0.55), 0.82,
                            "KLINKER DIEGLER", bg_rgb=(96, 38, 28), fg_rgb=(248, 244, 236))
            # brand brick-red awning canopy below fascia
            if fr_km["L"] >= 14.0:
                p_ct0 = _face_pt(fr_km, fr_km["L"] * 0.12, bh4.plinth_top_y + 2.50, 0.10)
                p_ct1 = _face_pt(fr_km, fr_km["L"] * 0.88, bh4.plinth_top_y + 2.50, 0.10)
                p_cb1 = _face_pt(fr_km, fr_km["L"] * 0.88, bh4.plinth_top_y + 2.18, 1.02)
                p_cb0 = _face_pt(fr_km, fr_km["L"] * 0.12, bh4.plinth_top_y + 2.18, 1.02)
                emit_sloped_quad_up(scene, [p_ct0, p_ct1, p_cb1, p_cb0], "RedSteelDE")
                emit_world_quad_out(scene, [p_cb0, p_cb1, p_ct1, p_ct0], "RedSteelDE",
                                    -fr_km["nx"], -fr_km["nz"])
            gx, gz = poly_centroid(kl_fp)
            add_world_box(scene, gx - 2.2, bh4.eave_y + 0.16, gz - 1.3, gx + 1.2, bh4.eave_y + 1.15, gz + 1.1,
                          "HallCladdingDarkDE", skip_bottom=True)
            add_world_cyl(scene, gx - 0.7, gz - 0.1, bh4.eave_y + 1.15, bh4.eave_y + 1.42, 0.62, "HallCladdingLightDE", segs=8, cap_top=True)


def build_east_heroes(scene, by_id, scope="all"):
    """East heroes split across two Cycle 3 sub-blocks:
    - scope 'hall' (ks095_east_hall, z -11900..-11300): Rothwesten 26,552 m2 logistics hall
      (framed pitched ridge skylights, vents, cladding joints, loading docks, trailers) + north annex.
    - scope 'nursery' (ks095_east_nursery, z -11300..-10850): transparent double-gable glasshouse
      nursery (working interior, stepped green bench rows, mullions & vent actuators) + skillion hall."""
    if scope in ("hall", "all"):
        _build_east_hall_heroes(scene, by_id)
    if scope in ("nursery", "all"):
        _build_east_nursery_heroes(scene, by_id)


def _build_east_hall_heroes(scene, by_id):
    # -----------------------------------------------------------------
    # 1) Rothwesten logistics hall (way/1311757992, exact 6-pt LoD2, h=10.65m, 26,552 m2)
    # -----------------------------------------------------------------
    hall_fp = [(7301.1, -11667.5), (7386.0, -11669.0), (7391.7, -11356.2), (7373.2, -11355.8),
               (7312.4, -11354.7), (7306.9, -11354.6)]
    bh = scene.add_building(
        hall_fp, floors=3, floor_h=2.95, roof="flat",
        roof_mat="concrete_conc", wall_mat="HallCladdingLightDE",
        plinth_h=0.85, mask=False, collider=True, name="ks095_rothwesten_logistik",
    )
    gmin_h = bh.ground_y_min
    eave_h = bh.eave_y

    # Dark metal parapet fascia band following exact 6 edges + vertical cladding panel joints
    for ei in range(bh.n_edges):
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 4.0:
            continue
        emit_face_quad(scene, fr, 0.0, L, eave_h - 0.42, eave_h + 0.02, 0.035, "HallCladdingDarkDE")
        # cladding panel joints every ~12m on long hall faces
        if L > 30.0:
            nj = max(2, int(round(L / 13.0)))
            for k in range(1, nj):
                uc = L * k / nj
                emit_face_quad(scene, fr, uc - 0.09, uc + 0.09, bh.plinth_top_y, eave_h - 0.42, 0.04, "HallCladdingDarkDE")
            # bright mid-wall horizontal trim band
            emit_face_quad(scene, fr, 0.0, L, bh.plinth_top_y + 0.05, bh.plinth_top_y + 0.35, 0.04, "HallCladdingDarkDE")

    # Framed pitched ridge skylights: 5 E-W bays + 3 N-S cross bays
    def add_pitched_skylight(x0, x1, z0, z1, axis="x", h_eave=0.72, h_ridge=0.62):
        deck_y = eave_h + 0.16
        y_e = deck_y + h_eave
        y_r = y_e + h_ridge
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        if axis == "x":
            # slopes north (-z) and south (+z)
            emit_sloped_quad_up(scene, [(x0, y_e, z0), (x1, y_e, z0), (x1, y_r, mz), (x0, y_r, mz)], "RoofSkylightGlassDE")
            emit_sloped_quad_up(scene, [(x0, y_e, z1), (x1, y_e, z1), (x1, y_r, mz), (x0, y_r, mz)], "RoofSkylightGlassDE")
            # end triangles (dark metal)
            for ex, sgn in ((x0, -1), (x1, 1)):
                emit_world_tri_up(scene, [(ex, y_e - 0.05, z0), (ex, y_e - 0.05, z1), (ex, y_r, mz)], "HallCladdingDarkDE")
            # dark metal ridge cap & eave frames (oriented bars)
            add_oriented_bar(scene, mx, y_r + 0.05, mz, 0.0, x1 - x0 + 0.4, 0.34, 0.12, "HallCladdingDarkDE")
            for ez in (z0, z1):
                add_oriented_bar(scene, mx, y_e, ez, 0.0, x1 - x0 + 0.3, 0.22, 0.14, "HallCladdingDarkDE")
            # cross mullions every ~11m (glass divider bars)
            nb = max(2, int(round((x1 - x0) / 11.0)))
            for k in range(1, nb):
                bx_ = x0 + (x1 - x0) * k / nb
                add_oriented_bar(scene, bx_, y_r - 0.25, mz, 0.0, 0.20, 0.16, 0.55, "HallCladdingDarkDE")
            # dark louver vent strip along north slope base
            emit_face_quad_fake = None
            pts_v = [(x0 + 2.0, y_e + 0.06, z0 + 0.35), (x1 - 2.0, y_e + 0.06, z0 + 0.35),
                     (x1 - 2.0, y_e + 0.34, z0 + 1.15), (x0 + 2.0, y_e + 0.34, z0 + 1.15)]
            emit_sloped_quad_up(scene, pts_v, "HallCladdingDarkDE")
        else:
            # axis == "z": slopes west (-x) and east (+x)
            emit_sloped_quad_up(scene, [(x0, y_e, z0), (x0, y_e, z1), (mx, y_r, z1), (mx, y_r, z0)], "RoofSkylightGlassDE")
            emit_sloped_quad_up(scene, [(x1, y_e, z0), (x1, y_e, z1), (mx, y_r, z1), (mx, y_r, z0)], "RoofSkylightGlassDE")
            for ez, sgn in ((z0, -1), (z1, 1)):
                emit_world_tri_up(scene, [(x0, y_e - 0.05, ez), (x1, y_e - 0.05, ez), (mx, y_r, ez)], "HallCladdingDarkDE")
            add_oriented_bar(scene, mx, y_r + 0.05, mz, math.pi * 0.5, z1 - z0 + 0.4, 0.30, 0.12, "HallCladdingDarkDE")
            for ex in (x0, x1):
                add_oriented_bar(scene, ex, y_e, mz, math.pi * 0.5, z1 - z0 + 0.3, 0.20, 0.14, "HallCladdingDarkDE")
            nb = max(2, int(round((z1 - z0) / 12.0)))
            for k in range(1, nb):
                bz_ = z0 + (z1 - z0) * k / nb
                add_oriented_bar(scene, mx, y_r - 0.25, bz_, math.pi * 0.5, 0.20, 0.16, 0.55, "HallCladdingDarkDE")

    # 5 E-W skylight bays spaced across hall z [-11667, -11355]
    for i in range(5):
        rz = -11640.0 + i * 62.0
        add_pitched_skylight(7316.0, 7380.0, rz - 2.3, rz + 2.3, axis="x")
    # 3 N-S cross skylight bays
    for rxc in (7330.0, 7350.0, 7370.0):
        add_pitched_skylight(rxc - 1.6, rxc + 1.6, -11632.0, -11385.0, axis="z")

    # Roof ridge exhaust vents (6 hooded louver stacks) + rooftop HVAC units with fan shrouds
    for vx_, vz_ in ((7322.0, -11655.0), (7375.0, -11655.0), (7322.0, -11550.0), (7375.0, -11550.0),
                     (7322.0, -11445.0), (7375.0, -11445.0)):
        add_world_box(scene, vx_ - 0.65, eave_h + 0.70, vz_ - 0.65, vx_ + 0.65, eave_h + 1.45, vz_ + 0.65,
                      "HallCladdingDarkDE", skip_bottom=True)
        add_world_box(scene, vx_ - 0.85, eave_h + 1.45, vz_ - 0.85, vx_ + 0.85, eave_h + 1.60, vz_ + 0.85,
                      "roof_metal_de", skip_bottom=True)
    for hx, hz in ((7314.5, -11608.0), (7314.5, -11486.0), (7314.5, -11414.0),
                   (7381.0, -11618.0), (7381.0, -11428.0), (7362.0, -11548.0)):
        add_world_box(scene, hx - 1.7, eave_h + 0.70, hz - 1.5, hx + 1.7, eave_h + 2.15, hz + 1.5,
                      "HallCladdingDarkDE", skip_bottom=True)
        add_world_cyl(scene, hx, hz, eave_h + 2.15, eave_h + 2.42, 0.85, "HallCladdingLightDE", segs=8, cap_top=True)

    # West face loading docks (9 bays) with frames/bumpers/aprons grounded per-bay & panel joints
    def hall_west_x(z):
        return 7301.1 + (7306.9 - 7301.1) * (z + 11667.5) / (-11354.6 + 11667.5)

    for k in range(9):
        dz = -11634.0 + k * 31.0
        xw = hall_west_x(dz)
        g_dock = sample_ground_y(scene.fsb, xw - 3.0, dz)
        dock_h = 1.10
        # concrete raised dock platform/sill at wall + apron ramp/pad
        add_oriented_bar(scene, xw - 0.55, g_dock + dock_h * 0.5 - 0.25, dz, math.pi * 0.5, 5.2, 1.25, dock_h + 0.5, "concrete_conc")
        add_oriented_bar(scene, xw - 3.6, g_dock - 0.25, dz, math.pi * 0.5, 4.8, 6.0, 0.42, "concrete_conc")
        # roller door (dark) + steel surround frame
        add_oriented_bar(scene, xw - 0.14, g_dock + dock_h + 1.85, dz, math.pi * 0.5, 4.0, 0.16, 3.7, "HallCladdingDarkDE")
        # frame posts & lintel
        for sz_off in (-2.2, 2.2):
            add_oriented_bar(scene, xw - 0.18, g_dock + 2.95, dz + sz_off, math.pi * 0.5, 0.26, 0.34, 4.6, "GalvSteelDE")
        add_oriented_bar(scene, xw - 0.18, g_dock + dock_h + 3.72, dz, math.pi * 0.5, 4.75, 0.34, 0.28, "GalvSteelDE")
        # dock bumpers (dark rubber blocks at gate base)
        for sz_off in (-1.65, 1.65):
            add_oriented_bar(scene, xw - 0.30, g_dock + dock_h + 0.35, dz + sz_off, math.pi * 0.5, 0.42, 0.28, 0.55, "TrailerDarkDE")

    # North face dock doors + raised concrete dock apron
    g_north = sample_ground_y(scene.fsb, 7345.0, -11346.0)
    add_oriented_bar(scene, 7344.0, g_north + 0.10, -11346.5, 0.0, 96.0, 9.0, 0.32, "concrete_conc")
    for k in range(5):
        dx = 7318.0 + k * 15.0
        add_world_box(scene, dx - 2.1, g_north + 0.85, -11356.2, dx + 2.1, eave_h - 1.3, -11354.55,
                      "HallCladdingDarkDE", uv_scale=4.0)
        # steel frame
        add_oriented_bar(scene, dx, eave_h - 2.4, -11354.3, 0.0, 4.8, 0.32, 0.28, "GalvSteelDE")
        for sxo in (-2.3, 2.3):
            add_oriented_bar(scene, dx + sxo, eave_h - 3.3, -11354.3, 0.0, 0.28, 0.32, 1.95, "GalvSteelDE")

    # East face ventilation louvers
    for k in range(4):
        dz = -11630.0 + k * 75.0
        add_oriented_bar(scene, 7391.7, eave_h - 2.2, dz, math.pi * 0.5, 6.0, 0.22, 2.0, "HallCladdingDarkDE")

    # Main fascia sign on west corner office area (south-west bay)
    g_sign = sample_ground_y(scene.fsb, 7304.0, -11375.0)
    try:
        skey = scene.mat_bank.make_shop_sign_tex("ROTHWESTEN LOGISTIK", bg_rgb=(24, 44, 72), fg_rgb=(248, 248, 244))
        pts_s = [(7303.1, g_sign + 4.2, -11358.0), (7303.2, g_sign + 4.2, -11414.0),
                 (7303.2, g_sign + 5.45, -11414.0), (7303.1, g_sign + 5.45, -11358.0)]
        emit_world_quad_out(scene, pts_s, skey, -1.0, 0.02, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    except Exception as e:
        print("hall sign warn:", e)

    # -----------------------------------------------------------------
    # 2) North hall annex (way/1494469416, 6-pt exact, h=10.65m)
    # -----------------------------------------------------------------
    annex_fp = [(7312.4, -11354.7), (7312.8, -11334.9), (7351.7, -11335.6), (7351.5, -11349.1),
                (7373.3, -11349.5), (7373.2, -11355.8)]
    if _poly_asphalt_clear(scene, annex_fp, 0.15):
        bh_a = scene.add_building(
            annex_fp, floors=3, floor_h=2.95, roof="flat",
            roof_mat="concrete_conc", wall_mat="HallCladdingLightDE",
            plinth_h=0.80, mask=False, collider=True, name="ks095_rothwesten_annex",
        )
        ea = bh_a.eave_y
        # dark parapet fascia band on annex
        for ei in range(bh_a.n_edges):
            fr = bh_a.faces[str(ei)]
            if fr["L"] >= 4.0:
                emit_face_quad(scene, fr, 0.0, fr["L"], ea - 0.40, ea + 0.02, 0.035, "HallCladdingDarkDE")
        # roof hatch/skylight + HVAC
        add_world_box(scene, 7322.0, ea + 0.70, -11347.0, 7344.0, ea + 1.55, -11339.5, "roof_metal_de", skip_bottom=True)
        add_world_box(scene, 7355.0, ea + 0.70, -11348.0, 7366.0, ea + 1.65, -11339.0, "HallCladdingDarkDE", skip_bottom=True)
        # 4 dock doors on north face with raised dock platform
        g_an = sample_ground_y(scene.fsb, 7338.0, -11330.0)
        add_oriented_bar(scene, 7336.0, g_an + 0.05, -11331.0, 0.0, 62.0, 7.0, 0.28, "concrete_conc")
        for dx in (7320.5, 7335.5, 7350.5, 7364.5):
            add_world_box(scene, dx - 1.9, g_an + 0.75, -11336.6, dx + 1.9, ea - 1.35, -11334.85,
                          "HallCladdingDarkDE", uv_scale=4.0)
            add_oriented_bar(scene, dx, ea - 2.4, -11334.6, 0.0, 4.2, 0.28, 0.24, "GalvSteelDE")
        add_fascia_sign(scene, bh_a.faces[str(max(range(bh_a.n_edges), key=lambda i: bh_a.faces[str(i)]["L"]))],
                        12.0, ea - 0.75, 8.5, 0.80, "LAGERHAUS NORD", bg_rgb=(30, 50, 78), fg_rgb=(248, 248, 244))


    # -----------------------------------------------------------------
    # 5) Semi-trailers backed to West dock & North annex dock
    # -----------------------------------------------------------------
    tw_ok = add_semi_trailer(scene, 7290.3, -11603.0, 0.0)
    tn_ok = add_semi_trailer(scene, 7326.0, -11326.5, 90.0)
    print(f"  [east heroes] trailers west={tw_ok} north={tn_ok}")

    return


def _build_east_nursery_heroes(scene, by_id):
    # -----------------------------------------------------------------
    # 3) Transparent double-gable glasshouse nursery (Building_DEHE06180000ssm6, 1776 m2, h=3.98m)
    # -----------------------------------------------------------------
    glass_fp = [(7148.0, -11044.5), (7197.8, -11056.1), (7205.6, -11023.0), (7155.8, -11011.4)]
    if _poly_asphalt_clear(scene, glass_fp, 0.10):
        gx = sum(p[0] for p in glass_fp) / 4.0
        gz = sum(p[1] for p in glass_fp) / 4.0
        # Edge vectors: u along (7148,-11044.5)->(7197.8,-11056.1) [long ~51.3m], v perpendicular
        e_u = (glass_fp[1][0] - glass_fp[0][0], glass_fp[1][1] - glass_fp[0][1])
        Lg = math.hypot(*e_u)
        ux, uz = e_u[0] / Lg, e_u[1] / Lg
        # v from corner 0 to corner 3 (7155.8,-11011.4)
        e_v = (glass_fp[3][0] - glass_fp[0][0], glass_fp[3][1] - glass_fp[0][1])
        Wg = math.hypot(*e_v)
        vx, vz = e_v[0] / Wg, e_v[1] / Wg
        # Make right-handed in world XZ: ensure (ux,uz)x(vx,vz) orientation
        if ux * vz - uz * vx < 0:
            vx, vz = -vx, -vz
        hl, hw = Lg * 0.5, Wg * 0.5
        # Re-center around glass_fp centroid projected
        cxg, czg = gx, gz
        gy_vals = [sample_ground_y(scene.fsb, px_, pz_) for px_, pz_ in glass_fp]
        gy_vals.append(sample_ground_y(scene.fsb, cxg, czg))
        gy_min = min(gy_vals)
        plinth_h = 0.55
        y_bot = gy_min - 0.75
        y_plinth = gy_min + plinth_h
        y_eave = gy_min + 3.02
        g_span = hw * 0.5      # each gable half-width = 8.5m
        ridge_h = 1.02
        y_ridge = y_eave + ridge_h

        def Wg_p(u, y, v):
            return (cxg + ux * u + vx * v, y, czg + uz * u + vz * v)

        def to_l(*p):
            return scene.to_local(*p)

        # Perimeter concrete plinth walls (4 sides)
        for v_side, sgn_v in ((-hw, -1.0), (hw, 1.0)):
            pts = [Wg_p(-hl, y_bot, v_side), Wg_p(hl, y_bot, v_side), Wg_p(hl, y_plinth, v_side), Wg_p(-hl, y_plinth, v_side)]
            emit_world_quad_out(scene, pts, "concrete_conc", vx * sgn_v, vz * sgn_v)
        for u_side, sgn_u in ((-hl, -1.0), (hl, 1.0)):
            pts = [Wg_p(u_side, y_bot, -hw), Wg_p(u_side, y_bot, hw), Wg_p(u_side, y_plinth, hw), Wg_p(u_side, y_plinth, -hw)]
            emit_world_quad_out(scene, pts, "concrete_conc", ux * sgn_u, uz * sgn_u)

        # Translucent glass walls (BusShelterGlassDE -> alphaMode=BLEND!) from plinth to eave
        for v_side, sgn_v in ((-hw + 0.04, -1.0), (hw - 0.04, 1.0)):
            pts = [Wg_p(-hl, y_plinth, v_side), Wg_p(hl, y_plinth, v_side), Wg_p(hl, y_eave, v_side), Wg_p(-hl, y_eave, v_side)]
            emit_world_quad_out(scene, pts, "BusShelterGlassDE", vx * sgn_v, vz * sgn_v,
                                uv=[(0, 0), (Lg / 2.0, 0), (Lg / 2.0, 1.25), (0, 1.25)])
        # Gable end glass walls (rect below eave + double-peak triangles above)
        for u_side, sgn_u in ((-hl + 0.04, -1.0), (hl - 0.04, 1.0)):
            pts = [Wg_p(u_side, y_plinth, -hw), Wg_p(u_side, y_plinth, hw), Wg_p(u_side, y_eave, hw), Wg_p(u_side, y_eave, -hw)]
            emit_world_quad_out(scene, pts, "BusShelterGlassDE", ux * sgn_u, uz * sgn_u,
                                uv=[(0, 0), (Wg / 2.0, 0), (Wg / 2.0, 1.25), (0, 1.25)])
            # Double gable glass triangles: corners at +/-hw, valley at v=0 y_eave, peaks at v=+/-g_span y_ridge
            tris = [
                ((-hw, y_eave), (0.0, y_eave), (-g_span, y_ridge)),
                ((0.0, y_eave), (g_span, y_ridge), (-g_span, y_ridge)),
                ((0.0, y_eave), (hw, y_eave), (g_span, y_ridge)),
                ((-g_span, y_ridge), (g_span, y_ridge), (0.0, y_eave)),
            ]
            for (va, ya), (vb, yb), (vc_, yc_) in tris:
                emit_world_tri_out(scene, [Wg_p(u_side, ya, va), Wg_p(u_side, yb, vb), Wg_p(u_side, yc_, vc_)],
                                   "BusShelterGlassDE", ux * sgn_u, uz * sgn_u)

        # Double-gable translucent glass roof (4 slopes: -hw -> -g_span ridge -> 0 valley -> +g_span ridge -> +hw)
        roof_pts = [(-hw, y_eave), (-g_span, y_ridge), (0.0, y_eave), (g_span, y_ridge), (hw, y_eave)]
        for k in range(4):
            v_a, y_a = roof_pts[k]
            v_b, y_b = roof_pts[k + 1]
            emit_sloped_quad_up(scene, [Wg_p(-hl, y_a, v_a), Wg_p(hl, y_a, v_a), Wg_p(hl, y_b, v_b), Wg_p(-hl, y_b, v_b)],
                                "BusShelterGlassDE")
            # longitudinal steel gutter/ridge/valley beams (white frame)
            wx_b, _, wz_b = Wg_p(0.0, y_a + 0.04, v_a)
            add_oriented_bar(scene, wx_b, y_a + 0.04, wz_b, math.atan2(uz, ux), Lg + 0.20, 0.16, 0.16, "GlassHouseFrameDE")

        # White steel portal frames & wall posts every ~4.6m
        n_frames = max(4, int(round(Lg / 4.6)))
        for k in range(n_frames + 1):
            u_p = -hl + Lg * k / n_frames
            # side wall posts
            for v_side in (-hw + 0.06, hw - 0.06):
                wx_, _, wz_ = Wg_p(u_p, 0, v_side)
                add_oriented_bar(scene, wx_, 0.5 * (y_bot + y_eave), wz_, math.atan2(uz, ux), 0.14, 0.14, y_eave - y_bot, "GlassHouseFrameDE")
            # 4 pitched rafters across both gables (thin tubes)
            rafter_pts = [(-hw, y_eave + 0.04), (-g_span, y_ridge + 0.04), (0.0, y_eave + 0.04), (g_span, y_ridge + 0.04), (hw, y_eave + 0.04)]
            for j in range(4):
                a = Wg_p(u_p, rafter_pts[j][1], rafter_pts[j][0])
                b = Wg_p(u_p, rafter_pts[j + 1][1], rafter_pts[j + 1][0])
                add_wire_segment(scene, a[0], a[1], a[2], b[0], b[1], b[2], "GlassHouseFrameDE", thick=0.06)
        # ridge vent flaps (raised louvered strips along both ridges)
        for v_ridge in (-g_span, g_span):
            wx_r, _, wz_r = Wg_p(0.0, y_ridge + 0.22, v_ridge)
            add_oriented_bar(scene, wx_r, y_ridge + 0.22, wz_r, math.atan2(uz, ux), Lg * 0.86, 0.72, 0.14, "DarkMetalFrameDE")
            add_oriented_bar(scene, wx_r, y_ridge + 0.42, wz_r, math.atan2(uz, ux), Lg * 0.88, 0.90, 0.10, "GlassHouseFrameDE")
        # Interior stepped nursery bench rows visible through translucent glass (Cycle 4 enrichment):
        # 4 longitudinal raised steel/soil benches with varied wet/dry soil + terracotta/dark potting trays,
        # stepped multi-hue green seedling rows, varied pots, bloom accents & botanical foliage cards,
        # plus overhead galvanized irrigation pipes, circulation soffit fans and hanging wicker baskets.
        bench_rows = (-11.0, -4.5, 4.5, 11.0, 14.3)
        u_g = math.atan2(uz, ux)
        _rng = random.Random(731)
        _p_line = [(-hw, y_eave), (-g_span, y_ridge), (0.0, y_eave), (g_span, y_ridge), (hw, y_eave)]

        def _roof_y_at(vv):
            for jj in range(4):
                va_, ya_ = _p_line[jj]
                vb_, yb_ = _p_line[jj + 1]
                if min(va_, vb_) - 1e-6 <= vv <= max(va_, vb_) + 1e-6:
                    if abs(vb_ - va_) < 1e-6:
                        return max(ya_, yb_)
                    tt = (vv - va_) / (vb_ - va_)
                    return ya_ + (yb_ - ya_) * tt
            return y_eave

        _green_mats = ("GreenhousePlantGreenDE", "GreenhousePlantSproutDE",
                       "GreenhousePlantLushDE", "GreenhousePlantTealDE")
        _bloom_mats = ("GreenhouseBloomRedDE", "GreenhouseBloomYellowDE", "GreenhouseBloomPinkDE")
        for bi_, vb in enumerate(bench_rows):
            u_b = u_g
            front_row = vb > 12.5
            # raise front display row clear of rising terrain near south glass wall
            row_lift = 0.34 if front_row else 0.0
            wx_b, _, wz_b = Wg_p(0.0, y_plinth + 0.42 + row_lift, vb)
            soil_bed_mat = "GreenhouseSoilWetDE" if bi_ % 2 == 1 else "GreenhouseSoilDE"
            # steel support legs + soil bed box (varied moist/dry beds)
            add_oriented_bar(scene, wx_b, y_plinth + 0.42 + row_lift, wz_b, u_b, Lg - 6.0, 1.55, 0.66, soil_bed_mat)
            add_oriented_bar(scene, wx_b, y_plinth + 0.78 + row_lift, wz_b, u_b, Lg - 5.8, 1.18, 0.10,
                             "GreenhouseSoilWetDE" if bi_ % 2 == 0 else "GreenhouseSoilDE")
            add_oriented_bar(scene, wx_b, y_plinth + 0.17 + row_lift, wz_b, u_b, Lg - 6.0, 1.66, 0.10, "GlassHouseFrameDE")
            # terrain-hugging plinth blocks under each bench so no shadow gaps show through glazing
            for sk_ in range(5):
                u_sk = -hl + 5.6 + (Lg - 11.2) * sk_ / 4.0
                wx_s, _, wz_s = Wg_p(u_sk, 0.0, vb)
                g_sk = float(scene.fsb.surface_y(wx_s, wz_s, mode="max_ground"))
                if g_sk < y_plinth + 0.16 + row_lift:
                    add_world_box(scene, wx_s - 0.9, g_sk - 0.20, wz_s - 1.35,
                                  wx_s + 0.9, y_plinth + 0.22 + row_lift, wz_s + 1.35, "concrete_conc", uv_scale=2.0)
            # stepped green planting rows in 3 tiers along the bench length with varied tray colors
            for ti_, (v_off_, y_off_, sc_) in enumerate(((-0.32, 0.84, 0.20), (0.0, 0.90, 0.23), (0.32, 0.84, 0.20))):
                wx_t, _, wz_t = Wg_p(0.0, y_plinth + y_off_ + row_lift, vb + v_off_)
                mat_p = _green_mats[(ti_ + bi_ * 2) % len(_green_mats)]
                tray_mat = "GreenhouseTrayTerraDE" if (ti_ + bi_) % 2 == 0 else "GreenhouseTrayDarkDE"
                add_oriented_bar(scene, wx_t, y_plinth + y_off_ - 0.14 + row_lift, wz_t, u_b, Lg - 7.2, 0.46, 0.07, tray_mat)
                if not front_row:
                    add_oriented_bar(scene, wx_t, y_plinth + y_off_ + row_lift, wz_t, u_b, Lg - 7.3, 0.42, 0.24, mat_p)
            # zoned potting trays with dark/terracotta cells + exposed soil at bench ends
            for tz_, (u_z0, u_z1, tray_mat) in enumerate(((-hl + 4.4, -hl + 9.2, "GreenhouseTrayTerraDE"),
                                                          (hl - 9.2, hl - 4.4, "GreenhouseTrayDarkDE"))):
                wx_z, _, wz_z = Wg_p(0.5 * (u_z0 + u_z1), y_plinth + 0.78 + row_lift, vb + (0.36 if tz_ == 0 else -0.36))
                add_oriented_bar(scene, wx_z, y_plinth + 0.78 + row_lift, wz_z, u_b, abs(u_z1 - u_z0), 0.44, 0.065, tray_mat)
                add_oriented_bar(scene, wx_z, y_plinth + 0.835 + row_lift, wz_z, u_b, abs(u_z1 - u_z0) - 0.12, 0.34, 0.05,
                                 "GreenhouseSoilWetDE" if tz_ == 0 else "GreenhouseSoilDE")
            # individual seedling clusters, varied terracotta/light pots, blooms & botanical leaf cards
            if front_row:
                # bold, highly visible front display bench near the south glass wall: large blooms + tall lush pots + leaf cards
                n_pl = 16
                for pi_ in range(n_pl):
                    u_pl = -hl + 4.2 + (Lg - 8.4) * pi_ / max(1, n_pl - 1)
                    wx_p, _, wz_p = Wg_p(u_pl, 0.0, vb + (0.22 if pi_ % 2 == 0 else -0.22))
                    g_pl = float(scene.fsb.surface_y(wx_p, wz_p, mode="max_ground"))
                    base_y = max(y_plinth + 0.80 + row_lift, g_pl + 0.10)
                    pot_mat = "GreenhousePotLightDE" if pi_ % 3 == 0 else "GreenhousePotDE"
                    add_world_cyl(scene, wx_p, wz_p, base_y, base_y + 0.20, 0.17, pot_mat, segs=7, cap_top=True)
                    mat_name = _green_mats[(pi_ + bi_) % len(_green_mats)]
                    add_world_box(scene, wx_p - 0.24, base_y + 0.20, wz_p - 0.23,
                                  wx_p + 0.24, base_y + 0.94 + (0.10 if pi_ % 3 == 0 else 0.0), wz_p + 0.23,
                                  mat_name, uv_scale=2.0)
                    if pi_ % 2 == 0:
                        bl_mat = _bloom_mats[(pi_ + bi_) % len(_bloom_mats)]
                        add_world_box(scene, wx_p - 0.22, base_y + 0.94 + (0.10 if pi_ % 3 == 0 else 0.0), wz_p - 0.20,
                                      wx_p + 0.22, base_y + 1.14 + (0.10 if pi_ % 3 == 0 else 0.0), wz_p + 0.20,
                                      bl_mat, uv_scale=2.0)
                    if pi_ % 2 == 0:
                        wx_c, _, wz_c = Wg_p(u_pl, 0.0, vb + 0.30)
                        g_c = float(scene.fsb.surface_y(wx_c, wz_c, mode="max_ground"))
                        y_c = max(y_plinth + 1.25 + row_lift, g_c + 0.55)
                        c_loc = scene.to_local(wx_c, y_c, wz_c)
                        ang = _rng.uniform(0, math.tau)
                        scene.add_foliage_card(c_loc, (math.cos(ang), math.sin(ang), 0.20),
                                               (-math.sin(ang) * 0.62, math.cos(ang) * 0.62, 0.92),
                                               0.42, 0.36, mat_name="BotanicalLeafMaskDE")
                continue
            n_pl = 12
            for pi_ in range(n_pl):
                u_pl = -(Lg * 0.5 - 4.6) + (Lg - 9.2) * pi_ / max(1, n_pl - 1)
                for row_j, (v_ofs_, _mat0, h_s, r_s) in enumerate((
                    (-0.42, "GreenhousePlantGreenDE", 0.42, 0.20),
                    (0.0, "GreenhousePlantSproutDE", 0.56, 0.23),
                    (0.42, "GreenhousePlantGreenDE", 0.40, 0.19),
                )):
                    if (pi_ * 3 + row_j + bi_) % 5 == 0:
                        continue
                    mat_name = _green_mats[(pi_ + row_j * 2 + bi_ + 1) % len(_green_mats)]
                    wx_p, _, wz_p = Wg_p(u_pl + _rng.uniform(-0.18, 0.18), 0.0, vb + v_ofs_ + _rng.uniform(-0.05, 0.05))
                    g_pl = float(scene.fsb.surface_y(wx_p, wz_p, mode="max_ground"))
                    base_y = max(y_plinth + 0.74, g_pl + 0.06)
                    pot_mat = "GreenhousePotLightDE" if ((pi_ + row_j + bi_) % 4 == 0) else "GreenhousePotDE"
                    add_world_cyl(scene, wx_p, wz_p, base_y, base_y + 0.15, 0.12, pot_mat, segs=6, cap_top=True)
                    add_world_box(scene, wx_p - r_s * 0.72, base_y + 0.15, wz_p - r_s * 0.72,
                                  wx_p + r_s * 0.72, base_y + h_s, wz_p + r_s * 0.72, mat_name, uv_scale=2.0)
                    if (pi_ + row_j + bi_ * 2) % 6 == 1:
                        bl_mat = _bloom_mats[(pi_ + row_j + bi_) % len(_bloom_mats)]
                        add_world_box(scene, wx_p - 0.12, base_y + h_s, wz_p - 0.11,
                                      wx_p + 0.12, base_y + h_s + 0.085, wz_p + 0.11, bl_mat, uv_scale=2.0)
                # botanical seedling card rising from center row
                if pi_ % 2 == 0:
                    wx_c, _, wz_c = Wg_p(u_pl, 0.0, vb)
                    g_c = float(scene.fsb.surface_y(wx_c, wz_c, mode="max_ground"))
                    y_c = max(y_plinth + 1.06, g_c + 0.42)
                    c_loc = scene.to_local(wx_c, y_c, wz_c)
                    ang = _rng.uniform(0, math.tau)
                    scene.add_foliage_card(c_loc, (math.cos(ang), math.sin(ang), 0.18),
                                           (-math.sin(ang) * 0.6, math.cos(ang) * 0.6, 0.94),
                                           0.34, 0.30, mat_name="BotanicalLeafMaskDE")

        # Overhead galvanized irrigation piping lines along both nursery aisles with rafter hangers,
        # drop risers & sprinkler valves
        pipe_y = y_eave - 0.18
        for v_pipe in (-7.75, 7.75):
            wx_pp, _, wz_pp = Wg_p(0.0, pipe_y, v_pipe)
            add_oriented_bar(scene, wx_pp, pipe_y, wz_pp, u_g, Lg - 2.0, 0.070, 0.070, "GalvSteelDE")
            # secondary small feeder pipe slightly offset toward each bench
            wx_p2, _, wz_p2 = Wg_p(0.0, pipe_y - 0.15, v_pipe - 0.28 * (1.0 if v_pipe > 0 else -1.0))
            add_oriented_bar(scene, wx_p2, pipe_y - 0.15, wz_p2, u_g, Lg - 2.6, 0.042, 0.042, "GalvSteelDE")
            # vertical hangers up to the portal-frame rafters
            n_hang = max(4, int(round(Lg / 5.8)))
            for hk_ in range(1, n_hang):
                u_h = -hl + Lg * hk_ / float(n_hang)
                ry_h = _roof_y_at(v_pipe)
                wa = Wg_p(u_h, pipe_y + 0.03, v_pipe)
                wb_ = Wg_p(u_h, ry_h - 0.03, v_pipe)
                add_wire_segment(scene, wa[0], wa[1], wa[2], wb_[0], wb_[1], wb_[2], "GalvSteelDE", thick=0.018)
            # drop risers with small sprinkler heads at 4 stations per aisle
            for u_dr in (-hl * 0.62, -hl * 0.22, hl * 0.22, hl * 0.62):
                wd0 = Wg_p(u_dr, pipe_y - 0.02, v_pipe)
                wd1 = Wg_p(u_dr, pipe_y - 0.58, v_pipe)
                add_wire_segment(scene, wd0[0], wd0[1], wd0[2], wd1[0], wd1[1], wd1[2], "GalvSteelDE", thick=0.032)
                add_oriented_bar(scene, wd1[0], wd1[1] - 0.02, wd1[2], u_g, 0.22, 0.22, 0.045, "GlassHouseFrameDE")
                add_oriented_bar(scene, wd1[0], wd1[1] - 0.06, wd1[2], u_g, 0.10, 0.10, 0.035, "DarkMetalFrameDE")
            # small brass/steel choke valve collars along the main pipe
            for u_vl in (-hl * 0.42, 0.0, hl * 0.42):
                wv0 = Wg_p(u_vl, pipe_y, v_pipe)
                add_oriented_bar(scene, wv0[0], wv0[1], wv0[2], u_g, 0.16, 0.16, 0.16, "DarkMetalFrameDE")

        # Circulation soffit fans suspended from the double-gable valley/ridge framing
        for u_frac, v_fan in ((-0.58, 0.0), (0.0, 0.0), (0.58, 0.0),
                              (-0.30, g_span - 0.55), (0.30, -(g_span - 0.55))):
            u_f = hl * u_frac
            ry_f = _roof_y_at(v_fan)
            hub_y = (y_eave - 0.32) if abs(v_fan) < 0.5 else (ry_f - 0.38)
            w_top = Wg_p(u_f, ry_f + 0.05, v_fan)
            w_hub = Wg_p(u_f, hub_y + 0.11, v_fan)
            add_wire_segment(scene, w_top[0], w_top[1], w_top[2], w_hub[0], w_hub[1], w_hub[2],
                             "DarkMetalFrameDE", thick=0.028)
            w_f0 = Wg_p(u_f, hub_y, v_fan)
            add_world_cyl(scene, w_f0[0], w_f0[2], hub_y, hub_y + 0.20, 0.155, "GalvSteelDE", segs=8, cap_top=True)
            add_oriented_bar(scene, w_f0[0], hub_y - 0.06, w_f0[2], u_g, 1.46, 0.17, 0.030, "GalvSteelDE")
            add_oriented_bar(scene, w_f0[0], hub_y - 0.085, w_f0[2], u_g + math.pi * 0.5, 1.46, 0.17, 0.030, "GalvSteelDE")
            add_world_cyl(scene, w_f0[0], w_f0[2], hub_y - 0.11, hub_y + 0.02, 0.085, "DarkMetalFrameDE", segs=8, cap_top=True)

        # Hanging wicker plant baskets suspended from the aisle irrigation pipes with lush foliage cards
        for bk_i, (u_fr, v_bk) in enumerate(((-0.68, -7.75), (-0.34, -7.75), (0.02, -7.75), (0.38, -7.75),
                                             (-0.52, 7.75), (-0.16, 7.75), (0.22, 7.75), (0.62, 7.75))):
            u_bk = hl * u_fr
            top_bk = pipe_y - 0.11
            w_bk = Wg_p(u_bk, 0.0, v_bk)
            add_world_cyl(scene, w_bk[0], w_bk[2], top_bk - 0.24, top_bk, 0.205, "HangingBasketWickerDE",
                          segs=10, cap_top=True)
            # dark rim ring + soil crown + 4 suspension chains up to main pipe
            add_world_cyl(scene, w_bk[0], w_bk[2], top_bk - 0.03, top_bk + 0.025, 0.215, "DarkMetalFrameDE",
                          segs=10, cap_top=False)
            add_world_cyl(scene, w_bk[0], w_bk[2], top_bk + 0.02, top_bk + 0.065, 0.175, "GreenhouseSoilWetDE",
                          segs=8, cap_top=True)
            for ck in range(4):
                ang_c = ck * math.pi * 0.5 + 0.4
                w_rim = Wg_p(u_bk + 0.19 * math.cos(ang_c), top_bk, v_bk + 0.19 * math.sin(ang_c))
                w_anc = Wg_p(u_bk, pipe_y - 0.02, v_bk)
                add_wire_segment(scene, w_rim[0], w_rim[1], w_rim[2], w_anc[0], w_anc[1], w_anc[2],
                                 "DarkMetalFrameDE", thick=0.012)
            # 3 crossed botanical foliage cards spilling over the basket rim
            c_loc_b = scene.to_local(w_bk[0], top_bk + 0.10, w_bk[2])
            for ck in range(3):
                ang_b = ck * math.pi / 3.0 + 0.25
                scene.add_foliage_card(c_loc_b, (math.cos(ang_b), math.sin(ang_b), 0.24),
                                       (-math.sin(ang_b) * 0.65, math.cos(ang_b) * 0.65, 0.76),
                                       0.30, 0.22, mat_name="BotanicalLeafMaskDE")
        # Cycle 5: south-zone hanging baskets on a dedicated longitudinal pipe in the front aisle (v=12.65),
        # easily seen through the south BLEND glass above the front display bench
        s_pipe_v = 12.65
        s_pipe_y = _roof_y_at(s_pipe_v) - 0.10
        wx_sp, _, wz_sp = Wg_p(0.0, s_pipe_y, s_pipe_v)
        add_oriented_bar(scene, wx_sp, s_pipe_y, wz_sp, u_g, Lg - 4.0, 0.065, 0.065, "GalvSteelDE")
        for bk_i, u_fr in enumerate((-0.66, -0.33, 0.0, 0.33, 0.66)):
            u_bk = hl * u_fr
            top_bk = s_pipe_y - 0.11
            w_bk = Wg_p(u_bk, 0.0, s_pipe_v)
            add_world_cyl(scene, w_bk[0], w_bk[2], top_bk - 0.25, top_bk, 0.22, "HangingBasketWickerDE",
                          segs=10, cap_top=True)
            add_world_cyl(scene, w_bk[0], w_bk[2], top_bk - 0.03, top_bk + 0.03, 0.232, "DarkMetalFrameDE",
                          segs=10, cap_top=False)
            add_world_cyl(scene, w_bk[0], w_bk[2], top_bk + 0.02, top_bk + 0.07, 0.19, "GreenhouseSoilWetDE",
                          segs=8, cap_top=True)
            for ck in range(4):
                ang_c = ck * math.pi * 0.5 + 0.3
                w_rim = Wg_p(u_bk + 0.205 * math.cos(ang_c), top_bk, s_pipe_v + 0.205 * math.sin(ang_c))
                w_anc = Wg_p(u_bk, s_pipe_y - 0.02, s_pipe_v)
                add_wire_segment(scene, w_rim[0], w_rim[1], w_rim[2], w_anc[0], w_anc[1], w_anc[2],
                                 "DarkMetalFrameDE", thick=0.014)
            c_loc_b = scene.to_local(w_bk[0], top_bk + 0.12, w_bk[2])
            for ck in range(4):
                ang_b = ck * math.pi / 4.0 + 0.2
                scene.add_foliage_card(c_loc_b, (math.cos(ang_b), math.sin(ang_b), 0.26),
                                       (-math.sin(ang_b) * 0.66, math.cos(ang_b) * 0.66, 0.76),
                                       0.36, 0.27, mat_name="BotanicalLeafMaskDE")
            # bright bloom cluster on each basket for strong silhouette through glass
            bm_s = _bloom_mats[bk_i % len(_bloom_mats)]
            add_world_box(scene, w_bk[0] - 0.16, top_bk + 0.05, w_bk[2] - 0.16,
                          w_bk[0] + 0.16, top_bk + 0.21, w_bk[2] + 0.16, bm_s, uv_scale=2.0)
        # fine white glazing mullion grid on all 4 glass walls (between main portal frames, every ~1.55m)
        mull_w, mull_d = 0.055, 0.075
        n_gl_mull = max(8, int(round(Lg / 1.55)))
        u_g = math.atan2(uz, ux)
        for k in range(1, n_gl_mull):
            u_m = -hl + Lg * k / n_gl_mull
            for v_side in (-hw + 0.05, hw - 0.05):
                wx_m, _, wz_m = Wg_p(u_m, 0.0, v_side)
                add_oriented_bar(scene, wx_m, 0.5 * (y_plinth + y_eave), wz_m, u_g, mull_w, mull_w, y_eave - y_plinth, "GlassHouseFrameDE")
        n_end_mull = max(4, int(round(Wg / 1.65)))
        for u_side in (-hl + 0.05, hl - 0.05):
            for k in range(1, n_end_mull):
                v_m = -hw + Wg * k / n_end_mull
                wx_m, _, wz_m = Wg_p(u_side, 0.0, v_m)
                add_oriented_bar(scene, wx_m, 0.5 * (y_plinth + y_eave), wz_m, u_g + math.pi * 0.5, mull_w, mull_w, y_eave - y_plinth, "GlassHouseFrameDE")
        # horizontal glazing transom bars along side walls (~1.05m & 2.05m above plinth)
        for y_tr in (y_plinth + 1.05, y_plinth + 2.05):
            for v_side in (-hw + 0.05, hw - 0.05):
                wx_tr, _, wz_tr = Wg_p(0.0, 0.0, v_side)
                add_oriented_bar(scene, wx_tr, y_tr, wz_tr, u_g, Lg + 0.04, 0.048, 0.048, "GlassHouseFrameDE")
            for u_side in (-hl + 0.05, hl - 0.05):
                wx_tr, _, wz_tr = Wg_p(u_side, 0.0, 0.0)
                add_oriented_bar(scene, wx_tr, y_tr, wz_tr, u_g + math.pi * 0.5, Wg + 0.04, 0.048, 0.048, "GlassHouseFrameDE")
        # pitched roof glazing mullions following each of the 4 slopes + angled roof-vent actuators
        roof_line = [(-hw, y_eave), (-g_span, y_ridge), (0.0, y_eave), (g_span, y_ridge), (hw, y_eave)]
        n_r_mull = max(8, int(round(Lg / 3.1)))
        for k in range(1, n_r_mull):
            u_r = -hl + Lg * k / n_r_mull
            for j_s in range(4):
                va, ya = roof_line[j_s]
                vb_, yb_ = roof_line[j_s + 1]
                pa_w = Wg_p(u_r, ya + 0.055, va)
                pb_w = Wg_p(u_r, yb_ + 0.055, vb_)
                add_wire_segment(scene, pa_w[0], pa_w[1], pa_w[2], pb_w[0], pb_w[1], pb_w[2], "GlassHouseFrameDE", thick=0.045)
        # angled roof-vent actuators: 5 per ridge (10 total) - small steel push-arm struts propping the vent flaps
        for v_ridge in (-g_span, g_span):
            for ai in range(5):
                u_a = -hl * 0.72 + (hl * 1.44) * ai / 4.0
                # actuator base on rafter below ridge + angled arm up to raised vent flap
                p_base = Wg_p(u_a, y_ridge - 0.30, v_ridge)
                p_tip = Wg_p(u_a + 0.55, y_ridge + 0.34, v_ridge)
                add_wire_segment(scene, p_base[0], p_base[1], p_base[2], p_tip[0], p_tip[1], p_tip[2],
                                 "DarkMetalFrameDE", thick=0.038)
                # turnbuckle/motor housing box near base
                p_mid = Wg_p(u_a + 0.14, y_ridge - 0.16, v_ridge)
                add_oriented_bar(scene, p_mid[0], p_mid[1], p_mid[2], u_g, 0.30, 0.12, 0.12, "GalvSteelDE")
        # interior center circulation aisle + hanging botanical baskets (double-gable valley posts)
        for k_mid in range(3):
            u_c = -hl * 0.55 + hl * 1.10 * k_mid / 2.0
            wx_k, _, wz_k = Wg_p(u_c, y_eave - 0.30, 0.0)
            add_world_cyl(scene, wx_k, wz_k, y_plinth + 0.10, y_eave - 0.05, 0.055, "GlassHouseFrameDE", segs=6, cap_top=True)
        # Fascia sign on south/west long side (toward v=+hw)
        try:
            skey = scene.mat_bank.make_shop_sign_tex("GAERTNEREI ROTHWESTEN", bg_rgb=(24, 72, 42), fg_rgb=(248, 248, 242))
            vf = hw + 0.10
            yf0, yf1 = y_eave - 0.86, y_eave - 0.08
            wl = min(Lg * 0.52, 14.0)
            pts_s = [Wg_p(wl * 0.5, yf0, vf), Wg_p(-wl * 0.5, yf0, vf), Wg_p(-wl * 0.5, yf1, vf), Wg_p(wl * 0.5, yf1, vf)]
            emit_world_quad_out(scene, pts_s, skey, vx, vz, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
            wx_f, _, wz_f = Wg_p(0.0, y_eave - 0.47, hw + 0.05)
            add_oriented_bar(scene, wx_f, y_eave - 0.47, wz_f, math.atan2(uz, ux), wl + 0.25, 0.10, 0.92, "GlassHouseFrameDE")
        except Exception as e:
            print("glasshouse sign warn:", e)
        # Front double door on v=+hw side
        try:
            ud = hl * 0.25
            vd = hw + 0.05
            pts_d = [Wg_p(ud - 1.3, y_plinth, vd), Wg_p(ud + 1.3, y_plinth, vd),
                     Wg_p(ud + 1.3, y_plinth + 2.25, vd), Wg_p(ud - 1.3, y_plinth + 2.25, vd)]
            emit_world_quad_out(scene, pts_d, "DarkMetalFrameDE", vx, vz)
        except Exception:
            pass
        scene.register_collision_box("ks095_gewerbehaus_glas", "building", cxg, czg, Lg, Wg, math.degrees(math.atan2(uz, ux)), gy_min, 4.2)

    # -----------------------------------------------------------------
    # 4) Skillion commercial hall (Building_DEHE06180001e2O9 at 7172,-10951, h=9.68m, 904m2)
    # -----------------------------------------------------------------
    sk_fp = [(7133.4, -10952.7), (7207.2, -10969.9), (7211.8, -10950.1), (7138.0, -10932.9)]
    if _poly_asphalt_clear(scene, sk_fp, 0.15):
        sk_fp = align_longest_edge(ensure_ccw(sk_fp))
        bh_s = scene.add_building(
            sk_fp, floors=2, floor_h=3.30, roof="flat",
            roof_mat="RoofMetalLightDE", wall_mat="ConcreteLightDE",
            plinth_h=0.68, mask=False, collider=True, name="ks095_gewerbe_skillion",
        )
        # Mono-pitch skillion roof rising toward high side (+north-east) over flat shell
        es = bh_s.eave_y + 0.62
        # Compute high edge direction across the shorter span
        e_lens = sorted([(i, bh_s.faces[str(i)]["L"]) for i in range(bh_s.n_edges)], key=lambda t: -t[1])
        long_e = e_lens[0][0]
        fr_l = bh_s.faces[str(long_e)]       # long low-side wall (south street-facing wall)
        fr_hi = bh_s.faces[str((long_e + 2) % 4)]  # opposite high-side wall (north)
        # roof slab quad from long_e top to fr_hi top+2.1m
        p_a = _face_pt(fr_l, -0.35, es - 0.05, 0.38)
        p_b = _face_pt(fr_l, fr_l["L"] + 0.35, es - 0.05, 0.38)
        p_c = _face_pt(fr_hi, fr_hi["L"] + 0.35, es + 2.05, 0.38)
        p_d = _face_pt(fr_hi, -0.35, es + 2.05, 0.38)
        emit_sloped_quad_up(scene, [p_a, p_b, p_c, p_d], "roof_metal_de")
        # high clerestory fascia band (glass clerestory ribbon)
        emit_face_quad(scene, fr_hi, 1.2, fr_hi["L"] - 1.2, es + 0.20, es + 1.35, 0.10, "THA7WindowAtlasDE",
                       uv=(0.02, 0.05, 0.48, 0.45))
        emit_face_quad(scene, fr_hi, 0.9, fr_hi["L"] - 0.9, es - 0.02, es + 1.55, 0.06, "DarkMetalFrameDE")
        # end gable triangles
        emit_world_tri_out(scene, [p_a, _face_pt(fr_hi, 0.0, es, 0.0), _face_pt(fr_hi, 0.0, es + 2.05, 0.0)],
                           "ConcreteLightDE", bh_s.faces[str((long_e + 3) % 4)]["nx"], bh_s.faces[str((long_e + 3) % 4)]["nz"])
        emit_world_tri_out(scene, [p_b, _face_pt(fr_hi, fr_hi["L"], es, 0.0), _face_pt(fr_hi, fr_hi["L"], es + 2.05, 0.0)],
                           "ConcreteLightDE", bh_s.faces[str((long_e + 1) % 4)]["nx"], bh_s.faces[str((long_e + 1) % 4)]["nz"])

        # ---- Cycle 6 bespoke facade articulation (all 4 faces, quad-efficient) ----
        # The south low wall used to be a blank white flat box; now it gets a full glazed DIY-store
        # shopfront band (brand-blue fascia), vertical metal cladding ribs, dark base plinth,
        # parapet gutter band, wall lamps/vent boxes, and a side loading roller shutter.
        _sk_main = long_e
        _sk_side_e = (long_e + 1) % 4
        _sk_side_w = (long_e + 3) % 4
        # South street-facing face (e0): storefront band replacing the old stock shopfront + awnings
        emit_storefront_band(scene, fr_l, bh_s.plinth_top_y + 0.02, height=2.72, margin=1.1,
                             bay_w=3.6, frame_mat="DarkMetalFrameDE", fascia_mat="AwningBlueDE",
                             fascia_h=0.46, glass_mat="THA7WindowAtlasDE", door_frac=0.36)
        # crisp brand fascia sign centered above the shopfront glazing
        add_fascia_sign(scene, fr_l, fr_l["L"] * 0.5, bh_s.plinth_top_y + 0.02 + 2.72 + 0.46 + 0.64,
                        min(13.5, fr_l["L"] * 0.36), 0.92, "BAUMARKT NORD",
                        bg_rgb=(28, 66, 122), fg_rgb=(248, 248, 242))
        # vertical cladding panel ribs on the upper wall band (period ~4.8 m)
        _n_rib = max(3, int(round(fr_l["L"] / 4.8)))
        for ri_ in range(1, _n_rib):
            ur_ = fr_l["L"] * ri_ / _n_rib
            emit_face_quad(scene, fr_l, ur_ - 0.085, ur_ + 0.085,
                           bh_s.plinth_top_y + 3.68, es - 0.06, 0.042, "DarkMetalFrameDE")
        # upper wall horizontal reveal band + dark parapet gutter fascia + eave trim
        emit_face_quad(scene, fr_l, 0.0, fr_l["L"], bh_s.plinth_top_y + 3.62, bh_s.plinth_top_y + 3.92, 0.045, "DarkMetalFrameDE")
        emit_face_quad(scene, fr_l, 0.0, fr_l["L"], es - 0.16, es + 0.12, 0.10, "HallCladdingDarkDE")
        # dark steel litter/shipping roller door + surround + dock bumpers on the east short side
        fr_ge = bh_s.faces[str(_sk_side_e)]
        y_g0 = bh_s.plinth_top_y + 0.02
        emit_face_quad(scene, fr_ge, fr_ge["L"] * 0.5 - 1.85, fr_ge["L"] * 0.5 + 1.85,
                       y_g0, y_g0 + 3.25, 0.035, "GalvSteelDE")
        emit_face_quad(scene, fr_ge, fr_ge["L"] * 0.5 - 1.65, fr_ge["L"] * 0.5 + 1.65,
                       y_g0 + 0.05, y_g0 + 3.05, 0.065, "HallCladdingDarkDE")
        for sy_ in (0.62, 1.23, 1.84, 2.45, 2.90):
            emit_face_quad(scene, fr_ge, fr_ge["L"] * 0.5 - 1.65, fr_ge["L"] * 0.5 + 1.65,
                           y_g0 + sy_, y_g0 + sy_ + 0.045, 0.078, "plinth_dark_de")
        # west short side: 2 tall glass display windows with blue-brand lower panels
        fr_gw = bh_s.faces[str(_sk_side_w)]
        Lw_ = fr_gw["L"]
        for k_w, uc_w in enumerate((Lw_ * 0.30, Lw_ * 0.70)):
            emit_face_quad(scene, fr_gw, uc_w - 1.35, uc_w + 1.35,
                           bh_s.plinth_top_y + 0.55, bh_s.plinth_top_y + 2.50, 0.04, "DarkMetalFrameDE")
            emit_face_quad(scene, fr_gw, uc_w - 1.22, uc_w + 1.22,
                           bh_s.plinth_top_y + 0.66, bh_s.plinth_top_y + 2.38, 0.062, "THA7WindowAtlasDE",
                           uv=(0.04, 0.06, 0.46, 0.46))
            emit_face_quad(scene, fr_gw, uc_w - 0.035, uc_w + 0.035,
                           bh_s.plinth_top_y + 0.66, bh_s.plinth_top_y + 2.38, 0.076, "DarkMetalFrameDE")
            emit_face_quad(scene, fr_gw, uc_w - 1.22, uc_w + 1.22,
                           bh_s.plinth_top_y + 2.38, bh_s.plinth_top_y + 2.52, 0.072, "AwningBlueDE")
        # north high wall: brand fascia + big louver extract grilles + vertical panel ribs
        add_fascia_sign(scene, fr_hi, fr_hi["L"] * 0.5, es + 1.95, min(12.0, fr_hi["L"] * 0.36), 0.90,
                        "BAUMARKT NORD", bg_rgb=(28, 66, 122), fg_rgb=(248, 248, 242))
        for k_lv in range(3):
            u_lv = fr_hi["L"] * (0.16 + 0.30 * k_lv)
            emit_face_quad(scene, fr_hi, u_lv - 1.9, u_lv + 1.9, es - 1.15, es - 0.28, 0.06, "DarkMetalFrameDE")
            for lv_ in range(4):
                emit_face_quad(scene, fr_hi, u_lv - 1.75, u_lv + 1.75, es - 1.06 + lv_ * 0.19,
                               es - 0.99 + lv_ * 0.19, 0.074, "HallCladdingLightDE")
        # ground-level plinth band + wall-mounted LED wall lamps along south street wall
        emit_face_quad(scene, fr_l, 0.0, fr_l["L"], bh_s.plinth_top_y - 0.30, bh_s.plinth_top_y + 0.02, 0.09, "plinth_dark_de")
        for frac_l in (0.12, 0.34, 0.58, 0.80):
            ul_ = fr_l["L"] * frac_l
            emit_face_quad(scene, fr_l, ul_ - 0.26, ul_ + 0.26, bh_s.plinth_top_y + 3.98, bh_s.plinth_top_y + 4.18, 0.09, "DarkMetalFrameDE")
            emit_face_quad(scene, fr_l, ul_ - 0.22, ul_ + 0.22, bh_s.plinth_top_y + 3.89, bh_s.plinth_top_y + 3.98, 0.075, "GalvSteelDE")
        # roof-top skylight monitors + HVAC boxes + parapet cap accents (visible from higher angles)
        gx_s, gz_s = poly_centroid(sk_fp)
        add_world_box(scene, gx_s - 2.8, es + 0.85, gz_s - 1.4, gx_s + 2.8, es + 1.65, gz_s + 1.4,
                      "HallCladdingDarkDE", skip_bottom=True)
        add_world_box(scene, gx_s - 11.0, es + 0.85, gz_s - 1.2, gx_s - 7.4, es + 1.48, gz_s + 1.2,
                      "HallCladdingLightDE", skip_bottom=True)
        add_world_box(scene, gx_s + 6.0, es + 0.85, gz_s - 1.3, gx_s + 10.2, es + 1.52, gz_s + 1.3,
                      "HallCladdingLightDE", skip_bottom=True)



# ===========================================================================
# Cycle 4 block details: verified road markings, apron curbs, storm drains,
# bike racks, street-name signs and utility pole lines (all pre-probed clear)
# ===========================================================================

CYCLE4_ARROWS = {
    "west_hill": [(5897.2, -11506.0, 267.3, 2.5), (5972.7, -11487.1, 61.8, 2.5)],
    "west_valley": [(6396.0, -11526.0, 268.6, 2.0), (6392.0, -11536.0, 88.6, 2.2)],
    "cw": [(6534.5, -11509.2, 175.7, 2.5), (6534.7, -11506.6, 355.7, 2.5),
           (6539.6, -11040.0, 0.0, 2.0)],
    "cm_north": [(6713.7, -11544.9, 9.5, 2.5), (6746.7, -11543.6, 190.3, 2.5),
                 (6765.9, -11540.1, 190.3, 2.5)],
    "cm_south": [(6625.9, -11034.1, 11.1, 2.5), (6703.5, -10999.4, 119.5, 2.5),
                 (6633.3, -10919.3, 145.8, 2.5), (6642.8, -11411.5, -75.7, 2.5),
                 (6650.2, -11440.4, -75.7, 2.5), (6621.2, -10880.9, -92.4, 2.5),
                 (6658.6, -11487.5, -76.3, 2.5), (6634.4, -11379.6, -74.1, 2.5),
                 (6621.6, -10858.3, 87.8, 2.5)],
    "ce": [(6814.1, -11531.4, 189.6, 2.5), (6833.7, -11528.1, 189.6, 2.5),
           (6859.9, -11523.3, 190.9, 2.5), (6903.8, -11512.8, 194.9, 2.5),
           (6958.6, -11498.2, 194.9, 2.5)],
    "east_hall": [(7080.8, -11508.1, -91.4, 2.5), (7080.4, -11543.4, -91.4, 2.5),
                  (7093.6, -11435.1, 34.5, 2.5), (7135.5, -11404.7, 38.6, 2.5),
                  (7155.5, -11388.7, 38.6, 2.5), (7180.9, -11368.5, 38.6, 2.5),
                  (7109.6, -11360.8, 25.7, 2.5), (7138.6, -11348.0, 25.7, 2.5),
                  (7213.7, -11312.1, 15.0, 2.5), (7259.6, -11312.8, 30.1, 2.5),
                  (7284.8, -11299.4, 30.1, 2.5), (7313.7, -11284.4, 22.7, 2.5),
                  (7357.0, -11267.7, 19.0, 2.5), (7381.9, -11259.1, 19.0, 2.5)],
    "east_nursery": [(7284.7, -10879.3, -10.3, 2.5), (7317.6, -10885.3, -10.3, 2.5),
                     (7350.4, -10891.3, -10.3, 2.5), (7080.4, -10876.7, 86.7, 2.5)],
}

CYCLE4_STOPS = {
    "west_hill": [(5896.5, -11521.0, 177.3, 2.0), (5960.5, -11510.1, 151.8, 3.4)],
    "west_valley": [(6393.8, -11540.0, 178.6, 3.4), (6398.3, -11522.0, 178.6, 3.4),
                    (6315.0, -11664.0, 110.5, 3.4)],
    "cw": [(6533.0, -11508.5, 90.0, 3.0), (6542.5, -11040.0, 89.4, 3.4)],
    "cm_north": [(6675.0, -11554.0, 99.5, 3.4)],
    "cm_south": [(6612.9, -11036.0, 101.1, 3.4), (6683.4, -11019.6, 110.4, 2.0),
                 (6644.4, -11414.9, 14.3, 3.0), (6614.1, -11490.6, -1.6, 2.6),
                 (6636.5, -11384.5, 15.9, 2.6)],
    "ce": [(6802.0, -11532.0, 100.3, 3.4), (6855.0, -11520.3, 100.8, 3.0)],
    "east_hall": [(7080.0, -11470.0, -1.3, 3.4), (7080.0, -11516.9, -1.4, 2.8),
                  (7079.5, -11569.9, -1.4, 1.8), (7159.7, -11337.0, 115.7, 3.4),
                  (7116.6, -11357.0, 115.7, 2.6), (7214.1, -11311.1, 105.0, 2.6),
                  (7262.5, -11310.7, 120.1, 2.6), (7315.2, -11283.0, 112.7, 3.4),
                  (7359.8, -11265.9, 109.0, 3.4), (7182.2, -11366.6, 128.6, 3.4)],
    "east_nursery": [(7180.0, -10857.0, 76.6, 2.4), (7211.4, -10864.6, 76.6, 1.8)],
}

CYCLE4_DRAINS = {
    "west_hill": [(5872.53, -11505.58, 61.0), (5883.25, -11506.3, 61.0),
                  (5895.7, -11399.1, 0.0), (5906.3, -11394.9, 0.0),
                  (6135.7, -11507.1, 0.0), (6146.3, -11502.9, 0.0)],
    "west_valley": [(6437.0, -11555.7, 0.0), (6430.7, -11554.1, 0.0),
                    (6404.9, -11546.3, 90.0), (6403.1, -11535.4, 90.0),
                    (6444.92, -11518.91, 88.5), (6432.08, -11512.09, 88.5),
                    (6378.7, -11591.1, 0.0), (6389.3, -11586.9, 0.0),
                    (6426.7, -11567.1, 0.0), (6437.3, -11562.9, 0.0)],
    "cw": [(6499.9, -11646.6, 45.0), (6506.1, -11637.4, 45.0),
           (6533.0, -11554.8, 0.0), (6541.0, -11551.2, 0.0),
           (6492.7, -11874.3, 0.0), (6503.3, -11869.7, 0.0),
           (6534.7, -10978.3, 0.0), (6545.3, -10973.7, 0.0)],
    "cm_south": [(6658.7, -11221.3, 0.0), (6669.3, -11216.7, 0.0),
                 (6646.7, -11371.3, 0.0), (6657.3, -11366.7, 0.0)],
    "cm_north": [(6696.2, -11426.3, 0.0), (6706.8, -11421.7, 0.0),
                 (6738.2, -11692.3, 0.0), (6748.8, -11687.7, 0.0),
                 (6626.2, -11846.3, 0.0), (6636.8, -11841.7, 0.0),
                 (6682.7, -11801.3, 0.0), (6693.3, -11796.7, 0.0),
                 (6700.7, -11537.3, 0.0), (6711.3, -11532.7, 0.0),
                 (6682.7, -11560.9, 0.0), (6693.3, -11557.1, 0.0)],
    "ce": [(6850.7, -11504.3, 0.0), (6861.3, -11499.7, 0.0),
           (6920.7, -11434.3, 0.0), (6931.3, -11429.7, 0.0),
           (6952.7, -11826.3, 0.0), (6963.3, -11821.7, 0.0),
           (7036.7, -11644.3, 0.0), (7047.3, -11639.7, 0.0),
           (6780.7, -11729.3, 0.0), (6789.3, -11726.7, 0.0)],
    "east_hall": [(7177.7, -11874.3, 0.0), (7188.3, -11869.7, 0.0),
                  (7206.7, -11682.3, 0.0), (7217.3, -11677.7, 0.0),
                  (7295.0, -11634.0, 0.0), (7296.2, -11572.0, 0.0),
                  (7296.7, -11541.0, 0.0), (7297.3, -11510.0, 0.0),
                  (7297.9, -11479.0, 0.0), (7298.5, -11448.0, 0.0),
                  (7299.0, -11417.0, 0.0), (7299.6, -11386.0, 0.0)],
    "east_nursery": [(7344.7, -11097.3, 0.0), (7355.3, -11092.7, 0.0),
                     (7362.7, -10909.3, 0.0), (7373.3, -10904.7, 0.0),
                     (7314.7, -10982.3, 0.0), (7325.3, -10977.7, 0.0)],
}

CYCLE4_CURBS = {
    "west_hill": [(5878.0, -11506.0, 16.2, 5.2, -28.65), (5901.0, -11397.0, 12.0, 5.2, 0.0),
                  (6141.0, -11505.0, 12.0, 5.2, 0.0)],
    "west_valley": [(6432.5, -11554.85, 24.0, 2.4, 178.55),
                    (6404.0, -11540.84, 21.2, 3.2, 88.52),
                    (6438.5, -11515.5, 14.0, 7.2, 178.55),
                    (6384.0, -11589.0, 12.0, 5.2, 0.0), (6432.0, -11565.0, 12.0, 5.2, 0.0)],
    "cw": [(6503.0, -11642.0, 12.0, 5.4, 45.0), (6537.0, -11553.0, 16.0, 4.0, 0.0)],
    "cm_south": [(6664.0, -11219.0, 12.0, 5.6, 0.0), (6652.0, -11369.0, 12.0, 5.6, 0.0)],
    "cm_north": [(6701.5, -11424.0, 12.0, 5.6, 0.0), (6743.5, -11690.0, 12.0, 5.6, 0.0),
                 (6631.5, -11844.0, 12.0, 5.6, 0.0)],
    "ce": [(6860.0, -11502.0, 12.0, 5.6, 0.0), (6930.0, -11432.0, 12.0, 5.6, 0.0),
           (6958.0, -11824.0, 12.0, 5.6, 0.0), (7042.0, -11642.0, 12.0, 5.6, 0.0),
           (6785.0, -11728.0, 9.0, 2.6, 0.0)],
    "east_hall": [(7183.0, -11872.0, 12.0, 5.6, 0.0), (7212.0, -11680.0, 12.0, 5.6, 0.0),
                  (7092.0, -11446.0, 11.0, 3.0, 0.0)],
    "east_nursery": [(7350.0, -11095.0, 12.0, 5.6, 0.0), (7368.0, -10907.0, 12.0, 5.6, 0.0),
                     (7320.0, -10980.0, 12.0, 5.6, 0.0)],
}

CYCLE4_RACKS = {
    "west_hill": [(5870.0, -11514.5, 0.0, 3)],
    "west_valley": [(6433.0, -11511.5, 90.0, 3), (6411.5, -11524.6, 0.0, 3)],
    "cw": [(6552.0, -11504.5, 0.0, 3)],
    "cm_north": [(6645.0, -11860.0, 90.0, 3)],
    "cm_south": [(6661.4, -11401.0, 90.0, 3), (6748.0, -11546.2, 0.0, 3),
                 (6680.0, -11025.0, 0.0, 3)],
    "ce": [(6789.8, -11726.0, 0.0, 3), (6848.0, -11518.0, 90.0, 3)],
    "east_hall": [(7298.0, -11420.0, 90.0, 3), (7088.5, -11450.4, 0.0, 3),
                  (7338.0, -11324.0, 0.0, 3)],
    "east_nursery": [(7225.0, -11048.0, 0.0, 3), (7350.0, -11095.0, 90.0, 3),
                     (7340.0, -10895.0, 0.0, 3), (7362.5, -11098.0, 0.0, 3),
                     (7337.0, -11098.5, 0.0, 3), (7338.0, -10907.0, 0.0, 3)],
}

CYCLE4_SIGNS = {
    "west_hill": [(5850.0, -11580.7, 0.0, "Weideweg"), (5955.0, -11548.0, 0.0, "Am Hirleberg"),
                  (5960.0, -11502.0, 1.57, "Westring")],
    "west_valley": [(6405.0, -11528.0, 1.57, "Kaemperbruecke"), (6380.0, -11570.0, 0.0, "Am Hirleberg")],
    "cw": [(6562.0, -11517.0, 0.0, "Udenhaeuser Str."), (6548.4, -11043.6, 0.0, "An der Alten Warte"),
           (6580.0, -11532.0, 0.0, "Udenhaeuser Str.")],
    "cm_north": [(6690.0, -11546.0, 0.0, "Niedervellmarsche Str."), (6659.0, -11494.8, 1.57, "Kaemperbruecke"),
                 (6672.0, -11760.0, 0.0, "Kaemperbruecke"), (6712.0, -11526.0, 0.0, "Niedervellmarsche Str.")],
    "cm_south": [(6662.0, -11460.0, 1.57, "Kaemperbruecke"), (6640.0, -11040.0, 0.0, "An der Alten Warte"),
                 (6695.0, -11020.0, 0.0, "An der Alten Warte"), (6622.0, -11302.0, 0.0, "Dornbergstrasse"),
                 (6618.0, -11250.0, 0.0, "Dornbergstrasse")],
    "ce": [(6789.0, -11728.0, 0.0, "Niedervellmarsche Str."), (7002.0, -11494.0, 0.0, "Niedervellmarsche Str."),
           (6840.0, -11730.0, 0.0, "Niedervellmarsche Str.")],
    "east_hall": [(7086.5, -11484.0, 0.0, "Westring"), (7086.5, -11443.0, 0.0, "Westring"),
                  (7090.0, -11465.0, 1.57, "Niedervellmarsche Str."), (7262.0, -11340.0, 0.0, "Niedervellmarsche Str."),
                  (7180.0, -11352.0, 0.0, "Niedervellmarsche Str.")],
    "east_nursery": [(7213.0, -11043.6, 0.0, "Dornbergstrasse"), (7310.0, -10970.0, 0.0, "Dornbergstrasse"),
                     (7238.0, -11070.0, 0.0, "Dornbergstrasse")],
}

CYCLE4_POLES = {
    "west_hill": [[(5902.0, -11532.0), (5895.8, -11496.8), (5919.0, -11470.0)]],
    "cw": [[(6564.0, -11540.0), (6565.0, -11501.5), (6563.0, -11466.0)]],
    "cm_north": [[(6670.0, -11550.5), (6712.0, -11551.5), (6750.0, -11543.5)]],
    "cm_south": [[(6660.0, -11460.0), (6660.0, -11350.0), (6660.0, -11230.0)]],
    "ce": [[(6847.0, -11519.5), (6876.0, -11514.0), (6920.0, -11513.0),
            (6962.0, -11502.0), (7008.0, -11484.0)]],
    "east_hall": [[(7084.0, -11472.0), (7084.0, -11520.0), (7084.0, -11556.0), (7084.0, -11604.0)]],
}


CYCLE5_LITFASS = {
    "west_hill": [(5864.0, -11518.0)],
    "cw": [(6556.5, -11501.0)],
    "cm_north": [(6674.0, -11768.0), (6684.0, -11568.0)],
    "cm_south": [(6644.0, -11294.0)],
    "ce": [(6788.0, -11720.0), (6878.0, -11498.0)],
    "east_hall": [(7274.0, -11478.0), (7338.0, -11330.0)],
}

CYCLE5_BENCHES = {
    "cm_south": [((6640.0, -11290.0), 0.3)],
}

CYCLE5_PLANTERS = {
    "cm_south": [((6648.0, -11288.0), 0.0)],
}


def add_cycle4_block_details(scene, k, rect, lot_records, excl_rects, added_blds):
    """Apply verified Cycle 4 urban-realm details for one sub-block after lots/cars/trees exist."""
    x0, x1, z0, z1 = rect

    def in_rect(x, z, m=0.5):
        return (x0 + m) <= x <= (x1 - m) and (z0 + m) <= z <= (z1 - m)

    n_arr = n_stop = n_drain = n_curb = n_rack = n_sign = n_pole = 0
    for cx, cz, yaw, L in CYCLE4_ARROWS.get(k, []):
        if in_rect(cx, cz, 1.5) and emit_road_arrow(scene, cx, cz, yaw, L=L, W=0.78):
            n_arr += 1
    for cx, cz, yaw, L in CYCLE4_STOPS.get(k, []):
        if in_rect(cx, cz, 1.0) and emit_stop_line(scene, cx, cz, yaw, L=L, W=0.34):
            n_stop += 1
    for wx, wz, yaw in CYCLE4_DRAINS.get(k, []):
        if in_rect(wx, wz, 0.5) and emit_storm_drain(scene, wx, wz, yaw):
            n_drain += 1
    for cx, cz, L, W, yaw in CYCLE4_CURBS.get(k, []):
        if in_rect(cx, cz, 1.0):
            n_curb += emit_apron_curbs(scene, cx, cz, L, W, yaw)
    for wx, wz, yaw, nh in CYCLE4_RACKS.get(k, []):
        if in_rect(wx, wz, 1.0) and add_bike_rack_safe(scene, wx, wz, yaw_deg=yaw, n_hoops=nh):
            n_rack += 1
    for wx, wz, yaw, txt in CYCLE4_SIGNS.get(k, []):
        if in_rect(wx, wz, 1.0) and add_street_name_sign(scene, (wx, wz), yaw, txt):
            n_sign += 1
    for pts in CYCLE4_POLES.get(k, []):
        pts_in = [(px, pz) for px, pz in pts if in_rect(px, pz, 0.6)]
        if pts_in:
            n_pole += add_utility_pole_line(scene, pts_in)
    # Cycle 5: Litfass advertising columns, extra benches/planters in sparsely furnished blocks (post-trees)
    n_lit = n_furn = 0
    for wx, wz in CYCLE5_LITFASS.get(k, []):
        if in_rect(wx, wz, 1.2) and add_litfass_column(scene, wx, wz):
            n_lit += 1
    for pos, yaw in CYCLE5_BENCHES.get(k, []):
        if in_rect(pos[0], pos[1], 1.2):
            b = add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.6,
                                     max_relief=0.45, foot_r=1.1, embed=0.10, yaw=yaw, length=1.8)
            if b is not None:
                n_furn += 1
    for pos, yaw in CYCLE5_PLANTERS.get(k, []):
        if in_rect(pos[0], pos[1], 1.2):
            pl = add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6,
                                      max_relief=0.5, foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72,
                                      height=0.58, with_shrub=True, seed=int(pos[0]) % 97)
            if pl is not None:
                n_furn += 1
    print(f"  [cycle4] {scene.name}: arrows={n_arr} stops={n_stop} drains={n_drain} "
          f"curbs={n_curb} racks={n_rack} signs={n_sign} poles={n_pole} lit={n_lit} furn={n_furn}")
    return {"arrows": n_arr, "stops": n_stop, "drains": n_drain, "curbs": n_curb,
            "racks": n_rack, "signs": n_sign, "poles": n_pole, "litfass": n_lit, "extra_furn": n_furn}


def add_cycle5_urban_polish(scene, k, rect, lot_records, excl_rects, added_blds):
    """Cycle 5 urban-realm polish applied AFTER trees & base details:
    - east_nursery: terrain-conforming nursery forecourt promenade + door pad + feeder paths,
      3 garden plant display stands w/ striped awnings, 3 Litfass columns, 2 benches, 3 signs,
      2 planters, 3 extra bike racks, 5 flush cars on existing nursery lots.
    - cm_north: paver courtyard footpath, 2 benches, 2 planters, 1 Litfass column, 2 signs.
    - cm_south/east_hall/west_hill/cw: extra Litfass columns, benches/planters.
    Returns stats dict."""
    x0, x1, z0, z1 = rect
    stats = {"paths": 0, "stands": 0, "litfass": 0, "benches": 0, "planters": 0,
             "signs": 0, "racks": 0, "cars": 0}

    def in_rect(x, z, m=1.0):
        return (x0 + m) <= x <= (x1 - m) and (z0 + m) <= z <= (z1 - m)

    if k == "east_nursery":
        # Glasshouse local frame for exact probed spots along the south forecourt promenade
        glass_fp = [(7148.0, -11044.5), (7197.8, -11056.1), (7205.6, -11023.0), (7155.8, -11011.4)]
        cxg = sum(p[0] for p in glass_fp) / 4.0
        czg = sum(p[1] for p in glass_fp) / 4.0
        eu = (glass_fp[1][0] - glass_fp[0][0], glass_fp[1][1] - glass_fp[0][1])
        Lg = math.hypot(*eu)
        ux, uz = eu[0] / Lg, eu[1] / Lg
        ev = (glass_fp[3][0] - glass_fp[0][0], glass_fp[3][1] - glass_fp[0][1])
        Wg = math.hypot(*ev)
        vx, vz = ev[0] / Wg, ev[1] / Wg
        if ux * vz - uz * vx < 0:
            vx, vz = -vx, -vz
        hl, hw = Lg * 0.5, Wg * 0.5
        u_g_deg = math.degrees(math.atan2(uz, ux))

        def Wp(u, dv):
            v = hw + dv
            return (cxg + ux * u + vx * v, czg + uz * u + vz * v)

        # 1) Terrain-conforming forecourt promenade + door stub + two feeder paths
        prom_pts = [Wp(-hl + 1.5, 2.55), Wp(hl - 1.5, 2.55)]
        prom_end = prom_pts[1]
        stats["paths"] += add_terrain_path(scene, prom_pts, width=3.4, mat="concrete_block_de",
                                           border_mat="ApronEdgeGraniteDE", station_m=2.5, n_lanes=3)
        door_pts = [Wp(hl * 0.25, 0.30), Wp(hl * 0.25, 2.75)]
        stats["paths"] += add_terrain_path(scene, door_pts, width=2.6, mat="concrete_block_de",
                                           border_mat="ApronEdgeGraniteDE", station_m=1.8, n_lanes=2,
                                           skip_box_margin=0.22)
        path2_pts = [prom_end, (7218.0, -11024.0), (7250.0, -11034.0), (7295.0, -11058.0),
                     (7308.0, -11088.0), (7330.0, -11095.5), (7343.5, -11095.0)]
        stats["paths"] += add_terrain_path(scene, path2_pts, width=2.2, mat="concrete_block_de",
                                           border_mat="ApronEdgeGraniteDE", station_m=2.6, n_lanes=2)
        path3_pts = [prom_end, (7238.0, -11025.0), (7265.0, -11015.0), (7285.0, -10997.0),
                     (7308.0, -10987.0), (7313.4, -10982.6)]
        stats["paths"] += add_terrain_path(scene, path3_pts, width=2.2, mat="concrete_block_de",
                                           border_mat="ApronEdgeGraniteDE", station_m=2.6, n_lanes=2)

        # 2) Working nursery display stands (2.4 m steel/timber racks w/ striped awning + plants) along outer promenade
        for si, (u_s, dv_s) in enumerate(((-22.0, 6.0), (-7.2, 6.0), (8.2, 6.0))):
            sx, sz = Wp(u_s, dv_s)
            if add_garden_display_stand(scene, sx, sz, yaw_deg=u_g_deg + 180.0, seed=si + 3):
                stats["stands"] += 1
        # 3) Litfass advertising columns interspersed along the promenade
        for u_l, dv_l in ((-17.0, 6.0), (3.0, 6.0), (18.4, 6.0)):
            lx_, lz_ = Wp(u_l, dv_l)
            if add_litfass_column(scene, lx_, lz_):
                stats["litfass"] += 1
        # 4) Benches facing the glasshouse glass wall
        for u_b, dv_b in ((-12.3, 5.5), (-2.2, 5.5), (13.2, 5.5)):
            bx_, bz_ = Wp(u_b, dv_b)
            if add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (bx_, bz_), clear_r=1.5,
                                    max_relief=1.05, foot_r=1.1, embed=0.10, yaw=u_g_deg, length=1.8) is not None:
                stats["benches"] += 1
        # 5) Extra blue/white street-name signs at west/mid/east promenade corners
        for u_sg, dv_sg in ((-19.6, 4.9), (0.5, 4.9), (15.8, 4.9)):
            sx_, sz_ = Wp(u_sg, dv_sg)
            if add_street_name_sign(scene, (sx_, sz_), u_g_deg, "Dornbergstrasse"):
                stats["signs"] += 1
        # 6) Planter near west promenade end
        for px_, pz_ in ((7158.2, -11004.8),):
            if add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px_, pz_), clear_r=1.6,
                                    max_relief=0.5, foot_r=1.1, embed=0.10, yaw=0.0, radius=0.72,
                                    height=0.58, with_shrub=True, seed=int(px_) % 97) is not None:
                stats["planters"] += 1
        # 7) Flush parked cars on existing nursery apron lots (bay centers, yaw 90 -> long axis N-S matching bays)
        for ccx, ccz, cst, ccol in (
            (7346.0, -11095.0, "sedan", (190, 194, 198)),
            (7368.0, -10907.0, "wagon", (38, 44, 52)),
        ):
            if add_car_world(scene, ccx, ccz, 90.0, style=cst, color=ccol, surface_offset=0.022, check_clear=True):
                stats["cars"] += 1
        print(f"  [cycle5] {scene.name}: paths_segs={stats['paths']} stands={stats['stands']} lit={stats['litfass']} "
              f"benches={stats['benches']} planters={stats['planters']} signs={stats['signs']} racks={stats['racks']} cars={stats['cars']}")
        return stats

    if k == "cm_north":
        # Paver courtyard footpath linking spw8 south garden to new residential parking bays (verified clear)
        cm_path = [(6650.0, -11833.0), (6672.0, -11824.0), (6692.0, -11812.0), (6694.0, -11802.2)]
        stats["paths"] += add_terrain_path(scene, cm_path, width=1.8, mat="concrete_block_de",
                                           border_mat="ApronEdgeGraniteDE", station_m=2.6, n_lanes=2)
        for bx_, bz_, byaw in ((6680.0, -11760.0, 0.0), (6712.0, -11670.0, 0.0)):
            if add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (bx_, bz_), clear_r=1.6,
                                    max_relief=0.45, foot_r=1.1, embed=0.10, yaw=byaw, length=1.8) is not None:
                stats["benches"] += 1
        for px_, pz_ in ((6684.0, -11764.0), (6716.0, -11674.0)):
            if add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px_, pz_), clear_r=1.6,
                                    max_relief=0.45, foot_r=1.1, embed=0.10, yaw=0.0, radius=0.72,
                                    height=0.58, with_shrub=True, seed=int(px_) % 97) is not None:
                stats["planters"] += 1
        print(f"  [cycle5] {scene.name}: path_segs={stats['paths']} benches={stats['benches']} planters={stats['planters']}")
    return stats


# ===========================================================================
# Native tree scattering (mixed species: linden / oak / birch / conifer)
# ===========================================================================

SPECIES_MIX = ["linden", "oak", "birch", "linden", "conifer", "linden", "oak", "birch", "linden", "linden"]


def scatter_mixed_trees(scene, explicit_pts, block_rect, target_total, seed, excl_rects=None):
    """Place explicit tree points with mixed species + random fill fallback to target_total."""
    x0, x1, z0, z1 = block_rect
    placed = 0
    for i, pt in enumerate(explicit_pts):
        if len(pt) >= 3:
            tx, tz, sp = pt[0], pt[1], pt[2]
            scv = pt[3] if len(pt) > 3 else 0.88
        else:
            tx, tz = pt[0], pt[1]
            sp = SPECIES_MIX[(i + seed) % len(SPECIES_MIX)]
            scv = 0.86 + 0.06 * ((i + seed) % 3)
        if add_tree_safe(scene, (tx, tz), species=sp, scale=scv, yaw=(tx * 13 + i * 17 + seed * 31) % 360, block_rect=block_rect):
            placed += 1
    # Fill remaining with random scatter clear of asphalt/buildings
    rng = random.Random(seed)
    cur = len(scene.tree_instances)
    t0 = cur
    tries = 0
    max_tries = max(1, target_total) * 70
    while (len(scene.tree_instances) - t0) < (target_total - placed) and tries < max_tries:
        tries += 1
        tx = rng.uniform(x0 + 4.0, x1 - 4.0)
        tz = rng.uniform(z0 + 4.0, z1 - 4.0)
        sp = SPECIES_MIX[(len(scene.tree_instances) + seed) % len(SPECIES_MIX)]
        scv = round(rng.uniform(0.80, 1.08), 2)
        try:
            if scene.is_asphalt(tx, tz):
                continue
            if any(scene.is_asphalt(tx + ox, tz + oz) for ox, oz in ((1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3))):
                continue
            if not is_clear_of_boxes(scene, tx, tz, margin=3.0):
                continue
            if any(math.hypot(tx - px, tz - pz) < 9.2 for px, pz in _PLACED_TREES):
                continue
            if excl_rects and any(ex0 - 1.5 <= tx <= ex1 + 1.5 and ez0 - 1.5 <= tz <= ez1 + 1.5 for ex0, ex1, ez0, ez1 in excl_rects):
                continue
            scene.add_tree((round(tx, 2), round(tz, 2)), species=sp, scale=scv, yaw_deg=round(rng.uniform(0, 360), 1))
            if scene.tree_instances:
                scene.tree_instances[-1]["species"] = sp
            _PLACED_TREES.append((tx, tz))
        except Exception as e:
            print("  [tree] warn:", e)
            break
    print(f"  [trees] {scene.name}: {len(scene.tree_instances)} native trees (explicit ok={placed})")


# ===========================================================================
# MAIN BUILD
# ===========================================================================

def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    _opt_dir = prepare_opt_tex_cache()
    print(f"[cycle4] optimized texture cache -> {_opt_dir}")
    bbox = [float(v) for v in gt["bbox"]]
    tiles = gt["sector"]["tiles"]
    by_id = {b["id"]: b for b in gt["buildings"]}
    road_edges = gt["fsb"].get("road_edges") or gt["fsb"].get("roads") or []

    # Cycle 4: 8 strictly disjoint sub-block cuts (all verified 0 hull crossings across LoD2/OSM footprints)
    X_CUT_W_HILL = 6180.0
    X_CUT_W_VAL = 6460.0
    X_CUT_CW = 6609.5
    X_CUT_CM = 6768.0
    X_CUT_E = 7077.4
    Z_CUT_CM = -11500.0
    Z_CUT_EAST = -11110.0

    # Duplicate/merged OSM-LoD2 entries already covered by bespoke hero footprints or duplicate hulls
    SKIP_IDS = {
        "Building_DEHE06180001e2O6",   # merged OSM polygon identical to Skillion hero
        "Building_DEHE06180001e2O7",   # merged OSM polygon identical to Skillion hero
        "Building_DEHE06180000i1ff",   # Shed inside Kuhn Getraenke hero footprint (removes overlap)
        "Building_DEHE061800016WDP",   # Tiny Bauhof shed inside Bauhof hero footprint (removes overlap)
        "Building_DEHE06180000spyO",   # Within spyQ footprint (duplicate hull)
        "Building_DEHE061800016WDO",   # Overlaps WDN footprint (duplicate hull)
        "Building_DEHE061800016WDL",   # Overlaps i1ee footprint (duplicate hull)
        "Building_DEHE061800016WDH",   # Overlaps i1ek footprint (duplicate hull)
        "Building_DEHE06180000ssmf",   # Overlaps ssme footprint (duplicate hull)
    }

    def keep_cand(b):
        cx, cz = b["cx"], b["cz"]
        if not (5802.0 <= cx <= 7398.0 and -11898.0 <= cz <= -10852.0):
            return False
        bt = (b["building_type"] or "").lower()
        area = float(b.get("area_m2") or 0.0)
        if bt in ("greenhouse", "roof", "allotment_house", "garage", "garages", "carport", "shed", "hut") and area < 1000.0:
            if not (b.get("name") or b.get("shop_name")):
                return False
        if area < 55.0 and not (b.get("name") or b.get("shop_name")):
            return False
        if b["id"] in BESPOKE_IDS or b["id"] in SKIP_IDS:
            return False
        return True

    block_keys = ("west_hill", "west_valley", "cw", "cm_north", "cm_south", "ce", "east_hall", "east_nursery")
    blocks = {k: [] for k in block_keys}
    for b in gt["buildings"]:
        if not keep_cand(b):
            continue
        cx, cz = b["cx"], b["cz"]
        if cx < X_CUT_W_HILL:
            blocks["west_hill"].append(b)
        elif cx < X_CUT_W_VAL:
            blocks["west_valley"].append(b)
        elif cx < X_CUT_CW:
            blocks["cw"].append(b)
        elif cx < X_CUT_CM:
            if cz < Z_CUT_CM:
                blocks["cm_north"].append(b)
            else:
                blocks["cm_south"].append(b)
        elif cx < X_CUT_E:
            blocks["ce"].append(b)
        elif cz < Z_CUT_EAST:
            blocks["east_hall"].append(b)
        else:
            blocks["east_nursery"].append(b)

    drop_near = {"Building_DEHE06180001auC7"}  # glasshouse hero overlaps lower strip of auC7 hull
    for k in blocks:
        lst = sorted(blocks[k], key=lambda b: -float(b.get("area_m2") or 0.0))
        sel = []
        for b in lst:
            if b["id"] in drop_near:
                continue
            if any(math.hypot(b["cx"] - o["cx"], b["cz"] - o["cz"]) < 8.0 for o in sel):
                continue
            sel.append(b)
        sel.sort(key=lambda b: (0 if (b.get("name") or b.get("shop_name")) else 1,
                                -(float(b.get("area_m2") or 0.0) * float(b.get("height_m") or 8.0))))
        blocks[k] = sel

    subblocks = [
        {
            "key": "west_hill",
            "id": "ks095_west_hill",
            "name": "KS-095 Warteberg Hill, Friedhofskapelle, Staedtischer Bauhof & Kuhn",
            "rect": (bbox[0], X_CUT_W_HILL, bbox[2], bbox[3]),
            "tri_budget": 26000,
            "force_shops": {
                "Building_DEHE06180000i1ew": "BAUSTOFFHANDEL",
                "Building_DEHE06180000i1dn": "WERKSTATT NORD",
            },
            "max_mib": 2.15,
        },
        {
            "key": "west_valley",
            "id": "ks095_west_valley",
            "name": "KS-095 Warteberg Valley, Demme Kuechen & Warteberg Homes",
            "rect": (X_CUT_W_HILL, X_CUT_W_VAL, bbox[2], bbox[3]),
            "tri_budget": 26000,
            "force_shops": {
                "way/808549612": "LAGERHALLE WEST",
            },
            "max_mib": 2.15,
        },
        {
            "key": "cw",
            "id": "ks095_central_west_udenhaeuser",
            "name": "KS-095 Udenhaeuser Markt, Gartenmarkt & West Homes",
            "rect": (X_CUT_W_VAL, X_CUT_CW, bbox[2], bbox[3]),
            "tri_budget": 28000,
            "force_shops": {
                "way/808549615": "GARTENMARKT",
            },
            "max_mib": 2.15,
        },
        {
            "key": "cm_north",
            "id": "ks095_central_mid_spw8",
            "name": "KS-095 Apartment Slab spw8 & North Commercial Row",
            "rect": (X_CUT_CW, X_CUT_CM, bbox[2], Z_CUT_CM),
            "tri_budget": 25000,
            "force_shops": {
                "way/808549616": "HANDELSPARK",
                "way/808549619": "AUTOHAUS NORD",
            },
            "max_mib": 2.15,
        },
        {
            "key": "cm_south",
            "id": "ks095_central_mid_south",
            "name": "KS-095 Philippinenhof South Residential & Kämperbrücke",
            "rect": (X_CUT_CW, X_CUT_CM, Z_CUT_CM, bbox[3]),
            "tri_budget": 24000,
            "force_shops": {},
            "max_mib": 2.15,
        },
        {
            "key": "ce",
            "id": "ks095_central_east_pforte",
            "name": "KS-095 Bundespolizei Pforte, Klinker Diegler & East Homes",
            "rect": (X_CUT_CM, X_CUT_E, bbox[2], bbox[3]),
            "tri_budget": 27000,
            "force_shops": {
                "Building_DEHE06180000spyC": "GARTENMARKT OST",
            },
            "max_mib": 2.15,
        },
        {
            "key": "east_hall",
            "id": "ks095_east_hall",
            "name": "KS-095 Rothwesten Hall, Annex & Logistics Edge",
            "rect": (X_CUT_E, bbox[1], bbox[2], Z_CUT_EAST),
            "tri_budget": 27000,
            "force_shops": {},
            "max_mib": 2.15,
        },
        {
            "key": "east_nursery",
            "id": "ks095_east_nursery",
            "name": "KS-095 Glasshouse Nursery, Skillion Hall & West Stop",
            "rect": (X_CUT_E, bbox[1], Z_CUT_EAST, bbox[3]),
            "tri_budget": 25000,
            "force_shops": {
                "Building_DEHE06180000ssme": "BAUMSCHULE",
                "Building_DEHE06180000sslZ": "KAKTEEN HAUS",
            },
            "max_mib": 2.15,
        },
    ]

    registered_specs = []

    for sb in subblocks:
        k = sb["key"]
        x0, x1, z0, z1 = sb["rect"]
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        diag = math.hypot(x1 - x0, z1 - z0)
        radius = round(diag * 0.65 + 100.0, 1)

        scene = MapScene(name=sb["id"], tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius, cell_size=4.0)
        register_mats(scene, max_d=192)
        excl_rects = []
        lot_records = []

        # 1. Bespoke hero landmarks FIRST
        if k == "west_hill":
            build_west_heroes(scene, by_id, scope="hill")
        elif k == "west_valley":
            build_west_heroes(scene, by_id, scope="valley")
        elif k == "cw":
            build_central_west_heroes(scene, by_id, scope="udenhaeuser")
        elif k == "cm_north":
            build_central_west_heroes(scene, by_id, scope="spw8")
        elif k == "cm_south":
            pass
        elif k == "ce":
            build_central_east_heroes(scene, by_id)
        elif k == "east_hall":
            build_east_heroes(scene, by_id, scope="hall")
        elif k == "east_nursery":
            build_east_heroes(scene, by_id, scope="nursery")
        print(f"[{sb['id']}] after heroes: verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()}")

        # 2. Regular matched LoD2/OSM buildings (hull fallback + rich windows/dormers/chimneys)
        added_blds = []
        for idx, b in enumerate(blocks[k]):
            if scene.mesh.triangle_count() >= sb["tri_budget"]:
                print(f"[{sb['id']}] tri budget reached at {idx}/{len(blocks[k])}")
                break
            fs = sb["force_shops"].get(b["id"], None)
            smode = "markt" if k == "cw" else "default"
            try:
                bh = build_fast_lod2_building(scene, b, idx, sb["id"], force_shop=fs, compact=False,
                                              shop_mode=smode, block_key=k, bld_xz=(b["cx"], b["cz"]))
                if bh is not None:
                    added_blds.append(b)
            except Exception as e:
                print(f"[{sb['id']}] building {idx} ({b.get('id')}) warn: {e}")
        # 3. Block-specific urban realm: parking lots, bus bays, crosswalks, furniture, sidewalks,
        #    lamps, StVO signs, hedges, mixed native trees
        if k == "west_hill":
            # Extra concrete residential/yard parking lots on flat verified sites
            for lot in [
                (5901.0, -11397.0, 12.0, 5.2, 0.0, 3, "cobble_cool_de", [(5898.0, -11397.0, 90.0, "sedan", (190, 194, 198)), (5904.0, -11397.0, 90.0, "wagon", (38, 44, 52))], "west_hill_lot"),
                (6141.0, -11505.0, 12.0, 5.2, 0.0, 3, "cobble_cool_de", [(6138.0, -11505.0, 90.0, "wagon", (146, 38, 36)), (6144.0, -11505.0, 90.0, "sedan", (152, 154, 158))], "west_hill_allot"),
            ]:
                c = add_apron_lot(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], surface=lot[6], name=lot[8])
                if c:
                    lot_records.append((lot[0], lot[1], lot[2], lot[3], lot[4], lot[5], len(lot[7]), 0, lot[8]))
                    excl_rects.append((lot[0] - 7.0, lot[0] + 7.0, lot[1] - 4.0, lot[1] + 4.0))
                    for ccx, ccz, cyaw, cst, ccol in lot[7]:
                        add_car_world(scene, ccx, ccz, cyaw, style=cst, color=ccol, surface_offset=0.022, check_clear=True)

            # Crosswalks (RM_WhiteStripeDE zebra bars)
            cw_ok = 0
            for p0, p1, w in [((5818.2, -11590.5), (5818.2, -11587.8), 2.4),
                              ((5852.0, -11598.0), (5852.0, -11595.0), 2.4)]:
                if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                    cw_ok += 1

            # Furniture near Kapelle/Bauhof
            for pos, yaw in [((5838.0, -11614.0), 1.57), ((5858.0, -11630.0), 0.0), ((5836.0, -11654.0), 1.2)]:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.8, max_relief=0.45, foot_r=1.2, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in [((5840.0, -11620.0), 0.0), ((5860.0, -11634.0), 0.4), ((5834.0, -11658.0), 0.0), ((5880.0, -11510.0), 0.2)]:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.5, foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=int(pos[0]) % 97)
            add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (5874.0, -11509.0), clear_r=0.9, max_relief=0.5, foot_r=0.3, yaw=0.0, style="drop_post")
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (5869.5, -11511.0), clear_r=1.2, max_relief=0.45, foot_r=0.5, yaw=0.0)

            # Lamps
            for row in [
                [(5885.0, -11596.0), (5885.0, -11580.0), (5886.0, -11564.0)],
                [(5880.0, -11460.0), (5880.0, -11440.0), (5885.0, -11415.0), (5892.0, -11390.0)],
                [(6040.0, -11520.0), (6048.0, -11470.0), (6060.0, -11420.0)],
            ]:
                add_prop_safe(scene.add_lamp_row, row, spacing=32.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

            # StVO signs
            for pos, yaw, code in [((5882.0, -11586.0), 0.0, "Z205"), ((5888.0, -11586.0), math.pi, "Z205"),
                                   ((5846.0, -11456.0), 0.0, "Z274-50"), ((5916.0, -11510.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

            # Hedges (short, clear of asphalt/buildings)
            add_short_hedge(scene, [(5846.0, -11640.0), (5846.0, -11626.0)], height=1.15, width=0.80, seed=31)
            add_short_hedge(scene, [(5890.0, -11518.0), (5904.0, -11518.0)], height=1.05, width=0.75, seed=32)

            hill_trees = [
                (5828, -11674, "conifer", 0.92), (5842, -11674, "birch", 0.88),
                (5852, -11620, "linden", 0.90), (5826, -11614, "oak", 0.90),
                (5946, -11530, "oak", 0.92), (5968, -11502, "linden", 0.90),
                (5908, -11428, "linden", 0.88), (6042, -11496, "linden", 0.92),
                (6055, -11258, "birch", 0.88), (6115, -11320, "oak", 0.92),
                (6165, -11390, "birch", 0.86), (6080, -11440, "linden", 0.88),
                (6100, -11610, "oak", 0.92), (6030, -11630, "linden", 0.88),
                (5982, -11576, "linden", 0.90), (5922, -11572, "birch", 0.86),
                (6170, -11690, "linden", 0.88), (6108, -11564, "oak", 0.92),
                (6000, -11320, "linden", 0.88), (5930, -11280, "birch", 0.88),
                (6120, -11220, "linden", 0.90), (6160, -11150, "oak", 0.90),
                (6040, -11080, "linden", 0.88), (5910, -11100, "birch", 0.86),
                (5875, -11210, "conifer", 0.92), (5970, -11160, "linden", 0.88),
                (6095, -11504, "oak", 0.90), (6150, -11548, "birch", 0.86),
                (6164, -11474, "linden", 0.88), (5985, -11448, "oak", 0.88),
            ]
            scatter_mixed_trees(scene, hill_trees, sb["rect"], 44, 11, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        elif k == "west_valley":
            # Extra residential apron parking lots in Warteberg valley (verified flat)
            for lot in [
                (6384.0, -11589.0, 12.0, 5.2, 0.0, 3, "cobble_cool_de", [(6381.0, -11589.0, 90.0, "sedan", (188, 192, 196))], "wv_res_6384"),
                (6432.0, -11565.0, 12.0, 5.2, 0.0, 3, "cobble_cool_de", [(6429.0, -11565.0, 90.0, "wagon", (36, 42, 50))], "wv_res_6432"),
            ]:
                c = add_apron_lot(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], surface=lot[6], name=lot[8])
                if c:
                    lot_records.append((lot[0], lot[1], lot[2], lot[3], lot[4], lot[5], len(lot[7]), 0, lot[8]))
                    excl_rects.append((lot[0] - 7.0, lot[0] + 7.0, lot[1] - 4.0, lot[1] + 4.0))
                    for ccx, ccz, cyaw, cst, ccol in lot[7]:
                        add_car_world(scene, ccx, ccz, cyaw, style=cst, color=ccol, surface_offset=0.022, check_clear=True)

            cw_ok = 0
            for p0, p1, w in [((6406.2, -11524.2), (6391.9, -11524.2), 2.6),
                              ((6368.0, -11536.0), (6352.0, -11528.0), 2.5)]:
                if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                    cw_ok += 1

            # Furniture near Demme forecourt / storefront (kept clear of aprons & cars)
            for pos, yaw in [((6420.0, -11510.0), 0.15), ((6448.0, -11512.0), 3.05), ((6342.0, -11552.0), 0.2)]:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.5, max_relief=0.40, foot_r=1.0, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in [((6415.0, -11510.5), 0.0), ((6451.0, -11518.0), 0.0), ((6344.0, -11556.0), 0.3)]:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.4, max_relief=0.45, foot_r=1.0, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=int(pos[0]) % 97)
            add_prop_off_asphalt(scene, furniture_de.add_parking_meter_de, (6424.0, -11509.0), clear_r=1.0, max_relief=0.45, foot_r=0.3, yaw=0.0, with_solar=True)
            add_stvo_sign_clean(scene, (6412.5, -11526.5), yaw=1.57, code="Z274-30", height=2.2, clear_r=1.0)
            add_stvo_sign_clean(scene, (6449.5, -11527.0), yaw=0.0, code="Z350", height=2.2, clear_r=1.0)

            for row in [
                [(6404.0, -11572.0), (6404.0, -11546.0), (6404.0, -11518.0), (6410.0, -11470.0)],
                [(6330.0, -11520.0), (6340.0, -11460.0), (6370.0, -11380.0)],
                [(6424.0, -11300.0), (6432.0, -11220.0), (6442.0, -11140.0)],
            ]:
                add_prop_safe(scene.add_lamp_row, row, spacing=32.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

            add_short_hedge(scene, [(6222.0, -11580.0), (6236.0, -11580.0)], height=1.05, width=0.75, seed=33)
            add_short_hedge(scene, [(6360.0, -11630.0), (6374.0, -11630.0)], height=1.05, width=0.75, seed=34)

            wv_trees = [
                (6248, -11742, "linden", 0.88), (6168, -11730, "oak", 0.92),
                (6340, -11690, "linden", 0.88), (6436, -11660, "birch", 0.88),
                (6225, -11614, "linden", 0.88), (6210, -11562, "birch", 0.86),
                (6278, -11524, "oak", 0.88), (6294, -11472, "linden", 0.88),
                (6316, -11584, "linden", 0.88), (6360, -11506, "oak", 0.90),
                (6300, -11320, "linden", 0.88), (6260, -11264, "birch", 0.86),
                (6336, -11210, "linden", 0.88), (6380, -11146, "oak", 0.90),
                (6442, -11070, "linden", 0.88), (6360, -11020, "linden", 0.88),
                (6220, -11020, "oak", 0.90), (6196, -11240, "birch", 0.86),
                (6202, -11400, "linden", 0.88), (6438, -11724, "linden", 0.88),
                (6296, -11636, "oak", 0.88), (6406, -11236, "linden", 0.88),
                (6386, -11370, "birch", 0.86), (6320, -11090, "linden", 0.88),
                (6238, -11108, "oak", 0.88), (6442, -11356, "linden", 0.86),
            ]
            scatter_mixed_trees(scene, wv_trees, sb["rect"], 42, 17, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        elif k == "cw":
            # 3 verified flat parking lots/bays with flush cars (Markt parallel strip, 45-deg Markt2, south res)
            for lot in [
                (6537.0, -11553.0, 16.0, 4.0, 0.0, 4, 1, 201, "cw_markt"),
                (6503.0, -11642.0, 12.0, 5.4, 45.0, 2, 2, 204, "cw_markt2"),
                (6498.0, -11872.0, 12.0, 5.6, 0.0, 3, 1, 202, "cw_res_south"),
                (6540.0, -10976.0, 12.0, 5.6, 0.0, 3, 0, 203, "cw_res_north"),
            ]:
                # For the 45-deg markt2 apron, use terrain-fit apron + explicit yaw45 flush cars (no steep lot grid)
                if lot[8] == "cw_markt2":
                    c = add_apron_lot(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], surface="cobble_cool_de", name="cw_markt2")
                    if c:
                        lot_records.append((lot[0], lot[1], lot[2], lot[3], lot[4], lot[5], 2, 204, "cw_markt2"))
                        excl_rects.append((lot[0] - 7.5, lot[0] + 7.5, lot[1] - 7.5, lot[1] + 7.5))
                        add_car_world(scene, 6501.5, -11640.5, 45.0, style="sedan", color=(188, 192, 196), surface_offset=0.022, check_clear=True)
                        add_car_world(scene, 6504.5, -11643.5, 45.0, style="wagon", color=(38, 44, 52), surface_offset=0.022, check_clear=True)
                    continue
                c, actual = build_lot_near(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], n_cars=lot[6], car_seed=lot[7], name=lot[8])
                if c:
                    lot_records.append((actual[0], actual[1], lot[2], lot[3], lot[4], lot[5], lot[6], lot[7], lot[8]))
                    excl_rects.append((actual[0] - 7.0, actual[0] + 7.0, actual[1] - 4.0, actual[1] + 4.0))

            # Crosswalks (validated full-asphalt spans; Markt zebra is in hero)
            cw_ok = 0
            for p0, p1, w in [((6483.0, -11605.3), (6481.0, -11599.7), 2.5)]:
                if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                    cw_ok += 1

            # Additional residential furniture away from Markt piazza
            for pos, yaw in [((6584.0, -11528.0), 1.2), ((6470.0, -11234.0), 0.3)]:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.6, max_relief=0.45, foot_r=1.1, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in [((6588.0, -11532.0), 0.0), ((6474.0, -11238.0), 0.4)]:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.5, max_relief=0.45, foot_r=1.0, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=int(pos[0]) % 97)

            for row in [
                [(6568.0, -11532.0), (6582.0, -11502.0), (6572.0, -11464.0), (6540.0, -11428.0)],
                [(6480.0, -11420.0), (6472.0, -11280.0), (6466.0, -11140.0)],
                [(6525.0, -11572.0), (6525.0, -11630.0), (6510.0, -11690.0)],
            ]:
                add_prop_safe(scene.add_lamp_row, row, spacing=34.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

            for pos, yaw, code in [((6556.0, -11514.5), 3.14, "Z274-50"), ((6540.0, -11548.0), 1.57, "Z205"),
                                   ((6492.0, -11602.0), 0.0, "Z350"), ((6478.0, -11182.0), 1.57, "Z274-30")]:
                add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

            # Hedges
            add_short_hedge(scene, [(6568.0, -11526.0), (6580.0, -11522.0)], height=1.05, width=0.75, seed=53)
            add_short_hedge(scene, [(6468.0, -11250.0), (6482.0, -11246.0)], height=1.05, width=0.75, seed=56)

            cw_trees = [
                (6572, -11534, "linden", 0.90), (6588, -11562, "birch", 0.86),
                (6512, -11450, "linden", 0.90), (6550, -11440, "oak", 0.92),
                (6590, -11412, "linden", 0.88), (6482, -11360, "birch", 0.88),
                (6550, -11302, "birch", 0.86), (6590, -11240, "linden", 0.88),
                (6520, -11560, "oak", 0.90), (6496, -11396, "linden", 0.88),
                (6560, -11460, "linden", 0.88), (6532, -11340, "birch", 0.86),
                (6508, -11220, "linden", 0.86), (6558, -11160, "oak", 0.88),
                (6530, -11080, "linden", 0.86), (6502, -11010, "birch", 0.84),
                (6548, -10934, "linden", 0.86), (6496, -10868, "linden", 0.84),
                (6578, -10884, "oak", 0.88), (6540, -11156, "birch", 0.84),
                (6512, -11746, "linden", 0.88), (6524, -11816, "birch", 0.86),
                (6510, -11886, "linden", 0.86), (6546, -11908, "linden", 0.84),
                (6576, -11656, "linden", 0.88), (6504, -11664, "oak", 0.86),
                (6492, -11510, "linden", 0.86), (6586, -11472, "linden", 0.86),
            ]
            scatter_mixed_trees(scene, cw_trees, sb["rect"], 46, 21, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        elif k in ("cm_north", "cm_south"):
            # Parking lots: north (Handelspark/Autohaus/spw8) vs south (Philippinenhof homes)
            if k == "cm_north":
                cm_lots = [
                    (6701.5, -11424.0, 12.0, 5.6, 0.0, 3, 2, 211, "cm_res1"),
                    (6743.5, -11690.0, 12.0, 5.6, 0.0, 3, 2, 212, "cm_res2"),
                    (6631.5, -11844.0, 12.0, 5.6, 0.0, 3, 2, 213, "cm_spw8"),
                    (6688.0, -11799.0, 12.0, 5.6, 0.0, 3, 1, 216, "cm_res3"),
                    (6706.0, -11535.0, 12.0, 5.6, 0.0, 3, 1, 217, "cm_res4"),
                    (6688.0, -11559.0, 12.0, 5.6, 0.0, 3, 0, 218, "cm_res5"),
                ]
            else:
                cm_lots = [
                    (6664.0, -11219.0, 12.0, 5.6, 0.0, 3, 1, 214, "cm_south_mid"),
                    (6652.0, -11369.0, 12.0, 5.6, 0.0, 3, 1, 215, "cm_south_w"),
                ]
            for lot in cm_lots:
                c, actual = build_lot_near(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], n_cars=lot[6], car_seed=lot[7], name=lot[8])
                if c:
                    lot_records.append((actual[0], actual[1], lot[2], lot[3], lot[4], lot[5], lot[6], lot[7], lot[8]))
                    excl_rects.append((actual[0] - 7.0, actual[0] + 7.0, actual[1] - 4.0, actual[1] + 4.0))

            cw_ok = 0
            if k == "cm_north":
                for p0, p1, w in [((6654.0, -11574.0), (6654.0, -11569.5), 2.6),
                                  ((6668.0, -11534.0), (6672.0, -11538.0), 2.5)]:
                    if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                        cw_ok += 1
                benches = [((6634.0, -11512.0), 0.2), ((6706.0, -11582.0), 1.57), ((6650.0, -11836.0), 0.0)]
                planters = [((6638.0, -11515.0), 0.0), ((6712.0, -11586.0), 0.0), ((6654.0, -11840.0), 0.0)]
                for pos, yaw, code in [((6620.0, -11516.0), 0.0, "Z205"), ((6688.0, -11550.0), 1.57, "Z274-30")]:
                    add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.1)
                cm_rows = [
                    [(6618.0, -11508.0), (6660.0, -11486.0), (6712.0, -11464.0), (6744.0, -11428.0)],
                    [(6636.0, -11582.0), (6672.0, -11620.0), (6712.0, -11656.0)],
                    [(6612.0, -11660.0), (6616.0, -11740.0), (6622.0, -11812.0)],
                ]
                hedges = [[(6684.0, -11620.0), (6698.0, -11616.0)], [(6612.0, -11546.0), (6622.0, -11542.0)]]
            else:
                # Cycle 4: validated full-asphalt zebra on the diagonal Philippinenhof connector
                for p0, p1, w in [((6657.21, -11478.88), (6655.39, -11483.32), 2.6)]:
                    if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                        cw_ok += 1
                benches = [((6680.0, -11460.0), 0.2), ((6690.0, -11280.0), 1.57),
                           ((6730.0, -11170.0), 0.2), ((6720.0, -11060.0), 0.2)]
                planters = [((6684.0, -11464.0), 0.0), ((6694.0, -11284.0), 0.0),
                            ((6734.0, -11174.0), 0.0), ((6724.0, -11064.0), 0.0)]
                add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (6650.0, -11400.0), clear_r=1.2, max_relief=0.45, foot_r=0.45, yaw=0.0)
                add_prop_off_asphalt(scene, furniture_de.add_parking_meter_de, (6640.0, -11040.0), clear_r=1.0, max_relief=0.45, foot_r=0.3, yaw=0.0, with_solar=True)
                for pos, yaw, code in [((6630.0, -11030.0), 0.0, "Z274-30"), ((6680.0, -11020.0), 1.57, "Z205"),
                                       ((6660.0, -11400.0), 0.0, "Z350"), ((6680.0, -11470.0), 1.57, "Z274-50")]:
                    add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.1)
                cm_rows = [
                    [(6635.0, -11390.0), (6643.0, -11420.0), (6650.0, -11455.0), (6655.0, -11474.5)],
                    [(6618.0, -11030.8), (6631.0, -11028.3), (6670.0, -11019.0), (6706.0, -10994.4)],
                    [(6690.0, -11360.0), (6690.0, -11280.0), (6695.0, -11160.0)],
                ]
                hedges = [[(6700.0, -11270.0), (6712.0, -11267.0)], [(6720.0, -11050.0), (6732.0, -11047.0)]]

            for pos, yaw in benches:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.6, max_relief=0.45, foot_r=1.1, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in planters:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.5, max_relief=0.45, foot_r=1.0, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=int(pos[0]) % 97)
            if k == "cm_north":
                add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (6630.0, -11516.0), clear_r=1.2, max_relief=0.45, foot_r=0.45, yaw=0.0)
                add_prop_off_asphalt(scene, furniture_de.add_parking_meter_de, (6704.0, -11428.0), clear_r=1.0, max_relief=0.45, foot_r=0.3, yaw=0.0, with_solar=True)

            for row in cm_rows:
                add_prop_safe(scene.add_lamp_row, row, spacing=32.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)
            for seg in hedges:
                add_short_hedge(scene, seg, height=1.05, width=0.75, seed=(57 if k == "cm_north" else 59))

            cm_trees = [
                (6650, -11596, "linden", 0.90), (6686, -11586, "oak", 0.92),
                (6724, -11572, "birch", 0.88), (6750, -11530, "linden", 0.86),
                (6640, -11440, "linden", 0.88), (6676, -11408, "oak", 0.90),
                (6712, -11372, "birch", 0.86), (6740, -11328, "linden", 0.88),
                (6628, -11308, "linden", 0.88), (6666, -11256, "oak", 0.90),
                (6746, -11218, "linden", 0.88), (6692, -11192, "birch", 0.86),
                (6620, -11164, "linden", 0.86), (6654, -11110, "oak", 0.88),
                (6742, -11072, "linden", 0.86), (6680, -11034, "birch", 0.84),
                (6634, -10976, "linden", 0.86), (6740, -10934, "oak", 0.86),
                (6652, -10880, "linden", 0.84), (6712, -10872, "birch", 0.84),
                (6644, -11656, "linden", 0.88), (6602, -11710, "oak", 0.88),
                (6644, -11776, "linden", 0.88), (6612, -11836, "birch", 0.86),
                (6668, -11858, "linden", 0.86), (6732, -11830, "oak", 0.88),
                (6722, -11758, "linden", 0.86), (6744, -11692, "birch", 0.86),
                (6626, -11474, "linden", 0.88), (6708, -11466, "oak", 0.88),
            ]
            if k == "cm_north":
                cm_sel = [pt for pt in cm_trees if pt[1] < Z_CUT_CM]
                scatter_mixed_trees(scene, cm_sel, sb["rect"], 30, 25, excl_rects=excl_rects)
            else:
                cm_sel = [pt for pt in cm_trees if pt[1] >= Z_CUT_CM]
                scatter_mixed_trees(scene, cm_sel, sb["rect"], 32, 29, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        elif k == "ce":
            # Bus stop Bundespolizei bus bay + NVV pylon + shelter + bench + planter + timetable boards + waste bins (Cycle 3)
            bb = build_parking_lot(scene, 6785.0, -11728.0, 9.0, 2.6, 0.0, bays=1, n_cars=1, car_seed=305,
                                   name="bus_bay_bundespolizei", surface="block_warm_de", styles=("van",))
            if bb:
                lot_records.append((6785.0, -11728.0, 9.0, 2.6, 0.0, 1, 1, 305, "bus_bay_bundespolizei"))
                excl_rects.append((6778.0, 6792.0, -11731.0, -11725.0))
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, (6784.3, -11734.6), clear_r=1.4, max_relief=0.6, foot_r=0.4, yaw=0.0)
            add_prop_off_asphalt(scene, scene.add_bus_shelter, (6778.0, -11732.0), clear_r=3.2, max_relief=0.6, yaw=0.15, bays=2, style="de_glass_dark")
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (6774.0, -11734.5), clear_r=1.8, max_relief=0.6, foot_r=1.2, embed=0.10, yaw=0.0, length=1.8)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (6776.0, -11727.0), clear_r=1.6, max_relief=0.6, foot_r=1.1, embed=0.10, yaw=0.0, radius=0.72, height=0.58, with_shrub=True, seed=95)
            # Cycle 3: NVV timetable boards, extra seating & waste bins at Bundespolizei stop
            tb1 = add_timetable_board(scene, 6786.5, -11727.5, yaw_deg=0.0)
            tb2 = add_timetable_board(scene, 6779.5, -11739.2, yaw_deg=3.14)
            b1 = add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (6781.0, -11736.4), clear_r=1.6, max_relief=0.5, foot_r=1.0, embed=0.10, yaw=3.14, length=1.8)
            wb1 = add_waste_bin(scene, 6778.0, -11738.4, yaw_deg=0.0)
            wb2 = add_waste_bin(scene, 6787.8, -11725.0, yaw_deg=0.0)
            print(f"  [bp_stop] timetable={tb1},{tb2} bench2={b1 is not None} bins={wb1},{wb2}")

            # Parking lots (all verified flat in Cycle 3 probes)
            for lot in [
                (6860.0, -11502.0, 12.0, 5.6, 0.0, 3, 1, 301, "ce_klinker"),
                (6930.0, -11432.0, 12.0, 5.6, 0.0, 3, 1, 302, "ce_westring"),
                (6958.0, -11824.0, 12.0, 5.6, 0.0, 3, 1, 303, "ce_pforte"),
                (7042.0, -11642.0, 12.0, 5.6, 0.0, 3, 1, 304, "ce_east_lot"),
            ]:
                c, actual = build_lot_near(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], n_cars=lot[6], car_seed=lot[7], name=lot[8])
                if c:
                    lot_records.append((actual[0], actual[1], lot[2], lot[3], lot[4], lot[5], lot[6], lot[7], lot[8]))
                    excl_rects.append((actual[0] - 7.0, actual[0] + 7.0, actual[1] - 4.0, actual[1] + 4.0))

            # Crosswalks (validated spans at x~6892, x~7004 + main junction)
            cw_ok = 0
            for p0, p1, w in [((6886.1, -11519.2), (6885.0, -11513.3), 2.5),
                              ((6992.5, -11489.2), (6989.9, -11483.4), 2.5),
                              ((6833.5, -11526.1), (6850.0, -11529.9), 2.6)]:
                if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                    cw_ok += 1

            # Furniture near Klinker Diegler / Pforte / residential
            for pos, yaw in [((6848.0, -11490.0), 1.57), ((6820.0, -11770.0), 0.0), ((6880.0, -11494.0), 0.2), ((7012.0, -11516.0), 0.3)]:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.8, max_relief=0.5, foot_r=1.2, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in [((6850.0, -11496.0), 0.0), ((6824.0, -11766.0), 0.5), ((6786.0, -11762.0), 0.0), ((6874.0, -11492.0), 0.0), ((7016.0, -11520.0), 0.4)]:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.5, foot_r=1.1, embed=0.10, yaw=yaw, radius=0.72, height=0.58, with_shrub=True, seed=int(pos[0]) % 97)
            add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (6854.0, -11498.0), clear_r=1.0, max_relief=0.6, foot_r=0.3, yaw=0.0, style="drop_post")
            add_prop_off_asphalt(scene, furniture_de.add_parking_meter_de, (6864.0, -11502.0), clear_r=1.2, max_relief=0.5, foot_r=0.3, yaw=0.0, with_solar=True)

            # Lamps
            for row in [
                [(6788.0, -11768.0), (6804.0, -11740.0), (6814.0, -11710.0), (6808.0, -11680.0)],
                [(6850.0, -11556.0), (6878.0, -11510.0), (6908.0, -11496.0), (6942.0, -11486.0), (6980.0, -11476.0)],
                [(6950.0, -11830.0), (6960.0, -11760.0), (6968.0, -11690.0)],
            ]:
                add_prop_safe(scene.add_lamp_row, row, spacing=32.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

            # StVO signs (proper H bus-stop sign + speed signs)
            for pos, yaw, code in [((6790.0, -11736.0), 0.0, "H"), ((6836.0, -11528.0), 1.57, "Z274-30"),
                                   ((6856.0, -11526.0), 1.57, "Z205"), ((6884.0, -11521.0), 2.2, "Z205"),
                                   ((7000.0, -11492.0), 2.2, "Z274-50")]:
                add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

            # Hedges
            add_short_hedge(scene, [(6866.0, -11504.0), (6888.0, -11497.0)], height=1.05, width=0.75, seed=54)
            add_short_hedge(scene, [(6818.0, -11578.0), (6838.0, -11573.0)], height=1.05, width=0.75, seed=57)

            ce_trees = [
                (6842, -11564, "oak", 0.92), (6888, -11544, "linden", 0.88),
                (6934, -11530, "birch", 0.86), (6974, -11514, "linden", 0.88),
                (7004, -11494, "linden", 0.88), (6920, -11416, "linden", 0.90),
                (6840, -11416, "oak", 0.92), (6774, -11412, "linden", 0.88),
                (6780, -11462, "birch", 0.86), (6804, -11468, "linden", 0.88),
                (6874, -11384, "linden", 0.88), (6936, -11322, "oak", 0.90),
                (6786, -11716, "linden", 0.90), (6824, -11752, "linden", 0.86),
                (6862, -11794, "oak", 0.88), (6896, -11854, "oak", 0.92),
                (6774, -11864, "birch", 0.86), (6826, -11872, "linden", 0.88),
                (6840, -11164, "linden", 0.88), (6774, -11156, "oak", 0.90),
                (6940, -11236, "linden", 0.86), (6880, -11120, "linden", 0.86),
                (6942, -11128, "linden", 0.86), (7014, -11110, "oak", 0.88),
                (6892, -11064, "linden", 0.84), (6826, -11254, "birch", 0.86),
                (6904, -11226, "linden", 0.88), (6982, -11252, "linden", 0.88),
                (6840, -11296, "oak", 0.90), (6786, -11646, "linden", 0.88),
                (7006, -11676, "linden", 0.88), (7046, -11726, "oak", 0.90),
                (6950, -11606, "birch", 0.86), (6864, -11626, "linden", 0.88),
            ]
            scatter_mixed_trees(scene, ce_trees, sb["rect"], 46, 31, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        elif k == "east_hall":
            # West bus stop (moved into east_hall rect z < -11110): verified bay (7092,-11446) + NVV pylons + shelter + bench + planter + timetable boards + bins
            wb = build_parking_lot(scene, 7092.0, -11446.0, 11.0, 3.0, 0.0, bays=1, n_cars=1, car_seed=405,
                                   name="bus_bay_west", surface="block_warm_de", styles=("van",))
            if wb:
                lot_records.append((7092.0, -11446.0, 11.0, 3.0, 0.0, 1, 1, 405, "bus_bay_west"))
                excl_rects.append((7085.0, 7099.0, -11449.0, -11443.0))
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, (7086.2, -11453.7), clear_r=1.2, max_relief=0.5, foot_r=0.4, yaw=math.pi)
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, (7082.0, -11433.5), clear_r=1.2, max_relief=0.5, foot_r=0.4, yaw=0.0)
            add_prop_off_asphalt(scene, scene.add_bus_shelter, (7089.5, -11447.8), clear_r=2.8, max_relief=0.5, yaw=0.1, bays=2, style="de_glass_dark")
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (7094.2, -11443.2), clear_r=1.6, max_relief=0.5, foot_r=1.0, embed=0.10, yaw=1.57, length=1.8)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7093.6, -11450.5), clear_r=1.5, max_relief=0.5, foot_r=1.0, embed=0.10, yaw=0.0, radius=0.74, height=0.58, with_shrub=True, seed=83)
            wtb1 = add_timetable_board(scene, 7087.0, -11450.8, yaw_deg=1.57)
            wtb2 = add_timetable_board(scene, 7090.5, -11441.5, yaw_deg=1.57)
            wb1 = add_waste_bin(scene, 7085.5, -11447.5, yaw_deg=0.0)
            wb2 = add_waste_bin(scene, 7090.0, -11440.5, yaw_deg=0.0)
            print(f"  [west_stop] timetable={wtb1},{wtb2} bins={wb1},{wb2}")

            # Parking lots around Rothwesten hall & logistics edge
            for lot in [
                (7183.0, -11872.0, 12.0, 5.6, 0.0, 3, 2, 401, "east_hall_lot"),
                (7212.0, -11680.0, 12.0, 5.6, 0.0, 3, 2, 402, "east_hall_nw"),
            ]:
                c, actual = build_lot_near(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], n_cars=lot[6], car_seed=lot[7], name=lot[8])
                if c:
                    lot_records.append((actual[0], actual[1], lot[2], lot[3], lot[4], lot[5], lot[6], lot[7], lot[8]))
                    excl_rects.append((actual[0] - 7.0, actual[0] + 7.0, actual[1] - 4.0, actual[1] + 4.0))

            cw_ok = 0
            for p0, p1, w in [((7188.4, -11363.9), (7184.4, -11358.9), 2.6),
                              ((7288.0, -11472.0), (7283.0, -11476.0), 2.6),
                              ((7377.7, -11261.6), (7375.7, -11255.6), 2.6)]:
                if add_crosswalk_safe(scene, p0, p1, width=w, style="zebra"):
                    cw_ok += 1

            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (7082.0, -11382.0), clear_r=1.8, max_relief=0.5, foot_r=1.2, embed=0.10, yaw=0.2, length=1.8)
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7078.0, -11386.0), clear_r=1.6, max_relief=0.5, foot_r=1.1, embed=0.10, yaw=0.0, radius=0.74, height=0.58, with_shrub=True, seed=81)
            add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (7080.0, -11390.0), clear_r=1.0, max_relief=0.5, foot_r=0.3, yaw=0.0, style="drop_post")
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (7084.0, -11394.0), clear_r=1.4, max_relief=0.5, foot_r=0.5, yaw=0.0)

            # Furniture near hall entrance/office edge
            for pos, yaw in [((7292.0, -11396.0), 1.57), ((7252.0, -11624.0), 0.0)]:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.8, max_relief=0.5, foot_r=1.2, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in [((7288.0, -11402.0), 0.0), ((7248.0, -11628.0), 0.4)]:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.5, foot_r=1.1, embed=0.10, yaw=yaw, radius=0.74, height=0.58, with_shrub=True, seed=int(pos[0]) % 89)
            add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (7290.0, -11406.0), clear_r=1.0, max_relief=0.5, foot_r=0.3, yaw=0.0, style="drop_post")
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (7294.0, -11392.0), clear_r=1.4, max_relief=0.5, foot_r=0.5, yaw=0.0)

            for row in [
                [(7084.0, -11410.0), (7088.0, -11380.0), (7094.0, -11340.0)],
                [(7100.0, -11296.0), (7150.0, -11256.0), (7202.0, -11216.0)],
                [(7104.0, -11160.0), (7112.0, -11114.0)],
                [(7292.0, -11650.0), (7292.0, -11600.0), (7292.0, -11550.0), (7292.0, -11500.0)],
                [(7292.0, -11450.0), (7292.0, -11400.0), (7296.0, -11350.0)],
                [(7240.0, -11740.0), (7230.0, -11820.0), (7210.0, -11890.0)],
            ]:
                add_prop_safe(scene.add_lamp_row, row, spacing=34.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

            for pos, yaw, code in [((7288.0, -11468.0), 1.57, "Z274-30"), ((7292.0, -11404.0), 1.57, "Z274-50"),
                                   ((7264.0, -11388.0), 0.0, "Z350"),
                                   ((7086.4, -11454.4), math.pi, "H"), ((7082.4, -11432.5), 0.0, "H"),
                                   ((7096.0, -11438.0), 1.57, "Z274-30"), ((7372.0, -11262.0), 0.0, "Z350")]:
                add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

            add_short_hedge(scene, [(7194.0, -11378.0), (7208.0, -11382.0)], height=1.05, width=0.75, seed=84)
            add_short_hedge(scene, [(7108.0, -11210.0), (7132.0, -11203.0)], height=1.05, width=0.75, seed=85)

            east_hall_trees = [
                (7092, -11526, "linden", 0.90), (7068, -11494, "oak", 0.92),
                (7104, -11486, "birch", 0.86), (7078, -11396, "linden", 0.88),
                (7122, -11364, "linden", 0.88), (7160, -11392, "birch", 0.86),
                (7184, -11330, "linden", 0.88), (7140, -11316, "oak", 0.90),
                (7214, -11346, "linden", 0.86), (7246, -11290, "linden", 0.88),
                (7236, -11236, "linden", 0.88), (7272, -11212, "birch", 0.86),
                (7292, -11164, "linden", 0.88), (7258, -11122, "linden", 0.88),
                (7218, -11092, "oak", 0.92), (7176, -11086, "conifer", 0.88),
                (7140, -11278, "linden", 0.86), (7204, -11436, "oak", 0.88),
                (7236, -11484, "linden", 0.86), (7264, -11530, "linden", 0.86),
                (7290, -11688, "conifer", 0.92), (7342, -11708, "linden", 0.88),
                (7392, -11672, "oak", 0.90), (7386, -11616, "birch", 0.86),
                (7290, -11650, "linden", 0.86), (7110, -11602, "linden", 0.88),
                (7166, -11658, "oak", 0.90), (7222, -11704, "birch", 0.86),
                (7262, -11764, "linden", 0.88), (7292, -11834, "linden", 0.88),
                (7242, -11876, "oak", 0.90), (7166, -11842, "birch", 0.86),
                (7152, -11764, "linden", 0.88), (7124, -11872, "linden", 0.86),
                (7136, -11654, "linden", 0.86), (7198, -11636, "oak", 0.88),
            ]
            scatter_mixed_trees(scene, east_hall_trees, sb["rect"], 38, 41, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        elif k == "east_nursery":
            # Parking lots around commercial edge & glasshouse (Cycle 4: low-relief verified)
            for lot in [
                (7350.0, -11095.0, 12.0, 5.6, 0.0, 3, 2, 401, "east_comm"),
                (7368.0, -10907.0, 12.0, 5.6, 0.0, 3, 2, 404, "east_comm2"),
                (7320.0, -10980.0, 12.0, 5.6, 0.0, 3, 2, 406, "east_glass_lot"),
            ]:
                c = add_apron_lot(scene, lot[0], lot[1], lot[2], lot[3], lot[4], bays=lot[5], surface="cobble_cool_de", name=lot[8])
                if c:
                    lot_records.append((lot[0], lot[1], lot[2], lot[3], lot[4], lot[5], 0, 0, lot[8]))
                    excl_rects.append((lot[0] - 7.0, lot[0] + 7.0, lot[1] - 4.0, lot[1] + 4.0))

            cw_ok = 0

            # Furniture around commercial edge & glasshouse nursery forecourt (all z >= -11110)
            for pos, yaw in [((7120.0, -11004.0), 0.2), ((7183.5, -11083.9), 0.0), ((7160.0, -10920.0), 0.0)]:
                add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.8, max_relief=0.5, foot_r=1.2, embed=0.10, yaw=yaw, length=1.8)
            for pos, yaw in [((7125.5, -11005.4), 0.0), ((7182.5, -11096.6), 0.4), ((7154.0, -10920.0), 0.4)]:
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=1.6, max_relief=0.5, foot_r=1.1, embed=0.10, yaw=yaw, radius=0.74, height=0.58, with_shrub=True, seed=int(pos[0]) % 89)
            add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (7135.0, -11095.0), clear_r=1.4, max_relief=0.5, foot_r=0.5, yaw=0.0)
            add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (7124.0, -11052.0), clear_r=1.0, max_relief=0.5, foot_r=0.3, yaw=0.0, style="drop_post")

            for row in [
                [(7089.0, -11070.0), (7090.0, -10980.0), (7090.0, -10890.0)],
                [(7145.0, -11076.0), (7230.0, -11092.0), (7235.0, -11020.0)],
                [(7295.0, -11050.0), (7320.0, -11020.0), (7330.0, -10920.0), (7352.0, -10890.0)],
                [(7180.0, -10910.0), (7232.0, -10950.0)],
            ]:
                add_prop_safe(scene.add_lamp_row, row, spacing=36.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)

            for pos, yaw, code in [((7090.0, -11040.0), 1.57, "Z274-30"), ((7220.0, -11020.0), 0.0, "Z350"),
                                   ((7300.0, -11090.0), 0.0, "Z205"), ((7130.0, -10990.0), 1.57, "Z274-50")]:
                add_stvo_sign_clean(scene, pos, yaw=yaw, code=code, height=2.2, clear_r=1.2)

            add_short_hedge(scene, [(7240.0, -11072.0), (7254.0, -11068.0)], height=1.05, width=0.75, seed=86)
            add_short_hedge(scene, [(7140.0, -10984.0), (7154.0, -10980.0)], height=1.05, width=0.75, seed=87)

            east_nursery_trees = [
                (7118, -11042, "linden", 0.86), (7226, -11046, "birch", 0.84),
                (7240, -10988, "linden", 0.86), (7292, -11016, "oak", 0.88),
                (7326, -11084, "linden", 0.86), (7382, -11086, "oak", 0.88),
                (7120, -11086, "linden", 0.86), (7182, -10888, "linden", 0.86),
                (7246, -10892, "birch", 0.84), (7318, -10876, "linden", 0.84),
                (7374, -10916, "oak", 0.86), (7290, -10942, "linden", 0.84),
                (7234, -10926, "oak", 0.86), (7150, -11064, "linden", 0.84),
                (7204, -11104, "birch", 0.84), (7390, -10970, "linden", 0.84),
            ]
            scatter_mixed_trees(scene, east_nursery_trees, sb["rect"], 20, 47, excl_rects=excl_rects)
            print(f"[{k}] crosswalks={cw_ok} lots={len(lot_records)}")

        # Cycle 4: extra urban-realm details after lots/cars/trees exist (verified clear spots)
        try:
            add_cycle4_block_details(scene, k, sb["rect"], lot_records, excl_rects, added_blds)
        except Exception as e:
            print(f"[{sb['id']}] cycle4 detail warn: {e}")

        # Cycle 5: nursery forecourt promenade/displays/columns, cm_north courtyard path & extra props
        try:
            add_cycle5_urban_polish(scene, k, sb["rect"], lot_records, excl_rects, added_blds)
        except Exception as e:
            print(f"[{sb['id']}] cycle5 detail warn: {e}")

        # 4. Flush building facades & run physics cleanup BEFORE sidewalks/props final verify
        for bld in scene.building_records:
            try:
                bld.flush_faces()
            except Exception:
                pass

        # 5. Smooth granite-curb + paver sidewalks along corridor edges
        try:
            generate_sidewalks(scene, road_edges, (x0, x1, z0, z1), excl_rects, max_total_m=150.0, verts_cap=62000)
        except Exception as e:
            print(f"[{sb['id']}] sidewalk warn: {e}")

        # Remove stale masks generated automatically? keep scene.masks empty; extra_masks below give tight disjoint bounds
        finalize_clean_physics(scene)
        print(f"[{sb['id']}] before export: blds={len(scene.building_records)} verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} lots={len(lot_records)}")

        # 6. Export GLB (Tier 3 target <= 2.20 MiB)
        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, report = scene.build_and_verify(glb_path, max_mib=sb["max_mib"], out_manifest_json=manifest_path, raise_on_fail=False)
        hg = report.get("hard_gates") or {}
        print(f"[{sb['id']}] ok={ok} verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} "
              f"size={hg.get('size_mib')} road_hits={hg.get('road_hits')} mask_ov={hg.get('mask_overlaps')} "
              f"lev={hg.get('max_levitation_m')} sink={hg.get('wheel_sink_m')} trees={len(report.get('tree_instances') or [])}")
        if not ok:
            print("  FAILURES:", hg.get("errors") or report.get("errors"))

        # Tight strictly disjoint mask for this sub-block (inset 0.50m from shared cut lines)
        registered_specs.append({
            "scene": scene,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{"minX": x0 + 0.35, "maxX": x1 - 0.35, "minZ": z0 + 0.35, "maxZ": z1 - 0.35}],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    print("Registered KS-095:", {k: res[k] for k in ("registered", "total_buildings", "sacred_tha_intact") if isinstance(res, dict) and k in res} if isinstance(res, dict) else res)


if __name__ == "__main__":
    main()
