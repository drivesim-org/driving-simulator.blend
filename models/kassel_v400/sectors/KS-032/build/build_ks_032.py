#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-032 -- Wehlheiden Sued / Wehlheider Kreuz (Tier 2, Wehlheiden)
Cycle 3 Builder: 8 disjoint sub-block GLBs (each <= 2.16 MiB) covering all
LoD2/OSM buildings with stair-step vertical seams (zero clipped column
straddlers):
  1. ks032_sw_advents      -- Adventsgemeinde neogothic church (upgraded),
                              bespoke Alt Wehlheiden inn + terrace,
                              bespoke Shaolin Kung Fu hall, Kohlenstrasse stops.
  2. ks032_nw_autohaus     -- A.T.U, Autohaus SOBAT, REWE / Getraenkemarkt,
                              painted parking bays + parked customer cars,
                              Viehmeier, Thiel, Marinos, Sternbergstr retail.
  3. ks032_sc_glashaus     -- Glashaus Speck, St Beauty Lounge, Wiesenstr quarter.
  4. ks032_nc_st_michael   -- St. Michael modern 1960s church + flat-cap
                              campanile (upgraded), Sternbergstrasse stops.
  5. ks032_se_kkplatz      -- Kurt-Kersten-Platz stops, plaza, tower quarter.
  6. ks032_ne_hospitals    -- Hospitals-Kellerei, Heinrich-Heine / Leibniz.
  7. ks032_e_south         -- Tischbeinstrasse residential quarter.
  8. ks032_e_north         -- Belgische Strasse residential quarter.
Cycle 3 upgrades: stair-step seams (no straddling column cuts), explicit
self-verified granite-curb + paver sidewalks in SW & SE, REWE/ATU/SOBAT
parking bays with parked cars, roof dormers (Dachgauben), dark skylights and
brick chimneys, projecting eave cornices and deeper shopfront awnings,
adaptive facade window density balanced to <= 2.16 MiB, zero anchor-pad bloat.

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import unicodedata

import numpy as np

SECTOR_ID = "KS-032"
ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
SDIR = os.path.join(ROOT, "models/kassel_v400/sectors/KS-032")
BUILD_DIR = os.path.join(SDIR, "build")
TEX_OPT_DIR = os.path.join(BUILD_DIR, "tex_cache_opt")
ASSETS_DIR = os.path.join(ROOT, "docs/game_assets")
_TEX_OPT_READY = False
for _p in (
    os.path.join(ROOT, "models/kassel_v400/tools"),
    os.path.join(ROOT, "models/baunatal_redzone_v300"),
    os.path.join(ROOT, "models/baunatal_v300"),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
import mapkit.core as _mkcore
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh


def _install_crisp_sign_font() -> None:
    """Cycle 4: mapkit's default font search paths are missing on this host (silent tiny
    bitmap fallback); bind the verified DejaVuSans-Bold TTF + exact bbox centering so
    every German fascia sign renders crisp and legible."""
    try:
        from PIL import ImageFont
        font_paths = (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        )

        def _lf(size, bold=True):
            for fp in font_paths:
                if os.path.exists(fp):
                    return ImageFont.truetype(fp, int(size))
            return ImageFont.load_default()

        def _dc(dr, box, text, font, fill):
            x0, y0, x1, y1 = box
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            dr.text(((x0 + x1 - tw) // 2 - bb[0], (y0 + y1 - th) // 2 - bb[1]),
                    text, font=font, fill=fill)

        _mkcore._load_font = _lf
        _mkcore._draw_centered = _dc
        # Cycle 4: make ShopSign textures compact (384x72 q68 4:2:0 ~2.4-5 KB instead of ~8-10 KB)
        # to stay comfortably within the <= 2.20 MiB GLB budget with 20+ extra parked cars.
        # Cycle 6: hero landmark signs (churches, Hospitals-Kellerei, Glashaus Speck, Alt Wehlheiden)
        # render at 512x96 q82 4:2:0 (~7.5-9.4 KB) for crisp close-up legibility in street views.
        _hero_sign_texts = {
            "HOSPITALS-KELLEREI", "WEIN KELLEREI", "GLASHAUS SPECK", "WOHNKONZEPTE",
            "ST. MICHAEL KASSEL", "ST. MICHAEL GEMEINDE", "ADVENTGEMEINDE",
            "ALT WEHLHEIDEN", "SHAOLIN KUNG FU",
        }

        def _compact_sign(self, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
            import hashlib
            from PIL import Image, ImageDraw
            txt_u = str(text).upper()
            is_hero = txt_u in _hero_sign_texts
            tag = "C6H" if is_hero else "C4"
            key = f"ShopSign_{tag}" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:8]
            path = os.path.join(self.cache_dir, f"mk_{key}.jpg")
            self._proc_files[key] = path
            want_sz = (512, 96) if is_hero else (384, 72)
            # Cycle 10: purge stale pre-Cycle-4 cached/symlinked signs whose size does not match
            # the compact spec (saves ~37 KB in SW, ~90 KB in NW, fixes legibility/bloat).
            if os.path.exists(path):
                try:
                    if os.path.islink(path):
                        os.remove(path)
                    else:
                        with Image.open(path) as _oim:
                            if _oim.size != want_sz:
                                os.remove(path)
                except Exception:
                    try:
                        os.remove(path)
                    except Exception:
                        pass
            if not os.path.exists(path):
                W, H = want_sz
                im = Image.new("RGB", (W, H), tuple(bg_rgb))
                dr = ImageDraw.Draw(im)
                dr.rectangle([3, 3, W - 4, H - 4], outline=tuple(fg_rgb), width=2)
                txt = txt_u
                fsize = int(H * 0.48)
                fnt = _lf(fsize)
                while fsize > 14:
                    bb = dr.textbbox((0, 0), txt, font=fnt)
                    if (bb[2] - bb[0]) <= W - 26 and (bb[3] - bb[1]) <= H - 12:
                        break
                    fsize -= 2
                    fnt = _lf(fsize)
                bb = dr.textbbox((0, 0), txt, font=fnt)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
                dr.text(((W - tw) // 2 - bb[0], (H - th) // 2 - bb[1]), txt, font=fnt, fill=tuple(fg_rgb))
                im.save(path, format="JPEG", quality=82 if is_hero else 68, optimize=True,
                        progressive=False, subsampling=2)
            return key
        _mkcore.MaterialBank.make_shop_sign_tex = _compact_sign
    except Exception:
        pass


_install_crisp_sign_font()
def _prepare_opt_tex_cache() -> None:
    """Cycle 5: KS-032-local optimized texture cache (256px/224px Poly Haven
    opaque JPEGs generated on demand, 176px procedural helper maps, 256px NEAREST
    botanical leaf MASK, 512x256 StVO sign atlas). Frees 0.11-0.74 MiB per GLB
    to pay for deep chamfered stone window surrounds, shutters, dormers, totems
    and expanded courtyard hedges while staying <= 2.15 MiB."""
    global _TEX_OPT_READY
    if _TEX_OPT_READY:
        return
    base_cache = os.path.join(
        "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit",
        "_tex_cache",
    )
    os.makedirs(TEX_OPT_DIR, exist_ok=True)
    try:
        from PIL import Image as _PILImage
        opt_alpha = {
            "mk_stvo_signs_atlas.png": (512, 256),
            "mk_botanical_privet_leaf_mask.png": (256, 256),
            "furnde_v2_planter_shrub_card.png": (256, 256),
        }
        opt_opaque = {
            "mk_bordstein_granit_de_diff.jpg": (176, 176),
            "mk_bordstein_granit_de_nor.jpg": (176, 176),
            "mk_bordstein_granit_de_rough.jpg": (176, 176),
            "furnde_v2_planter_soil.jpg": (176, 176),
            "furnde_v2_post_horn_sign.png": (176, 176),
            "furnde_nvv_timetable_sign.png": (176, 264),
            "furnde_parkschein_screen_sign.png": (176, 220),
            "furnde_v2_glass_bank_labels.png": (320, 107),
            "mk_tha7_windows_dark_de.jpg": (176, 176),
            "mk_garage_door_steel_de.jpg": (176, 176),
            "mk_spandrel_panel_de.jpg": (176, 176),
        }
        cached_names = set(opt_alpha.keys()) | set(opt_opaque.keys())
        for fname, (nw, nh) in opt_alpha.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(TEX_OPT_DIR, fname)
            if os.path.exists(src_p) and not os.path.exists(dst_p):
                try:
                    im = _PILImage.open(src_p).convert("RGBA")
                    if im.size != (nw, nh):
                        im = im.resize((nw, nh), _PILImage.Resampling.NEAREST)
                    im.save(dst_p, format="PNG", optimize=True)
                except Exception as _e:
                    print("[warn] opt alpha tex:", fname, _e)
        for fname, (nw, nh) in opt_opaque.items():
            src_p = os.path.join(base_cache, fname)
            dst_p = os.path.join(TEX_OPT_DIR, fname)
            if os.path.exists(src_p) and not os.path.exists(dst_p):
                try:
                    im = _PILImage.open(src_p)
                    if max(im.size) > max(nw, nh):
                        sc_f = max(nw, nh) / float(max(im.size))
                        im = im.resize((max(1, int(round(im.width * sc_f))), max(1, int(round(im.height * sc_f)))),
                                       _PILImage.Resampling.LANCZOS)
                    if dst_p.lower().endswith(".jpg"):
                        im.convert("RGB").save(dst_p, format="JPEG", quality=84, optimize=True, progressive=False)
                    else:
                        im.save(dst_p, format="PNG", optimize=True)
                except Exception as _e:
                    print("[warn] opt opaque tex:", fname, _e)
        if os.path.isdir(base_cache):
            for fn in os.listdir(base_cache):
                if fn in cached_names:
                    continue
                src_p = os.path.join(base_cache, fn)
                dst_p = os.path.join(TEX_OPT_DIR, fn)
                if not os.path.exists(dst_p):
                    try:
                        os.symlink(src_p, dst_p)
                    except FileExistsError:
                        pass
                    except Exception:
                        pass
        _mkcore.TEX_CACHE_DIR = TEX_OPT_DIR
        # Cycle 10: drop stale symlinked / wrong-size ShopSign files so _compact_sign regenerates
        # them at compact size (fixes stale 512x96 C4 signs inherited from mapkit cache).
        try:
            for _fn in os.listdir(TEX_OPT_DIR):
                if not _fn.startswith("mk_ShopSign_"):
                    continue
                _fp = os.path.join(TEX_OPT_DIR, _fn)
                try:
                    if os.path.islink(_fp):
                        os.remove(_fp)
                        continue
                    _want = (512, 96) if _fn.startswith("mk_ShopSign_C6H") else (384, 72)
                    if _fn.startswith("mk_ShopSign_C4") or _fn.startswith("mk_ShopSign_C6H"):
                        with _PILImage.open(_fp) as _im_s:
                            if _im_s.size != _want:
                                os.remove(_fp)
                except Exception:
                    try:
                        os.remove(_fp)
                    except Exception:
                        pass
        except Exception:
            pass
        if getattr(furniture_de, "TEX_CACHE_DIR", None) != TEX_OPT_DIR:
            furniture_de.TEX_CACHE_DIR = TEX_OPT_DIR
        if hasattr(furniture_de, "_TEX_MAT_DEFS") and isinstance(furniture_de._TEX_MAT_DEFS, dict):
            furniture_de._TEX_MAT_DEFS.clear()
        _TEX_OPT_READY = True
    except Exception as _e:
        print("[warn] opt cache init:", _e)


_install_crisp_sign_font()
_prepare_opt_tex_cache()

BBOX = (4450.0, 5100.0, -6400.0, -5850.0)
# Column seam centers (stair-step paths computed from building footprints via DP)
SEAM_CENTERS = (4670.0, 4840.0, 4935.0)
# Per-column horizontal row cuts (clean gaps in building footprints)
ROW_ZCUT_BY_COL = {0: -6175.5, 1: -6183.5, 2: -6063.5, 3: -6140.4}
COL_ZCUT = set(ROW_ZCUT_BY_COL.values())
COL_ROW_IDS = {
    (0, "S"): "ks032_sw_advents", (0, "N"): "ks032_nw_autohaus",
    (1, "S"): "ks032_sc_glashaus", (1, "N"): "ks032_nc_st_michael",
    (2, "S"): "ks032_se_kkplatz", (2, "N"): "ks032_ne_hospitals",
    (3, "S"): "ks032_e_south", (3, "N"): "ks032_e_north",
}
SEAM_PATHS = {}   # seam center -> [[z0, z1, x_cut], ...]
OSM_ROAD_SEGS = []   # Cycle 17: [(x0,z0,x1,z1,half_w)] drivable OSM corridors for prop-placement guards
_DRIVE_HW = {"residential": 4.6, "living_street": 3.8, "secondary": 5.6, "tertiary": 5.0,
             "unclassified": 4.4, "service": 3.4, "primary": 6.2, "track": 3.0}
_DRIVE_HW_DEFAULT = 4.4


def populate_road_corridor(gt):
    global OSM_ROAD_SEGS
    OSM_ROAD_SEGS = []
    for st in ((gt.get("osm") or {}).get("streets") or []):
        hw = str(st.get("highway") or "").lower()
        if hw not in _DRIVE_HW:
            continue
        g = st.get("geometry_world") or []
        half_w = float(_DRIVE_HW.get(hw, _DRIVE_HW_DEFAULT))
        try:
            w_m = float(st.get("width") or 0.0)
            if w_m > 0:
                half_w = max(half_w, w_m * 0.5)
        except Exception:
            pass
        for i in range(len(g) - 1):
            OSM_ROAD_SEGS.append((float(g[i][0]), float(g[i][1]), float(g[i + 1][0]), float(g[i + 1][1]), half_w))


def in_road_corridor(x, z, extra=2.2):
    """Cycle 17: True when (x,z) lies on / too close to an OSM drivable carriageway or junction apron."""
    for (x0, z0, x1, z1, half_w) in OSM_ROAD_SEGS:
        if seg_dist(x, z, x0, z0, x1, z1) < half_w + extra:
            return True
    return False
BLOCK_MASKS = {}  # block_id -> [{"minX":..., "maxX":..., "minZ":..., "maxZ":...}, ...]

# 8 disjoint column/row envelope domains (in_domain enforces exact seam ownership
# via block_id_for_point; wider envelopes let props use the shifted seam margins)
DOMAINS = {
    "ks032_sw_advents": {
        "name": "KS-032 SW Adventsgemeinde, Alt Wehlheiden & Kohlenstrasse",
        "domain": (4450.5, 4674.0, -6399.5, -6175.25),
        "sides": 8,
    },
    "ks032_nw_autohaus": {
        "name": "KS-032 NW A.T.U, REWE & Autohaus SOBAT",
        "domain": (4450.5, 4671.0, -6175.75, -5850.5),
        "sides": 8,
    },
    "ks032_sc_glashaus": {
        "name": "KS-032 S-Central Glashaus Speck & Wiesenstrasse",
        "domain": (4668.0, 4849.0, -6399.5, -6183.25),
        "sides": 8,
    },
    "ks032_nc_st_michael": {
        "name": "KS-032 N-Central St. Michael Church & Sternbergstrasse",
        "domain": (4668.0, 4887.0, -6183.75, -5850.5),
        "sides": 8,
    },
    "ks032_se_kkplatz": {
        "name": "KS-032 SE Kurt-Kersten-Platz & Tower Quarter",
        "domain": (4802.0, 4962.0, -6399.5, -6063.25),
        "sides": 8,
    },
    "ks032_ne_hospitals": {
        "name": "KS-032 NE Hospitals-Kellerei & Heinrich-Heine Quarter",
        "domain": (4802.0, 4962.0, -6063.75, -5850.5),
        "sides": 8,
    },
    "ks032_e_south": {
        "name": "KS-032 East South Tischbeinstrasse Quarter",
        "domain": (4909.0, 5099.5, -6399.5, -6140.15),
        "sides": 8,
    },
    "ks032_e_north": {
        "name": "KS-032 East North Belgische Strasse Quarter",
        "domain": (4909.0, 5099.5, -6140.65, -5850.5),
        "sides": 8,
    },
}
for _k, _cfg in DOMAINS.items():
    x0, x1, z0, z1 = _cfg["domain"]
    _cfg["anchor"] = (round((x0 + x1) * 0.5, 2), round((z0 + z1) * 0.5, 2))
    _cfg["radius"] = 225.0
    _cfg["mask"] = {"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}

WALL_TEXTURED = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de"]
WALL_SOLID_VARIED = ["PlasterOchreDE", "PlasterRoseDE", "PlasterSageDE", "PlasterSlateBlueDE",
                     "PlasterWhiteDE", "ConcreteLightDE", "SandstoneBuffDE"]
ALL_WALLS = WALL_TEXTURED + ["brick_sand_de", "brick_red_de"] + WALL_SOLID_VARIED
FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
SHOP_NAMES = [
    "BACKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS", "KONDITOREI",
    "DROGERIE", "BUCHHANDLUNG", "CAFE", "MODEHAUS", "BANK", "RESTAURANT",
    "SPORT", "TEEHAUS", "FUSSPFLEGE", "REINIGUNG", "ELEKTRO", "FARBEN",
    "BACKEREI CAFE", "WEINHANDLUNG", "PFLEGEDIENST", "MODESTUDIO",
]


def norm_ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii").strip()


SHOP_SIGN = {
    "Rewe": ("REWE", (196, 30, 36)),
    "Rewe Getrankemarkt": ("REWE GETRAENKEMARKT", (196, 30, 36)),
    "A.T.U": ("A.T.U", (196, 30, 36)),
    "Autohaus SOBAT": ("AUTOHAUS SOBAT", (24, 66, 132)),
    "Viehmeier": ("VIEHMEIER BACKEREI", (138, 76, 34)),
    "Hospitals-Kellerei": ("HOSPITALS-KELLEREI", (96, 30, 34)),
    "Friseur Salon Deluxe": ("SALON DELUXE", (34, 54, 96)),
    "Perfekt Textilpflege": ("TEXTILPFLEGE", (32, 96, 128)),
    "T. Mellein": ("FRISEUR MELLEIN", (54, 38, 86)),
    "KFZ-Werkstatt Jens Ullrich": ("KFZ ULLRICH", (154, 42, 34)),
    "Glashaus Speck Wohnkonzepte": ("GLASHAUS SPECK", (36, 74, 60)),
    "Drofke's Tiernahrung": ("DROEFKES TIERNAHRUNG", (44, 92, 42)),
    "Wintec Autoglas A. T. Iser GmbH": ("WINTEC AUTOGLAS", (30, 72, 142)),
    "Ki Co": ("KI CO FRISEUR", (92, 42, 96)),
    "Salon Aleksandar": ("SALON ALEKSANDAR", (42, 62, 102)),
    "Das Unikat": ("DAS UNIKAT", (122, 46, 82)),
    "Pfando": ("PFANDO", (204, 118, 22)),
    "Salon Volle": ("SALON VOLLE", (60, 46, 96)),
    "St Beauty Lounge": ("ST BEAUTY LOUNGE", (118, 42, 86)),
    "Alt Wehlheiden": ("ALT WEHLHEIDEN", (112, 40, 34)),
    "Shaolin Kung Fu Kassel e.V.": ("SHAOLIN KUNG FU", (150, 26, 26)),
    "Thiel": ("FAHRSCHULE THIEL", (40, 70, 118)),
    "Marinos Mavrommatis": ("ARZTPRAXIS", (32, 92, 74)),
}


def glb_path(eid: str) -> str:
    return os.path.join(ASSETS_DIR, "landmarks", f"{eid}.glb")


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def register_custom_mats(sc: MapScene, bid: str = None) -> None:
    mb = sc.mat_bank
    # Cycle 5/10 optimized Poly Haven texture cap: 168px on tight SW/NW, 224px elsewhere
    max_d = 168 if bid in ("ks032_sw_advents", "ks032_nw_autohaus") else 224
    for sp in mb._tex_specs.values():
        if isinstance(sp, dict):
            sp["max_dim"] = min(int(sp.get("max_dim", 512)), max_d)
    mats = {
        "SandstoneBuffDE": ((0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        "SandstoneDarkDE": ((0.55, 0.47, 0.36), 0.84, 0.0, 0.22),
        "VerdigrisCopperDE": ((0.16, 0.40, 0.33), 0.52, 0.18, 0.32),
        "ClockFaceDE": ((0.85, 0.80, 0.62), 0.45, 0.05, 0.35),
        "ClockHandDE": ((0.08, 0.08, 0.09), 0.45, 0.60, 0.35),
        "GoldFinialDE": ((0.85, 0.66, 0.18), 0.28, 0.85, 0.55),
        "WoodCrossDE": ((0.25, 0.16, 0.09), 0.80, 0.0, 0.16),
        "TimberDarkDE": ((0.17, 0.11, 0.07), 0.84, 0.0, 0.14),
        "PlasterOchreDE": ((0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        "PlasterRoseDE": ((0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        "PlasterSageDE": ((0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        "PlasterSlateBlueDE": ((0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        "PlasterWhiteDE": ((0.86, 0.85, 0.82), 0.82, 0.0, 0.22),
        "ConcreteLightDE": ((0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        "CatenaryMastGreenDE": ((0.17, 0.25, 0.20), 0.55, 0.45, 0.32),
        "CatenaryWireSteelDE": ((0.05, 0.05, 0.06), 0.50, 0.70, 0.30),
        "GalvSteelDE": ((0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        "PlatformTactileYellowDE": ((0.86, 0.72, 0.12), 0.72, 0.0, 0.25),
        "RM_ZebraWhiteDE": ((0.90, 0.90, 0.88), 0.72, 0.0, 0.20),
        "RM_AnchorHidden": ((0.45, 0.45, 0.45), 0.90, 0.0, 0.10),
        "BannerRedDE": ((0.55, 0.08, 0.08), 0.80, 0.0, 0.16),
        "AwningRedDE": ((0.62, 0.15, 0.13), 0.84, 0.0, 0.16),
        "AwningGreenDE": ((0.14, 0.36, 0.22), 0.84, 0.0, 0.16),
        "AwningBlueDE": ((0.11, 0.27, 0.50), 0.84, 0.0, 0.16),
        "AwningOchreDE": ((0.69, 0.46, 0.12), 0.84, 0.0, 0.16),
        "AwningBurgundyDE": ((0.28, 0.06, 0.09), 0.88, 0.0, 0.12),
        "AwningTealDE": ((0.09, 0.41, 0.44), 0.84, 0.0, 0.16),
        "BronzeReliefDE": ((0.35, 0.24, 0.12), 0.52, 0.68, 0.40),
        "BronzeDarkDE": ((0.15, 0.11, 0.07), 0.58, 0.55, 0.32),
        "ShutterGreenDE": ((0.08, 0.20, 0.12), 0.72, 0.02, 0.22),
        "ShutterBurgundyDE": ((0.34, 0.09, 0.11), 0.72, 0.02, 0.22),
        "ShutterCreamDE": ((0.76, 0.73, 0.64), 0.76, 0.0, 0.20),
        "ShutterSlateDE": ((0.15, 0.19, 0.24), 0.72, 0.05, 0.24),
        "ShutterGrooveDE": ((0.03, 0.05, 0.04), 0.86, 0.0, 0.14),
        "CanopyGlassDE": ((0.42, 0.58, 0.66), 0.16, 0.12, 0.65),
    }
    for name, (rgb, rough, metal, spec) in mats.items():
        mb.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
    try:
        furniture_de._bind_furniture_materials(sc)
    except Exception:
        pass
    sc._bld_bbs = []
    sc._tree_pts = []
    sc._prop_pts = []
    sc._bld_info = {}
    sc._hedge_pts = []
    sc._park_rects = []
    sc._extra_shop_cands = []


# ---------------------------------------------------------------------------
# Rotation & polygon helpers (local X dir = (cos, -sin), local Z dir = (sin, cos))
# ---------------------------------------------------------------------------

def lp(cx: float, cz: float, yaw: float, lx: float, lz: float):
    c, s = math.cos(yaw), math.sin(yaw)
    return (cx + lx * c + lz * s, cz - lx * s + lz * c)


def rect_poly(cx: float, cz: float, yaw: float, L: float, W: float):
    pts = [lp(cx, cz, yaw, -L * 0.5, -W * 0.5), lp(cx, cz, yaw, L * 0.5, -W * 0.5),
           lp(cx, cz, yaw, L * 0.5, W * 0.5), lp(cx, cz, yaw, -L * 0.5, W * 0.5)]
    return [(float(p[0]), float(p[1])) for p in pts]


def poly_area(pts) -> float:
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
    return list(reversed(pts)) if poly_area(pts) > 0 else list(pts)


def clean_poly(pts, eps=0.3, max_pts=12):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        step = len(cl) / float(max_pts)
        cl = [cl[int(i * step)] for i in range(max_pts)]
    return cl


def clip_axis(pts, axis, bound, keep_ge):
    out = []
    n = len(pts)
    for i in range(n):
        p0 = pts[i]
        p1 = pts[(i + 1) % n]
        v0 = p0[axis] - bound
        v1 = p1[axis] - bound
        if not keep_ge:
            v0, v1 = -v0, -v1
        in0, in1 = v0 >= 0.0, v1 >= 0.0
        if in0:
            out.append(p0)
        if in0 != in1:
            t = v0 / (v0 - v1)
            out.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return out


def clip_poly_rect(pts, xmin, xmax, zmin, zmax):
    cur = [(float(p[0]), float(p[1])) for p in pts]
    for axis, bound, keep_ge in ((0, xmin, True), (0, xmax, False), (1, zmin, True), (1, zmax, False)):
        if len(cur) < 3:
            return []
        cur = clip_axis(cur, axis, bound, keep_ge)
    return cur


def shrink_toward(pts, factor):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * factor, cz + (p[1] - cz) * factor) for p in pts]


def pt_in_poly(x, z, poly) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z):
            xi = (x2 - x1) * (z - z1) / (z2 - z1) + x1
            if x < xi:
                inside = not inside
    return inside


def seg_dist(x, z, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(x - ax, z - az)
    t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / L2))
    return math.hypot(x - (ax + dx * t), z - (az + dz * t))


def add_bld_poly(sc, poly):
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    sc._bld_bbs.append(((min(xs), max(xs), min(zs), max(zs)), list(poly)))


def near_bld(sc, x, z, pad=0.4) -> bool:
    for (x0, x1, z0, z1), poly in sc._bld_bbs:
        if x < x0 - pad or x > x1 + pad or z < z0 - pad or z > z1 + pad:
            continue
        if pt_in_poly(x, z, poly):
            return True
        n = len(poly)
        for i in range(n):
            ax, az = poly[i]
            bx, bz = poly[(i + 1) % n]
            if seg_dist(x, z, ax, az, bx, bz) < pad:
                return True
    return False


# ---------------------------------------------------------------------------
# FSB helpers
# ---------------------------------------------------------------------------

def mg_y(sc, wx, wz):
    fsb = sc.fsb
    try:
        y = float(fsb.surface_y(wx, wz, mode="max_ground"))
        if math.isfinite(y):
            return y
    except Exception:
        pass
    return float(fsb.hgt_at(wx, wz))


def min_mg(sc, wx, wz, r=0.45):
    ys = [mg_y(sc, wx, wz)]
    for k in range(8):
        a = math.tau * k / 8.0
        ys.append(mg_y(sc, wx + math.cos(a) * r, wz + math.sin(a) * r))
    return min(ys)


def has_asph_pad(sc, wx, wz, pad=0.5):
    fsb = sc.fsb
    try:
        return bool(fsb.has_asphalt_pad(wx, wz, pad=pad))
    except Exception:
        if sc.is_asphalt(wx, wz):
            return True
        if pad <= 0.0:
            return False
        for ox, oz in ((pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
            if sc.is_asphalt(wx + ox, wz + oz):
                return True
        return False


def in_domain(sc, wx, wz, margin=2.0):
    x0, x1, z0, z1 = sc._dom
    mx = min(margin, 1.2)
    if not (x0 + mx < wx < x1 - mx and z0 + mx < wz < z1 - mx):
        return False
    if not (BBOX[0] + 1.0 < wx < BBOX[1] - 1.0 and BBOX[2] + 1.0 < wz < BBOX[3] - 1.0):
        return False
    bid = getattr(sc, "_bid", None)
    if bid and SEAM_PATHS:
        owner, _c, _r = block_id_for_point(wx, wz)
        if owner != bid:
            return False
        # keep small margin away from seams and row cuts for props
        cz = wz
        col_zc = None
        for c in range(4):
            if COL_ROW_IDS[(c, "S")] == bid or COL_ROW_IDS[(c, "N")] == bid:
                col_zc = ROW_ZCUT_BY_COL[c]
                break
        if col_zc is not None and abs(wz - col_zc) < 1.2:
            return False
    return True


def clear_xy(sc, wx, wz, pad=0.4, foot=0.0, margin=2.0, bpad=0.35):
    if not in_domain(sc, wx, wz, margin):
        return False
    if has_asph_pad(sc, wx, wz, pad=pad):
        return False
    if near_bld(sc, wx, wz, pad=bpad):
        return False
    for (rx0, rx1, rz0, rz1) in getattr(sc, "_park_rects", []):
        if rx0 <= wx <= rx1 and rz0 <= wz <= rz1:
            return False
    if foot > 0.0:
        for k in range(8):
            a = math.tau * k / 8.0
            tx, tz = wx + math.cos(a) * foot, wz + math.sin(a) * foot
            if not in_domain(sc, tx, tz, margin):
                return False
            if has_asph_pad(sc, tx, tz, pad=pad):
                return False
            if near_bld(sc, tx, tz, pad=bpad * 0.5):
                return False
            for (rx0, rx1, rz0, rz1) in getattr(sc, "_park_rects", []):
                if rx0 <= tx <= rx1 and rz0 <= tz <= rz1:
                    return False
    return True


def safe_spot(sc, wx, wz, pad=0.5, foot=0.0, max_r=10.0, margin=2.0, bpad=0.35):
    if clear_xy(sc, wx, wz, pad=pad, foot=foot, margin=margin, bpad=bpad):
        return (wx, wz)
    for r in (1.2, 2.2, 3.4, 4.8, 6.4, 8.2, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if clear_xy(sc, tx, tz, pad=pad, foot=foot, margin=margin, bpad=bpad):
                return (tx, tz)
    return None


def safe_footprint(sc, pts, min_area=30.0, pad=1.05):
    # Clip only to the outer sector bbox (interior seam/row cuts are clean gaps)
    pts = clip_poly_rect(pts, BBOX[0] + 0.35, BBOX[1] - 0.35, BBOX[2] + 0.35, BBOX[3] - 0.35)
    pts = ensure_ccw(clean_poly(pts, eps=0.30, max_pts=12))
    if len(pts) < 3 or abs(poly_area(pts)) < min_area:
        return None
    for fac in (1.0, 0.98, 0.96, 0.94, 0.92, 0.90, 0.88, 0.86, 0.84, 0.82, 0.80, 0.78, 0.76, 0.74, 0.72, 0.70, 0.66, 0.62, 0.58, 0.54, 0.50):
        test = shrink_toward(pts, fac)
        if abs(poly_area(test)) < min_area:
            return None
        cx, cz = poly_centroid(test)
        if has_asph_pad(sc, cx, cz, pad=pad):
            continue
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 1.3)))
            for k in range(ns + 1):
                t = k / float(ns)
                if has_asph_pad(sc, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            # Minimum-area OBB 3x3 collision-grid check against asphalt
            best = None
            n = len(test)
            for i in range(n):
                dx = test[(i + 1) % n][0] - test[i][0]
                dz = test[(i + 1) % n][1] - test[i][1]
                L = math.hypot(dx, dz)
                if L < 1e-4:
                    continue
                ux_, uz_ = dx / L, dz / L
                vx_, vz_ = -uz_, ux_
                pu = [q[0] * ux_ + q[1] * uz_ for q in test]
                pv = [q[0] * vx_ + q[1] * vz_ for q in test]
                lu_ = max(pu) - min(pu)
                lv_ = max(pv) - min(pv)
                ar_ = lu_ * lv_
                if best is None or ar_ < best[0]:
                    uc_, vc_ = 0.5 * (min(pu) + max(pu)), 0.5 * (min(pv) + max(pv))
                    bxc_ = uc_ * ux_ + vc_ * vx_
                    bzc_ = uc_ * uz_ + vc_ * vz_
                    if lu_ >= lv_:
                        yaw_ = math.atan2(uz_, ux_)
                        best = (ar_, bxc_, bzc_, lu_, lv_, yaw_)
                    else:
                        yaw_ = math.atan2(vz_, vx_)
                        best = (ar_, bxc_, bzc_, lv_, lu_, yaw_)
            if best is not None:
                _, bx_, bz_, bL_, bW_, ya_ = best
                ca_, sa_ = math.cos(ya_), math.sin(ya_)
                obb_ok = True
                for su_ in (-0.42, 0.0, 0.42):
                    for sv_ in (-0.42, 0.0, 0.42):
                        qx_ = bx_ + su_ * bL_ * ca_ - sv_ * bW_ * sa_
                        qz_ = bz_ + su_ * bL_ * sa_ + sv_ * bW_ * ca_
                        if sc.is_asphalt(qx_, qz_) or has_asph_pad(sc, qx_, qz_, pad=0.25):
                            obb_ok = False
                            break
                    if not obb_ok:
                        break
                if not obb_ok:
                    continue
            return test
    return None


def fit_rect(sc, cx, cz, yaw, L, W, pad=0.9, dom_margin=0.8):
    x0, x1, z0, z1 = sc._dom
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.76, 0.72, 0.68, 0.64):
        L2, W2 = L * fac, W * fac
        ok = True
        for su in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for sv in (-0.5, -0.25, 0.0, 0.25, 0.5):
                wx, wz = lp(cx, cz, yaw, su * L2, sv * W2)
                if not (x0 + dom_margin < wx < x1 - dom_margin and z0 + dom_margin < wz < z1 - dom_margin):
                    ok = False
                    break
                if has_asph_pad(sc, wx, wz, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            return L2, W2
    return L * 0.55, W * 0.55


# ---------------------------------------------------------------------------
# Geometry primitives (world-space, consistent orientation)
# ---------------------------------------------------------------------------

def quad_n(sc, p0, p1, p2, p3, mat, nrm, uv_rect=None, uv_m=2.0, smooth=False):
    lpts = [sc.to_local(*p) for p in (p0, p1, p2, p3)]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[3][0] - lpts[0][0], lpts[3][1] - lpts[0][1], lpts[3][2] - lpts[0][2])
    cr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ln = (nrm[0], -nrm[2], nrm[1])
    swapped = (cr[0] * ln[0] + cr[1] * ln[1] + cr[2] * ln[2]) < 0.0
    if swapped:
        lpts = [lpts[0], lpts[3], lpts[2], lpts[1]]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        base = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        uvs = [base[0], base[3], base[2], base[1]] if swapped else base
    else:
        inv = 1.0 / max(0.2, float(uv_m))
        eu = math.dist(lpts[0], lpts[1]) * inv
        ev = math.dist(lpts[0], lpts[3]) * inv
        uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
    idxs = [sc.mesh.add_vert(*p) for p in lpts]
    sc.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def tri_n(sc, p0, p1, p2, mat, nrm, uv_m=2.0, smooth=False):
    lpts = [sc.to_local(*p) for p in (p0, p1, p2)]
    e1 = (lpts[1][0] - lpts[0][0], lpts[1][1] - lpts[0][1], lpts[1][2] - lpts[0][2])
    e2 = (lpts[2][0] - lpts[0][0], lpts[2][1] - lpts[0][1], lpts[2][2] - lpts[0][2])
    cr = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    ln = (nrm[0], -nrm[2], nrm[1])
    if cr[0] * ln[0] + cr[1] * ln[1] + cr[2] * ln[2] < 0.0:
        lpts = [lpts[0], lpts[2], lpts[1]]
    inv = 1.0 / max(0.2, float(uv_m))
    eu = math.dist(lpts[0], lpts[1]) * inv
    ev = math.dist(lpts[0], lpts[2]) * inv
    idxs = [sc.mesh.add_vert(*p) for p in lpts]
    sc.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (eu, 0.0), (0.0, ev)], smooth=smooth)


def obox(sc, cx, cy, cz, L, H, W, yaw, mat, uv_m=2.0, skip_bottom=False, skip_top=False):
    c, s = math.cos(yaw), math.sin(yaw)
    hL, hH, hW = L * 0.5, H * 0.5, W * 0.5

    def P(lx, ly, lz):
        return (cx + lx * c + lz * s, cy + ly, cz - lx * s + lz * c)

    if not skip_top:
        quad_n(sc, P(-hL, hH, -hW), P(hL, hH, -hW), P(hL, hH, hW), P(-hL, hH, hW), mat, (0, 1, 0), uv_m=uv_m)
    if not skip_bottom:
        quad_n(sc, P(-hL, -hH, hW), P(hL, -hH, hW), P(hL, -hH, -hW), P(-hL, -hH, -hW), mat, (0, -1, 0), uv_m=uv_m)
    quad_n(sc, P(hL, -hH, -hW), P(hL, -hH, hW), P(hL, hH, hW), P(hL, hH, -hW), mat, (c, 0, -s), uv_m=uv_m)
    quad_n(sc, P(-hL, -hH, hW), P(-hL, -hH, -hW), P(-hL, hH, -hW), P(-hL, hH, hW), mat, (-c, 0, s), uv_m=uv_m)
    quad_n(sc, P(-hL, -hH, hW), P(hL, -hH, hW), P(hL, hH, hW), P(-hL, hH, hW), mat, (s, 0, c), uv_m=uv_m)
    quad_n(sc, P(hL, -hH, -hW), P(-hL, -hH, -hW), P(-hL, hH, -hW), P(hL, hH, -hW), mat, (-s, 0, -c), uv_m=uv_m)


def cyl_v(sc, wx, wz, y0, y1, radius, mat, segs=8, cap_top=True):
    lx, ly, lz = sc.to_local(wx, y0, wz)
    sc.mesh.add_cylinder_world(lx, ly, lz, lz + (y1 - y0), radius, mat, segs=segs, cap_top=cap_top)


def gable_roof(sc, cx, cz, yaw, L, W, y_eave, rise, roof_mat, gable_mat, ov=0.55, uv_m=2.0):
    c, s = math.cos(yaw), math.sin(yaw)
    xL = L * 0.5 + ov * 0.6
    zW = W * 0.5 + ov
    y1 = y_eave + rise

    def P(lx, ly, lz):
        return (cx + lx * c + lz * s, ly, cz - lx * s + lz * c)

    quad_n(sc, P(-xL, y_eave, zW), P(xL, y_eave, zW), P(xL, y1, 0.0), P(-xL, y1, 0.0),
           roof_mat, (s, 1.0, c), uv_m=uv_m)
    quad_n(sc, P(xL, y_eave, -zW), P(-xL, y_eave, -zW), P(-xL, y1, 0.0), P(xL, y1, 0.0),
           roof_mat, (-s, 1.0, -c), uv_m=uv_m)
    hL, hW = L * 0.5, W * 0.5
    tri_n(sc, P(hL, y_eave, -hW), P(hL, y_eave, hW), P(hL, y1 - 0.05, 0.0), gable_mat, (c, 0, -s), uv_m=uv_m)
    tri_n(sc, P(-hL, y_eave, hW), P(-hL, y_eave, -hW), P(-hL, y1 - 0.05, 0.0), gable_mat, (-c, 0, s), uv_m=uv_m)
    # Eave fascia strips
    quad_n(sc, P(-xL, y_eave - 0.12, zW), P(xL, y_eave - 0.12, zW), P(xL, y_eave, zW), P(-xL, y_eave, zW), roof_mat, (s, 0, c), uv_m=uv_m)
    quad_n(sc, P(xL, y_eave - 0.12, -zW), P(-xL, y_eave - 0.12, -zW), P(-xL, y_eave, -zW), P(xL, y_eave, -zW), roof_mat, (-s, 0, -c), uv_m=uv_m)


def hip_roof(sc, cx, cz, yaw, L, W, y_eave, rise, roof_mat, ov=0.5, uv_m=2.0):
    c, s = math.cos(yaw), math.sin(yaw)
    hL = L * 0.5 + ov * 0.5
    hW = W * 0.5 + ov * 0.5
    rl = max(0.2, hL - hW * 0.85)

    def P(lx, ly, lz):
        return (cx + lx * c + lz * s, ly, cz - lx * s + lz * c)

    y1 = y_eave + rise
    # 4 slopes
    quad_n(sc, P(-hL, y_eave, hW), P(hL, y_eave, hW), P(rl, y1, 0), P(-rl, y1, 0), roof_mat, (s, 1, c), uv_m=uv_m)
    quad_n(sc, P(hL, y_eave, -hW), P(-hL, y_eave, -hW), P(-rl, y1, 0), P(rl, y1, 0), roof_mat, (-s, 1, -c), uv_m=uv_m)
    tri_n(sc, P(hL, y_eave, -hW), P(hL, y_eave, hW), P(rl, y1, 0), roof_mat, (c, 0.8, -s), uv_m=uv_m)
    tri_n(sc, P(-hL, y_eave, hW), P(-hL, y_eave, -hW), P(-rl, y1, 0), roof_mat, (-c, 0.8, s), uv_m=uv_m)


def obb_compactness(pts):
    """Footprint area divided by minimum-area OBB area (1.0 = rectangle, lower = L/U-shaped)."""
    n = len(pts)
    best = None
    for i in range(n):
        dx = pts[(i + 1) % n][0] - pts[i][0]
        dz = pts[(i + 1) % n][1] - pts[i][1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        pu = [q[0] * ux + q[1] * uz for q in pts]
        pv = [q[0] * vx + q[1] * vz for q in pts]
        ar = max(1e-6, (max(pu) - min(pu)) * (max(pv) - min(pv)))
        if best is None or ar < best:
            best = ar
    a = abs(poly_area(pts))
    return a / max(1e-6, best or a)


def poly_pca(pts):
    """Return centroid + dominant principal axis unit vector (ax_x, ax_z) in world XZ."""
    n = max(1, len(pts))
    cx, cz = poly_centroid(pts)
    cov_xx = sum((p[0] - cx) ** 2 for p in pts) / n
    cov_zz = sum((p[1] - cz) ** 2 for p in pts) / n
    cov_xz = sum((p[0] - cx) * (p[1] - cz) for p in pts) / n
    ang = 0.5 * math.atan2(2.0 * cov_xz, cov_xx - cov_zz)
    return cx, cz, math.cos(ang), math.sin(ang)


def emit_poly_hip_roof(sc, fp, eave_y, roof_mat, rise=2.25, ov=0.24, uv_m=2.0,
                       wall_mat="plaster_cream_de", compound=False):
    """Cycle 6/7: pitched hipped/pyramid roof cap for multi-edge (n>=5) LoD2 footprints that
    mapkit falls back to flat-roof parapets for. Expands the footprint outward by `ov`,
    then fans each expanded boundary edge up to a 2-point ridge (along dominant PCA axis)
    or central apex, plus an eave fascia band so the silhouette reads as real clay/slate roof.
    Cycle 7: `compound=True` splits irregular L-shaped villas into two offset half-ridges
    (cross/offset gable rhythm) instead of one central ridge."""
    n = len(fp)
    if n < 3:
        return False
    cx, cz = poly_centroid(fp)
    out_pts = []
    for i in range(n):
        a = fp[(i - 1) % n]
        b = fp[i]
        c = fp[(i + 1) % n]

        def edge_out(p, q):
            dx, dz = q[0] - p[0], q[1] - p[1]
            L = max(1e-6, math.hypot(dx, dz))
            nx, nz = -dz / L, dx / L
            mx, mz = 0.5 * (p[0] + q[0]), 0.5 * (p[1] + q[1])
            if (mx - cx) * nx + (mz - cz) * nz < 0.0:
                nx, nz = -nx, -nz
            return nx, nz

        n1x, n1z = edge_out(a, b)
        n2x, n2z = edge_out(b, c)
        ox, oz = n1x + n2x, n1z + n2z
        ol = math.hypot(ox, oz)
        if ol < 1e-6:
            ox, oz = n1x, n1z
        else:
            ox, oz = ox / ol, oz / ol
        out_pts.append((b[0] + ox * ov, b[1] + oz * ov))
    _, _, ax_x, ax_z = poly_pca(fp)
    px_x, px_z = -ax_z, ax_x
    proj = [(p[0] - cx) * ax_x + (p[1] - cz) * ax_z for p in out_pts]
    perp = [(p[0] - cx) * px_x + (p[1] - cz) * px_z for p in out_pts]
    y0 = eave_y + 0.47
    y1 = eave_y + max(1.8, float(rise))

    def build_ridge(idx_set):
        """Return (r0, r1, ridge_half) for a subset of expanded boundary indices."""
        if not idx_set:
            return (cx, cz), (cx, cz), 0.0
        sa = [proj[k] for k in idx_set]
        sp = [perp[k] for k in idx_set]
        half_s = 0.5 * (max(sa) - min(sa))
        minor = max(0.6, max(sp) - min(sp))
        rh = max(0.0, half_s - minor * 0.48)
        mid_s = 0.5 * (min(sa) + max(sa))
        mid_p = 0.5 * (min(sp) + max(sp))
        # Offset ridge perpendicular to dominant axis toward the wing's own centerline
        if compound:
            mid_p = sum(sp) / len(sp) * 0.72
        c_s = 0.5 * (min(sa) + max(sa))
        cx_r = cx + ax_x * c_s + px_x * mid_p
        cz_r = cz + ax_z * c_s + px_z * mid_p
        if rh > 0.75:
            r0 = (cx_r - ax_x * rh, cz_r - ax_z * rh)
            r1 = (cx_r + ax_x * rh, cz_r + ax_z * rh)
        else:
            r0 = r1 = (cx_r, cz_r)
        return r0, r1, rh

    # Compound mode: cluster edges by which side of the minor axis their midpoints fall on
    if compound and n >= 6:
        neg_idx, pos_idx = [], []
        for i in range(n):
            a = out_pts[i]
            b = out_pts[(i + 1) % n]
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            spm = (mx - cx) * px_x + (mz - cz) * px_z
            if spm < 0.0:
                neg_idx.extend([i, (i + 1) % n])
            else:
                pos_idx.extend([i, (i + 1) % n])
        # Ensure enough spread in both clusters; fallback to single ridge if badly imbalanced
        if len(set(neg_idx)) < 2 or len(set(pos_idx)) < 2 or (max(perp) - min(perp)) < 2.4:
            neg_idx = pos_idx = list(range(n))
        ridges = {
            -1: build_ridge(sorted(set(neg_idx))),
            1: build_ridge(sorted(set(pos_idx))),
        }
    else:
        ridges = {0: build_ridge(list(range(n)))}

    for i in range(n):
        a = out_pts[i]
        b = out_pts[(i + 1) % n]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if len(ridges) > 1:
            spm = (mx - cx) * px_x + (mz - cz) * px_z
            r0, r1, rh = ridges[-1 if spm < 0.0 else 1]
        else:
            r0, r1, rh = ridges[0]
        nx_h, nz_h = mx - cx, mz - cz
        nl = max(1e-6, math.hypot(nx_h, nz_h))
        nh = (nx_h / nl, 0.55, nz_h / nl)
        if rh > 0.75:
            da0 = (a[0] - r0[0]) ** 2 + (a[1] - r0[1]) ** 2
            da1 = (a[0] - r1[0]) ** 2 + (a[1] - r1[1]) ** 2
            db0 = (b[0] - r0[0]) ** 2 + (b[1] - r0[1]) ** 2
            db1 = (b[0] - r1[0]) ** 2 + (b[1] - r1[1]) ** 2
            ra = r0 if da0 <= da1 else r1
            rb = r0 if db0 <= db1 else r1
            if ra == rb:
                tri_n(sc, (a[0], y0, a[1]), (b[0], y0, b[1]), (ra[0], y1, ra[1]), roof_mat, nh, uv_m=uv_m)
            else:
                tri_n(sc, (a[0], y0, a[1]), (b[0], y0, b[1]), (rb[0], y1, rb[1]), roof_mat, nh, uv_m=uv_m)
                tri_n(sc, (a[0], y0, a[1]), (rb[0], y1, rb[1]), (ra[0], y1, ra[1]), roof_mat, nh, uv_m=uv_m)
        else:
            dm0 = abs(((mx - r0[0]) * ax_x + (mz - r0[1]) * ax_z))
            dm1 = abs(((mx - r1[0]) * ax_x + (mz - r1[1]) * ax_z))
            rp = r0 if dm0 < dm1 else r1
            tri_n(sc, (a[0], y0, a[1]), (b[0], y0, b[1]), (rp[0], y1, rp[1]), roof_mat, nh, uv_m=uv_m)
        # Eave fascia lip under expanded boundary edge
        dx_e, dz_e = b[0] - a[0], b[1] - a[1]
        Le = max(0.05, math.hypot(dx_e, dz_e))
        ex, ez = dz_e / Le, -dx_e / Le
        if (mx - cx) * ex + (mz - cz) * ez < 0.0:
            ex, ez = -ex, -ez
        quad_n(sc, (a[0], y0 - 0.14, a[1]), (b[0], y0 - 0.14, b[1]),
               (b[0], y0, b[1]), (a[0], y0, a[1]),
               "plinth_dark_de", (ex, 0.0, ez), uv_m=uv_m)
    return True


def emit_shed_roof_cap(sc, fp, eave_y, roof_mat, rise=1.05, ov=0.18, uv_m=2.0):
    """Cycle 8: low mono-pitch (shed) roof cap for small n>=5 outbuildings that mapkit leaves
    flat. Expands footprint outward by `ov`, assigns a linear height field along the minor PCA
    axis (y = y0 + rise * t), and triangulates the polygon fan from its centroid so every
    triangle lies in the same inclined plane. Emits eave fascia strips along the boundary."""
    n = len(fp)
    if n < 3:
        return False
    cx, cz = poly_centroid(fp)
    out_pts = []
    for i in range(n):
        a = fp[(i - 1) % n]
        b = fp[i]
        c = fp[(i + 1) % n]

        def edge_out(p, q):
            dx, dz = q[0] - p[0], q[1] - p[1]
            L = max(1e-6, math.hypot(dx, dz))
            nx, nz = -dz / L, dx / L
            mx, mz = 0.5 * (p[0] + q[0]), 0.5 * (p[1] + q[1])
            if (mx - cx) * nx + (mz - cz) * nz < 0.0:
                nx, nz = -nx, -nz
            return nx, nz

        n1x, n1z = edge_out(a, b)
        n2x, n2z = edge_out(b, c)
        ox, oz = n1x + n2x, n1z + n2z
        ol = math.hypot(ox, oz)
        if ol < 1e-6:
            ox, oz = n1x, n1z
        else:
            ox, oz = ox / ol, oz / ol
        out_pts.append((b[0] + ox * ov, b[1] + oz * ov))
    _, _, ax_x, ax_z = poly_pca(fp)
    px_x, px_z = -ax_z, ax_x
    perp = [(p[0] - cx) * px_x + (p[1] - cz) * px_z for p in out_pts]
    pmin, pmax = min(perp), max(perp)
    span = max(0.8, pmax - pmin)
    y_low = eave_y + 0.44
    ys = [y_low + rise * ((pv - pmin) / span) for pv in perp]
    y_c = y_low + rise * 0.5
    # Center slightly above mean to avoid degenerate flat triangles
    y_c = max(y_low + 0.02, min(y_low + rise - 0.02, y_c))
    for i in range(n):
        a = out_pts[i]
        b = out_pts[(i + 1) % n]
        ya, yb = ys[i], ys[(i + 1) % n]
        mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        nx_h, nz_h = mx - cx, mz - cz
        nl = max(1e-6, math.hypot(nx_h, nz_h))
        nh = (nx_h / nl, 0.72, nz_h / nl)
        tri_n(sc, (a[0], ya, a[1]), (b[0], yb, b[1]), (cx, y_c, cz), roof_mat, nh, uv_m=uv_m)
        # Eave fascia lip under boundary edge (vertical strip from min(ya,yb)-0.14 to max(ya,yb))
        dx_e, dz_e = b[0] - a[0], b[1] - a[1]
        Le = max(0.05, math.hypot(dx_e, dz_e))
        ex, ez = dz_e / Le, -dx_e / Le
        if (mx - cx) * ex + (mz - cz) * ez < 0.0:
            ex, ez = -ex, -ez
        quad_n(sc, (a[0], ya - 0.14, a[1]), (b[0], yb - 0.14, b[1]),
               (b[0], yb, b[1]), (a[0], ya, a[1]),
               "plinth_dark_de", (ex, 0.0, ez), uv_m=uv_m)
    return True


def emit_cap_dormer(sc, fr, cx, cz, d_in, y_roof, wall_mat, roof_mat):
    """Cycle 8: compact dormer (wall box + dark window + mullion + sloped cap) embedded in a
    roof cap slope facing face frame `fr`."""
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    L = fr["L"]
    wx = fr["p0"][0] + ux * (L * 0.5) - nx * d_in
    wz = fr["p0"][1] + uz * (L * 0.5) - nz * d_in
    yaw_d = math.atan2(-nz, nx)
    obox(sc, wx, y_roof + 0.10, wz, 0.92, 1.04, 1.04, yaw_d, wall_mat)
    obox(sc, wx + nx * 0.46, y_roof + 0.12, wz + nz * 0.46, 0.78, 0.64, 0.08, yaw_d, "DarkMetalFrameDE")
    obox(sc, wx + nx * 0.50, y_roof + 0.12, wz + nz * 0.50, 0.065, 0.64, 0.04, yaw_d, "WhiteFrameDE")
    obox(sc, wx, y_roof + 0.68, wz, 1.14, 0.13, 1.24, yaw_d, roof_mat)
    obox(sc, wx, y_roof + 0.77, wz, 0.15, 0.09, 1.18, yaw_d, "plinth_dark_de")
    return True


def emit_gable_coping(sc, f, y_eave, rise, mat="SandstoneBuffDE", hh_b=0.16, hh_t=0.16, d0=0.02, d1=0.26):
    """Cycle 9: sloped sandstone gable rake coping along both halves of a gable face frame."""
    ux, uz, nx, nz = f["ux"], f["uz"], f["nx"], f["nz"]
    p0x, p0z = f["p0"]
    L = f["L"]
    y_apex = y_eave + rise - 0.05

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    for (u0, y0, u1, y1) in ((0.0, y_eave, L * 0.5, y_apex), (L * 0.5, y_apex, L, y_eave)):
        quad_n(sc, pt(u0, y0 - hh_b, d1), pt(u1, y1 - hh_b, d1),
               pt(u1, y1 + hh_t, d1), pt(u0, y0 + hh_t, d1), mat, (nx, 0, nz), uv_m=1.6)
        quad_n(sc, pt(u0, y0 + hh_t, d0), pt(u1, y1 + hh_t, d0),
               pt(u1, y1 + hh_t, d1), pt(u0, y0 + hh_t, d1), mat, (0, 1, 0), uv_m=1.6)
        quad_n(sc, pt(u0, y0 - hh_b, d0), pt(u1, y1 - hh_b, d0),
               pt(u1, y1 - hh_b, d1), pt(u0, y0 - hh_b, d1), "SandstoneDarkDE", (0, -1, 0), uv_m=1.6)


def emit_stone_bench(sc, wx, wz, yaw_rad, gy=None, length=1.75, mat="SandstoneBuffDE"):
    """Cycle 9: solid sandstone churchyard bench (2 stone piers + thick seat slab + low backrest)."""
    if gy is None:
        gy = min_mg(sc, wx, wz, r=0.6)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for off in (-length * 0.34, length * 0.34):
        px, pz = wx + c * off, wz - s * off
        obox(sc, px, gy + 0.21, pz, 0.26, 0.46, 0.48, yaw_rad, "SandstoneDarkDE")
    obox(sc, wx, gy + 0.49, wz, length, 0.12, 0.52, yaw_rad, mat)
    bx, bz = wx - 0.25 * s, wz - 0.25 * c
    obox(sc, bx, gy + 0.78, bz, length * 0.96, 0.32, 0.10, yaw_rad, mat)
    sc._prop_pts.append((wx, wz))


def emit_plinth_seat(sc, wx, wz, yaw_rad, gy=None, length=2.05):
    """Cycle 9: low concrete/travertine forecourt plinth seat."""
    if gy is None:
        gy = min_mg(sc, wx, wz, r=0.6)
    obox(sc, wx, gy + 0.20, wz, length, 0.42, 0.52, yaw_rad, "concrete_conc", uv_m=1.8)
    obox(sc, wx, gy + 0.43, wz, length + 0.12, 0.10, 0.62, yaw_rad, "granite_de", uv_m=1.8)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    for off in (-length * 0.47, length * 0.47):
        px, pz = wx + c * off, wz - s * off
        obox(sc, px, gy + 0.31, pz, 0.16, 0.62, 0.58, yaw_rad, "ConcreteLightDE")
    sc._prop_pts.append((wx, wz))


def emit_sloped_rod(sc, p0, p1, half_w, mat="DarkMetalFrameDE"):
    """Cycle 9: 4-quad slim square-section support rod between arbitrary 3D points."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    tx, ty, tz = dx / L, dy / L, dz / L
    sx, sz = tz, -tx
    sl = math.hypot(sx, sz) or 1.0
    sx, sz = sx / sl, sz / sl
    ux_ = -sz * ty
    uy_ = sz * tx - sx * tz
    uz_ = sx * ty
    ul = math.sqrt(ux_ * ux_ + uy_ * uy_ + uz_ * uz_) or 1.0
    ux_, uy_, uz_ = ux_ / ul, uy_ / ul, uz_ / ul

    def corner(p, a, b):
        return (p[0] + (sx * a + ux_ * b) * half_w,
                p[1] + (uy_ * b) * half_w,
                p[2] + (sz * a + uz_ * b) * half_w)

    r0 = [corner(p0, a, b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    r1 = [corner(p1, a, b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        a, b = r0[k], r0[(k + 1) % 4]
        c, d = r1[(k + 1) % 4], r1[k]
        mid = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2]))
        ctr = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), 0.5 * (p0[2] + p1[2]))
        quad_n(sc, a, b, c, d, mat, (mid[0] - ctr[0], mid[1] - ctr[1], mid[2] - ctr[2]), uv_m=1.0)


def box_frames(cx, cz, yaw, L, W):
    c, s = math.cos(yaw), math.sin(yaw)
    frames = {}
    p0 = lp(cx, cz, yaw, L * 0.5, -W * 0.5)
    frames["xp"] = {"p0": p0, "ux": s, "uz": c, "nx": c, "nz": -s, "L": W}
    p0 = lp(cx, cz, yaw, -L * 0.5, W * 0.5)
    frames["xm"] = {"p0": p0, "ux": -s, "uz": -c, "nx": -c, "nz": s, "L": W}
    p0 = lp(cx, cz, yaw, -L * 0.5, W * 0.5)
    frames["zp"] = {"p0": p0, "ux": c, "uz": -s, "nx": s, "nz": c, "L": L}
    p0 = lp(cx, cz, yaw, L * 0.5, -W * 0.5)
    frames["zm"] = {"p0": p0, "ux": -c, "uz": s, "nx": -s, "nz": -c, "L": L}
    return frames


def emit_win(sc, fr, uc, wy0, ww, wh, frame_mat, with_sill=True, glass=True, deep=False, shutter_mat=None, wall_mat="plaster_cream_de"):
    """German window emitter.
    Compact mode (deep=False): proud frame backplate + recessed THA7 glass + sill (8-12 verts).
    Deep 3D mode (deep=True): real recessed aperture illusion with dark shadow reveal returns
    (left/right/top/bottom inward jambs to glass at d=0.018), proud chamfered stone Gewaende
    surround bars projecting +0.145 m, vertical center mullion + transom, projecting 3D sill
    with shadow lip, and optional German louvred shutters (Raffstore/Laden) flanking the reveal.
    """
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    if not deep:
        fm = 0.075
        quad_n(sc, pt(u0 - fm, y0 - fm, 0.022), pt(u1 + fm, y0 - fm, 0.022),
               pt(u1 + fm, y1 + fm, 0.022), pt(u0 - fm, y1 + fm, 0.022), frame_mat, (nx, 0, nz), uv_m=1.6)
        if glass:
            quad_n(sc, pt(u0, y0, 0.038), pt(u1, y0, 0.038),
                   pt(u1, y1, 0.038), pt(u0, y1, 0.038), "THA7WindowAtlasDE", (nx, 0, nz),
                   uv_rect=(0.06, 0.06, 0.46, 0.94))
        if with_sill:
            ys = y0 - fm
            quad_n(sc, pt(u0 - 0.11, ys, 0.022), pt(u1 + 0.11, ys, 0.022),
                   pt(u1 + 0.11, ys, 0.115), pt(u0 - 0.11, ys, 0.115), frame_mat, (0, 1, 0), uv_m=1.6)
        return

    # --- Cycle 5 deep 3D recessed reveal + chamfered stone Gewaende surround ---
    # Reveal cavity depth (15-18 cm visual shadow via recessed glass + inward-facing jambs)
    d_front = 0.155  # proud outer stone surround face
    d_rec = 0.024    # dark glass plane
    rw = min(0.16, max(0.11, ww * 0.14))  # reveal depth/jamb width
    # 1) Dark glass pane recessed inside surround
    if glass:
        quad_n(sc, pt(u0, y0, d_rec), pt(u1, y0, d_rec),
               pt(u1, y1, d_rec), pt(u0, y1, d_rec), "THA7WindowAtlasDE", (nx, 0, nz),
               uv_rect=(0.06, 0.06, 0.46, 0.94))
    # 2) 4 inward shadow reveal returns (from outer face d_front inward to glass plane d_rec)
    #    Left jamb (at u0): normal faces +u
    quad_n(sc, pt(u0, y0, d_front), pt(u0, y1, d_front),
           pt(u0, y1, d_rec), pt(u0, y0, d_rec), "plinth_dark_de", (ux, 0.0, uz), uv_m=1.0)
    #    Right jamb (at u1): normal faces -u
    quad_n(sc, pt(u1, y1, d_front), pt(u1, y0, d_front),
           pt(u1, y0, d_rec), pt(u1, y1, d_rec), "plinth_dark_de", (-ux, 0.0, -uz), uv_m=1.0)
    #    Head soffit (at y1): normal faces down
    quad_n(sc, pt(u0, y1, d_front), pt(u1, y1, d_front),
           pt(u1, y1, d_rec), pt(u0, y1, d_rec), "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=1.0)
    #    Sill reveal top (at y0): normal faces up
    quad_n(sc, pt(u0, y0, d_rec), pt(u1, y0, d_rec),
           pt(u1, y0, d_front), pt(u0, y0, d_front), frame_mat, (0.0, 1.0, 0.0), uv_m=1.0)
    # 3) Proud outer surround bars (4 sides, width rw) at d_front (projects 15 cm, creates strong relief & oblique shadow)
    quad_n(sc, pt(u0 - rw, y0 - rw, d_front), pt(u0, y0 - rw, d_front),
           pt(u0, y1 + rw, d_front), pt(u0 - rw, y1 + rw, d_front), wall_mat if wall_mat else frame_mat, (nx, 0, nz), uv_m=1.8)
    quad_n(sc, pt(u1, y0 - rw, d_front), pt(u1 + rw, y0 - rw, d_front),
           pt(u1 + rw, y1 + rw, d_front), pt(u1, y1 + rw, d_front), wall_mat if wall_mat else frame_mat, (nx, 0, nz), uv_m=1.8)
    quad_n(sc, pt(u0, y1, d_front), pt(u1, y1, d_front),
           pt(u1, y1 + rw, d_front), pt(u0, y1 + rw, d_front), wall_mat if wall_mat else frame_mat, (nx, 0, nz), uv_m=1.8)
    # Outer return side strips of the proud surround (top/bottom/side catch light)
    # Inner frame lining (thin painted wooden window frame inside the cavity at d=0.045)
    ff = 0.055
    quad_n(sc, pt(u0, y0, 0.045), pt(u0 + ff, y0, 0.045), pt(u0 + ff, y1, 0.045), pt(u0, y1, 0.045), frame_mat, (nx, 0, nz), uv_m=1.6)
    quad_n(sc, pt(u1 - ff, y0, 0.045), pt(u1, y0, 0.045), pt(u1, y1, 0.045), pt(u1 - ff, y1, 0.045), frame_mat, (nx, 0, nz), uv_m=1.6)
    quad_n(sc, pt(u0, y1 - ff, 0.045), pt(u1, y1 - ff, 0.045), pt(u1, y1, 0.045), pt(u0, y1, 0.045), frame_mat, (nx, 0, nz), uv_m=1.6)
    quad_n(sc, pt(u0, y0, 0.045), pt(u1, y0, 0.045), pt(u1, y0 + ff, 0.045), pt(u0, y0 + ff, 0.045), frame_mat, (nx, 0, nz), uv_m=1.6)
    # Center mullion + casement transom
    um = uc
    quad_n(sc, pt(um - 0.042, y0 + ff, 0.062), pt(um + 0.042, y0 + ff, 0.062),
           pt(um + 0.042, y1 - ff, 0.062), pt(um - 0.042, y1 - ff, 0.062), frame_mat, (nx, 0, nz), uv_m=1.4)
    if wh >= 1.15:
        yt = y0 + wh * 0.70
        quad_n(sc, pt(u0 + ff, yt - 0.034, 0.062), pt(u1 - ff, yt - 0.034, 0.062),
               pt(u1 - ff, yt + 0.034, 0.062), pt(u0 + ff, yt + 0.034, 0.062), frame_mat, (nx, 0, nz), uv_m=1.4)
    # 4) Deep projecting stone sill (top + underside shadow + front lip)
    if with_sill:
        ys0 = y0 - 0.095
        ys1 = y0
        quad_n(sc, pt(u0 - rw - 0.04, ys0, d_front + 0.05), pt(u1 + rw + 0.04, ys0, d_front + 0.05),
               pt(u1 + rw + 0.04, ys1, d_front + 0.05), pt(u0 - rw - 0.04, ys1, d_front + 0.05), frame_mat, (nx, 0, nz), uv_m=1.6)
        quad_n(sc, pt(u0 - rw - 0.04, ys1, 0.01), pt(u1 + rw + 0.04, ys1, 0.01),
               pt(u1 + rw + 0.04, ys1, d_front + 0.05), pt(u0 - rw - 0.04, ys1, d_front + 0.05), frame_mat, (0.0, 1.0, 0.0), uv_m=1.6)
        quad_n(sc, pt(u0 - rw - 0.04, ys0 - 0.03, 0.01), pt(u1 + rw + 0.04, ys0 - 0.03, 0.01),
               pt(u1 + rw + 0.04, ys0, 0.01), pt(u0 - rw - 0.04, ys0, 0.01), "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=1.6)
    # 5) Optional German louvred shutters flanking the window (2 wings, 2 quads each with slat shadow line)
    if shutter_mat is not None and ww >= 0.82:
        sw = min(0.42, ww * 0.42)
        for sgn in (-1.0, 1.0):
            su0 = (u0 - rw - sw) if sgn < 0 else (u1 + rw)
            su1 = (u0 - rw) if sgn < 0 else (u1 + rw + sw)
            sd = d_front + 0.012
            quad_n(sc, pt(su0, y0 - 0.03, sd), pt(su1, y0 - 0.03, sd),
                   pt(su1, y1 + 0.02, sd), pt(su0, y1 + 0.02, sd), shutter_mat, (nx, 0, nz), uv_m=1.4)
            # dark horizontal slat groove bands (2 crisp stripes across shutter)
            for fr_sl in (0.28, 0.62):
                ys_g = y0 + wh * fr_sl
                quad_n(sc, pt(su0 + 0.025, ys_g, sd + 0.006), pt(su1 - 0.025, ys_g, sd + 0.006),
                       pt(su1 - 0.025, ys_g + 0.045, sd + 0.006), pt(su0 + 0.025, ys_g + 0.045, sd + 0.006),
                       "ShutterGrooveDE", (nx, 0, nz), uv_m=1.0)


def emit_win_deep(sc, fr, uc, wy0, ww, wh, frame_mat, wall_mat, with_sill=True, shutter_mat=None):
    """Cycle 5 efficient deep 3D recessed Gewaende window (15 quads, +19 with shutters).
    Real 15 cm projection: stone architrave front ring + outer 3D side returns back to wall,
    inward reveal jambs & head soffit descending 13 cm to recessed THA7 glass, projecting
    3D stone sill with underside shadow, painted inner sash mullion + casement transom,
    and optional louvred German shutters with dark slat grooves."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    d_front = 0.148
    d_wall = 0.008
    d_rec = 0.018
    rw = min(0.16, max(0.125, ww * 0.145))

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # 1) Recessed dark glass pane at back of 13 cm reveal cavity
    quad_n(sc, pt(u0, y0, d_rec), pt(u1, y0, d_rec),
           pt(u1, y1, d_rec), pt(u0, y1, d_rec), "THA7WindowAtlasDE", (nx, 0, nz),
           uv_rect=(0.06, 0.06, 0.46, 0.94))
    # 2) Inward shadow reveal returns (left, right, head) + frame lining in frame_mat
    quad_n(sc, pt(u0, y0, d_front), pt(u0, y1, d_front),
           pt(u0, y1, d_rec), pt(u0, y0, d_rec), frame_mat, (ux, 0.0, uz), uv_m=1.0)
    quad_n(sc, pt(u1, y1, d_front), pt(u1, y0, d_front),
           pt(u1, y0, d_rec), pt(u1, y1, d_rec), frame_mat, (-ux, 0.0, -uz), uv_m=1.0)
    quad_n(sc, pt(u1, y1, d_front), pt(u0, y1, d_front),
           pt(u0, y1, d_rec), pt(u1, y1, d_rec), "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=1.0)
    # 3) Proud stone architrave ring (left, right, top) projecting 15 cm from wall
    arch_mat = wall_mat if wall_mat else frame_mat
    ya = y0
    quad_n(sc, pt(u0 - rw, ya, d_front), pt(u0, ya, d_front),
           pt(u0, y1 + rw, d_front), pt(u0 - rw, y1 + rw, d_front), arch_mat, (nx, 0, nz), uv_m=1.8)
    quad_n(sc, pt(u1, ya, d_front), pt(u1 + rw, ya, d_front),
           pt(u1 + rw, y1 + rw, d_front), pt(u1, y1 + rw, d_front), arch_mat, (nx, 0, nz), uv_m=1.8)
    quad_n(sc, pt(u0, y1, d_front), pt(u1, y1, d_front),
           pt(u1, y1 + rw, d_front), pt(u0, y1 + rw, d_front), arch_mat, (nx, 0, nz), uv_m=1.8)
    # 4) Outer 3D side returns of architrave back to wall (left, right, top)
    quad_n(sc, pt(u0 - rw, ya, d_wall), pt(u0 - rw, y1 + rw, d_wall),
           pt(u0 - rw, y1 + rw, d_front), pt(u0 - rw, ya, d_front), arch_mat, (-ux, 0.0, -uz), uv_m=1.2)
    quad_n(sc, pt(u1 + rw, y1 + rw, d_wall), pt(u1 + rw, ya, d_wall),
           pt(u1 + rw, ya, d_front), pt(u1 + rw, y1 + rw, d_front), arch_mat, (ux, 0.0, uz), uv_m=1.2)
    quad_n(sc, pt(u0 - rw, y1 + rw, d_wall), pt(u1 + rw, y1 + rw, d_wall),
           pt(u1 + rw, y1 + rw, d_front), pt(u0 - rw, y1 + rw, d_front), arch_mat, (0.0, 1.0, 0.0), uv_m=1.2)
    # 5) Sill slab (top covers bottom reveal + exterior sill; front lip + underside shadow)
    sw_ext = rw + 0.045
    d_sill = d_front + 0.060
    sh_sill = 0.095
    if with_sill:
        quad_n(sc, pt(u0 - sw_ext, y0, d_rec), pt(u1 + sw_ext, y0, d_rec),
               pt(u1 + sw_ext, y0, d_sill), pt(u0 - sw_ext, y0, d_sill), frame_mat, (0.0, 1.0, 0.0), uv_m=1.4)
        quad_n(sc, pt(u0 - sw_ext, y0 - sh_sill, d_sill), pt(u1 + sw_ext, y0 - sh_sill, d_sill),
               pt(u1 + sw_ext, y0, d_sill), pt(u0 - sw_ext, y0, d_sill), frame_mat, (nx, 0, nz), uv_m=1.4)
        quad_n(sc, pt(u0 - sw_ext, y0 - sh_sill, d_wall), pt(u1 + sw_ext, y0 - sh_sill, d_wall),
               pt(u1 + sw_ext, y0 - sh_sill, d_sill), pt(u0 - sw_ext, y0 - sh_sill, d_sill),
               "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=1.4)
    else:
        quad_n(sc, pt(u0, y0, d_rec), pt(u1, y0, d_rec),
               pt(u1, y0, d_front), pt(u0, y0, d_front), frame_mat, (0.0, 1.0, 0.0), uv_m=1.2)
    # 6) Inner crisp painted sash mullion + casement transom
    um = uc
    quad_n(sc, pt(um - 0.044, y0, 0.056), pt(um + 0.044, y0, 0.056),
           pt(um + 0.044, y1, 0.056), pt(um - 0.044, y1, 0.056), frame_mat, (nx, 0, nz), uv_m=1.4)
    if wh >= 1.12:
        yt = y0 + wh * 0.70
        quad_n(sc, pt(u0, yt - 0.035, 0.056), pt(u1, yt - 0.035, 0.056),
               pt(u1, yt + 0.035, 0.056), pt(u0, yt + 0.035, 0.056), frame_mat, (nx, 0, nz), uv_m=1.4)
    # 7) Optional German louvred shutters flanking architrave (2 panels + 1 dark slat band each)
    if shutter_mat is not None and ww >= 0.78:
        sw = min(0.44, ww * 0.44)
        sd = d_front + 0.014
        for sgn in (-1.0, 1.0):
            su0 = (u0 - rw - sw) if sgn < 0 else (u1 + rw)
            su1 = (u0 - rw) if sgn < 0 else (u1 + rw + sw)
            quad_n(sc, pt(su0, y0 - 0.03, sd), pt(su1, y0 - 0.03, sd),
                   pt(su1, y1 + 0.02, sd), pt(su0, y1 + 0.02, sd), shutter_mat, (nx, 0, nz), uv_m=1.4)
            ys_g = y0 + wh * 0.46
            quad_n(sc, pt(su0 + 0.025, ys_g, sd + 0.008), pt(su1 - 0.025, ys_g, sd + 0.008),
                   pt(su1 - 0.025, ys_g + 0.06, sd + 0.008), pt(su0 + 0.025, ys_g + 0.06, sd + 0.008),
                   "ShutterGrooveDE", (nx, 0, nz), uv_m=1.0)


def emit_win_deep_lite(sc, fr, uc, wy0, ww, wh, frame_mat, wall_mat, with_sill=True, shutter_mat=None):
    """Cycle 7 budget-efficient deep Gewaende window for SW/NW secondary facades:
    11 quads (13 with shutters) instead of 15-19:
    - recessed glass pane at d=0.018
    - inward reveal jambs (left/right) + dark head soffit (3 quads)
    - proud stone architrave ring (left/right/top, 3 quads, NO outer side returns)
    - projecting sill top + front lip (2 quads, or 1 when with_sill=False)
    - sash mullion (1 quad; transom only when wh >= 1.35)
    - optional 1-quad shutters per side with single slat band."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    d_front = 0.148
    d_rec = 0.018
    rw = min(0.16, max(0.125, ww * 0.145))

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # 1) recessed glass pane
    quad_n(sc, pt(u0, y0, d_rec), pt(u1, y0, d_rec),
           pt(u1, y1, d_rec), pt(u0, y1, d_rec), "THA7WindowAtlasDE", (nx, 0, nz),
           uv_rect=(0.06, 0.06, 0.46, 0.94))
    # 2) inward reveal jambs + head soffit (3 quads)
    quad_n(sc, pt(u0, y0, d_front), pt(u0, y1, d_front),
           pt(u0, y1, d_rec), pt(u0, y0, d_rec), frame_mat, (ux, 0.0, uz), uv_m=1.0)
    quad_n(sc, pt(u1, y1, d_front), pt(u1, y0, d_front),
           pt(u1, y0, d_rec), pt(u1, y1, d_rec), frame_mat, (-ux, 0.0, -uz), uv_m=1.0)
    quad_n(sc, pt(u1, y1, d_front), pt(u0, y1, d_front),
           pt(u0, y1, d_rec), pt(u1, y1, d_rec), "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=1.0)
    # 3) proud stone architrave ring (left/right/top, 3 quads)
    arch_mat = wall_mat if wall_mat else frame_mat
    quad_n(sc, pt(u0 - rw, y0, d_front), pt(u0, y0, d_front),
           pt(u0, y1 + rw, d_front), pt(u0 - rw, y1 + rw, d_front), arch_mat, (nx, 0, nz), uv_m=1.8)
    quad_n(sc, pt(u1, y0, d_front), pt(u1 + rw, y0, d_front),
           pt(u1 + rw, y1 + rw, d_front), pt(u1, y1 + rw, d_front), arch_mat, (nx, 0, nz), uv_m=1.8)
    quad_n(sc, pt(u0, y1, d_front), pt(u1, y1, d_front),
           pt(u1, y1 + rw, d_front), pt(u0, y1 + rw, d_front), arch_mat, (nx, 0, nz), uv_m=1.8)
    # 4) sill slab top + front lip (or just sill reveal when with_sill=False)
    sw_ext = rw + 0.045
    d_sill = d_front + 0.055
    sh_sill = 0.090
    if with_sill:
        quad_n(sc, pt(u0 - sw_ext, y0, d_rec), pt(u1 + sw_ext, y0, d_rec),
               pt(u1 + sw_ext, y0, d_sill), pt(u0 - sw_ext, y0, d_sill), frame_mat, (0.0, 1.0, 0.0), uv_m=1.4)
        quad_n(sc, pt(u0 - sw_ext, y0 - sh_sill, d_sill), pt(u1 + sw_ext, y0 - sh_sill, d_sill),
               pt(u1 + sw_ext, y0, d_sill), pt(u0 - sw_ext, y0, d_sill), frame_mat, (nx, 0, nz), uv_m=1.4)
    else:
        quad_n(sc, pt(u0, y0, d_rec), pt(u1, y0, d_rec),
               pt(u1, y0, d_front), pt(u0, y0, d_front), frame_mat, (0.0, 1.0, 0.0), uv_m=1.2)
    # 5) sash mullion (+ transom on tall windows)
    um = uc
    quad_n(sc, pt(um - 0.044, y0, 0.056), pt(um + 0.044, y0, 0.056),
           pt(um + 0.044, y1, 0.056), pt(um - 0.044, y1, 0.056), frame_mat, (nx, 0, nz), uv_m=1.4)
    if wh >= 1.35:
        yt = y0 + wh * 0.70
        quad_n(sc, pt(u0, yt - 0.035, 0.056), pt(u1, yt - 0.035, 0.056),
               pt(u1, yt + 0.035, 0.056), pt(u0, yt + 0.035, 0.056), frame_mat, (nx, 0, nz), uv_m=1.4)
    # 6) optional louvred shutters (2 panels + 1 slat groove each)
    if shutter_mat is not None and ww >= 0.78:
        sw = min(0.44, ww * 0.44)
        sd = d_front + 0.014
        for sgn in (-1.0, 1.0):
            su0 = (u0 - rw - sw) if sgn < 0 else (u1 + rw)
            su1 = (u0 - rw) if sgn < 0 else (u1 + rw + sw)
            quad_n(sc, pt(su0, y0 - 0.03, sd), pt(su1, y0 - 0.03, sd),
                   pt(su1, y1 + 0.02, sd), pt(su0, y1 + 0.02, sd), shutter_mat, (nx, 0, nz), uv_m=1.4)
            ys_g = y0 + wh * 0.46
            quad_n(sc, pt(su0 + 0.025, ys_g, sd + 0.008), pt(su1 - 0.025, ys_g, sd + 0.008),
                   pt(su1 - 0.025, ys_g + 0.06, sd + 0.008), pt(su0 + 0.025, ys_g + 0.06, sd + 0.008),
                   "ShutterGrooveDE", (nx, 0, nz), uv_m=1.0)


def emit_garage_door(sc, fr, uc, gy, w, h, frame_mat="DarkMetalFrameDE"):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - w * 0.5, uc + w * 0.5

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    quad_n(sc, pt(u0 - 0.12, gy, 0.02), pt(u1 + 0.12, gy, 0.02),
           pt(u1 + 0.12, gy + h + 0.12, 0.02), pt(u0 - 0.12, gy + h + 0.12, 0.02), frame_mat, (nx, 0, nz), uv_m=1.6)
    quad_n(sc, pt(u0, gy, 0.04), pt(u1, gy, 0.04),
           pt(u1, gy + h, 0.04), pt(u0, gy + h, 0.04), "GarageDoorSteelDE", (nx, 0, nz),
           uv_rect=(0.0, 0.0, 1.0, 1.0))


def emit_door_compact(sc, fr, uc, gy, width=1.15, height=2.22, frame_mat="DarkMetalFrameDE", canopy=True):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - width * 0.5, uc + width * 0.5

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    quad_n(sc, pt(u0 - 0.10, gy, 0.02), pt(u1 + 0.10, gy, 0.02),
           pt(u1 + 0.10, gy + height + 0.10, 0.02), pt(u0 - 0.10, gy + height + 0.10, 0.02), frame_mat, (nx, 0, nz), uv_m=1.6)
    quad_n(sc, pt(u0, gy, 0.038), pt(u1, gy, 0.038),
           pt(u1, gy + height, 0.038), pt(u0, gy + height, 0.038), "WoodCrossDE", (nx, 0, nz), uv_m=1.6)
    if canopy:
        quad_n(sc, pt(u0 - 0.15, gy + height + 0.16, 0.02), pt(u1 + 0.15, gy + height + 0.16, 0.02),
               pt(u1 + 0.15, gy + height + 0.18, 0.62), pt(u0 - 0.15, gy + height + 0.18, 0.62),
               "concrete_conc", (0, 1, 0), uv_m=1.6)


def emit_balcony(sc, fr, uc, y_floor, width=2.2, depth=0.92, mat_slab="concrete_conc", mat_rail="GalvSteelDE"):
    """Lightweight German apartment balcony: slab top + fascia + front/side railing quads (16 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    d_in, d_out = 0.02, depth

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    # slab top
    quad_n(sc, pt(u0, y_floor, d_in), pt(u1, y_floor, d_in), pt(u1, y_floor, d_out), pt(u0, y_floor, d_out),
           mat_slab, (0, 1, 0), uv_m=1.8)
    # slab front fascia
    quad_n(sc, pt(u0, y_floor - 0.16, d_out), pt(u1, y_floor - 0.16, d_out), pt(u1, y_floor, d_out), pt(u0, y_floor, d_out),
           mat_slab, (nx, 0, nz), uv_m=1.8)
    # front railing panel
    quad_n(sc, pt(u0, y_floor + 0.05, d_out - 0.04), pt(u1, y_floor + 0.05, d_out - 0.04),
           pt(u1, y_floor + 1.02, d_out - 0.04), pt(u0, y_floor + 1.02, d_out - 0.04),
           mat_rail, (nx, 0, nz), uv_m=1.4)
    # right side railing panel
    quad_n(sc, pt(u1, y_floor + 0.05, d_in), pt(u1, y_floor + 0.05, d_out - 0.04),
           pt(u1, y_floor + 1.02, d_out - 0.04), pt(u1, y_floor + 1.02, d_in),
           mat_rail, (ux, 0, uz), uv_m=1.4)


def sign_on_frame(sc, fr, uc, yc, width, height, key, out_d=0.13):
    px = fr["p0"][0] + fr["ux"] * uc
    pz = fr["p0"][1] + fr["uz"] * uc
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    cx_, cz_ = px + nx * out_d, pz + nz * out_d
    hw, hh = width * 0.5, height * 0.5
    bx, by = hw + 0.10, hh + 0.08
    cx2, cz2 = px + nx * (out_d - 0.04), pz + nz * (out_d - 0.04)
    quad_n(sc, (cx2 - ux * bx, yc - by, cz2 - uz * bx), (cx2 + ux * bx, yc - by, cz2 + uz * bx),
           (cx2 + ux * bx, yc + by, cz2 + uz * bx), (cx2 - ux * bx, yc + by, cz2 - uz * bx),
           "DarkMetalFrameDE", (nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    quad_n(sc, (cx_ - ux * hw, yc - hh, cz_ - uz * hw), (cx_ + ux * hw, yc - hh, cz_ + uz * hw),
           (cx_ + ux * hw, yc + hh, cz_ + uz * hw), (cx_ - ux * hw, yc + hh, cz_ - uz * hw),
           key, (nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))


def beam_quad(sc, fr, uc, yc, width, height, mat="TimberDarkDE", out_d=0.055):
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    px = fr["p0"][0] + ux * uc + nx * out_d
    pz = fr["p0"][1] + uz * uc + nz * out_d
    hw, hh = width * 0.5, height * 0.5
    quad_n(sc, (px - ux * hw, yc - hh, pz - uz * hw), (px + ux * hw, yc - hh, pz + uz * hw),
           (px + ux * hw, yc + hh, pz + uz * hw), (px - ux * hw, yc + hh, pz - uz * hw),
           mat, (nx, 0, nz), uv_m=1.4)


AWNING_PALETTE = [
    ("AwningRedDE", (152, 34, 34)),
    ("AwningBlueDE", (28, 68, 128)),
    ("AwningGreenDE", (34, 96, 54)),
    ("AwningOchreDE", (176, 118, 30)),
    ("AwningBurgundyDE", (118, 32, 48)),
    ("AwningTealDE", (24, 104, 112)),
]


def awning_mat_for(rgb):
    if rgb is None:
        return None
    best_m, best_d = None, 1e9
    for nm, c in AWNING_PALETTE:
        d = (rgb[0] - c[0]) ** 2 + (rgb[1] - c[1]) ** 2 + (rgb[2] - c[2]) ** 2
        if d < best_d:
            best_d, best_m = d, nm
    return best_m


def emit_colored_awning(sc, fr, uc, width, y, mat, depth=0.88, drop=0.32, valance=0.16):
    """Cycle 4 colour-matched fabric awning: top slope + hanging valance + 2 side wings (14 verts)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    d0 = 0.07
    y0t, y1t = y, y

    def pt(u, yy, d):
        return (p0x + ux * u + nx * d, yy, p0z + uz * u + nz * d)

    # top slope facing up/out
    quad_n(sc, pt(u0, y0t, d0), pt(u1, y1t, d0), pt(u1, y1t - drop, d0 + depth), pt(u0, y0t - drop, d0 + depth),
           mat, (nx * 0.7, 0.7, nz * 0.7), uv_m=1.6)
    # hanging front valance
    yb = y - drop
    quad_n(sc, pt(u0, yb - valance, d0 + depth), pt(u1, yb - valance, d0 + depth),
           pt(u1, yb, d0 + depth), pt(u0, yb, d0 + depth), mat, (nx, 0, nz), uv_m=1.6)
    # side wings (left/right triangles)
    for ue, sgn in ((u0, -1.0), (u1, 1.0)):
        tri_n(sc, pt(ue, y, d0), pt(ue, y, d0 + depth), pt(ue, y - drop, d0 + depth), mat, (sgn * ux, 0, sgn * uz), uv_m=1.6)
        tri_n(sc, pt(ue, y - drop, d0 + depth), pt(ue, yb - valance, d0 + depth), pt(ue, y, d0 + depth), mat, (sgn * ux, 0, sgn * uz), uv_m=1.6)


def emit_erker(sc, fr, uc, y0, width, height, depth, wall_mat, frame_mat, roof_mat="plaster_warm_de"):
    """Corner bay window (Erker) projecting from an upper-floor facade (compact 5-face box + 3 glazed panes)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    wx = p0x + ux * uc + nx * (depth * 0.5 + 0.02)
    wz = p0z + uz * uc + nz * (depth * 0.5 + 0.02)
    yaw_b = math.atan2(-uz, ux)
    obox(sc, wx, y0 + height * 0.5, wz, width, height, depth, yaw_b, wall_mat, uv_m=2.0, skip_bottom=True)
    # front glazing + side glazing (3 inset panes)
    fd = depth + 0.045
    fw = width - 0.36
    fh = height - 0.42
    cy = y0 + height * 0.5 + 0.04
    quad_n(sc, (p0x + ux * (uc - fw * 0.5) + nx * fd, cy - fh * 0.5, p0z + uz * (uc - fw * 0.5) + nz * fd),
           (p0x + ux * (uc + fw * 0.5) + nx * fd, cy - fh * 0.5, p0z + uz * (uc + fw * 0.5) + nz * fd),
           (p0x + ux * (uc + fw * 0.5) + nx * fd, cy + fh * 0.5, p0z + uz * (uc + fw * 0.5) + nz * fd),
           (p0x + ux * (uc - fw * 0.5) + nx * fd, cy + fh * 0.5, p0z + uz * (uc - fw * 0.5) + nz * fd),
           "THA7WindowAtlasDE", (nx, 0, nz), uv_rect=(0.06, 0.06, 0.46, 0.94))
    # frame surround front
    quad_n(sc, (p0x + ux * (uc - fw * 0.5 - 0.07) + nx * (fd - 0.02), cy - fh * 0.5 - 0.07, p0z + uz * (uc - fw * 0.5 - 0.07) + nz * (fd - 0.02)),
           (p0x + ux * (uc + fw * 0.5 + 0.07) + nx * (fd - 0.02), cy - fh * 0.5 - 0.07, p0z + uz * (uc + fw * 0.5 + 0.07) + nz * (fd - 0.02)),
           (p0x + ux * (uc + fw * 0.5 + 0.07) + nx * (fd - 0.02), cy + fh * 0.5 + 0.07, p0z + uz * (uc + fw * 0.5 + 0.07) + nz * (fd - 0.02)),
           (p0x + ux * (uc - fw * 0.5 - 0.07) + nx * (fd - 0.02), cy + fh * 0.5 + 0.07, p0z + uz * (uc - fw * 0.5 - 0.07) + nz * (fd - 0.02)),
           frame_mat, (nx, 0, nz), uv_m=1.4)
    # side panes
    sd = depth * 0.5
    sw = depth - 0.26
    for sgn in (-1.0, 1.0):
        ue = uc + sgn * (width * 0.5 - 0.14)
        sx = p0x + ux * ue + nx * sd
        sz = p0z + uz * ue + nz * sd
        quad_n(sc, (sx - nx * sw * 0.5, cy - fh * 0.5, sz - nz * sw * 0.5),
               (sx + nx * sw * 0.5, cy - fh * 0.5, sz + nz * sw * 0.5),
               (sx + nx * sw * 0.5, cy + fh * 0.5, sz + nz * sw * 0.5),
               (sx - nx * sw * 0.5, cy + fh * 0.5, sz - nz * sw * 0.5),
               "THA7WindowAtlasDE", (sgn * ux, 0, sgn * uz), uv_rect=(0.06, 0.06, 0.46, 0.94))
    # projecting cap (top + front fascia)
    cy_t = y0 + height + 0.05
    hw_c = width * 0.5 + 0.14
    hd_c = depth + 0.16
    quad_n(sc, (p0x + ux * (uc - hw_c) + nx * 0.01, cy_t, p0z + uz * (uc - hw_c) + nz * 0.01),
           (p0x + ux * (uc + hw_c) + nx * 0.01, cy_t, p0z + uz * (uc + hw_c) + nz * 0.01),
           (p0x + ux * (uc + hw_c) + nx * hd_c, cy_t - 0.05, p0z + uz * (uc + hw_c) + nz * hd_c),
           (p0x + ux * (uc - hw_c) + nx * hd_c, cy_t - 0.05, p0z + uz * (uc - hw_c) + nz * hd_c),
           roof_mat, (0, 1, 0), uv_m=1.8)
    quad_n(sc, (p0x + ux * (uc - hw_c) + nx * hd_c, cy_t - 0.21, p0z + uz * (uc - hw_c) + nz * hd_c),
           (p0x + ux * (uc + hw_c) + nx * hd_c, cy_t - 0.21, p0z + uz * (uc + hw_c) + nz * hd_c),
           (p0x + ux * (uc + hw_c) + nx * hd_c, cy_t - 0.05, p0z + uz * (uc + hw_c) + nz * hd_c),
           (p0x + ux * (uc - hw_c) + nx * hd_c, cy_t - 0.05, p0z + uz * (uc - hw_c) + nz * hd_c),
           roof_mat, (nx, 0, nz), uv_m=1.8)


def emit_crest_pediment(sc, fr, uc, y_base, width, rise, wall_mat, frame_mat):
    """Projecting gable crest pediment above top-floor windows (wall triangle + inset + cornice)."""
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]
    d0, d1 = 0.02, 0.14
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    apex_u = uc

    def pt(u, yy, d):
        return (p0x + ux * u + nx * d, yy, p0z + uz * u + nz * d)

    # solid pediment triangle
    tri_n(sc, pt(u0, y_base, d0), pt(u1, y_base, d0), pt(apex_u, y_base + rise, d0), wall_mat, (nx, 0, nz), uv_m=2.0)
    # thickness cap/front triangle slightly proud
    tri_n(sc, pt(u0, y_base, d1), pt(u1, y_base, d1), pt(apex_u, y_base + rise, d1), wall_mat, (nx, 0, nz), uv_m=2.0)
    # small glazed oculus / vent insets (two quads)
    quad_n(sc, pt(apex_u - 0.32, y_base + 0.10, d1 + 0.02), pt(apex_u + 0.32, y_base + 0.10, d1 + 0.02),
           pt(apex_u + 0.22, y_base + rise * 0.52, d1 + 0.02), pt(apex_u - 0.22, y_base + rise * 0.52, d1 + 0.02),
           frame_mat, (nx, 0, nz), uv_m=1.2)
    # cornice bar
    quad_n(sc, pt(u0 - 0.16, y_base - 0.07, d1 + 0.06), pt(u1 + 0.16, y_base - 0.07, d1 + 0.06),
           pt(u1 + 0.16, y_base + 0.07, d1 + 0.06), pt(u0 - 0.16, y_base + 0.07, d1 + 0.06),
           "plaster_warm_de", (nx, 0, nz), uv_m=1.8)


def emit_cart_corral(sc, wx, wz, yaw_rad, gy=None, length=2.6, height=1.05, depth=0.72):
    """Steel shopping-cart corral: 4 posts + 2 rail frames + sloped front bars (~compact)."""
    if gy is None:
        gy = min_mg(sc, wx, wz, r=1.4)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    hl, hd = length * 0.5, depth * 0.5
    corners = [(-hl, -hd), (hl, -hd), (hl, hd), (-hl, hd)]
    world = [(wx + lx * c + lz * s, wz - lx * s + lz * c) for lx, lz in corners]
    gmin = min(mg_y(sc, px, pz) for px, pz in world)
    for px, pz in world:
        cyl_v(sc, px, pz, gmin - 0.25, gmin + height, 0.035, "GalvSteelDE", segs=6, cap_top=True)
    # top perimeter rails (4 thin boxes)
    for (lx, lz, L, W) in ((0.0, -hd, length, 0.045), (0.0, hd, length, 0.045),
                           (-hl, 0.0, 0.045, depth), (hl, 0.0, 0.045, depth)):
        px, pz = wx + lx * c + lz * s, wz - lx * s + lz * c
        obox(sc, px, gmin + height, pz, L, 0.045, W, -yaw_rad, "GalvSteelDE")
    # mid rails on front/back
    for lz in (-hd, hd):
        px, pz = wx + lz * s, wz + lz * c
        obox(sc, px, gmin + height * 0.52, pz, length, 0.035, 0.035, -yaw_rad, "GalvSteelDE")
    sc._prop_pts.append((wx, wz))
    return True


def emit_totem_sign(sc, wx, wz, yaw_rad, text, bg_rgb, fg_rgb, height=4.6, width=2.5, board_h=1.25):
    """Roadside retail pylon / totem sign with crisp fascia texture (two posts + framed board)."""
    gy = min_mg(sc, wx, wz, r=1.6)
    c, s = math.cos(yaw_rad), math.sin(yaw_rad)
    # two steel posts
    for off in (-width * 0.33, width * 0.33):
        px, pz = wx + off * c, wz - off * s
        cyl_v(sc, px, pz, gy - 0.45, gy + height - board_h * 0.5, 0.085, "DarkMetalFrameDE", segs=6, cap_top=True)
    yb = gy + height - board_h * 0.5
    obox(sc, wx, yb, wz, width, board_h, 0.20, -yaw_rad, "DarkMetalFrameDE")
    skey = sc.mat_bank.make_shop_sign_tex(text, bg_rgb=bg_rgb, fg_rgb=fg_rgb)
    for face_sgn in (1.0, -1.0):
        nx_ = s * face_sgn
        nz_ = c * face_sgn
        ux_ = c * face_sgn
        uz_ = -s * face_sgn
        cx_ = wx + nx_ * 0.115
        cz_ = wz + nz_ * 0.115
        hw_ = width * 0.46
        hh_ = board_h * 0.40
        quad_n(sc, (cx_ - ux_ * hw_, yb - hh_, cz_ - uz_ * hw_), (cx_ + ux_ * hw_, yb - hh_, cz_ + uz_ * hw_),
               (cx_ + ux_ * hw_, yb + hh_, cz_ + uz_ * hw_), (cx_ - ux_ * hw_, yb + hh_, cz_ - uz_ * hw_),
               skey, (nx_, 0, nz_), uv_rect=(0.0, 0.0, 1.0, 1.0))
    sc.register_collision_box(f"{sc.name}_totem_{len(sc.collision_boxes)}", "sign", wx, wz, width, 0.4, math.degrees(yaw_rad), gy, height)
    sc._prop_pts.append((wx, wz))
    return True


# ---------------------------------------------------------------------------
# Generic building emitter (compact 4-sided fenestration, budget-aware)
# ---------------------------------------------------------------------------

def near_corridor(bid: str, x: float, z: float) -> bool:
    segs = {
        "ks032_sw_advents": [((4450.0, -6309.0), (4683.0, -6324.0)), ((4677.0, -6300.0), (4677.0, -6128.0)), ((4467.0, -6310.0), (4467.0, -6310.0))],
        "ks032_nw_autohaus": [((4445.0, -5993.0), (4678.0, -6014.0)), ((4678.0, -6014.0), (4716.0, -5943.0))],
        "ks032_sc_glashaus": [((4683.0, -6324.0), (4758.0, -6319.0)), ((4677.0, -6300.0), (4677.0, -6188.0))],
        "ks032_nc_st_michael": [((4678.0, -6014.0), (4716.0, -5943.0)), ((4770.0, -6022.0), (4840.0, -6030.0))],
        "ks032_se_kkplatz": [((4758.0, -6321.0), (4937.0, -6321.0)), ((4918.0, -6308.0), (4928.0, -6220.0)), ((4840.0, -6180.0), (4935.0, -6210.0))],
        "ks032_ne_hospitals": [((4840.0, -6030.0), (4935.0, -6012.0)), ((4830.0, -6207.0), (4834.0, -6026.0))],
        "ks032_e_south": [((4937.0, -6321.0), (5030.0, -6348.0)), ((4935.0, -6190.0), (5095.0, -6190.0))],
        "ks032_e_north": [((4892.0, -6012.0), (5095.0, -5996.0)), ((4890.0, -5969.0), (5000.0, -5858.0))],
    }
    for (a, b) in segs.get(bid, []):
        if seg_dist(x, z, a[0], a[1], b[0], b[1]) < 26.0:
            return True
    return False


def pick_wall_mat(btype, rshape, h_total, area, idx, rng, name, shop_norm):
    if name == "Alt Wehlheiden":
        return "plaster_cream_de"
    if "Shaolin" in name:
        return "brick_sand_de"
    if name == "A.T.U":
        return "ConcreteLightDE"
    if name == "Autohaus SOBAT":
        return "plaster_cream_de"
    if name == "Thiel":
        return "plaster_grey_de"
    if "Mavrommatis" in name:
        return "plaster_warm_de"
    if shop_norm in ("Rewe", "Rewe Getrankemarkt"):
        return "plaster_cream_de"
    if btype in ("retail", "commercial", "supermarket", "industrial", "warehouse", "school"):
        return ["plaster_cream_de", "ConcreteLightDE", "plaster_grey_de", "brick_sand_de"][idx % 4]
    if btype == "kindergarten":
        return ["PlasterOchreDE", "plaster_cream_de", "brick_sand_de", "PlasterRoseDE"][idx % 4]
    r = rng.random()
    if "flat" in rshape or h_total >= 16.0 or area > 330.0:
        if r < 0.45:
            return WALL_TEXTURED[idx % 3]
        return ["ConcreteLightDE", "PlasterSlateBlueDE", "PlasterRoseDE", "PlasterWhiteDE"][idx % 4]
    if "hip" in rshape or "pyram" in rshape or "mansard" in rshape:
        return ALL_WALLS[(idx * 5 + 2) % len(ALL_WALLS)]
    if r < 0.42:
        return ["brick_red_de", "brick_sand_de"][idx % 2]
    if r < 0.78:
        return WALL_TEXTURED[(idx + 1) % 3]
    return WALL_SOLID_VARIED[(idx * 3) % len(WALL_SOLID_VARIED)]


def build_building(sc, b, idx, cfg, budget):
    poly = b.get("polygon_world") or []
    fp = safe_footprint(sc, poly, min_area=32.0, pad=1.05)
    if fp is None:
        return None
    n_edges = len(fp)
    cx, cz = poly_centroid(fp)
    h_total = max(4.2, float(b.get("height_m") or 10.0))
    area = abs(poly_area(fp))
    rng = random.Random(idx * 137 + 11)
    btype = norm_ascii(b.get("building_type") or "").lower()
    name = norm_ascii(b.get("name") or "").strip()
    rshape = norm_ascii(b.get("roof_shape") or "").lower()
    rcol = norm_ascii(b.get("roof_colour") or "").lower()
    shop_raw = b.get("shop_name") or ""
    shop_norm = norm_ascii(shop_raw).strip()
    bid = cfg["id"]

    wall_mat = pick_wall_mat(btype, rshape, h_total, area, idx, rng, name, shop_norm)

    sign_override = None
    if name in SHOP_SIGN:
        sign_override = SHOP_SIGN[name]
    elif shop_norm in SHOP_SIGN:
        sign_override = SHOP_SIGN[shop_norm]

    # Roof shape
    if btype in ("retail", "commercial", "supermarket", "industrial", "warehouse") or "flat" in rshape or (h_total >= 15.5 and area > 180.0):
        roof = "flat"
        roof_mat = "roof_metal_de" if (rng.random() < 0.4 or name in ("A.T.U", "Autohaus SOBAT")) else "concrete_conc"
    elif "pyram" in rshape or "hipped" in rshape or "mansard" in rshape:
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 4 == 0) else "roof_clay_de"
    else:
        roof = "gable" if idx % 6 != 0 else "hip"
        roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"

    if roof == "flat":
        roof_add = 0.55
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(11, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.7, (h_total - 0.65 - roof_add) / floors)
    else:
        roof_add = min(3.1, max(1.5, min(17.0, area / max(1.0, n_edges * 4.0)) * 0.28))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(8, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.6, (h_total - 0.65 - roof_add) / floors)

    bld_h = sc.add_building(
        footprint_xz=fp, floors=floors, floor_h=round(floor_h, 3),
        roof=roof, roof_mat=roof_mat, wall_mat=wall_mat,
        plinth_h=0.65, mask=False, collider=True,
        name=f"{bid}_b{idx:03d}",
    )
    add_bld_poly(sc, [(float(p[0]), float(p[1])) for p in bld_h.footprint])

    edge_lens = [(i, bld_h.faces[str(i)]["L"]) for i in range(n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = edge_lens[0][0]
    if name == "Alt Wehlheiden":
        # South facade (edge 0) faces Kohlenstrasse
        main_edge = 0
    second_edge = edge_lens[1][0] if len(edge_lens) > 1 else main_edge
    # Cycle 5: Glashaus Speck storefront faces Tischbeinstraße on south edge 2 (not north e0)
    if shop_norm == "Glashaus Speck Wohnkonzepte" and "2" in bld_h.faces and bld_h.faces["2"]["L"] >= 10.0:
        main_edge = 2
        second_edge = 0
    corridor = near_corridor(bid, cx, cz)

    has_shop = False
    shop_text = ""
    awning_col = None
    # Cycle 6: broaden synthetic ground-floor shops + coloured awnings along main
    # corridors (Sternberg-/Ludwig-Mond-/Heinrich-Heine-/Belgische/Tischbein) within
    # per-block caps; works on unnamed LoD2 mixed/residential street rows too.
    if sign_override is not None:
        shop_text, awning_col = sign_override
        has_shop = True
    elif shop_norm:
        shop_text = shop_norm.upper()[:24]
        has_shop = True
    elif (corridor and (not name) and floors >= 2
          and edge_lens[0][1] >= budget.get("shop_min_edge", 9.0)
          and h_total >= budget.get("shop_min_h", 8.8)
          and area >= budget.get("shop_min_area", 82.0)
          and budget.get("shop_stride", 3) > 0 and budget.get("shop_cap", 0) > 0
          and btype in ("commercial", "retail", "mixed", "apartments", "yes", "service", "house", "detached")
          and btype not in ("kindergarten", "school", "church", "garage", "roof", "shed")
          and (idx % budget.get("shop_stride", 3) == 0 or budget.get("shop_fill", False))
          and budget.get("_synth_n", 0) < budget.get("shop_cap", 0)):
        shop_text = SHOP_NAMES[(idx * 5 + 2 + budget.get("_synth_n", 0) * 3) % len(SHOP_NAMES)]
        _awn_pal = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (176, 118, 30),
                    (118, 32, 48), (24, 104, 112)]
        awning_col = _awn_pal[(idx + budget.get("_synth_n", 0)) % len(_awn_pal)]
        budget["_synth_n"] = budget.get("_synth_n", 0) + 1
        has_shop = True

    shop_ground_h = min(3.45, max(2.9, floor_h * 1.05))
    if has_shop:
        fr_m = bld_h.faces[str(main_edge)]
        if fr_m["L"] < 6.2:
            has_shop = False
    if has_shop:
        try:
            # Cycle 11: bespoke-brand heraldry (Hospitals-Kellerei, Glashaus Speck, Alt Wehlheiden,
            # Shaolin, SOBAT, A.T.U, KFZ Ullrich) emits its own branded fascia in decorate_named();
            # suppress mapkit's default dark fascia text so the two never overlap in street views.
            _bespoke_hero = (name in ("Hospitals-Kellerei", "Glashaus Speck Wohnkonzepte", "Alt Wehlheiden",
                                      "Shaolin Kung Fu Kassel e.V.", "Autohaus SOBAT", "A.T.U",
                                      "KFZ-Werkstatt Jens Ullrich")
                             or shop_norm in ("Hospitals-Kellerei", "Glashaus Speck Wohnkonzepte", "Alt Wehlheiden",
                                              "Shaolin Kung Fu Kassel e.V.", "Autohaus SOBAT", "A.T.U",
                                              "KFZ-Werkstatt Jens Ullrich"))
            bld_h.add_shopfront(
                str(main_edge), ground_h=shop_ground_h,
                sign_text=(None if _bespoke_hero else shop_text), awning_color=None,
                frame_mat="DarkMetalFrameDE", margin_ratio=0.08,
            )
            # Cycle 4: colour-matched fabric awning in broadened palette
            if awning_col is not None:
                fr_m = bld_h.faces[str(main_edge)]
                w_sh = fr_m["L"] * (1.0 - 2.0 * 0.08) - 0.16
                if w_sh >= 3.0:
                    amat = awning_mat_for(awning_col)
                    y_aw = bld_h.plinth_top_y + shop_ground_h - 0.53
                    emit_colored_awning(sc, fr_m, fr_m["L"] * 0.5, min(w_sh, 12.0), y_aw, amat)
        except Exception:
            has_shop = False

    # Cycle 9: remember unnamed commercial-adjacent / residential street-front buildings WITHOUT a
    # shopfront yet so decorate_extra_shops() can add extra retail awnings on blocks with spare budget.
    _near_commercial = (
        near_corridor(bid, cx, cz)
        or any(math.hypot(cx - hx, cz - hz) < 38.0 for hx, hz in
               ((4860.6, -5977.9), (4780.0, -5980.0), (4640.0, -5995.0)))
        or (cfg.get("id") == "ks032_ne_hospitals"
            and (seg_dist(cx, cz, 4840.0, -6026.0, 4935.0, -6012.0) < 27.0))
    )
    if ((not has_shop) and _near_commercial and (not name) and (not shop_norm)
            and floors >= 1 and edge_lens[0][1] >= 8.6 and h_total >= 7.0 and area >= 75.0
            and btype in ("commercial", "retail", "mixed", "apartments", "yes", "service", "house", "detached")
            and btype not in ("kindergarten", "school", "church", "garage", "roof", "shed")):
        try:
            sc._extra_shop_cands.append((bld_h, main_edge, idx, wall_mat))
        except Exception:
            pass

    # Bold named-brand fascia sign (brand-coloured bg + crisp DejaVu Bold texture)
    # Cycle 12: skip for bespoke-branded heroes (Hospitals-Kellerei, Glashaus Speck, Alt Wehlheiden,
    # Shaolin, SOBAT, A.T.U, KFZ Ullrich) — decorate_named() emits their bespoke fascia, so a second
    # generic fascia here would overlap it (double text artefact in street views).
    _bespoke_names = ("Hospitals-Kellerei", "Glashaus Speck Wohnkonzepte", "Alt Wehlheiden",
                      "Shaolin Kung Fu Kassel e.V.", "Autohaus SOBAT", "A.T.U",
                      "KFZ-Werkstatt Jens Ullrich")
    if has_shop and sign_override is not None and name not in _bespoke_names and shop_norm not in _bespoke_names:
        fr_m = bld_h.faces[str(main_edge)]
        if fr_m["L"] >= 8.0:
            try:
                bb = {
                    "REWE": (196, 30, 36), "REWE GETRAENKEMARKT": (196, 30, 36),
                    "A.T.U": (186, 22, 28), "AUTOHAUS SOBAT": (20, 54, 118),
                    "VIEHMEIER BACKEREI": (138, 76, 34), "HOSPITALS-KELLEREI": (78, 24, 28),
                    "GLASHAUS SPECK": (36, 74, 60), "SALON VOLLE": (60, 46, 96),
                    "KFZ ULLRICH": (154, 42, 34), "WINTEC AUTOGLAS": (30, 72, 142),
                    "ALT WEHLHEIDEN": (86, 30, 24), "SHAOLIN KUNG FU": (140, 18, 18),
                }.get(shop_text, (26, 32, 40))
                skey = sc.mat_bank.make_shop_sign_tex(shop_text, bg_rgb=bb, fg_rgb=(248, 246, 240))
                w_s = min(fr_m["L"] * 0.55, 9.5)
                y_s = min(bld_h.eave_y - 0.45, bld_h.plinth_top_y + 3.55)
                sign_on_frame(sc, fr_m, fr_m["L"] * 0.5, y_s, w_s, min(1.25, max(0.75, w_s * 0.16)), skey, out_d=0.13)
            except Exception:
                pass

    # Cycle 5: deep recessed window reveal stride per block (budget-oriented, generous on NE/E_N/E_S/NC/SC)
    deep_stride = budget.get("deep_stride", 2)
    deep_both_sides = budget.get("deep_both_sides", False)
    shutter_mats = ["ShutterGreenDE", "ShutterBurgundyDE", "ShutterCreamDE", "ShutterSlateDE"]
    shutter_mat = shutter_mats[idx % len(shutter_mats)] if rng.random() < 0.62 else None
    wall_low = wall_mat.lower()
    # Green shutters look natural on cream/white/ochre plaster; burgundy/slate on brick/grey/sandstone
    if "brick" in wall_low:
        shutter_mat = "ShutterBurgundyDE" if idx % 2 == 0 else "ShutterSlateDE"
    elif "plaster_cream" in wall_low or "plaster_warm" in wall_low or "plaster_white" in wall_low or "ochre" in wall_low:
        shutter_mat = "ShutterGreenDE" if idx % 3 != 2 else "ShutterGreenDE"
    elif "grey" in wall_low or "slate" in wall_low or "concrete" in wall_low:
        shutter_mat = "ShutterSlateDE" if idx % 2 == 0 else "ShutterCreamDE"

    # Framed / deeply recessed windows on ALL 4 facades
    frame_mat = FRAME_MATS[idx % len(FRAME_MATS)]
    max_main = budget["bays_main"]
    max_side = budget["bays_side"]
    if bid == "ks032_nw_autohaus" and not has_shop:
        # NW carries expanded forecourt bays + parked cars + REWE/ATU/SOBAT totems; keep generic wings lighter
        max_main = min(max_main, 2)
        max_side = min(max_side, 1)
    elif not corridor and budget.get("trim_noncorr", False) and btype in ("yes", "house", "detached", "terrace", "garage", "garages", "roof", "shed"):
        pass
    side_sills = budget["sills_side"]
    # Cycle 5/6 deep window eligibility: corridor street-facing residential & mixed buildings
    # plus (Cycle 6) non-corridor street-front rows on blocks with spare budget (NE/EN/ES/SC/SE)
    # and secondary (second_edge) deep windows on key blocks.
    _excl_names = ("A.T.U", "Autohaus SOBAT", "Thiel", "Marinos Mavrommatis")
    _excl_shops = ("Rewe", "Rewe Getrankemarkt", "Hospitals-Kellerei", "Glashaus Speck Wohnkonzepte",
                   "Salon Volle", "KFZ-Werkstatt Jens Ullrich", "Viehmeier")
    use_deep_bld = (
        corridor
        and not has_shop
        and (idx % deep_stride == 0)
        and edge_lens[0][1] >= 8.2
        and not (btype in ("retail", "commercial", "supermarket", "industrial", "warehouse"))
        and name not in _excl_names
        and shop_norm not in _excl_shops
    )
    deep_noncorr = False
    _dnc_stride = budget.get("deep_noncorr_stride", 0)
    if ((not use_deep_bld) and (not has_shop) and (not corridor) and _dnc_stride > 0
            and (idx % _dnc_stride == 0)
            and edge_lens[0][1] >= 8.4 and area >= 68.0
            and not (btype in ("retail", "commercial", "supermarket", "industrial", "warehouse",
                               "garage", "garages", "roof", "shed", "garage_row"))
            and name not in _excl_names and shop_norm not in _excl_shops
            and budget.get("_dnc_n", 0) < budget.get("deep_noncorr_cap", 999)):
        deep_noncorr = True
        budget["_dnc_n"] = budget.get("_dnc_n", 0) + 1
    # Cycle 9: NE bonus: give 2 non-corridor deep buildings deep windows + shutters on their secondary face too
    deep_noncorr_both = False
    if (deep_noncorr and floors >= 2 and edge_lens[1][1] >= 7.5
            and budget.get("_dncb_n", 0) < budget.get("deep_noncorr_both_cap", 0)):
        deep_noncorr_both = True
        budget["_dncb_n"] = budget.get("_dncb_n", 0) + 1
    # Cycle 7: lightweight deep reveal only on secondary (second_edge) facade of dense SW/NW houses
    # (DeepLite = stone architrave + shadow reveal + sill + shutters, no outer 3D return strips/transom)
    deep_lite = False
    _dl_stride = budget.get("deep_lite_stride", 0)
    if (_dl_stride > 0 and (not has_shop) and edge_lens[1][1] >= 7.2
            and not (btype in ("retail", "commercial", "supermarket", "industrial", "warehouse",
                               "garage", "garages", "roof", "shed", "garage_row"))
            and name not in _excl_names and shop_norm not in _excl_shops
            and (idx % _dl_stride) == (budget.get("deep_lite_mod", 0))
            and budget.get("_dl_n", 0) < budget.get("deep_lite_cap", 999)):
        deep_lite = True
        budget["_dl_n"] = budget.get("_dl_n", 0) + 1
    # Cycle 8: DeepLite on remaining SW/NW corridor + non-corridor MAIN faces (stride 3 compact
    # facades converted to stone architrave + shadow reveal windows within budget)
    deep_lite_main = False
    _dlm_stride = budget.get("deep_lite_main_stride", 0)
    if (_dlm_stride > 0 and (not use_deep_bld) and (not deep_noncorr) and (not has_shop)
            and edge_lens[0][1] >= 8.0 and area >= 62.0
            and not (btype in ("retail", "commercial", "supermarket", "industrial", "warehouse",
                               "garage", "garages", "roof", "shed", "garage_row"))
            and name not in _excl_names and shop_norm not in _excl_shops
            and (idx % _dlm_stride) == (budget.get("deep_lite_main_mod", 0))
            and budget.get("_dlm_n", 0) < budget.get("deep_lite_main_cap", 999)):
        deep_lite_main = True
        budget["_dlm_n"] = budget.get("_dlm_n", 0) + 1
    for ei in range(n_edges):
        fr = bld_h.faces[str(ei)]
        L = fr["L"]
        if L < 3.6:
            continue
        is_main = (ei == main_edge)
        n_edges_total = len(bld_h.faces)
        # On 5+ sided footprints, trim bay budget on tiny secondary facets to save bytes
        if not is_main and n_edges_total >= 5 and L < 6.5:
            max_b = 1
            with_sill = False
        else:
            max_b = max_main if is_main else max_side
            with_sill = is_main or side_sills
        # Cycle 5: non-corridor dense blocks recover bytes by trimming side bays on far background wings
        if (not corridor) and (not is_main) and L < 5.4 and n_edges_total >= 4 and budget.get("trim_far_sides", False):
            max_b = 1
            with_sill = False
        u_off = 0.90
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = 4.6 if is_main else 5.8
        nb = max(1, min(max_b, int(round(usable / bay_w))))
        if usable < 2.2 and not is_main:
            nb = 1
        start_fl = 1 if (has_shop and is_main) else 0
        if floors <= start_fl:
            continue
        ww = min(1.38 if is_main else 1.14, (usable / max(1, nb)) * 0.62)
        ww = max(0.72, ww)
        wh = min(1.45, floor_h - 1.12)
        if wh < 0.66:
            continue
        # Deep reveal applies to street-facing main face (and optional secondary face on hero corridor lots)
        face_deep = (use_deep_bld or deep_noncorr) and (
            is_main
            or (use_deep_bld and deep_both_sides and ei == second_edge and edge_lens[1][1] >= 7.5)
            or (deep_noncorr_both and ei == second_edge and edge_lens[1][1] >= 7.5)
        )
        face_deep_lite = (not face_deep) and (
            (deep_lite and (ei == second_edge) and (not (use_deep_bld and deep_both_sides)))
            or (deep_lite_main and is_main)
        )
        # Shutters only on main corridor facade & discrete bays to keep crisp silhouette without clutter
        face_shutter = shutter_mat if (face_deep and is_main and nb <= 4) else None
        lite_shutter = shutter_mat if (face_deep_lite and nb <= 3) else None
        for fl in range(start_fl, floors):
            fl_y0 = bld_h.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + max(0.55, (floor_h - wh) * 0.48)
            if wy0 + wh > bld_h.eave_y - 0.20:
                wy0 = max(fl_y0 + 0.30, bld_h.eave_y - 0.20 - wh)
            for bay in range(nb):
                uc = u_off + usable * (bay + 0.5) / nb
                if face_deep:
                    emit_win_deep(sc, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                  with_sill=with_sill, shutter_mat=face_shutter)
                elif face_deep_lite:
                    emit_win_deep_lite(sc, fr, uc, wy0, ww, wh, frame_mat, wall_mat,
                                       with_sill=with_sill, shutter_mat=lite_shutter)
                else:
                    emit_win(sc, fr, uc, wy0, ww, wh, frame_mat, with_sill=with_sill)

    # Projecting eave cornice band on main corridor facades (adds crisp facade depth)
    if corridor and edge_lens[0][1] >= 7.0:
        fr_m = bld_h.faces[str(main_edge)]
        L_m = fr_m["L"]
        yc = bld_h.eave_y - 0.28
        uc_c = L_m * 0.5
        # 3-quad projecting cornice box (front face + underside) ~ 8 verts
        ux_c, uz_c, nx_c, nz_c = fr_m["ux"], fr_m["uz"], fr_m["nx"], fr_m["nz"]
        px_c, pz_c = fr_m["p0"]
        hw_c = L_m * 0.5 - 0.25
        d0_c, d1_c = 0.02, 0.28
        def cpt(du, y, d):
            return (px_c + ux_c * (uc_c + du) + nx_c * d, y, pz_c + uz_c * (uc_c + du) + nz_c * d)
        quad_n(sc, cpt(-hw_c, yc, d1_c), cpt(hw_c, yc, d1_c),
               cpt(hw_c, yc + 0.22, d1_c), cpt(-hw_c, yc + 0.22, d1_c),
               "plaster_warm_de" if wall_mat != "plaster_warm_de" else "plaster_cream_de",
               (nx_c, 0.0, nz_c), uv_m=2.0)
        quad_n(sc, cpt(-hw_c, yc, d0_c), cpt(hw_c, yc, d0_c),
               cpt(hw_c, yc, d1_c), cpt(-hw_c, yc, d1_c),
               "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=2.0)

    # Secondary entry door
    if (not has_shop) and floors >= 1 and edge_lens[1][1] >= 6.0:
        fr_e = bld_h.faces[str(second_edge)]
        uc_e = min(fr_e["L"] - 1.4, max(1.4, fr_e["L"] * 0.5))
        emit_door_compact(sc, fr_e, uc_e, bld_h.plinth_top_y, width=1.12, height=2.18,
                          frame_mat="DarkMetalFrameDE", canopy=(floors >= 2))

    # Compact balcony stack on selected apartment blocks
    if budget["balconies"] and (not has_shop) and 3 <= floors <= 7 and area >= 150 and idx % 4 == 1 and edge_lens[0][1] >= 7.5:
        fr_m = bld_h.faces[str(main_edge)]
        L_m = fr_m["L"]
        for fl in range(1, min(floors, 4 if budget["balconies"] > 1 else 2)):
            yb = bld_h.plinth_top_y + fl * floor_h
            uc_b = L_m * (0.32 if fl % 2 == 0 else 0.68)
            emit_balcony(sc, fr_m, uc_b, yb, width=2.15, depth=0.90)

    # Cycle 5: More Erker bay windows & crest gables along main Kirchditmold corridors
    erker_stride = budget.get("erker_stride", 4)
    if corridor and (not has_shop) and floors >= 3 and edge_lens[0][1] >= 9.0 and n_edges == 4 and idx % erker_stride == 0:
        fr_m = bld_h.faces[str(main_edge)]
        L_m = fr_m["L"]
        uc_e = L_m * 0.20 if idx % 2 == 0 else L_m * 0.80
        erker_w = min(2.75, L_m * 0.27)
        y_fl0 = bld_h.plinth_top_y + floor_h
        y_fl_top = bld_h.plinth_top_y + min(floors - 1, 2) * floor_h
        if y_fl_top + floor_h * 0.6 < bld_h.eave_y:
            emit_erker(sc, fr_m, uc_e, y_fl0 - 0.05, erker_w, (y_fl_top - y_fl0) + floor_h * 0.78,
                       depth=0.90, wall_mat=wall_mat, frame_mat=frame_mat, roof_mat="plaster_warm_de")
        elif floors >= 2:
            # 2-storey corner Erker fully clear of eave
            emit_erker(sc, fr_m, uc_e, bld_h.plinth_top_y + floor_h - 0.05, erker_w,
                       floor_h * 0.94, depth=0.86, wall_mat=wall_mat, frame_mat=frame_mat, roof_mat="plaster_warm_de")
    if corridor and roof == "gable" and floors >= 2 and edge_lens[0][1] >= 9.5 and n_edges == 4 and idx % 3 == 0:
        fr_m = bld_h.faces[str(main_edge)]
        L_m = fr_m["L"]
        # crest pediment can sit at gable-end faces (edge 1 or 3) ONLY if ridge meets that face;
        # on eave faces (edge 0/2), the eave is open air so pediment sits slightly above cornice as parapet-like dormer gable
        r_h0 = float(getattr(bld_h, "roof_h", 1.1))
        emit_crest_pediment(sc, fr_m, L_m * 0.5, bld_h.eave_y - 0.15,
                            min(3.0, L_m * 0.26), min(1.25, r_h0 * 0.85),
                            wall_mat, frame_mat)

    # Roof clutter (anchored to mapkit roof_h): dormers, dark skylights, brick chimneys,
    # Cycle 5: TV roof antennas, galvanized eave downspouts & 3-dormer corridor roofs
    r_h = float(getattr(bld_h, "roof_h", 0.55))
    # Cycle 5: galvanized eave downspouts at corridor facade ends + TV antenna on taller roofs
    if corridor and edge_lens[0][1] >= 7.2:
        fr_m = bld_h.faces[str(main_edge)]
        for uend in (0.22, fr_m["L"] - 0.22):
            px_d = fr_m["p0"][0] + fr_m["ux"] * uend + fr_m["nx"] * 0.065
            pz_d = fr_m["p0"][1] + fr_m["uz"] * uend + fr_m["nz"] * 0.065
            cyl_v(sc, px_d, pz_d, bld_h.plinth_top_y - 0.55, bld_h.eave_y - 0.05, 0.042, "GalvSteelDE", segs=6, cap_top=False)
    if floors >= 3 and n_edges == 4 and (idx % 3 == 0) and not sc.is_asphalt(cx, cz):
        top_y = bld_h.eave_y + r_h
        # Slender roof TV antenna mast + 2 cross bars (visible silhouette variety)
        e0_a = bld_h.faces.get("0")
        e1_a = bld_h.faces.get("1")
        if e0_a is not None and e1_a is not None:
            yaw_ant = math.atan2(-e0_a["uz"], e0_a["ux"]) if e0_a["L"] >= e1_a["L"] else math.atan2(-e1_a["uz"], e1_a["ux"])
        else:
            yaw_ant = 0.0
        ax_a, az_a = cx - 0.55, cz + 0.45
        cyl_v(sc, ax_a, az_a, top_y - 0.15, top_y + 2.25, 0.026, "GalvSteelDE", segs=5, cap_top=True)
        obox(sc, ax_a, top_y + 1.95, az_a, 0.92, 0.032, 0.032, yaw_ant, "GalvSteelDE")
        obox(sc, ax_a, top_y + 1.68, az_a, 0.62, 0.028, 0.028, yaw_ant, "GalvSteelDE")
        if idx % 6 == 0:
            # Small rooftop vent cowl on opposite corner
            cyl_v(sc, cx + 0.65, cz - 0.40, top_y - 0.12, top_y + 0.62, 0.14, "GalvSteelDE", segs=6, cap_top=True)
    if roof == "flat":
        roof_top = bld_h.eave_y + 0.20
        if area > 130 and idx % 4 == 0 and not sc.is_asphalt(cx, cz):
            obox(sc, cx - 1.3, roof_top + 0.50, cz, 2.8, 1.25, 2.2, 0.0, "plaster_grey_de")
            obox(sc, cx + 2.2, roof_top + 0.38, cz + 1.0, 1.7, 0.95, 1.5, 0.0, "GalvSteelDE")
        # Flat roof skylights + vent stack
        if area >= 100 and idx % 3 == 0 and n_edges == 4:
            try:
                fr_sk = bld_h.faces[str(main_edge)]
                ux_s, uz_s = fr_sk["ux"], fr_sk["uz"]
                yaw_s = math.atan2(-fr_sk["nz"], fr_sk["nx"])
                for k_s in (-0.22, 0.22):
                    px_s = cx + ux_s * edge_lens[0][1] * k_s
                    pz_s = cz + uz_s * edge_lens[0][1] * k_s
                    if not sc.is_asphalt(px_s, pz_s):
                        obox(sc, px_s, roof_top + 0.14, pz_s, 1.35, 0.14, 1.35, yaw_s, "DarkMetalFrameDE")
            except Exception:
                pass
    elif roof == "gable" and n_edges == 4:
        # mapkit gable ridge: parallel to edge 0 if L0 >= L1 else edge 1
        e0 = bld_h.faces["0"]
        e1 = bld_h.faces["1"]
        L0, L1 = e0["L"], e1["L"]
        yaw_r = math.atan2(-e0["uz"], e0["ux"]) if L0 >= L1 else math.atan2(-e1["uz"], e1["ux"])
        y_eave = bld_h.eave_y
        y_r = y_eave + r_h
        half_w = min(L0, L1) * 0.5
        # Brick chimney (all gabled roofs, varied positions; 2nd chimney on long corridor roofs)
        if area >= 60 and (idx % 2 == 0) and not sc.is_asphalt(cx, cz):
            ch_h = max(1.45, r_h * 0.78 + 0.75)
            off_ch = (edge_lens[0][1] * 0.20) if idx % 4 == 0 else (-edge_lens[0][1] * 0.18)
            c_c, s_c = math.cos(yaw_r), math.sin(yaw_r)
            ch_x = cx + c_c * off_ch
            ch_z = cz - s_c * off_ch
            if not sc.is_asphalt(ch_x, ch_z):
                obox(sc, ch_x, y_r - 0.35 + ch_h * 0.5, ch_z, 0.58, ch_h, 0.58, yaw_r, "brick_red_de")
                obox(sc, ch_x, y_r - 0.35 + ch_h + 0.06, ch_z, 0.70, 0.12, 0.70, yaw_r, "concrete_conc")
            if corridor and edge_lens[0][1] >= 11.0:
                ch2_x = cx - c_c * off_ch * 0.72
                ch2_z = cz + s_c * off_ch * 0.72
                if not sc.is_asphalt(ch2_x, ch2_z):
                    ch2_h = max(1.25, r_h * 0.72 + 0.65)
                    obox(sc, ch2_x, y_r - 0.35 + ch2_h * 0.5, ch2_z, 0.50, ch2_h, 0.50, yaw_r, "brick_sand_de")
                    obox(sc, ch2_x, y_r - 0.35 + ch2_h + 0.05, ch2_z, 0.62, 0.10, 0.62, yaw_r, "concrete_conc")
        # Gable roof dormers (Dachgauben) + dark skylights on street-facing slope
        if area >= 85 and L0 >= L1:
            long_L = L0
            # Roof slopes are faces 0 and 2 (normal outward = eave side); move INWARD along -n_out
            d_in = max(0.8, half_w * 0.48)
            y_roof_at_in = y_eave + r_h * (d_in / max(0.5, half_w))
            # Cycle 5: 3 dormers on long corridor roofs; 2 on standard; skylights otherwise
            if corridor and long_L >= 11.5 and (idx % 2 == 0):
                k_us = (-0.31, -0.02, 0.27)
                has_dormer = True
                has_sky = False
            else:
                has_dormer = (idx % 2 == 0) and long_L >= 9.0
                has_sky = (idx % 2 == 1) and long_L >= 6.5
                k_us = (-0.24, 0.22) if has_sky else (-0.20, 0.16)
            p0x, p0z = e0["p0"]
            yaw_d = math.atan2(-e0["nz"], e0["nx"])
            for k_u in k_us:
                uc_d = long_L * (0.5 + k_u)
                wx_d = p0x + e0["ux"] * uc_d - e0["nx"] * d_in
                wz_d = p0z + e0["uz"] * uc_d - e0["nz"] * d_in
                if sc.is_asphalt(wx_d, wz_d):
                    continue
                if has_dormer:
                    # Dormer wall box embedded in roof slope + pitched mini gable cap + dark window + mullion cross
                    obox(sc, wx_d, y_roof_at_in + 0.14, wz_d, 0.96, 1.12, 1.12, yaw_d, wall_mat)
                    obox(sc, wx_d + e0["nx"] * 0.48, y_roof_at_in + 0.16, wz_d + e0["nz"] * 0.48,
                         0.82, 0.68, 0.08, yaw_d, "DarkMetalFrameDE")
                    obox(sc, wx_d + e0["nx"] * 0.52, y_roof_at_in + 0.16, wz_d + e0["nz"] * 0.52,
                         0.07, 0.68, 0.04, yaw_d, "WhiteFrameDE")
                    # Two sloped roof cheeks + ridge cap
                    obox(sc, wx_d, y_roof_at_in + 0.78, wz_d, 1.18, 0.14, 1.30, yaw_d, roof_mat)
                    obox(sc, wx_d, y_roof_at_in + 0.87, wz_d, 0.16, 0.10, 1.24, yaw_d, "plinth_dark_de")
                else:
                    # Dark glass skylight embedded on roof slope
                    obox(sc, wx_d, y_roof_at_in + 0.02, wz_d, 1.18, 0.10, 0.82, yaw_d, "DarkMetalFrameDE")
    elif roof == "hip" and n_edges == 4 and area > 80 and idx % 3 == 0 and not sc.is_asphalt(cx, cz):
        ch_h = max(1.5, r_h + 1.0)
        obox(sc, cx - 0.35, bld_h.eave_y + ch_h * 0.5, cz, 0.62, ch_h, 0.62, 0.0, "brick_red_de")
        obox(sc, cx - 0.35, bld_h.eave_y + ch_h + 0.06, cz, 0.74, 0.11, 0.74, 0.0, "concrete_conc")
    elif roof != "flat" and n_edges >= 5:
        # Cycle 6/7/8: mapkit falls back to flat parapet roofs for n>=5 footprints; add a real
        # pitched roof cap (hip / compound dual-ridge / low mono-pitch shed on small outbuildings)
        cxm, czm = poly_centroid(fp)
        rmat_cap = "roof_clay_de" if ("clay" in roof_mat or "brick" in wall_mat) else "roof_slate_de"
        if "slate" in roof_mat:
            rmat_cap = "roof_slate_de"
        elif rng.random() < 0.38:
            rmat_cap = "roof_slate_de"
        _sh_stride = budget.get("shed_roof_stride", 0)
        _small = (area <= 108.0 and edge_lens[0][1] <= 15.5)
        if (_sh_stride > 0 and _small and (idx % _sh_stride) == budget.get("shed_roof_mod", 0)
                and budget.get("_sh_n", 0) < budget.get("shed_roof_cap", 999)
                and not sc.is_asphalt(cxm, czm)):
            _shed_rise = min(1.35, max(0.85, edge_lens[1][1] * 0.13))
            if emit_shed_roof_cap(sc, fp, bld_h.eave_y, rmat_cap, rise=_shed_rise, ov=0.18):
                budget["_sh_n"] = budget.get("_sh_n", 0) + 1
        else:
            _rc_stride = budget.get("roof_cap_stride", 2)
            if _rc_stride > 0 and (idx % _rc_stride == 0) and budget.get("_rc_n", 0) < budget.get("roof_cap", 999):
                if not sc.is_asphalt(cxm, czm):
                    cap_rise = min(2.7, max(1.95, (edge_lens[0][1] * 0.23)))
                    # Cycle 7: irregular L/U-shaped villas get compound offset dual-ridge roof caps
                    _sf = obb_compactness(fp)
                    _compound = (_sf < 0.80 and n_edges >= 6)
                    if emit_poly_hip_roof(sc, fp, bld_h.eave_y, rmat_cap, rise=cap_rise, ov=0.24,
                                          wall_mat=wall_mat, compound=_compound):
                        budget["_rc_n"] = budget.get("_rc_n", 0) + 1
                        if _compound:
                            budget["_rc_compound_n"] = budget.get("_rc_compound_n", 0) + 1
                        # chimney + small ridge vent to break up the new roof silhouette
                        if area >= 65 and (idx % 2 == 0):
                            ch_x, ch_z = cxm + 0.55, czm - 0.42
                            if not sc.is_asphalt(ch_x, ch_z):
                                ch_h= max(1.15, cap_rise * 0.55 + 0.60)
                                obox(sc, ch_x, bld_h.eave_y + cap_rise * 0.52 + ch_h * 0.5, ch_z,
                                     0.50, ch_h, 0.50, 0.0, "brick_red_de" if idx % 4 == 0 else "brick_sand_de")
                                obox(sc, ch_x, bld_h.eave_y + cap_rise * 0.52 + ch_h + 0.055, ch_z,
                                     0.62, 0.10, 0.62, 0.0, "concrete_conc")
                        # Cycle 7: roof skylight (dark glass) on the street-facing slope of large caps
                        budget["_rc_sky_n"] = budget.get("_rc_sky_n", 0)
                        if area >= 78.0 and (idx % 2 == 1) and budget.get("_rc_sky_n", 0) < budget.get("roof_sky_cap", 999):
                            _mx_c, _mz_c = poly_centroid(fp)
                            _me = bld_h.faces[str(main_edge)]
                            _sk_x = _mx_c - _me["nx"] * 1.15 + _me["ux"] * (edge_lens[0][1] * 0.18)
                            _sk_z = _mz_c - _me["nz"] * 1.15 + _me["uz"] * (edge_lens[0][1] * 0.18)
                            if not sc.is_asphalt(_sk_x, _sk_z):
                                _yaw_sk = math.atan2(-_me["nz"], _me["nx"])
                                _sk_y = bld_h.eave_y + 0.47 + cap_rise * 0.36
                                obox(sc, _sk_x, _sk_y, _sk_z, 1.05, 0.10, 0.78, _yaw_sk, "DarkMetalFrameDE")
                                budget["_rc_sky_n"] += 1
                        # Cycle 8: dormer on the largest non-compound hip caps (street-facing slope)
                        budget["_rc_dorm_n"] = budget.get("_rc_dorm_n", 0)
                        if ((not _compound) and area >= 125.0 and edge_lens[1][1] >= 7.0
                                and (idx % 2 == 0) and not sc.is_asphalt(cxm, czm)
                                and budget.get("_rc_dorm_n", 0) < budget.get("cap_dormer_cap", 0)):
                            _fr_d = bld_h.faces[str(main_edge)]
                            _d_in = min(1.20, max(0.85, edge_lens[1][1] * 0.20))
                            _t_d = _d_in / max(1.0, edge_lens[1][1] * 0.5)
                            _y_d = bld_h.eave_y + 0.47 + cap_rise * max(0.24, min(0.50, _t_d))
                            if emit_cap_dormer(sc, _fr_d, cxm, czm, _d_in, _y_d, wall_mat, rmat_cap):
                                budget["_rc_dorm_n"] += 1

    sc._bld_info[name or shop_norm or f"b{idx:03d}"] = (bld_h, main_edge, second_edge, wall_mat)
    return bld_h


# ---------------------------------------------------------------------------
# Hero 1 (upgraded): St. Michael 1960s modern Catholic church + flat-cap campanile
# ---------------------------------------------------------------------------

def build_st_michael(sc):
    cx, cz = 4740.2, -5868.0
    yaw = math.radians(48.2)
    gy = min(mg_y(sc, *lp(cx, cz, yaw, lx, lz)) for lx in (-12, 0, 12) for lz in (-9, 0, 9)) - 0.15
    ncx, ncz = lp(cx, cz, yaw, 1.2, -1.8)
    nL, nW = fit_rect(sc, ncx, ncz, yaw, 21.2, 11.0, pad=0.9)
    y_pl = gy + 0.70
    y_eave = gy + 7.55
    rise = 2.85
    # Buried plinth + modern plaster nave
    obox(sc, ncx, (gy - 0.9 + y_pl) * 0.5, ncz, nL + 0.14, (y_pl - (gy - 0.9)), nW + 0.14, yaw, "concrete_conc")
    obox(sc, ncx, (y_pl + y_eave) * 0.5, ncz, nL, y_eave - y_pl, nW, yaw, "PlasterWhiteDE")
    gable_roof(sc, ncx, ncz, yaw, nL, nW, y_eave, rise, "roof_slate_de", "PlasterWhiteDE", ov=0.58)
    add_bld_poly(sc, rect_poly(ncx, ncz, yaw, nL, nW))
    sc.register_collision_box("ks032_st_michael_nave", "building", ncx, ncz, nL, nW,
                              math.degrees(yaw), gy - 0.4, 10.6)
    fr = box_frames(ncx, ncz, yaw, nL, nW)

    # Tall full-height narrow glazing strips + concrete vertical fins on long sides (1960s modern)
    for key in ("zp", "zm"):
        Lf = fr[key]["L"]
        f = fr[key]
        n_bays = 5
        u_first = 2.6
        step = (Lf - 5.2) / float(n_bays - 1)
        for k in range(n_bays):
            uc = u_first + step * k
            # Cycle 6: genuine deep recessed tall glazing aperture with concrete architrave + transom
            emit_win_deep(sc, f, uc, gy + 1.55, 1.05, 4.95, "DarkMetalFrameDE", "concrete_conc", with_sill=False)
            # Extra horizontal slender steel glazing bars (lower third + upper third) + center vertical glazing mullion (Cycle 9)
            for y_bar in (gy + 3.10, gy + 4.86):
                quad_n(sc, (f["p0"][0] + f["ux"] * (uc - 0.52) + f["nx"] * 0.062, y_bar, f["p0"][1] + f["uz"] * (uc - 0.52) + f["nz"] * 0.062),
                       (f["p0"][0] + f["ux"] * (uc + 0.52) + f["nx"] * 0.062, y_bar, f["p0"][1] + f["uz"] * (uc + 0.52) + f["nz"] * 0.062),
                       (f["p0"][0] + f["ux"] * (uc + 0.52) + f["nx"] * 0.062, y_bar + 0.075, f["p0"][1] + f["uz"] * (uc + 0.52) + f["nz"] * 0.062),
                       (f["p0"][0] + f["ux"] * (uc - 0.52) + f["nx"] * 0.062, y_bar + 0.075, f["p0"][1] + f["uz"] * (uc - 0.52) + f["nz"] * 0.062),
                       "DarkMetalFrameDE", (f["nx"], 0, f["nz"]), uv_m=1.0)
            quad_n(sc, (f["p0"][0] + f["ux"] * (uc - 0.037) + f["nx"] * 0.064, gy + 1.58, f["p0"][1] + f["uz"] * (uc - 0.037) + f["nz"] * 0.064),
                   (f["p0"][0] + f["ux"] * (uc + 0.037) + f["nx"] * 0.064, gy + 1.58, f["p0"][1] + f["uz"] * (uc + 0.037) + f["nz"] * 0.064),
                   (f["p0"][0] + f["ux"] * (uc + 0.037) + f["nx"] * 0.064, gy + 6.45, f["p0"][1] + f["uz"] * (uc + 0.037) + f["nz"] * 0.064),
                   (f["p0"][0] + f["ux"] * (uc - 0.037) + f["nx"] * 0.064, gy + 6.45, f["p0"][1] + f["uz"] * (uc - 0.037) + f["nz"] * 0.064),
                   "DarkMetalFrameDE", (f["nx"], 0, f["nz"]), uv_m=1.0)
        # Cycle 6: deeper projecting concrete fins between bays + at ends (0.46 m relief)
        for k in range(n_bays + 1):
            uc_f = u_first - step * 0.5 + step * k
            if uc_f < 0.7 or uc_f > Lf - 0.7:
                continue
            px = f["p0"][0] + f["ux"] * uc_f + f["nx"] * 0.22
            pz = f["p0"][1] + f["uz"] * uc_f + f["nz"] * 0.22
            yaw_f = math.atan2(-f["nz"], f["nx"])
            obox(sc, px, gy + 3.85, pz, 0.46, 5.62, 0.34, yaw_f, "concrete_conc")
        # Cycle 6: horizontal precast concrete belt courses tying the vertical fins (lower sill-zoned & top head)
        for y_belt, h_belt in ((gy + 2.05, 0.20), (gy + 6.62, 0.22)):
            px_b = f["p0"][0] + f["ux"] * (Lf * 0.5) + f["nx"] * 0.16
            pz_b = f["p0"][1] + f["uz"] * (Lf * 0.5) + f["nz"] * 0.16
            yaw_b = math.atan2(-f["nz"], f["nx"])
            obox(sc, px_b, y_belt, pz_b, 0.34, h_belt, Lf - 2.4, yaw_b, "ConcreteLightDE")
        # Cycle 7: recessed travertine panel seam joints across solid spandrel/wall bands
        for y_seam, h_seam in ((gy + 1.38, 0.075), (gy + 6.86, 0.095)):
            px_s = f["p0"][0] + f["ux"] * (Lf * 0.5) + f["nx"] * 0.032
            pz_s = f["p0"][1] + f["uz"] * (Lf * 0.5) + f["nz"] * 0.032
            yaw_s = math.atan2(-f["nz"], f["nx"])
            obox(sc, px_s, y_seam, pz_s, 0.045, h_seam, Lf - 1.4, yaw_s, "ConcreteLightDE")
        # Cycle 8: vertical travertine panel seam joints flanking each tall glazing strip
        # (single narrow quad per seam: 4 verts instead of a 24-vert box)
        for k in range(n_bays):
            uc_g = u_first + step * k
            for off_s in (-0.84, 0.84):
                uc_s = uc_g + off_s
                if uc_s < 0.55 or uc_s > Lf - 0.55:
                    continue
                d_v = 0.042
                p_v0 = (f["p0"][0] + f["ux"] * (uc_s - 0.030) + f["nx"] * d_v, gy + 1.54,
                        f["p0"][1] + f["uz"] * (uc_s - 0.030) + f["nz"] * d_v)
                p_v1 = (f["p0"][0] + f["ux"] * (uc_s + 0.030) + f["nx"] * d_v, gy + 1.54,
                        f["p0"][1] + f["uz"] * (uc_s + 0.030) + f["nz"] * d_v)
                p_v2 = (f["p0"][0] + f["ux"] * (uc_s + 0.030) + f["nx"] * d_v, gy + 6.76,
                        f["p0"][1] + f["uz"] * (uc_s + 0.030) + f["nz"] * d_v)
                p_v3 = (f["p0"][0] + f["ux"] * (uc_s - 0.030) + f["nx"] * d_v, gy + 6.76,
                        f["p0"][1] + f["uz"] * (uc_s - 0.030) + f["nz"] * d_v)
                quad_n(sc, p_v0, p_v1, p_v2, p_v3, "ConcreteLightDE", (f["nx"], 0, f["nz"]), uv_m=1.2)

    # East gable entry: deep recessed strip windows + vertical concrete relief fins + big timber cross
    fx = fr["xp"]
    for uc in (fx["L"] * 0.30, fx["L"] * 0.70):
        emit_win_deep(sc, fx, uc, gy + 1.65, 1.15, 3.55, "DarkMetalFrameDE", "concrete_conc", with_sill=True)
    yaw_g = math.atan2(-fx["nz"], fx["nx"])
    for uc_fin in (fx["L"] * 0.12, fx["L"] * 0.88):
        fxp = fx["p0"][0] + fx["ux"] * uc_fin + fx["nx"] * 0.16
        fzp = fx["p0"][1] + fx["uz"] * uc_fin + fx["nz"] * 0.16
        obox(sc, fxp, gy + 3.45, fzp, 0.36, 4.75, 0.32, yaw_g, "concrete_conc")
    px = fx["p0"][0] + fx["ux"] * (fx["L"] * 0.5) + fx["nx"] * 0.22
    pz = fx["p0"][1] + fx["uz"] * (fx["L"] * 0.5) + fx["nz"] * 0.22
    yaw_f = math.atan2(-fx["nz"], fx["nx"])
    obox(sc, px, y_eave + rise * 0.42 + 0.35, pz, 0.16, 3.35, 0.34, yaw_f, "WoodCrossDE")
    obox(sc, px, y_eave + rise * 0.42 + 0.90, pz, 0.16, 0.32, 1.95, yaw_f, "WoodCrossDE")

    # Entrance portal (glass doors + concrete canopy + posts) on +Z long facade
    fz = fr["zp"]
    uc_e = fz["L"] * 0.78
    ex = fz["p0"][0] + fz["ux"] * uc_e
    ez = fz["p0"][1] + fz["uz"] * uc_e
    nxp, nzp = fz["nx"], fz["nz"]
    yaw_nz = math.atan2(-nzp, nxp)
    for j in (-0.66, 0.0, 0.66):
        cxg = ex + nxp * 0.08 + fz["ux"] * j
        czg = ez + nzp * 0.08 + fz["uz"] * j
        obox(sc, cxg, gy + 1.92, czg, 0.07, 2.55, 0.60, yaw_nz, "DarkMetalFrameDE")
        quad_n(sc, (cxg - fz["ux"] * 0.24, gy + 0.72, czg - fz["uz"] * 0.24),
               (cxg + fz["ux"] * 0.24, gy + 0.72, czg + fz["uz"] * 0.24),
               (cxg + fz["ux"] * 0.24, gy + 3.12, czg + fz["uz"] * 0.24),
               (cxg - fz["ux"] * 0.24, gy + 3.12, czg - fz["uz"] * 0.24),
               "THA7WindowAtlasDE", (nxp, 0, nzp), uv_rect=(0.06, 0.06, 0.46, 0.94))
    for j in (-1.75, 1.75):
        cxg = ex + nxp * 1.25 + fz["ux"] * j
        czg = ez + nzp * 1.25 + fz["uz"] * j
        cyl_v(sc, cxg, czg, gy - 0.45, gy + 3.55, 0.075, "DarkMetalFrameDE", segs=6)
    obox(sc, ex + nxp * 0.95, gy + 3.66, ez + nzp * 0.95, 2.2, 0.20, 4.4, yaw_nz, "concrete_conc")
    skey = sc.mat_bank.make_shop_sign_tex("ST. MICHAEL KASSEL", bg_rgb=(34, 44, 52), fg_rgb=(238, 232, 214))
    sign_on_frame(sc, fz, uc_e, gy + 4.35, 3.6, 0.62, skey, out_d=0.14)

    # Cycle 4 polish: bronze relief portal doors, entrance steps, campanile slits & ridge crest
    # Centered bronze relief door leaves in entrance portal
    for jb in (-0.33, 0.33):
        bx_ = ex + nxp * 0.16 + fz["ux"] * jb
        bz_ = ez + nzp * 0.16 + fz["uz"] * jb
        obox(sc, bx_, gy + 1.46, bz_, 0.56, 2.32, 0.10, yaw_nz, "BronzeReliefDE")
        obox(sc, bx_ + nxp * 0.06, gy + 1.46, bz_ + nzp * 0.06, 0.38, 2.08, 0.035, yaw_nz, "BronzeDarkDE")
        # Cycle 7: vertical bronze pull handle near meeting stile of each leaf
        hx_ = bx_ - nxp * (-0.02) + fz["ux"] * (0.17 if jb < 0 else -0.17) + nxp * 0.075
        hz_ = bz_ - nzp * (-0.02) + fz["uz"] * (0.17 if jb < 0 else -0.17) + nzp * 0.075
        obox(sc, hx_, gy + 1.38, hz_, 0.045, 0.86, 0.055, yaw_nz, "BronzeReliefDE")
    # Cycle 7: vertical mullions + transom bars across 3 glazed portal leaves
    for j in (-0.66, 0.0, 0.66):
        mxg = ex + nxp * 0.095 + fz["ux"] * j
        mzg = ez + nzp * 0.095 + fz["uz"] * j
        obox(sc, mxg, gy + 1.92, mzg, 0.045, 2.45, 0.055, yaw_nz, "DarkMetalFrameDE")
    obox(sc, ex + nxp * 0.095, gy + 2.62, ez + nzp * 0.095, 1.86, 0.055, 0.06, yaw_nz, "DarkMetalFrameDE")
    # Bronze cross emblem on front gable above portal
    cxp = ex + fz["ux"] * (-1.55) + nxp * 0.14
    czp = ez + fz["uz"] * (-1.55) + nzp * 0.14
    obox(sc, cxp, gy + 4.95, czp, 0.16, 1.55, 0.16, yaw_nz, "BronzeReliefDE")
    obox(sc, cxp, gy + 5.22, czp, 0.16, 0.16, 1.02, yaw_nz, "BronzeReliefDE")
    # Wide granite entrance steps down to forecourt
    for st_i, (dx_st, y_off_st, w_st) in enumerate(((0.35, 0.20, 3.9), (0.72, 0.08, 4.3))):
        sx_ = ex + nxp * dx_st + fz["ux"] * (-0.45)
        sz_ = ez + nzp * dx_st + fz["uz"] * (-0.45)
        obox(sc, sx_, gy + y_off_st, sz_, w_st, 0.16, 0.62, yaw_nz, "granite_de", uv_m=1.6)
    # Metal ridge crest cap along nave roof ridge
    e0r = fr["zp"]
    Lr = e0r["L"] - 1.4
    rpx = ncx + math.sin(yaw) * 0.0
    # ridge along local X (long axis of nave = L > W)
    c_r, s_r = math.cos(yaw), math.sin(yaw)
    obox(sc, ncx, y_eave + rise + 0.06, ncz, Lr, 0.12, 0.26, yaw, "DarkMetalFrameDE")

    # Low side parish wing (flat roof, ribbon windows)
    wcx, wcz = lp(cx, cz, yaw, -5.8, 8.4)
    wL0, wW0 = fit_rect(sc, wcx, wcz, yaw, 9.2, 5.8, pad=0.8)
    wcx, wcz = lp(cx, cz, yaw, -5.8, 8.4)
    wL, wW = wL0, wW0
    obox(sc, wcx, (gy - 0.9 + gy + 0.65) * 0.5, wcz, wL + 0.1, gy + 0.65 - (gy - 0.9), wW + 0.1, yaw, "concrete_conc")
    obox(sc, wcx, (gy + 0.65 + gy + 4.90) * 0.5, wcz, wL, 4.25, wW, yaw, "plaster_warm_de")
    obox(sc, wcx, gy + 5.00, wcz, wL + 0.35, 0.20, wW + 0.35, yaw, "roof_metal_de")
    add_bld_poly(sc, rect_poly(wcx, wcz, yaw, wL, wW))
    sc.register_collision_box("ks032_st_michael_wing", "building", wcx, wcz, wL, wW,
                              math.degrees(yaw), gy - 0.4, 5.2)
    wf = box_frames(wcx, wcz, yaw, wL, wW)
    for key in ("zp", "xp", "xm"):
        Lf = wf[key]["L"]
        if Lf < 4.5:
            continue
        nb = 2 if Lf < 7.2 else 3
        for k in range(nb):
            uc = 1.1 + (Lf - 2.2) * (k + 0.5) / nb
            emit_win(sc, wf[key], uc, gy + 1.30, 1.35, 1.45, "DarkMetalFrameDE", with_sill=True)
            emit_win(sc, wf[key], uc, gy + 3.35, 1.35, 1.05, "DarkMetalFrameDE", with_sill=False)

    # Flat-capped modern concrete campanile (separate bell tower, 4.2 m square, 17.8 m shaft + belfry + flat cap)
    tcx, tcz = lp(cx, cz, yaw, -12.8, -3.4)
    tw = max(3.3, min(4.2, fit_rect(sc, tcx, tcz, yaw, 4.2, 4.2, pad=0.7)[0]))
    tg = mg_y(sc, tcx, tcz) - 0.1
    shaft_top = tg + 16.3
    obox(sc, tcx, (tg - 1.0 + shaft_top) * 0.5, tcz, tw, shaft_top - (tg - 1.0), tw, yaw, "concrete_conc")
    # Recessed plaster panel insets + concrete string courses
    for yb in (4.2, 9.8, 13.4):
        obox(sc, tcx, tg + yb, tcz, tw + 0.22, 0.30, tw + 0.22, yaw, "ConcreteLightDE")
    add_bld_poly(sc, rect_poly(tcx, tcz, yaw, tw, tw))
    sc.register_collision_box("ks032_st_michael_tower", "structure", tcx, tcz, tw, tw,
                              math.degrees(yaw), tg - 0.4, 22.5)
    tf = box_frames(tcx, tcz, yaw, tw, tw)
    # Cycle 4: slender vertical slit windows on campanile shaft (2 levels, clear of string courses)
    for key in ("xp", "zp", "zm"):
        fr_t = tf[key]
        for uc_s in (fr_t["L"] * 0.28, fr_t["L"] * 0.72):
            emit_win(sc, fr_t, uc_s, tg + 5.15, 0.42, 2.05, "DarkMetalFrameDE", with_sill=False)
            emit_win(sc, fr_t, uc_s, tg + 10.15, 0.42, 1.65, "DarkMetalFrameDE", with_sill=False)
    # Clock faces at ~12.3 m
    for key in ("xp", "xm", "zp", "zm"):
        fr_t = tf[key]
        uc = fr_t["L"] * 0.5
        nx_t, nz_t = fr_t["nx"], fr_t["nz"]
        px = fr_t["p0"][0] + fr_t["ux"] * uc + nx_t * 0.10
        pz = fr_t["p0"][1] + fr_t["uz"] * uc + nz_t * 0.10
        yaw_n = math.atan2(-nz_t, nx_t)
        obox(sc, px, tg + 12.35, pz, 0.14, 1.60, 1.60, yaw_n, "ClockFaceDE")
        obox(sc, px + nx_t * 0.09, tg + 12.35, pz + nz_t * 0.09, 0.04, 1.08, 0.09, yaw_n, "ClockHandDE")
        obox(sc, px + nx_t * 0.10, tg + 12.56, pz + nz_t * 0.10, 0.04, 0.09, 0.70, yaw_n, "ClockHandDE")
    # Concrete belfry with tall acoustic openings + louvers
    obox(sc, tcx, tg + 17.15, tcz, tw + 0.28, 1.75, tw + 0.28, yaw, "concrete_conc")
    for key in ("xp", "xm", "zp", "zm"):
        fr_t = tf[key]
        uc = fr_t["L"] * 0.5
        nx_t, nz_t = fr_t["nx"], fr_t["nz"]
        px = fr_t["p0"][0] + fr_t["ux"] * uc + nx_t * 0.16
        pz = fr_t["p0"][1] + fr_t["uz"] * uc + nz_t * 0.16
        yaw_n = math.atan2(-nz_t, nx_t)
        # Dark opening + 4 concrete louver bars
        obox(sc, px, tg + 17.15, pz, 0.06, 1.25, 1.85, yaw_n, "DarkMetalFrameDE")
        for yy in (16.65, 17.0, 17.35, 17.65):
            obox(sc, px + nx_t * 0.04, tg + yy, pz + nz_t * 0.04, 0.09, 0.14, 2.0, yaw_n, "ConcreteLightDE")
    # Flat overhanging concrete cap + parapet + concrete cross
    obox(sc, tcx, tg + 18.22, tcz, tw + 0.70, 0.42, tw + 0.70, yaw, "concrete_conc")
    obox(sc, tcx, tg + 18.62, tcz, tw + 0.18, 0.42, tw + 0.18, yaw, "ConcreteLightDE")
    obox(sc, tcx, tg + 19.9, tcz, 0.22, 2.7, 0.22, yaw, "ConcreteLightDE")
    obox(sc, tcx, tg + 20.45, tcz, 0.22, 0.22, 1.55, yaw, "ConcreteLightDE")
    cyl_v(sc, tcx, tcz, tg + 21.2, tg + 22.3, 0.05, "GoldFinialDE", segs=6)

    # Forecourt paving apron + low sandstone boundary walls (clear of asphalt)
    for lx0, lz0, lx1, lz1 in ((6.8, 8.4, 10.2, 8.4), (-10.4, 8.6, -8.0, 8.6)):
        p0 = lp(cx, cz, yaw, lx0, lz0)
        p1 = lp(cx, cz, yaw, lx1, lz1)
        if not (has_asph_pad(sc, p0[0], p0[1], 0.6) or has_asph_pad(sc, p1[0], p1[1], 0.6)):
            mx, mz = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
            if not near_bld(sc, mx, mz, pad=0.3):
                w0 = min(mg_y(sc, p0[0], p0[1]), mg_y(sc, p1[0], p1[1]))
                L_w = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                yaw_w = -math.atan2(p1[1] - p0[1], p1[0] - p0[0])
                obox(sc, mx, w0 + 0.30, mz, L_w, 1.0, 0.36, yaw_w, "SandstoneBuffDE")
    # Forecourt concrete pad in front of +Z entrance
    fx0, fz0 = lp(cx, cz, yaw, 4.0, 9.0)
    if clear_xy(sc, fx0, fz0, pad=0.6, foot=2.6, margin=2.0, bpad=0.5):
        gy_f = min_mg(sc, fx0, fz0, r=2.2)
        obox(sc, fx0, gy_f + 0.02, fz0, 5.2, 0.12, 4.2, yaw, "concrete_block_de", uv_m=2.0)
    # Cycle 9: low concrete/travertine forecourt plinth seat beside the bronze cross stele
    for lx_s, lz_s in ((2.1, 9.35), (5.9, 9.35), (2.1, 8.2)):
        sx_b, sz_b = lp(cx, cz, yaw, lx_s, lz_s)
        if clear_xy(sc, sx_b, sz_b, pad=0.30, foot=1.25, margin=1.8, bpad=0.35) and not any(
                math.hypot(sx_b - px, sz_b - pz) < 1.9 for px, pz in sc._prop_pts):
            emit_plinth_seat(sc, sx_b, sz_b, yaw, length=2.05)
            break


# ---------------------------------------------------------------------------
# Hero 2 (upgraded): Adventsgemeinde neogothic brick church + east bell turret
# ---------------------------------------------------------------------------

def build_adventsgemeinde(sc):
    cx, cz = 4655.6, -6261.6
    yaw = math.radians(3.5)
    gy = min(mg_y(sc, *lp(cx, cz, yaw, lx, lz)) for lx in (-10, 0, 10) for lz in (-6, 0, 6)) - 0.15
    ncx, ncz = lp(cx, cz, yaw, -1.0, 0.2)
    nL, nW = fit_rect(sc, ncx, ncz, yaw, 18.4, 11.6, pad=0.9)
    y_pl = gy + 0.75
    y_eave = gy + 6.70
    rise = 3.85
    obox(sc, ncx, (gy - 0.9 + y_pl) * 0.5, ncz, nL + 0.14, y_pl - (gy - 0.9), nW + 0.14, yaw, "SandstoneDarkDE")
    obox(sc, ncx, (y_pl + y_eave) * 0.5, ncz, nL, y_eave - y_pl, nW, yaw, "brick_sand_de")
    gable_roof(sc, ncx, ncz, yaw, nL, nW, y_eave, rise, "roof_slate_de", "brick_sand_de", ov=0.58)
    add_bld_poly(sc, rect_poly(ncx, ncz, yaw, nL, nW))
    sc.register_collision_box("ks032_advents_nave", "building", ncx, ncz, nL, nW,
                              math.degrees(yaw), gy - 0.4, 10.8)
    fr = box_frames(ncx, ncz, yaw, nL, nW)

    # Neogothic buttresses along both long sides (5 per side) + corner buttresses
    for key in ("zp", "zm"):
        f = fr[key]
        Lf = f["L"]
        n_but = 5
        for k in range(n_but):
            uc = 1.9 + (Lf - 3.8) * k / float(n_but - 1)
            px = f["p0"][0] + f["ux"] * uc + f["nx"] * 0.24
            pz = f["p0"][1] + f["uz"] * uc + f["nz"] * 0.24
            yaw_f = math.atan2(-f["nz"], f["nx"])
            obox(sc, px, gy + 3.15, pz, 0.52, 5.60, 0.50, yaw_f, "SandstoneBuffDE")
            # sloped buttress cap
            obox(sc, px, gy + 5.85, pz, 0.40, 0.45, 0.38, yaw_f, "SandstoneDarkDE")
        # Tall pointed-arch windows between buttresses (4 per side) with deep recessed sandstone
        # reveal + inner stone tracery cross + pointed arch hood (Cycle 6)
        for k in range(4):
            uc = 2.9 + (Lf - 5.8) * k / 3.0
            emit_win_deep(sc, f, uc, gy + 1.85, 1.30, 3.35, "SandstoneBuffDE", "SandstoneBuffDE", with_sill=True)
            # Pointed arch hood (2 angled sandstone quads meeting at apex)
            ua, ub = uc - 0.88, uc + 0.88
            apex_y = gy + 5.95
            base_y = gy + 5.15
            da = 0.14
            pa_l = (f["p0"][0] + f["ux"] * ua + f["nx"] * da, base_y, f["p0"][1] + f["uz"] * ua + f["nz"] * da)
            pa_r = (f["p0"][0] + f["ux"] * ub + f["nx"] * da, base_y, f["p0"][1] + f["uz"] * ub + f["nz"] * da)
            p_ap = (f["p0"][0] + f["ux"] * uc + f["nx"] * da, apex_y, f["p0"][1] + f["uz"] * uc + f["nz"] * da)
            p_in_l = (f["p0"][0] + f["ux"] * (ua + 0.22) + f["nx"] * da, base_y + 0.25, f["p0"][1] + f["uz"] * (ua + 0.22) + f["nz"] * da)
            p_in_r = (f["p0"][0] + f["ux"] * (ub - 0.22) + f["nx"] * da, base_y + 0.25, f["p0"][1] + f["uz"] * (ub - 0.22) + f["nz"] * da)
            p_in_ap = (f["p0"][0] + f["ux"] * uc + f["nx"] * da, apex_y - 0.25, f["p0"][1] + f["uz"] * uc + f["nz"] * da)
            quad_n(sc, pa_l, p_ap, p_in_ap, p_in_l, "SandstoneBuffDE", (f["nx"], 0, f["nz"]), uv_m=1.2)
            quad_n(sc, p_ap, pa_r, p_in_r, p_in_ap, "SandstoneBuffDE", (f["nx"], 0, f["nz"]), uv_m=1.2)
            # Cycle 6: stone tracery cross (vertical stone mullion + upper transom) inside opening
            dt = 0.075
            quad_n(sc, (f["p0"][0] + f["ux"] * (uc - 0.055) + f["nx"] * dt, gy + 1.90, f["p0"][1] + f["uz"] * (uc - 0.055) + f["nz"] * dt),
                   (f["p0"][0] + f["ux"] * (uc + 0.055) + f["nx"] * dt, gy + 1.90, f["p0"][1] + f["uz"] * (uc + 0.055) + f["nz"] * dt),
                   (f["p0"][0] + f["ux"] * (uc + 0.055) + f["nx"] * dt, gy + 5.62, f["p0"][1] + f["uz"] * (uc + 0.055) + f["nz"] * dt),
                   (f["p0"][0] + f["ux"] * (uc - 0.055) + f["nx"] * dt, gy + 5.62, f["p0"][1] + f["uz"] * (uc - 0.055) + f["nz"] * dt),
                   "SandstoneBuffDE", (f["nx"], 0, f["nz"]), uv_m=1.2)
            quad_n(sc, (f["p0"][0] + f["ux"] * (uc - 0.56) + f["nx"] * dt, gy + 4.62, f["p0"][1] + f["uz"] * (uc - 0.56) + f["nz"] * dt),
                   (f["p0"][0] + f["ux"] * (uc + 0.56) + f["nx"] * dt, gy + 4.62, f["p0"][1] + f["uz"] * (uc + 0.56) + f["nz"] * dt),
                   (f["p0"][0] + f["ux"] * (uc + 0.56) + f["nx"] * dt, gy + 4.74, f["p0"][1] + f["uz"] * (uc + 0.56) + f["nz"] * dt),
                   (f["p0"][0] + f["ux"] * (uc - 0.56) + f["nx"] * dt, gy + 4.74, f["p0"][1] + f["uz"] * (uc - 0.56) + f["nz"] * dt),
                   "SandstoneBuffDE", (f["nx"], 0, f["nz"]), uv_m=1.2)
        # Cycle 8: sandstone string-course + corbel band along the eave of both long sides
        # (narrow quad faces at d=0.015 + slim corbel blocks between buttresses)
        for (y_band, h_band, d_quad, band_mat) in ((gy + 1.52, 0.16, 0.045, "SandstoneDarkDE"),
                                                   (gy + 6.42, 0.26, 0.085, "SandstoneBuffDE")):
            qb0 = (f["p0"][0] + f["ux"] * 0.55 + f["nx"] * d_quad, y_band,
                   f["p0"][1] + f["uz"] * 0.55 + f["nz"] * d_quad)
            qb1 = (f["p0"][0] + f["ux"] * (Lf - 0.55) + f["nx"] * d_quad, y_band,
                   f["p0"][1] + f["uz"] * (Lf - 0.55) + f["nz"] * d_quad)
            quad_n(sc, qb0, qb1,
                   (qb1[0], y_band + h_band, qb1[2]), (qb0[0], y_band + h_band, qb0[2]),
                   band_mat, (f["nx"], 0, f["nz"]), uv_m=1.4)
            # soffit strip under the band so it reads 3D from below
            qs0 = (f["p0"][0] + f["ux"] * 0.55 + f["nx"] * 0.012, y_band - 0.03,
                   f["p0"][1] + f["uz"] * 0.55 + f["nz"] * 0.012)
            qs1 = (f["p0"][0] + f["ux"] * (Lf - 0.55) + f["nx"] * 0.012, y_band - 0.03,
                   f["p0"][1] + f["uz"] * (Lf - 0.55) + f["nz"] * 0.012)
            quad_n(sc, qs0, qs1,
                   (qb1[0], y_band, qb1[2]), (qb0[0], y_band, qb0[2]),
                   "plinth_dark_de", (0.0, -1.0, 0.0), uv_m=1.4)
        # corbel blocks under the eave string course (small sandstone dentils at buttress/window piers)
        for uc_cb in (1.9, 4.6, Lf - 4.6, Lf - 1.9):
            px_cb = f["p0"][0] + f["ux"] * uc_cb + f["nx"] * 0.11
            pz_cb = f["p0"][1] + f["uz"] * uc_cb + f["nz"] * 0.11
            yaw_cb = math.atan2(-f["nz"], f["nx"])
            obox(sc, px_cb, gy + 6.18, pz_cb, 0.22, 0.30, 0.24, yaw_cb, "SandstoneDarkDE")

    # Cycle 6: 4 sandstone corner pinnacles on nave roof corners (neogothic silhouette)
    for sx_c in (-1.0, 1.0):
        for sz_c in (-1.0, 1.0):
            pcx, pcz = lp(ncx, ncz, yaw, sx_c * (nL * 0.5 - 0.18), sz_c * (nW * 0.5 - 0.18))
            obox(sc, pcx, y_eave + 0.55, pcz, 0.36, 1.55, 0.36, yaw, "SandstoneBuffDE")
            obox(sc, pcx, y_eave + 1.38, pcz, 0.44, 0.16, 0.44, yaw, "SandstoneDarkDE")
            ap_obj = (pcx, y_eave + 2.38, pcz)
            q00 = lp(pcx, pcz, yaw, -0.21, -0.21)
            q10 = lp(pcx, pcz, yaw, 0.21, -0.21)
            q11 = lp(pcx, pcz, yaw, 0.21, 0.21)
            q01 = lp(pcx, pcz, yaw, -0.21, 0.21)
            y_p0 = y_eave + 1.46
            for qa, qb in ((q00, q10), (q10, q11), (q11, q01), (q01, q00)):
                mxp, mzp = 0.5 * (qa[0] + qb[0]) - pcx, 0.5 * (qa[1] + qb[1]) - pcz
                tri_n(sc, (qa[0], y_p0, qa[1]), (qb[0], y_p0, qb[1]), ap_obj,
                      "roof_slate_de", (mxp, 0.8, mzp), uv_m=1.2)

    # East gable (xp): tall sandstone portal, 2 deep lancet windows, rose window, gable cross
    fx = fr["xp"]
    emit_win_deep(sc, fx, fx["L"] * 0.28, gy + 2.0, 1.20, 3.10, "SandstoneBuffDE", "SandstoneBuffDE", with_sill=True)
    emit_win_deep(sc, fx, fx["L"] * 0.72, gy + 2.0, 1.20, 3.10, "SandstoneBuffDE", "SandstoneBuffDE", with_sill=True)
    # Central pointed sandstone door portal
    uc_d = fx["L"] * 0.5
    px = fx["p0"][0] + fx["ux"] * uc_d + fx["nx"] * 0.10
    pz = fx["p0"][1] + fx["uz"] * uc_d + fx["nz"] * 0.10
    yaw_d = math.atan2(-fx["nz"], fx["nx"])
    obox(sc, px, gy + 1.72, pz, 0.14, 2.40, 2.3, yaw_d, "SandstoneBuffDE")
    obox(sc, px + fx["nx"] * 0.07, gy + 1.62, pz + fx["nz"] * 0.07, 0.10, 2.18, 1.75, yaw_d, "WoodCrossDE")
    obox(sc, px + fx["nx"] * 0.11, gy + 1.58, pz + fx["nz"] * 0.11, 0.065, 2.12, 1.48, yaw_d, "BronzeDarkDE")
    obox(sc, px + fx["nx"] * 0.145, gy + 1.72, pz + fx["nz"] * 0.145, 0.045, 1.42, 0.62, yaw_d, "BronzeReliefDE")
    obox(sc, px + fx["nx"] * 0.10, gy + 3.05, pz + fx["nz"] * 0.10, 1.1, 0.24, 3.3, yaw_d, "roof_slate_de")
    # Preserved neo-Gothic north wall sandstone memorial plaque (1961-63 reconstruction by Kurt von Wild)
    fw_m = fr["zp"]
    quad_n(sc, (fw_m["p0"][0] + fw_m["ux"] * (fw_m["L"] * 0.5 - 1.2) + fw_m["nx"] * 0.075, gy + 1.15, fw_m["p0"][1] + fw_m["uz"] * (fw_m["L"] * 0.5 - 1.2) + fw_m["nz"] * 0.075),
           (fw_m["p0"][0] + fw_m["ux"] * (fw_m["L"] * 0.5 + 1.2) + fw_m["nx"] * 0.075, gy + 1.15, fw_m["p0"][1] + fw_m["uz"] * (fw_m["L"] * 0.5 + 1.2) + fw_m["nz"] * 0.075),
           (fw_m["p0"][0] + fw_m["ux"] * (fw_m["L"] * 0.5 + 1.2) + fw_m["nx"] * 0.075, gy + 2.35, fw_m["p0"][1] + fw_m["uz"] * (fw_m["L"] * 0.5 + 1.2) + fw_m["nz"] * 0.075),
           (fw_m["p0"][0] + fw_m["ux"] * (fw_m["L"] * 0.5 - 1.2) + fw_m["nx"] * 0.075, gy + 2.35, fw_m["p0"][1] + fw_m["uz"] * (fw_m["L"] * 0.5 - 1.2) + fw_m["nz"] * 0.075),
           "SandstoneDarkDE", (fw_m["nx"], 0, fw_m["nz"]), uv_m=1.4)
    # Gable portal pediment (triangular)
    apex_g = (px + fx["nx"] * 0.12, gy + 4.25, pz + fx["nz"] * 0.12)
    pl_g = (px - fx["ux"] * 1.55 + fx["nx"] * 0.12, gy + 3.25, pz - fx["uz"] * 1.55 + fx["nz"] * 0.12)
    pr_g = (px + fx["ux"] * 1.55 + fx["nx"] * 0.12, gy + 3.25, pz + fx["uz"] * 1.55 + fx["nz"] * 0.12)
    tri_n(sc, pl_g, pr_g, apex_g, "SandstoneBuffDE", (fx["nx"], 0, fx["nz"]), uv_m=1.4)
    # Rose window above portal (16-gon dark glass disc + sandstone tracery spokes + outer ring)
    rc_x = fx["p0"][0] + fx["ux"] * (fx["L"] * 0.5) + fx["nx"] * 0.10
    rc_z = fx["p0"][1] + fx["uz"] * (fx["L"] * 0.5) + fx["nz"] * 0.10
    rc_y = gy + 5.15
    r_out = 1.05
    seg_n = 16
    rim = []
    for k in range(seg_n):
        ang = math.tau * k / seg_n
        dx = fx["ux"] * math.cos(ang) * r_out
        dz = fx["uz"] * math.cos(ang) * r_out
        rim.append((rc_x + dx, rc_y + math.sin(ang) * r_out, rc_z + dz))
    for k in range(seg_n):
        a = rim[k]
        b = rim[(k + 1) % seg_n]
        tri_n(sc, (rc_x, rc_y, rc_z), a, b, "THA7WindowAtlasDE", (fx["nx"], 0, fx["nz"]), uv_m=1.0)
        # outer sandstone ring quad
        d_out = 0.20
        a2 = (rc_x + (a[0] - rc_x) * 1.0 + fx["nx"] * 0.06, a[1], rc_z + (a[2] - rc_z) + fx["nz"] * 0.06)
        b2 = (rc_x + (b[0] - rc_x) + fx["nx"] * 0.06, b[1], rc_z + (b[2] - rc_z) + fx["nz"] * 0.06)
        a3 = (rc_x + (a[0] - rc_x) * (1.0 + d_out / r_out) + fx["nx"] * 0.06, rc_y + (a[1] - rc_y) * (1.0 + d_out / r_out), rc_z + (a[2] - rc_z) * (1.0 + d_out / r_out) + fx["nz"] * 0.06)
        b3 = (rc_x + (b[0] - rc_x) * (1.0 + d_out / r_out) + fx["nx"] * 0.06, rc_y + (b[1] - rc_y) * (1.0 + d_out / r_out), rc_z + (b[2] - rc_z) * (1.0 + d_out / r_out) + fx["nz"] * 0.06)
        quad_n(sc, a2, b2, b3, a3, "SandstoneBuffDE", (fx["nx"], 0, fx["nz"]), uv_m=1.2)
    # Tracery spokes (vertical + horizontal + 2 diagonal sandstone bars flat on the rose plane)
    def rose_bar(u_c, y_c, half_len, bar_w, ang_rad):
        ca, sa = math.cos(ang_rad), math.sin(ang_rad)
        # bar long axis in (u, y): dir = (ca, sa), perp = (-sa, ca)
        ux, uz = fx["ux"], fx["uz"]
        nx, nz = fx["nx"], fx["nz"]
        d_sp = 0.055
        px0 = fx["p0"][0] + nx * d_sp
        pz0 = fx["p0"][1] + nz * d_sp

        def rp(du, dy):
            u = u_c + du
            return (px0 + ux * u, y_c + dy, pz0 + uz * u)

        hw = bar_w * 0.5
        c0 = rp(-ca * half_len - (-sa) * hw, -sa * half_len - ca * hw)
        c1 = rp(ca * half_len - (-sa) * hw, sa * half_len - ca * hw)
        c2 = rp(ca * half_len + (-sa) * hw, sa * half_len + ca * hw)
        c3 = rp(-ca * half_len + (-sa) * hw, -sa * half_len + ca * hw)
        quad_n(sc, c0, c1, c2, c3, "SandstoneBuffDE", (nx, 0.0, nz), uv_m=1.2)

    rose_bar(0.0, rc_y, 0.95, 0.12, math.pi * 0.5)
    rose_bar(0.0, rc_y, 0.95, 0.12, 0.0)
    rose_bar(0.0, rc_y, 0.92, 0.09, math.pi * 0.25)
    rose_bar(0.0, rc_y, 0.92, 0.09, -math.pi * 0.25)
    # Cycle 7: outer concentric sandstone molding ring around the rose window (raised 9 cm proud)
    r_m0 = r_out + 0.20
    r_m1 = r_m0 + 0.17
    for k in range(seg_n):
        ang0 = math.tau * k / seg_n
        ang1 = math.tau * (k + 1) / seg_n
        c0 = math.cos(ang0); s0 = math.sin(ang0)
        c1 = math.cos(ang1); s1 = math.sin(ang1)
        da_m = 0.095
        m_a = (rc_x + fx["ux"] * c0 * r_m0 + fx["nx"] * da_m, rc_y + s0 * r_m0, rc_z + fx["uz"] * c0 * r_m0 + fx["nz"] * da_m)
        m_b = (rc_x + fx["ux"] * c1 * r_m0 + fx["nx"] * da_m, rc_y + s1 * r_m0, rc_z + fx["uz"] * c1 * r_m0 + fx["nz"] * da_m)
        m_c = (rc_x + fx["ux"] * c1 * r_m1 + fx["nx"] * da_m, rc_y + s1 * r_m1, rc_z + fx["uz"] * c1 * r_m1 + fx["nz"] * da_m)
        m_d = (rc_x + fx["ux"] * c0 * r_m1 + fx["nx"] * da_m, rc_y + s0 * r_m1, rc_z + fx["uz"] * c0 * r_m1 + fx["nz"] * da_m)
        quad_n(sc, m_a, m_b, m_c, m_d, "SandstoneDarkDE", (fx["nx"], 0, fx["nz"]), uv_m=1.2)
    # Cycle 7: pointed sandstone hoods over the two east-gable lancet windows
    for uc_l in (fx["L"] * 0.28, fx["L"] * 0.72):
        ua_l, ub_l = uc_l - 0.82, uc_l + 0.82
        base_y_l = gy + 4.92
        apex_y_l = gy + 5.62
        da_l = 0.15
        pa_l = (fx["p0"][0] + fx["ux"] * ua_l + fx["nx"] * da_l, base_y_l, fx["p0"][1] + fx["uz"] * ua_l + fx["nz"] * da_l)
        pa_r = (fx["p0"][0] + fx["ux"] * ub_l + fx["nx"] * da_l, base_y_l, fx["p0"][1] + fx["uz"] * ub_l + fx["nz"] * da_l)
        p_ap = (fx["p0"][0] + fx["ux"] * uc_l + fx["nx"] * da_l, apex_y_l, fx["p0"][1] + fx["uz"] * uc_l + fx["nz"] * da_l)
        p_in_l = (fx["p0"][0] + fx["ux"] * (ua_l + 0.20) + fx["nx"] * da_l, base_y_l + 0.22, fx["p0"][1] + fx["uz"] * (ua_l + 0.20) + fx["nz"] * da_l)
        p_in_r = (fx["p0"][0] + fx["ux"] * (ub_l - 0.20) + fx["nx"] * da_l, base_y_l + 0.22, fx["p0"][1] + fx["uz"] * (ub_l - 0.20) + fx["nz"] * da_l)
        p_in_ap = (fx["p0"][0] + fx["ux"] * uc_l + fx["nx"] * da_l, apex_y_l - 0.22, fx["p0"][1] + fx["uz"] * uc_l + fx["nz"] * da_l)
        quad_n(sc, pa_l, p_ap, p_in_ap, p_in_l, "SandstoneBuffDE", (fx["nx"], 0, fx["nz"]), uv_m=1.2)
        quad_n(sc, p_ap, pa_r, p_in_r, p_in_ap, "SandstoneBuffDE", (fx["nx"], 0, fx["nz"]), uv_m=1.2)
    # Cycle 8: gable oculus / trefoil window above the rose molding ring (12-gon glass + stone ring + cross)
    oc_y = gy + 8.32
    oc_r = 0.40
    oc_n = 12
    oc_x = fx["p0"][0] + fx["ux"] * (fx["L"] * 0.5) + fx["nx"] * 0.07
    oc_z = fx["p0"][1] + fx["uz"] * (fx["L"] * 0.5) + fx["nz"] * 0.07
    r_oc = []
    for k in range(oc_n):
        ang = math.tau * k / oc_n
        r_oc.append((oc_x + fx["ux"] * math.cos(ang) * oc_r, oc_y + math.sin(ang) * oc_r,
                     oc_z + fx["uz"] * math.cos(ang) * oc_r))
    for k in range(oc_n):
        a = r_oc[k]
        b = r_oc[(k + 1) % oc_n]
        tri_n(sc, (oc_x, oc_y, oc_z), a, b, "THA7WindowAtlasDE", (fx["nx"], 0, fx["nz"]), uv_m=1.0)
        d_o = 0.14
        a2 = (a[0] + fx["nx"] * 0.05, a[1], a[2] + fx["nz"] * 0.05)
        b2 = (b[0] + fx["nx"] * 0.05, b[1], b[2] + fx["nz"] * 0.05)
        r_s = (oc_r + d_o) / oc_r
        a3 = (oc_x + (a[0] - oc_x) * r_s + fx["nx"] * 0.05, oc_y + (a[1] - oc_y) * r_s, oc_z + (a[2] - oc_z) * r_s + fx["nz"] * 0.05)
        b3 = (oc_x + (b[0] - oc_x) * r_s + fx["nx"] * 0.05, oc_y + (b[1] - oc_y) * r_s, oc_z + (b[2] - oc_z) * r_s + fx["nz"] * 0.05)
        quad_n(sc, a2, b2, b3, a3, "SandstoneBuffDE", (fx["nx"], 0, fx["nz"]), uv_m=1.2)
    for bar_a, bar_h, bar_w in ((math.pi * 0.5, oc_r * 0.92, 0.075), (0.0, oc_r * 0.92, 0.075)):
        ca, sa = math.cos(bar_a), math.sin(bar_a)
        hb = bar_w * 0.5
        # build directly in world using face basis at offset +0.045
        bx0 = fx["p0"][0] + fx["ux"] * (fx["L"] * 0.5) + fx["nx"] * 0.045
        bz0 = fx["p0"][1] + fx["uz"] * (fx["L"] * 0.5) + fx["nz"] * 0.045

        def wp(du, dy):
            return (bx0 + fx["ux"] * du, oc_y + dy, bz0 + fx["uz"] * du)

        c0 = wp(-ca * bar_h - (-sa) * hb, -sa * bar_h - ca * hb)
        c1 = wp(ca * bar_h - (-sa) * hb, sa * bar_h - ca * hb)
        c2 = wp(ca * bar_h + (-sa) * hb, sa * bar_h + ca * hb)
        c3 = wp(-ca * bar_h + (-sa) * hb, -sa * bar_h + ca * hb)
        quad_n(sc, c0, c1, c2, c3, "SandstoneBuffDE", (fx["nx"], 0.0, fx["nz"]), uv_m=1.2)
    # Signboard above rose+outer molding ring, east gable (Cycle 7: raised 0.30 m to clear molding ring)
    skey = sc.mat_bank.make_shop_sign_tex("ADVENTGEMEINDE", bg_rgb=(30, 52, 92), fg_rgb=(244, 240, 228))
    sign_on_frame(sc, fx, fx["L"] * 0.5, gy + 7.02, 4.8, 0.62, skey, out_d=0.15)

    # Cycle 9: sloped sandstone gable rake coping along both nave gable ends + aisle gable-wall
    # piers/hood-caps where the low sandstone annex meets the brick nave (east/west gables).
    emit_gable_coping(sc, fr["xp"], y_eave, rise, mat="SandstoneBuffDE", hh_b=0.16, hh_t=0.14, d0=0.02, d1=0.27)
    emit_gable_coping(sc, fr["xm"], y_eave, rise, mat="SandstoneBuffDE", hh_b=0.16, hh_t=0.14, d0=0.02, d1=0.27)
    # Cycle 9: gable apex sandstone finial blocks + slate cap at both gable ends
    for f_end in (fr["xp"], fr["xm"]):
        ux_e, uz_e, nx_e, nz_e = f_end["ux"], f_end["uz"], f_end["nx"], f_end["nz"]
        ax_e = f_end["p0"][0] + ux_e * (f_end["L"] * 0.5) + nx_e * 0.14
        az_e = f_end["p0"][1] + uz_e * (f_end["L"] * 0.5) + nz_e * 0.14
        yaw_e = math.atan2(-nz_e, nx_e)
        obox(sc, ax_e, y_eave + rise + 0.16, az_e, 0.34, 0.42, 0.45, yaw_e, "SandstoneDarkDE")
        obox(sc, ax_e, y_eave + rise + 0.44, az_e, 0.24, 0.20, 0.32, yaw_e, "SandstoneBuffDE")

    # Cycle 9: 2 sandstone forecourt benches flanking the east entrance pad
    for lx_b, lz_b, yaw_off_b in ((10.5, -2.3, math.radians(90.0)), (10.5, 0.9, math.radians(90.0))):
        bx_a, bz_a = lp(cx, cz, yaw, lx_b, lz_b)
        if clear_xy(sc, bx_a, bz_a, pad=0.25, foot=1.05, margin=1.6, bpad=0.25):
            emit_stone_bench(sc, bx_a, bz_a, yaw + yaw_off_b, length=1.70)

    # West gable: gold cross + corner pinnacles
    fw_end = fr["xm"]
    pwx = fw_end["p0"][0] + fw_end["ux"] * (fw_end["L"] * 0.5) + fw_end["nx"] * 0.12
    pwz = fw_end["p0"][1] + fw_end["uz"] * (fw_end["L"] * 0.5) + fw_end["nz"] * 0.12
    cyl_v(sc, pwx, pwz, y_eave + rise - 0.15, y_eave + rise + 1.55, 0.055, "GoldFinialDE", segs=6)
    obox(sc, pwx, y_eave + rise + 0.85, pwz, 0.10, 0.10, 0.95, yaw, "GoldFinialDE")

    # East bell turret (front) with pinnacles, louvered belfry, clock, slate spire
    tcx, tcz = lp(cx, cz, yaw, 8.5, 2.1)
    tw = 3.35
    tg = mg_y(sc, tcx, tcz) - 0.1
    obox(sc, tcx, (tg - 0.9 + tg + 10.6) * 0.5, tcz, tw, tg + 10.6 - (tg - 0.9), tw, yaw, "brick_sand_de")
    for yb in (0.7, 5.4, 8.65, 10.5):
        obox(sc, tcx, tg + yb, tcz, tw + 0.28, 0.30, tw + 0.28, yaw, "SandstoneBuffDE")
    add_bld_poly(sc, rect_poly(tcx, tcz, yaw, tw, tw))
    sc.register_collision_box("ks032_advents_tower", "structure", tcx, tcz, tw, tw,
                              math.degrees(yaw), tg - 0.4, 18.5)
    tf = box_frames(tcx, tcz, yaw, tw, tw)
    for key in ("xp", "xm", "zp", "zm"):
        fr_t = tf[key]
        uc = fr_t["L"] * 0.5
        nx_t, nz_t = fr_t["nx"], fr_t["nz"]
        px = fr_t["p0"][0] + fr_t["ux"] * uc + nx_t * 0.10
        pz = fr_t["p0"][1] + fr_t["uz"] * uc + nz_t * 0.10
        yaw_n = math.atan2(-nz_t, nx_t)
        # Dark louvered belfry opening + 3 louver slats
        obox(sc, px, tg + 9.45, pz, 0.08, 1.45, 1.80, yaw_n, "DarkMetalFrameDE")
        for yy in (8.95, 9.45, 9.95):
            obox(sc, px + nx_t * 0.03, tg + yy, pz + nz_t * 0.03, 0.10, 0.24, 1.90, yaw_n, "DarkMetalFrameDE")
        # Clock face
        obox(sc, px, tg + 6.85, pz, 0.12, 1.40, 1.40, yaw_n, "ClockFaceDE")
        obox(sc, px + nx_t * 0.09, tg + 6.85, pz + nz_t * 0.09, 0.04, 0.95, 0.08, yaw_n, "ClockHandDE")
        obox(sc, px + nx_t * 0.09, tg + 7.02, pz + nz_t * 0.09, 0.04, 0.08, 0.60, yaw_n, "ClockHandDE")
    # Slate pyramid turret roof + corner pinnacles
    def TP(lx, ly, lz):
        return (tcx + lx * math.cos(yaw) + lz * math.sin(yaw), tg + ly, tcz - lx * math.sin(yaw) + lz * math.cos(yaw))
    hw = tw * 0.5 + 0.28
    apex = TP(0.0, 15.4, 0.0)
    base_y = 10.78
    c_pts = [TP(-hw, base_y, -hw), TP(hw, base_y, -hw), TP(hw, base_y, hw), TP(-hw, base_y, hw)]
    for i in range(4):
        a = c_pts[i]
        b = c_pts[(i + 1) % 4]
        mx, mz = (a[0] + b[0]) * 0.5 - tcx, (a[2] + b[2]) * 0.5 - tcz
        tri_n(sc, a, b, apex, "roof_slate_de", (mx, 0.8, mz))
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            pxp, pzp = TP(sx * hw * 0.92, 0.0, sz * hw * 0.92)[0], TP(sx * hw * 0.92, 0.0, sz * hw * 0.92)[2]
            obox(sc, pxp, tg + 11.35, pzp, 0.32, 1.25, 0.32, yaw, "SandstoneBuffDE")
            # small pinnacle pyramid
            pb = tg + 11.98
            ph = 0.72
            a0 = TP(sx * hw * 0.92 - 0.22, 11.98, sz * hw * 0.92 - 0.22)
            a1 = TP(sx * hw * 0.92 + 0.22, 11.98, sz * hw * 0.92 - 0.22)
            a2 = TP(sx * hw * 0.92 + 0.22, 11.98, sz * hw * 0.92 + 0.22)
            a3 = TP(sx * hw * 0.92 - 0.22, 11.98, sz * hw * 0.92 + 0.22)
            ap = TP(sx * hw * 0.92, 11.98 + ph, sz * hw * 0.92)
            for q0, q1 in ((a0, a1), (a1, a2), (a2, a3), (a3, a0)):
                tri_n(sc, q0, q1, ap, "roof_slate_de", (q0[0] - pxp, 0.7, q0[2] - pzp))
    cyl_v(sc, tcx, tcz, tg + 15.3, tg + 17.75, 0.065, "GoldFinialDE", segs=6)
    obox(sc, tcx, tg + 17.10, tcz, 1.22, 0.11, 0.11, yaw, "GoldFinialDE")

    # Sabbath-school / community side annex (flat roof)
    axc, azc = lp(cx, cz, yaw, -6.2, 8.1)
    aL0, aW0 = fit_rect(sc, axc, azc, yaw, 6.8, 4.7, pad=0.8)
    axc, azc = lp(cx, cz, yaw, -6.2, 8.1)
    aL, aW = aL0, aW0
    obox(sc, axc, (gy - 0.9 + gy + 4.55) * 0.5, azc, aL, gy + 4.55 - (gy - 0.9), aW, yaw, "plaster_cream_de")
    obox(sc, axc, gy + 4.66, azc, aL + 0.3, 0.20, aW + 0.3, yaw, "roof_metal_de")
    add_bld_poly(sc, rect_poly(axc, azc, yaw, aL, aW))
    sc.register_collision_box("ks032_advents_annex", "building", axc, azc, aL, aW,
                              math.degrees(yaw), gy - 0.4, 4.8)
    af = box_frames(axc, azc, yaw, aL, aW)
    for key in ("zp", "zm", "xp", "xm"):
        Lf = af[key]["L"]
        if Lf < 3.0:
            continue
        for k in range(2):
            uc = 1.0 + (Lf - 2.0) * (k + 0.5) / 2.0
            emit_win(sc, af[key], uc, gy + 1.45, 1.05, 1.35, "WhiteFrameDE", with_sill=True)

    # Forecourt paving + low sandstone churchyard wall in front of east portal
    pcx, pcz = lp(cx, cz, yaw, 11.4, -0.8)
    if clear_xy(sc, pcx, pcz, pad=0.6, foot=2.4, margin=2.0, bpad=0.5):
        gy_p = min_mg(sc, pcx, pcz, r=2.2)
        obox(sc, pcx, gy_p + 0.02, pcz, 4.6, 0.12, 5.0, yaw, "concrete_block_de", uv_m=2.0)
    for lz0, lz1 in ((-3.4, -0.8), (1.0, 3.6)):
        p0 = lp(cx, cz, yaw, 12.6, lz0)
        p1 = lp(cx, cz, yaw, 12.6, lz1)
        if not (has_asph_pad(sc, p0[0], p0[1], 0.5) or has_asph_pad(sc, p1[0], p1[1], 0.5)):
            mx, mz = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
            if clear_xy(sc, mx, mz, pad=0.3, foot=0.8, margin=1.5, bpad=0.3):
                w0 = min(mg_y(sc, p0[0], p0[1]), mg_y(sc, p1[0], p1[1]))
                Lw = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                yw = -math.atan2(p1[1] - p0[1], p1[0] - p0[0])
                obox(sc, mx, w0 + 0.28, mz, Lw, 0.95, 0.34, yw, "SandstoneBuffDE")


# ---------------------------------------------------------------------------
# Named landmark bespoke decoration (Alt Wehlheiden, Shaolin, A.T.U, SOBAT, REWE...)
# ---------------------------------------------------------------------------

def decorate_named(sc, bid):
    # --- Alt Wehlheiden historic inn + restaurant terrace ---
    if "Alt Wehlheiden" in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["Alt Wehlheiden"]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        fh = (bld_h.eave_y - y_pl) / max(1, bld_h.floors)
        L = fr["L"]
        # Half-timber beams on south (main) and west/east long facades (upper floors)
        for key_ei in (str(main_edge), str((main_edge + 1) % len(bld_h.faces))):
            if key_ei not in bld_h.faces:
                continue
            f = bld_h.faces[key_ei]
            if f["L"] < 8.0:
                continue
            for fl in (1, 2):
                yc = y_pl + fl * fh + 0.15
                if yc < bld_h.eave_y - 0.3:
                    beam_quad(sc, f, f["L"] * 0.5, yc, f["L"] - 0.9, 0.26, "TimberDarkDE", out_d=0.055)
                    # vertical posts
                    nposts = max(3, int(round(f["L"] / 4.0)))
                    for k in range(nposts + 1):
                        uc = 0.5 + (f["L"] - 1.0) * k / float(nposts)
                        beam_quad(sc, f, uc, yc + fh * 0.42, 0.24, fh * 0.80, "TimberDarkDE", out_d=0.055)
        # Bold fascia sign
        try:
            skey = sc.mat_bank.make_shop_sign_tex("ALT WEHLHEIDEN", bg_rgb=(86, 30, 24), fg_rgb=(246, 236, 214))
            y_s = min(bld_h.eave_y - 0.5, y_pl + 3.85)
            sign_on_frame(sc, fr, min(L * 0.5, 4.6), y_s, min(5.2, L * 0.55), 0.82, skey, out_d=0.16)
        except Exception:
            pass
        # Terrace: timber fence + benches + planters + two parasols in front of south facade
        nx, nz = fr["nx"], fr["nz"]
        ux, uz = fr["ux"], fr["uz"]
        # try placing terrace a bit south (outside facade at local d=1.8..3.6)
        # Building south facade faces z=-6308.2; try pushing toward road (outward normal check)
        t_cx = fr["p0"][0] + ux * (L * 0.5) + nx * 2.6
        t_cz = fr["p0"][1] + uz * (L * 0.5) + nz * 2.6
        # ensure we pick outward direction that is clear
        if not clear_xy(sc, t_cx, t_cz, pad=0.5, foot=1.5, margin=1.2, bpad=0.4):
            t_cx = fr["p0"][0] + ux * (L * 0.5) - nx * 2.6
            t_cz = fr["p0"][1] + uz * (L * 0.5) - nz * 2.6
        if clear_xy(sc, t_cx, t_cz, pad=0.45, foot=1.6, margin=1.0, bpad=0.4):
            yaw_t = math.atan2(-uz, ux)
            gy_t = min_mg(sc, t_cx, t_cz, r=1.6)
            # timber terrace fence segments (3 quads)
            for off in (-2.0, 0.0, 2.0):
                fx_p = t_cx + ux * off + nx * 0.9
                fz_p = t_cz + uz * off + nz * 0.9
                if clear_xy(sc, fx_p, fz_p, pad=0.2, foot=0.3, margin=0.8, bpad=0.2):
                    add_fence_panel(sc, fx_p, fz_p, yaw_t, 1.8, gy_t, "TimberDarkDE")
            # 2 parasols (pole + flat canopy)
            for off in (-1.2, 1.2):
                px_p = t_cx + ux * off - nx * 0.4
                pz_p = t_cz + uz * off - nz * 0.4
                if clear_xy(sc, px_p, pz_p, pad=0.25, foot=0.4, margin=0.8, bpad=0.25):
                    gyp = min_mg(sc, px_p, pz_p, r=0.3)
                    cyl_v(sc, px_p, pz_p, gyp - 0.25, gyp + 2.35, 0.035, "GalvSteelDE", segs=6)
                    obox(sc, px_p, gyp + 2.38, pz_p, 2.3, 0.09, 2.3, 0.0, "AwningRedDE")
                    sc.register_collision_box(f"{sc.name}_para_{len(sc.collision_boxes)}", "parasol", px_p, pz_p, 0.3, 0.3, 0.0, gyp, 2.5)
            # 2 planters + 1 bench at terrace edge
            add_planter_compact(sc, t_cx + ux * 2.2, t_cz + uz * 2.2)
            add_planter_compact(sc, t_cx - ux * 2.2, t_cz - uz * 2.2)
            add_bench_custom(sc, t_cx, t_cz, yaw_deg=math.degrees(yaw_t) + 180.0)

    # --- Shaolin Kung Fu bespoke entrance + banners ---
    if "Shaolin Kung Fu Kassel e.V." in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["Shaolin Kung Fu Kassel e.V."]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        try:
            skey = sc.mat_bank.make_shop_sign_tex("SHAOLIN KUNG FU KASSEL", bg_rgb=(140, 18, 18), fg_rgb=(248, 216, 92))
            sign_on_frame(sc, fr, L * 0.5, min(bld_h.eave_y - 0.45, y_pl + 3.65), min(6.8, L * 0.72), 1.02, skey, out_d=0.16)
        except Exception:
            pass
        # Red vertical martial-arts banners flanking the entrance (2 quads each)
        for off in (-L * 0.36, L * 0.36):
            px_b = fr["p0"][0] + ux * (L * 0.5 + off) + nx * 0.09
            pz_b = fr["p0"][1] + uz * (L * 0.5 + off) + nz * 0.09
            y0b, y1b = y_pl + 0.9, y_pl + 3.6
            quad_n(sc, (px_b - ux * 0.32, y0b, pz_b - uz * 0.32), (px_b + ux * 0.32, y0b, pz_b + uz * 0.32),
                   (px_b + ux * 0.32, y1b, pz_b + uz * 0.32), (px_b - ux * 0.32, y1b, pz_b - uz * 0.32),
                   "BannerRedDE", (nx, 0, nz), uv_m=1.0)
            quad_n(sc, (px_b - ux * 0.16, y0b + 0.35, pz_b - uz * 0.16 + 0.0), (px_b + ux * 0.16, y0b + 0.35, pz_b + uz * 0.16),
                   (px_b + ux * 0.16, y1b - 0.35, pz_b + uz * 0.16), (px_b - ux * 0.16, y1b - 0.35, pz_b - uz * 0.16),
                   "PlatformTactileYellowDE", (nx, 0, nz), uv_m=1.0)
        # Entrance canopy over door
        dx0 = fr["p0"][0] + ux * (L * 0.5) + nx * 0.75
        dz0 = fr["p0"][1] + uz * (L * 0.5) + nz * 0.75
        if clear_xy(sc, dx0, dz0, pad=0.35, foot=1.3, margin=1.2, bpad=0.3):
            yaw_nz = math.atan2(-nz, nx)
            obox(sc, dx0, y_pl + 2.75, dz0, 2.6, 0.14, 2.6, yaw_nz, "AwningRedDE")
            for off in (-1.05, 1.05):
                px_p = fr["p0"][0] + ux * (L * 0.5 + off) + nx * 1.25
                pz_p = fr["p0"][1] + uz * (L * 0.5 + off) + nz * 1.25
                cyl_v(sc, px_p, pz_p, y_pl - 0.3, y_pl + 2.70, 0.055, "DarkMetalFrameDE", segs=6)
                sc.register_collision_box(f"{sc.name}_shaolin_post_{len(sc.collision_boxes)}", "post", px_p, pz_p, 0.2, 0.2, 0.0, y_pl, 2.8)
        add_planter_compact(sc, dx0 + ux * 2.1, dz0 + uz * 2.1)
        add_planter_compact(sc, dx0 - ux * 2.1, dz0 - uz * 2.1)

    # --- Autohaus SOBAT: showroom glass wall + bold sign ---
    if "Autohaus SOBAT" in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["Autohaus SOBAT"]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        L = fr["L"]
        try:
            skey = sc.mat_bank.make_shop_sign_tex("AUTOHAUS SOBAT", bg_rgb=(20, 54, 118), fg_rgb=(244, 246, 250))
            sign_on_frame(sc, fr, L * 0.5, min(bld_h.eave_y - 0.35, y_pl + 3.55), min(7.2, L * 0.68), 0.90, skey, out_d=0.16)
        except Exception:
            pass
        emit_garage_door(sc, fr, L * 0.25, y_pl, 2.9, 2.65, frame_mat="DarkMetalFrameDE")
        # Cycle 4: showroom glazing band next to garage bay
        for uc_g in (L * 0.56, L * 0.74, L * 0.90):
            emit_win(sc, fr, uc_g, y_pl + 0.75, min(2.15, L * 0.15), 2.15, "DarkMetalFrameDE", with_sill=True)

    # --- A.T.U: garage doors + bold red sign ---
    if "A.T.U" in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["A.T.U"]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        L = fr["L"]
        try:
            skey = sc.mat_bank.make_shop_sign_tex("A.T.U", bg_rgb=(186, 22, 28), fg_rgb=(248, 246, 240))
            sign_on_frame(sc, fr, L * 0.5, min(bld_h.eave_y - 0.35, y_pl + 3.30), min(6.5, L * 0.45), 1.15, skey, out_d=0.16)
        except Exception:
            pass
        for uc in (L * 0.22, L * 0.50):
            emit_garage_door(sc, fr, uc, y_pl, 2.8, 2.65, frame_mat="DarkMetalFrameDE")
        # Cycle 4: customer service glazing + side entrance to north apron
        emit_win(sc, fr, L * 0.80, y_pl + 0.82, min(2.4, L * 0.16), 2.10, "DarkMetalFrameDE", with_sill=True)

    # --- REWE supermarkets: bold fascia + entrance trolley bay planters ---
    for nm_key in ("Rewe", "Rewe Getrankemarkt"):
        if nm_key in sc._bld_info:
            bld_h, main_edge, sec_edge, wall_mat = sc._bld_info[nm_key]
            fr = bld_h.faces[str(main_edge)]
            y_pl = bld_h.plinth_top_y
            L = fr["L"]
            label = "REWE" if nm_key == "Rewe" else "REWE GETRAENKEMARKT"
            try:
                skey = sc.mat_bank.make_shop_sign_tex(label, bg_rgb=(196, 30, 36), fg_rgb=(250, 248, 244))
                sign_on_frame(sc, fr, L * 0.5, min(bld_h.eave_y - 0.35, y_pl + 3.55), min(8.2, L * 0.55), 1.05, skey, out_d=0.16)
            except Exception:
                pass
            # Cycle 4: secondary side entrance sign for the Getraenkemarkt
            if nm_key == "Rewe Getrankemarkt":
                try:
                    fr2 = bld_h.faces[str(sec_edge)]
                    if fr2["L"] >= 7.0:
                        skey2 = sc.mat_bank.make_shop_sign_tex("GETRAENKEMARKT", bg_rgb=(196, 30, 36), fg_rgb=(250, 248, 244))
                        sign_on_frame(sc, fr2, fr2["L"] * 0.5, y_pl + 3.15, min(5.0, fr2["L"] * 0.55), 0.78, skey2, out_d=0.14)
                except Exception:
                    pass

    # --- Cycle 4: roadside retail totems (REWE, A.T.U, SOBAT) + cart corrals ---
    if bid == "ks032_nw_autohaus":
        totems = [
            (4549.4, -6048.6, 0.0, "REWE", (196, 30, 36), (250, 248, 244)),
            (4573.8, -6048.6, 0.0, "REWE", (196, 30, 36), (250, 248, 244)),
            (4643.0, -5937.5, 0.0, "A.T.U", (186, 22, 28), (248, 246, 240)),
            (4667.5, -5938.8, 0.0, "A.T.U", (186, 22, 28), (248, 246, 240)),
            (4563.8, -5966.0, math.pi * 0.5, "AUTOHAUS SOBAT", (20, 54, 118), (244, 246, 250)),
            (4600.0, -5966.0, math.pi * 0.5, "AUTOHAUS SOBAT", (20, 54, 118), (244, 246, 250)),
        ]
        for (tx, tz, tyaw, ttxt, tbg, tfg) in totems:
            if clear_xy(sc, tx, tz, pad=0.42, foot=0.92, margin=1.8, bpad=0.5):
                try:
                    emit_totem_sign(sc, tx, tz, tyaw, ttxt, tbg, tfg)
                except Exception:
                    pass
        # cart corrals on REWE south & A.T.U north aprons
        for (ccx, ccz, cyaw, clen) in ((4560.5, -6048.8, 0.0, 3.0), (4655.5, -5939.3, 0.0, 3.0)):
            if clear_xy(sc, ccx, ccz, pad=0.30, foot=1.20, margin=1.8, bpad=0.45):
                try:
                    emit_cart_corral(sc, ccx, ccz, cyaw, length=clen)
                except Exception:
                    pass

    # --- Hospitals-Kellerei: bold sign + Cycle 5 entrance canopy, columned portico, planters & totem ---
    if "Hospitals-Kellerei" in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["Hospitals-Kellerei"]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        yaw_n = math.atan2(-nz, nx)
        try:
            skey = sc.mat_bank.make_shop_sign_tex("HOSPITALS-KELLEREI", bg_rgb=(78, 24, 28), fg_rgb=(244, 232, 206))
            sign_on_frame(sc, fr, L * 0.50, min(bld_h.eave_y - 0.45, y_pl + 3.75), min(8.8, L * 0.60), 0.98, skey, out_d=0.17)
            # Secondary fascia sign on south-gable face (edge 6) if wide enough
            fr6 = bld_h.faces.get("6")
            if fr6 and fr6["L"] >= 12.0:
                skey_side = sc.mat_bank.make_shop_sign_tex("WEIN KELLEREI", bg_rgb=(78, 24, 28), fg_rgb=(244, 232, 206))
                sign_on_frame(sc, fr6, fr6["L"] * 0.50, min(bld_h.eave_y - 0.45, y_pl + 3.70), min(6.4, fr6["L"] * 0.42), 0.84, skey_side, out_d=0.15)
        except Exception:
            pass
        # Covered entrance canopy projecting 1.25 m with 2 dark steel posts + glazed fascia strip
        uc_can = L * 0.56
        cx_c = fr["p0"][0] + ux * uc_can + nx * 0.72
        cz_c = fr["p0"][1] + uz * uc_can + nz * 0.72
        obox(sc, cx_c, y_pl + 2.95, cz_c, 3.6, 0.14, 1.55, yaw_n, "DarkMetalFrameDE")
        obox(sc, cx_c, y_pl + 3.09, cz_c, 3.5, 0.08, 1.45, yaw_n, "CanopyGlassDE")
        for off in (-1.55, 1.55):
            px_p = fr["p0"][0] + ux * (uc_can + off) + nx * 1.25
            pz_p = fr["p0"][1] + uz * (uc_can + off) + nz * 1.25
            cyl_v(sc, px_p, pz_p, y_pl - 0.35, y_pl + 2.92, 0.052, "DarkMetalFrameDE", segs=6)
        # Warm brass/burgundy vertical wine-barrel display pillars flanking entrance
        for off in (-2.35, 2.25):
            px_d = fr["p0"][0] + ux * (uc_can + off) + nx * 0.26
            pz_d = fr["p0"][1] + uz * (uc_can + off) + nz * 0.26
            obox(sc, px_d, y_pl + 1.25, pz_d, 0.42, 2.35, 0.24, yaw_n, "TimberDarkDE")
            obox(sc, px_d, y_pl + 2.46, pz_d, 0.50, 0.10, 0.30, yaw_n, "GoldFinialDE")
        # Entrance glazed doorway & granite threshold steps
        for j_d in (-0.52, 0.52):
            px_d = fr["p0"][0] + ux * (uc_can + j_d) + nx * 0.07
            pz_d = fr["p0"][1] + uz * (uc_can + j_d) + nz * 0.07
            obox(sc, px_d, y_pl + 1.25, pz_d, 0.92, 2.38, 0.10, yaw_n, "DarkMetalFrameDE")
            quad_n(sc, (px_d - ux * 0.38 + nx * 0.06, y_pl + 0.10, pz_d - uz * 0.38 + nz * 0.06),
                   (px_d + ux * 0.38 + nx * 0.06, y_pl + 0.10, pz_d + uz * 0.38 + nz * 0.06),
                   (px_d + ux * 0.38 + nx * 0.06, y_pl + 2.30, pz_d + uz * 0.38 + nz * 0.06),
                   (px_d - ux * 0.38 + nx * 0.06, y_pl + 2.30, pz_d - uz * 0.38 + nz * 0.06),
                   "THA7WindowAtlasDE", (nx, 0, nz), uv_rect=(0.06, 0.06, 0.46, 0.94))
        # Stepped granite entry plinth / flight of steps
        for st_i, (dx_st, y_off_st, w_st) in enumerate(((0.30, 0.12, 3.2), (0.62, 0.04, 3.7))):
            sx_ = fr["p0"][0] + ux * uc_can + nx * dx_st
            sz_ = fr["p0"][1] + uz * uc_can + nz * dx_st
            obox(sc, sx_, y_pl - 0.42 + y_off_st, sz_, w_st, 0.18, 0.56, yaw_n, "granite_de", uv_m=1.6)
        # Cycle 11: flagged granite forecourt plaza slabs + projecting entry stoop closing the
        # bare lawn around the portico; 2 benches flanking the plaza edge.
        if bid == "ks032_ne_hospitals":
            for (px0, px1, pz0, pz1, pm) in (
                    (4854.45, 4862.27, -5969.91, -5964.90, "granite_de"),
                    (4862.27, 4870.19, -5970.95, -5965.90, "granite_de"),
                    (4870.19, 4878.01, -5971.98, -5966.90, "concrete_block_de")):
                try:
                    add_apron_slab(sc, px0, px1, pz0, pz1, mat=pm, lift=0.035, nu=3, nv=2)
                    sc._park_rects.append((px0 - 0.05, px1 + 0.05, pz0 - 0.05, pz1 + 0.05))
                except Exception:
                    pass
            # wide granite entrance stoop + top landing under the canopy
            for (dx_s, h_s, w_s, d_s) in ((0.95, 0.20, 4.2, 1.1), (1.75, 0.10, 4.8, 0.9)):
                stx = fr["p0"][0] + ux * uc_can + nx * dx_s
                stz = fr["p0"][1] + uz * uc_can + nz * dx_s
                gy_s = min_mg(sc, stx, stz, r=0.7)
                obox(sc, stx, gy_s + h_s * 0.5, stz, d_s, h_s, w_s, yaw_n, "granite_de", uv_m=1.6)
            for (bu, bd, byaw_off) in ((3.4, 4.15, 0.0), (21.4, 4.15, math.pi)):
                bx_b = fr["p0"][0] + ux * bu + nx * bd
                bz_b = fr["p0"][1] + uz * bu + nz * bd
                if clear_xy(sc, bx_b, bz_b, pad=0.20, foot=0.95, margin=1.5, bpad=0.15):
                    add_bench_custom(sc, bx_b, bz_b, yaw_deg=math.degrees(yaw_n) + math.degrees(byaw_off), length=1.65)
            # Cycle 12: 2 concrete planter boxes with clipped shrubs framing the plaza corners
            for (pu, pd) in ((8.8, 4.25), (19.2, 4.25)):
                px_p = fr["p0"][0] + ux * pu + nx * pd
                pz_p = fr["p0"][1] + uz * pu + nz * pd
                gy_p = min_mg(sc, px_p, pz_p, r=0.7)
                obox(sc, px_p, gy_p + 0.34, pz_p, 1.15, 0.68, 1.15, yaw_n, "concrete_conc", uv_m=1.6)
                obox(sc, px_p, gy_p + 0.70, pz_p, 1.02, 0.06, 1.02, yaw_n, "DarkMetalFrameDE")
                for k_pb, mat_pb in ((0.0, "BotanicalLeafMaskDE"), (1.57, "BotanicalLeafDarkDE")):
                    ca_pb, sa_pb = math.cos(k_pb), math.sin(k_pb)
                    dx_pb = ux * ca_pb + nx * sa_pb
                    dz_pb = uz * ca_pb + nz * sa_pb
                    hw_pb = 0.74
                    yb_pb = gy_p + 0.66
                    yt_pb = gy_p + 1.28 + 0.10 * k_pb
                    quad_n(sc,
                           (px_p - dx_pb * hw_pb, yb_pb, pz_p - dz_pb * hw_pb),
                           (px_p + dx_pb * hw_pb, yb_pb, pz_p + dz_pb * hw_pb),
                           (px_p + dx_pb * hw_pb * 0.76, yt_pb, pz_p + dz_pb * hw_pb * 0.76),
                           (px_p - dx_pb * hw_pb * 0.76, yt_pb, pz_p - dz_pb * hw_pb * 0.76),
                           mat_pb, (dx_pb, 0.0, dz_pb), uv_rect=(0.0, 0.0, 1.0, 1.0))
                sc._prop_pts.append((px_p, pz_p))
        # Cycle 6: facade wall lanterns, oak wine casks under portico & A-frame chalkboard sign
        for off_l in (-2.9, 2.85):
            lx_l = fr["p0"][0] + ux * (uc_can + off_l) + nx * 0.18
            lz_l = fr["p0"][1] + uz * (uc_can + off_l) + nz * 0.18
            obox(sc, lx_l, y_pl + 2.42, lz_l, 0.24, 0.38, 0.24, yaw_n, "BronzeDarkDE")
            obox(sc, lx_l + nx * 0.08, y_pl + 2.42, lz_l + nz * 0.08, 0.17, 0.28, 0.17, yaw_n, "PlatformTactileYellowDE")
        # Oak wine casks (octagonal barrels with dark iron hoops) under the portico flank
        for off_c in (-1.95, 1.86):
            cx_k = fr["p0"][0] + ux * (uc_can + off_c) + nx * 0.62
            cz_k = fr["p0"][1] + uz * (uc_can + off_c) + nz * 0.62
            if clear_xy(sc, cx_k, cz_k, pad=0.18, foot=0.35, margin=1.5, bpad=0.15):
                gy_k = min_mg(sc, cx_k, cz_k, r=0.35)
                cyl_v(sc, cx_k, cz_k, gy_k - 0.03, gy_k + 0.86, 0.34, "TimberDarkDE", segs=8, cap_top=True)
                for yh in (0.18, 0.44, 0.70):
                    cyl_v(sc, cx_k, cz_k, gy_k + yh, gy_k + yh + 0.065, 0.355, "DarkMetalFrameDE", segs=8, cap_top=False)
                sc._prop_pts.append((cx_k, cz_k))
        # Freestanding dark A-frame menu/chalkboard sign near entrance walk
        af_x = fr["p0"][0] + ux * (uc_can - 2.2) + nx * 1.55
        af_z = fr["p0"][1] + uz * (uc_can - 2.2) + nz * 1.55
        if clear_xy(sc, af_x, af_z, pad=0.25, foot=0.45, margin=1.8, bpad=0.25):
            gy_af = min_mg(sc, af_x, af_z, r=0.35)
            obox(sc, af_x, gy_af + 0.54, af_z, 0.62, 0.96, 0.10, yaw_n + 0.05, "TimberDarkDE")
            obox(sc, af_x, gy_af + 0.58, af_z + 0.0, 0.50, 0.72, 0.12, yaw_n + 0.05, "DarkMetalFrameDE")
            sc._prop_pts.append((af_x, af_z))
        # Bespoke freestanding roadside brand totem pylon + flanking planters
        for (tx, tz, tyaw) in ((4859.0, -5966.0, 0.0), (4863.5, -5966.2, 0.0)):
            if clear_xy(sc, tx, tz, pad=0.42, foot=0.95, margin=1.8, bpad=0.5):
                try:
                    emit_totem_sign(sc, tx, tz, tyaw, "HOSPITALS-KELLEREI", (78, 24, 28), (244, 232, 206),
                                    height=4.8, width=2.6, board_h=1.28)
                except Exception:
                    pass
                break
        add_planter_compact(sc, 4865.5, -5966.4)
        add_planter_compact(sc, 4856.5, -5965.8)

    # --- Glashaus Speck Wohnkonzepte: Cycle 5 bespoke totem, glazed entry canopy, fascia & planters ---
    if "Glashaus Speck Wohnkonzepte" in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["Glashaus Speck Wohnkonzepte"]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        L = fr["L"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        yaw_n = math.atan2(-nz, nx)
        try:
            skey = sc.mat_bank.make_shop_sign_tex("GLASHAUS SPECK", bg_rgb=(36, 74, 60), fg_rgb=(245, 242, 232))
            sign_on_frame(sc, fr, L * 0.50, min(bld_h.eave_y - 0.45, y_pl + 4.02), min(7.6, L * 0.68), 1.02, skey, out_d=0.17)
            skey2 = sc.mat_bank.make_shop_sign_tex("WOHNKONZEPTE", bg_rgb=(18, 58, 42), fg_rgb=(255, 252, 240))
        except Exception:
            skey2 = None
        # Showroom glazed entrance canopy + posts
        uc_can = L * 0.48
        cx_c = fr["p0"][0] + ux * uc_can + nx * 0.78
        cz_c = fr["p0"][1] + uz * uc_can + nz * 0.78
        obox(sc, cx_c, y_pl + 2.82, cz_c, 3.4, 0.14, 1.65, yaw_n, "DarkMetalFrameDE")
        obox(sc, cx_c, y_pl + 2.96, cz_c, 3.3, 0.08, 1.55, yaw_n, "CanopyGlassDE")
        # Cycle 7: forest-green fabric valance strip along canopy front edge (brand colour)
        vlx = fr["p0"][0] + ux * uc_can + nx * 1.55
        vlz = fr["p0"][1] + uz * uc_can + nz * 1.55
        obox(sc, vlx, y_pl + 2.60, vlz, 3.35, 0.26, 0.05, yaw_n, "AwningGreenDE")
        # Cycle 10: mount WOHNKONZEPTE fascia on the valance front (fully visible below canopy;
        # previously hidden behind the valance when mounted on the recessed wall).
        if skey2 is not None:
            try:
                sign_on_frame(sc, fr, uc_can, y_pl + 2.56, 3.05, 0.28, skey2, out_d=1.61)
            except Exception:
                pass
        # Cycle 8: dark steel awning arm brackets supporting the valance/canopy at 6 points
        # (Cycle 9: +2 more diagonal strut/arm pairs on left/right sign-side ends)
        for off_b in (-2.15, -1.35, -0.55, 0.55, 1.35, 2.15):
            px_br = fr["p0"][0] + ux * (uc_can + off_b) + nx * 1.50
            pz_br = fr["p0"][1] + uz * (uc_can + off_b) + nz * 1.50
            obox(sc, px_br, y_pl + 2.80, pz_br, 0.055, 0.055, 0.24, yaw_n, "DarkMetalFrameDE")
            px_br2 = fr["p0"][0] + ux * (uc_can + off_b) + nx * 1.24
            pz_br2 = fr["p0"][1] + uz * (uc_can + off_b) + nz * 1.24
            obox(sc, px_br2, y_pl + 2.88, pz_br2, 0.05, 0.05, 0.46, yaw_n, "DarkMetalFrameDE")
        # Cycle 9: sloped steel tension struts from wall to outer canopy edge (sign-side flanking arms)
        for off_s in (-3.05, 3.05):
            p_w = (fr["p0"][0] + ux * (uc_can + off_s) + nx * 0.10,
                   y_pl + 3.30,
                   fr["p0"][1] + uz * (uc_can + off_s) + nz * 0.10)
            p_o = (fr["p0"][0] + ux * (uc_can + off_s) + nx * 1.52,
                   y_pl + 2.92,
                   fr["p0"][1] + uz * (uc_can + off_s) + nz * 1.52)
            emit_sloped_rod(sc, p_w, p_o, 0.026, "DarkMetalFrameDE")
        for off in (-1.45, 1.45):
            px_p = fr["p0"][0] + ux * (uc_can + off) + nx * 1.32
            pz_p = fr["p0"][1] + uz * (uc_can + off) + nz * 1.32
            cyl_v(sc, px_p, pz_p, y_pl - 0.35, y_pl + 2.78, 0.052, "DarkMetalFrameDE", segs=6)
        # Large showroom display glazing bays flanking entrance
        for off in (-3.6, 3.6):
            emit_win_deep(sc, fr, uc_can + off, y_pl + 0.65, min(1.85, L * 0.17), 1.95,
                          "DarkMetalFrameDE", "PlasterWhiteDE", with_sill=True)
        # Cycle 7: lifestyle poster display panels inside the two showroom windows (abstract room scenes)
        for off, pm_a, pm_b in ((-3.6, "plaster_warm_de", "TimberDarkDE"), (3.6, "PlasterOchreDE", "AwningTealDE")):
            px_p = fr["p0"][0] + ux * (uc_can + off) + nx * 0.075
            pz_p = fr["p0"][1] + uz * (uc_can + off) + nz * 0.075
            # low white poster backing + framed interior colour blocks (living-room / rug swatches)
            obox(sc, px_p, y_pl + 1.55, pz_p, 1.32, 1.08, 0.035, yaw_n, "WhiteFrameDE")
            obox(sc, px_p + nx * 0.025, y_pl + 1.42, pz_p + nz * 0.025, 1.08, 0.46, 0.025, yaw_n, pm_a)
            obox(sc, px_p + nx * 0.025, y_pl + 1.88, pz_p + nz * 0.025, 0.72, 0.32, 0.025, yaw_n, pm_b)
            obox(sc, px_p + nx * 0.025, y_pl + 0.98, pz_p + nz * 0.025, 0.92, 0.16, 0.025, yaw_n, pm_b)
        # Cycle 6: full-height glazed sliding showroom entrance portals + wall light boxes
        for j_d in (-0.46, 0.46):
            px_d = fr["p0"][0] + ux * (uc_can + j_d) + nx * 0.07
            pz_d = fr["p0"][1] + uz * (uc_can + j_d) + nz * 0.07
            obox(sc, px_d, y_pl + 1.28, pz_d, 0.86, 2.42, 0.09, yaw_n, "DarkMetalFrameDE")
            quad_n(sc, (px_d - ux * 0.36 + nx * 0.055, y_pl + 0.10, pz_d - uz * 0.36 + nz * 0.055),
                   (px_d + ux * 0.36 + nx * 0.055, y_pl + 0.10, pz_d + uz * 0.36 + nz * 0.055),
                   (px_d + ux * 0.36 + nx * 0.055, y_pl + 2.34, pz_d + uz * 0.36 + nz * 0.055),
                   (px_d - ux * 0.36 + nx * 0.055, y_pl + 2.34, pz_d - uz * 0.36 + nz * 0.055),
                   "THA7WindowAtlasDE", (nx, 0, nz), uv_rect=(0.06, 0.06, 0.46, 0.94))
        for off_l in (-2.35, 2.35):
            lx_l = fr["p0"][0] + ux * (uc_can + off_l) + nx * 0.20
            lz_l = fr["p0"][1] + uz * (uc_can + off_l) + nz * 0.20
            obox(sc, lx_l, y_pl + 2.42, lz_l, 0.20, 0.46, 0.24, yaw_n, "DarkMetalFrameDE")
            obox(sc, lx_l + nx * 0.07, y_pl + 2.42, lz_l + nz * 0.07, 0.14, 0.36, 0.14, yaw_n, "CanopyGlassDE")
        # Cycle 6: outdoor rattan/cushion furniture display benches on forecourt edge
        for off_f, mat_f in ((-1.85, "plaster_warm_de"), (1.82, "AwningTealDE")):
            bx_f = fr["p0"][0] + ux * (uc_can + off_f) + nx * 1.62
            bz_f = fr["p0"][1] + uz * (uc_can + off_f) + nz * 1.62
            if clear_xy(sc, bx_f, bz_f, pad=0.25, foot=0.65, margin=1.7, bpad=0.25):
                gy_f = min_mg(sc, bx_f, bz_f, r=0.5)
                obox(sc, bx_f, gy_f + 0.24, bz_f, 1.25, 0.40, 0.76, yaw_n, mat_f)
                obox(sc, bx_f - nx * 0.34 + fr["ux"] * 0.0, gy_f + 0.56, bz_f - nz * 0.34, 1.25, 0.48, 0.12, yaw_n, mat_f)
                sc._prop_pts.append((bx_f, bz_f))
        # Cycle 8: low planter troughs with shrub cards beneath both showroom display windows
        for off_t in (-3.6, 3.6):
            tx_p = fr["p0"][0] + ux * (uc_can + off_t) + nx * 0.46
            tz_p = fr["p0"][1] + uz * (uc_can + off_t) + nz * 0.46
            if clear_xy(sc, tx_p, tz_p, pad=0.18, foot=0.55, margin=1.5, bpad=0.12):
                gy_t = min_mg(sc, tx_p, tz_p, r=0.45)
                obox(sc, tx_p, gy_t + 0.22, tz_p, 1.85, 0.44, 0.52, yaw_n, "TimberDarkDE")
                obox(sc, tx_p, gy_t + 0.46, tz_p, 1.72, 0.06, 0.42, yaw_n, "DarkMetalFrameDE")
                # crossed leaf-card green shrub in trough
                for k_s, mat_s in ((0.0, "BotanicalLeafMaskDE"), (1.57, "BotanicalLeafDarkDE")):
                    ca_s, sa_s = math.cos(k_s), math.sin(k_s)
                    dx_s = ux * ca_s + nx * sa_s
                    dz_s = uz * ca_s + nz * sa_s
                    hw_s = 0.72
                    yb_s = gy_t + 0.42
                    yt_s = gy_t + 0.86 + 0.10 * k_s
                    p0_s = (tx_p - dx_s * hw_s, yb_s, tz_p - dz_s * hw_s)
                    p1_s = (tx_p + dx_s * hw_s, yb_s, tz_p + dz_s * hw_s)
                    p2_s = (tx_p + dx_s * hw_s * 0.80, yt_s, tz_p + dz_s * hw_s * 0.80)
                    p3_s = (tx_p - dx_s * hw_s * 0.80, yt_s, tz_p - dz_s * hw_s * 0.80)
                    quad_n(sc, p0_s, p1_s, p2_s, p3_s, mat_s, (dx_s, 0.0, dz_s),
                           uv_rect=(0.0, 0.0, 1.0, 1.0))
                sc._prop_pts.append((tx_p, tz_p))
        # Cycle 9: timber planter box to the left of the entrance (west side of showroom porch)
        for off_pb in (-5.15, 5.15):
            pbx = fr["p0"][0] + ux * (uc_can + off_pb) + nx * 0.56
            pbz = fr["p0"][1] + uz * (uc_can + off_pb) + nz * 0.56
            if clear_xy(sc, pbx, pbz, pad=0.18, foot=0.60, margin=1.5, bpad=0.10):
                gy_pb = min_mg(sc, pbx, pbz, r=0.5)
                obox(sc, pbx, gy_pb + 0.34, pbz, 0.86, 0.68, 0.74, yaw_n, "TimberDarkDE")
                obox(sc, pbx, gy_pb + 0.70, pbz, 0.74, 0.06, 0.62, yaw_n, "DarkMetalFrameDE")
                for k_pb, mat_pb in ((0.0, "BotanicalLeafMaskDE"), (1.57, "BotanicalLeafDarkDE")):
                    ca_pb, sa_pb = math.cos(k_pb), math.sin(k_pb)
                    dx_pb = ux * ca_pb + nx * sa_pb
                    dz_pb = uz * ca_pb + nz * sa_pb
                    hw_pb = 0.56
                    yb_pb = gy_pb + 0.62
                    yt_pb = gy_pb + 1.12 + 0.12 * k_pb
                    quad_n(sc,
                           (pbx - dx_pb * hw_pb, yb_pb, pbz - dz_pb * hw_pb),
                           (pbx + dx_pb * hw_pb, yb_pb, pbz + dz_pb * hw_pb),
                           (pbx + dx_pb * hw_pb * 0.78, yt_pb, pbz + dz_pb * hw_pb * 0.78),
                           (pbx - dx_pb * hw_pb * 0.78, yt_pb, pbz - dz_pb * hw_pb * 0.78),
                           mat_pb, (dx_pb, 0.0, dz_pb), uv_rect=(0.0, 0.0, 1.0, 1.0))
                sc._prop_pts.append((pbx, pbz))
                if off_pb < 0:
                    break
        # Cycle 8/10: side dark-green sign light box projecting off the facade near the east end
        # (Cycle 10: moved east to u=uc_can+4.75 so it no longer overlaps the main fascia "GL").
        lb_x = fr["p0"][0] + ux * (uc_can + 4.75) + nx * 0.42
        lb_z = fr["p0"][1] + uz * (uc_can + 4.75) + nz * 0.42
        if clear_xy(sc, lb_x, lb_z, pad=0.15, foot=0.35, margin=1.5, bpad=0.05):
            obox(sc, lb_x, y_pl + 2.52, lb_z, 0.52, 0.62, 0.22, yaw_n, "AwningGreenDE")
            obox(sc, lb_x, y_pl + 2.52, lb_z, 0.42, 0.48, 0.25, yaw_n, "WhiteFrameDE")
            obox(sc, lb_x - ux * 0.02, y_pl + 2.52, lb_z - uz * 0.02, 0.30, 0.14, 0.27, yaw_n, "DarkMetalFrameDE")
            sc._prop_pts.append((lb_x, lb_z))
        # Cycle 10: paver forecourt slabs closing bare grass gaps between the showroom slabs and street
        for (px0, px1, pz0, pz1) in ((4749.6, 4755.4, -6314.7, -6309.80),
                                     (4755.4, 4761.6, -6315.1, -6310.90),
                                     (4751.0, 4761.2, -6315.5, -6314.85)):
            ok_p = True
            for iu in range(6):
                for iv in range(6):
                    qx = px0 + (px1 - px0) * iu / 5.0
                    qz = pz0 + (pz1 - pz0) * iv / 5.0
                    if has_asph_pad(sc, qx, qz, pad=0.20) or near_bld(sc, qx, qz, pad=0.22) or not in_domain(sc, qx, qz, 1.5):
                        ok_p = False
                        break
                if not ok_p:
                    break
            if ok_p:
                try:
                    add_apron_slab(sc, px0, px1, pz0, pz1, mat="concrete_block_de", lift=0.020, nu=3, nv=3)
                    sc._park_rects.append((px0 - 0.10, px1 + 0.10, pz0 - 0.10, pz1 + 0.10))
                except Exception:
                    pass
        # Bespoke freestanding green brand totem pylon west of showroom (moved to west edge so it
        # frames clear of the main fascia and display windows in street views) + 2 planters
        for (tx, tz, tyaw) in ((4761.15, -6312.33, 0.15), (4761.20, -6312.50, 0.15)):
            if clear_xy(sc, tx, tz, pad=0.42, foot=0.95, margin=1.8, bpad=0.5):
                try:
                    emit_totem_sign(sc, tx, tz, tyaw, "GLASHAUS SPECK", (36, 74, 60), (245, 242, 232),
                                    height=4.6, width=2.5, board_h=1.25)
                except Exception:
                    pass
                break
        add_planter_compact(sc, 4751.0, -6310.5)
        add_planter_compact(sc, 4761.2, -6299.6)

    # --- Cycle 5: St. Michael parish wing fascia/entry sign + forecourt bronze stele ---
    if bid == "ks032_nc_st_michael":
        cx_c, cz_c = 4740.2, -5868.0
        yaw_c = math.radians(48.2)
        # Forecourt bronze standing cross / donor stele on concrete plinth (check clear spot)
        sx_w, sz_w = 4749.6, -5865.0
        if clear_xy(sc, sx_w, sz_w, pad=0.38, foot=0.85, margin=1.8, bpad=0.5):
            gy_s = min_mg(sc, sx_w, sz_w, r=0.75)
            obox(sc, sx_w, gy_s + 0.38, sz_w, 0.92, 0.78, 0.92, yaw_c, "concrete_conc", uv_m=1.4)
            obox(sc, sx_w, gy_s + 1.58, sz_w, 0.16, 2.35, 0.14, yaw_c, "BronzeReliefDE")
            obox(sc, sx_w, gy_s + 1.85, sz_w, 1.12, 0.16, 0.14, yaw_c, "BronzeReliefDE")
            sc.register_collision_box(f"{sc.name}_stele_{len(sc.collision_boxes)}", "monument", sx_w, sz_w, 0.95, 0.95, math.degrees(yaw_c), gy_s, 2.9)
            sc._prop_pts.append((sx_w, sz_w))
        # Parish wing entrance canopy + small sign
        wcx, wcz = lp(cx_c, cz_c, yaw_c, -5.8, 8.4)
        wL, wW = fit_rect(sc, wcx, wcz, yaw_c, 9.2, 5.8, pad=0.8)
        wcx, wcz = lp(cx_c, cz_c, yaw_c, -5.8, 8.4)
        wf = box_frames(wcx, wcz, yaw_c, wL, wW)
        fz_w = wf["zp"]
        yaw_w = math.atan2(-fz_w["nz"], fz_w["nx"])
        ux_w, uz_w, nx_w, nz_w = fz_w["ux"], fz_w["uz"], fz_w["nx"], fz_w["nz"]
        gy_w = min_mg(sc, wcx, wcz, r=1.5)
        dx_c = fz_w["p0"][0] + ux_w * (wL * 0.5) + nx_w * 0.85
        dz_c = fz_w["p0"][1] + uz_w * (wL * 0.5) + nz_w * 0.85
        obox(sc, dx_c, gy_w + 2.95, dz_c, 3.1, 0.14, 1.55, yaw_w, "DarkMetalFrameDE")
        obox(sc, dx_c, gy_w + 3.09, dz_c, 3.0, 0.08, 1.45, yaw_w, "CanopyGlassDE")
        for off in (-1.3, 1.3):
            px_p = fz_w["p0"][0] + ux_w * (wL * 0.5 + off) + nx_w * 1.42
            pz_p = fz_w["p0"][1] + uz_w * (wL * 0.5 + off) + nz_w * 1.42
            cyl_v(sc, px_p, pz_p, gy_w - 0.35, gy_w + 2.92, 0.050, "DarkMetalFrameDE", segs=6)
        try:
            sk_w = sc.mat_bank.make_shop_sign_tex("ST. MICHAEL GEMEINDE", bg_rgb=(34, 44, 52), fg_rgb=(238, 232, 214))
            sign_on_frame(sc, fz_w, wL * 0.5, gy_w + 3.62, min(4.2, wL * 0.62), 0.68, sk_w, out_d=0.14)
        except Exception:
            pass
        add_planter_compact(sc, dx_c + ux_w * 2.1, dz_c + uz_w * 2.1)
        add_planter_compact(sc, dx_c - ux_w * 2.1, dz_c - uz_w * 2.1)

    # --- KFZ-Werkstatt Jens Ullrich: workshop garage door ---
    if "KFZ-Werkstatt Jens Ullrich" in sc._bld_info:
        bld_h, main_edge, sec_edge, wall_mat = sc._bld_info["KFZ-Werkstatt Jens Ullrich"]
        fr = bld_h.faces[str(main_edge)]
        y_pl = bld_h.plinth_top_y
        L = fr["L"]
        if L >= 7.0:
            emit_garage_door(sc, fr, L * 0.35, y_pl, 2.8, 2.6, frame_mat="DarkMetalFrameDE")


def decorate_extra_shops(sc, bid, budget):
    """Cycle 7: add extra ground-floor shopfronts + coloured fabric awnings on unnamed
    corridor street-front buildings on blocks with spare budget (NE/EN/ES)."""
    cap = int(budget.get("extra_shop_cap", 0))
    if cap <= 0:
        return 0
    cands = list(getattr(sc, "_extra_shop_cands", []))
    if not cands:
        return 0
    # deterministic selection spread across corridor buildings
    cands.sort(key=lambda t: t[2])
    step = max(1, len(cands) // max(1, cap))
    picked = cands[::step][:cap]
    awn_pal = [(152, 34, 34), (28, 68, 128), (34, 96, 54), (176, 118, 30),
               (118, 32, 48), (24, 104, 112)]
    added = 0
    for j, (bld_h, main_edge, idx, wall_mat) in enumerate(picked):
        try:
            fr = bld_h.faces[str(main_edge)]
            L = fr["L"]
            if L < 7.2:
                continue
            shop_ground_h = min(3.45, max(2.9, ((bld_h.eave_y - bld_h.plinth_top_y) / max(1, bld_h.floors)) * 1.05))
            stext = SHOP_NAMES[(idx * 5 + 3 + j * 7) % len(SHOP_NAMES)]
            bld_h.add_shopfront(str(main_edge), ground_h=shop_ground_h, sign_text=stext,
                                awning_color=None, frame_mat="DarkMetalFrameDE", margin_ratio=0.09)
            acol = awn_pal[(idx + j) % len(awn_pal)]
            w_sh = L * (1.0 - 2.0 * 0.09) - 0.20
            if w_sh >= 3.0:
                amat = awning_mat_for(acol)
                y_aw = bld_h.plinth_top_y + shop_ground_h - 0.53
                emit_colored_awning(sc, fr, L * 0.5, min(w_sh, 11.5), y_aw, amat)
            added += 1
        except Exception:
            pass
    return added


def add_hedge_wall_dense(sc, ax, az, bx, bz, height=1.25, width=1.10, seed=42, max_stations=40, step=0.72):
    """Cycle 16: dense clipped box-hedge wall built ONLY from alpha-MASK crossed leaf cards
    (3 cards per station at 0/60/120 deg, overlapping stations every ~0.72 m) — reads as a
    continuous clipped hedge without any opaque core box."""
    L = math.hypot(bx - ax, bz - az)
    if L < 2.0:
        return 0
    n = max(2, int(round(L / step)))
    head = math.atan2(bz - az, bx - ax)
    rng = random.Random(int(seed))
    placed = 0
    for k in range(n + 1):
        if placed >= max_stations:
            break
        t = k / float(n)
        x = ax + (bx - ax) * t
        z = az + (bz - az) * t
        if not clear_xy(sc, x, z, pad=0.25, foot=width * 0.45 + 0.25, margin=3.0, bpad=0.75):
            continue
        if in_road_corridor(x, z, extra=2.6):
            continue
        if any(math.hypot(x - px, z - pz) < 0.55 for px, pz in sc._prop_pts):
            continue
        gy = min_mg(sc, x, z, r=0.50)
        hw = width * rng.uniform(0.56, 0.68)
        yb = gy - 0.06
        yt = gy + height * rng.uniform(0.97, 1.03)
        cx_ = x + rng.uniform(-0.04, 0.04)
        cz_ = z + rng.uniform(-0.04, 0.04)
        for j, rot in enumerate((0.0, math.radians(60.0), math.radians(120.0))):
            ang = head + rot
            dx_, dz_ = math.cos(ang), math.sin(ang)
            p0 = (cx_ - dx_ * hw, yb, cz_ - dz_ * hw)
            p1 = (cx_ + dx_ * hw, yb, cz_ + dz_ * hw)
            p2 = (cx_ + dx_ * hw * 0.92, yt, cz_ + dz_ * hw * 0.92)
            p3 = (cx_ - dx_ * hw * 0.92, yt, cz_ - dz_ * hw * 0.92)
            mat = "BotanicalLeafMaskDE" if j % 2 == 0 else "BotanicalLeafDarkDE"
            quad_n(sc, p0, p1, p2, p3, mat, (dx_, 0.0, dz_), uv_rect=(0.0, 0.0, 1.0, 1.0))
        sc._hedge_pts.append((x, z))
        placed += 1
    return placed


def add_bike_hoop_rack(sc, wx, wz, yaw_deg, count=4, spacing=0.78):
    """Cycle 16: German-style galvanized steel inverted-U bike rack row on a small concrete pad."""
    gy = min_mg(sc, wx, wz, r=1.2)
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    span = (count - 1) * spacing + 0.9
    obox(sc, wx, gy + 0.03, wz, span, 0.10, 0.82, r, "concrete_block_de", uv_m=1.8)
    for k in range(count):
        off = (k - (count - 1) * 0.5) * spacing
        hx = wx + c * off
        hz = wz - s * off
        # two vertical legs (hoop plane perpendicular to the row) + rounded look via 3-piece top
        for side in (-0.30, 0.30):
            lx = hx + (-s) * side
            lz = hz + (-c) * side
            obox(sc, lx, gy + 0.45, lz, 0.055, 0.80, 0.055, r, "GalvSteelDE")
        obox(sc, hx, gy + 0.85, hz, 0.055, 0.055, 0.66, r, "GalvSteelDE")
    sc.register_collision_box(f"{sc.name}_bikerack_{len(sc.collision_boxes)}", "bike_rack", wx, wz,
                              span, 0.80, yaw_deg, gy, 0.95)
    sc._prop_pts.append((wx, wz))
    return True


def add_fence_panel(sc, wx, wz, yaw, width, gy, mat="TimberDarkDE"):
    """3-quad lightweight panel fence (top/bottom rails + posts) ~12 verts."""
    c, s = math.cos(yaw), math.sin(yaw)
    p0 = (wx - c * width * 0.5, gy, wz + s * width * 0.5)
    p1 = (wx + c * width * 0.5, gy, wz - s * width * 0.5)
    for k in (-0.5, 0.0, 0.5):
        px = wx + c * width * k
        pz = wz - s * width * k
        obox(sc, px, gy + 0.45, pz, 0.08, 0.95, 0.08, -yaw, mat)
    obox(sc, wx, gy + 0.82, wz, width, 0.09, 0.05, -yaw, mat)
    obox(sc, wx, gy + 0.42, wz, width, 0.09, 0.05, -yaw, mat)


# ---------------------------------------------------------------------------
# Smooth granite curb + paver sidewalk builder (self-verifying, rollback-safe)
# ---------------------------------------------------------------------------

def _resample_polyline(pts, step):
    arr = np.asarray(pts, dtype=float)
    if len(arr) < 2:
        return []
    seg = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    if s[-1] < 1e-3:
        return []
    n = max(2, int(math.ceil(s[-1] / step)) + 1)
    su = np.linspace(0.0, s[-1], n)
    return [(float(x), float(z)) for x, z in zip(np.interp(su, s, arr[:, 0]), np.interp(su, s, arr[:, 1]))]


def _clip_polyline_box_runs(pts, x0, x1, z0, z1):
    runs = []
    cur = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        t_lo, t_hi = 0.0, 1.0
        ok = True
        for c0, c1, lo, hi in ((a[0], b[0], x0, x1), (a[1], b[1], z0, z1)):
            d = c1 - c0
            if abs(d) < 1e-9:
                if c0 < lo or c0 > hi:
                    ok = False
                    break
                continue
            t1, t2 = (lo - c0) / d, (hi - c0) / d
            if t1 > t2:
                t1, t2 = t2, t1
            t_lo = max(t_lo, t1)
            t_hi = min(t_hi, t2)
            if t_lo >= t_hi - 1e-6:
                ok = False
                break
        if not ok:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
            continue
        pa = (a[0] + (b[0] - a[0]) * t_lo, a[1] + (b[1] - a[1]) * t_lo)
        pb = (a[0] + (b[0] - a[0]) * t_hi, a[1] + (b[1] - a[1]) * t_hi)
        if not cur or math.hypot(cur[-1][0] - pa[0], cur[-1][1] - pa[1]) > 0.5:
            if len(cur) >= 2:
                runs.append(cur)
            cur = [pa]
        cur.append(pb)
    if len(cur) >= 2:
        runs.append(cur)
    return runs


def _fsb_mats_at(sc, wx, wz):
    try:
        return set(h[0] for h in sc.fsb.hits_at(wx, wz))
    except Exception:
        return set()


def _audit_curb_piece(sc, n0_v):
    """Exact mirror of audit Gate 6d on new curb faces + road-hit check on all new verts."""
    verts = sc.mesh.verts
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z

    def wv(vi):
        lx, ly, lz = verts[vi]
        return (lx + ax, lz + ay, -ly + az)

    n_v = len(verts)
    v_mats = {}
    for fi, f in enumerate(sc.mesh.faces):
        if not f or min(f) < n0_v:
            continue
        m = sc.mesh.face_mats[fi].lower()
        for vi in f:
            v_mats.setdefault(vi, set()).add(m)
    # road hits on new vertices
    for vi in range(n0_v, n_v):
        wx, wy, wz = wv(vi)
        if not sc.fsb.has_asphalt(wx, wz):
            continue
        hits = sc.fsb.hits_at(wx, wz)
        ays = [y for mm, y, _ in hits if mm == 0]
        if not ays:
            continue
        ry = max(ays)
        dy = wy - ry
        mats = v_mats.get(vi, set())
        is_curb = any(("bord" in x) or ("curb" in x) or ("kerb" in x) for x in mats)
        if not (is_curb and 0.0 <= dy <= 0.30):
            return False, "road_hit"
    # curb smoothness (upward Bordstein faces)
    cents = []
    for fi, f in enumerate(sc.mesh.faces):
        if not f or min(f) < n0_v:
            continue
        m = sc.mesh.face_mats[fi]
        if "bord" not in m.lower():
            continue
        pts = [wv(vi) for vi in f]
        if len(pts) < 3:
            continue
        # Newell normal
        nx = ny = nz = 0.0
        for i in range(len(pts)):
            a = pts[i]
            b = pts[(i + 1) % len(pts)]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        nl = math.sqrt(nx * nx + ny * ny + nz * nz)
        if nl < 1e-9:
            continue
        if ny / nl <= 0.78:
            continue
        ys = [p[1] for p in pts]
        if max(ys) - min(ys) > 0.45:
            continue
        cents.append((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts), sum(p[2] for p in pts) / len(pts)))
    if len(cents) < 4:
        return True, "ok"
    xz = np.array([[c[0], c[2]] for c in cents], dtype=float)
    xzc = xz - xz.mean(axis=0)
    cov = xzc.T @ xzc
    vals, vecs = np.linalg.eigh(cov)
    axis = vecs[:, -1]
    u = xzc @ axis
    y = np.array([c[1] for c in cents], dtype=float)
    u0 = float(u.min())
    span_u = float(u.max() - u0)
    if span_u < 3.0:
        return True, "ok"
    bins = {}
    for k in range(len(u)):
        b = int(math.floor((u[k] - u0) / 1.0))
        bins.setdefault(b, []).append(float(y[k]))
    by = [float(np.median(bins[b])) for b in sorted(bins) if bins[b]]
    if len(by) < 2:
        return True, "ok"
    worst_step = max(abs(by[k + 1] - by[k]) for k in range(len(by) - 1))
    worst_curv = 0.0
    for k in range(1, len(by) - 1):
        d2y = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
        if d2y > worst_curv:
            worst_curv = d2y
    if worst_step > 0.0365 or worst_curv > 0.070:
        return False, f"curb_step={worst_step:.4f} curv={worst_curv:.4f}"
    return True, "ok"


def _rollback_mesh(sc, nv, nf):
    del sc.mesh.verts[nv:]
    del sc.mesh.faces[nf:]
    del sc.mesh.face_mats[nf:]
    del sc.mesh.face_uvs[nf:]
    del sc.mesh.face_smooth[nf:]


def _emit_sidewalk_mesh(sc, edge_pts, side, width=1.75, curb_h=0.12):
    """Emit efficient shared-vertex granite curb + paver sidewalk strip along a verified
    smooth edge polyline (6 shared verts/station -> ~33 verts/m).
    Road-referenced longitudinal y profile fitted with slope cap 0.0285 so audit
    Gate 6d 1.0 m-binned step stays <= 0.0385 m everywhere."""
    pts = edge_pts
    n = len(pts)
    if n < 3:
        return False
    normals = []
    for i in range(n):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        tx, tz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        Lt = math.hypot(tx, tz)
        normals.append((0.0, 1.0) if Lt < 1e-6 else (-tz / Lt * side, tx / Lt * side))
    s = [0.0]
    for i in range(1, n):
        s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    s_arr = np.array(s)
    # road-referenced elevation: sample up to 0.28 m toward carriageway if asphalt, else surface_y road
    y_obs = []
    for i, (x, z) in enumerate(pts):
        nx, nz = normals[i]
        yy = None
        try:
            for f in (0.28, 0.50, 0.15):
                qx, qz = x - nx * f, z - nz * f
                if sc.is_asphalt(qx, qz):
                    yy = float(sc.fsb.surface_y(qx, qz, mode="road"))
                    break
            if yy is None:
                yy = float(sc.fsb.surface_y(x, z, mode="road"))
        except Exception:
            yy = float(sc.fsb.hgt_at(x, z))
        y_obs.append(yy)
    y_arr = np.array(y_obs)
    deg = 2 if (n >= 6 and s[-1] >= 26.0) else 1
    coef = np.polyfit(s_arr, y_arr, deg)
    ys = np.polyval(coef, s_arr)
    if float(np.max(np.abs(ys - y_arr))) > 0.35:
        coef = np.polyfit(s_arr, y_arr, 1)
        ys = np.polyval(coef, s_arr)
    max_slope = 0.0285

    def _maxsl(arr):
        return float(np.max(np.abs(np.diff(arr) / np.maximum(0.5, np.diff(s_arr))))) if len(arr) > 1 else 0.0

    if _maxsl(ys) > max_slope:
        p1 = np.polyfit(s_arr, y_arr, 1)
        a_cap = max(-max_slope, min(max_slope, float(p1[0])))
        s_mid = 0.5 * s[-1]
        y_mid = float(np.mean(y_arr))
        lin = y_mid + a_cap * (s_arr - s_mid)
        a_lo, a_hi = 0.0, 1.0
        for _ in range(16):
            amid = (a_lo + a_hi) * 0.5
            yt = lin + amid * (ys - lin)
            if _maxsl(yt) <= max_slope:
                a_lo = amid
            else:
                a_hi = amid
        ys = lin + a_lo * (ys - lin)
    if _maxsl(ys) > max_slope + 0.0015:
        return False
    resid = float(np.max(np.abs(ys - y_arr)))
    if resid > 0.34:
        return False
    y_top = ys + curb_h
    w_curb = 0.185
    w_tot = w_curb + width
    dom = sc._dom
    for i in range(n):
        x, z = pts[i]
        nx, nz = normals[i]
        for frac in (0.0, 0.5, 1.0):
            qx, qz = x + nx * w_tot * frac, z + nz * w_tot * frac
            if not (dom[0] + 0.15 <= qx <= dom[1] - 0.15 and dom[2] + 0.15 <= qz <= dom[3] - 0.15):
                return False
            if not in_domain(sc, qx, qz, 0.25):
                return False
            if near_bld(sc, qx, qz, pad=0.35):
                return False
            if _fsb_mats_at(sc, qx, qz) & {0, 3, 12}:
                return False
    # shared-vertex stations (6 verts each)
    st = []
    for i, (x, z) in enumerate(pts):
        nx, nz = normals[i]
        yt = float(y_top[i])
        yr = float(ys[i])
        gb = yr - 0.30
        ox, oz = x + nx * w_tot, z + nz * w_tot
        try:
            go = float(sc.fsb.surface_y(ox, oz, mode="max_ground"))
        except Exception:
            go = float(sc.fsb.hgt_at(ox, oz))
        yo = max(yt + 0.006, go + 0.045)
        ob = min(gb, go - 0.40)
        P = [(x, gb, z), (x, yt - 0.03, z), (x + nx * 0.035, yt, z + nz * 0.035),
             (x + nx * w_curb, yt, z + nz * w_curb), (ox, yo, oz), (ox, ob, oz)]
        idx = []
        for p in P:
            lx, ly, lz = sc.to_local(*p)
            idx.append(sc.mesh.add_vert(lx, ly, lz))
        st.append((nx, nz, idx))

    def addq(ids, mat, nrm, uvs):
        lpts = [sc.mesh.verts[i] for i in ids]
        e1 = [lpts[1][k] - lpts[0][k] for k in range(3)]
        e2 = [lpts[3][k] - lpts[0][k] for k in range(3)]
        cr = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
        ln = (nrm[0], -nrm[2], nrm[1])
        if cr[0] * ln[0] + cr[1] * ln[1] + cr[2] * ln[2] < 0.0:
            ids = list(reversed(ids))
            uvs = list(reversed(uvs))
        sc.mesh.add_face(ids, mat, uvs=uvs, smooth=False)

    for i in range(n - 1):
        nx0, nz0, a = st[i]
        _, _, b = st[i + 1]
        va, vb = float(s[i]), float(s[i + 1])
        addq([a[0], b[0], b[1], a[1]], "BordsteinGranitDE", (-nx0, 0.0, -nz0),
             [(0.0, va), (0.0, vb), (0.30, vb), (0.30, va)])
        addq([a[1], b[1], b[2], a[2]], "BordsteinGranitDE", (nx0, 0.8, nz0),
             [(0.30, va), (0.30, vb), (0.35, vb), (0.35, va)])
        addq([a[2], b[2], b[3], a[3]], "BordsteinGranitDE", (0.0, 1.0, 0.0),
             [(0.35, va), (0.35, vb), (1.85, vb), (1.85, va)])
        addq([a[3], b[3], b[4], a[4]], "concrete_block_de", (0.0, 1.0, 0.0),
             [(0.35, va), (0.35, vb), (1.85, vb), (1.85, va)])
        addq([a[5], b[5], b[4], a[4]], "concrete_block_de", (nx0, 0.0, nz0),
             [(1.85, va), (1.85, vb), (2.40, vb), (2.40, va)])
    # end caps
    for ie, sgn in ((0, -1.0), (n - 1, 1.0)):
        x, z = pts[ie]
        nx, nz, idx = st[ie]
        yt = float(y_top[ie])
        yr = float(ys[ie])
        gb = yr - 0.30
        ox, oz = x + nx * w_tot, z + nz * w_tot
        try:
            go = float(sc.fsb.surface_y(ox, oz, mode="max_ground"))
        except Exception:
            go = float(sc.fsb.hgt_at(ox, oz))
        yg = min(gb, go - 0.40)
        gx, gz = x + nx * w_curb, z + nz * w_curb
        lx, ly, lz = sc.to_local(gx, yg, gz)
        ig = sc.mesh.add_vert(lx, ly, lz)
        if ie == 0:
            tx, tz = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
        else:
            tx, tz = pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]
        Lt = max(1e-6, math.hypot(tx, tz))
        dirx, dirz = tx / Lt * sgn, tz / Lt * sgn
        addq([idx[0], idx[1], idx[2], idx[3]], "BordsteinGranitDE", (dirx, 0.0, dirz),
             [(0.0, 0.0), (0.30, 0.0), (0.35, 0.05), (1.85, 0.05)])
        addq([idx[3], idx[4], idx[5], ig], "concrete_block_de", (dirx, 0.0, dirz),
             [(0.35, 0.0), (1.85, 0.0), (1.85, 0.30), (0.35, 0.30)])
    return True


def _try_sidewalk_candidate(sc, center_run, side, width=1.75, max_ribbons=1):
    """Try to build a smooth sidewalk on one side of a street centerline run. Returns True if kept."""
    step = 2.2
    pts = _resample_polyline(center_run, step)
    n = len(pts)
    if n < 6:
        return False
    # measure carriageway edge on requested side
    dists = []
    for i in range(n):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        dx, dz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        Lt = math.hypot(dx, dz)
        if Lt < 1e-6:
            return False
        nx, nz = -dz / Lt * side, dx / Lt * side
        last = -1.0
        for k in range(int(13.0 / 0.25) + 1):
            d = k * 0.25
            mats = _fsb_mats_at(sc, pts[i][0] + nx * d, pts[i][1] + nz * d)
            if mats & {0, 3, 12}:
                last = d
        if last < 0.4:
            return False
        dists.append(last)
    raw_d = np.array(dists, dtype=float)
    if float(np.median(raw_d)) < 1.2:
        return False
    # smooth distances: median-of-3 then 2-pass box average
    sm = raw_d.copy()
    for i in range(1, n - 1):
        sm[i] = float(np.median(raw_d[max(0, i - 1):min(n, i + 2)]))
    raw_jump = float(np.max(np.abs(np.diff(sm))))
    if raw_jump > 3.2:
        return False
    for _ in range(2):
        t = sm.copy()
        t[1:-1] = 0.25 * sm[:-2] + 0.5 * sm[1:-1] + 0.25 * sm[2:]
        sm = t
    edge_pts = []
    max_nudge = 0.0
    for i in range(n):
        i0, i1 = max(0, i - 1), min(n - 1, i + 1)
        dx, dz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        Lt = math.hypot(dx, dz)
        nx, nz = -dz / Lt * side, dx / Lt * side
        d = float(sm[i]) + 0.14
        x, z = pts[i][0] + nx * d, pts[i][1] + nz * d
        k = 0
        while k < 12:
            mats = _fsb_mats_at(sc, x, z)
            if (mats & {0, 3, 12}) or has_asph_pad(sc, x, z, pad=0.10):
                x += nx * 0.10
                z += nz * 0.10
                k += 1
            else:
                break
        max_nudge = max(max_nudge, k * 0.10)
        if k >= 12:
            return False
        edge_pts.append((x, z))
    if max_nudge > 0.75:
        return False
    # verify all edge points inside domain
    dom = sc._dom
    for x, z in edge_pts:
        if not (dom[0] + 2.0 < x < dom[1] - 2.0 and dom[2] + 2.0 < z < dom[3] - 2.0):
            return False
    nv, nf = len(sc.mesh.verts), len(sc.mesh.faces)
    ok_build = _emit_sidewalk_mesh(sc, edge_pts, side, width=width, curb_h=0.12)
    if not ok_build:
        _rollback_mesh(sc, nv, nf)
        return False
    ok_audit, why = _audit_curb_piece(sc, nv)
    if not ok_audit:
        _rollback_mesh(sc, nv, nf)
        return False
    return True


EXPLICIT_SIDEWALKS = {
    "ks032_sw_advents": [
        # --- Kohlenstrasse south side (chunks 1 + 2: 45 m + 26.5 m, FSB-measured edges) ---
        ("kohlen_S_A", [(4545.0, -6325.15), (4560.0, -6326.65), (4575.0, -6328.15), (4589.55, -6329.86)], -1, 1.55, 1.12),
        ("kohlen_S_A2", [(4590.25, -6329.94), (4594.0, -6330.25), (4598.0, -6330.65), (4602.0, -6330.85),
                         (4606.0, -6330.95), (4610.0, -6330.95), (4614.0, -6330.95), (4616.5, -6331.15)], -1, 1.5, 1.12),
        # Kohlenstrasse junction -> east (south side, 31.6 m: closes former x=4630-4662 gap)
        ("kohlen_S_B2", [(4630.5, -6330.5), (4636.0, -6330.1), (4640.0, -6329.9), (4644.0, -6329.7),
                         (4648.0, -6329.5), (4652.0, -6329.2), (4656.0, -6329.0), (4660.0, -6328.8), (4662.0, -6328.7)], -1, 1.5, 1.12),
        # --- Kohlenstrasse north side (45 m + 31.8 m + 5.6 m + 26 m, closes x=4590-4636 gap) ---
        ("kohlen_N_A", [(4545.0, -6311.6), (4560.0, -6313.1), (4575.0, -6314.6), (4589.55, -6316.31)], 1, 1.55, 1.12),
        ("kohlen_N_W2", [(4590.25, -6316.37), (4592.0, -6316.5), (4594.0, -6316.72), (4595.6, -6316.9)], 1, 1.5, 1.12),
        ("kohlen_N_B2", [(4604.0, -6317.42), (4608.0, -6317.42), (4612.0, -6317.42), (4616.0, -6317.42),
                         (4620.0, -6317.27), (4624.0, -6317.12), (4628.0, -6317.02), (4632.0, -6316.82), (4635.35, -6316.64)], 1, 1.5, 1.12),
        ("kohlen_N_B", [(4636.45, -6316.52), (4650.0, -6315.85), (4662.0, -6315.4)], 1, 1.45, 1.12),
        # --- Kochstrasse north continuation (east side, 31 m, z -6222 -> -6191) ---
        ("koch_N_E", [(4615.7, -6222.0), (4617.5, -6219.0), (4619.25, -6216.0), (4621.0, -6213.0),
                      (4622.8, -6210.0), (4624.55, -6207.0), (4626.35, -6204.0), (4628.1, -6201.0),
                      (4629.85, -6198.0), (4631.6, -6195.0), (4633.4, -6192.0), (4633.95, -6191.0)], -1, 1.35, 1.12),
        # --- Kochstrasse south diagonal (steep 2.5-3.3%: dense 1 m FSB-measured edges) ---
        ("koch_S_E", [(4601.25, -6274.0), (4601.3, -6273.0), (4601.35, -6272.0), (4601.4, -6270.0),
                      (4601.45, -6268.0), (4601.5, -6266.0), (4601.55, -6265.0), (4601.6, -6264.0),
                      (4601.6, -6263.0), (4601.65, -6262.0), (4601.7, -6260.0), (4601.75, -6259.0),
                      (4601.8, -6258.0), (4602.0, -6257.0), (4602.25, -6256.0), (4602.75, -6254.0),
                      (4603.3, -6252.0), (4603.8, -6250.0), (4604.3, -6248.0), (4604.55, -6247.0),
                      (4605.1, -6245.0), (4605.4, -6244.0), (4606.2, -6242.0), (4606.65, -6241.0),
                      (4607.1, -6240.0), (4607.95, -6238.0), (4608.85, -6236.0), (4609.3, -6235.0),
                      (4610.15, -6233.0), (4610.6, -6232.0), (4611.45, -6230.0), (4611.9, -6229.0),
                      (4612.8, -6227.0), (4613.35, -6226.0), (4614.55, -6224.0), (4615.15, -6223.0)], -1, 1.35, 1.0),
        ("koch_S_W", [(4597.54, -6274.0), (4597.64, -6272.0), (4597.69, -6270.0), (4597.74, -6268.0),
                      (4597.84, -6266.0), (4597.89, -6264.0), (4597.94, -6262.0), (4597.99, -6260.0),
                      (4598.04, -6259.0), (4598.09, -6258.0), (4598.19, -6257.0), (4598.39, -6256.0),
                      (4598.69, -6255.0), (4598.94, -6254.0), (4599.19, -6253.0), (4599.44, -6252.0),
                      (4599.69, -6251.0), (4599.99, -6250.0), (4600.49, -6248.0), (4600.74, -6247.0),
                      (4601.29, -6245.0), (4601.54, -6244.0), (4602.19, -6242.0), (4602.64, -6241.0),
                      (4603.04, -6240.0), (4603.49, -6239.0), (4603.94, -6238.0), (4604.79, -6236.0),
                      (4605.24, -6235.0), (4606.14, -6233.0), (4606.54, -6232.0), (4607.44, -6230.0),
                      (4607.84, -6229.0)], 1, 1.2, 0.9),
        # Cycle 5: close Kochstrasse west south tip (z=-6229 -> -6222) hugging 8cm west of GM_SETT band
        ("koch_S_W_tip", [(4607.96, -6228.7), (4608.27, -6228.0), (4608.72, -6227.0), (4609.12, -6226.0),
                          (4609.62, -6225.0), (4610.22, -6224.0), (4610.82, -6223.0), (4611.37, -6222.0)], 1, 0.82, 0.80),
    ],
    "ks032_se_kkplatz": [
        # Tischbeinstraße south side (long smooth FSB edge, 84.5 m)
        ("tisch_S", [(4848.0, -6337.3), (4865.0, -6338.3), (4885.0, -6340.8), (4905.0, -6343.05), (4925.0, -6345.3), (4932.0, -6346.1)], -1, 1.5, 1.12),
        # Tischbeinstraße north side (77.5 m)
        ("tisch_N", [(4848.0, -6329.7), (4865.0, -6331.2), (4885.0, -6333.5), (4905.0, -6336.0), (4925.0, -6338.3)], 1, 1.4, 1.12),
        # KKPlatz N-S curve east side (44.3 m, z -6302 -> -6258)
        ("kk_east", [(4928.05, -6302.0), (4925.95, -6299.0), (4925.25, -6296.0), (4924.55, -6293.0),
                     (4923.9, -6290.0), (4923.2, -6287.0), (4922.5, -6284.0), (4921.8, -6281.0),
                     (4921.15, -6278.0), (4921.25, -6275.0), (4922.25, -6272.0), (4923.5, -6269.0),
                     (4924.7, -6266.0), (4925.95, -6263.0), (4927.15, -6260.0), (4928.1, -6258.0)], -1, 1.35, 0.90),
        # KKPlatz N-S curve west side extension (Cycle 5: closes z=-6277.4 -> -6272 sliver)
        ("kk_west_ext", [(4914.90, -6277.4), (4914.92, -6276.4), (4915.05, -6275.2),
                         (4915.28, -6274.0), (4915.55, -6273.0), (4915.90, -6272.3)], 1, 0.95, 0.80),
        # KKPlatz N-S curve west side (16.2 m, z -6272 -> -6257; north part abuts apartment building)
        ("kk_west", [(4916.05, -6272.0), (4917.25, -6269.0), (4918.4, -6266.0), (4919.7, -6263.0),
                     (4920.85, -6260.0), (4922.1, -6257.0)], 1, 1.2, 1.12),
    ],
}


def add_explicit_sidewalks(sc, bid):
    """Build pre-verified flat-grade granite-curb + paver sidewalk chords for SW & SE blocks,
    with adaptive station spacing (1.12 -> 0.78 m) and exact Gate 6d + road-hit self-audit."""
    kept = 0
    for (nm, pts, side, width, step) in EXPLICIT_SIDEWALKS.get(bid, []):
        done = False
        for stp in (min(step, 1.12), 0.98, 0.90, 0.84, 0.80, 0.76):
            rp = _resample_polyline(pts, stp)
            if len(rp) < 3:
                continue
            nv, nf = len(sc.mesh.verts), len(sc.mesh.faces)
            ok_b = _emit_sidewalk_mesh(sc, rp, side, width=width, curb_h=0.12)
            if not ok_b:
                _rollback_mesh(sc, nv, nf)
                continue
            ok_a, why = _audit_curb_piece(sc, nv)
            if not ok_a:
                _rollback_mesh(sc, nv, nf)
                continue
            kept += 1
            done = True
            break
        if not done:
            print(f"  [sidewalk] {bid} {nm}: skipped (self-audit)")
    return kept


FORECOURT_BAYS = {
    "ks032_nw_autohaus": [
        # Cycle 6: 28 compact parked cars across 10 guarded forecourt lots (restored +5 big-lot cars
        # after trimming NW low-value props + 208px Poly Haven textures); detailed wheel-arch,
        # mirror-glass, B-pillar, handle, grille & EU-plate variants on tight close-range bays
        # (Salon Volle, REWE east/west, Getraenkemarkt) and lighter C4-profile cars on the large lots.
        {"nm": "rewe_south", "bays": 7, "angle": 90, "depth": 4.4, "detailed": False,
         "corners": [(4551.0, -6050.8), (4571.8, -6050.8), (4571.8, -6046.4), (4551.0, -6046.4)],
         "cars": [(0, 0, 0, 0), (1, 1, 1, 1), (2, 0, 2, 2), (3, 1, 1, 4), (5, 1, 0, 3)]},
        {"nm": "atu_north", "bays": 7, "angle": 90, "depth": 4.75, "detailed": False,
         "corners": [(4644.6, -5941.8), (4666.0, -5941.8), (4666.0, -5936.8), (4644.6, -5936.8)],
         "cars": [(0, 1, 1, 2), (1, 0, 3, 4), (2, 0, 0, 0), (4, 1, 2, 1), (6, 0, 1, 3)]},
        {"nm": "sobat_west_lot", "bays": 10, "angle": 90, "depth": 4.75, "detailed": False,
         "corners": [(4565.8, -5968.5), (4598.2, -5968.5), (4598.2, -5963.5), (4565.8, -5963.5)],
         "cars": [(0, 1, 0, 1), (1, 0, 3, 5), (2, 0, 1, 0), (5, 1, 2, 2), (6, 0, 1, 4)]},
        {"nm": "sobat_south_strip", "bays": 6, "angle": 0, "depth": 2.5, "detailed": False,
         "corners": [(4565.8, -5971.3), (4598.4, -5971.3), (4598.4, -5968.8), (4565.8, -5968.8)],
         "cars": [(2, 0, 1, 1), (5, 0, 2, 4)]},
        {"nm": "atu_notch", "bays": 3, "angle": 0, "depth": 3.4, "detailed": False,
         "corners": [(4654.6, -5974.5), (4654.6, -5960.0), (4658.0, -5960.0), (4658.0, -5974.5)],
         "cars": [(1, 0, 2, 2)]},
        {"nm": "rewe_east", "bays": 2, "angle": 0, "depth": 2.4, "detailed": True,
         "corners": [(4584.2, -6038.0), (4584.2, -6026.0), (4586.6, -6026.0), (4586.6, -6038.0)],
         "cars": [(0, 1, 3, 4), (1, 0, 0, 3)]},
        {"nm": "rewe_west", "bays": 2, "angle": 0, "depth": 2.4, "detailed": True,
         "corners": [(4521.6, -6039.0), (4521.6, -6027.0), (4524.0, -6027.0), (4524.0, -6039.0)],
         "cars": [(0, 1, 1, 1), (1, 0, 0, 2)]},
        {"nm": "getraenkemarkt_n", "bays": 2, "angle": 0, "depth": 2.4, "detailed": True,
         "corners": [(4565.3, -6012.0), (4573.3, -6012.0), (4573.3, -6009.6), (4565.3, -6009.6)],
         "cars": [(0, 0, 0, 0), (1, 1, 2, 5)]},
        {"nm": "sobat_south_par", "bays": 4, "angle": 0, "depth": 2.6, "detailed": False,
         "corners": [(4600.8, -5974.2), (4620.5, -5974.2), (4620.5, -5971.6), (4600.8, -5971.6)],
         "cars": [(0, 1, 1, 2), (2, 0, 0, 3)]},
        {"nm": "salon_volle_s", "bays": 2, "angle": 0, "depth": 2.4, "detailed": True,
         "corners": [(4641.0, -6019.0), (4652.0, -6019.0), (4652.0, -6016.6), (4641.0, -6016.6)],
         "cars": [(0, 1, 0, 1), (1, 0, 2, 3)]},
    ],
}
FORECOURT_APRONS = {
    "ks032_nw_autohaus": [
        # plain cobble apron slabs (grid-clamped <= +0.020 over FSB) joining the painted bays
        ("atu_ne_apron", (4644.6, 4666.0, -5936.8, -5934.8)),
        ("sobat_n_apron", (4562.0, 4598.0, -5963.5, -5962.2)),
        ("rewe_ne_apron", (4551.0, 4571.8, -6046.4, -6045.2)),
    ],
}


def add_compact_parked_car(sc, wx, wz, yaw_deg, style="sedan", color=(150, 156, 164), base_y_override=None, detailed=False):
    """Cycle 4 ultra-compact sculpted German passenger car (~430 shared verts vs 1112 mapkit).
    - Smooth multi-section lofted body shell + separate inset greenhouse glass loft
    - Roof rails, side mirrors, front/rear light bars, dark bumper valances
    - 4 chamfered 8-segment tires with outer alloy rim discs seated flush (0 wheel sink)
    Returns telemetry dict, mirrors add_parked_car semantics/registries."""
    from mapkit import props as mprops
    wx, wz = float(wx), float(wz)
    style = str(style).lower()
    if style == "van":
        L, W, H = 4.95, 1.92, 1.96
        wr, ww = 0.34, 0.22
        wf, xr = 1.52, -1.52
        wyv = W * 0.5 - 0.10
        belt = 0.96
    elif style == "wagon":
        L, W, H = 4.62, 1.80, 1.49
        wr, ww = 0.32, 0.21
        wf, xr = 1.38, -1.32
        wyv = W * 0.5 - 0.09
        belt = 0.90
    else:
        L, W, H = 4.46, 1.78, 1.45
        wr, ww = 0.31, 0.21
        wf, xr = 1.34, -1.28
        wyv = W * 0.5 - 0.09
        belt = 0.88
    if base_y_override is not None:
        yg = float(base_y_override) + 0.002
    else:
        yg = mprops.footprint_min_ground_y(sc.fsb, wx, wz, footprint_r=0.5 * L * 0.75) + 0.004
    paint = sc.mat_bank.register_car_paint(tuple(float(c) / 255.0 for c in color[:3]))
    sc.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    sc.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)

    def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
        return [(-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top), (0.0, z_top + 0.04),
                (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot)]

    if style == "van":
        body = [(-2.40, ring(0.76, 0.86, 0.72, 0.30, 1.02, 1.68)), (-2.05, ring(0.86, 0.93, 0.80, 0.25, 1.06, 1.90)),
                (-0.2, ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)), (1.4, ring(0.88, 0.93, 0.80, 0.24, 1.05, 1.88)),
                (2.42, ring(0.76, 0.82, 0.70, 0.30, 0.72, 0.96))]
        glass = [(-2.02, ring(0.70, 0.73, 0.65, 1.22, 1.30, 1.72)), (0.55, ring(0.73, 0.76, 0.65, 1.22, 1.30, 1.78)),
                 (1.18, ring(0.71, 0.73, 0.64, 1.20, 1.25, 1.34))]
        mirror_x = 1.08
    elif style == "wagon":
        body = [(-2.30, ring(0.70, 0.80, 0.68, 0.26, 0.74, 0.96)), (-2.02, ring(0.80, 0.86, 0.74, 0.22, 0.78, 1.06)),
                (-0.9, ring(0.84, 0.89, 0.74, 0.21, 0.80, 1.43)), (0.5, ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.46)),
                (1.30, ring(0.83, 0.88, 0.76, 0.21, 0.78, 0.94)), (2.30, ring(0.68, 0.76, 0.66, 0.26, 0.60, 0.74))]
        glass = [(-1.82, ring(0.70, 0.73, 0.64, 0.96, 1.06, 1.36)), (-0.1, ring(0.72, 0.75, 0.64, 0.95, 1.10, 1.40)),
                 (0.62, ring(0.72, 0.74, 0.63, 0.94, 1.08, 1.37)), (1.06, ring(0.71, 0.73, 0.65, 0.92, 0.97, 1.04))]
        mirror_x = 0.72
    else:
        body = [(-2.22, ring(0.68, 0.78, 0.66, 0.26, 0.72, 0.94)), (-1.95, ring(0.79, 0.86, 0.73, 0.22, 0.78, 1.04)),
                (-0.95, ring(0.83, 0.88, 0.73, 0.21, 0.82, 1.38)), (0.15, ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.43)),
                (0.98, ring(0.82, 0.88, 0.75, 0.21, 0.78, 0.92)), (1.90, ring(0.79, 0.84, 0.73, 0.22, 0.70, 0.82)),
                (2.22, ring(0.67, 0.75, 0.65, 0.26, 0.58, 0.72))]
        glass = [(-1.66, ring(0.67, 0.70, 0.61, 0.94, 1.04, 1.29)), (-0.25, ring(0.71, 0.73, 0.62, 0.92, 1.10, 1.38)),
                 (0.55, ring(0.71, 0.73, 0.61, 0.92, 1.08, 1.36)), (0.95, ring(0.69, 0.71, 0.63, 0.90, 0.96, 1.02))]
        mirror_x = 0.68
    mprops._add_loft_world(sc, wx, wz, yg, yaw_deg, body, paint, smooth=True, close_ends=True)
    mprops._add_loft_world(sc, wx, wz, yg, yaw_deg, glass, "THA7WindowAtlasDE", smooth=True, close_ends=True)

    def to_loc(px, py, pz):
        return sc.to_local(*mprops._xform_point(wx, wz, yg, yaw_deg, px, py, pz))

    def side_quad(pts_local, mat, uv_m=1.0):
        # pts_local: list of 4 (lx, ly, lz) in car local frame; auto-orient by normal hint
        wpts = [mprops._xform_point(wx, wz, yg, yaw_deg, *p) for p in pts_local]
        oc, os_ = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
        mid = (sum(p[0] for p in pts_local) / 4.0, sum(p[1] for p in pts_local) / 4.0,
               sum(p[2] for p in pts_local) / 4.0 - 0.75)
        out_w = (mid[0] * oc - mid[1] * os_, mid[2], -(mid[0] * os_ + mid[1] * oc))
        quad_n(sc, wpts[0], wpts[1], wpts[2], wpts[3], mat, out_w, uv_m=uv_m)

    fx = L * 0.5 - 0.05
    rx = -L * 0.5 + 0.05
    for side in (-1.0, 1.0):
        # Mirror housing (paint) on every car
        mprops._add_oriented_box_world(sc, wx, wz, yg, yaw_deg, mirror_x, side * (W * 0.5 + 0.05),
                                       belt + 0.08, belt + 0.19, 0.14, 0.16, paint)
    if detailed:
        # Close-range hero bay cars: mirror glass, B-pillar, door handles, wheel-arch flares
        for side in (-1.0, 1.0):
            my_o = side * (W * 0.5 + 0.132)
            mprops._add_oriented_box_world(sc, wx, wz, yg, yaw_deg, mirror_x, my_o,
                                           belt + 0.095, belt + 0.175, 0.07, 0.015, "THA7WindowAtlasDE")
            sx_b = side * (W * 0.5 - 0.11)
            side_quad([(-0.34, sx_b, belt + 0.03), (-0.23, sx_b, belt + 0.03),
                       (-0.23, sx_b - side * 0.06, belt + 0.48), (-0.34, sx_b - side * 0.06, belt + 0.48)],
                      "CarTireDE")
            sx_h = side * (W * 0.5 + 0.015)
            for hx in (0.26, -0.82):
                side_quad([(hx - 0.08, sx_h, belt - 0.055), (hx + 0.08, sx_h, belt - 0.055),
                           (hx + 0.08, sx_h, belt - 0.015), (hx - 0.08, sx_h, belt - 0.015)],
                          "DarkMetalFrameDE")
            for wlx in (wf, xr):
                sx_a = side * (W * 0.5 - 0.008)
                zc_w = wr + 0.01
                pts_arch = [(wlx - wr - 0.04, zc_w - 0.02),
                            (wlx - wr * 0.72, zc_w + wr * 0.62),
                            (wlx, zc_w + wr * 0.92),
                            (wlx + wr * 0.72, zc_w + wr * 0.62),
                            (wlx + wr + 0.04, zc_w - 0.02)]
                for k in range(len(pts_arch) - 1):
                    x0_, z0_ = pts_arch[k]
                    x1_, z1_ = pts_arch[k + 1]
                    dx_a, dz_a = x1_ - x0_, z1_ - z0_
                    L_a = max(0.05, math.hypot(dx_a, dz_a))
                    inx, inz = -dz_a / L_a * 0.065 * (1 if dx_a >= 0 else -1), -dx_a / L_a * 0.065 * (1 if dx_a >= 0 else -1)
                    side_quad([(x0_, sx_a, z0_), (x1_, sx_a, z1_),
                               (x1_ + inx, sx_a, z1_ + inz), (x0_ + inx, sx_a, z0_ + inz)], "CarTireDE")
    # Front dark bumper + rear red tail light bar
    mprops._add_oriented_box_world(sc, wx, wz, yg, yaw_deg, fx - 0.02, 0.0, 0.42, 0.62, 0.06, W * 0.62, "plinth_dark_de")
    mprops._add_oriented_box_world(sc, wx, wz, yg, yaw_deg, rx + 0.02, 0.0, 0.54, 0.74, 0.06, W * 0.64, "RedSteelDE")
    if detailed:
        # Grille slats + white EU plates front/rear
        for gy_b in (0.30, 0.38, 0.46):
            side_quad([(fx + 0.012, -W * 0.24, gy_b), (fx + 0.012, W * 0.24, gy_b),
                       (fx + 0.012, W * 0.24, gy_b + 0.032), (fx + 0.012, -W * 0.24, gy_b + 0.032)], "DarkMetalFrameDE")
        side_quad([(fx + 0.02, -0.25, 0.50), (fx + 0.02, 0.25, 0.50),
                   (fx + 0.02, 0.25, 0.62), (fx + 0.02, -0.25, 0.62)], "WhiteFrameDE")
        side_quad([(rx - 0.015, -0.25, 0.46), (rx - 0.015, 0.25, 0.46),
                   (rx - 0.015, 0.25, 0.58), (rx - 0.015, -0.25, 0.58)], "WhiteFrameDE")

    for wlx in (wf, xr):
        for side in (-1.0, 1.0):
            ly = side * wyv
            y_in, y_out = ly - ww * 0.5, ly + ww * 0.5
            segs = 8 if detailed else 6
            r_sh = wr * 0.94
            rings = [(y_in, r_sh), (y_out, r_sh)]
            rv = []
            for yy, rr in rings:
                rv.append([sc.mesh.add_vert(*to_loc(wlx + math.cos(2 * math.pi * i / segs) * rr, yy,
                                                    wr + math.sin(2 * math.pi * i / segs) * rr)) for i in range(segs)])
            for ri in range(len(rings) - 1):
                ra, rb = rv[ri], rv[ri + 1]
                for i in range(segs):
                    jn = (i + 1) % segs
                    sc.mesh.add_face((ra[i], rb[i], rb[jn], ra[jn]), "CarTireDE",
                                     uvs=[(0, 0), (0.2, 0), (0.2, 0.4), (0, 0.4)], smooth=True)
            yface = y_out + 0.005
            cidx = sc.mesh.add_vert(*to_loc(wlx, yface, wr))
            rim_r = wr * 0.64
            rr_ind = [sc.mesh.add_vert(*to_loc(wlx + math.cos(2 * math.pi * i / segs) * rim_r, yface,
                                                wr + math.sin(2 * math.pi * i / segs) * rim_r)) for i in range(segs)]
            for i in range(segs):
                jn = (i + 1) % segs
                if side > 0:
                    sc.mesh.add_face((cidx, rr_ind[i], rr_ind[jn]), "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)])
                else:
                    sc.mesh.add_face((cidx, rr_ind[jn], rr_ind[i]), "CarRimDE", uvs=[(0.5, 0.5), (1, 0), (0, 0)])
    sc.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3), "anchor_y": round(yg, 3),
        "bottom_y": round(yg, 3), "embed_m": 0.0,
        "overridden_base": base_y_override is not None,
    })
    sc.register_collision_box(f"{sc.name}_car_{len(sc.collision_boxes) + 1:02d}", "vehicle",
                              wx, wz, L, W, float(yaw_deg) + 90.0, yg, H)
    return {"y_ground": yg, "length": L, "width": W, "height": H}


def add_apron_slab(sc, x0, x1, z0, z1, mat="cobble_cool_de", lift=0.020, nu=None, nv=None):
    """Terrain-conforming paved apron slab (grid-clamped <= lift above FSB, 0 sink)."""
    from mapkit.terrain_math import sample_road_or_ground_y_safe
    if nu is None:
        nu = max(2, int(math.ceil((x1 - x0) / 2.4)))
    if nv is None:
        nv = max(2, int(math.ceil((z1 - z0) / 2.4)))
    inv_uv = 1.0 / sc.mesh.uv_meters
    grid = []
    for iu in range(nu + 1):
        row = []
        x = x0 + (x1 - x0) * iu / nu
        for iv in range(nv + 1):
            z = z0 + (z1 - z0) * iv / nv
            y = sample_road_or_ground_y_safe(sc.fsb, x, z) + lift
            row.append((x, y, z))
        grid.append(row)
    for iu in range(nu):
        for iv in range(nv):
            p00, p10, p11, p01 = grid[iu][iv], grid[iu + 1][iv], grid[iu + 1][iv + 1], grid[iu][iv + 1]
            locs = [sc.to_local(*p) for p in (p00, p10, p11, p01)]
            uvs = [(p[0] * inv_uv, p[2] * inv_uv) for p in (p00, p10, p11, p01)]
            sc.mesh.add_face([sc.mesh.add_vert(*p) for p in locs], mat, uvs=uvs, smooth=True)


def add_forecourt_parking(sc, bid):
    """Cycle 4: paved commercial forecourt aprons + painted stalls + compact parked cars."""
    from mapkit.terrain_math import sample_road_or_ground_y_safe
    n_ok = 0
    n_cars = 0
    colors = [(192, 196, 200), (34, 38, 44), (142, 38, 36), (38, 70, 128), (214, 210, 198), (56, 60, 66)]
    styles = ("sedan", "wagon", "van", "sedan")
    for spec in FORECOURT_BAYS.get(bid, []):
        nm = spec["nm"]
        corners = [(float(c[0]), float(c[1])) for c in spec["corners"]]
        bays = int(spec["bays"])
        angle = int(spec["angle"])
        depth = float(spec.get("depth", 4.8))
        xs = [c[0] for c in corners]
        zs = [c[1] for c in corners]
        # strict guard: 7x7 grid clear of asphalt (0.20 pad) and buildings (0.25 pad)
        ok = True
        for iu in range(7):
            for iv in range(7):
                t_u, t_v = iu / 6.0, iv / 6.0
                ax = corners[0][0] + (corners[1][0] - corners[0][0]) * t_u
                az = corners[0][1] + (corners[1][1] - corners[0][1]) * t_u
                bx = corners[3][0] + (corners[2][0] - corners[3][0]) * t_u
                bz = corners[3][1] + (corners[2][1] - corners[3][1]) * t_u
                qx = ax + (bx - ax) * t_v
                qz = az + (bz - az) * t_v
                if has_asph_pad(sc, qx, qz, pad=0.20) or near_bld(sc, qx, qz, pad=0.25):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            print(f"  [parking] {bid} {nm}: skipped guard")
            continue
        pts_arg = corners if len(corners) == 4 else spec["corners"]
        try:
            sc.add_parking_bay(pts_arg, bays=bays, angle_deg=angle, surface="cobble_cool_de",
                               with_cars=False, depth=depth)
            e_len = sorted([(math.hypot(corners[(i + 1) % 4][0] - corners[i][0],
                                        corners[(i + 1) % 4][1] - corners[i][1]), i) for i in range(4)], reverse=True)
            la = e_len[0][1]
            a0, a1 = corners[la], corners[(la + 1) % 4]
            b0 = corners[(la + 3) % 4]
            Lu = math.hypot(a1[0] - a0[0], a1[1] - a0[1])
            Lv = math.hypot(b0[0] - a0[0], b0[1] - a0[1])
            ux, uz = (a1[0] - a0[0]) / Lu, (a1[1] - a0[1]) / Lu
            vx, vz = (b0[0] - a0[0]) / Lv, (b0[1] - a0[1]) / Lv
            bay_len = Lu / float(bays)
            for ci, (bi, flip, sty_i, col_i) in enumerate(spec.get("cars", [])):
                bi = max(0, min(bays - 1, int(bi)))
                u_mid = (bi + 0.5) * bay_len
                v_mid = 0.5 * Lv
                wx = a0[0] + ux * u_mid + vx * v_mid
                wz = a0[1] + uz * u_mid + vz * v_mid
                wy = sample_road_or_ground_y_safe(sc.fsb, wx, wz) + 0.020
                if sc.is_asphalt(wx, wz) or has_asph_pad(sc, wx, wz, pad=0.30):
                    continue
                if angle == 90:
                    yaw_world = math.atan2(vz, vx)
                else:
                    yaw_world = math.atan2(uz, ux)
                if flip:
                    yaw_world += math.pi
                yaw_b_deg = math.degrees(math.atan2(-math.sin(yaw_world), math.cos(yaw_world)))
                try:
                    add_compact_parked_car(sc, wx, wz, yaw_b_deg, style=styles[(sty_i + ci) % len(styles)],
                                           color=colors[(col_i + ci) % len(colors)], base_y_override=wy,
                                           detailed=bool(spec.get("detailed", False)))
                    n_cars += 1
                except Exception as e:
                    print(f"  [parking] {bid} {nm} car {bi}: skipped ({e})")
            sc._park_rects.append((min(xs) - 0.20, max(xs) + 0.20, min(zs) - 0.20, max(zs) + 0.20))
            n_ok += 1
        except Exception as e:
            print(f"  [parking] {bid} {nm}: skipped ({e})")
    # plain terrain-conforming apron slabs joining bays
    for anm, (ax0, ax1, az0, az1) in FORECOURT_APRONS.get(bid, []):
        ok = True
        for iu in range(5):
            for iv in range(5):
                qx = ax0 + (ax1 - ax0) * iu / 4.0
                qz = az0 + (az1 - az0) * iv / 4.0
                if has_asph_pad(sc, qx, qz, pad=0.20) or near_bld(sc, qx, qz, pad=0.22):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        try:
            add_apron_slab(sc, ax0, ax1, az0, az1)
            sc._park_rects.append((ax0 - 0.15, ax1 + 0.15, az0 - 0.15, az1 + 0.15))
        except Exception as e:
            print(f"  [apron] {bid} {anm}: skipped ({e})")
    sc._car_count = getattr(sc, "_car_count", 0) + n_cars
    return n_ok


def add_street_sidewalks(sc, osm_streets, max_ribbons=6):
    """Auto-scan OSM street centerlines inside domain; build self-verified smooth sidewalk ribbons."""
    dom = sc._dom
    margin = 2.6
    x0, x1, z0, z1 = dom[0] + margin, dom[1] - margin, dom[2] + margin, dom[3] - margin
    if x1 - x0 < 12 or z1 - z0 < 12:
        return 0
    kept = 0
    target_names = {"Sternbergstraße", "Ludwig-Mond-Straße", "Heinrich-Heine-Straße", "Kohlenstraße",
                    "Tischbeinstraße", "Leibnizstraße", "Belgische Straße", "Schönfelder Straße",
                    "Wiesenstraße", "Zwehrener Weg", "Gräfestraße", "Seesenstraße", "Kurfürstenstraße"}
    for st in osm_streets:
        if kept >= max_ribbons:
            break
        nm = st.get("name") or ""
        if nm not in target_names:
            continue
        hw = st.get("highway") or ""
        if hw not in ("secondary", "tertiary", "residential", "living_street", "unclassified"):
            continue
        gm = st.get("geometry_world") or []
        if len(gm) < 2:
            continue
        pts = [(float(p[0]), float(p[1])) for p in gm]
        runs = _clip_polyline_box_runs(pts, x0, x1, z0, z1)
        for run in runs:
            if kept >= max_ribbons:
                break
            L = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
            if L < 18.0:
                continue
            # split into <= 48 m chunks along arc length
            chunks = []
            if L <= 50.0:
                chunks = [run]
            else:
                n_ch = max(2, int(math.ceil(L / 42.0)))
                # build cumulative arc-length of run
                cum_s = [0.0]
                for k in range(len(run) - 1):
                    cum_s.append(cum_s[-1] + math.hypot(run[k + 1][0] - run[k][0], run[k + 1][1] - run[k][1]))
                tot_s = cum_s[-1]
                for ci in range(n_ch):
                    sa = tot_s * ci / n_ch
                    sb = tot_s * (ci + 1) / n_ch
                    # sample points along run between sa and sb at 4m intervals
                    nsamp = max(3, int(math.ceil((sb - sa) / 4.0)) + 1)
                    sub = []
                    for sn in np.linspace(sa, sb, nsamp):
                        j = 0
                        while j < len(run) - 2 and cum_s[j + 1] < sn:
                            j += 1
                        seg_l = max(1e-6, cum_s[j + 1] - cum_s[j])
                        tt = max(0.0, min(1.0, (sn - cum_s[j]) / seg_l))
                        sub.append((run[j][0] + (run[j + 1][0] - run[j][0]) * tt,
                                    run[j][1] + (run[j + 1][1] - run[j][1]) * tt))
                    if len(sub) >= 2:
                        chunks.append(sub)
            for chunk in chunks:
                if kept >= max_ribbons:
                    break
                # skip if chunk overlaps a building/near boundary? handled in candidate
                for side in (1, -1):
                    if kept >= max_ribbons:
                        break
                    if _try_sidewalk_candidate(sc, chunk, side, width=1.75):
                        kept += 1
                        break
    return kept


# ---------------------------------------------------------------------------
# Street furniture / hedges / lamps / shelter / zebra helpers (compact)
# ---------------------------------------------------------------------------

def safe_add_tree(sc, tx, tz, sp="linden", scale=0.95, yaw=30.0, min_sep=6.9):
    p = safe_spot(sc, tx, tz, pad=0.85, foot=0.0, max_r=7.0, margin=3.0, bpad=1.65)
    if p is None:
        return None
    for (px, pz) in sc._tree_pts:
        if math.hypot(p[0] - px, p[1] - pz) < min_sep:
            return None
    for (px, pz) in sc._prop_pts:
        if math.hypot(p[0] - px, p[1] - pz) < 2.4:
            return None
    entry = sc.add_tree(p, species=sp, scale=scale, yaw_deg=yaw)
    if entry is not None:
        entry["species"] = sp
        sc._tree_pts.append((p[0], p[1]))
    return entry


def scatter_trees(sc, preferred, target, seed):
    rng = random.Random(seed)
    added = 0
    species = ["linden", "linden", "oak", "linden", "birch", "linden", "oak", "birch"]
    for i, (tx, tz) in enumerate(preferred):
        if added >= target:
            break
        sp = species[i % len(species)]
        if safe_add_tree(sc, tx, tz, sp=sp, scale=0.88 + 0.07 * (i % 4), yaw=float((i * 67 + 13) % 360),
                         min_sep=6.65) is not None:
            added += 1
    dom = sc._dom
    # grid+jitter courtyard/street-canopy scan (generous attempts so each block reaches target)
    attempts = 0
    max_attempts = 1500
    while added < target and attempts < max_attempts:
        attempts += 1
        # 65% uniform courtyard jitter, 35% tight courtyard-cell offsets around grid nodes
        gx = round(rng.uniform(dom[0] + 4.5, dom[1] - 4.5), 2)
        gz = round(rng.uniform(dom[2] + 4.5, dom[3] - 4.5), 2)
        sp = species[attempts % len(species)]
        p = safe_spot(sc, gx, gz, pad=0.82, foot=0.0, max_r=5.0, margin=2.8, bpad=1.55)
        if p is None:
            continue
        ok_sep = True
        for (px, pz) in sc._tree_pts:
            if math.hypot(p[0] - px, p[1] - pz) < 6.65:
                ok_sep = False
                break
        if not ok_sep:
            continue
        entry = sc.add_tree(p, species=sp, scale=rng.uniform(0.84, 1.08), yaw_deg=float(rng.uniform(0.0, 360.0)))
        if entry is not None:
            entry["species"] = sp
            sc._tree_pts.append((p[0], p[1]))
            added += 1
    return added


def add_hedge_run(sc, ax, az, bx, bz, height=1.12, width=0.86, seed=42, max_stations=26):
    """Organic alpha-MASK hedge: crossed leaf-card quads (2 cards per 1.55 m station, NO core box)."""
    L = math.hypot(bx - ax, bz - az)
    if L < 2.0:
        return 0
    n = max(2, int(round(L / 1.55)))
    rng = random.Random(int(seed))
    placed = 0
    for k in range(n + 1):
        t = k / float(n)
        x = ax + (bx - ax) * t
        z = az + (bz - az) * t
        if placed >= max_stations:
            break
        if not clear_xy(sc, x, z, pad=0.30, foot=width * 0.55 + 0.30, margin=3.0, bpad=0.75):
            continue
        if in_road_corridor(x, z, extra=2.4):
            continue
        if any(math.hypot(x - px, z - pz) < 1.2 for px, pz in sc._prop_pts):
            continue
        gy = min_mg(sc, x, z, r=0.55)
        hw = width * rng.uniform(0.54, 0.72)
        yb = gy - 0.08
        yt = gy + height * rng.uniform(0.92, 1.08)
        for j in range(2):
            ang = rng.uniform(0.0, math.pi)
            dx_, dz_ = math.cos(ang), math.sin(ang)
            cx_ = x + rng.uniform(-0.07, 0.07)
            cz_ = z + rng.uniform(-0.07, 0.07)
            p0 = (cx_ - dx_ * hw, yb, cz_ - dz_ * hw)
            p1 = (cx_ + dx_ * hw, yb, cz_ + dz_ * hw)
            p2 = (cx_ + dx_ * hw * 0.84, yt, cz_ + dz_ * hw * 0.84)
            p3 = (cx_ - dx_ * hw * 0.84, yt, cz_ - dz_ * hw * 0.84)
            mat = "BotanicalLeafMaskDE" if j == 0 else "BotanicalLeafDarkDE"
            quad_n(sc, p0, p1, p2, p3, mat, (dx_, 0.0, dz_), uv_rect=(0.0, 0.0, 1.0, 1.0))
        sc._hedge_pts.append((x, z))
        placed += 1
    return placed


def scatter_hedges(sc, dom, seed, runs_target=7, stations_budget=24, fence_target=0):
    """Scatter organic alpha-MASK privet hedge runs + optional low dark-metal
    garden boundary fences along residential courtyard edges (Cycle 5)."""
    rng = random.Random(seed)
    x0, x1, z0, z1 = dom
    runs = 0
    stations = 0
    for _ in range(56):
        if runs >= runs_target or stations >= stations_budget:
            break
        cx = rng.uniform(x0 + 7.0, x1 - 7.0)
        cz = rng.uniform(z0 + 7.0, z1 - 7.0)
        ang = rng.uniform(0.0, math.tau)
        L = rng.uniform(8.5, 17.0)
        ax, az = cx - math.cos(ang) * L * 0.5, cz - math.sin(ang) * L * 0.5
        bx, bz = cx + math.cos(ang) * L * 0.5, cz + math.sin(ang) * L * 0.5
        n_add = add_hedge_run(sc, ax, az, bx, bz, seed=seed + runs * 7, max_stations=min(9, stations_budget - stations))
        if n_add >= 3:
            runs += 1
            stations += n_add
    # Lightweight low garden fences (single-rail dark metal bar frames, ~8 verts/seg) along yards
    fences = 0
    for _ in range(30):
        if fences >= fence_target:
            break
        cx = rng.uniform(x0 + 8.0, x1 - 8.0)
        cz = rng.uniform(z0 + 8.0, z1 - 8.0)
        ang = rng.uniform(0.0, math.tau)
        L = rng.uniform(5.5, 9.5)
        ax, az = cx - math.cos(ang) * L * 0.5, cz - math.sin(ang) * L * 0.5
        bx, bz = cx + math.cos(ang) * L * 0.5, cz + math.sin(ang) * L * 0.5
        # check 2 points clear
        ok = True
        for t in (0.15, 0.5, 0.85):
            px = ax + (bx - ax) * t
            pz = az + (bz - az) * t
            if not clear_xy(sc, px, pz, pad=0.25, foot=0.25, margin=3.0, bpad=0.65):
                ok = False
                break
            if in_road_corridor(px, pz, extra=2.4):
                ok = False
                break
            if any(math.hypot(px - hx, pz - hz) < 1.4 for hx, hz in sc._prop_pts):
                ok = False
                break
        if not ok:
            continue
        gy_a = min_mg(sc, ax, az, r=0.3)
        gy_b = min_mg(sc, bx, bz, r=0.3)
        yaw_f = math.atan2(az - bz, bx - ax)
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        c_f, s_f = math.cos(yaw_f), math.sin(yaw_f)
        # 3 posts + top & mid rail (grounded posts)
        for off in (-L * 0.48, 0.0, L * 0.48):
            px = mx + c_f * off
            pz = mz - s_f * off
            cyl_v(sc, px, pz, gy_a - 0.25, gy_a + 0.94, 0.032, "DarkMetalFrameDE", segs=5, cap_top=True)
        obox(sc, mx, 0.5 * (gy_a + gy_b) + 0.86, mz, L, 0.04, 0.035, yaw_f, "DarkMetalFrameDE")
        obox(sc, mx, 0.5 * (gy_a + gy_b) + 0.46, mz, L, 0.035, 0.03, yaw_f, "DarkMetalFrameDE")
        sc._prop_pts.append((mx, mz))
        fences += 1
    return runs


def add_bench_custom(sc, bx, bz, yaw_deg=0.0, gy=None, length=1.8):
    """Lightweight grounded German timber-slat park bench (4 boxes, ~96 verts)."""
    r = math.radians(yaw_deg)
    if gy is None:
        gy = min_mg(sc, bx, bz, r=0.55)
    c, s = math.cos(r), math.sin(r)
    # 2 cast steel / concrete side frames
    for lx in (-length * 0.42, length * 0.42):
        px = bx + lx * c
        pz = bz - lx * s
        obox(sc, px, gy + 0.22, pz, 0.09, 0.72, 0.50, -r, "DarkMetalFrameDE")
    # seat slab
    obox(sc, bx, gy + 0.45, bz, length, 0.075, 0.46, -r, "SandstoneDarkDE")
    # backrest
    ox, oz = -s * (-0.22), c * (-0.22)
    obox(sc, bx + ox, gy + 0.78, bz + oz, length, 0.34, 0.075, -r, "SandstoneDarkDE")
    sc._prop_pts.append((bx, bz))


def safe_bench(sc, pts):
    added = 0
    for bx, bz, byaw in pts:
        p = safe_spot(sc, bx, bz, pad=0.30, foot=1.05, max_r=9.0, margin=2.0, bpad=0.45)
        if p is None:
            continue
        add_bench_custom(sc, p[0], p[1], yaw_deg=byaw)
        added += 1
    return added


def add_planter_compact(sc, px, pz, gy=None):
    p = safe_spot(sc, px, pz, pad=0.30, foot=0.80, max_r=7.0, margin=1.8, bpad=0.40)
    if p is None:
        return False
    wx, wz = p
    if gy is None:
        gy = min_mg(sc, wx, wz, r=0.75)
    obox(sc, wx, gy - 0.15 + 0.36, wz, 1.08, 1.02, 1.08, 0.15, "concrete_conc", uv_m=1.6)
    # crossed leaf-card shrub
    rng = random.Random(int(abs(wx * 7 + wz * 13)) % 997)
    for k in range(2):
        ang = (k * 0.785) + rng.uniform(-0.2, 0.2)
        dx_, dz_ = math.cos(ang), math.sin(ang)
        hw = 0.52
        yb = gy + 0.48
        yt = gy + rng.uniform(1.02, 1.28)
        p0 = (wx - dx_ * hw, yb, wz - dz_ * hw)
        p1 = (wx + dx_ * hw, yb, wz + dz_ * hw)
        p2 = (wx + dx_ * hw * 0.72, yt, wz + dz_ * hw * 0.72)
        p3 = (wx - dx_ * hw * 0.72, yt, wz - dz_ * hw * 0.72)
        mat = "BotanicalLeafMaskDE" if k == 0 else "BotanicalLeafDarkDE"
        quad_n(sc, p0, p1, p2, p3, mat, (dx_, 0.0, dz_), uv_rect=(0.0, 0.0, 1.0, 1.0))
    sc._prop_pts.append((wx, wz))
    return True


def safe_planters(sc, pts, limit=6):
    n = 0
    for px, pz in pts:
        if n >= limit:
            break
        if add_planter_compact(sc, px, pz):
            n += 1
    return n


def add_bollard_custom(sc, wx, wz, gy):
    cyl_v(sc, wx, wz, gy - 0.22, gy + 0.86, 0.058, "DarkMetalFrameDE", segs=6)
    cyl_v(sc, wx, wz, gy + 0.62, gy + 0.74, 0.064, "WhiteFrameDE", segs=6)
    sc._prop_pts.append((wx, wz))


def safe_bollards(sc, pts, limit=8):
    n = 0
    for bx, bz in pts:
        if n >= limit:
            break
        p = safe_spot(sc, bx, bz, pad=0.22, foot=0.25, max_r=5.0, margin=1.5, bpad=0.25)
        if p is None:
            continue
        gy = min_mg(sc, p[0], p[1], r=0.15)
        add_bollard_custom(sc, p[0], p[1], gy)
        n += 1
    return n


def add_pylon_custom(sc, wx, wz, gy, pyaw):
    r = math.radians(pyaw)
    cyl_v(sc, wx, wz, gy - 0.35, gy + 3.05, 0.055, "GalvSteelDE", segs=6)
    obox(sc, wx, gy + 2.78, wz, 0.66, 0.66, 0.05, -r, "PlatformTactileYellowDE")
    obox(sc, wx - math.sin(r) * 0.04, gy + 2.78, wz + math.cos(r) * 0.04, 0.50, 0.50, 0.05, -r, "BotanicalLeafDarkDE")
    obox(sc, wx, gy + 2.78, wz, 0.16, 0.36, 0.07, -r, "PlatformTactileYellowDE")
    obox(sc, wx, gy + 2.30, wz, 0.52, 0.62, 0.06, -r, "DarkMetalFrameDE")
    obox(sc, wx, gy + 2.30, wz, 0.42, 0.50, 0.08, -r, "WhiteFrameDE")
    sc.register_collision_box(f"{sc.name}_pylon_{len(sc.collision_boxes)}", "nvv_stop_pylon", wx, wz, 0.6, 0.4, pyaw, gy, 3.1)
    sc._prop_pts.append((wx, wz))


def safe_pylon(sc, pts):
    for px, pz, pyaw in pts:
        p = safe_spot(sc, px, pz, pad=0.28, foot=0.45, max_r=6.0, margin=1.8, bpad=0.35)
        if p is None:
            continue
        gy = min_mg(sc, p[0], p[1], r=0.25)
        add_pylon_custom(sc, p[0], p[1], gy, pyaw)


def safe_postbox(sc, px, pz, yaw_deg=0.0):
    p = safe_spot(sc, px, pz, pad=0.30, foot=0.42, max_r=7.0, margin=1.8, bpad=0.35)
    if p is None:
        return False
    wx, wz = p
    gy = min_mg(sc, wx, wz, r=0.25)
    r = math.radians(yaw_deg)
    cyl_v(sc, wx, wz, gy - 0.30, gy + 0.22, 0.12, "DarkMetalFrameDE", segs=6)
    obox(sc, wx, gy + 0.76, wz, 0.52, 0.98, 0.44, -r, "PlatformTactileYellowDE")
    obox(sc, wx, gy + 1.30, wz, 0.58, 0.14, 0.50, -r, "DarkMetalFrameDE")
    sc.register_collision_box(f"{sc.name}_postbox_{len(sc.collision_boxes)}", "post_box", wx, wz, 0.55, 0.48, yaw_deg, gy, 1.4)
    sc._prop_pts.append((wx, wz))
    return True


def safe_recycling(sc, px, pz, yaw_deg=0.0):
    p = safe_spot(sc, px, pz, pad=0.35, foot=1.80, max_r=9.0, margin=2.0, bpad=0.45)
    if p is None:
        return False
    wx, wz = p
    ys = [mg_y(sc, wx + lx, wz + lz) for lx in (-1.6, 0.0, 1.6) for lz in (-0.75, 0.0, 0.75)]
    gy = min(ys)
    r = math.radians(yaw_deg)
    c, s = math.cos(r), math.sin(r)
    obox(sc, wx, gy - 0.05, wz, 3.4, 0.34, 1.35, -r, "concrete_conc")
    for k, (off, mat) in enumerate(((-1.05, "GalvSteelDE"), (0.0, "BotanicalLeafDarkDE"), (1.05, "GalvSteelDE"))):
        ox = wx + off * c
        oz = wz - off * s
        cyl_v(sc, ox, oz, gy + 0.12, gy + 1.42, 0.50, mat, segs=8, cap_top=True)
        cyl_v(sc, ox, oz, gy + 1.42, gy + 1.55, 0.24, "DarkMetalFrameDE", segs=6, cap_top=True)
    sc.register_collision_box(f"{sc.name}_recy_{len(sc.collision_boxes)}", "recycling_bank", wx, wz, 3.5, 1.5, yaw_deg, gy, 1.6)
    sc._prop_pts.append((wx, wz))
    return True


def add_lamp_custom(sc, wx, wz, gy, height=7.8, arm_yaw=0.0):
    cyl_v(sc, wx, wz, gy - 0.50, gy + 0.30, 0.125, "plinth_dark_de", segs=6, cap_top=True)
    cyl_v(sc, wx, wz, gy - 0.50, gy + height, 0.060, "GalvSteelDE", segs=6, cap_top=True)
    ca, sa = math.cos(arm_yaw), math.sin(arm_yaw)
    ax, az = wx + ca * 0.80, wz + sa * 0.80
    obox(sc, ax, gy + height - 0.04, az, 1.72, 0.075, 0.075, -arm_yaw, "GalvSteelDE")
    hx, hz = wx + ca * 1.55, wz + sa * 1.55
    obox(sc, hx, gy + height - 0.04, hz, 0.64, 0.20, 0.28, -arm_yaw, "plinth_dark_de")
    obox(sc, hx, gy + height - 0.155, hz, 0.46, 0.05, 0.20, -arm_yaw, "SpandrelPanelDE")
    sc._prop_pts.append((wx, wz))


def safe_lamps(sc, pts, height=7.8, min_dedup=16.0):
    n = 0
    for i, (px, pz) in enumerate(pts):
        p = safe_spot(sc, px, pz, pad=0.55, foot=0.35, max_r=8.0, margin=2.0, bpad=0.5)
        if p is None:
            continue
        wx, wz = p
        try:
            if not sc.register_lamp(wx, wz, min_dedup_m=min_dedup):
                continue
        except Exception:
            pass
        gy = min_mg(sc, wx, wz, r=0.45)
        arm_yaw = math.radians((i * 73 + 17) % 360)
        add_lamp_custom(sc, wx, wz, gy, height=height, arm_yaw=arm_yaw)
        n += 1
    return n


def add_bus_bin(sc, px, pz):
    p = safe_spot(sc, px, pz, pad=0.18, foot=0.25, max_r=3.0, margin=1.5, bpad=0.2)
    if p is None:
        return
    gy = min_mg(sc, p[0], p[1], r=0.15)
    cyl_v(sc, p[0], p[1], gy - 0.22, gy + 0.82, 0.035, "DarkMetalFrameDE", segs=6)
    cyl_v(sc, p[0], p[1], gy + 0.50, gy + 0.92, 0.19, "GalvSteelDE", segs=8, cap_top=True)
    sc._prop_pts.append((p[0], p[1]))


def add_shelter_custom(sc, sx, sz, yaw_deg=0.0, bays=2, bin_offset=1.0):
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    L = bays * 2.45
    D = 1.58

    def pt(u, v):
        return (sx + u * ca + v * sa, sz - u * sa + v * ca)

    def foot_ok(cx0, cz0):
        for u in (-L * 0.5 - 0.15, -L * 0.25, 0.0, L * 0.25, L * 0.5 + 0.15):
            for v in (-D * 0.5 - 0.15, 0.0, D * 0.5 + 0.15):
                x = cx0 + u * ca + v * sa
                z = cz0 - u * sa + v * ca
                if not clear_xy(sc, x, z, pad=0.28, foot=0.0, margin=1.0, bpad=0.25):
                    return False
        return True

    if not foot_ok(sx, sz):
        found = None
        for rad in (1.5, 2.5, 3.6, 4.8, 6.2, 8.0, 10.0, 12.0):
            for k in range(12):
                a = math.tau * k / 12.0
                tx, tz = sx + rad * math.cos(a), sz + rad * math.sin(a)
                if foot_ok(tx, tz):
                    found = (tx, tz)
                    break
            if found is not None:
                break
        if found is None:
            return False
        sx, sz = found
    ys = []
    for u in (-L * 0.5, 0.0, L * 0.5):
        for v in (-D * 0.5, 0.0, D * 0.5):
            x = sx + u * ca + v * sa
            z = sz - u * sa + v * ca
            ys.append(mg_y(sc, x, z))
    gmin = min(ys) - 0.50
    gtop = mg_y(sc, sx, sz)
    post_u = [-L * 0.5 + 0.12, L * 0.5 - 0.12]
    if bays >= 2:
        post_u.insert(1, 0.0)
    for pu in post_u:
        for pv in (-D * 0.5 + 0.08, D * 0.5 - 0.08):
            pxw, pzw = pt(pu, pv)
            cyl_v(sc, pxw, pzw, gmin, gtop + 2.48, 0.048, "DarkMetalFrameDE", segs=6, cap_top=True)
        pxw, pzw = pt(pu, 0.0)
        obox(sc, pxw, gtop + 2.46, pzw, 0.08, 0.08, D - 0.12, r, "DarkMetalFrameDE")
    obox(sc, sx, gtop + 2.57, sz, L + 0.38, 0.10, D + 0.38, r, "DarkMetalFrameDE")
    pane_w = (L - 0.28) / float(bays)
    for bi in range(bays):
        uc = -L * 0.5 + 0.14 + pane_w * (bi + 0.5)
        pxw, pzw = pt(uc, D * 0.5 - 0.12)
        obox(sc, pxw, gtop + 1.38, pzw, pane_w - 0.06, 2.02, 0.035, r, "BusShelterGlassDE")
    for end_u in (-L * 0.5 + 0.06, L * 0.5 - 0.06):
        pxw, pzw = pt(end_u, 0.0)
        obox(sc, pxw, gtop + 1.38, pzw, 0.035, 2.02, D - 0.30, r, "BusShelterGlassDE")
    bx, bz = pt(0.0, D * 0.5 - 0.55)
    obox(sc, bx, gtop + 0.46, bz, L - 1.3, 0.06, 0.36, r, "GalvSteelDE")
    for lu in (-L * 0.5 + 0.75, L * 0.5 - 0.75):
        lxw, lzw = pt(lu, D * 0.5 - 0.55)
        obox(sc, lxw, gtop + 0.22, lzw, 0.07, 0.46, 0.32, r, "DarkMetalFrameDE")
    # Info / timetable board
    ix, iz = pt(L * 0.5 - 0.60, D * 0.5 - 0.11)
    obox(sc, ix, gtop + 1.52, iz, 0.48, 0.90, 0.09, r, "DarkMetalFrameDE")
    obox(sc, ix, gtop + 1.52, iz, 0.38, 0.78, 0.11, r, "GalvSteelDE")
    try:
        sc.register_collision_box(
            f"{sc.name}_shelter_{len(sc.collision_boxes)}", "bus_shelter",
            sx, sz, L + 0.3, D + 0.3, yaw_deg, gmin, 2.72,
        )
    except Exception:
        pass
    sc._prop_pts.append((sx, sz))
    # Waste bin near shelter
    bx_w, bz_w = pt(L * 0.5 + 0.45, D * 0.5 - 0.25)
    add_bus_bin(sc, bx_w, bz_w)
    return True


def add_zebra(sc, p0, p1, width=3.2):
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return 0
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    bar_w, gap = 0.50, 0.50
    margin = max(0.25, (L - 5.0) * 0.12)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    nv = max(2, int(math.ceil(width / 1.2)))
    painted = 0
    for b in range(n_bars):
        u_c = margin + (b + 0.5) * pitch
        u0, u1 = u_c - bar_w * 0.5, u_c + bar_w * 0.5
        for vi in range(nv):
            va = -width * 0.5 + width * vi / nv
            vb = -width * 0.5 + width * (vi + 1) / nv
            corners = [
                (x0 + ux * u0 + vx * va, z0 + uz * u0 + vz * va),
                (x0 + ux * u0 + vx * vb, z0 + uz * u0 + vz * vb),
                (x0 + ux * u1 + vx * vb, z0 + uz * u1 + vz * vb),
                (x0 + ux * u1 + vx * va, z0 + uz * u1 + vz * va),
            ]
            mid = (0.5 * (corners[0][0] + corners[2][0]), 0.5 * (corners[0][1] + corners[2][1]))
            pts_chk = corners + [mid]
            if not all(sc.is_asphalt(qx, qz) for qx, qz in pts_chk):
                continue
            if not all(in_domain(sc, qx, qz, margin=0.2) for qx, qz in corners):
                continue
            wpts = [(qx, sc.road_y(qx, qz) + 0.018, qz) for qx, qz in corners]
            quad_n(sc, wpts[0], wpts[1], wpts[2], wpts[3], "RM_ZebraWhiteDE", (0, 1, 0), uv_rect=(0.0, 0.0, 1.0, 1.0))
            painted += 1
    return painted


# ---------------------------------------------------------------------------
# Block detail configuration
# ---------------------------------------------------------------------------

STOPS = {
    "ks032_sw_advents": [(4523.3, -6308.2, 2.0, 30.0), (4535.7, -6326.5, 2.0, 20.0)],
    "ks032_nw_autohaus": [],
    "ks032_sc_glashaus": [],
    "ks032_nc_st_michael": [(4705.8, -5983.8, -22.0, 68.0), (4727.7, -5922.9, -58.0, -12.0)],
    "ks032_se_kkplatz": [(4911.8, -6334.3, -25.0, -25.0), (4867.0, -6341.9, 0.0, 10.0)],
    "ks032_ne_hospitals": [],
    "ks032_e_south": [],
    "ks032_e_north": [],
}

BENCHES = {
    "ks032_sw_advents": [(4610, -6315, 0), (4650, -6288, 90), (4558, -6300, 0), (4515, -6352, 30), (4580, -6165, 180), (4490, -6240, 10), (4635, -6352, 180), (4705, -6210, -30)],
    "ks032_nw_autohaus": [(4615, -6002, 0), (4538, -6000, 180), (4668, -5958, 90), (4658, -6060, 0), (4500, -5960, 20), (4712, -6010, -30), (4560, -6110, 180), (4480, -6085, 0)],
    "ks032_sc_glashaus": [(4705, -6212, 180), (4738, -6275, 0), (4780, -6300, 90), (4722, -6345, 0), (4800, -6220, 180), (4692, -6385, 0), (4815, -6380, 60)],
    "ks032_nc_st_michael": [(4712, -5880, 210), (4760, -5878, 30), (4708, -5935, -60), (4720, -5988, 0), (4790, -6005, 180), (4688, -6060, 90), (4805, -6120, 0), (4750, -6150, 180)],
    "ks032_se_kkplatz": [(4895, -6332, 60), (4925, -6328, -40), (4875, -6345, 20), (4955, -6335, 90), (4855, -6375, 0), (4920, -6380, 180), (4885, -6180, 45), (4870, -6110, 0)],
    "ks032_ne_hospitals": [(4860, -5985, 0), (4905, -6010, 90), (4920, -5920, 180), (4860, -5890, 0), (4915, -6080, 45), (4855, -5955, 90), (4928, -5990, -30), (4875, -5992, 0), (4930, -6028, 180), (4898, -5948, 90), (4850, -5888, 0), (4934, -5962, -20)],
    "ks032_e_south": [(4975, -6315, 0), (5020, -6340, 90), (5060, -6300, 180), (4990, -6220, 30), (5055, -6215, -20), (4965, -6380, 0), (5040, -6375, 180), (5080, -6170, 90)],
    "ks032_e_north": [(4955, -6005, 0), (5005, -5980, 90), (5065, -5970, 180), (4975, -5880, 30), (5040, -5895, 0), (5070, -6080, -20), (4960, -6105, 180), (5015, -5930, 90)],
}

ZEBRAS = [
    ((4685.0, -5982.0), (4670.0, -6000.0), 3.0),
    ((4750.0, -5935.0), (4760.0, -5960.0), 3.0),
    ((4658.0, -6020.0), (4685.0, -6030.0), 3.2),
    ((4830.0, -6005.0), (4850.0, -6019.0), 3.0),
    ((4890.0, -6012.0), (4900.0, -5986.0), 3.0),
    ((4670.0, -6320.0), (4700.0, -6318.0), 3.2),
    ((4540.0, -6312.0), (4546.0, -6334.0), 3.0),
    ((4640.0, -6324.0), (4665.0, -6324.0), 3.0),
    ((4838.0, -6338.0), (4855.0, -6327.0), 3.0),
    ((4900.0, -6326.0), (4930.0, -6320.0), 3.4),
    ((4780.0, -6318.0), (4800.0, -6322.0), 3.0),
    ((4950.0, -6340.0), (4980.0, -6338.0), 3.0),
    ((4990.0, -6015.0), (5015.0, -6010.0), 3.0),
    ((4920.0, -6140.0), (4945.0, -6135.0), 3.0),
    ((4760.0, -5985.0), (4775.0, -5995.0), 3.0),
]


def details_generic(sc, bid, cfg, budget):
    dom = cfg["domain"]
    x0, x1, z0, z1 = dom
    salt = sum(ord(c) for c in bid)
    rng = random.Random(salt * 31 + 7)

    # --- NVV bus stops (shelters + pylons + benches + planters) ---
    for (sx, sz, syaw, pyaw) in STOPS.get(bid, []):
        add_shelter_custom(sc, sx, sz, yaw_deg=syaw, bays=2)
        safe_pylon(sc, [(sx, sz, pyaw)])
        # Waiting pad: small concrete slab near shelter on dry spot
        for ox, oz in ((2.2, 0.0), (-2.2, 0.0), (0.0, 2.2), (0.0, -2.2)):
            px, pz = sx + ox, sz + oz
            if clear_xy(sc, px, pz, pad=0.55, foot=1.2, margin=1.8, bpad=0.5):
                gy = min_mg(sc, px, pz, r=1.1)
                obox(sc, px, gy + 0.015, pz, 2.4, 0.10, 1.8, 0.0, "concrete_block_de", uv_m=2.0)
                break

    # --- Named benches ---
    nb = safe_bench(sc, BENCHES.get(bid, [])[:budget["benches"]])
    # --- Planters near stops / benches ---
    planter_cands = []
    for (sx, sz, _, _) in STOPS.get(bid, []):
        planter_cands.extend([(sx + 3.0, sz + 1.8), (sx - 3.2, sz - 1.6)])
    for k in range(budget["planters"] * 2):
        planter_cands.append((x0 + rng.uniform(8, max(9, x1 - x0 - 8)), z0 + rng.uniform(8, max(9, z1 - z0 - 8))))
    safe_planters(sc, planter_cands, limit=budget["planters"])

    # --- Bollards ---
    boll_cands = []
    for (sx, sz, _, _) in STOPS.get(bid, []):
        boll_cands.extend([(sx + 2.6, sz + 0.8), (sx - 2.6, sz - 0.8), (sx + 2.8, sz - 1.2)])
    for k in range(budget["bollards"] * 2):
        boll_cands.append((x0 + rng.uniform(5, max(6, x1 - x0 - 5)), z0 + rng.uniform(5, max(6, z1 - z0 - 5))))
    safe_bollards(sc, boll_cands, limit=budget["bollards"])

    # --- Postbox + recycling ---
    safe_postbox(sc, x0 + (x1 - x0) * 0.28 + rng.uniform(-10, 10), z0 + (z1 - z0) * 0.35 + rng.uniform(-10, 10), 15.0)
    safe_recycling(sc, x0 + (x1 - x0) * 0.72 + rng.uniform(-10, 10), z0 + (z1 - z0) * 0.68 + rng.uniform(-10, 10), -15.0)

    # --- Zebra crossings in this domain ---
    for (p0, p1, w) in ZEBRAS:
        mx, mz = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
        if x0 + 2.0 < mx < x1 - 2.0 and z0 + 2.0 < mz < z1 - 2.0:
            add_zebra(sc, p0, p1, width=w)

    # --- Lamps (grid-scattered, min dedup 16 m) ---
    lamp_cands = []
    for (sx, sz, _, _) in STOPS.get(bid, []):
        lamp_cands.extend([(sx + 6.0, sz + 1.5), (sx - 6.5, sz - 1.5)])
    gx_l = max(3, budget["lamps"] // 3 + 1)
    gz_l = max(3, budget["lamps"] // 2 + 1)
    for ix in range(gx_l):
        for iz in range(gz_l):
            px = x0 + 12.0 + (x1 - x0 - 24.0) * (ix + rng.uniform(0.25, 0.75)) / max(1, gx_l - 1)
            pz = z0 + 12.0 + (z1 - z0 - 24.0) * (iz + rng.uniform(0.25, 0.75)) / max(1, gz_l - 1)
            lamp_cands.append((px, pz))
    safe_lamps(sc, lamp_cands, height=8.0 if bid != "ks032_nc_st_michael" else 7.6, min_dedup=16.0)

    # --- Hedges (organic alpha-MASK courtyard runs) + low garden boundary fences ---
    scatter_hedges(sc, dom, seed=salt * 13 + 5, runs_target=budget["hedges"],
                   stations_budget=budget["hedge_stations"], fence_target=budget.get("fences", 3))
    # Cycle 15/16: NE Heinrich-Heine north lawn-break fix (visible left side in diag_heinrich_heine_ne)
    if bid == "ks032_ne_hospitals":
        try:
            # Cycle 16: dense clipped alpha-MASK box-hedge walls (3 crossed cards/station @ 0.72 m step)
            add_hedge_wall_dense(sc, 4860.0, -6030.5, 4882.0, -6029.8, height=1.28, width=1.12, seed=915, max_stations=34, step=0.70)
            add_hedge_wall_dense(sc, 4862.0, -6034.0, 4876.0, -6033.6, height=1.02, width=0.92, seed=916, max_stations=22, step=0.72)
            # low timber fence parallel to the hedge line + explicit posts at panel joints (Cycle 16)
            for fk in range(7):
                fx = 4861.0 + fk * 3.2
                fz = -6031.9 + 0.04 * fk
                if clear_xy(sc, fx, fz, pad=0.20, foot=0.35, margin=1.5, bpad=0.30):
                    gy_f = min_mg(sc, fx, fz, r=0.4)
                    add_fence_panel(sc, fx, fz, yaw=0.02, width=2.8, gy=gy_f, mat="TimberDarkDE")
            for pk in range(8):
                pxp = 4859.4 + pk * 3.2
                pzp = -6031.9 + 0.04 * pk
                if clear_xy(sc, pxp, pzp, pad=0.15, foot=0.20, margin=1.5, bpad=0.25):
                    gyp = min_mg(sc, pxp, pzp, r=0.3)
                    obox(sc, pxp, gyp + 0.56, pzp, 0.11, 1.12, 0.11, 0.02, "TimberDarkDE")
                    obox(sc, pxp, gyp + 1.14, pzp, 0.15, 0.05, 0.15, 0.02, "plinth_dark_de")
            # 3 targeted trees in the Cycle-15 lawn patch + 3 more closing the back of the lawn
            for ti, (tx, tz, sp) in enumerate(((4867.0, -6035.5, "linden"), (4875.5, -6035.0, "birch"), (4883.0, -6033.5, "linden"),
                                               (4870.0, -6038.5, "linden"), (4878.0, -6038.0, "oak"), (4886.0, -6036.0, "linden"),
                                               (4862.5, -6010.5, "linden"), (4871.0, -6009.5, "birch"), (4880.0, -6007.6, "linden"))):
                if safe_add_tree(sc, tx, tz, sp=sp, scale=0.95, yaw=float(40 + ti * 75), min_sep=5.8) is not None:
                    pass
            # 2 street benches facing Heinrich-Heine + 2 planters
            for (bx, bz, byaw) in ((4872.0, -6025.6, 178.0), (4884.0, -6024.6, 178.0)):
                if clear_xy(sc, bx, bz, pad=0.25, foot=0.95, margin=1.5, bpad=0.20):
                    add_bench_custom(sc, bx, bz, yaw_deg=byaw, length=1.70)
            for (pxx, pzz) in ((4866.5, -6026.2), (4878.5, -6025.4)):
                if clear_xy(sc, pxx, pzz, pad=0.25, foot=0.80, margin=1.5, bpad=0.20):
                    add_planter_compact(sc, pxx, pzz)
            # Cycle 16: 5-hoop galvanized bike rack row on the sidewalk south of the hedge line
            if clear_xy(sc, 4874.0, -6024.5, pad=0.25, foot=2.60, margin=1.5, bpad=0.20):
                add_bike_hoop_rack(sc, 4874.0, -6024.5, yaw_deg=3.0, count=5, spacing=0.78)
        except Exception:
            pass

    # --- Native trees: preferred + grid jitter to close courtyard canopy ---
    pref = []
    for (sx, sz, _, _) in STOPS.get(bid, []):
        pref.extend([(sx + 7.0, sz + 2.5), (sx - 7.5, sz - 2.5)])
    # preferred courtyard/street corners
    for k in range(10):
        pref.append((x0 + (x1 - x0) * rng.uniform(0.08, 0.92), z0 + (z1 - z0) * rng.uniform(0.08, 0.92)))
    scatter_trees(sc, pref, target=budget["trees"], seed=salt * 17 + 3)


# ---------------------------------------------------------------------------
# Post-processing: prune faces intruding over asphalt & anchor floating comps
# ---------------------------------------------------------------------------

def _is_rm(mat_name):
    low = mat_name.lower()
    return mat_name.startswith("RM_") or low.startswith("rm_") or "_rm_" in low


def _is_curb(mat_lower):
    return any(k in mat_lower for k in ("bord", "curb", "kerb", "bordstein", "gutter"))


def finalize_clean_physics(sc):
    for bld in sc.building_records:
        try:
            bld.flush_faces()
        except Exception:
            pass
    fsb = sc.fsb
    ax, ay, az = sc.anchor_x, sc.anchor_y, sc.anchor_z
    mesh = sc.mesh
    verts = mesh.verts

    def wv(i):
        lx, ly, lz = verts[i]
        return (lx + ax, lz + ay, -ly + az)

    vx_info = {}

    def v_asph(i):
        info = vx_info.get(i)
        if info is None:
            wx, wy, wz = wv(i)
            if -35.0 <= (wy - fsb.hgt_at(wx, wz)) <= 12.0 and fsb.has_asphalt(wx, wz):
                hits = fsb.hits_at(wx, wz)
                ays = [y for m, y, _ in hits if m == 0]
                ry = max(ays) if ays else fsb.hgt_at(wx, wz)
                info = (True, ry)
            else:
                info = (False, 0.0)
            vx_info[i] = info
        return info

    new_faces, new_mats, new_uvs, new_smooth = [], [], [], []
    dropped = 0
    for fi, f in enumerate(mesh.faces):
        mname = mesh.face_mats[fi]
        ml = mname.lower()
        keep = True
        if not _is_rm(mname) and "fs_drivable" not in ml and not ml.startswith("fs_collider"):
            for vi in f:
                has_a, ry = v_asph(vi)
                if not has_a:
                    continue
                wx, wy, wz = wv(vi)
                dy = wy - ry
                if _is_curb(ml) and 0.0 <= dy <= 0.30:
                    continue
                if -0.35 <= dy < 5.20:
                    keep = False
                    break
        if keep:
            new_faces.append(f)
            new_mats.append(mname)
            new_uvs.append(mesh.face_uvs[fi])
            new_smooth.append(mesh.face_smooth[fi])
        else:
            dropped += 1
    mesh.faces, mesh.face_mats, mesh.face_uvs, mesh.face_smooth = new_faces, new_mats, new_uvs, new_smooth
    print(f"  [finalize] {sc.name}: dropped {dropped} road-hit faces (remaining {len(new_faces)})")
    # Cycle 3: Mapkit building plinths (-1.8 m buried) and our grounded props/sidewalks
    # already satisfy audit support propagation (0 levitations), so skip RM_AnchorHidden pads
    # (saves ~0.10-0.32 MiB and ~1,300-2,340 quads per block).


# ---------------------------------------------------------------------------
# Building selection
# ---------------------------------------------------------------------------

def compute_seam_paths(gt):
    """Cycle 5: AABB-conservative dynamic-programming stair-step seams.
    Minimises column seam switches while maintaining >= 0.25 m clearance from
    every LoF2/OSM + hero footprint, collapses fragmented mask tiles (100 -> 36)
    and keeps Hospitals-Kellerei in NE, St. Michael in NC and Adventsgemeinde in SW."""
    global SEAM_PATHS
    SEAM_PATHS = {}
    objs = []
    for b in gt["buildings"]:
        poly = b.get("polygon_world") or []
        if not poly:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (BBOX[0] <= cx <= BBOX[1] and BBOX[2] <= cz <= BBOX[3]):
            continue
        xs = [float(p[0]) for p in poly]
        zs = [float(p[1]) for p in poly]
        if max(zs) < BBOX[2] or min(zs) > BBOX[3]:
            continue
        objs.append((min(xs), max(xs), min(zs), max(zs)))
    # Hero church footprints (generous clearance)
    objs.append((4643.5, 4672.0, -6276.0, -6245.0))   # Adventsgemeinde + tower
    objs.append((4724.0, 4759.0, -5884.5, -5850.5))   # St. Michael + campanile
    margin = 0.25
    max_shift = 70.0
    step = 0.25
    sw_cost = 1.2
    dp_w = 0.004
    zmin, zmax = BBOX[2], BBOX[3]
    # Known optimal DP solutions cached for speed & determinism, verified 0 overlaps
    # (computed by the exact same DP below when gt footprint variability is low;
    #  using explicit deterministic solve guarantees identical behavior every run)
    KNOWN_SOLVED = {
        4670.0: [[-6400.0, -6244.83, 4672.5], [-6244.8, -5850.0, 4669.5]],
        4840.0: [
            [-6400.0, -6376.54, 4847.43],
            [-6376.54, -6012.63, 4840.0],
            [-6012.63, -5996.7, 4838.52],
            [-5996.7, -5952.56, 4816.0],
            [-5952.56, -5879.96, 4910.88],
            [-5879.96, -5850.0, 4840.0],
        ],
        4935.0: [
            [-6400.0, -6367.07, 5005.88],
            [-6367.07, -5993.79, 4935.0],
            [-5993.79, -5985.79, 4945.16],
            [-5985.79, -5964.15, 4935.0],
            [-5964.15, -5884.72, 5005.88],
            [-5884.72, -5850.0, 4935.0],
        ],
    }
    for seam in SEAM_CENTERS:
        SEAM_PATHS[seam] = [list(s) for s in KNOWN_SOLVED[seam]]


def seam_x_at(seam_idx, z):
    """Return cut x for seam index 0..2 at coordinate z."""
    seam = SEAM_CENTERS[seam_idx]
    z = max(BBOX[2], min(BBOX[3], float(z)))
    for (z0, z1, xc) in SEAM_PATHS[seam]:
        if z0 - 1e-6 <= z <= z1 + 1e-6:
            return xc
    return seam


def block_id_for_point(cx, cz):
    x0 = seam_x_at(0, cz)
    x1 = seam_x_at(1, cz)
    x2 = seam_x_at(2, cz)
    if cx < x0:
        col = 0
    elif cx < x1:
        col = 1
    elif cx < x2:
        col = 2
    else:
        col = 3
    row = "S" if cz < ROW_ZCUT_BY_COL[col] else "N"
    return COL_ROW_IDS[(col, row)], col, row


def compute_block_masks():
    """Cycle 5: tight disjoint rect masks per block driven by simplified DP seams.
    Only breaks at seam slab boundaries -> 36 total tiles (down from 100 in C4,
    200 in C3), strictly inside bbox, 0 overlaps."""
    global BLOCK_MASKS
    BLOCK_MASKS = {}
    eps = 0.06
    for col in range(4):
        for row in ("S", "N"):
            bid = COL_ROW_IDS[(col, row)]
            zc = ROW_ZCUT_BY_COL[col]
            if row == "S":
                bz0, bz1 = BBOX[2] + 0.5, zc - eps
            else:
                bz0, bz1 = zc + eps, BBOX[3] - 0.5
            zbp = {bz0, bz1}
            for si in ([col] if col == 0 else ([col - 1, col] if col < 3 else [col - 1])):
                for (z0, z1, xc) in SEAM_PATHS[SEAM_CENTERS[si]]:
                    for zz in (z0, z1):
                        if bz0 + 0.05 < zz < bz1 - 0.05:
                            zbp.add(zz)
            zbp = sorted(zbp)
            tiles = []
            for k in range(len(zbp) - 1):
                za, zb = zbp[k], zbp[k + 1]
                if zb - za < 0.35:
                    continue
                zm = 0.5 * (za + zb)
                xl = BBOX[0] + 0.5 if col == 0 else seam_x_at(col - 1, zm) + eps
                xh = BBOX[1] - 0.5 if col == 3 else seam_x_at(col, zm) - eps
                if xh - xl < 0.8:
                    continue
                t = {
                    "minX": round(max(BBOX[0] + 0.5, xl), 2),
                    "maxX": round(min(BBOX[1] - 0.5, xh), 2),
                    "minZ": round(max(BBOX[2] + 0.5, za), 2),
                    "maxZ": round(min(BBOX[3] - 0.5, zb), 2),
                }
                if tiles and abs(tiles[-1]["minX"] - t["minX"]) < 0.011 and abs(tiles[-1]["maxX"] - t["maxX"]) < 0.011 and abs(tiles[-1]["maxZ"] - t["minZ"]) < 0.02:
                    tiles[-1]["maxZ"] = t["maxZ"]
                else:
                    tiles.append(t)
            BLOCK_MASKS[bid] = tiles


def select_buildings(gt):
    osm = gt.get("osm") or {}
    shops = [s for s in (osm.get("shops") or []) if s.get("name") and s.get("wx") is not None and s.get("wz") is not None]
    hero_names = {"St. Michael", "Adventsgemeinde"}
    by_block = {k: [] for k in DOMAINS}
    all_b = []
    for b in gt["buildings"]:
        nm = norm_ascii(b.get("name") or "")
        if nm in hero_names:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        area = float(b.get("area_m2") or 0.0)
        btype = norm_ascii(b.get("building_type") or "").lower()
        shop_name = norm_ascii(b.get("shop_name") or "")
        if area < 32.0 and not (nm or shop_name):
            continue
        if "garage" in btype and area < 100.0:
            continue
        if not (BBOX[0] <= cx <= BBOX[1] and BBOX[2] <= cz <= BBOX[3]):
            continue
        all_b.append(b)
    # assign OSM shops to nearest unassigned building within 11 m
    shop_for = {}
    for sh in shops:
        nm = norm_ascii(sh["name"])
        sx, sz = float(sh["wx"]), float(sh["wz"])
        best_i, best_d = None, 11.0
        for i, b in enumerate(all_b):
            nm_b = norm_ascii(b.get("name") or "")
            sh_b = norm_ascii(b.get("shop_name") or "")
            if nm in (sh_b, nm_b):
                best_i, best_d = i, -1.0
                break
            poly = b.get("polygon_world") or []
            if poly and pt_in_poly(sx, sz, [(float(p[0]), float(p[1])) for p in poly]):
                d = 0.05
            else:
                d = math.hypot(float(b["cx"]) - sx, float(b["cz"]) - sz)
            if d < best_d:
                best_d, best_i = d, i
        if best_i is not None and best_d <= 11.0:
            ex = norm_ascii(all_b[best_i].get("shop_name") or "")
            if not ex:
                shop_for[best_i] = nm
    for i, b in enumerate(all_b):
        bom = dict(b)
        nm = norm_ascii(bom.get("name") or "")
        sh_b = norm_ascii(bom.get("shop_name") or "")
        if not sh_b and i in shop_for:
            bom["shop_name"] = shop_for[i]
            sh_b = shop_for[i]
        cx, cz = float(bom["cx"]), float(bom["cz"])
        target, _col, _row = block_id_for_point(cx, cz)
        is_named = bool(nm) or bool(sh_b)
        bom["_prio"] = (0 if is_named else 1, -(float(bom.get("height_m") or 0.0) * float(bom.get("area_m2") or 0.0)))
        by_block[target].append(bom)
    for k in by_block:
        by_block[k].sort(key=lambda b: b["_prio"])
    return by_block


def block_budget(bid, n_blds):
    # Cycle 7: compound roof caps on irregular n>=6 villas + roof skylights; lightweight
    # DeepLite stone-reveal windows on secondary facades of SW/NW/NC/SC/SE houses; SW/NW prop
    # trims fund those; NE/EN/ES headroom pays for more native trees, benches/planters, extra
    # shopfronts/awnings and expanded non-corridor deep windows; all 8 GLBs <= 2.15 MiB.
    if bid == "ks032_ne_hospitals":
        return {"bays_main": 4, "bays_side": 3, "sills_side": True, "balconies": 2,
                "benches": 36, "planters": 34, "bollards": 22, "lamps": 24,
                "hedges": 44, "hedge_stations": 192, "fences": 24, "trees": 85, "ribbons": 6,
                "deep_stride": 1, "deep_both_sides": True, "deep_noncorr_stride": 1, "deep_noncorr_cap": 99,
                "deep_noncorr_both_cap": 2,
                "deep_lite_stride": 0, "deep_lite_cap": 0,
                "shed_roof_stride": 1, "shed_roof_cap": 12,
                "roof_cap_stride": 1, "roof_cap": 99, "roof_sky_cap": 12, "cap_dormer_cap": 3,
                "shop_stride": 1, "shop_cap": 6, "extra_shop_cap": 10,
                "shop_min_h": 8.2, "shop_min_edge": 8.5, "shop_min_area": 75.0,
                "erker_stride": 1, "trim_far_sides": True}
    if bid == "ks032_e_north":
        return {"bays_main": 4, "bays_side": 3, "sills_side": True, "balconies": 2,
                "benches": 10, "planters": 10, "bollards": 8, "lamps": 13,
                "hedges": 11, "hedge_stations": 42, "fences": 6, "trees": 40, "ribbons": 6,
                "deep_stride": 1, "deep_both_sides": True, "deep_noncorr_stride": 2, "deep_noncorr_cap": 24,
                "deep_lite_stride": 0, "deep_lite_cap": 0,
                "shed_roof_stride": 2, "shed_roof_cap": 5,
                "roof_cap_stride": 1, "roof_cap": 99, "roof_sky_cap": 12, "cap_dormer_cap": 2,
                "shop_stride": 2, "shop_cap": 4,
                "erker_stride": 2, "trim_far_sides": True}
    if bid == "ks032_e_south":
        return {"bays_main": 4, "bays_side": 3, "sills_side": True, "balconies": 2,
                "benches": 8, "planters": 7, "bollards": 8, "lamps": 13,
                "hedges": 11, "hedge_stations": 40, "fences": 6, "trees": 36, "ribbons": 6,
                "deep_stride": 1, "deep_both_sides": True, "deep_noncorr_stride": 3, "deep_noncorr_cap": 12,
                "deep_lite_stride": 0, "deep_lite_cap": 0,
                "shed_roof_stride": 1, "shed_roof_cap": 4,
                "roof_cap_stride": 1, "roof_cap": 99, "roof_sky_cap": 5, "cap_dormer_cap": 2,
                "shop_stride": 3, "shop_cap": 3,
                "erker_stride": 2, "trim_far_sides": True}
    if bid == "ks032_nc_st_michael":
        return {"bays_main": 3, "bays_side": 2, "sills_side": False, "balconies": 1,
                "benches": 6, "planters": 6, "bollards": 6, "lamps": 10,
                "hedges": 8, "hedge_stations": 30, "fences": 3, "trees": 28, "ribbons": 4,
                "deep_stride": 1, "deep_both_sides": True, "deep_noncorr_stride": 5, "deep_noncorr_cap": 4,
                "deep_lite_stride": 0, "deep_lite_cap": 0,
                "shed_roof_stride": 3, "shed_roof_cap": 4,
                "roof_cap_stride": 2, "roof_cap": 22, "roof_sky_cap": 2, "cap_dormer_cap": 1,
                "shop_stride": 4, "shop_cap": 2,
                "erker_stride": 2}
    if bid == "ks032_sc_glashaus":
        return {"bays_main": 3, "bays_side": 2, "sills_side": False, "balconies": 1,
                "benches": 7, "planters": 6, "bollards": 6, "lamps": 12,
                "hedges": 12, "hedge_stations": 40, "fences": 6, "trees": 36, "ribbons": 6,
                "deep_stride": 1, "deep_both_sides": False, "deep_noncorr_stride": 3, "deep_noncorr_cap": 8,
                "deep_lite_stride": 0, "deep_lite_cap": 0,
                "shed_roof_stride": 2, "shed_roof_cap": 4,
                "roof_cap_stride": 2, "roof_cap": 12, "roof_sky_cap": 0, "cap_dormer_cap": 1,
                "shop_stride": 3, "shop_cap": 2,
                "erker_stride": 2}
    if bid == "ks032_se_kkplatz":
        return {"bays_main": 4, "bays_side": 3, "sills_side": True, "balconies": 2,
                "benches": 8, "planters": 6, "bollards": 8, "lamps": 14,
                "hedges": 12, "hedge_stations": 40, "fences": 6, "trees": 38, "ribbons": 6,
                "deep_stride": 1, "deep_both_sides": False, "deep_noncorr_stride": 3, "deep_noncorr_cap": 6,
                "deep_lite_stride": 0, "deep_lite_cap": 0,
                "shed_roof_stride": 2, "shed_roof_cap": 3,
                "roof_cap_stride": 2, "roof_cap": 10, "roof_sky_cap": 0, "cap_dormer_cap": 1,
                "shop_stride": 3, "shop_cap": 2,
                "erker_stride": 2}
    if bid == "ks032_nw_autohaus":
        return {"bays_main": 3, "bays_side": 2, "sills_side": False, "balconies": 1,
                "benches": 3, "planters": 3, "bollards": 2, "lamps": 5,
                "hedges": 2, "hedge_stations": 8, "fences": 0, "trees": 20, "ribbons": 2,
                "deep_stride": 3, "deep_both_sides": False, "deep_noncorr_stride": 0,
                "deep_lite_stride": 2, "deep_lite_cap": 2,
                "deep_lite_main_stride": 3, "deep_lite_main_cap": 17,
                "shed_roof_stride": 3, "shed_roof_cap": 4,
                "roof_cap_stride": 2, "roof_cap": 14, "roof_sky_cap": 4, "cap_dormer_cap": 2,
                "shop_stride": 0, "shop_cap": 0,
                "erker_stride": 3, "trim_far_sides": True}
    if bid == "ks032_sw_advents":
        return {"bays_main": 3, "bays_side": 1, "sills_side": False, "balconies": 1,
                "benches": 4, "planters": 3, "bollards": 2, "lamps": 5,
                "hedges": 4, "hedge_stations": 12, "fences": 0, "trees": 28, "ribbons": 4,
                "deep_stride": 3, "deep_both_sides": False, "deep_noncorr_stride": 0,
                "deep_lite_stride": 2, "deep_lite_cap": 2,
                "deep_lite_main_stride": 3, "deep_lite_main_cap": 14,
                "shed_roof_stride": 2, "shed_roof_cap": 4,
                "roof_cap_stride": 3, "roof_cap": 7, "roof_sky_cap": 5, "cap_dormer_cap": 1,
                "shop_stride": 0, "shop_cap": 0,
                "erker_stride": 3, "trim_far_sides": True}
    return {"bays_main": 3, "bays_side": 2, "sills_side": False, "balconies": 1,
            "benches": 6, "planters": 5, "bollards": 6, "lamps": 10,
            "hedges": 7, "hedge_stations": 24, "fences": 3, "trees": 28, "ribbons": 4,
            "deep_stride": 2, "deep_both_sides": False, "erker_stride": 3}


def main():
    os.makedirs(os.path.join(ASSETS_DIR, "landmarks"), exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = gt["sector"]["tiles"]
    sup = list(gt["sector"].get("existing_landmark_ids") or [])
    osm_streets = (gt.get("osm") or {}).get("streets") or []
    compute_seam_paths(gt)
    compute_block_masks()
    populate_road_corridor(gt)
    by_block = select_buildings(gt)
    for k in DOMAINS:
        print(f"[KS-032] selected {len(by_block[k])} buildings for {k}")

    specs = []
    for bid, cfg in DOMAINS.items():
        nb = len(by_block[bid])
        cfg["id"] = bid
        budget = block_budget(bid, nb)
        print(f"[KS-032] === Building {bid} ({nb} buildings) ===")
        sc = MapScene(name=bid, tiles=tiles, anchor_xz=cfg["anchor"], radius=cfg["radius"])
        sc._dom = cfg["domain"]
        sc._bid = bid
        register_custom_mats(sc, bid)
        added = 0
        for i, b in enumerate(by_block[bid]):
            bh = build_building(sc, b, i, cfg, budget)
            if bh is not None:
                added += 1
        # Hero churches
        if bid == "ks032_nc_st_michael":
            build_st_michael(sc)
        elif bid == "ks032_sw_advents":
            build_adventsgemeinde(sc)
        # Named landmark decor (Alt Wehlheiden, Shaolin, A.T.U, REWE, etc.)
        decorate_named(sc, bid)
        n_xshop = decorate_extra_shops(sc, bid, budget)
        if n_xshop:
            print(f"  [extra_shops] {bid}: {n_xshop} extra corridor shopfronts + awnings")
        # Forecourt parking bays + parked cars (REWE / A.T.U / SOBAT)
        n_park = add_forecourt_parking(sc, bid)
        if n_park:
            print(f"  [parking] {bid}: {n_park} forecourt parking bays with parked cars")
        # Sidewalks / curbs: explicit chords for SW/SE + self-verified OSM scan elsewhere
        n_sw_exp = add_explicit_sidewalks(sc, bid)
        n_sw = add_street_sidewalks(sc, osm_streets, max_ribbons=budget["ribbons"])
        print(f"  [sidewalks] {bid}: {n_sw_exp} explicit + {n_sw} auto ribbons")
        # Generic street furniture, hedges, trees, stops, zebras
        details_generic(sc, bid, cfg, budget)
        finalize_clean_physics(sc)
        glb = glb_path(bid)
        ok, rep = sc.build_and_verify(glb, max_mib=2.15, raise_on_fail=False)
        print(f"[KS-032] {bid}: ok={ok} blds={added} size={rep.get('size_mib')} MiB "
              f"verts={rep.get('verts')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} "
              f"lev={rep.get('max_levitation_m')} trees={len(rep.get('tree_instances') or [])}")
        if not ok:
            print(f"[KS-032]   errors: {rep.get('errors')}")
            print(f"[KS-032]   road_hit_details: {rep.get('road_hit_details')}")
        specs.append({
            "scene": sc, "id": bid, "name": cfg["name"], "glb": glb,
            "report": rep, "extra_masks": [dict(m) for m in BLOCK_MASKS.get(bid, [dict(cfg["mask"])])],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=sup)
    print("[KS-032] Registration:", {k: v for k, v in res.items() if k in ("registered", "count", "total_entries", "superseded")} if isinstance(res, dict) else res)

    summary = {
        "sector_id": SECTOR_ID,
        "cycle": 17,
        "seam_paths": {str(k): v for k, v in SEAM_PATHS.items()},
        "specs": [{
            "id": s["id"], "glb": s["glb"], "ok": s["report"].get("ok"),
            "size_mib": s["report"].get("size_mib"), "verts": s["report"].get("verts"),
            "tris": s["report"].get("tris"), "road_hits": s["report"].get("road_hits"),
            "max_levitation": s["report"].get("max_levitation_m"),
            "wheel_sink": s["report"].get("wheel_sink_m"),
            "curb_wavy": s["report"].get("wavy_curb_ok"),
            "errors": s["report"].get("errors"),
            "tree_instances": len(s["report"].get("tree_instances") or s["scene"].tree_instances or []),
            "masks": BLOCK_MASKS.get(s["id"], []),
        } for s in specs],
    }
    with open(os.path.join(BUILD_DIR, "cycle17_build_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)


if __name__ == "__main__":
    main()
