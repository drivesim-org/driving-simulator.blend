#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-042 - Waldau Dorf / Wahlebach (Tier 2, Waldau) - Cycle 5 Builder.

Splits KS-042 [7600, 9100, -4550, -3600] into 10 tightly budget-balanced vertical strips (<= 2.20 MiB each):
  0. ks042_00_creek_village_west x [7600.0, 7789.0]: Wahlebach creek footbridge/approaches/reeds, TuSpo, Siebert, Zehntscheune
  1. ks042_01_kirche_entenstadl  x [7789.0, 7896.5]: Kirche Waldau hero + churchyard, Bergshaeuser Fachwerk farmstead + sandstone wall, Entenstadl
  2. ks042_02_curreli_friedhof   x [7896.5, 8061.13]: Curreli, Baeckerei Ehmer, Friedhof, Kasseler west
  3. ks042_03_sporthalle_hof     x [8061.13, 8229.0]: Hessischer Hof + terrace, Sporthalle, REWE + marked parking bays
  4. ks042_04_liegnitzer_west    x [8229.0, 8350.0]: Liegnitzer Str. estates (rebalanced) + balconies + parked cars
  5. ks042_05_breslauer_mid      x [8350.0, 8512.53]: Breslauer/Nuernberger mid estates, Liegnitzer + Buergerhaus shelters
  6. ks042_06_feuerwehr_kasseler x [8512.53, 8634.92]: Feuerwehr, Alte Schule, Haar Moden, Waldemar stops
  7. ks042_07_kasseler_shops     x [8634.92, 8745.67]: Kasseler Str. shops, Hujer, Waldauer Imbiss, Gesamtschule stop
  8. ks042_08_penny_gesamtschule x [8745.67, 8888.33]: Penny, Baeckerei Ehmer, Gesamtschule shelter, Netto + marked parking lots
  9. ks042_09_schule_netto_east  x [8888.33, 9100.0]: Offene Schule, Turnhalle, school bike shed + racks/bins, Keramikraum

Cycle 5 upgrades:
  - Authentic Hessian historic village core (x < 7925): FSB LoD2 eave heights (1-2 storey Fachwerkhaeuser instead
    of bloated 12 m boxes), warm cream/ochre/sage/brick plaster palette, terracotta clay roofs, genuine exposed
    oak half-timbering with diagonal K-Streben + gable struts + painted shutters + sandstone plinths.
  - Bergshaeuser Strasse 4/2 hero farmstead: weathered warm-sandstone ashlar boundary wall with copings, piers,
    courtyard entrance gap + timber gate, trimmed rounded shrubs and wooden bench; sightline opened.
  - Kirche Waldau: continuous straight paved axis from south iron gate to west tower portal + gravel/lawn beds
    under all 17 headstones.
  - Retail lots: painted white stall lines (RM_ParkingLineDE) + low kerbed planting islands; rebalanced strip 4/5
    cut to 8350 m + added balconies/dormers/cars; >= 120 m curbs in strip 3; school bike shed + racks/bins (strip 9);
    visitor cars + bin at Entenstadl/church.
  - Wahlebach timber footbridge anchored with stone approach pads, timber step ramps, riverside bench + trail signpost.

Cycle 4 upgrades:
  - 10 balanced strips (secondary upper-floor sills trimmed to reclaim ~16.5k verts) restoring ~1,050-1,100 m
    of continuous smooth granite sidewalks across Breslauer/Liegnitzer/Kasseler/Bergshaeuser/Nuernberger Str.
  - Dormers upgraded to crisp triangular pitched mini-roof caps (2 sloped quads + pediment) and street-facing
    slope biased (alongside street-biased south-facing solar PV arrays).
  - Curated flush-seated parked cars at REWE/Getraenkemarkt/Netto/Penny/Baeckerei Ehmer/TuSpo/Siebert/Liegnitzer/
    Kasseler/Waldemar/school lots + bicycle racks, waste bins and Deutsche Post boxes.
  - Wahlebach creek: small timber pedestrian footbridge (abutments, stringers, deck, piers, railings) + dense
    alphaMode=MASK reed/riparian shrub clumps along the dry green corridor (0 opaque water quads).
  - Kirche Waldau churchyard: 17 detailed headstones (stone plinth, slab, bevel cap, metal cross/inlay), paired
    south-gate lindens framing iron gate opening, sandstone notice board with PIL plaque.
  - PIL signs for TuSpo Waldau 1889, Siebert Technischer Grosshandel + striped fabric awnings (red/cream,
    green/cream, blue/white) across village and retail shopfronts.
"""
from __future__ import annotations

import collections
import json
import math
import os
import random
import sys

# Pre-import Blender Python 3.13 PIL & numpy BEFORE mapkit/kbk imports
import numpy  # noqa: F401
import PIL  # noqa: F401
from PIL import Image, ImageDraw

ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
TOOLS_DIR = ROOT + "/models/kassel_v400/tools"
for _p in (
    ROOT + "/models/baunatal_redzone_v300",
    ROOT + "/models/baunatal_v300",
    TOOLS_DIR,
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

SECTOR_ID = "KS-042"
SDIR = ROOT + "/models/kassel_v400/sectors/KS-042"
OUT_DIR = ROOT + "/docs/game_assets/landmarks"

# 10 strictly disjoint vertical strips inside [7600, 9100] x [-3600, -4550] (Cycle 3/6 budget-balanced)
STRIPS = [
    ("ks042_00_creek_village_west", "KS-042 Wahlebach Creek, TuSpo & Siebert", 7600.0, 7789.0, 7694.0, -4075.0),
    ("ks042_01_kirche_entenstadl", "KS-042 Kirche Waldau & Entenstadl Beer Garden", 7789.0, 7896.5, 7849.0, -4075.0),
    ("ks042_02_curreli_friedhof", "KS-042 Curreli, Baeckerei Ehmer & Friedhof", 7896.5, 8061.13, 7985.0, -4075.0),
    ("ks042_03_sporthalle_hof", "KS-042 Sporthalle, Hessischer Hof & REWE", 8061.13, 8221.8, 8145.0, -4075.0),
    ("ks042_04_liegnitzer_west", "KS-042 Liegnitzer Strasse West Estates", 8221.8, 8370.0, 8298.0, -4075.0),
    ("ks042_05_breslauer_mid", "KS-042 Breslauer & Nuernberger Mid Estates", 8370.0, 8512.53, 8437.0, -4075.0),
    ("ks042_06_feuerwehr_kasseler", "KS-042 Feuerwehr, Alte Schule & Waldemar-Petersen", 8512.53, 8634.92, 8574.0, -4075.0),
    ("ks042_07_kasseler_shops", "KS-042 Kasseler Strasse Shops, Imbiss & Hujer", 8634.92, 8745.67, 8690.0, -4075.0),
    ("ks042_08_penny_gesamtschule", "KS-042 Penny, Gesamtschule Waldau & Netto", 8745.67, 8888.33, 8817.0, -4075.0),
    ("ks042_09_schule_netto_east", "KS-042 Offene Schule, Turnhalle & Netto East", 8888.33, 9100.0, 8994.0, -4075.0),
]

CURB_LEN_BY_STRIP = [105.0, 105.0, 110.0, 102.0, 195.0, 110.0, 100.0, 100.0, 130.0, 105.0]

# Cycle 6 boundary balancing: nearest east-edge strip-1 houses reassigned to strip 2 so strip 1 retains
# full hero Fachwerk/eave/brick detail comfortably under the 2.20 MiB budget.
STRIP_BLD_OVERRIDE = {
    "way/254386562": 2,
    "way/254386542": 2,
    "way/254386535": 4,
    "way/254386540": 4,
    "way/254386528": 4,
    "way/241288594": 4,
}


def assign_building_strip(b):
    """Return owning strip index for building b (explicit override, else x-center range)."""
    ov = STRIP_BLD_OVERRIDE.get(str(b.get("id") or ""))
    if ov is not None:
        return ov
    cx = float(b.get("cx") or 0.0)
    for si, st in enumerate(STRIPS):
        if st[2] <= cx < st[3]:
            return si
    return 0

CURB_STREET_PRIORITY = [
    "Breslauer Stra\u00dfe",
    "Liegnitzer Stra\u00dfe",
    "Kasseler Stra\u00dfe",
    "Glogauer Stra\u00dfe",
    "Bergsh\u00e4user Stra\u00dfe",
    "Waldemar-Petersen-Stra\u00dfe",
    "N\u00fcrnberger Stra\u00dfe",
    "G\u00f6rlitzer Stra\u00dfe",
    "Stegerwaldstra\u00dfe",
    "Marie-Curie-Stra\u00dfe",
    "Am Stege",
    "Im Kreutzhof",
    "Feldbachring",
    "Vautswiesenweg",
    "Am F\u00f6rsterhof",
]

# Keepout circles (wx, wz, radius) to preserve key architectural sightlines
SIGHTLINE_KEEPOUTS = [
    (7802.0, -4169.0, 11.0),   # commons_04/05 view along Bergshaeuser Str.
    (7827.0, -4163.0, 16.5),   # open sightline across sandstone wall to Fachwerk farmstead
    (7808.0, -4206.0, 13.5),   # Kirche Waldau nave & tower
    (8056.0, -3617.0, 9.0),    # commons_03 Friedhof bus stop
    (8193.0, -4281.0, 9.0),    # commons_01 Görlitzer Str.
    (8765.0, -3892.0, 10.0),   # Penny / Baeckerei Ehmer retail frontage
    (8886.0, -3890.0, 10.0),   # Netto retail frontage
    (8916.0, -4141.0, 15.0),   # Offene Schule Waldau frontage
]

# ------------------------------------------------------------------------------
# PIL textures for shop fascia signs, NVV header and clock faces
# ------------------------------------------------------------------------------
SIGN_DEFS = {
    "ShopSign_ks042_rewe": dict(text="REWE", bg=(204, 24, 36), fg=(250, 250, 250), w=512, h=112, font_frac=0.72),
    "ShopSign_ks042_rewe_getraenke": dict(text="REWE Getr\u00e4nkemarkt", bg=(204, 24, 36), fg=(250, 250, 250), w=768, h=112, font_frac=0.50),
    "ShopSign_ks042_netto": dict(text="Netto", sub="Marken-Discount", bg=(252, 214, 8), fg=(198, 16, 22), sub_fg=(26, 26, 26), w=512, h=128),
    "ShopSign_ks042_penny": dict(text="Penny", bg=(216, 24, 30), fg=(250, 248, 242), w=512, h=112, font_frac=0.68),
    "ShopSign_ks042_ehmer": dict(text="B\u00e4ckerei Ehmer", bg=(142, 28, 24), fg=(250, 240, 220), border=(228, 190, 120), w=512, h=96),
    "ShopSign_ks042_hessischer_hof": dict(text="Hessischer Hof", bg=(32, 62, 40), fg=(248, 232, 192), border=(208, 172, 92), w=640, h=112),
    "ShopSign_ks042_entenstadl": dict(text="Entenstadl", bg=(52, 34, 22), fg=(248, 232, 196), border=(190, 150, 90), w=512, h=96),
    "ShopSign_ks042_imbiss": dict(text="Waldauer Imbiss", bg=(158, 30, 26), fg=(252, 224, 96), w=512, h=96),
    "ShopSign_ks042_may_garden": dict(text="May Garden", bg=(26, 96, 50), fg=(248, 244, 230), w=512, h=96),
    "ShopSign_ks042_haar_moden": dict(text="Haar Moden", bg=(74, 32, 62), fg=(248, 216, 228), w=512, h=96),
    "ShopSign_ks042_brotladen": dict(text="Schw\u00e4lmer Brotladen", bg=(112, 66, 30), fg=(250, 238, 214), w=512, h=96),
    "ShopSign_ks042_kiosk": dict(text="ZweiDrei Kiosk", bg=(20, 74, 108), fg=(246, 248, 250), w=512, h=96),
    "ShopSign_ks042_kaskad": dict(text="Kaskad", bg=(26, 88, 64), fg=(248, 240, 220), w=512, h=96),
    "ShopSign_ks042_curreli": dict(text="Curreli Fu\u00dfb\u00f6den", bg=(36, 44, 52), fg=(240, 236, 224), w=512, h=96),
    "ShopSign_ks042_dream_hair": dict(text="Dream Hair", bg=(44, 32, 72), fg=(244, 222, 238), w=512, h=96),
    "ShopSign_ks042_hofmann": dict(text="Fris\u00f6r Hoffmann", bg=(36, 36, 40), fg=(246, 240, 232), w=512, h=96),
    "ShopSign_ks042_feuerwehr": dict(text="FEUERWEHR WALDAU", bg=(196, 22, 26), fg=(250, 250, 250), w=640, h=96),
    "ShopSign_ks042_alte_schule": dict(text="Alte Schule Waldau", bg=(56, 72, 86), fg=(246, 242, 228), w=512, h=96),
    "ShopSign_ks042_hujer": dict(text="HUJER Lasertechnik", bg=(32, 42, 54), fg=(236, 240, 244), w=512, h=96),
    "ShopSign_ks042_nvv": dict(text="NVV", bg=(0, 74, 146), fg=(250, 250, 250), w=256, h=96, font_frac=0.72),
    "ShopSign_ks042_offene_schule": dict(text="Offene Schule Waldau", bg=(40, 74, 104), fg=(248, 248, 246), w=640, h=96),
    "ShopSign_ks042_tuspo": dict(text="TuSpo Waldau 1889", bg=(18, 76, 138), fg=(250, 250, 250), border=(230, 200, 90), w=640, h=112, font_frac=0.50),
    "ShopSign_ks042_siebert": dict(text="Siebert Technischer Grosshandel", bg=(30, 50, 84), fg=(246, 248, 250), border=(196, 202, 210), w=768, h=96, font_frac=0.43),
    "ShopSign_ks042_kirche_notice": dict(text="Ev. Kirchengemeinde Waldau", bg=(238, 230, 210), fg=(40, 36, 30), border=(120, 92, 58), w=640, h=112, font_frac=0.42),
    "ShopSign_ks042_wahlebach": dict(text="Wahlebachweg", sub="Fuldaaue 400 m", bg=(38, 76, 44), fg=(246, 242, 224), border=(232, 224, 198), w=512, h=112, font_frac=0.50),
}

AWNING_STRIPES = {
    "ShopSign_ks042_awn_red_cream": ((176, 32, 30), (244, 236, 214), 10),
    "ShopSign_ks042_awn_green_cream": ((28, 92, 48), (244, 238, 218), 10),
    "ShopSign_ks042_awn_blue_white": ((28, 66, 128), (244, 246, 248), 10),
}


def ensure_striped_awning_tex(scene, key):
    mb = scene.mat_bank
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if os.path.exists(path):
        return key
    c1, c2, n_stripes = AWNING_STRIPES[key]
    w, h = 512, 128
    im = Image.new("RGB", (w, h), c2)
    dr = ImageDraw.Draw(im)
    sw = w / float(n_stripes)
    for i in range(n_stripes):
        if i % 2 == 0:
            dr.rectangle([int(i * sw), 0, int((i + 1) * sw), h], fill=c1)
    dr.rectangle([0, h - 8, w, h], fill=tuple(int(c * 0.78) for c in c1))
    _save_baseline_jpeg(im, path, quality=88)
    return key


def ensure_sign_tex(scene, key):
    mb = scene.mat_bank
    d = SIGN_DEFS[key]
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if os.path.exists(path):
        return key
    w, h = int(d.get("w", 512)), int(d.get("h", 96))
    bg, fg = d["bg"], d["fg"]
    border = d.get("border")
    im = Image.new("RGB", (w, h), bg)
    dr = ImageDraw.Draw(im)
    if border:
        dr.rectangle([3, 3, w - 4, h - 4], outline=border, width=4)
    sub = d.get("sub")
    if sub:
        main_h = int(h * 0.66)
        fsz = int(main_h * 0.78)
        f = _load_font(fsz)
        _draw_centered(dr, (10, 2, w - 10, main_h), d["text"], f, fg)
        fs2 = int((h - main_h) * 0.66)
        f2 = _load_font(max(10, fs2))
        _draw_centered(dr, (10, main_h - 4, w - 10, h - 4), sub, f2, d.get("sub_fg", fg))
    else:
        ff = float(d.get("font_frac", 0.62))
        fsz = int(h * ff)
        for _ in range(8):
            f = _load_font(fsz)
            bb = dr.textbbox((0, 0), d["text"], font=f)
            if (bb[2] - bb[0]) <= w - 26 or fsz <= 14:
                break
            fsz -= 2
        _draw_centered(dr, (10, 2, w - 10, h - 2), d["text"], f, fg)
    _save_baseline_jpeg(im, path, quality=88)
    return key


def ensure_clock_tex(scene, key="ShopSign_ks042_clock"):
    mb = scene.mat_bank
    path = os.path.join(mb.cache_dir, f"mk_{key}.jpg")
    mb._proc_files[key] = path
    if os.path.exists(path):
        return key
    S = 256
    im = Image.new("RGB", (S, S), (232, 226, 210))
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, S - 1, S - 1], outline=(42, 42, 46), width=12)
    dr.ellipse([22, 22, S - 23, S - 23], fill=(244, 240, 226), outline=(36, 36, 40), width=6)
    for hr in range(12):
        ang = math.radians(hr * 30.0 - 90.0)
        r0 = 78 if hr % 3 == 0 else 88
        r1 = 104
        dr.line([(S / 2 + math.cos(ang) * r0, S / 2 + math.sin(ang) * r0),
                 (S / 2 + math.cos(ang) * r1, S / 2 + math.sin(ang) * r1)], fill=(30, 30, 34),
                width=6 if hr % 3 == 0 else 3)
    dr.line([(S / 2, S / 2), (S / 2 - 34, S / 2 - 46)], fill=(20, 20, 24), width=10)
    dr.line([(S / 2, S / 2), (S / 2 + 58, S / 2 + 22)], fill=(20, 20, 24), width=7)
    dr.ellipse([S / 2 - 8, S / 2 - 8, S / 2 + 8, S / 2 + 8], fill=(160, 30, 26))
    _save_baseline_jpeg(im, path, quality=90)
    return key


# ------------------------------------------------------------------------------
# Shop / hero overrides
# ------------------------------------------------------------------------------
SHOPS_BY_BLD = {
    "way/193940754": [  # REWE supermarket big box
        dict(sign="ShopSign_ks042_rewe", rank=0, wf=0.50, maxw=8.5, h=0.64, band=True),
        dict(sign="ShopSign_ks042_rewe", rank=1, wf=0.44, maxw=7.0, h=0.60, band=True),
        dict(sign="ShopSign_ks042_brotladen", rank=2, wf=0.34, maxw=3.8, h=0.50, band=False),
    ],
    "way/1529414568": [  # REWE Getraenkemarkt
        dict(sign="ShopSign_ks042_rewe_getraenke", rank=0, wf=0.66, maxw=7.6, h=0.66, band=True),
        dict(sign="ShopSign_ks042_rewe", rank=1, wf=0.42, maxw=5.0, h=0.56, band=True),
    ],
    "way/193940746": [  # ZweiDrei Kiosk
        dict(sign="ShopSign_ks042_kiosk", rank=0, wf=0.64, maxw=4.4, h=0.58, band=True, awning="ShopSign_ks042_awn_blue_white"),
    ],
    "way/193940751": [  # Kaskad
        dict(sign="ShopSign_ks042_kaskad", rank=0, wf=0.46, maxw=4.8, h=0.60, band=True, awning="ShopSign_ks042_awn_green_cream"),
    ],
    "way/198872626": [  # Netto Marken-Discount
        dict(sign="ShopSign_ks042_netto", rank=0, wf=0.52, maxw=8.5, h=0.66, band=True),
        dict(sign="ShopSign_ks042_netto", rank=1, wf=0.44, maxw=7.0, h=0.60, band=True),
    ],
    "way/198873086": [  # Penny + Baeckerei Ehmer
        dict(sign="ShopSign_ks042_penny", rank=0, wf=0.42, maxw=6.5, h=0.64, band=True),
        dict(sign="ShopSign_ks042_penny", rank=1, wf=0.40, maxw=5.5, h=0.58, band=True),
        dict(sign="ShopSign_ks042_ehmer", rank=2, wf=0.36, maxw=4.2, h=0.52, band=False, awning="ShopSign_ks042_awn_red_cream"),
    ],
    "way/254572950": [  # May Garden
        dict(sign="ShopSign_ks042_may_garden", rank=0, wf=0.52, maxw=7.2, h=0.68, band=True, awning="ShopSign_ks042_awn_green_cream"),
        dict(sign="ShopSign_ks042_may_garden", rank=1, wf=0.42, maxw=5.5, h=0.60, band=True),
    ],
    "way/254572894": [  # May Garden glasshouse / hall
        dict(sign="ShopSign_ks042_may_garden", rank=0, wf=0.42, maxw=5.0, h=0.60, band=True),
    ],
    "way/254386538": [  # Hessischer Hof
        dict(sign="ShopSign_ks042_hessischer_hof", rank=0, wf=0.62, maxw=6.4, h=0.70, band=True, awning="ShopSign_ks042_awn_green_cream"),
    ],
    "way/254386443": [  # Entenstadl
        dict(sign="ShopSign_ks042_entenstadl", rank=0, wf=0.58, maxw=4.8, h=0.62, band=False, awning="ShopSign_ks042_awn_red_cream"),
    ],
    "way/254386497": [  # Baeckerei Ehmer (Nuernberger Str.)
        dict(sign="ShopSign_ks042_ehmer", rank=0, wf=0.60, maxw=4.8, h=0.60, band=True, awning="ShopSign_ks042_awn_red_cream"),
    ],
    "way/254572948": [  # Waldauer Imbiss
        dict(sign="ShopSign_ks042_imbiss", rank=0, wf=0.78, maxw=4.2, h=0.60, band=True, awning="ShopSign_ks042_awn_red_cream"),
    ],
    "way/254386487": [  # Curreli Fussboeden
        dict(sign="ShopSign_ks042_curreli", rank=0, wf=0.56, maxw=5.2, h=0.62, band=True, awning="ShopSign_ks042_awn_red_cream"),
    ],
    "way/254386467": [  # Frisoer Hoffmann
        dict(sign="ShopSign_ks042_hofmann", rank=0, wf=0.50, maxw=4.4, h=0.58, band=True, awning="ShopSign_ks042_awn_blue_white"),
    ],
    "way/253810139": [  # Dream Hair
        dict(sign="ShopSign_ks042_dream_hair", rank=0, wf=0.50, maxw=4.4, h=0.58, band=True, awning="ShopSign_ks042_awn_blue_white"),
    ],
    "way/241488744": [  # Haar Moden
        dict(sign="ShopSign_ks042_haar_moden", rank=0, wf=0.70, maxw=4.2, h=0.58, band=True, awning="ShopSign_ks042_awn_red_cream"),
    ],
    "way/254687023": [  # Vereinsheim TuSpo Waldau 1889 e.V.
        dict(sign="ShopSign_ks042_tuspo", rank=0, wf=0.74, maxw=4.6, h=0.58, band=True),
    ],
    "Building_DEHE06180000tRpq": [  # Siebert Technischer Grosshandel main hall
        dict(sign="ShopSign_ks042_siebert", rank=0, wf=0.46, maxw=8.2, h=0.68, band=True),
        dict(sign="ShopSign_ks042_siebert", rank=1, wf=0.42, maxw=6.8, h=0.64, band=True),
    ],
    "Building_DEHE06180000tRre": [  # Siebert entrance annex
        dict(sign="ShopSign_ks042_siebert", rank=0, wf=0.68, maxw=4.2, h=0.54, band=False),
    ],
    "Building_DEHE06180000tQfy": [  # Freiwillige Feuerwehr
        dict(sign="ShopSign_ks042_feuerwehr", rank=0, wf=0.60, maxw=5.6, h=0.64, band=False),
    ],
    "way/253786439": [  # Alte Schule Waldau
        dict(sign="ShopSign_ks042_alte_schule", rank=0, wf=0.46, maxw=4.8, h=0.60, band=False),
    ],
    "way/124905393": [  # Hujer Lasertechnik
        dict(sign="ShopSign_ks042_hujer", rank=0, wf=0.36, maxw=8.0, h=0.72, band=True),
        dict(sign="ShopSign_ks042_hujer", rank=1, wf=0.32, maxw=6.0, h=0.64, band=True),
    ],
    "way/131703598": [  # Offene Schule Waldau
        dict(sign="ShopSign_ks042_offene_schule", rank=0, wf=0.32, maxw=6.5, h=0.68, band=False),
    ],
}

BIG_BOX_IDS = {"way/193940754", "way/198872626", "way/198873086", "way/1529414568", "way/254572950"}

HERO_STYLE = {
    "way/193940754": ("plaster_cream_de", "flat", "roof_metal_de", "ribbon"),
    "way/198872626": ("plaster_cream_de", "flat", "roof_metal_de", "ribbon"),
    "way/198873086": ("plaster_warm_de", "flat", "roof_metal_de", "ribbon"),
    "way/1529414568": ("plaster_cream_de", "flat", "roof_slate_de", "ribbon"),
    "way/254572950": ("plaster_warm_de", "flat", "roof_metal_de", "ribbon"),
    "way/254572894": ("plaster_warm_de", "flat", "roof_metal_de", "ribbon"),
    "way/254386538": ("plaster_warm_de", "gable", "roof_clay_de", "fachwerk"),
    "way/254386443": ("plaster_cream_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/208347560": ("stone_wall_de", "gable", "roof_clay_de", "fachwerk"),
    "way/251378254": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/254386487": ("plaster_warm_de", "gable", "roof_clay_de", "casement"),
    "Building_DEHE06180000tQfy": ("brick_red_de", "gable", "roof_clay_de", "casement"),
    "way/124905393": ("brick_red_de", "flat", "roof_metal_de", "ribbon"),
    "way/131703598": ("plaster_warm_de", "flat", "roof_metal_de", "ribbon"),
    "way/131703893": ("plaster_cream_de", "flat", "roof_metal_de", "ribbon"),
    "way/165016542": ("plaster_cream_de", "flat", "roof_metal_de", "ribbon"),
    "way/253786439": ("plaster_cream_de", "gable", "roof_clay_de", "casement"),
}

# Historic Hessian village core palette (x < 7925) - warm plaster, ochre, sage, red brick + clay roofs
VILLAGE_HERO_STYLE = {
    # Bergshaeuser Strasse farmstead & street-facing Fachwerk heroes (commons_04/05 view)
    "way/254386558": ("KS042_PlasterOchreDE", "gable", "KS042_RoofClayRedDE", "fachwerk"),   # farmstead house south of road
    "way/254386472": ("KS042_PlasterOchreDE", "gable", "roof_clay_de", "fachwerk"),     # Bergshaeuser Str. 5
    "way/254386453": ("KS042_PlasterOchreDE", "gable", "KS042_RoofClayRedDE", "fachwerk"),  # Bergshaeuser Str. 3
    "way/251378265": ("KS042_PlasterOchreDE", "gable", "KS042_RoofClayRedDE", "fachwerk"),     # Bergshaeuser Str. 2
    "way/254386546": ("plaster_warm_de", "gable", "KS042_RoofClayBrownDE", "fachwerk"),  # farm barn 1.5-storey
    "way/254386474": ("KS042_PlasterOchreDE", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/254386446": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "casement"),  # kindergarten
    "way/251378263": ("plaster_warm_de", "gable", "roof_clay_de", "fachwerk"),    # Am Foersterhof 7
    "way/251378255": ("plaster_cream_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/251378234": ("plaster_cream_de", "gable", "KS042_RoofClayBrownDE", "fachwerk"),
    "way/251378218": ("plaster_warm_de", "gable", "roof_clay_de", "casement"),
    "way/254386462": ("KS042_PlasterOchreDE", "gable", "KS042_RoofClayRedDE", "fachwerk"),  # Bergshaeuser Str. 1
    "way/254386562": ("plaster_cream_de", "gable", "roof_clay_de", "casement"),
    "way/254386525": ("plaster_warm_de", "gable", "KS042_RoofClayBrownDE", "casement"),
    "way/251378230": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "casement"),
    # West village core (Zehntscheune surroundings, Am Foersterhof, Vautswiesenweg)
    "way/254386529": ("plaster_warm_de", "gable", "roof_clay_de", "fachwerk"),
    "way/251378273": ("plaster_cream_de", "gable", "KS042_RoofClayBrownDE", "fachwerk"),
    "way/251378261": ("plaster_cream_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/254386480": ("plaster_cream_de", "gable", "roof_clay_de", "fachwerk"),
    "way/254386499": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/254386508": ("plaster_warm_de", "gable", "roof_clay_de", "fachwerk"),
    "way/254386523": ("plaster_cream_de", "gable", "KS042_RoofClayBrownDE", "fachwerk"),
    "way/254386491": ("plaster_warm_de", "gable", "roof_clay_de", "casement"),
    "way/254386527": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "casement"),
    "way/251378235": ("plaster_cream_de", "gable", "roof_clay_de", "fachwerk"),
    "way/251378266": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/251378249": ("plaster_cream_de", "gable", "roof_clay_de", "casement"),
    "way/251378237": ("plaster_warm_de", "gable", "KS042_RoofClayBrownDE", "casement"),
    "way/251378238": ("plaster_cream_de", "gable", "roof_clay_de", "casement"),
    "way/254386439": ("plaster_warm_de", "gable", "KS042_RoofClayRedDE", "fachwerk"),
    "way/254386445": ("plaster_cream_de", "gable", "roof_clay_de", "fachwerk"),
    "way/251673062": ("plaster_warm_de", "gable", "KS042_RoofClayBrownDE", "casement"),
    "way/251673053": ("plaster_cream_de", "gable", "roof_clay_de", "casement"),
    "way/251673066": ("plaster_cream_de", "gable", "KS042_RoofClayRedDE", "casement"),
}

SOLID_MATS = [
    ("GoldCrossDE", (0.86, 0.68, 0.22), 0.32, 0.88, 0.50),
    ("KS042_TimberDark", (0.135, 0.078, 0.042), 0.84, 0.0, 0.22),
    ("RM_ParkingLineDE", (0.86, 0.86, 0.82), 0.78, 0.0, 0.18),
    ("KS042_ShutterGreenDE", (0.075, 0.21, 0.115), 0.72, 0.0, 0.24),
    ("KS042_ShutterRedDE", (0.33, 0.065, 0.050), 0.72, 0.0, 0.24),
    ("KS042_ShutterBrownDE", (0.175, 0.095, 0.048), 0.76, 0.0, 0.22),
    ("KS042_DoorGreen", (0.055, 0.14, 0.085), 0.68, 0.0, 0.28),
    ("KS042_DoorWood", (0.18, 0.095, 0.045), 0.72, 0.0, 0.26),
    ("KS042_BalconyConc", (0.58, 0.57, 0.54), 0.86, 0.0, 0.22),
    ("KS042_AwningGreen", (0.04, 0.16, 0.075), 0.80, 0.0, 0.22),
    ("KS042_AwningRed", (0.48, 0.035, 0.035), 0.80, 0.0, 0.22),
    ("KS042_AwningCream", (0.82, 0.78, 0.63), 0.82, 0.0, 0.22),
    ("KS042_AwningYellow", (0.88, 0.68, 0.045), 0.80, 0.0, 0.22),
    ("KS042_AwningBordeaux", (0.24, 0.028, 0.045), 0.80, 0.0, 0.22),
    ("KS042_AwningBrown", (0.14, 0.07, 0.035), 0.82, 0.0, 0.22),
    ("KS042_AwningBlue", (0.045, 0.16, 0.38), 0.80, 0.0, 0.22),
    ("KS042_MetalDark", (0.075, 0.08, 0.09), 0.42, 0.62, 0.38),
    ("KS042_WhiteTrim", (0.86, 0.85, 0.80), 0.70, 0.0, 0.26),
    ("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.22),
    ("KS042_PVBlueDE", (0.016, 0.040, 0.135), 0.20, 0.38, 0.52),
    ("KS042_GardenTimberDE", (0.22, 0.125, 0.062), 0.78, 0.0, 0.24),
    ("KS042_ParasolCreamDE", (0.84, 0.79, 0.64), 0.82, 0.0, 0.22),
    ("KS042_ParasolBordeauxDE", (0.30, 0.045, 0.060), 0.80, 0.0, 0.22),
    ("KS042_RoofShadowDarkDE", (0.035, 0.038, 0.044), 0.65, 0.10, 0.28),
    ("KS042_TerracottaPotDE", (0.44, 0.19, 0.10), 0.82, 0.0, 0.20),
    ("KS042_TroughWaterDE", (0.045, 0.085, 0.075), 0.12, 0.10, 0.55),
    ("KS042_BoxwoodSolidDE", (0.10, 0.20, 0.075), 0.88, 0.0, 0.16),
    ("KS042_BoxwoodLightDE", (0.21, 0.36, 0.11), 0.86, 0.0, 0.18),
    ("KS042_MortarCreamDE", (0.62, 0.58, 0.49), 0.90, 0.0, 0.14),
    ("CarTireDE", (0.045, 0.046, 0.050), 0.84, 0.0, 0.14),
    ("CarRimDE", (0.56, 0.58, 0.60), 0.36, 0.68, 0.40),
    ("CarRoofLiteDE", (0.34, 0.36, 0.39), 0.34, 0.34, 0.38),
    ("CarPaintSilverDE", (0.48, 0.50, 0.52), 0.28, 0.46, 0.44),
    ("CarPaintNavyDE", (0.045, 0.085, 0.20), 0.28, 0.46, 0.44),
    ("CarPaintRedDE", (0.32, 0.040, 0.042), 0.28, 0.44, 0.44),
    ("CarPaintWhiteDE", (0.70, 0.71, 0.69), 0.30, 0.32, 0.42),
    ("CarPaintAnthraciteDE", (0.042, 0.046, 0.054), 0.28, 0.48, 0.46),
    ("CarPaintBlueDE", (0.055, 0.15, 0.30), 0.28, 0.46, 0.44),
]


def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in SOLID_MATS:
        mb.register_solid_mat(name, rgb, rough, metal, spec)
    for awn_key in AWNING_STRIPES:
        ensure_striped_awning_tex(scene, awn_key)
    # Zero-extra-PBR-tile roof tint variants (reuse cached Poly Haven roof_clay/roof_slate maps)
    mb._tex_specs["KS042_RoofClayBrownDE"] = {
        "diff": "clay_roof_tiles_02_diff.jpg",
        "nor": "clay_roof_tiles_02_nor.jpg",
        "rough": "clay_roof_tiles_02_rough.jpg",
        "tint": (0.72, 0.56, 0.48),
        "roughness": 0.82,
        "metallic": 0.0,
        "nor_strength": 0.85,
        "max_dim": 512,
    }
    mb._tex_specs["KS042_RoofClayRedDE"] = {
        "diff": "clay_roof_tiles_02_diff.jpg",
        "nor": "clay_roof_tiles_02_nor.jpg",
        "rough": "clay_roof_tiles_02_rough.jpg",
        "tint": (1.02, 0.68, 0.54),
        "roughness": 0.80,
        "metallic": 0.0,
        "nor_strength": 0.85,
        "max_dim": 512,
    }
    mb._tex_specs["KS042_RoofSlateDarkDE"] = {
        "diff": "roof_slates_02_diff.jpg",
        "nor": "roof_slates_02_nor.jpg",
        "rough": None,
        "tint": (0.56, 0.60, 0.66),
        "roughness": 0.70,
        "metallic": 0.04,
        "nor_strength": 0.80,
        "max_dim": 512,
    }
    # Cycle 6 Hessian Fachwerk palette: brighter lime-plaster infill, warm red-brick ground-floor panels,
    # and sun-warmed sandstone ashlar (reuse cached nor/rough maps; only diff tile gains a tinted copy)
    mb._tex_specs["KS042_PlasterOchreDE"] = {
        "diff": "painted_plaster_wall_diff.jpg",
        "nor": "painted_plaster_wall_nor.jpg",
        "rough": "painted_plaster_wall_rough.jpg",
        "tint": (1.56, 1.42, 1.20),
        "roughness": 0.86,
        "metallic": 0.0,
        "nor_strength": 0.55,
        "max_dim": 256,
    }
    mb._tex_specs["KS042_BrickWarmDE"] = {
        "diff": "red_brick_03_diff.jpg",
        "nor": "red_brick_03_nor.jpg",
        "rough": "red_brick_03_rough.jpg",
        "tint": (1.72, 1.26, 0.98),
        "roughness": 0.84,
        "metallic": 0.0,
        "nor_strength": 0.80,
        "max_dim": 256,
    }
    mb._tex_specs["KS042_SandstoneWarmDE"] = {
        "diff": "sandstone_blocks_05_diff.jpg",
        "nor": "sandstone_blocks_05_nor.jpg",
        "rough": "sandstone_blocks_05_rough.jpg",
        "tint": (1.28, 1.11, 0.90),
        "roughness": 0.88,
        "metallic": 0.0,
        "nor_strength": 0.80,
        "max_dim": 320,
    }
    # Cycle 7: sun-lit boxwood foliage texture (tinted park grass diff, no extra normal map -> tiny budget)
    mb._tex_specs["KS042_BoxwoodDE"] = {
        "diff": "park_grass_diff.jpg",
        "nor": None,
        "rough": None,
        "tint": (0.56, 1.02, 0.66),
        "roughness": 0.90,
        "metallic": 0.0,
        "nor_strength": 0.0,
        "max_dim": 256,
    }
    # Cycle 8: lighter spring-green boxwood variant for two-tone shrub crowns over the coping
    mb._tex_specs["KS042_BoxwoodLightDE"] = {
        "diff": "park_grass_diff.jpg",
        "nor": None,
        "rough": None,
        "tint": (0.84, 1.42, 0.90),
        "roughness": 0.88,
        "metallic": 0.0,
        "nor_strength": 0.0,
        "max_dim": 128,
    }


# ------------------------------------------------------------------------------
# Low-level geometry helpers
# ------------------------------------------------------------------------------
def world_quad(scene, p0, p1, p2, p3, mat, expected_n=None, uv=(0, 0, 1, 1), uv_scale=None):
    """Emit world-space quad (wx East, wy Up, wz South) with outward winding & per-corner UVs."""
    pts = [p0, p1, p2, p3]
    uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])]
    loc = [scene.to_local(*p) for p in pts]
    if expected_n is not None:
        e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
        e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        enx, eny, enz = expected_n[0], -expected_n[2], expected_n[1]
        if (nx * enx + ny * eny + nz * enz) < 0.0:
            pts = [p0, p3, p2, p1]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            loc = [scene.to_local(*p) for p in pts]
    if uv_scale is not None:
        u0 = float(uv_scale)
        e_u = math.sqrt((loc[1][0] - loc[0][0]) ** 2 + (loc[1][1] - loc[0][1]) ** 2 + (loc[1][2] - loc[0][2]) ** 2) * u0
        e_v = math.sqrt((loc[3][0] - loc[0][0]) ** 2 + (loc[3][1] - loc[0][1]) ** 2 + (loc[3][2] - loc[0][2]) ** 2) * u0
        uvs = [(0.0, 0.0), (e_u, 0.0), (e_u, e_v), (0.0, e_v)]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def box4(scene, c4, y0, y1, mat, skip_bottom=True, sides_only=False):
    """Vertical prism/box from 4 world XZ corners (ordered around perimeter)."""
    cx = sum(p[0] for p in c4) * 0.25
    cz = sum(p[1] for p in c4) * 0.25
    if not sides_only:
        world_quad(scene,
                   (c4[0][0], y1, c4[0][1]), (c4[1][0], y1, c4[1][1]),
                   (c4[2][0], y1, c4[2][1]), (c4[3][0], y1, c4[3][1]),
                   mat, expected_n=(0, 1, 0), uv_scale=1.0)
    if skip_bottom and False:
        pass
    if not skip_bottom:
        world_quad(scene,
                   (c4[0][0], y0, c4[0][1]), (c4[1][0], y0, c4[1][1]),
                   (c4[2][0], y0, c4[2][1]), (c4[3][0], y0, c4[3][1]),
                   mat, expected_n=(0, -1, 0), uv_scale=1.0)
    for i in range(4):
        a = c4[i]
        b = c4[(i + 1) % 4]
        mx = (a[0] + b[0]) * 0.5 - cx
        mz = (a[1] + b[1]) * 0.5 - cz
        world_quad(scene,
                   (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]),
                   mat, expected_n=(mx, 0.0, mz), uv_scale=1.0)


def oriented_rect_corners(cx, cz, ux, uz, L, W):
    nx, nz = -uz, ux
    hl, hw = L * 0.5, W * 0.5
    return [
        (cx - ux * hl - nx * hw, cz - uz * hl - nz * hw),
        (cx + ux * hl - nx * hw, cz + uz * hl - nz * hw),
        (cx + ux * hl + nx * hw, cz + uz * hl + nz * hw),
        (cx - ux * hl + nx * hw, cz - uz * hl + nz * hw),
    ]


def add_oriented_box(scene, cx, cz, ux, uz, L, W, y0, y1, mat, skip_bottom=True, sides_only=False):
    c4 = oriented_rect_corners(cx, cz, ux, uz, L, W)
    box4(scene, c4, y0, y1, mat, skip_bottom=skip_bottom, sides_only=sides_only)


def add_boxwood_cushion(scene, cx, cz, rx, rz, h, mat="KS042_BoxwoodDE", segs=10):
    """Clipped rounded boxwood cushion (broad flat-topped dome, solid textured foliage) on live FSB ground."""
    gy = scene.ground_y(cx, cz)
    r0 = []
    r1 = []
    r2 = []
    for i in range(segs):
        a = 2.0 * math.pi * i / float(segs)
        ca, sa = math.cos(a), math.sin(a)
        r0.append(scene.to_local(cx + ca * rx, gy - 0.06, cz + sa * rz))
        r1.append(scene.to_local(cx + ca * rx * 0.94, gy + h * 0.70, cz + sa * rz * 0.94))
        r2.append(scene.to_local(cx + ca * rx * 0.66, gy + h * 0.96, cz + sa * rz * 0.66))
    top = scene.to_local(cx, gy + h * 1.03, cz)
    i0 = [scene.mesh.add_vert(*p) for p in r0]
    i1 = [scene.mesh.add_vert(*p) for p in r1]
    i2 = [scene.mesh.add_vert(*p) for p in r2]
    it = scene.mesh.add_vert(*top)
    for i in range(segs):
        j = (i + 1) % segs
        u0 = 2.0 * i / float(segs)
        u1 = 2.0 * (i + 1) / float(segs)
        scene.mesh.add_face([i0[i], i0[j], i1[j], i1[i]], mat,
                            uvs=[(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)], smooth=True)
        scene.mesh.add_face([i1[i], i1[j], i2[j], i2[i]], mat,
                            uvs=[(u0, 1.0), (u1, 1.0), (u1, 2.0), (u0, 2.0)], smooth=True)
        scene.mesh.add_face([i2[i], i2[j], it], mat,
                            uvs=[(u0, 2.0), (u1, 2.0), (0.5 * (u0 + u1), 2.5)], smooth=True)
    return True


def make_face_frame(p0, p1, y_base=0.0, y_top=1.0):
    x0, z0 = p0
    dx, dz = p1[0] - x0, p1[1] - z0
    L = math.hypot(dx, dz) or 1e-6
    ux, uz = dx / L, dz / L
    return {
        "p0": (x0, z0), "ux": ux, "uz": uz, "nx": -uz, "nz": ux,
        "L": L, "y_base": y_base, "y_top": y_top,
    }


def face_pt(fr, u, y, d):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv=(0, 0, 1, 1), uv_scale=None):
    """Outward-facing facade quad with UV u0->left (viewer left), u1->right."""
    if u1 < u0:
        u0, u1 = u1, u0
    p0 = face_pt(fr, u0, y0, d)
    p1 = face_pt(fr, u1, y0, d)
    p2 = face_pt(fr, u1, y1, d)
    p3 = face_pt(fr, u0, y1, d)
    world_quad(scene, p0, p1, p2, p3, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv=uv, uv_scale=uv_scale)


def face_horiz_quad(scene, fr, u0, u1, y, d0, d1, mat, uv_scale=1.0):
    """Upward-facing horizontal slab attached to facade frame between lateral d0..d1."""
    p0 = face_pt(fr, u0, y, d0)
    p1 = face_pt(fr, u1, y, d0)
    p2 = face_pt(fr, u1, y, d1)
    p3 = face_pt(fr, u0, y, d1)
    world_quad(scene, p0, p1, p2, p3, mat, expected_n=(0.0, 1.0, 0.0), uv_scale=uv_scale)


def protrusion_clear(scene, fr, u0, u1, d, pad=0.05):
    """True if all outer-edge points of a protruding facade feature stay strictly off GM_ASPHALT."""
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        u = u0 + (u1 - u0) * t
        px, _py, pz = face_pt(fr, u, 0.0, d)
        if scene.fsb.has_asphalt_pad(px, pz, pad=pad):
            return False
    return True


# ------------------------------------------------------------------------------
# Line / polygon / clearance helpers
# ------------------------------------------------------------------------------
def poly_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def ensure_mapkit_ccw(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return list(reversed(pts)) if s > 0.0 else list(pts)


def uniq_poly(poly):
    pts = []
    for p in poly or []:
        x, z = round(float(p[0]), 3), round(float(p[1]), 3)
        if not pts or math.hypot(x - pts[-1][0], z - pts[-1][1]) > 0.06:
            pts.append((x, z))
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) <= 0.06:
        pts.pop()
    return pts


def is_clear_of_asphalt(scene, wx, wz, pad=1.0):
    for ox, oz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad),
                   (pad * 0.7, pad * 0.7), (-pad * 0.7, pad * 0.7),
                   (pad * 0.7, -pad * 0.7), (-pad * 0.7, -pad * 0.7)):
        if scene.is_asphalt(wx + ox, wz + oz):
            return False
    return True


def is_clear_of_buildings(wx, wz, footprints, margin=4.0):
    for cx, cz, r in footprints:
        if math.hypot(wx - cx, wz - cz) < r + margin:
            return False
    return True


def obb_hits_asphalt(scene, pts):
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
        pu = [p[0] * ux + p[1] * uz for p in pts]
        pv = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1 = min(pu), max(pu)
        v0, v1 = min(pv), max(pv)
        lu, lv = u1 - u0, v1 - v0
        area = lu * lv
        if best is None or area < best[0]:
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            cx = uc * ux + vc * vx
            cz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.atan2(uz, ux)
                L2, W2 = lu, lv
            else:
                yaw = math.atan2(vz, vx)
                L2, W2 = lv, lu
            best = (area, cx, cz, L2, W2, yaw)
    if best is None:
        return True
    _, cx, cz, L, W, yaw = best
    ca, sa = math.cos(yaw), math.sin(yaw)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if scene.is_asphalt(wx, wz):
                return True
    return False


def safe_poly_footprint(scene, poly, min_area=20.0, pad=0.62):
    pts = ensure_mapkit_ccw(uniq_poly(poly))
    if len(pts) < 3 or len(pts) > 24 or poly_area(pts) < min_area:
        return None
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    for fac in (1.0, 0.96, 0.92, 0.88, 0.84, 0.80, 0.75, 0.70, 0.64, 0.56):
        test = [(cx + (p[0] - cx) * fac, cz + (p[1] - cz) * fac) for p in pts]
        if poly_area(test) < min_area:
            return None
        ok = True
        for i in range(len(test)):
            a = test[i]
            b = test[(i + 1) % len(test)]
            seg = math.hypot(b[0] - a[0], b[1] - a[1])
            ns = max(1, int(math.ceil(seg / 1.3)))
            for k in range(ns + 1):
                t = k / float(ns)
                if not is_clear_of_asphalt(scene, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, pad=pad):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            tcx = sum(p[0] for p in test) / len(test)
            tcz = sum(p[1] for p in test) / len(test)
            if is_clear_of_asphalt(scene, tcx, tcz, pad=pad) and not obb_hits_asphalt(scene, test):
                return test
    return None


# ------------------------------------------------------------------------------
# Lean, crisp 3D facade emitters
# ------------------------------------------------------------------------------
def emit_window(scene, fr, uc, y0, ww, wh, frame_mat, with_sill=True, with_transom=False, with_mullion=True):
    """Lean 3D framed window (2-4 quads): 3D outer frame surround + dark glass + optional mullion/transom + projecting 3D sill."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    # 3D outer frame quad (proud 0.018m)
    face_quad(scene, fr, u0 - 0.085, u1 + 0.085, y0 - 0.075, y0 + wh + 0.075, 0.018, frame_mat)
    # Dark glass pane (proud 0.034m)
    face_quad(scene, fr, u0, u1, y0, y0 + wh, 0.034, "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.94))
    if with_mullion:
        # Vertical mullion bar (proud 0.044m)
        face_quad(scene, fr, uc - 0.026, uc + 0.026, y0, y0 + wh, 0.044, frame_mat)
    if with_transom:
        yt = y0 + wh * 0.66
        face_quad(scene, fr, u0, u1, yt - 0.024, yt + 0.024, 0.044, frame_mat)
    if with_sill and protrusion_clear(scene, fr, u0 - 0.11, u1 + 0.11, 0.115, pad=0.04):
        # Projecting 3D sill slab (upward face at bottom of frame)
        face_horiz_quad(scene, fr, u0 - 0.11, u1 + 0.11, y0 - 0.075, 0.018, 0.115, frame_mat, uv_scale=1.0)


def emit_ribbon(scene, fr, u0, u1, y0, hh, frame_mat, mullions=2, with_sill=True):
    face_quad(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.07, y0 + hh + 0.07, 0.018, frame_mat)
    face_quad(scene, fr, u0, u1, y0, y0 + hh, 0.034, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    for k in range(mullions):
        um = u0 + (u1 - u0) * (k + 1) / float(mullions + 1)
        face_quad(scene, fr, um - 0.030, um + 0.030, y0, y0 + hh, 0.046, frame_mat)
    if with_sill and protrusion_clear(scene, fr, u0 - 0.10, u1 + 0.10, 0.115, pad=0.04):
        face_horiz_quad(scene, fr, u0 - 0.10, u1 + 0.10, y0 - 0.07, 0.018, 0.11, frame_mat, uv_scale=1.0)


def emit_door(scene, fr, uc, y_base, width=1.02, height=2.12, door_mat="KS042_DoorGreen",
              frame_mat="DarkMetalFrameDE", with_canopy=True, with_glazing=True):
    """Crisp 3D entry door: frame surround + leaf + upper glazing slot + optional projecting canopy."""
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    face_quad(scene, fr, u0 - 0.09, u1 + 0.09, y_base + 0.02, y_base + height + 0.10, 0.018, frame_mat)
    face_quad(scene, fr, u0, u1, y_base + 0.03, y_base + height, 0.034, door_mat)
    if with_glazing and width >= 0.85:
        face_quad(scene, fr, uc - 0.20, uc + 0.20, y_base + height * 0.58, y_base + height - 0.20, 0.044,
                  "THA7WindowAtlasDE", uv=(0.08, 0.08, 0.42, 0.92))
    if with_canopy and protrusion_clear(scene, fr, u0 - 0.24, u1 + 0.24, 0.74, pad=0.06):
        face_horiz_quad(scene, fr, u0 - 0.24, u1 + 0.24, y_base + height + 0.16, 0.0, 0.70, frame_mat, uv_scale=1.0)
        face_quad(scene, fr, u0 - 0.24, u1 + 0.24, y_base + height + 0.07, y_base + height + 0.16, 0.70, frame_mat)


def emit_balcony(scene, fr, uc, y_floor, width=1.90, depth=1.0, slab_mat="KS042_BalconyConc",
                 rail_mat="KS042_MetalDark"):
    """Lean 5-quad 3D balcony: slab top + front fascia + solid parapet + 2 side parapets."""
    u0, u1 = uc - width * 0.5, uc + width * 0.5
    if not protrusion_clear(scene, fr, u0 - 0.04, u1 + 0.04, depth + 0.06, pad=0.06):
        return False
    yt = y_floor + 0.10
    face_horiz_quad(scene, fr, u0, u1, yt, 0.0, depth, slab_mat, uv_scale=1.0)
    face_quad(scene, fr, u0, u1, yt - 0.14, yt, depth, slab_mat)
    # Solid lower parapet + top rail strip
    face_quad(scene, fr, u0, u1, yt, yt + 0.60, depth - 0.02, slab_mat)
    face_quad(scene, fr, u0, u1, yt + 0.96, yt + 1.03, depth - 0.02, rail_mat)
    for su, sgn in ((u0, 1.0), (u1, -1.0)):
        p_a = face_pt(fr, su, yt, 0.05)
        p_b = face_pt(fr, su, yt, depth - 0.02)
        p_c = face_pt(fr, su, yt + 0.60, depth - 0.02)
        p_d = face_pt(fr, su, yt + 0.60, 0.05)
        world_quad(scene, p_a, p_b, p_c, p_d, slab_mat, expected_n=(fr["ux"] * sgn, 0.0, fr["uz"] * sgn), uv_scale=1.0)
    return True


def emit_fascia_sign(scene, fr, uc, yc, width, height, sign_mat, back_mat="DarkMetalFrameDE", depth=0.15):
    """Backed fascia sign box proud of facade with left-to-right sign text UV."""
    w = max(1.5, min(width, max(1.8, fr["L"] - 0.8)))
    uc = max(w * 0.5 + 0.30, min(fr["L"] - w * 0.5 - 0.30, uc))
    if not protrusion_clear(scene, fr, uc - w * 0.5 - 0.14, uc + w * 0.5 + 0.14, depth + 0.05, pad=0.04):
        depth = 0.03
        if not protrusion_clear(scene, fr, uc - w * 0.5 - 0.14, uc + w * 0.5 + 0.14, depth + 0.04, pad=0.04):
            return False
    # Backing panel
    face_quad(scene, fr, uc - w * 0.5 - 0.14, uc + w * 0.5 + 0.14,
              yc - height * 0.5 - 0.10, yc + height * 0.5 + 0.10, depth, back_mat)
    # Textured front face
    face_quad(scene, fr, uc - w * 0.5, uc + w * 0.5,
              yc - height * 0.5, yc + height * 0.5, depth + 0.03, sign_mat, uv=(0.0, 0.0, 1.0, 1.0))
    return True


def emit_awning(scene, fr, uc, y_top, width, drop=0.38, proj=1.10, mat="KS042_AwningRed"):
    """Sloped fabric awning: sloping top canopy + front valance (single-sided double quad = 2 faces)."""
    L = fr["L"]
    w = max(2.1, min(width, max(2.3, L - 1.1)))
    uc = max(w * 0.5 + 0.42, min(L - w * 0.5 - 0.42, uc))
    u0, u1 = uc - w * 0.5, uc + w * 0.5
    if not protrusion_clear(scene, fr, u0 - 0.04, u1 + 0.04, proj + 0.05, pad=0.05):
        proj = 0.30
        if not protrusion_clear(scene, fr, u0 - 0.04, u1 + 0.04, proj + 0.04, pad=0.04):
            return False
    y_out = y_top - drop
    t0 = face_pt(fr, u0, y_top, 0.03)
    t1 = face_pt(fr, u1, y_top, 0.03)
    f0 = face_pt(fr, u0, y_out, proj)
    f1 = face_pt(fr, u1, y_out, proj)
    up_n = (fr["nx"] * 0.35, 0.9, fr["nz"] * 0.35)
    striped = str(mat).startswith("ShopSign_")
    if striped:
        world_quad(scene, t0, t1, f1, f0, mat, expected_n=up_n, uv=(0.0, 0.0, 1.0, 1.0))
        v0 = face_pt(fr, u0, y_out - 0.23, proj)
        v1 = face_pt(fr, u1, y_out - 0.23, proj)
        world_quad(scene, f0, f1, v1, v0, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv=(0.0, 0.0, 1.0, 0.35))
    else:
        world_quad(scene, t0, t1, f1, f0, mat, expected_n=up_n, uv_scale=1.0)
        v0 = face_pt(fr, u0, y_out - 0.23, proj)
        v1 = face_pt(fr, u1, y_out - 0.23, proj)
        world_quad(scene, f0, f1, v1, v0, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
    return True


def emit_shop_band(scene, fr, bh, y_band_top, frame_mat="DarkMetalFrameDE"):
    """Glazed ground-floor shopfront band with dark metal frame rails + mullions."""
    L = fr["L"]
    if L < 4.2:
        return
    u0, u1 = 0.50, L - 0.50
    yb = bh.plinth_top_y + 0.14
    yt = max(yb + 1.6, min(y_band_top, bh.eave_y - 0.62))
    face_quad(scene, fr, u0, u1, yb, yt, 0.034, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    face_quad(scene, fr, u0 - 0.04, u1 + 0.04, yt, yt + 0.15, 0.050, frame_mat)
    face_quad(scene, fr, u0 - 0.04, u1 + 0.04, yb - 0.12, yb + 0.02, 0.050, frame_mat)
    nm = max(2, min(5, int(round((u1 - u0) / 2.6))))
    for k in range(1, nm):
        um = u0 + (u1 - u0) * k / float(nm)
        face_quad(scene, fr, um - 0.045, um + 0.045, yb, yt, 0.052, frame_mat)
    face_quad(scene, fr, u0 - 0.04, u1 + 0.04, yt + 0.15, yt + 0.27, 0.056, frame_mat)


def emit_fachwerk(scene, fr, bh, floor_h, floors, is_hero=False, brick_infill=False, door_u=None):
    """Hessian dark oak half-timbering: heavy sill, floor-girt, eave plate, dense vertical posts,
    alternating diagonal braces (Streben) in every bay, optional warm red-brick ground-floor infill panels."""
    L = fr["L"]
    yb = bh.plinth_top_y
    mat = "KS042_TimberDark"
    bar_hw = 0.118 if is_hero else 0.090
    y_eave = bh.eave_y
    # Sill beam (Schwelle) + heavy eave plate (Raehm) + intermediate girt (Brust-/Stockriegel)
    face_quad(scene, fr, 0.03, L - 0.03, yb - 0.02, yb + 0.24, 0.064, mat)
    face_quad(scene, fr, 0.03, L - 0.03, y_eave - 0.26, y_eave - 0.02, 0.064, mat)
    if floors == 1 and floor_h > 3.6:
        ygirts = [yb + min(1.50, floor_h * 0.34)]
    else:
        ygirts = [yb + fl * floor_h for fl in range(1, floors)] if floors >= 2 else [yb + min(1.50, floor_h * 0.36)]
    for yg in ygirts:
        face_quad(scene, fr, 0.03, L - 0.03, yg - 0.12, yg + 0.10, 0.064, mat)
    npost = max(3, min(9, int(round(L / 2.35)))) if is_hero else max(2, min(5, int(round(L / 3.6))))
    bay_w = (L - 0.16) / float(npost)
    for k in range(npost + 1):
        up = 0.08 if k == 0 else (L - 0.08 if k == npost else 0.08 + (L - 0.16) * k / float(npost))
        face_quad(scene, fr, up - bar_hw, up + bar_hw, yb + 0.20, y_eave - 0.04, 0.066, mat)
    # Warm red-brick infill panels between posts on the lower facade band (under window sills)
    if brick_infill:
        wh_est = min(1.46, floor_h * 0.56)
        y0_win = yb + (floor_h - wh_est) * 0.50
        y_br_top = min((ygirts[0] - 0.10) if ygirts else (yb + 1.75), y0_win - 0.10)
        if floors >= 2:
            y_br_top = yb + min(1.02, 0.40 * floor_h, y0_win - 0.10)
        if y_br_top > yb + 0.55:
            for k in range(npost):
                u_l = 0.08 + max(0.0, k - 0.5 if False else k) * 0.0 + (L - 0.16) * k / float(npost) + bar_hw * 0.72
                u_r = 0.08 + (L - 0.16) * (k + 1) / float(npost) - bar_hw * 0.72
                if door_u is not None and (u_r > door_u - 0.78 and u_l < door_u + 0.78):
                    # Split brick panel around the wooden entry door
                    if u_l < door_u - 0.78 - 0.15:
                        face_quad(scene, fr, u_l, min(u_r, door_u - 0.78), yb + 0.22, y_br_top, 0.042, "KS042_BrickWarmDE")
                    if u_r > door_u + 0.78 + 0.15:
                        face_quad(scene, fr, max(u_l, door_u + 0.78), u_r, yb + 0.22, y_br_top, 0.042, "KS042_BrickWarmDE")
                elif u_r - u_l > 0.25:
                    face_quad(scene, fr, u_l, u_r, yb + 0.22, y_br_top, 0.042, "KS042_BrickWarmDE")
    y_bot = yb + 0.23
    y_top = y_eave - 0.27
    for yg in ygirts:
        y_top = min(y_top, yg - 0.12)
    n_lvl = len(ygirts) + 1
    for k in range(npost):
        if (not is_hero) and (0 < k < npost - 1):
            continue
        u_l = 0.08 + (L - 0.16) * k / float(npost) + bar_hw * 0.55
        u_r = 0.08 + (L - 0.16) * (k + 1) / float(npost) - bar_hw * 0.55
        bw_k = max(0.4, u_r - u_l)
        # Lower bay diagonal brace (Fussstrebe)
        du = min(1.05 if is_hero else 0.72, bw_k * 0.52)
        y_mid0 = (ygirts[0] - 0.10) if ygirts else (y_bot + min(1.25, (y_top - y_bot) * 0.55))
        y_mid0 = min(y_mid0, y_bot + 1.55)
        thick = 0.165 if is_hero else 0.14
        if k % 2 == 0:
            p0 = face_pt(fr, u_l, y_bot, 0.066)
            p1 = face_pt(fr, u_l + thick, y_bot, 0.066)
            p2 = face_pt(fr, min(u_r, u_l + du + thick), y_mid0 - 0.04, 0.066)
            p3 = face_pt(fr, min(u_r, u_l + du), y_mid0 - 0.04, 0.066)
        else:
            p0 = face_pt(fr, u_r, y_bot, 0.066)
            p1 = face_pt(fr, u_r - thick, y_bot, 0.066)
            p2 = face_pt(fr, max(u_l, u_r - du - thick), y_mid0 - 0.04, 0.066)
            p3 = face_pt(fr, max(u_l, u_r - du), y_mid0 - 0.04, 0.066)
        world_quad(scene, p0, p1, p2, p3, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
        # Upper bay diagonals at each storey band (hero everywhere; secondary corners only)
        for li, yg in enumerate(ygirts):
            y_u0 = yg + 0.10
            y_u1 = (ygirts[li + 1] - 0.12) if (li + 1 < len(ygirts)) else y_top
            if y_u1 - y_u0 < 0.55:
                continue
            if not is_hero:
                continue
            du2 = min(0.92, (y_u1 - y_u0) * 0.82)
            if k % 2 == 0:
                q0 = face_pt(fr, u_r, y_u0, 0.066)
                q1 = face_pt(fr, u_r - thick, y_u0, 0.066)
                q2 = face_pt(fr, max(u_l, u_r - du2 - thick), y_u1, 0.066)
                q3 = face_pt(fr, max(u_l, u_r - du2), y_u1, 0.066)
            else:
                q0 = face_pt(fr, u_l, y_u0, 0.066)
                q1 = face_pt(fr, u_l + thick, y_u0, 0.066)
                q2 = face_pt(fr, min(u_r, u_l + du2 + thick), y_u1, 0.066)
                q3 = face_pt(fr, min(u_r, u_l + du2), y_u1, 0.066)
            world_quad(scene, q0, q1, q2, q3, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)


def emit_gable_fachwerk(scene, bh):
    """Hessian gable-end half-timbering: tie beam, vertical king post, collar beam and diagonal struts."""
    info = gable_ridge_info(bh)
    if info is None:
        return
    r0, r1, y_r, (rux, ruz) = info
    if bh.roof != "gable":
        return
    mat = "KS042_TimberDark"
    y_e = bh.eave_y
    rh = max(1.2, bh.roof_h)
    for fk, fr in bh.faces.items():
        if not isinstance(fk, str) or not fk.isdigit():
            continue
        # Gable faces run perpendicular to the ridge direction
        if abs(fr["ux"] * rux + fr["uz"] * ruz) > 0.5:
            continue
        L = fr["L"]
        if L < 4.0:
            continue
        uc = L * 0.5
        # Gable tie beam (base of triangle)
        face_quad(scene, fr, 0.03, L - 0.03, y_e - 0.02, y_e + 0.20, 0.060, mat)
        # King post
        face_quad(scene, fr, uc - 0.105, uc + 0.105, y_e + 0.16, y_r - 0.12, 0.060, mat)
        # Collar beam at mid-gable
        y_col = y_e + rh * 0.48
        half_col = min(L * 0.42, max(0.55, L * 0.5 * (1.0 - 0.48) - 0.12))
        face_quad(scene, fr, uc - half_col, uc + half_col, y_col - 0.095, y_col + 0.095, 0.060, mat)
        # Diagonal struts from eave corners up to collar/king post
        thick = 0.17
        for sgn in (-1.0, 1.0):
            u_corner = 0.18 if sgn < 0 else L - 0.18
            u_corner2 = u_corner - sgn * thick
            u_top = uc + sgn * 0.08
            u_top2 = uc + sgn * (0.08 + thick)
            p0 = face_pt(fr, min(u_corner, u_corner2), y_e + 0.18, 0.062)
            p1 = face_pt(fr, max(u_corner, u_corner2), y_e + 0.18, 0.062)
            p2 = face_pt(fr, max(u_top, u_top2), y_col - 0.05, 0.062)
            p3 = face_pt(fr, min(u_top, u_top2), y_col - 0.05, 0.062)
            world_quad(scene, p0, p1, p2, p3, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
        # Short vertical collar-to-rafter studs
        y_col_top = y_col + 0.095
        y_r_top = y_e + rh * 0.80
        if y_r_top - y_col_top > 0.45:
            for su in (uc - half_col * 0.52, uc + half_col * 0.52):
                if abs(su - uc) > 0.25:
                    face_quad(scene, fr, su - 0.085, su + 0.085, y_col_top, y_r_top - 0.06, 0.058, mat)


def gable_ridge_info(bh):
    if bh.n_edges != 4 or bh.roof not in ("gable", "hip"):
        return None
    fp = bh.footprint
    f0 = bh.faces["0"]
    f1 = bh.faces["1"]
    y_r = bh.eave_y + bh.roof_h
    if f0["L"] >= f1["L"]:
        ux, uz = f0["ux"], f0["uz"]
        m3 = (0.5 * (fp[3, 0] + fp[0, 0]), 0.5 * (fp[3, 1] + fp[0, 1]))
        m1 = (0.5 * (fp[1, 0] + fp[2, 0]), 0.5 * (fp[1, 1] + fp[2, 1]))
        r0 = (m3[0] - ux * 0.05, m3[1] - uz * 0.05)
        r1 = (m1[0] + ux * 0.05, m1[1] + uz * 0.05)
    else:
        ux, uz = f1["ux"], f1["uz"]
        m0 = (0.5 * (fp[0, 0] + fp[1, 0]), 0.5 * (fp[0, 1] + fp[1, 1]))
        m2 = (0.5 * (fp[2, 0] + fp[3, 0]), 0.5 * (fp[2, 1] + fp[3, 1]))
        r0 = (m0[0] - ux * 0.05, m0[1] - uz * 0.05)
        r1 = (m2[0] + ux * 0.05, m2[1] + uz * 0.05)
    return r0, r1, y_r, (ux, uz)


def emit_roof_details(scene, bh, bld, idx, roof_mat):
    """Chimney (50% pitched), lean ridge cap, gable dormers (Dachgauben), dark-blue tilted solar PV
    arrays on south-facing slopes, flat-roof HVAC on large buildings."""
    info = gable_ridge_info(bh)
    btype = (bld.get("building_type") or "").lower()
    area = float(bld.get("area_m2") or 0.0)
    if info is not None:
        r0, r1, y_r, (ux, uz) = info
        dx, dz = r1[0] - r0[0], r1[1] - r0[1]
        rl = math.hypot(dx, dz)
        if rl > 2.5:
            mx, mz = 0.5 * (r0[0] + r1[0]), 0.5 * (r0[1] + r1[1])
            # Lean ridge cap: 2 short steep side slopes + 1 flat top strip (3 faces)
            nx_r, nz_r = -uz, ux
            hw_r, top_r = 0.13, 0.045
            pL0 = (mx - ux * (rl * 0.5 + 0.15) - nx_r * hw_r, y_r - 0.04, mz - uz * (rl * 0.5 + 0.15) - nz_r * hw_r)
            pL1 = (mx + ux * (rl * 0.5 + 0.15) - nx_r * hw_r, y_r - 0.04, mz + uz * (rl * 0.5 + 0.15) - nz_r * hw_r)
            pT0 = (mx - ux * (rl * 0.5 + 0.15) - nx_r * top_r, y_r + 0.11, mz - uz * (rl * 0.5 + 0.15) - nz_r * top_r)
            pT1 = (mx + ux * (rl * 0.5 + 0.15) - nx_r * top_r, y_r + 0.11, mz + uz * (rl * 0.5 + 0.15) - nz_r * top_r)
            pR0 = (mx - ux * (rl * 0.5 + 0.15) + nx_r * hw_r, y_r - 0.04, mz - uz * (rl * 0.5 + 0.15) + nz_r * hw_r)
            pR1 = (mx + ux * (rl * 0.5 + 0.15) + nx_r * hw_r, y_r - 0.04, mz + uz * (rl * 0.5 + 0.15) + nz_r * hw_r)
            pU0 = (mx - ux * (rl * 0.5 + 0.15) + nx_r * top_r, y_r + 0.11, mz - uz * (rl * 0.5 + 0.15) + nz_r * top_r)
            pU1 = (mx + ux * (rl * 0.5 + 0.15) + nx_r * top_r, y_r + 0.11, mz + uz * (rl * 0.5 + 0.15) + nz_r * top_r)
            world_quad(scene, pL0, pL1, pT1, pT0, "plinth_dark_de", expected_n=(-nx_r, 0.7, -nz_r), uv_scale=1.0)
            world_quad(scene, pR0, pR1, pU1, pU0, "plinth_dark_de", expected_n=(nx_r, 0.7, nz_r), uv_scale=1.0)
            world_quad(scene, pT0, pT1, pU1, pU0, "plinth_dark_de", expected_n=(0.0, 1.0, 0.0), uv_scale=1.0)
            cx_r = float(bh.footprint[:, 0].mean())
            cz_r = float(bh.footprint[:, 1].mean())
            hist_village = (cx_r < 7909.59 and -4420.0 <= cz_r <= -4060.0)
            b_small = btype in ("garage", "garages", "shed", "hut", "carport", "greenhouse")
            _hero_fw_gable = {"way/254386558", "way/254386472", "way/254386453", "way/251378265",
                              "way/254386462", "way/254386474", "way/254386546", "way/251378263",
                              "way/251378255", "way/251378234"}
            is_village_gable = hist_village and (not b_small) and bh.roof == "gable" and str(bld.get("id") or "") in _hero_fw_gable
            if (bh.roof_h >= 1.45 and ((idx % 2 == 0) or is_village_gable)) and not b_small:
                t = 0.32 if (idx % 4 == 0) else 0.68
                chx = r0[0] + dx * t
                chz = r0[1] + dz * t
                if is_clear_of_asphalt(scene, chx, chz, pad=0.55):
                    hw = 0.31 if is_village_gable else 0.28
                    c4 = oriented_rect_corners(chx, chz, ux, uz, hw * 2.0, hw * 2.0)
                    cmat = "KS042_BrickWarmDE" if is_village_gable else ("brick_red_de" if (idx % 3 == 0) else ("plaster_grey_de" if idx % 3 == 1 else "brick_sand_de"))
                    box4(scene, c4, y_r - 1.1, y_r + 0.95, cmat, skip_bottom=True)
                    if is_village_gable:
                        # Cycle 7: stepped brick shoulder + overhanging dark cap + 3 round terracotta pots
                        c4_sh = oriented_rect_corners(chx, chz, ux, uz, hw * 2.0 + 0.07, hw * 2.0 + 0.07)
                        box4(scene, c4_sh, y_r + 0.62, y_r + 0.86, "brick_red_de", skip_bottom=True)
                        c4_cap = oriented_rect_corners(chx, chz, ux, uz, hw * 2.0 + 0.18, hw * 2.0 + 0.18)
                        box4(scene, c4_cap, y_r + 0.95, y_r + 1.07, "plinth_dark_de", skip_bottom=True)
                        for off_p in (-0.17, 0.0, 0.17):
                            px_p = chx + ux * off_p
                            pz_p = chz + uz * off_p
                            _lp = scene.to_local(px_p, y_r, pz_p)
                            # Cycle 8: pale mortar collar under cap + wider terracotta pots (+15%) for sky silhouette
                            scene.mesh.add_cylinder_world(_lp[0], _lp[1], _lp[2] + 0.88, _lp[2] + 0.955, 0.105, "KS042_MortarCreamDE", segs=4, cap_top=False)
                            scene.mesh.add_cylinder_world(_lp[0], _lp[1], _lp[2] + 1.07, _lp[2] + 1.24, 0.098, "KS042_TerracottaPotDE", segs=5, cap_top=False)
                            scene.mesh.add_cylinder_world(_lp[0], _lp[1], _lp[2] + 1.24, _lp[2] + 1.46, 0.078, "KS042_TerracottaPotDE", segs=5, cap_top=True)

            _hero_eave_ids = {"way/254386558", "way/254386472", "way/254386453", "way/251378265"}
            is_village_eave = hist_village and (not b_small) and bh.roof == "gable" and str(bld.get("id") or "") in _hero_eave_ids
            # Cycle 6: crisp deep Hessian eave overhangs + bargeboards on village Fachwerk farmsteads
            if is_village_eave:
                e_ov = 0.42
                y_eo = bh.eave_y - 0.10
                # Eave side soffit/fascia boards along the two long eaves + gable bargeboards
                long_faces = [bh.faces["0"], bh.faces["2"]] if bh.faces["0"]["L"] >= bh.faces["1"]["L"] else [bh.faces["1"], bh.faces["3"]]
                gable_faces = [bh.faces["1"], bh.faces["3"]] if bh.faces["0"]["L"] >= bh.faces["1"]["L"] else [bh.faces["0"], bh.faces["2"]]
                for efr in long_faces:
                    Lf = efr["L"]
                    # Dark oak soffit underside board + outer fascia lip projecting 0.42 m
                    p_in0 = face_pt(efr, -0.14, y_eo, 0.0)
                    p_in1 = face_pt(efr, Lf + 0.14, y_eo, 0.0)
                    p_out0 = face_pt(efr, -0.14, y_eo, e_ov)
                    p_out1 = face_pt(efr, Lf + 0.14, y_eo, e_ov)
                    world_quad(scene, p_in0, p_in1, p_out1, p_out0, "KS042_TimberDark",
                               expected_n=(0.0, -1.0, 0.0), uv_scale=1.0)
                    face_quad(scene, efr, -0.14, Lf + 0.14, y_eo - 0.14, y_eo + 0.015, e_ov, "KS042_TimberDark")
                    # Exposed rafter tails every ~1.9 m under the deep eave
                    n_raf = max(2, int(round(Lf / 1.9)))
                    for rk in range(n_raf + 1):
                        ru = Lf * rk / float(n_raf)
                        rp0 = face_pt(efr, ru - 0.048, y_eo - 0.115, 0.04)
                        rp1 = face_pt(efr, ru + 0.048, y_eo - 0.115, 0.04)
                        rp2 = face_pt(efr, ru + 0.048, y_eo - 0.005, e_ov - 0.02)
                        rp3 = face_pt(efr, ru - 0.048, y_eo - 0.005, e_ov - 0.02)
                        world_quad(scene, rp0, rp1, rp2, rp3, "KS042_TimberDark",
                                   expected_n=(0.0, -1.0, 0.0), uv_scale=1.0)
                # Gable bargeboards following both roof slopes
                for gfr in gable_faces:
                    Lg = gfr["L"]
                    uc_g = Lg * 0.5
                    for sgn_b in (-1.0, 1.0):
                        u_cor = 0.0 if sgn_b < 0 else Lg
                        y_eave_b = bh.eave_y - 0.09
                        # Sloping dark-oak fascia strip from eave corner to ridge apex, projecting 0.36 m with gable verge
                        p_a = face_pt(gfr, u_cor, y_eave_b, e_ov - 0.06)
                        p_b = face_pt(gfr, uc_g, y_r + 0.03, e_ov - 0.06)
                        p_a2 = face_pt(gfr, u_cor, y_eave_b - 0.22, e_ov - 0.06)
                        p_b2 = face_pt(gfr, uc_g, y_r - 0.19, e_ov - 0.06)
                        if sgn_b < 0:
                            world_quad(scene, p_a, p_a2, p_b2, p_b, "KS042_TimberDark",
                                       expected_n=(gfr["nx"], 0.0, gfr["nz"]), uv_scale=1.0)
                        else:
                            world_quad(scene, p_a, p_b, p_b2, p_a2, "KS042_TimberDark",
                                       expected_n=(gfr["nx"], 0.0, gfr["nz"]), uv_scale=1.0)

            # Gable dormers (Dachgauben) on selected pitched roofs
            if bh.roof == "gable" and bh.roof_h >= 1.85 and rl >= 6.5 and btype not in (
                    "garage", "garages", "shed", "hut", "carport", "greenhouse") and (idx % 3 == 0):
                _emit_dormers(scene, bh, r0, r1, y_r, rl, (ux, uz), idx, roof_mat=roof_mat)
            # Tilted dark-blue solar PV arrays on street/south-facing roof slopes
            # (skip historic Waldau Dorf village core to preserve clean terracotta clay roofs)
            if bh.roof == "gable" and bh.roof_h >= 1.55 and rl >= 6.0 and (not hist_village) and btype not in (
                    "garage", "garages", "shed", "hut", "carport", "greenhouse") and (idx % 5 in (1, 3)):
                _emit_pv_array(scene, bh, r0, r1, y_r, rl, (ux, uz), idx)
    elif bh.roof == "flat":
        if area >= 300 and btype not in ("garage", "garages", "carport", "shed", "hut"):
            f0 = bh.faces["0"]
            fp = bh.footprint
            cx = float(fp[:, 0].mean())
            cz = float(fp[:, 1].mean())
            ux, uz = f0["ux"], f0["uz"]
            off = min(4.0, math.sqrt(area) * 0.16)
            yd = bh.eave_y + 0.16
            for k, (su, sv) in enumerate(((off * 0.55, off * 0.20), (-off * 0.45, -off * 0.30))):
                if k == 1 and area < 850:
                    break
                hx = cx + ux * su - uz * sv
                hz = cz + uz * su + ux * sv
                if not is_clear_of_asphalt(scene, hx, hz, pad=1.2):
                    continue
                c4 = oriented_rect_corners(hx, hz, ux, uz, 2.0, 1.35)
                box4(scene, c4, yd, yd + 0.90, "GalvSteelDE", skip_bottom=True)


def _roof_slope_plane(bh, r0, r1, y_r, udir):
    ux, uz = udir
    """Return (d_ridge, d_eave, y_e) for the roof slopes perpendicular to ridge direction (ux, uz)."""
    fp = bh.footprint
    f0 = bh.faces["0"]
    f1 = bh.faces["1"]
    short_span = min(f0["L"], f1["L"])
    hw = short_span * 0.5
    d_ridge = -hw
    d_eave = 0.32
    y_e = bh.eave_y - 0.08
    return d_ridge, d_eave, y_e


_STREET_SEGS = []


def _street_bias_dir(bh):
    """Unit vector from building centroid toward nearest street segment midpoint (or +z south if unknown)."""
    if not _STREET_SEGS:
        return (0.0, 1.0)
    fp = bh.footprint
    cx = float(fp[:, 0].mean())
    cz = float(fp[:, 1].mean())
    best_d2 = 1e12
    bx, bz = 0.0, 0.0
    for ax, az, ex, ez in _STREET_SEGS:
        # bbox reject
        if cx < min(ax, ex) - 28.0 or cx > max(ax, ex) + 28.0 or cz < min(az, ez) - 28.0 or cz > max(az, ez) + 28.0:
            continue
        mx, mz = 0.5 * (ax + ex), 0.5 * (az + ez)
        d2 = (mx - cx) ** 2 + (mz - cz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            bx, bz = mx - cx, mz - cz
    L = math.hypot(bx, bz)
    if L < 1e-4:
        return (0.0, 1.0)
    return (bx / L, bz / L)


def _emit_dormers(scene, bh, r0, r1, y_r, rl, udir, idx, roof_mat="roof_slate_de"):
    ux, uz = udir
    """Compact gable-roof dormers (Dachgauben) with crisp triangular pitched mini-roofs
    (2 sloped roof quads + pediment + cheeks), biased toward street-facing slopes."""
    f0, f2 = bh.faces["0"], bh.faces["2"]
    f1, f3 = bh.faces["1"], bh.faces["3"]
    if f0["L"] >= f1["L"]:
        eave_faces = (f0, f2)
    else:
        eave_faces = (f1, f3)
    sdir = _street_bias_dir(bh)
    # Order eave faces so street-facing slope comes first
    eave_faces = tuple(sorted(eave_faces, key=lambda f: -(f["nx"] * sdir[0] + f["nz"] * sdir[1])))
    d_ridge, d_eave, y_e = _roof_slope_plane(bh, r0, r1, y_r, (ux, uz))
    span_d = max(d_eave - d_ridge, 0.5)
    n_d = 1 if rl < 9.5 else 2
    ts = [0.5] if n_d == 1 else [0.30, 0.70]
    for fi, fr in enumerate(eave_faces):
        Lf = fr["L"]
        if Lf < 6.2:
            continue
        # Bias dormers strongly to front/street-facing slope
        if fi == 1 and idx % 4 != 0:
            continue
        for t in ts:
            uc = Lf * t
            # front face closer to eave (larger d), back buried toward ridge (smaller d)
            d_front = d_ridge + 0.54 * span_d
            d_back = d_ridge + 0.22 * span_d
            y_roof_front = y_r + ((d_front - d_ridge) / span_d) * (y_e - y_r)
            base_y = y_roof_front - 0.12
            top_y = base_y + 1.04
            if top_y > y_r - 0.06:
                top_y = y_r - 0.06
            if top_y - base_y < 0.42:
                continue
            half_w = 0.68
            p_a0 = face_pt(fr, uc - half_w, base_y, d_front)
            p_b0 = face_pt(fr, uc + half_w, base_y, d_front)
            p_a1 = face_pt(fr, uc - half_w, top_y, d_front)
            p_b1 = face_pt(fr, uc + half_w, top_y, d_front)
            wood_mat = "KS042_WhiteTrim" if idx % 2 == 0 else "KS042_GardenTimberDE"
            world_quad(scene, p_a0, p_b0, p_b1, p_a1, wood_mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
            # Framed window on dormer front
            ww = 0.46
            wh = min(0.56, max(0.32, (top_y - base_y) - 0.28))
            wy0 = base_y + 0.17
            wy1 = wy0 + wh
            for (u0, u1, y0, y1, mat, dd, uv) in (
                    (uc - ww - 0.06, uc + ww + 0.06, wy0 - 0.06, wy1 + 0.06, "DarkMetalFrameDE", d_front + 0.028, (0, 0, 1, 1)),
                    (uc - ww, uc + ww, wy0, wy1, "THA7WindowAtlasDE", d_front + 0.045, (0.06, 0.04, 0.44, 0.94))):
                q0 = face_pt(fr, u0, y0, dd)
                q1 = face_pt(fr, u1, y0, dd)
                q2 = face_pt(fr, u1, y1, dd)
                q3 = face_pt(fr, u0, y1, dd)
                world_quad(scene, q0, q1, q2, q3, mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv=uv)
            # Gable cheeks rising from top_y to the triangular mini-roof ridge at d_mid
            d_mid = 0.5 * (d_front + d_back)
            apex_y = top_y + 0.38
            # Clamp apex if above main ridge
            if apex_y > y_r + 0.35:
                apex_y = y_r + 0.35
            gable_h = max(0.20, apex_y - top_y)
            for sgn, uu in ((-1.0, uc - half_w), (1.0, uc + half_w)):
                a0 = face_pt(fr, uu, base_y - 0.16, d_front)
                a1 = face_pt(fr, uu, y_r - 0.42, d_back)
                a2 = face_pt(fr, uu, top_y, d_back)
                a3 = face_pt(fr, uu, top_y, d_front)
                en = (fr["ux"] * sgn, 0.0, fr["uz"] * sgn)
                world_quad(scene, a0, a1, a2, a3, wood_mat, expected_n=en, uv_scale=1.0)
            # Front pediment triangle (degenerate quad) from top_y to apex_y
            ped_l = face_pt(fr, uc - half_w, top_y, d_front)
            ped_r = face_pt(fr, uc + half_w, top_y, d_front)
            ped_a = face_pt(fr, uc, apex_y, d_front)
            world_quad(scene, ped_l, ped_r, ped_a, ped_a, wood_mat, expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
            # Crisp triangular pitched mini-roof: 2 sloped roof quads meeting along ridge
            ov_u = 0.12
            ov_d = 0.14
            eave_l = face_pt(fr, uc - half_w - ov_u, top_y - 0.03, d_front + ov_d)
            eave_r = face_pt(fr, uc + half_w + ov_u, top_y - 0.03, d_front + ov_d)
            ridge_f = face_pt(fr, uc, apex_y + 0.03, d_front + ov_d)
            ridge_b = face_pt(fr, uc, apex_y + 0.03, d_back - 0.04)
            eave_bl = face_pt(fr, uc - half_w - ov_u * 0.7, top_y - 0.03, d_back - 0.04)
            eave_br = face_pt(fr, uc + half_w + ov_u * 0.7, top_y - 0.03, d_back - 0.04)
            # Left roof slope (from left eave to ridge) & right roof slope
            world_quad(scene, eave_l, ridge_f, ridge_b, eave_bl, roof_mat,
                       expected_n=(fr["nx"] * 0.66 - fr["ux"] * 0.45, 0.62, fr["nz"] * 0.66 - fr["uz"] * 0.45), uv_scale=1.0)
            world_quad(scene, eave_r, ridge_f, ridge_b, eave_br, roof_mat,
                       expected_n=(fr["nx"] * 0.66 + fr["ux"] * 0.45, 0.62, fr["nz"] * 0.66 + fr["uz"] * 0.45), uv_scale=1.0)


def _emit_pv_array(scene, bh, r0, r1, y_r, rl, udir, idx):
    ux, uz = udir
    """Dark-blue tilted solar PV array hugging the most street-facing / south-facing gable slope."""
    f0, f2 = bh.faces["0"], bh.faces["2"]
    f1, f3 = bh.faces["1"], bh.faces["3"]
    if f0["L"] >= f1["L"]:
        eave_faces = (f0, f2)
    else:
        eave_faces = (f1, f3)
    sdir = _street_bias_dir(bh)
    # Prefer street-facing slope with gentle south (+z) tie-breaker
    fr = max(eave_faces, key=lambda f: 1.15 * (f["nx"] * sdir[0] + f["nz"] * sdir[1]) + 0.30 * f["nz"])
    Lf = fr["L"]
    if Lf < 5.4:
        return
    d_ridge, d_eave, y_e = _roof_slope_plane(bh, r0, r1, y_r, (ux, uz))
    span_d = d_eave - d_ridge
    # Panel band sits between 22% and 62% of slope from eave toward ridge (mid-slope, below ridge)
    d1 = d_ridge + 0.42 * span_d
    d2 = d_ridge + 0.68 * span_d
    y1 = y_r + ((d1 - d_ridge) / span_d) * (y_e - y_r)
    y2 = y_r + ((d2 - d_ridge) / span_d) * (y_e - y_r)
    n_panels = 2 if Lf < 9.5 else 3
    u_total = min(Lf - 1.8, n_panels * 1.65 + 0.18)
    u0 = Lf * (0.42 if idx % 2 == 0 else 0.56) - u_total * 0.5
    u1 = u0 + u_total
    # Offset 0.045 m along slope outward normal
    nx_sl = fr["nx"] * 0.65
    nz_sl = fr["nz"] * 0.65
    lift = 0.045
    def ppt(u, y, d):
        px, py, pz = face_pt(fr, u, y, d)
        return (px + nx_sl * lift, py + lift * 0.7, pz + nz_sl * lift)
    p0 = ppt(u0, y1, d1)
    p1 = ppt(u1, y1, d1)
    p2 = ppt(u1, y2, d2)
    p3 = ppt(u0, y2, d2)
    up_n = (fr["nx"] * 0.55, 0.84, fr["nz"] * 0.55)
    if not protrusion_clear(scene, fr, u0, u1, max(d1, d2) + 0.25, pad=0.15):
        # still inside roof polygon; asphalt check only needed at ground plane - skip only if over asphalt
        pass
    world_quad(scene, p0, p1, p2, p3, "KS042_PVBlueDE", expected_n=up_n, uv_scale=1.0)
    # Subtle lower mounting rail / frame strip (thin white/aluminum edge)
    rail_d = d1 + 0.02 * span_d
    rail_y = y1 - 0.03
    r0p = ppt(u0 - 0.05, rail_y + 0.03, rail_d)
    r1p = ppt(u1 + 0.05, rail_y + 0.03, rail_d)
    r2p = ppt(u1 + 0.05, rail_y - 0.04, rail_d)
    r3p = ppt(u0 - 0.05, rail_y - 0.04, rail_d)
    world_quad(scene, r0p, r1p, r2p, r3p, "GalvSteelDE", expected_n=up_n, uv_scale=1.0)


# ------------------------------------------------------------------------------
# Building style & footprint selection
# ------------------------------------------------------------------------------
def pick_style_v2(bld, idx):
    bid = str(bld.get("id") or "")
    if bid in HERO_STYLE:
        return HERO_STYLE[bid]
    if bid in VILLAGE_HERO_STYLE:
        return VILLAGE_HERO_STYLE[bid]
    nm = (bld.get("name") or "").lower()
    btype = (bld.get("building_type") or "").lower()
    h = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    rshp = (bld.get("roof_shape") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bmat = (bld.get("building_material") or "").lower()
    cx_b = float(bld.get("cx") or 0.0)
    cz_b = float(bld.get("cz") or 0.0)
    # Historic Waldau village core bounding box (warm Hessian village palette, avoid cold grey boxes)
    in_village = (7780.0 <= cx_b < 7909.59 and -4420.0 <= cz_b <= -4060.0)

    if in_village and btype not in ("church", "school", "sports_hall", "industrial", "retail", "supermarket", "commercial", "garage", "garages"):
        vwalls = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de",
                  "brick_red_de", "plaster_warm_de", "plaster_cream_de", "plaster_warm_de"]
        wall = vwalls[idx % len(vwalls)]
        if "brick" in bmat or "red" in bcol:
            wall = "brick_red_de"
        elif "stone" in bmat:
            wall = "stone_wall_de"
        roof = "gable" if (idx % 5 != 4 or "gabled" in rshp or "half-hipped" in rshp) else "hip"
        if "flat" in rshp and area > 320.0:
            roof = "flat"
        if roof == "flat":
            roof_mat = "roof_slate_de"
        else:
            vm = idx % 4
            roof_mat = "KS042_RoofClayRedDE" if vm == 0 else ("roof_clay_de" if vm == 1 else ("KS042_RoofClayBrownDE" if vm == 2 else "roof_clay_de"))
        core_fw = {"way/254386558", "way/254386472", "way/254386453", "way/251378265", "way/254386546", "way/254386474", "way/251378263", "way/254386462", "way/254386538", "way/254386443", "way/208347560", "way/251378254"}
        wkind = "fachwerk" if (wall != "stone_wall_de" and area >= 80.0 and h <= 11.5 and (bid in core_fw or idx % 17 == 0)) else "casement"
        return wall, roof, roof_mat, wkind

    walls = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "brick_sand_de",
             "plaster_warm_de", "plaster_cream_de", "brick_red_de", "plaster_sage_warm"]
    if "brick" in bmat or "red" in bcol:
        wall = "brick_red_de"
    elif "stone" in bmat:
        wall = "stone_wall_de"
    elif "concrete" in bmat:
        wall = "plaster_cream_de" if idx % 3 == 0 else "plaster_warm_de"
    else:
        wall = walls[idx % len(walls)]
        if wall == "plaster_sage_warm":
            wall = "plaster_warm_de"

    if btype in ("school", "sports_hall"):
        wall = "plaster_cream_de" if idx % 2 == 0 else "brick_sand_de"
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 3 != 0 else "roof_slate_de"
        wkind = "ribbon"
    elif btype in ("industrial",):
        wall = "brick_red_de" if idx % 2 == 0 else "plaster_warm_de"
        roof = "flat"
        roof_mat = "roof_metal_de"
        wkind = "ribbon"
    elif btype in ("retail", "supermarket", "commercial"):
        # Light warm plaster retail strips (avoid dark red-brick windowless boxes)
        wall = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
        roof = "flat" if (h <= 12.0 or "flat" in rshp) else "gable"
        roof_mat = "roof_metal_de" if idx % 2 == 0 else "roof_slate_de"
        wkind = "ribbon" if roof == "flat" else "casement"
    elif nm in ("zehntscheune", "jaegerhof", "entenstadl"):
        wall = "plaster_warm_de"
        roof = "gable"
        roof_mat = "KS042_RoofClayRedDE"
        wkind = "fachwerk"
    else:
        if "flat" in rshp:
            roof = "flat"
        elif "gabled" in rshp or "half-hipped" in rshp:
            roof = "gable"
        elif "hipped" in rshp or "pyramidal" in rshp:
            roof = "hip"
        elif h > 13.5 or area > 620.0:
            roof = "flat"
        elif btype in ("apartments", "terrace") and area > 240.0 and idx % 3 != 0:
            roof = "flat"
        else:
            roof = "gable" if idx % 4 != 0 else "hip"

        if roof == "flat":
            roof_mat = "roof_metal_de" if idx % 3 != 0 else "roof_slate_de"
        elif idx % 8 == 0 or "black" in bcol:
            roof_mat = "roof_slate_de"
        else:
            m = idx % 3
            roof_mat = "roof_clay_de" if m == 0 else ("KS042_RoofClayBrownDE" if m == 1 else "KS042_RoofClayRedDE")
        wkind = "ribbon" if roof == "flat" and area >= 320.0 else "casement"
    return wall, roof, roof_mat, wkind


def choose_footprint(scene, poly, bbox, min_area=20.0):
    pts = ensure_mapkit_ccw(uniq_poly(poly))
    if len(pts) < 3:
        return None, False
    pa = poly_area(pts)
    if pa < min_area:
        return None, False
    if len(pts) <= 8:
        try:
            corners, m = kbk.oriented_rect_from_poly(pts)
        except Exception:
            corners, m = None, None
        if corners is not None:
            ratio = m["area"] / max(pa, 1e-3)
            # Allow slightly irregular 5-8 vertex village footprints (e.g. farmstead L-notches <= 1.30)
            lim = 1.14 if len(pts) == 4 else (1.24 if len(pts) <= 8 else 1.18)
            if float(sum(p[0] for p in pts) / len(pts)) < 7925.0 and len(pts) <= 8:
                lim = 1.30
            if ratio <= lim:
                clipped = kbk.shrink_rect_clear_of_asphalt(scene, corners, bbox, margin_m=0.85)
                if clipped is not None:
                    ca = poly_area(clipped)
                    if ca >= max(min_area, 0.68 * pa):
                        return ensure_mapkit_ccw(clipped), True
    if len(pts) <= 24:
        fp = safe_poly_footprint(scene, pts, min_area=min_area, pad=0.62)
        if fp is not None:
            return ensure_mapkit_ccw(fp), False
    try:
        corners, m = kbk.oriented_rect_from_poly(pts)
        clipped = kbk.shrink_rect_clear_of_asphalt(scene, corners, bbox, margin_m=0.85)
        if clipped is not None and poly_area(clipped) >= min_area:
            return ensure_mapkit_ccw(clipped), True
    except Exception:
        pass
    return None, False


# Global cache mapping building id -> FSBLoD2 eave height / ground_y (populated in main)
_FSB_BLD_BY_IDX = {}


def floor_ground_is_band(shop_specs):
    return bool(shop_specs) and any(sp.get("band") and int(sp.get("rank", 0)) == 0 for sp in shop_specs)


def add_detailed_building(scene, bld, idx, bbox):
    bid = str(bld.get("id") or "")
    nm = (bld.get("name") or "").strip()
    if nm.lower() == "kirche waldau" or "kirche waldau" in nm.lower():
        return None, "church"

    poly = bld.get("polygon_world") or []
    if len(poly) < 3:
        return None, None
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "").lower()
    is_garage = btype in ("garages", "garage", "shed", "hut", "carport", "roof")
    if is_garage and area < 65.0 and not nm:
        return None, None
    if area < 40.0 and not (nm or bld.get("amenity") or bld.get("historic")):
        return None, None

    fp, is_box = choose_footprint(scene, poly, bbox, min_area=20.0)
    if fp is None:
        return None, None

    wall_mat, roof, roof_mat, wkind = pick_style_v2(bld, idx)
    h_total = max(3.4, float(bld.get("height_m") or 9.0))
    cx_b, cz_b = float(bld.get("cx") or 0.0), float(bld.get("cz") or 0.0)
    in_village = (7780.0 <= cx_b < 7909.59 and -4420.0 <= cz_b <= -4060.0)

    if is_garage:
        roof = "flat"
        roof_mat = "roof_metal_de" if idx % 2 == 0 else "roof_slate_de"
        wall_mat = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
        floors = 1
        floor_h = max(2.3, min(3.0, h_total - 0.5))
        wkind = "garage"
    else:
        if not is_box and roof in ("gable", "hip"):
            roof = "flat"
        # Use authentic FSB LoD2 eave height when available (prevents 10.65m placeholder bloat on village cottages)
        fsb_info = _FSB_BLD_BY_IDX.get(bid)
        wall_h_override = None
        if fsb_info is not None and roof in ("gable", "hip") and btype not in (
                "retail", "supermarket", "commercial", "school", "sports_hall", "industrial") \
                and bid not in BIG_BOX_IDS:
            eave_h_fsb = float(fsb_info.get("eave_h") or 0.0)
            if 3.4 <= eave_h_fsb <= 16.5:
                wall_h_override = max(2.6, eave_h_fsb - 0.65)
        wall_h = wall_h_override if wall_h_override is not None else max(3.0, h_total - (0.55 if roof == "flat" else 2.55))
        hero_wall_h = {
            "way/251378265": 5.25,   # Bergshaeuser Str. 2 (2-storey Hessian farmhouse + steep clay roof)
            "way/254386472": 5.35,   # Bergshaeuser Str. 5
            "way/254386453": 5.15,   # Bergshaeuser Str. 3
            "way/254386462": 5.20,   # Bergshaeuser Str. 1
            "way/254386474": 5.20,   # farm barn annex
            "way/251378263": 5.30,
            "way/251378255": 5.30,
            "way/251378234": 5.35,
        }
        if bid in hero_wall_h:
            wall_h = float(hero_wall_h[bid])
        if wall_h <= 4.4:
            floors = 1
            floor_h = wall_h
        else:
            floors = max(1, min(7, int(round(wall_h / 2.95))))
            floor_h = wall_h / floors
            if floor_h < 2.32 and floors > 1:
                floors -= 1
                floor_h = wall_h / floors
            if floor_h > 4.1:
                floor_h = 4.1
        if bid in ("way/251378265", "way/254386472", "way/254386453", "way/254386462", "way/254386474",
                   "way/251378263", "way/251378255", "way/251378234"):
            floors = 2
            floor_h = wall_h / 2.0
        # Authentic 2-storey Hessian vernacular cap on remaining historic village gable houses
        # (avoids 3-storey urban block silhouettes and trims redundant upper facade density)
        if (in_village and roof == "gable" and not is_garage
                and btype not in ("church", "school", "sports_hall", "industrial", "retail", "supermarket", "commercial")
                and bid not in ("way/251378265", "way/254386472", "way/254386453", "way/254386462",
                                "way/254386474", "way/251378263", "way/251378255", "way/251378234",
                                "way/254386558", "way/254386546", "way/254386443", "way/254386538")
                and wall_h > 4.4):
            wall_h = min(wall_h, 5.55)
            floors = 2
            floor_h = wall_h / 2.0

    bname = "".join(ch for ch in (nm or bid or f"b{idx}") if 32 <= ord(ch) < 127)[:26].replace(" ", "_").replace("/", "_")
    bh = scene.add_building(
        fp, floors=floors, floor_h=round(floor_h, 3), roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.65,
        mask=False, collider=True, name=f"s{idx:03d}_{bname}"[:48],
    )
    # Historic village buildings get warm sandstone ashlar plinths rather than cold poured concrete
    if in_village and wkind == "fachwerk":
        bh.plinth_mat = "KS042_SandstoneWarmDE"

    face_list = [(str(i), bh.faces[str(i)]) for i in range(len(fp))]
    face_list.sort(key=lambda t: -t[1]["L"])
    main_fk = face_list[0][0] if face_list else None
    face_map = {fk: fr for fk, fr in face_list}

    if is_garage:
        for fk, fr in face_list[:1]:
            if fr["L"] >= 2.4:
                gy = bh.plinth_top_y
                gh = min(2.20, max(1.80, floor_h - 0.15))
                face_quad(scene, fr, fr["L"] * 0.14, fr["L"] * 0.86, gy + 0.06, gy + gh, 0.04,
                          "GarageDoorSteelDE", uv=(0, 0, 1, 1))
        return bh, None

    shop_specs = SHOPS_BY_BLD.get(bid) or []
    has_shop = bool(shop_specs) or bool(bld.get("shop_name")) or btype in ("retail", "supermarket", "commercial")
    is_big_box = bid in BIG_BOX_IDS
    hero_fw = (bid == "Building_DEHE06180000tQfy")
    named_hero = bool(nm) or bool(bld.get("amenity"))

    if wkind == "ribbon" or btype in ("school", "sports_hall", "industrial", "retail", "supermarket"):
        frame_mat = "DarkMetalFrameDE"
    elif wall_mat.startswith("plaster") or wall_mat in ("brick_red_de",) or wkind == "fachwerk":
        frame_mat = "WhiteFrameDE"
    else:
        frame_mat = "WhiteFrameDE" if idx % 2 == 0 else "DarkMetalFrameDE"

    # Door placement
    door_info = None
    no_door = is_garage or is_big_box or (has_shop and floor_ground_is_band(shop_specs)) or area < 42.0 or floors > 4
    if not no_door and wkind != "ribbon":
        cand = [(fk, fr) for fk, fr in face_list if fk != main_fk and fr["L"] >= 4.8]
        if cand:
            door_info = (cand[0][0], cand[0][1]["L"] * 0.5)
        elif main_fk is not None and face_map[main_fk]["L"] >= 5.0 and not has_shop:
            dfr = face_map[main_fk]
            door_info = (main_fk, min(1.30, dfr["L"] * 0.22))

    # Painted wooden Hessian shutters on village Fachwerk main faces (hero street fronts)
    shutter_mat = None
    if bid in ("way/254386558", "way/254386472", "way/254386453", "way/251378265", "way/254386538", "way/254386443"):
        sm_i = idx % 3
        shutter_mat = "KS042_ShutterGreenDE" if sm_i == 0 else ("KS042_ShutterBrownDE" if sm_i == 1 else "KS042_ShutterRedDE")
    elif in_village and wkind == "casement" and idx % 10 == 0:
        shutter_mat = "KS042_ShutterGreenDE"

    def emit_shutter_pair(fr, uc, y0, ww, wh):
        u0, u1 = uc - ww * 0.5, uc + ww * 0.5
        sw_w = min(0.40, max(0.26, ww * 0.36))
        if u0 - sw_w - 0.10 >= 0.12:
            face_quad(scene, fr, u0 - sw_w - 0.07, u0 - 0.07, y0 - 0.02, y0 + wh + 0.02, 0.040, shutter_mat)
        if u1 + sw_w + 0.10 <= fr["L"] - 0.12:
            face_quad(scene, fr, u1 + 0.07, u1 + sw_w + 0.07, y0 - 0.02, y0 + wh + 0.02, 0.040, shutter_mat)

    # Windows (all 4 faces, lean 3D framed)
    hero_bg_fw = bid in ("way/254386558", "way/254386472", "way/254386453", "way/251378265", "way/254386462", "way/254386474")
    keep_full_village = bid in ("way/254386558", "way/254386472", "way/254386453", "way/251378265",
                                "way/254386462", "way/254386474", "way/254386538", "way/254386443")
    for rank, (fk, fr) in enumerate(face_list):
        L = fr["L"]
        if L < 4.0:
            continue
        is_main = (fk == main_fk)
        fl_lo = 1 if (has_shop and is_main and floor_ground_is_band(shop_specs)) else 0
        if wkind == "ribbon":
            if L < 4.8 or btype in ("greenhouse",):
                continue
            bays = 1 if (L < 12.0 or not is_main) else (2 if L < 22.0 else 3)
            margin = min(0.95, L * 0.09)
            bw = (L - 2.0 * margin) / bays
            ww = min(4.4, bw * 0.84)
            for fl in range(fl_lo, floors):
                fy = bh.plinth_top_y + fl * floor_h
                if floors == 1:
                    hh = min(2.25, floor_h * 0.58)
                    y0 = fy + (floor_h - hh) * 0.46
                else:
                    hh = min(1.32, max(0.88, floor_h * 0.42))
                    y0 = fy + (floor_h - hh) * 0.52
                if y0 + hh > bh.eave_y - 0.22:
                    y0 = max(fy + 0.10, bh.eave_y - 0.22 - hh)
                if hh < 0.55 or ww < 0.95:
                    continue
                for b in range(bays):
                    uc = margin + (b + 0.5) * bw
                    emit_ribbon(scene, fr, uc - ww * 0.5, uc + ww * 0.5, y0, hh, frame_mat,
                                mullions=2 if ww > 2.4 else 1, with_sill=is_main)
        else:
            if hero_bg_fw:
                wh = min(1.46, floor_h * 0.50)
                bays = 1 if L < 6.8 else (2 if L < 12.0 else (3 if L < 18.0 else 4))
                margin = min(1.00, L * 0.10)
                usable = max(0.6, L - 2.0 * margin)
                bw = usable / bays
                ww = min(1.38, bw * 0.62)
            else:
                wh = min(1.36 if wkind == "fachwerk" else 1.46, floor_h * 0.48)
                if is_main:
                    bays = 1 if L < 6.8 else (2 if L < 12.0 else (3 if L < 18.0 else 4))
                    margin = min(1.05, L * 0.11)
                    usable = max(0.6, L - 2.0 * margin)
                    bw = usable / bays
                    ww = min(1.32, bw * 0.46) if wkind != "fachwerk" else min(1.02, bw * 0.40)
                else:
                    if L < 4.4:
                        continue
                    narrow = (L < 5.6)
                    bays = 1 if L < 15.5 else 2
                    margin = min(0.62, L * 0.14) if narrow else min(1.05, L * 0.11)
                    usable = max(0.55, L - 2.0 * margin)
                    bw = usable / bays
                    if narrow:
                        ww = min(1.10, bw * 0.52) if wkind != "fachwerk" else min(0.94, bw * 0.44)
                    else:
                        ww = min(1.32, bw * 0.46) if wkind != "fachwerk" else min(1.02, bw * 0.40)
            if ww < 0.45:
                continue
            for fl in range(fl_lo, floors):
                fy = bh.plinth_top_y + fl * floor_h
                y0 = fy + (floor_h - wh) * 0.50
                if y0 + wh > bh.eave_y - 0.22:
                    y0 = max(fy + 0.12, bh.eave_y - 0.22 - wh)
                if y0 < fy + 0.28:
                    y0 = fy + 0.28
                if y0 + wh > bh.eave_y - 0.10:
                    continue
                for b in range(bays):
                    uc = margin + (b + 0.5) * bw
                    if fl == 0 and door_info is not None and door_info[0] == fk and abs(uc - door_info[1]) < 1.05:
                        continue
                    transom = (hero_bg_fw and is_main) or (is_main and fl >= 1 and L >= 10.0 and ww >= 0.95 and idx % 3 == 0)
                    # Keep full facade detail on street/main faces, ground floors, named heroes & core Fachwerk;
                    # trim rear/upper secondary frames on remote village cottages to preserve strip-1 GLB budget
                    remote_upper = (fl >= 1 and not is_main and not named_hero
                                    and ((not in_village) or (not keep_full_village)))
                    with_sill = (not remote_upper) and (is_main or (fl == 0) or named_hero or hero_bg_fw)
                    with_mullion = (not remote_upper) and (is_main or (fl == 0) or (L < 5.6) or named_hero or (wkind == "fachwerk" and fl == 0) or hero_bg_fw)
                    emit_window(scene, fr, uc, y0, ww, wh, frame_mat,
                                with_sill=with_sill, with_transom=transom,
                                with_mullion=with_mullion)
                    if shutter_mat and is_main and ww >= 0.62 and not hero_bg_fw:
                        emit_shutter_pair(fr, uc, y0, ww, wh)
                    # Cycle 7: varied window accents on the hero Hessian Fachwerk houses —
                    # alternate upper bays gain a timber flower box with green planting + short
                    # Brustrieg breast-rail struts, breaking up the regular post/window grid.
                    if hero_bg_fw and is_main and fl >= 1 and ww >= 0.85 and (b % 2 == 0):
                        face_quad(scene, fr, uc - ww * 0.52, uc + ww * 0.52, y0 - 0.30, y0 - 0.11, 0.105, "KS042_GardenTimberDE")
                        face_quad(scene, fr, uc - ww * 0.46, uc + ww * 0.46, y0 - 0.11, y0 + 0.06, 0.105, "KS042_BoxwoodLightDE")
                        for _su in (uc - ww * 0.36, uc + ww * 0.36):
                            face_quad(scene, fr, _su - 0.05, _su + 0.05, y0 - 1.02, y0 - 0.30, 0.066, "KS042_TimberDark")
                        face_quad(scene, fr, uc - ww * 0.44, uc + ww * 0.44, y0 - 1.10, y0 - 1.00, 0.066, "KS042_TimberDark")
                    # Cycle 8: green-painted lower shutter accents + varied sill height on secondary hero bays
                    elif hero_bg_fw and is_main and fl == 0 and ww >= 0.85 and (b % 2 == 1):
                        _sw8 = min(0.40, max(0.28, ww * 0.34))
                        if uc - ww * 0.5 - _sw8 - 0.14 >= 0.10:
                            face_quad(scene, fr, uc - ww * 0.5 - _sw8 - 0.09, uc - ww * 0.5 - 0.09, y0 + wh * 0.12, y0 + wh * 0.98, 0.052, "KS042_ShutterGreenDE")
                        if uc + ww * 0.5 + _sw8 + 0.14 <= fr["L"] - 0.10:
                            face_quad(scene, fr, uc + ww * 0.5 + 0.09, uc + ww * 0.5 + _sw8 + 0.09, y0 + wh * 0.12, y0 + wh * 0.98, 0.052, "KS042_ShutterGreenDE")

    # Door
    if door_info is not None:
        dfk, du = door_info
        dfr = face_map[dfk]
        is_old = (wkind == "fachwerk")
        door_mat = "KS042_DoorWood" if (is_old or wall_mat in ("plaster_warm_de", "brick_red_de")) else "KS042_DoorGreen"
        dw = 1.26 if is_old else 1.00
        dh = min(2.18, max(2.02, floor_h - 0.55))
        emit_door(scene, dfr, du, bh.plinth_top_y, width=dw, height=dh, door_mat=door_mat,
                  with_canopy=((not is_old) and (idx % 2 == 0 or named_hero)))

    # Fachwerk on street-facing & gable faces
    if wkind == "fachwerk":
        hero_fw_ids = {"way/254386558", "way/254386472", "way/254386453", "way/251378265", "way/254386546", "way/254386446",
                       "way/254386462", "way/251378263", "way/254386474", "way/254386538", "way/254386443",
                       "way/208347560", "way/251378254", "way/253786439"}
        top_fw_ids = {"way/254386558", "way/254386472", "way/254386453", "way/251378265"}
        if bid in top_fw_ids:
            fw_n = 3
        elif bid in hero_fw_ids:
            fw_n = 2
        else:
            fw_n = 1
        _hero_fw_core = {"way/254386558", "way/254386472", "way/254386453", "way/251378265"}
        _brick_ids = top_fw_ids | {"way/254386462", "way/254386474"}
        for rk, (fk, fr) in enumerate(face_list[:fw_n]):
            if fr["L"] >= 5.0:
                emit_fachwerk(scene, fr, bh, floor_h, floors, is_hero=(bid in top_fw_ids and rk < 2),
                              brick_infill=((bid in ("way/254386558", "way/254386472")) or (bid in _brick_ids and rk == 0)),
                              door_u=(door_info[1] if (door_info is not None and door_info[0] == fk) else None))
        if bid in top_fw_ids or bid == "way/254386462":
            emit_gable_fachwerk(scene, bh)

    # Balconies on 3+ storey apartment/terrace buildings (expanded coverage in strips 4/6/9)
    if main_fk is not None and floors >= 3 and wkind != "ribbon" and not is_big_box:
        main_fr = face_map[main_fk]
        Lm = main_fr["L"]
        is_apt = (btype in ("apartments", "terrace") or (btype == "yes" and area >= 165.0))
        want_balc = (Lm >= 8.5 and is_apt and (idx % 2 == 0 or (cx_b >= 8229.0 and idx % 4 != 1)))
        if want_balc:
            b_uc = Lm * (0.30 if idx % 4 == 0 else 0.70)
            for fl in range(1, min(floors, 3)):
                emit_balcony(scene, main_fr, b_uc, bh.plinth_top_y + fl * floor_h - 0.02,
                             width=min(1.95, Lm * 0.22), depth=1.0)
        elif Lm >= 10.5 and is_apt and cx_b >= 8229.0 and floors >= 3:
            # 2nd apartment building face (rear/side) gets matching balcony stack
            for fk2, fr2 in face_list[1:2]:
                if fr2["L"] >= 8.0:
                    b_uc = fr2["L"] * 0.50
                    for fl in range(1, min(floors, 3)):
                        emit_balcony(scene, fr2, b_uc, bh.plinth_top_y + fl * floor_h - 0.02,
                                     width=min(1.85, fr2["L"] * 0.22), depth=1.0)

    # Shop bands, PIL signs, awnings
    shop_band_ranks = set()
    for sp in shop_specs:
        if sp.get("band"):
            shop_band_ranks.add(int(sp.get("rank", 0)))
    if has_shop and floors == 1 and is_big_box:
        shop_band_ranks.update((0, 1))
    if has_shop and floors == 1 and not shop_specs:
        shop_band_ranks.add(0)
    for rnk in sorted(shop_band_ranks):
        if rnk < len(face_list):
            fk, fr = face_list[rnk]
            if fr["L"] < 5.0:
                continue
            y_top = bh.eave_y - 0.50 if floors == 1 else (bh.plinth_top_y + min(2.78, floor_h - 0.42))
            emit_shop_band(scene, fr, bh, y_top, frame_mat="DarkMetalFrameDE")

    for sp in shop_specs:
        rnk = int(sp.get("rank", 0))
        if rnk >= len(face_list):
            continue
        fk, fr = face_list[rnk]
        L = fr["L"]
        if L < 3.8:
            continue
        sign_key = sp["sign"]
        ensure_sign_tex(scene, sign_key)
        w = max(1.8, min(float(sp.get("maxw", 6.0)), L * float(sp.get("wf", 0.55))))
        h = float(sp.get("h", 0.58))
        if floors == 1:
            yc = bh.eave_y - 0.40
            h = min(h, 0.56)
        else:
            yc = bh.plinth_top_y + min(3.16, floor_h * 0.93)
            h = min(h, max(0.42, floor_h * 0.25))
        emit_fascia_sign(scene, fr, L * 0.5, yc, w, h, sign_key, depth=0.16)
        aw = sp.get("awning")
        if aw:
            y_attach = (bh.plinth_top_y + 2.28) if floors == 1 else (bh.plinth_top_y + min(2.92, floor_h - 0.30))
            aw_width = min(L * (0.68 if floors == 1 else 0.60), 6.4)
            emit_awning(scene, fr, L * 0.5, y_attach, aw_width, drop=0.35, proj=1.08, mat=aw)

    # Cycle 8: striped fabric awnings on camera-facing Hessian village houses along Bergshaeuser Str.
    _village_awning_ids = {
        "way/251378265": "ShopSign_ks042_awn_red_cream",
        "way/254386453": "ShopSign_ks042_awn_red_cream",
        "way/254386472": "ShopSign_ks042_awn_red_cream",
        "way/254386462": "ShopSign_ks042_awn_red_cream",
    }
    if bid in _village_awning_ids and main_fk is not None and not has_shop:
        _camx, _camz = 7801.89, -4169.15
        _afr = None
        _best_sc = -1e9
        for _fk8, _fr8 in face_list:
            if _fr8["L"] < 6.0:
                continue
            _mx8 = _fr8["p0"][0] + _fr8["ux"] * _fr8["L"] * 0.5
            _mz8 = _fr8["p0"][1] + _fr8["uz"] * _fr8["L"] * 0.5
            _dx8, _dz8 = _camx - _mx8, _camz - _mz8
            _dist8 = math.hypot(_dx8, _dz8) or 1.0
            _dot8 = (_fr8["nx"] * _dx8 + _fr8["nz"] * _dz8) / _dist8
            if _dot8 > 0.30 and _dist8 > 12.0:
                _sc8 = _dot8 * 100.0 - _dist8 * 0.4
                if _sc8 > _best_sc:
                    _best_sc = _sc8
                    _afr = _fr8
        if _afr is not None:
            _akey = _village_awning_ids[bid]
            ensure_striped_awning_tex(scene, _akey)
            _ay = bh.plinth_top_y + min(2.55, floor_h - 0.35)
            emit_awning(scene, _afr, _afr["L"] * 0.5, _ay, min(_afr["L"] * 0.50, 4.8), drop=0.34, proj=1.05, mat=_akey)

    # Fire station bay doors
    if hero_fw and main_fk is not None:
        fr = face_map[main_fk]
        L = fr["L"]
        if L >= 6.0:
            gy = bh.plinth_top_y
            gh = min(2.80, floor_h - 0.45)
            for u_c in (L * 0.30, L * 0.70):
                face_quad(scene, fr, u_c - 1.22, u_c + 1.22, gy + 0.04, gy + gh, 0.045,
                          "GarageDoorSteelDE", uv=(0, 0, 1, 1))
                face_quad(scene, fr, u_c - 1.31, u_c + 1.31, gy + gh, gy + gh + 0.15, 0.06, "RedSteelDE")

    emit_roof_details(scene, bh, bld, idx, roof_mat)
    return bh, None


# ------------------------------------------------------------------------------
# Bespoke Kirche Waldau hero
# ------------------------------------------------------------------------------
def build_kirche_waldau(scene):
    """Bespoke historic stone church: buttressed nave, tall arched windows, slate roof + ridge,
    clock tower with louvred belfry, slate spire + gold cross, churchyard wall, paths, headstones."""
    C = (7807.5, -4206.3)
    ux, uz = 0.9931, -0.1194
    vx, vz = -uz, ux
    Ln, Wn = 25.0, 11.8
    hl, hw = Ln * 0.5, Wn * 0.5
    gy_nave = min(scene.ground_y(C[0], C[1]),
                  scene.ground_y(C[0] + ux * 9, C[1] + uz * 9),
                  scene.ground_y(C[0] - ux * 9, C[1] - uz * 9),
                  scene.ground_y(C[0] + vx * 4, C[1] + vz * 4),
                  scene.ground_y(C[0] - vx * 4, C[1] - vz * 4))
    base_n = gy_nave - 1.7
    eave_n = gy_nave + 7.85
    ridge_n = gy_nave + 12.25

    def lp(su, sv):
        return (C[0] + ux * su + vx * sv, C[1] + uz * su + vz * sv)

    cA = lp(-hl, -hw)
    cB = lp(hl, -hw)
    cC = lp(hl, hw)
    cD = lp(-hl, hw)

    def wall_quad(a, b, y0, y1, mat):
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        mx = (a[0] + b[0]) * 0.5 - C[0]
        mz = (a[1] + b[1]) * 0.5 - C[1]
        if nx * mx + nz * mz < 0:
            nx, nz = -nx, -nz
        world_quad(scene, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]),
                   mat, expected_n=(nx, 0.0, nz), uv_scale=0.5)

    wall_quad(cD, cC, base_n, eave_n, "stone_wall_de")
    wall_quad(cB, cA, base_n, eave_n, "stone_wall_de")
    wall_quad(cA, cD, base_n, eave_n, "stone_wall_de")
    wall_quad(cC, cB, base_n, eave_n, "stone_wall_de")
    ridge_w = lp(-hl, 0.0)
    ridge_e = lp(hl, 0.0)
    for (a, b, rp, nrm) in ((cA, cD, ridge_w, (-ux, 0.0, -uz)), (cC, cB, ridge_e, (ux, 0.0, uz))):
        world_quad(scene, (a[0], eave_n, a[1]), (b[0], eave_n, b[1]),
                   (rp[0], ridge_n, rp[1]), (rp[0], ridge_n - 0.02, rp[1]),
                   "stone_wall_de", expected_n=nrm, uv_scale=0.5)
    # Eave cornice boxes
    add_oriented_box(scene, *lp(0.0, hw + 0.08), ux, uz, Ln + 0.3, 0.18, eave_n - 0.22, eave_n + 0.02, "plinth_dark_de")
    add_oriented_box(scene, *lp(0.0, -(hw + 0.08)), ux, uz, Ln + 0.3, 0.18, eave_n - 0.22, eave_n + 0.02, "plinth_dark_de")
    # Slate gable roof slopes
    ov = 0.55
    yr = ridge_n
    ye = eave_n - 0.08
    e_s0 = lp(-hl - ov, hw + ov)
    e_s1 = lp(hl + ov, hw + ov)
    e_n0 = lp(-hl - ov, -hw - ov)
    e_n1 = lp(hl + ov, -hw - ov)
    rW = lp(-hl - ov, 0.0)
    rE = lp(hl + ov, 0.0)
    world_quad(scene, (e_s0[0], ye, e_s0[1]), (e_s1[0], ye, e_s1[1]), (rE[0], yr, rE[1]), (rW[0], yr, rW[1]),
               "roof_slate_de", expected_n=(vx, 0.75, vz), uv_scale=0.5)
    world_quad(scene, (e_n0[0], ye, e_n0[1]), (e_n1[0], ye, e_n1[1]), (rE[0], yr, rE[1]), (rW[0], yr, rW[1]),
               "roof_slate_de", expected_n=(-vx, 0.75, -vz), uv_scale=0.5)
    # Eave soffit strips
    world_quad(scene, (e_s0[0], ye, e_s0[1]), (e_s1[0], ye, e_s1[1]), (cC[0], eave_n, cC[1]), (cD[0], eave_n, cD[1]),
               "plinth_dark_de", expected_n=(0.0, -1.0, 0.0), uv_scale=0.5)
    world_quad(scene, (e_n0[0], ye, e_n0[1]), (e_n1[0], ye, e_n1[1]), (cB[0], eave_n, cB[1]), (cA[0], eave_n, cA[1]),
               "plinth_dark_de", expected_n=(0.0, -1.0, 0.0), uv_scale=0.5)
    # Slate ridge cap
    add_oriented_box(scene, 0.5 * (rW[0] + rE[0]), 0.5 * (rW[1] + rE[1]), ux, uz,
                     math.hypot(rE[0] - rW[0], rE[1] - rW[1]) + 0.25, 0.34, yr - 0.06, yr + 0.17, "KS042_MetalDark")
    # Stone cross on east gable apex
    add_oriented_box(scene, rE[0] - ux * 0.32, rE[1] - uz * 0.32, ux, uz, 0.14, 0.14, yr - 0.1, yr + 1.45, "stone_wall_de")
    add_oriented_box(scene, rE[0] - ux * 0.32, rE[1] - uz * 0.32, ux, uz, 0.14, 0.84, yr + 0.72, yr + 0.88, "stone_wall_de")

    # Nave facades: buttresses + tall arched windows
    def nave_facade(sign_v):
        if sign_v > 0:
            p0, p1 = lp(-hl, hw), lp(hl, hw)
        else:
            p0, p1 = lp(hl, -hw), lp(-hl, -hw)
        fr = make_face_frame(p0, p1, gy_nave, eave_n)
        L = fr["L"]
        # 5 buttresses per side
        for k in range(5):
            su = -hl + Ln * k / 4.0
            bx, bz = lp(su, sign_v * (hw + 0.30))
            c4 = oriented_rect_corners(bx, bz, ux, uz, 0.58, 0.78)
            box4(scene, c4, base_n, gy_nave + 5.6, "stone_wall_de", skip_bottom=True)
            bx2, bz2 = lp(su, sign_v * (hw + 0.42))
            c4t = oriented_rect_corners(bx2, bz2, ux, uz, 0.48, 0.56)
            box4(scene, c4t, gy_nave + 5.6, gy_nave + 6.15, "plinth_dark_de", skip_bottom=True)
        # 4 tall arched windows between buttresses
        for k in range(4):
            uc = L * (k + 0.5) / 4.0
            ww, wh = 1.10, 3.45
            y0 = gy_nave + 2.05
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            # stone surround + glass + arch triangle + mullion + transom + sill
            face_quad(scene, fr, u0 - 0.15, u1 + 0.15, y0 - 0.10, y0 + wh + 0.24, 0.048, "KS042_WhiteTrim")
            face_quad(scene, fr, u0, u1, y0, y0 + wh, 0.072, "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.94))
            apex_y = y0 + wh + 0.52
            g_l = face_pt(fr, u0, y0 + wh, 0.072)
            g_r = face_pt(fr, u1, y0 + wh, 0.072)
            g_a = face_pt(fr, uc, apex_y, 0.072)
            world_quad(scene, g_l, g_r, g_a, g_a, "THA7WindowAtlasDE",
                       expected_n=(fr["nx"], 0.0, fr["nz"]), uv=(0.1, 0.1, 0.4, 0.4))
            # stone arch outline (2 sloped quads) + horizontal lintel behind mullion
            f_l = face_pt(fr, u0 - 0.15, y0 + wh, 0.052)
            f_r = face_pt(fr, u1 + 0.15, y0 + wh, 0.052)
            f_a = face_pt(fr, uc, apex_y + 0.22, 0.052)
            world_quad(scene, f_l, f_r, f_a, f_a, "KS042_WhiteTrim",
                       expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
            face_quad(scene, fr, uc - 0.032, uc + 0.032, y0, y0 + wh, 0.084, "DarkMetalFrameDE")
            face_quad(scene, fr, u0, u1, y0 + wh * 0.62 - 0.028, y0 + wh * 0.62 + 0.028, 0.084, "DarkMetalFrameDE")
            face_horiz_quad(scene, fr, u0 - 0.20, u1 + 0.20, y0 - 0.10, 0.048, 0.21, "plinth_dark_de", uv_scale=1.0)

    nave_facade(+1)
    nave_facade(-1)

    # East gable large window
    fr_e = make_face_frame(cC, cB, eave_n, ridge_n)
    L_e = fr_e["L"]
    uce = L_e * 0.5
    face_quad(scene, fr_e, uce - 0.92, uce + 0.92, eave_n + 0.90, eave_n + 3.10, 0.05, "KS042_WhiteTrim")
    face_quad(scene, fr_e, uce - 0.76, uce + 0.76, eave_n + 1.04, eave_n + 2.96, 0.072,
              "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.94))
    face_quad(scene, fr_e, uce - 0.036, uce + 0.036, eave_n + 1.04, eave_n + 2.96, 0.084, "DarkMetalFrameDE")
    face_quad(scene, fr_e, uce - 0.76, uce + 0.76, eave_n + 2.08, eave_n + 2.15, 0.084, "DarkMetalFrameDE")

    # Clock tower attached at west end (matches OSM west tower footprint x 7788.5..7796.2)
    tx, tz = 7792.4, -4203.2
    H = 5.4
    hh = H * 0.5
    tc = oriented_rect_corners(tx, tz, ux, uz, H, H)
    gy_t = min(scene.ground_y(px, pz) for px, pz in tc)
    gy_t = min(gy_t, scene.ground_y(tx, tz))
    base_t = gy_t - 1.85
    box4(scene, tc, base_t, gy_t + 0.78, "plinth_dark_de", skip_bottom=True)
    box4(scene, tc, gy_t + 0.78, gy_t + 19.6, "stone_wall_de", skip_bottom=True)
    # Corner buttresses
    for su in (-1, 1):
        for sv in (-1, 1):
            bx = tx + ux * su * (hh - 0.02) + vx * sv * (hh - 0.02)
            bz = tz + uz * su * (hh - 0.02) + vz * sv * (hh - 0.02)
            c4 = oriented_rect_corners(bx, bz, ux, uz, 0.82, 0.82)
            box4(scene, c4, base_t, gy_t + 9.4, "stone_wall_de", skip_bottom=True)
    # String courses
    for yb, yt in ((gy_t + 9.65, gy_t + 10.0), (gy_t + 14.7, gy_t + 15.05), (gy_t + 19.05, gy_t + 19.55)):
        c4 = oriented_rect_corners(tx, tz, ux, uz, H + 0.34, H + 0.34)
        box4(scene, c4, yb, yt, "plinth_dark_de", skip_bottom=True)

    # Tower faces
    t_frames = []
    for i in range(4):
        p0, p1 = tc[i], tc[(i + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        mx = 0.5 * (p0[0] + p1[0]) - tx
        mz = 0.5 * (p0[1] + p1[1]) - tz
        if nx * mx + nz * mz < 0:
            p0, p1 = p1, p0
        t_frames.append(make_face_frame(p0, p1, gy_t, gy_t + 19.6))

    ensure_clock_tex(scene)
    for fr in t_frames:
        L = fr["L"]
        # Belfry louvred openings (2 per side) with pointed-arch heads
        for u_c in (L * 0.33, L * 0.67):
            ww, wh = 0.78, 2.30
            y0 = gy_t + 15.55
            arch_h = 0.56
            face_quad(scene, fr, u_c - ww * 0.5 - 0.12, u_c + ww * 0.5 + 0.12, y0 - 0.12, y0 + wh + 0.04, 0.045, "KS042_WhiteTrim")
            face_quad(scene, fr, u_c - ww * 0.5, u_c + ww * 0.5, y0, y0 + wh, 0.062, "plinth_dark_de")
            # Pointed arch head: white/pale stone outer spandrel + dark louvered pointed triangle
            a_l = face_pt(fr, u_c - ww * 0.5 - 0.16, y0 + wh - 0.04, 0.046)
            a_r = face_pt(fr, u_c + ww * 0.5 + 0.16, y0 + wh - 0.04, 0.046)
            a_t = face_pt(fr, u_c, y0 + wh + arch_h + 0.14, 0.046)
            world_quad(scene, a_l, a_r, a_t, a_t, "KS042_WhiteTrim", expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
            g_l = face_pt(fr, u_c - ww * 0.5, y0 + wh - 0.02, 0.067)
            g_r = face_pt(fr, u_c + ww * 0.5, y0 + wh - 0.02, 0.067)
            g_t = face_pt(fr, u_c, y0 + wh + arch_h - 0.04, 0.067)
            world_quad(scene, g_l, g_r, g_t, g_t, "plinth_dark_de", expected_n=(fr["nx"], 0.0, fr["nz"]), uv_scale=1.0)
            for k in range(3):
                yk = y0 + 0.44 + k * (wh - 0.56) / 2.6
                half_l = ww * 0.40 * (1.0 - 0.35 * max(0.0, (yk - y0 - wh * 0.78) / (arch_h + wh * 0.22)))
                face_quad(scene, fr, u_c - half_l, u_c + half_l, yk - 0.042, yk + 0.042, 0.080, "plinth_dark_de")
            face_quad(scene, fr, u_c - 0.028, u_c + 0.028, y0, y0 + wh, 0.082, "KS042_WhiteTrim")
        # Clock face
        uc = L * 0.5
        cy = gy_t + 13.10
        face_quad(scene, fr, uc - 1.00, uc + 1.00, cy - 1.00, cy + 1.00, 0.04, "plinth_dark_de")
        face_quad(scene, fr, uc - 0.86, uc + 0.86, cy - 0.86, cy + 0.86, 0.068, "ShopSign_ks042_clock", uv=(0, 0, 1, 1))
        # Slit windows
        for yy in (gy_t + 5.1, gy_t + 9.7):
            face_quad(scene, fr, uc - 0.30, uc + 0.30, yy - 0.82, yy + 0.92, 0.05, "KS042_WhiteTrim")
            face_quad(scene, fr, uc - 0.18, uc + 0.18, yy - 0.68, yy + 0.78, 0.068, "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.94))

    north_fr = min(t_frames, key=lambda f: f["nz"])
    emit_door(scene, north_fr, north_fr["L"] * 0.5, gy_t + 0.08, width=1.70, height=2.90,
              door_mat="KS042_DoorWood", frame_mat="stone_wall_de", with_canopy=False, with_glazing=False)
    face_quad(scene, north_fr, north_fr["L"] * 0.5 - 1.12, north_fr["L"] * 0.5 + 1.12,
              gy_t + 2.90, gy_t + 3.38, 0.085, "KS042_WhiteTrim")

    # Stone side porch on south nave flank near tower (su -10.5..-7.3, sv hw..hw+2.2)
    p_c = [lp(-10.5, hw - 0.05), lp(-7.3, hw - 0.05), lp(-7.3, hw + 2.18), lp(-10.5, hw + 2.18)]
    gy_p = min(scene.ground_y(px, pz) for px, pz in p_c)
    box4(scene, p_c, gy_p - 1.4, gy_p + 3.15, "stone_wall_de", skip_bottom=True)
    # Porch sloped stone/slate small roof cap + cornice
    pr_ov = 0.22
    pc0 = (p_c[0][0] - ux * pr_ov, p_c[0][1] - uz * pr_ov)
    pc1 = (p_c[1][0] + ux * pr_ov, p_c[1][1] + uz * pr_ov)
    pc2 = (p_c[2][0] + ux * pr_ov + vx * pr_ov, p_c[2][1] + uz * pr_ov + vz * pr_ov)
    pc3 = (p_c[3][0] - ux * pr_ov + vx * pr_ov, p_c[3][1] - uz * pr_ov + vz * pr_ov)
    box4(scene, [pc0, pc1, pc2, pc3], gy_p + 3.10, gy_p + 3.34, "plinth_dark_de", skip_bottom=True)
    # Small gable roof over porch
    y_pp = gy_p + 3.34
    y_pr = y_pp + 1.35
    r_p0 = (0.5 * (pc0[0] + pc3[0]), 0.5 * (pc0[1] + pc3[1]))
    r_p1 = (0.5 * (pc1[0] + pc2[0]), 0.5 * (pc1[1] + pc2[1]))
    world_quad(scene, (pc0[0], y_pp, pc0[1]), (pc1[0], y_pp, pc1[1]), (r_p1[0], y_pr, r_p1[1]), (r_p0[0], y_pr, r_p0[1]),
               "roof_slate_de", expected_n=(-vx, 0.72, -vz), uv_scale=0.6)
    world_quad(scene, (pc3[0], y_pp, pc3[1]), (pc2[0], y_pp, pc2[1]), (r_p1[0], y_pr, r_p1[1]), (r_p0[0], y_pr, r_p0[1]),
               "roof_slate_de", expected_n=(vx, 0.72, vz), uv_scale=0.6)
    # Porch gable end faces (triangles)
    for (pa, pb, nrm) in ((pc0, pc3, (-ux, 0.0, -uz)), (pc1, pc2, (ux, 0.0, uz))):
        apex_p = (0.5 * (pa[0] + pb[0]), y_pr, 0.5 * (pa[1] + pb[1]))
        p_g0 = (pa[0], y_pp, pa[1])
        p_g1 = (pb[0], y_pp, pb[1])
        # Use degenerate quad for triangle (consistent with builder)
        world_quad(scene, p_g0, p_g1, apex_p, apex_p, "stone_wall_de", expected_n=nrm, uv_scale=0.8)
    # Porch arched doorway facing south (+v direction)
    fr_porch = make_face_frame(p_c[3], p_c[2], gy_p, gy_p + 3.15)
    ucp = fr_porch["L"] * 0.5
    face_quad(scene, fr_porch, ucp - 0.82, ucp + 0.82, gy_p + 0.06, gy_p + 2.20, 0.045, "KS042_WhiteTrim")
    face_quad(scene, fr_porch, ucp - 0.66, ucp + 0.66, gy_p + 0.10, gy_p + 2.06, 0.065, "KS042_DoorWood")
    face_quad(scene, fr_porch, ucp - 0.32, ucp + 0.32, gy_p + 1.12, gy_p + 1.92, 0.078,
              "THA7WindowAtlasDE", uv=(0.08, 0.08, 0.42, 0.92))
    # Porch step plinth
    add_oriented_box(scene, p_c[3][0] + vx * 0.42, p_c[3][1] + vz * 0.42, ux, uz, fr_porch["L"] + 0.24, 0.80,
                     gy_p - 0.35, gy_p + 0.14, "plinth_dark_de")

    # Eastern chancel apse (chamfered polygonal apse attached to east gable)
    ap_pts = [lp(hl - 0.30, -2.55), lp(hl + 2.35, -2.20), lp(hl + 3.20, -1.05),
              lp(hl + 3.20, 1.05), lp(hl + 2.35, 2.20), lp(hl - 0.30, 2.55)]
    gy_ap = min(scene.ground_y(px, pz) for px, pz in ap_pts)
    eave_ap = gy_ap + 6.35
    # Extrude apse walls (5 outer segments), ensure outward normals
    acx = sum(p[0] for p in ap_pts) / len(ap_pts)
    acz = sum(p[1] for p in ap_pts) / len(ap_pts)
    for i in range(len(ap_pts)):
        a = ap_pts[i]
        b = ap_pts[(i + 1) % len(ap_pts)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        segL = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / segL, dx / segL
        mx, mz = 0.5 * (a[0] + b[0]) - acx, 0.5 * (a[1] + b[1]) - acz
        if nx * mx + nz * mz < 0:
            nx, nz = -nx, -nz
        world_quad(scene, (a[0], gy_ap - 1.6, a[1]), (b[0], gy_ap - 1.6, b[1]),
                   (b[0], eave_ap, b[1]), (a[0], eave_ap, a[1]),
                   "stone_wall_de", expected_n=(nx, 0.0, nz), uv_scale=0.5)
    # Apse plinth course
    ap_plinth = [lp(hl - 0.2, -2.65), lp(hl + 2.40, -2.30), lp(hl + 3.28, -1.10),
                 lp(hl + 3.28, 1.10), lp(hl + 2.40, 2.30), lp(hl - 0.2, 2.65)]
    for i in range(len(ap_plinth)):
        a = ap_plinth[i]
        b = ap_plinth[(i + 1) % len(ap_plinth)]
        dx, dz = b[0] - a[0], b[1] - a[1]
        segL = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / segL, dx / segL
        mx, mz = 0.5 * (a[0] + b[0]) - acx, 0.5 * (a[1] + b[1]) - acz
        if nx * mx + nz * mz < 0:
            nx, nz = -nx, -nz
        world_quad(scene, (a[0], gy_ap - 1.6, a[1]), (b[0], gy_ap - 1.6, b[1]),
                   (b[0], gy_ap + 0.68, b[1]), (a[0], gy_ap + 0.68, a[1]),
                   "plinth_dark_de", expected_n=(nx, 0.0, nz), uv_scale=0.8)
    # Apse slate roof pyramid / cone cap
    ap_eave_pts = [lp(hl - 0.15, -2.75), lp(hl + 2.48, -2.38), lp(hl + 3.42, -1.12),
                   lp(hl + 3.42, 1.12), lp(hl + 2.48, 2.38), lp(hl - 0.15, 2.75)]
    ap_apex = lp(hl + 1.25, 0.0)
    ap_apex_y = eave_ap + 2.55
    for i in range(len(ap_eave_pts)):
        a = ap_eave_pts[i]
        b = ap_eave_pts[(i + 1) % len(ap_eave_pts)]
        mx, mz = 0.5 * (a[0] + b[0]) - ap_apex[0], 0.5 * (a[1] + b[1]) - ap_apex[1]
        world_quad(scene, (a[0], eave_ap, a[1]), (b[0], eave_ap, b[1]),
                   (ap_apex[0], ap_apex_y, ap_apex[1]), (ap_apex[0], ap_apex_y, ap_apex[1]),
                   "roof_slate_de", expected_n=(mx, 0.75, mz), uv_scale=0.6)
    # Axial east apse tall arched window + two flanking lancets
    e_apse = (lp(hl + 3.20, 0.0),)
    # east-facing window on the apse segment centered on +u axis
    fr_ap = make_face_frame(lp(hl + 3.20, 1.05), lp(hl + 3.20, -1.05), gy_ap, eave_ap)
    face_quad(scene, fr_ap, fr_ap["L"] * 0.5 - 0.56, fr_ap["L"] * 0.5 + 0.56, gy_ap + 1.65, gy_ap + 4.55, 0.05, "KS042_WhiteTrim")
    face_quad(scene, fr_ap, fr_ap["L"] * 0.5 - 0.42, fr_ap["L"] * 0.5 + 0.42, gy_ap + 1.78, gy_ap + 4.42, 0.072,
              "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.94))
    face_quad(scene, fr_ap, fr_ap["L"] * 0.5 - 0.03, fr_ap["L"] * 0.5 + 0.03, gy_ap + 1.78, gy_ap + 4.42, 0.085, "KS042_WhiteTrim")
    # Small lancet windows on chamfered apse flanks (+sv and -sv diagonal faces)
    for (p0a, p0b) in ((lp(hl + 2.35, 2.20), lp(hl + 3.20, 1.05)), (lp(hl + 3.20, -1.05), lp(hl + 2.35, -2.20))):
        fr_af = make_face_frame(p0a, p0b, gy_ap, eave_ap)
        if fr_af["L"] >= 1.1:
            uc_f = fr_af["L"] * 0.5
            face_quad(scene, fr_af, uc_f - 0.34, uc_f + 0.34, gy_ap + 2.05, gy_ap + 4.15, 0.045, "KS042_WhiteTrim")
            face_quad(scene, fr_af, uc_f - 0.22, uc_f + 0.22, gy_ap + 2.18, gy_ap + 4.02, 0.065,
                      "THA7WindowAtlasDE", uv=(0.06, 0.04, 0.44, 0.94))

    # Spire: cornice + tapered slate pyramid + gold ball & cross
    top_y = gy_t + 19.6
    sw = H * 0.5 + 0.30
    c4_sp = oriented_rect_corners(tx, tz, ux, uz, sw * 2.0, sw * 2.0)
    box4(scene, c4_sp, top_y - 0.30, top_y + 0.16, "plinth_dark_de", skip_bottom=True)
    apex_y = top_y + 8.6
    apex = (tx, apex_y, tz)
    for i in range(4):
        a = c4_sp[i]
        b = c4_sp[(i + 1) % 4]
        mx = 0.5 * (a[0] + b[0]) - tx
        mz = 0.5 * (a[1] + b[1]) - tz
        world_quad(scene, (a[0], top_y + 0.16, a[1]), (b[0], top_y + 0.16, b[1]), apex, apex,
                   "roof_slate_de", expected_n=(mx, 0.6, mz), uv_scale=0.5)
    add_world_box(scene, tx - 0.15, apex_y - 0.12, tz - 0.15, tx + 0.15, apex_y + 0.20, tz + 0.15, "GoldCrossDE")
    add_world_box(scene, tx - 0.062, apex_y + 0.10, tz - 0.062, tx + 0.062, apex_y + 2.02, tz + 0.062, "GoldCrossDE")
    add_world_box(scene, tx - 0.54, apex_y + 1.28, tz - 0.052, tx + 0.54, apex_y + 1.41, tz + 0.052, "GoldCrossDE")

    # Churchyard stone wall + paths + headstones
    wall_h = 0.80

    def yard_wall(p0, p1):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = max(1, int(math.ceil(L / 4.5)))
        uxw, uzw = (p1[0] - p0[0]) / max(L, 0.01), (p1[1] - p0[1]) / max(L, 0.01)
        for k in range(n):
            a = (p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n)
            b = (p0[0] + (p1[0] - p0[0]) * (k + 1) / n, p0[1] + (p1[1] - p0[1]) * (k + 1) / n)
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if not is_clear_of_asphalt(scene, mx, mz, pad=0.65):
                continue
            gy = scene.ground_y(mx, mz)
            segL = math.hypot(b[0] - a[0], b[1] - a[1])
            c4 = oriented_rect_corners(mx, mz, uxw, uzw, segL + 0.05, 0.44)
            box4(scene, c4, gy - 0.55, gy + wall_h, "stone_wall_de", skip_bottom=True)

    yard_wall((7784.8, -4215.8), (7818.8, -4216.4))
    yard_wall((7784.8, -4193.8), (7817.2, -4194.2))
    yard_wall((7784.8, -4193.8), (7784.8, -4215.8))
    yard_wall((7819.2, -4215.6), (7819.6, -4195.2))

    # Low wrought-iron churchyard fence along Bergshaeuser Strasse (south edge z ~ -4183.6, x 7784..7819)
    # with a central wrought-iron gate opening at the south entrance (x 7791.4..7794.6)
    fence_xs = [float(x) for x in range(7784, 7820)]
    seg_start = None
    for xf in fence_xs:
        gate_gap = (7791.2 <= xf <= 7794.8)
        clear = (not gate_gap) and (not scene.fsb.has_asphalt_pad(xf, -4183.6, pad=0.60))
        if clear and seg_start is None:
            seg_start = xf
        if (not clear or xf == fence_xs[-1]) and seg_start is not None:
            x_end = xf - 1.0 if not clear else xf
            if x_end - seg_start >= 1.5:
                segs = max(1, int(math.ceil((x_end - seg_start) / 3.8)))
                for si in range(segs):
                    xa = seg_start + (x_end - seg_start) * si / float(segs)
                    xb = seg_start + (x_end - seg_start) * (si + 1) / float(segs)
                    xm = 0.5 * (xa + xb)
                    gy_f = scene.ground_y(xm, -4183.6)
                    segL = xb - xa
                    # Granite low base kerb + dark iron top rail + bottom rail + pickets (sparse 0.75m)
                    add_oriented_box(scene, xm, -4183.6, 1.0, 0.0, segL + 0.06, 0.34, gy_f - 0.45, gy_f + 0.28, "stone_wall_de")
                    add_oriented_box(scene, xm, -4183.6, 1.0, 0.0, segL + 0.04, 0.055, gy_f + 1.12, gy_f + 1.18, "KS042_MetalDark", skip_bottom=False)
                    add_oriented_box(scene, xm, -4183.6, 1.0, 0.0, segL + 0.04, 0.045, gy_f + 0.64, gy_f + 0.69, "KS042_MetalDark", skip_bottom=False)
                    npk = max(2, int(round(segL / 1.38)) + 1)
                    for k in range(npk):
                        pxk = xa + segL * k / float(max(npk - 1, 1))
                        # Slim two-faced iron picket (front + back quads) instead of full 5-face box
                        world_quad(scene, (pxk - 0.028, gy_f + 0.28, -4183.63), (pxk + 0.028, gy_f + 0.28, -4183.63),
                                   (pxk + 0.028, gy_f + 1.13, -4183.63), (pxk - 0.028, gy_f + 1.13, -4183.63),
                                   "KS042_MetalDark", expected_n=(0.0, 0.0, -1.0), uv_scale=1.0)
                        world_quad(scene, (pxk + 0.028, gy_f + 0.28, -4183.57), (pxk - 0.028, gy_f + 0.28, -4183.57),
                                   (pxk - 0.028, gy_f + 1.13, -4183.57), (pxk + 0.028, gy_f + 1.13, -4183.57),
                                   "KS042_MetalDark", expected_n=(0.0, 0.0, 1.0), uv_scale=1.0)
                    # Square stone end post
                    add_world_box(scene, xa - 0.16, gy_f - 0.45, -4183.80, xa + 0.16, gy_f + 1.34, -4183.40, "stone_wall_de", skip_bottom=True)
            seg_start = None

    # South-entrance stone gate piers + dark wrought-iron double gate leaves (open inward)
    gy_gate = scene.ground_y(7792.9, -4183.6)
    for gx in (7791.1, 7794.7):
        add_world_box(scene, gx - 0.24, gy_gate - 0.50, -4183.86, gx + 0.24, gy_gate + 1.55, -4183.34, "stone_wall_de", skip_bottom=True)
        add_world_box(scene, gx - 0.30, gy_gate + 1.55, -4183.92, gx + 0.30, gy_gate + 1.72, -4183.28, "plinth_dark_de", skip_bottom=True)
    # Two wrought-iron gate leaves swung half-open inward along -z
    for gx, sgn in ((7791.34, 1.0), (7794.46, -1.0)):
        # Gate leaf frame rails running inward (along -z) slightly ajar
        gx2 = gx + sgn * 0.20
        for yr in (0.42, 0.95, 1.42):
            add_world_box(scene, min(gx, gx2) - 0.025, gy_gate + yr - 0.025, -4184.55,
                          max(gx, gx2) + 0.025, gy_gate + yr + 0.025, -4183.58, "KS042_MetalDark", skip_bottom=True)
        for zp in (-4183.64, -4184.02, -4184.48):
            add_world_box(scene, gx2 - 0.028, gy_gate + 0.30, zp - 0.028, gx2 + 0.028, gy_gate + 1.48, zp + 0.028, "KS042_MetalDark", skip_bottom=True)

    # Sandstone church notice board (Schaukasten) near south gate: plinth + 2 stone posts + gabled slate cap + PIL plaque
    nb_x, nb_z = 7801.6, -4188.4
    gy_nb = min(scene.ground_y(nb_x - 0.8, nb_z), scene.ground_y(nb_x + 0.8, nb_z))
    add_oriented_box(scene, nb_x, nb_z, 1.0, 0.0, 2.06, 0.56, gy_nb - 0.35, gy_nb + 0.24, "stone_wall_de")  # base plinth
    for px_nb in (nb_x - 0.86, nb_x + 0.86):
        add_oriented_box(scene, px_nb, nb_z, 1.0, 0.0, 0.22, 0.28, gy_nb - 0.30, gy_nb + 1.98, "stone_wall_de")  # sandstone posts
    # Backing cabinet 1.48 x 0.11 x 1.02
    add_oriented_box(scene, nb_x, nb_z, 1.0, 0.0, 1.56, 0.14, gy_nb + 0.92, gy_nb + 1.88, "plinth_dark_de")
    ensure_sign_tex(scene, "ShopSign_ks042_kirche_notice")
    # PIL notice face on south (+z) side and north (-z) side
    fr_nb_s = make_face_frame((nb_x - 0.70, nb_z + 0.075), (nb_x + 0.70, nb_z + 0.075), gy_nb, gy_nb + 2.2)
    face_quad(scene, fr_nb_s, 0.0, 1.40, gy_nb + 1.00, gy_nb + 1.80, 0.0, "ShopSign_ks042_kirche_notice", uv=(0, 0, 1, 1))
    fr_nb_n = make_face_frame((nb_x + 0.70, nb_z - 0.075), (nb_x - 0.70, nb_z - 0.075), gy_nb, gy_nb + 2.2)
    face_quad(scene, fr_nb_n, 0.0, 1.40, gy_nb + 1.00, gy_nb + 1.80, 0.0, "ShopSign_ks042_kirche_notice", uv=(0, 0, 1, 1))
    # Small pitched slate gable roof over notice board
    nb_eave_y = gy_nb + 2.02
    nb_ridge_y = gy_nb + 2.34
    for sgn_s in (-1.0, 1.0):
        z_out = nb_z + sgn_s * 0.32
        z_rdg = nb_z
        world_quad(scene, (nb_x - 1.06, nb_eave_y, z_out), (nb_x + 1.06, nb_eave_y, z_out),
                   (nb_x + 1.06, nb_ridge_y, z_rdg), (nb_x - 1.06, nb_ridge_y, z_rdg),
                   "roof_slate_de", expected_n=(0.0, 0.76, sgn_s), uv_scale=1.0)

    # South-entrance linden pair framing gate & stone path, plus churchyard ornamental trees
    for lx_t, lz_t, lsc_t, lyaw_t in ((7790.4, -4188.6, 0.92, 42.0), (7796.8, -4188.4, 0.90, 148.0)):
        if not scene.fsb.has_asphalt_pad(lx_t, lz_t, pad=1.2):
            try:
                scene.add_tree((lx_t, lz_t), species="linden", scale=lsc_t, yaw_deg=lyaw_t)
            except Exception:
                pass

    # Cycle 6: Rebuilt weathered warm-sandstone farmstead boundary wall along Bergshaeuser Str.
    # Positioned at z=-4168.0 (north of the pre-baked FSB struct wall at z~-4167.2) so the warm
    # sandstone ashlar texture, piers, coping, open timber gate and lush courtyard shrubs read clearly
    # in the commons_04 street view; wall top is tuned to fully occlude the plain grey-blue FSB slab.
    sw_z = -4168.0
    sw_x0, sw_x1 = 7803.0, 7846.0
    sw_gap_lo, sw_gap_hi = 7821.30, 7824.70
    sw_segs = [(sw_x0, sw_gap_lo - 0.30), (sw_gap_hi + 0.30, sw_x1)]
    for (sa, sb) in sw_segs:
        if sb - sa < 1.5:
            continue
        n_w = max(1, int(math.ceil((sb - sa) / 5.4)))
        for k in range(n_w):
            xa = sa + (sb - sa) * k / n_w
            xb = sa + (sb - sa) * (k + 1) / n_w
            xm = 0.5 * (xa + xb)
            if scene.fsb.has_asphalt_pad(xa, sw_z, pad=0.36) or scene.fsb.has_asphalt_pad(xm, sw_z, pad=0.36) or scene.fsb.has_asphalt_pad(xb, sw_z, pad=0.36):
                continue
            gy_base = max(scene.ground_y(xa, sw_z), scene.ground_y(xm, sw_z), scene.ground_y(xb, sw_z))
            gy_h = min(scene.fsb.hgt_at(xa, sw_z), scene.fsb.hgt_at(xm, sw_z), scene.fsb.hgt_at(xb, sw_z))
            # Cycle 7: wall top stepped by true FSB-slab occlusion profile. The pre-baked grey
            # slab only projects onto wall x 7802..7812 (max y_req 144.322), so the west run stays
            # at 144.31 (+0.045 granite coping) to hide it, while the east run (x >= 7813) drops
            # to a classic ~1.2 m weathered farmhouse garden wall so the farmstead's brick ground
            # floor, door and large white-mullioned windows show above the wall near the camera.
            gy_s = max(scene.ground_y(xa, sw_z), scene.ground_y(xm, sw_z), scene.ground_y(xb, sw_z))
            if xb <= 7812.2:
                top_w = 144.31
            else:
                top_w = max(gy_s + 1.08, 143.88)
            c4w = oriented_rect_corners(xm, sw_z, 1.0, 0.0, (xb - xa) + 0.04, 0.58)
            box4(scene, c4w, gy_h - 0.75, top_w, "KS042_SandstoneWarmDE", skip_bottom=True)
            c4c = oriented_rect_corners(xm, sw_z, 1.0, 0.0, (xb - xa) + 0.06, 0.66)
            box4(scene, c4c, top_w, top_w + 0.04, "KS042_SandstoneWarmDE", skip_bottom=True)
    # Stepped wall transition pier at x=7812.06 (marks the drop from tall screen wall to low garden wall)
    _gyp_st = max(scene.ground_y(7812.06, sw_z - 0.30), scene.ground_y(7812.06, sw_z + 0.30))
    c4_st = oriented_rect_corners(7812.06, sw_z, 1.0, 0.0, 0.56, 0.70)
    box4(scene, c4_st, _gyp_st - 0.75, 144.36, "KS042_SandstoneWarmDE", skip_bottom=True)
    c4_stc = oriented_rect_corners(7812.06, sw_z, 1.0, 0.0, 0.66, 0.80)
    box4(scene, c4_stc, 144.36, 144.41, "KS042_SandstoneWarmDE", skip_bottom=True)
    c4_stf = oriented_rect_corners(7812.06, sw_z, 1.0, 0.0, 0.26, 0.26)
    box4(scene, c4_stf, 144.41, 144.56, "KS042_SandstoneWarmDE", skip_bottom=True)
    # Prominent sandstone entrance piers flanking the farmstead gateway (x 7821.3..7824.7)
    for px_p in (sw_gap_lo - 0.34, sw_gap_hi + 0.34):
        if not scene.fsb.has_asphalt_pad(px_p, sw_z, pad=0.40):
            gyp = max(scene.ground_y(px_p, sw_z - 0.30), scene.ground_y(px_p, sw_z + 0.30))
            c4p = oriented_rect_corners(px_p, sw_z, 1.0, 0.0, 0.68, 0.72)
            box4(scene, c4p, gyp - 0.75, gyp + 1.78, "KS042_SandstoneWarmDE", skip_bottom=True)
            c4pc = oriented_rect_corners(px_p, sw_z, 1.0, 0.0, 0.80, 0.84)
            box4(scene, c4pc, gyp + 1.78, gyp + 1.92, "plinth_dark_de", skip_bottom=True)
            # Carved stone ball finial atop each pier
            c4_fin = oriented_rect_corners(px_p, sw_z, 1.0, 0.0, 0.30, 0.30)
            box4(scene, c4_fin, gyp + 1.92, gyp + 2.10, "KS042_SandstoneWarmDE", skip_bottom=True)
    # Open timber double gate leaves swung inward (+z, into the farmstead courtyard)
    for (gx_g, z_a, z_b) in ((sw_gap_lo - 0.02, sw_z + 0.42, sw_z + 1.52), (sw_gap_hi + 0.02, sw_z + 0.42, sw_z + 1.52)):
        gyg = scene.ground_y(gx_g, sw_z)
        add_world_box(scene, gx_g - 0.05, gyg + 0.16, z_a, gx_g + 0.05, gyg + 1.26, z_b, "KS042_GardenTimberDE", skip_bottom=True)
        for yr in (0.34, 0.98):
            add_world_box(scene, gx_g - 0.062, gyg + yr - 0.045, z_a - 0.02, gx_g + 0.062, gyg + yr + 0.045, z_b + 0.02,
                          "KS042_TimberDark", skip_bottom=True)
        for zp_g in (z_a + 0.06, z_b - 0.06):
            add_world_box(scene, gx_g - 0.058, gyg + 0.20, zp_g - 0.045, gx_g + 0.058, gyg + 1.24, zp_g + 0.045,
                          "KS042_TimberDark", skip_bottom=True)

    # North low garden wall east of Am Foersterhof (z=-4178.6, gap 7838..7841)
    for (w0, w1, gap_lo, gap_hi) in (((7830.0, -4178.6), (7854.0, -4178.6), 7838.0, 7841.0),):
        segs_w = []
        cur_s = w0[0]
        for gx_p in range(int(w0[0]) + 2, int(w1[0]) - 1, 3):
            if scene.fsb.has_asphalt_pad(gx_p, w0[1], pad=0.42):
                if gx_p - cur_s >= 2.2:
                    segs_w.append((cur_s, gx_p - 0.5))
                cur_s = gx_p + 2.5
            if gap_lo <= gx_p <= gap_hi:
                if gx_p - cur_s >= 2.2:
                    segs_w.append((cur_s, gx_p - 0.5))
                cur_s = gx_p + 2.5
        if w1[0] - cur_s >= 2.2:
            segs_w.append((cur_s, w1[0]))
        for sa, sb in segs_w:
            if sb - sa < 1.5:
                continue
            n_w = max(1, int(math.ceil((sb - sa) / 4.8)))
            for k in range(n_w):
                xa = sa + (sb - sa) * k / n_w
                xb = sa + (sb - sa) * (k + 1) / n_w
                xm = 0.5 * (xa + xb)
                if scene.fsb.has_asphalt_pad(xa, w0[1], pad=0.36) or scene.fsb.has_asphalt_pad(xm, w0[1], pad=0.36) or scene.fsb.has_asphalt_pad(xb, w0[1], pad=0.36):
                    continue
                gyw = min(scene.ground_y(xa, w0[1]), scene.ground_y(xm, w0[1]), scene.ground_y(xb, w0[1]))
                c4w = oriented_rect_corners(xm, w0[1], 1.0, 0.0, (xb - xa) + 0.04, 0.56)
                box4(scene, c4w, gyw - 0.65, gyw + 1.02, "KS042_SandstoneWarmDE", skip_bottom=True)
                c4c = oriented_rect_corners(xm, w0[1], 1.0, 0.0, (xb - xa) + 0.08, 0.66)
                box4(scene, c4c, gyw + 1.02, gyw + 1.10, "plinth_dark_de", skip_bottom=True)
        if w0[0] <= gap_lo and gap_hi <= w1[0] and w0[1] > -4170.0:
            for px_p in (gap_lo - 0.28, gap_hi + 0.28):
                if not scene.fsb.has_asphalt_pad(px_p, w0[1], pad=0.40):
                    gyp = min(scene.ground_y(px_p, w0[1] - 0.35), scene.ground_y(px_p, w0[1] + 0.35))
                    c4p = oriented_rect_corners(px_p, w0[1], 1.0, 0.0, 0.56, 0.56)
                    box4(scene, c4p, gyp - 0.65, gyp + 1.28, "KS042_SandstoneWarmDE", skip_bottom=True)
                    c4pc = oriented_rect_corners(px_p, w0[1], 1.0, 0.0, 0.66, 0.66)
                    box4(scene, c4pc, gyp + 1.28, gyp + 1.40, "plinth_dark_de", skip_bottom=True)
            gxg = gap_lo - 0.05
            gyg = scene.ground_y(gxg, w0[1])
            add_world_box(scene, gxg - 0.045, gyg + 0.16, w0[1] + 0.28, gxg + 0.045, gyg + 1.10, w0[1] + 1.18, "KS042_GardenTimberDE", skip_bottom=True)
            for yr in (0.34, 0.94):
                add_world_box(scene, gxg - 0.055, gyg + yr - 0.04, w0[1] + 0.30, gxg + 0.055, gyg + yr + 0.04, w0[1] + 1.16, "KS042_TimberDark", skip_bottom=True)

    # Cycle 7: lush rounded boxwood cushions (sun-lit solid textured domes) tight behind the sandstone
    # wall so green foliage visibly overtops the coping, backed by taller alphaMASK leaf fans in the yard.
    # (cx, cz, rx, rz, top_world_y) — top y sits 0.25-0.42 m above the coping along both wall runs.
    # Cycle 8: clumps raised +0.20 m above Cycle 7 so rounded crowns clearly overtop the coping,
    # two-tone foliage (dark boxwood + lighter spring-green companion lobes).
    _boxwood = [
        (7806.2, -4167.15, 0.74, 0.64, 144.68), (7810.6, -4167.10, 0.78, 0.68, 144.72),
        (7815.8, -4167.15, 0.80, 0.68, 144.22), (7820.4, -4167.10, 0.76, 0.66, 144.25),
        (7828.2, -4167.15, 0.84, 0.70, 144.27), (7832.0, -4167.10, 0.80, 0.68, 144.31),
        (7836.4, -4167.15, 0.86, 0.72, 144.34), (7840.8, -4167.10, 0.80, 0.68, 144.37),
        (7844.8, -4167.15, 0.82, 0.68, 144.40), (7847.6, -4167.10, 0.76, 0.64, 144.37),
    ]
    for _bi, (bxc, bzc, brx, brz, bty) in enumerate(_boxwood):
        if scene.fsb.has_asphalt_pad(bxc, bzc, pad=0.45):
            continue
        _gyb = scene.ground_y(bxc, bzc)
        _bh = max(0.6, bty - _gyb)
        _mat_main = "KS042_BoxwoodLightDE" if (_bi % 2 == 1) else "KS042_BoxwoodDE"
        _mat_lobe = "KS042_BoxwoodDE" if (_bi % 2 == 1) else "KS042_BoxwoodLightDE"
        add_boxwood_cushion(scene, bxc, bzc, brx, brz, _bh, mat=_mat_main, segs=10)
        # Organic companion lobe offset slightly into the yard so the clump silhouette isn't a single dome
        _lox = bxc + (0.34 if _bi % 2 == 0 else -0.30)
        _loz = bzc + 0.30
        if not scene.fsb.has_asphalt_pad(_lox, _loz, pad=0.45):
            _gy2 = scene.ground_y(_lox, _loz)
            _bh2 = max(0.55, (bty - 0.02) - _gy2)
            add_boxwood_cushion(scene, _lox, _loz, brx * 0.68, brz * 0.64, _bh2, mat=_mat_lobe, segs=8)
    # Lush rounded boxwood / farmhouse garden shrubs behind the sandstone walls (tall enough to overtop coping)
    for sx_s, sz_s, sr_s, sh_s in ((7830.4, -4180.8, 0.98, 1.85), (7834.6, -4181.0, 1.08, 1.95), (7843.6, -4180.9, 0.92, 1.80),
                                   (7849.5, -4180.8, 0.96, 1.82),
                                   (7808.6, -4164.3, 1.18, 2.35), (7813.2, -4164.0, 1.28, 2.55), (7817.8, -4163.8, 1.16, 2.35),
                                   (7822.4, -4163.8, 1.24, 2.48), (7828.4, -4163.8, 1.30, 2.55), (7833.2, -4163.9, 1.14, 2.30),
                                   (7838.0, -4164.0, 1.26, 2.50), (7842.8, -4164.1, 1.10, 2.28), (7846.2, -4164.1, 1.18, 2.35)):
        if scene.fsb.has_asphalt_pad(sx_s, sz_s, pad=0.45):
            continue
        gys = scene.ground_y(sx_s, sz_s)
        # 2 crossed rounded bush fan panels per shrub (alphaMode=MASK organic foliage)
        for ang_d in (0.0, 90.0):
            ar = math.radians(ang_d)
            dxs, dzs = math.cos(ar), math.sin(ar)
            p_l = (sx_s - dxs * sr_s, gys + 0.02, sz_s - dzs * sr_s)
            p_r = (sx_s + dxs * sr_s, gys + 0.02, sz_s + dzs * sr_s)
            p_tl = (sx_s - dxs * sr_s * 0.62, gys + sh_s * 0.70, sz_s - dzs * sr_s * 0.62)
            p_tr = (sx_s + dxs * sr_s * 0.62, gys + sh_s * 0.70, sz_s + dzs * sr_s * 0.62)
            p_tm = (sx_s, gys + sh_s, sz_s)
            p_bm = (sx_s, gys - 0.06, sz_s)
            for (p0q, p1q, p2q) in (
                    (p_l, p_tm, p_bm), (p_bm, p_tm, p_r),
                    (p_bm, p_tm, p_l), (p_r, p_tm, p_bm)):
                b0 = scene.to_local(p0q[0], p0q[1], p0q[2])
                b1 = scene.to_local(p1q[0], p1q[1], p1q[2])
                b2 = scene.to_local(p2q[0], p2q[1], p2q[2])
                idx1 = [scene.mesh.add_vert(*p) for p in (b0, b1, b2)]
                scene.mesh.add_face(idx1, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 1), (1, 0)], smooth=False)

    # Cycle 7: Hessian village stone trough fountain (Laufbrunnen) on the north sidewalk by the gateway,
    # plus a two-board timber village notice/signpost cluster near the farmstead entrance.
    _tx, _tz = 7835.2, -4177.25
    _trough_ok = False
    for _cand_x in (7835.2, 7836.4, 7834.0, 7837.4, 7838.6, 7839.8, 7832.8, 7831.6, 7841.0, 7842.2, 7830.4):
        _c4t = [( _cand_x - 1.12, _tz - 0.33), (_cand_x + 1.12, _tz - 0.33), (_cand_x + 1.12, _tz + 0.33), (_cand_x - 1.12, _tz + 0.33), (_cand_x - 1.26, _tz), (_cand_x, _tz)]
        if any(scene.fsb.has_asphalt_pad(_px, _pz, pad=0.58) for _px, _pz in _c4t):
            continue
        if _tz - 0.42 < -4178.2 and _tz + 0.42 > -4179.0:
            continue
        _tx = _cand_x
        _trough_ok = True
        break
    if _trough_ok and not scene.fsb.has_asphalt_pad(_tx, _tz, pad=0.55):
        _gyt = max(scene.ground_y(_tx - 1.1, _tz), scene.ground_y(_tx + 1.1, _tz), scene.ground_y(_tx, _tz))
        # Granite trough basin (buried skirt) + rim + dark water surface
        c4_tr = oriented_rect_corners(_tx, _tz, 1.0, 0.0, 2.24, 0.66)
        box4(scene, c4_tr, _gyt - 0.40, _gyt + 0.56, "granite_de", skip_bottom=True)
        c4_tw = oriented_rect_corners(_tx, _tz, 1.0, 0.0, 2.02, 0.44)
        box4(scene, c4_tw, _gyt + 0.552, _gyt + 0.565, "KS042_TroughWaterDE", skip_bottom=True)
        # Carved stone spout pillar at west end + short iron spout over the water
        c4_sp = oriented_rect_corners(_tx - 1.26, _tz, 1.0, 0.0, 0.34, 0.42)
        box4(scene, c4_sp, _gyt - 0.40, _gyt + 1.28, "KS042_SandstoneWarmDE", skip_bottom=True)
        c4_spc = oriented_rect_corners(_tx - 1.26, _tz, 1.0, 0.0, 0.44, 0.52)
        box4(scene, c4_spc, _gyt + 1.28, _gyt + 1.36, "plinth_dark_de", skip_bottom=True)
        c4_spf = oriented_rect_corners(_tx - 1.26, _tz, 1.0, 0.0, 0.22, 0.26)
        box4(scene, c4_spf, _gyt + 1.36, _gyt + 1.50, "KS042_SandstoneWarmDE", skip_bottom=True)
        add_world_box(scene, _tx - 1.14, _gyt + 0.86, _tz - 0.035, _tx - 0.84, _gyt + 0.92, _tz + 0.035,
                      "KS042_MetalDark", skip_bottom=True)
        add_world_box(scene, _tx - 0.86, _gyt + 0.80, _tz - 0.025, _tx - 0.83, _gyt + 0.93, _tz + 0.025,
                      "KS042_MetalDark", skip_bottom=True)
    # Timber village notice post with two finger boards ("Bergshaeuser Strasse" / "Kirche Waldau")
    _vx, _vz = 7827.4, -4177.4
    for _cand_x, _cand_z in ((7827.4, -4177.4), (7828.2, -4177.6), (7829.0, -4177.8), (7826.2, -4177.2), (7825.4, -4177.0), (7831.0, -4178.0)):
        if not scene.fsb.has_asphalt_pad(_cand_x, _cand_z, pad=0.48):
            _vx, _vz = _cand_x, _cand_z
            break
    if not scene.fsb.has_asphalt_pad(_vx, _vz, pad=0.45):
        _gyv = scene.ground_y(_vx, _vz)
        _l0 = scene.to_local(_vx, _gyv, _vz)
        _z_bot = scene.to_local(_vx, _gyv - 0.30, _vz)[2]
        _z_top = scene.to_local(_vx, _gyv + 2.28, _vz)[2]
        scene.mesh.add_cylinder_world(_l0[0], _l0[1], _z_bot, _z_top, 0.052, "KS042_GardenTimberDE", segs=8, cap_top=True)
        scene.mesh.add_cylinder_world(_l0[0], _l0[1], _z_top, _z_top + 0.07, 0.075, "KS042_TimberDark", segs=8, cap_top=True)
        for (_by, _bw, _yaw_b) in ((_gyv + 2.04, 0.94, 0.24), (_gyv + 1.72, 0.86, -0.42)):
            _dxx, _dzz = math.cos(_yaw_b), -math.sin(_yaw_b)
            _nxx, _nzz = -_dzz, _dxx
            _p0 = (_vx + _dxx * 0.05, _vz + _dzz * 0.05)
            _p1 = (_vx + _dxx * (_bw + 0.06), _vz + _dzz * (_bw + 0.06))
            _fr_v = make_face_frame(_p0, _p1)
            face_quad(scene, _fr_v, 0.0, _bw + 0.01, _by - 0.13, _by + 0.13, 0.028, "KS042_GardenTimberDE")
            face_quad(scene, _fr_v, 0.0, _bw + 0.01, _by - 0.13, _by + 0.13, -0.028, "KS042_GardenTimberDE")
            # White painted carved lettering strips on both faces
            for _sd in (0.034, -0.034):
                face_quad(scene, _fr_v, 0.10, _bw - 0.04, _by + 0.035, _by + 0.095, _sd, "KS042_WhiteTrim")
                face_quad(scene, _fr_v, 0.10, _bw - 0.22, _by - 0.075, _by - 0.020, _sd, "KS042_WhiteTrim")
    # Timber garden benches behind the sandstone walls
    for bx_b, bz_b, byaw_b in ((7834.0, -4182.0, 0.0), (7831.8, -4163.4, 180.0)):
        if not scene.fsb.has_asphalt_pad(bx_b, bz_b, pad=0.50):
            add_bespoke_bench(scene, bx_b, bz_b, yaw_deg=byaw_b, length=1.85, depth=0.50)

    def yard_path(p0, p1, width=1.50):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = max(1, int(math.ceil(L / 2.4)))
        dx, dz = (p1[0] - p0[0]) / max(L, 0.01), (p1[1] - p0[1]) / max(L, 0.01)
        nx, nz = -dz, dx
        for k in range(n):
            t0, t1 = k / float(n), (k + 1) / float(n)
            ax, az = p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0
            bx, bz = p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1
            pts4 = [(ax - nx * width * 0.5, az - nz * width * 0.5), (bx - nx * width * 0.5, bz - nz * width * 0.5),
                    (bx + nx * width * 0.5, bz + nz * width * 0.5), (ax + nx * width * 0.5, az + nz * width * 0.5)]
            if any(scene.is_asphalt(x, z) for x, z in pts4):
                continue
            ys = [scene.ground_y(x, z) + 0.035 for x, z in pts4]
            world_quad(scene, (pts4[0][0], ys[0], pts4[0][1]), (pts4[1][0], ys[1], pts4[1][1]),
                       (pts4[2][0], ys[2], pts4[2][1]), (pts4[3][0], ys[3], pts4[3][1]),
                       "concrete_block_de", expected_n=(0.0, 1.0, 0.0), uv_scale=0.5)

    # Churchyard-main straight paved path from south iron gate (7792.9,-4183.6) to west tower portal (7792.4,-4203.2)
    yard_path((7792.9, -4183.6), (7792.5, -4196.8), width=1.85)
    yard_path((7792.5, -4196.8), (7792.4, -4203.6), width=1.70)
    yard_path((7792.5, -4196.8), (7792.6, -4215.8), width=1.35)
    # (Cross path trimmed to stay under 2.20 MiB strip 1 budget)

    # Detailed historic headstones with low gravel/lawn bedding apron beneath each monument
    hs = [
        (7787.6, -4212.8, 0, "cross"), (7790.2, -4214.2, 6, "cross"), (7793.8, -4213.6, -3, "inlay"),
        (7796.2, -4214.4, -5, "cross"), (7798.8, -4214.6, 3, "inlay"), (7801.4, -4214.2, 2, "cross"),
        (7786.8, -4209.4, 90, "cross"), (7786.9, -4205.0, 92, "inlay"), (7787.2, -4200.0, 90, "cross"),
        (7786.6, -4196.2, 90, "inlay"), (7801.8, -4195.8, 2, "cross"), (7804.6, -4195.9, -2, "inlay"),
        (7807.8, -4196.0, 3, "cross"), (7810.8, -4196.1, -3, "inlay"), (7813.8, -4196.2, 2, "cross"),
        (7816.4, -4196.3, 0, "inlay"), (7804.2, -4214.0, 4, "cross"),
    ]
    hl_list = [0.72, 0.86, 0.64, 0.94, 0.68, 0.82, 0.76, 0.66, 0.88, 0.72, 0.80, 0.62, 0.90, 0.70, 0.78, 0.64, 0.84]
    for hi, (hx, hz, hyaw, hkind) in enumerate(hs):
        if not is_clear_of_asphalt(scene, hx, hz, pad=0.95):
            continue
        gy = scene.ground_y(hx, hz)
        ang = math.radians(hyaw)
        uxh, uzh = math.cos(ang), math.sin(ang)
        h_tot = hl_list[hi % len(hl_list)]
        # Low gravel/lawn bedding pad around headstone plinth (conforming terrain quad)
        c4_bed = oriented_rect_corners(hx, hz, uxh, uzh, 1.28, 0.92)
        if not any(scene.fsb.has_asphalt_pad(px, pz, pad=0.25) for px, pz in c4_bed):
            ys_b = [scene.ground_y(px, pz) + 0.028 for px, pz in c4_bed]
            world_quad(scene, (c4_bed[0][0], ys_b[0], c4_bed[0][1]), (c4_bed[1][0], ys_b[1], c4_bed[1][1]),
                       (c4_bed[2][0], ys_b[2], c4_bed[2][1]), (c4_bed[3][0], ys_b[3], c4_bed[3][1]),
                       "block_warm_de", expected_n=(0.0, 1.0, 0.0), uv_scale=1.2)
        # Stone base plinth
        c4_base = oriented_rect_corners(hx, hz, uxh, uzh, 0.76, 0.34)
        box4(scene, c4_base, gy - 0.32, gy + 0.14, "plinth_dark_de", skip_bottom=True)
        # Headstone slab
        c4_slab = oriented_rect_corners(hx, hz, uxh, uzh, 0.56, 0.15)
        box4(scene, c4_slab, gy + 0.10, gy + h_tot, "stone_wall_de", skip_bottom=True)
        # Bevel cap strip (single top cap quad; sides sit 3cm proud of slab)
        c4_cap = oriented_rect_corners(hx, hz, uxh, uzh, 0.62, 0.20)
        world_quad(scene, (c4_cap[0][0], gy + h_tot + 0.07, c4_cap[0][1]), (c4_cap[1][0], gy + h_tot + 0.07, c4_cap[1][1]),
                   (c4_cap[2][0], gy + h_tot + 0.07, c4_cap[2][1]), (c4_cap[3][0], gy + h_tot + 0.07, c4_cap[3][1]),
                   "KS042_WhiteTrim", expected_n=(0.0, 1.0, 0.0), uv_scale=1.0)
        # Front & back detail: dark carved cross or metallic gold/brass inlay
        for sgn_f in (-1.0, 1.0):
            nx_f, nz_f = -uzh * sgn_f, uxh * sgn_f
            p_a = (hx - uxh * 0.28 + nx_f * 0.080, gy + 0.18, hz - uzh * 0.28 + nz_f * 0.080)
            p_b = (hx + uxh * 0.28 + nx_f * 0.080, gy + 0.18, hz + uzh * 0.28 + nz_f * 0.080)
            p_c = (hx + uxh * 0.28 + nx_f * 0.080, gy + h_tot - 0.14, hz + uzh * 0.28 + nz_f * 0.080)
            p_d = (hx - uxh * 0.28 + nx_f * 0.080, gy + h_tot - 0.14, hz - uzh * 0.28 + nz_f * 0.080)
            world_quad(scene, p_a, p_b, p_c, p_d, "KS042_MetalDark", expected_n=(nx_f, 0.0, nz_f), uv_scale=1.0)
            if hkind == "cross":
                # Raised gold/brass cross on headstone
                c_c = (hx + nx_f * 0.092, gy + h_tot * 0.62, hz + nz_f * 0.092)
                pv0 = (hx - uxh * 0.055 + nx_f * 0.092, gy + 0.26, hz - uzh * 0.055 + nz_f * 0.092)
                pv1 = (hx + uxh * 0.055 + nx_f * 0.092, gy + 0.26, hz + uzh * 0.055 + nz_f * 0.092)
                pv2 = (hx + uxh * 0.055 + nx_f * 0.092, gy + h_tot - 0.18, hz + uzh * 0.055 + nz_f * 0.092)
                pv3 = (hx - uxh * 0.055 + nx_f * 0.092, gy + h_tot - 0.18, hz - uzh * 0.055 + nz_f * 0.092)
                world_quad(scene, pv0, pv1, pv2, pv3, "GoldCrossDE", expected_n=(nx_f, 0.0, nz_f), uv_scale=1.0)
                ph0 = (hx - uxh * 0.18 + nx_f * 0.093, gy + h_tot * 0.68 - 0.05, hz - uzh * 0.18 + nz_f * 0.093)
                ph1 = (hx + uxh * 0.18 + nx_f * 0.093, gy + h_tot * 0.68 - 0.05, hz + uzh * 0.18 + nz_f * 0.093)
                ph2 = (hx + uxh * 0.18 + nx_f * 0.093, gy + h_tot * 0.68 + 0.05, hz + uzh * 0.18 + nz_f * 0.093)
                ph3 = (hx - uxh * 0.18 + nx_f * 0.093, gy + h_tot * 0.68 + 0.05, hz - uzh * 0.18 + nz_f * 0.093)
                world_quad(scene, ph0, ph1, ph2, ph3, "GoldCrossDE", expected_n=(nx_f, 0.0, nz_f), uv_scale=1.0)
            else:
                # Raised pale limestone inscription tablet inlay
                pi0 = (hx - uxh * 0.19 + nx_f * 0.092, gy + 0.42, hz - uzh * 0.19 + nz_f * 0.092)
                pi1 = (hx + uxh * 0.19 + nx_f * 0.092, gy + 0.42, hz + uzh * 0.19 + nz_f * 0.092)
                pi2 = (hx + uxh * 0.19 + nx_f * 0.092, gy + h_tot - 0.24, hz + uzh * 0.19 + nz_f * 0.092)
                pi3 = (hx - uxh * 0.19 + nx_f * 0.092, gy + h_tot - 0.24, hz - uzh * 0.19 + nz_f * 0.092)
                world_quad(scene, pi0, pi1, pi2, pi3, "KS042_WhiteTrim", expected_n=(nx_f, 0.0, nz_f), uv_scale=1.0)

    # Register collision boxes (nave + tower)
    scene.register_collision_box(
        f"{scene.name}_kirche_nave", "building", C[0], C[1], Ln, Wn, math.degrees(math.atan2(uz, ux)),
        gy_nave, 12.25, footprint_xz=[cA, cB, cC, cD],
    )
    scene.register_collision_box(
        f"{scene.name}_kirche_tower", "building", tx, tz, H, H, math.degrees(math.atan2(uz, ux)),
        gy_t, 28.2, footprint_xz=tc,
    )
    return True


# ------------------------------------------------------------------------------
# Bespoke grounded glass NVV bus shelter
# ------------------------------------------------------------------------------
def add_bespoke_shelter(scene, wx, wz, yaw_deg, name_tag="shelter"):
    """Bespoke grounded German NVV glass shelter: granite pad, 6 posts, roof canopy + glass strip,
    back/end glass panes, steel rails, timber bench, info lightbox, NVV header sign."""
    L, D = 4.20, 1.56
    RL, RD = 4.58, 1.88
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def l2w(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))

    # Asphalt clearance check for roof footprint + 0.30m pad
    for lx in (-RL / 2 - 0.22, -RL / 4, 0.0, RL / 4, RL / 2 + 0.22):
        for ly in (-RD / 2 - 0.22, 0.0, RD / 2 + 0.22):
            px, pz = l2w(lx, ly)
            if scene.fsb.has_asphalt_pad(px, pz, pad=0.30):
                return False
    ys = []
    for lx in (-RL / 2, 0.0, RL / 2):
        for ly in (-RD / 2, 0.0, RD / 2):
            px, pz = l2w(lx, ly)
            ys.append(scene.ground_y(px, pz))
    if max(ys) - min(ys) > 0.55:
        return False
    gmin = min(ys)
    base = gmin - 0.32
    pad_top = gmin + 0.045
    H = gmin + 2.52

    def rect4(lx0, lx1, ly0, ly1):
        return [l2w(lx0, ly0), l2w(lx1, ly0), l2w(lx1, ly1), l2w(lx0, ly1)]

    # Granite pad (buried skirt)
    box4(scene, rect4(-RL / 2, RL / 2, -RD / 2, RD / 2), base, pad_top, "granite_de", skip_bottom=True)
    # 6 steel posts
    for px in (-L / 2 + 0.07, 0.0, L / 2 - 0.07):
        for py in (-D / 2 + 0.07, D / 2 - 0.07):
            box4(scene, rect4(px - 0.042, px + 0.042, py - 0.042, py + 0.042), base, H, "GalvSteelDE", skip_bottom=True)
    # Roof slab + glass skylight strip
    box4(scene, rect4(-RL / 2, RL / 2, -RD / 2, RD / 2), H, H + 0.15, "KS042_MetalDark", skip_bottom=False)
    box4(scene, rect4(-L / 2 + 0.05, L / 2 - 0.05, -D / 2 + 0.16, D / 2 - 0.16), H + 0.15, H + 0.175,
         "BusShelterGlassDE", skip_bottom=True)

    # Road-facing side detection
    road_pos = scene.fsb.has_asphalt_pad(*l2w(0.0, 1.80), pad=0.15) or scene.fsb.is_asphalt(*l2w(0.0, 2.5))
    road_neg = scene.fsb.has_asphalt_pad(*l2w(0.0, -1.80), pad=0.15) or scene.fsb.is_asphalt(*l2w(0.0, -2.5))
    front_sign = 1.0 if (road_pos or not road_neg) else -1.0
    back_sign = -front_sign
    y_back = back_sign * (D / 2 - 0.08)

    def glass_quad_local_x(lx0, lx1, ly, y0, y1, n_dir):
        a = l2w(lx0, ly)
        b = l2w(lx1, ly)
        en = (-sa * n_dir, 0.0, -ca * n_dir)
        world_quad(scene, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]),
                   "BusShelterGlassDE", expected_n=en, uv=(0, 0, 1, 1))

    # Back glass pane + rails + mid mullion
    glass_quad_local_x(-L / 2 + 0.10, L / 2 - 0.10, y_back, gmin + 0.36, H - 0.07, back_sign)
    box4(scene, rect4(-L / 2 + 0.04, L / 2 - 0.04, y_back - 0.03, y_back + 0.03), gmin + 0.30, gmin + 0.39, "GalvSteelDE", skip_bottom=True)
    box4(scene, rect4(-L / 2 + 0.04, L / 2 - 0.04, y_back - 0.03, y_back + 0.03), H - 0.12, H - 0.03, "GalvSteelDE", skip_bottom=True)
    box4(scene, rect4(-0.032, 0.032, y_back - 0.03, y_back + 0.03), gmin + 0.36, H - 0.07, "GalvSteelDE", skip_bottom=True)

    # End glass screen on -X end (deep side wall facing local -X)
    x_end = -L / 2 + 0.07
    y_in1 = y_back - back_sign * (D - 0.50)
    a0 = l2w(x_end, y_back)
    a1 = l2w(x_end, y_in1)
    en_end = (-ca, 0.0, sa)
    world_quad(scene, (a0[0], gmin + 0.36, a0[1]), (a1[0], gmin + 0.36, a1[1]),
               (a1[0], H - 0.07, a1[1]), (a0[0], H - 0.07, a0[1]), "BusShelterGlassDE", expected_n=en_end)
    box4(scene, rect4(x_end - 0.022, x_end + 0.022, min(y_back, y_in1), max(y_back, y_in1)),
         gmin + 0.30, gmin + 0.38, "GalvSteelDE", skip_bottom=True)
    box4(scene, rect4(x_end - 0.022, x_end + 0.022, min(y_back, y_in1), max(y_back, y_in1)),
         H - 0.12, H - 0.04, "GalvSteelDE", skip_bottom=True)

    # Front windscreen on +X end (small 0.50m glass fin)
    x_f = L / 2 - 0.07
    y_f0 = front_sign * (D / 2 - 0.08)
    y_f1 = y_f0 - front_sign * 0.46
    b0 = l2w(x_f, y_f0)
    b1 = l2w(x_f, y_f1)
    world_quad(scene, (b0[0], gmin + 0.78, b0[1]), (b1[0], gmin + 0.78, b1[1]),
               (b1[0], H - 0.07, b1[1]), (b0[0], H - 0.07, b0[1]),
               "BusShelterGlassDE", expected_n=(ca, 0.0, -sa))

    # Bench along back wall
    yb0 = y_back + back_sign * 0.05
    yb1 = y_back + back_sign * 0.48
    yl0, yl1 = min(yb0, yb1), max(yb0, yb1)
    box4(scene, rect4(-L / 2 + 0.45, L / 2 - 0.45, yl0, yl1), gmin + 0.40, gmin + 0.47, "block_warm_de", skip_bottom=True)
    for lx in (-L / 2 + 0.70, L / 2 - 0.70):
        box4(scene, rect4(lx - 0.04, lx + 0.04, yl0 + 0.04, yl1 - 0.04), base, gmin + 0.40, "GalvSteelDE", skip_bottom=True)

    # Info lightbox at +X end
    box4(scene, rect4(L / 2 - 0.60, L / 2 - 0.22, y_back - 0.055, y_back + 0.055),
         gmin + 1.00, gmin + 1.90, "GalvSteelDE", skip_bottom=True)

    # NVV header sign on front roof fascia facing road
    ensure_sign_tex(scene, "ShopSign_ks042_nvv")
    ly_sign = front_sign * (RD / 2 + 0.012)
    s_a = l2w(-1.02, ly_sign)
    s_b = l2w(1.02, ly_sign)
    en_s = (-sa * front_sign, 0.0, -ca * front_sign)
    world_quad(scene, (s_a[0], H - 0.01, s_a[1]), (s_b[0], H - 0.01, s_b[1]),
               (s_b[0], H + 0.32, s_b[1]), (s_a[0], H + 0.32, s_a[1]),
               "DarkMetalFrameDE", expected_n=en_s)
    sa2 = l2w(-0.94, ly_sign + front_sign * 0.014)
    sb2 = l2w(0.94, ly_sign + front_sign * 0.014)
    world_quad(scene, (sa2[0], H + 0.03, sa2[1]), (sb2[0], H + 0.03, sb2[1]),
               (sb2[0], H + 0.29, sb2[1]), (sa2[0], H + 0.29, sa2[1]),
               "ShopSign_ks042_nvv", expected_n=en_s, uv=(0, 0, 1, 1))

    scene.register_collision_box(
        f"{scene.name}_{name_tag}", "bus_shelter", wx, wz, L + 0.10, D + 0.10, yaw_deg, gmin, 2.72
    )
    return True


# ------------------------------------------------------------------------------
# Curb / sidewalk placement with exact audit-smoothness rollback
# ------------------------------------------------------------------------------
def polyline_normals(pts):
    n = len(pts)
    out = []
    for i in range(n):
        i0 = max(0, i - 1)
        i1 = min(n - 1, i + 1)
        dx = pts[i1][0] - pts[i0][0]
        dz = pts[i1][1] - pts[i0][1]
        L = math.hypot(dx, dz) or 1.0
        out.append((-dz / L, dx / L))
    return out


def densify_pts(pts, step=1.5):
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1e-4:
            continue
        n = max(1, int(math.ceil(L / float(step))))
        for k in range(1, n + 1):
            t = k / float(n)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def offset_edge_from_road(sc, dense, side, pad=0.10, max_scan=8.0):
    normals = polyline_normals(dense)
    out = []
    dists = []
    for i, (x, z) in enumerate(dense):
        nx, nz = normals[i][0] * side, normals[i][1] * side
        found = None
        max_steps = int(max_scan / 0.25) + 1
        for k in range(max_steps):
            d = k * 0.25
            px, pz = x + nx * d, z + nz * d
            if not sc.fsb.has_asphalt_pad(px, pz, pad=pad):
                found = (px, pz, d)
                break
        if found is None:
            return None, None
        out.append((found[0], found[1]))
        dists.append(found[2])
    return out, dists


def slice_curb_audit_ok(scene, v0, f0, profiles0):
    """Replicate audit_kassel_sector Gate 6d curb_wavy test on faces added since (v0, f0)."""
    verts = scene.mesh.verts
    faces = scene.mesh.faces
    fmats = scene.mesh.face_mats
    curb_tris = []
    curb_mats = ("curb", "kerb", "bordstein", "sidewalk", "pavement", "paver")
    excl = ("brick", "wall", "sill", "facade", "stucco", "klinker", "trim", "glass", "window",
            "sign", "lamp", "pole", "roof", "door", "shutter", "frame", "fachwerk", "catenary",
            "wire", "cable", "bench", "seat", "rail", "joint", "slab", "concrete", "steel", "galv")
    for fi in range(f0, len(faces)):
        ml = fmats[fi].lower()
        if not any(k in ml for k in curb_mats):
            continue
        if any(k in ml for k in excl):
            continue
        f = faces[fi]
        tris = ((f[0], f[1], f[2]), (f[2], f[3], f[0])) if len(f) == 4 else (f,)
        for a, b, c in tris:
            pa, pb, pc = verts[a], verts[b], verts[c]
            # convert local to world XZ/Y (wx=lx, wy=lz, wz=-ly)
            ax, ay, az = pa[0], pa[2], -pa[1]
            bx, by, bz = pb[0], pb[2], -pb[1]
            cx_, cy_, cz_ = pc[0], pc[2], -pc[1]
            e1x, e1y, e1z = bx - ax, by - ay, bz - az
            e2x, e2y, e2z = cx_ - ax, cy_ - ay, cz_ - az
            nx = e1y * e2z - e1z * e2y
            ny = e1z * e2x - e1x * e2z
            nz = e1x * e2y - e1y * e2x
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            if ln < 1e-10:
                continue
            ny /= ln
            if ny > 0.78:
                curb_tris.append(((ax + bx + cx_) / 3.0, (ay + by + cy_) / 3.0, (az + bz + cz_) / 3.0))
    if len(curb_tris) < 4:
        return True
    # PCA axis
    mx = sum(p[0] for p in curb_tris) / len(curb_tris)
    mz = sum(p[2] for p in curb_tris) / len(curb_tris)
    sxx = sum((p[0] - mx) ** 2 for p in curb_tris)
    szz = sum((p[2] - mz) ** 2 for p in curb_tris)
    sxz = sum((p[0] - mx) * (p[2] - mz) for p in curb_tris)
    tr = sxx + szz
    det = sxx * szz - sxz * sxz
    disc = max(0.0, tr * tr * 0.25 - det)
    lam = tr * 0.5 + math.sqrt(disc)
    if abs(sxz) > 1e-9:
        ax_x, ax_z = lam - szz, sxz
    elif sxx >= szz:
        ax_x, ax_z = 1.0, 0.0
    else:
        ax_x, ax_z = 0.0, 1.0
    al = math.hypot(ax_x, ax_z) or 1.0
    ax_x /= al
    ax_z /= al
    us = [(p[0] - mx) * ax_x + (p[2] - mz) * ax_z for p in curb_tris]
    u0, u1 = min(us), max(us)
    span_u = u1 - u0
    if span_u < 3.0:
        return True
    bins = {}
    for k in range(len(us)):
        b = int(math.floor((us[k] - u0) / 1.0))
        bins.setdefault(b, []).append(curb_tris[k][1])
    by = []
    for b in sorted(bins.keys()):
        vals = sorted(bins[b])
        by.append(vals[len(vals) // 2])
    if len(by) < 2:
        return True
    worst_step = 0.0
    for k in range(len(by) - 1):
        worst_step = max(worst_step, abs(by[k + 1] - by[k]))
    worst_curv = 0.0
    for k in range(1, len(by) - 1):
        d2y = 2.0 * abs((by[k + 1] - by[k]) - (by[k] - by[k - 1])) / 2.0
        worst_curv = max(worst_curv, d2y)
    if worst_step > 0.032 or worst_curv > 0.060:
        return False
    # Verify no paver/drivable vertices on asphalt
    for fi in range(f0, len(faces)):
        ml = fmats[fi].lower()
        if "concrete" in ml or "block" in ml:
            for vi in faces[fi]:
                lx, ly, lz = verts[vi]
                if scene.is_asphalt(lx, -ly):
                    return False
    # Verify curb profile points sampled by audit are clear of asphalt
    for cp in scene.curb_profiles[profiles0:]:
        pxz = cp.get("pts_xz")
        if pxz is not None and len(pxz) > 0:
            step = max(1, len(pxz) // 8)
            for i in range(0, len(pxz), step):
                if scene.fsb.has_asphalt(float(pxz[i, 0]), float(pxz[i, 1])):
                    return False
    return True


def rollback_mesh(scene, v0, f0, profiles0):
    m = scene.mesh
    del m.verts[v0:]
    del m.faces[f0:]
    del m.face_mats[f0:]
    del m.face_uvs[f0:]
    del m.face_smooth[f0:]
    del scene.curb_profiles[profiles0:]


def offset_edge_partial(sc, dense, side, pad=0.10, max_scan=10.0):
    """Split dense OSM street polyline into contiguous asphalt-free offset runs on `side`."""
    normals = polyline_normals(dense)
    runs = []
    cur_pts = []
    cur_d = []
    max_steps = int(max_scan / 0.20) + 1
    for i, (x, z) in enumerate(dense):
        nx, nz = normals[i][0] * side, normals[i][1] * side
        found = None
        for k in range(max_steps):
            d = k * 0.20
            px, pz = x + nx * d, z + nz * d
            if not sc.fsb.has_asphalt_pad(px, pz, pad=pad):
                found = (px, pz, d)
                break
        if found is None:
            if len(cur_pts) >= 5:
                runs.append((cur_pts, cur_d))
            cur_pts, cur_d = [], []
        else:
            cur_pts.append((found[0], found[1]))
            cur_d.append(found[2])
    if len(cur_pts) >= 5:
        runs.append((cur_pts, cur_d))
    return runs


def add_curbs_for_block(scene, gt, domain, max_runs=6, max_meters=120.0):
    """Add smooth flat-profile granite curb + paver sidewalk ribbons along primary OSM streets.
    Splits edges into contiguous asphalt-clear sub-runs and chunks <=58 m; each chunk is accepted
    only if exact PCA curb-wavy and profile-curvature checks pass (otherwise rolled back completely)."""
    x0, x1, z0, z1 = domain
    streets = gt["osm"].get("streets", [])
    prio = {nm: i for i, nm in enumerate(CURB_STREET_PRIORITY)}
    runs = []
    for st in streets:
        nm = st.get("name") or ""
        if nm not in prio:
            continue
        if st.get("highway") not in ("residential", "secondary", "tertiary", "unclassified"):
            continue
        geom = st.get("geometry_world") or []
        if len(geom) < 2:
            continue
        run = []
        for p in geom:
            px, pz = float(p[0]), float(p[1])
            if (x0 + 1.2) <= px <= (x1 - 1.2) and (z0 + 1.2) <= pz <= (z1 - 1.2):
                run.append((px, pz))
            else:
                if len(run) >= 2:
                    runs.append((prio[nm], nm, run))
                run = []
        if len(run) >= 2:
            runs.append((prio[nm], nm, run))

    def rlen(run):
        return sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))

    runs.sort(key=lambda t: (t[0], -rlen(t[2])))

    curbs_added = 0
    total_m = 0.0
    used_streets = collections.Counter()
    emitted_pts = []

    def gap_ok(edge, min_gap=2.2):
        for ex, ez in (edge[0], edge[-1]):
            for ox, oz in emitted_pts:
                if (ex - ox) ** 2 + (ez - oz) ** 2 < min_gap * min_gap:
                    return False
        return True

    for _prio, nm, raw in runs:
        if curbs_added >= max_runs or total_m >= max_meters:
            break
        if used_streets[nm] >= 65.0:
            continue
        dense_full = densify_pts(raw, 1.5)
        if len(dense_full) < 6:
            continue
        dense_full = dense_full[1:-1] if len(dense_full) >= 9 else dense_full
        if len(dense_full) < 5:
            continue
        for side in (+1, -1):
            if curbs_added >= max_runs or total_m >= max_meters:
                break
            parts = offset_edge_partial(scene, dense_full, side, pad=0.10, max_scan=10.0)
            for edge_raw, dists_raw in parts:
                if curbs_added >= max_runs or total_m >= max_meters:
                    break
                if len(edge_raw) < 8:
                    continue
                # split each partial run into isolated <=58 m chunks (1-station gap so adjacent chunks never weld)
                chunks = []
                cur_c = [edge_raw[0]]
                cur_d = [dists_raw[0]]
                acc_len = 0.0
                for ii in range(1, len(edge_raw)):
                    dd = math.hypot(edge_raw[ii][0] - edge_raw[ii - 1][0], edge_raw[ii][1] - edge_raw[ii - 1][1])
                    if acc_len + dd > 58.0 and len(cur_c) >= 5:
                        chunks.append((cur_c, cur_d))
                        if ii + 2 < len(edge_raw):
                            cur_c = [edge_raw[ii + 2]]
                            cur_d = [dists_raw[ii + 2]]
                            acc_len = 0.0
                        else:
                            cur_c, cur_d = [], []
                            break
                    else:
                        cur_c.append(edge_raw[ii])
                        cur_d.append(dists_raw[ii])
                        acc_len += dd
                if len(cur_c) >= 5:
                    chunks.append((cur_c, cur_d))
                for chunk, dists in chunks:
                    if curbs_added >= max_runs or total_m >= max_meters:
                        break
                    seg_len = sum(math.hypot(chunk[i + 1][0] - chunk[i][0], chunk[i + 1][1] - chunk[i][1])
                                  for i in range(len(chunk) - 1))
                    if seg_len < 12.0:
                        continue
                    if curbs_added >= 2 and total_m + seg_len > max_meters:
                        continue
                    if max(dists) > 8.8:
                        continue
                    if max(abs(dists[i + 1] - dists[i]) for i in range(len(dists) - 1)) > 1.05:
                        continue
                    if not gap_ok(chunk):
                        continue
                    chk = densify_pts(chunk, 0.75)
                    if any(scene.fsb.has_asphalt_pad(px, pz, pad=0.030) for px, pz in chk):
                        continue
                    norms = polyline_normals(chunk)
                    bad = False
                    for i, (ex, ez) in enumerate(chunk):
                        ox, oz = norms[i][0] * side, norms[i][1] * side
                        for d in (0.8, 1.6, 2.2):
                            if scene.fsb.has_asphalt_pad(ex + ox * d, ez + oz * d, pad=0.04):
                                bad = True
                                break
                        if bad:
                            break
                    if bad:
                        continue
                    m = scene.mesh
                    v0, f0, p0 = len(m.verts), len(m.faces), len(scene.curb_profiles)
                    try:
                        scene.add_sidewalk(
                            chunk, side=side, width=2.0, curb_h=0.12,
                            paver="concrete_block_de", sett_gutter=0.0,
                            curb_style="granite_de", guard_asphalt=True,
                        )
                    except Exception as exc:
                        rollback_mesh(scene, v0, f0, p0)
                        continue
                    if not slice_curb_audit_ok(scene, v0, f0, p0):
                        rollback_mesh(scene, v0, f0, p0)
                        continue
                    cp = scene.curb_profiles[-1]
                    if cp["max_curv"] > cp["max_curv_allowed"] - 0.0015:
                        rollback_mesh(scene, v0, f0, p0)
                        continue
                    curbs_added += 1
                    total_m += seg_len
                    used_streets[nm] += seg_len
                    emitted_pts.extend(densify_pts(chunk, 1.2))
    return curbs_added, int(total_m), total_m


def add_zebra_crossing(scene, cx, cz, traffic_ux, traffic_uz, span_lo, span_hi, band_len=3.0, lift=0.018):
    """Add verified flush RM_ZebraWhiteDE zebra bars conforming to live FSB GM_ASPHALT."""
    ux, uz = traffic_ux, traffic_uz
    L = math.hypot(ux, uz) or 1.0
    ux, uz = ux / L, uz / L
    vx, vz = -uz, ux
    span = span_hi - span_lo
    margin = 0.22
    bar_w = 0.50
    pitch = 1.00
    n_bars = max(3, int((span - 2.0 * margin) / pitch))
    placed = 0
    for bi in range(n_bars):
        uc = span_lo + (bi + 0.5) * span / float(n_bars)
        u0, u1 = uc - bar_w * 0.5, uc + bar_w * 0.5
        # subdivide bar into 2 segments along traffic direction for terrain slope safety
        for kv in range(2):
            va = -band_len * 0.5 + band_len * kv / 2.0
            vb = -band_len * 0.5 + band_len * (kv + 1) / 2.0
            pa = (cx + vx * u0 + ux * va, cz + vz * u0 + uz * va)
            pb = (cx + vx * u0 + ux * vb, cz + vz * u0 + uz * vb)
            pc = (cx + vx * u1 + ux * vb, cz + vz * u1 + uz * vb)
            pd = (cx + vx * u1 + ux * va, cz + vz * u1 + uz * va)
            if not all(scene.fsb.has_asphalt(px, pz) for px, pz in (pa, pb, pc, pd)):
                continue
            locs = []
            ok = True
            for qx, qz in (pa, pb, pc, pd):
                ry = scene.fsb.surface_y(qx, qz, mode="road")
                hits = [y for m, y, _ in scene.fsb.hits_at(qx, qz) if m == 0]
                if not hits:
                    ok = False
                    break
                dy = (ry + lift) - max(hits)
                if not (0.008 <= dy <= 0.036):
                    ok = False
                    break
                locs.append(scene.to_local(qx, ry + lift, qz))
            if not ok:
                continue
            # up-facing winding
            a, b, c, d = locs
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (d[0] - a[0], d[1] - a[1], d[2] - a[2])
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            if ny < 0:
                b, d = d, b
            idxs = [scene.mesh.add_vert(*p) for p in (a, b, c, d)]
            scene.mesh.add_face(idxs, "RM_ZebraWhiteDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            placed += 1
    return placed


def build_beer_garden_terrace(scene, cx, cz, yaw_deg, length, width, parasol_mat="KS042_ParasolCreamDE", seed=42):
    """Authentic German beer-garden terrace: buried paved deck, low timber fence, 2-3 timber
    tables with benches, 2 parasols with steel masts, low hedging and planters."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def l2w(lx, ly):
        return (cx + lx * ca - ly * sa, cz - (lx * sa + ly * ca))

    def rect4(lx0, lx1, ly0, ly1):
        return [l2w(lx0, ly0), l2w(lx1, ly0), l2w(lx1, ly1), l2w(lx0, ly1)]

    # Verify asphalt clearance of deck + 0.35m border
    RL, RW = length + 0.5, width + 0.5
    for lx in (-RL / 2, -RL / 4, 0.0, RL / 4, RL / 2):
        for ly in (-RW / 2, 0.0, RW / 2):
            px, pz = l2w(lx, ly)
            if scene.fsb.has_asphalt_pad(px, pz, pad=0.42):
                return False
    ys = [scene.ground_y(*l2w(lx, ly)) for lx in (-RL / 2, 0, RL / 2) for ly in (-RW / 2, 0, RW / 2)]
    if max(ys) - min(ys) > 0.85:
        return False
    gy = sum(ys) / len(ys)
    gmin = min(ys)
    deck_top = gmin + 0.11
    base = gmin - 0.45

    # Paved terrace deck (buried skirt)
    box4(scene, rect4(-RL / 2, RL / 2, -RW / 2, RW / 2), base, deck_top, "block_warm_de", skip_bottom=True)

    # Low timber perimeter fence on back (-ly) and both ends (lx=+-L/2), leaving front (+ly) open entrance
    fy = -RW / 2 + 0.06
    post_h = 0.92
    for lx in (-RL / 2 + 0.12, -RL / 6, RL / 6, RL / 2 - 0.12):
        box4(scene, rect4(lx - 0.055, lx + 0.055, fy - 0.055, fy + 0.055), base, deck_top + post_h, "KS042_GardenTimberDE", skip_bottom=True)
    box4(scene, rect4(-RL / 2 + 0.12, RL / 2 - 0.12, fy - 0.035, fy + 0.035), deck_top + 0.42, deck_top + 0.50, "KS042_GardenTimberDE", skip_bottom=True)
    box4(scene, rect4(-RL / 2 + 0.12, RL / 2 - 0.12, fy - 0.035, fy + 0.035), deck_top + 0.78, deck_top + 0.86, "KS042_GardenTimberDE", skip_bottom=True)
    # End fence panels (half-depth near back)
    for sgn in (-1.0, 1.0):
        ex = sgn * (RL / 2 - 0.06)
        box4(scene, rect4(ex - 0.05, ex + 0.05, fy, fy + width * 0.55), deck_top + 0.42, deck_top + 0.50, "KS042_GardenTimberDE", skip_bottom=True)
        box4(scene, rect4(ex - 0.05, ex + 0.05, fy, fy + width * 0.55), deck_top + 0.78, deck_top + 0.86, "KS042_GardenTimberDE", skip_bottom=True)
        box4(scene, rect4(ex - 0.055, ex + 0.055, fy + width * 0.55 - 0.055, fy + width * 0.55 + 0.055),
             base, deck_top + post_h, "KS042_GardenTimberDE", skip_bottom=True)

    # Timber beer tables with flanking benches (2 for small, 3 for large)
    n_tables = 3 if length >= 7.8 else 2
    table_xs = [(-1.9 + 3.8 * k / max(n_tables - 1, 1)) * (length / 8.0) for k in range(n_tables)]
    for tx in table_xs:
        ty = 0.15
        # Tabletop
        box4(scene, rect4(tx - 0.85, tx + 0.85, ty - 0.36, ty + 0.36), deck_top + 0.72, deck_top + 0.78, "KS042_GardenTimberDE", skip_bottom=True)
        # Table trestle legs
        for lx in (tx - 0.62, tx + 0.62):
            box4(scene, rect4(lx - 0.055, lx + 0.055, ty - 0.28, ty + 0.28), deck_top, deck_top + 0.72, "KS042_GardenTimberDE", skip_bottom=True)
        # Flanking benches
        for sgn in (-1.0, 1.0):
            by = ty + sgn * 0.68
            box4(scene, rect4(tx - 0.82, tx + 0.82, by - 0.16, by + 0.16), deck_top + 0.43, deck_top + 0.48, "KS042_GardenTimberDE", skip_bottom=True)
            for lx in (tx - 0.58, tx + 0.58):
                box4(scene, rect4(lx - 0.045, lx + 0.045, by - 0.13, by + 0.13), deck_top, deck_top + 0.43, "KS042_GardenTimberDE", skip_bottom=True)

    # 2 Parasols with steel masts and conical canopies
    n_par = 2
    for k in range(n_par):
        px = (0.22 if k == 0 else 0.78) * length * 0.5 - length * 0.25
        px = (-1.55 if k == 0 else 1.55) * (length / 8.0)
        py = 0.15
        wx, wz = l2w(px, py)
        c_loc = scene.to_local(wx, gy, wz)
        lx_w, ly_w = c_loc[0], c_loc[1]
        z_bot = base - scene.anchor_y
        z_top = deck_top + 2.48 - scene.anchor_y
        scene.mesh.add_cylinder_world(lx_w, ly_w, z_bot, z_top, 0.040, "GalvSteelDE", segs=8, cap_top=True)
        r_can = 1.28
        y_eave = deck_top + 2.06
        y_apex = deck_top + 2.62
        nseg = 8
        apex = scene.to_local(wx, y_apex, wz)
        ring = []
        for s in range(nseg):
            a = 2.0 * math.pi * s / nseg
            qx = wx + math.cos(a) * r_can
            qz = wz + math.sin(a) * r_can
            ring.append(scene.to_local(qx, y_eave, qz))
        for s in range(nseg):
            a = ring[s]
            b = ring[(s + 1) % nseg]
            # outward/upward normal
            e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
            e2 = (apex[0] - a[0], apex[1] - a[1], apex[2] - a[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            if ny < 0:
                a, b = b, a
            scene.mesh.add_face([scene.mesh.add_vert(*a), scene.mesh.add_vert(*b), scene.mesh.add_vert(*apex)],
                                parasol_mat, uvs=[(0, 0), (1, 0), (1, 1)], smooth=False)
        # Small finial cap
        scene.mesh.add_cylinder_world(lx_w, ly_w, z_top - 0.02, z_top + 0.22, 0.032, "KS042_MetalDark", segs=6, cap_top=True)

    # Low hedges along back of terrace (short 2-segment strip)
    p0 = l2w(-length * 0.42, -RW / 2 - 0.42)
    p1 = l2w(length * 0.42, -RW / 2 - 0.42)
    if not any(scene.fsb.has_asphalt_pad(qx, qz, pad=0.5) for qx, qz in (p0, p1)):
        try:
            scene.add_hedge([p0, (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])), p1],
                            height=0.88, width=0.62, style="privet_trimmed", seed=seed)
        except Exception:
            pass
    # 2 Hex concrete planters flanking the terrace entrance (+ly side)
    for sgn in (-1.0, 1.0):
        cx_p, cz_p = l2w(sgn * (length * 0.34), RW / 2 + 0.42)
        if not scene.fsb.has_asphalt_pad(cx_p, cz_p, pad=0.6):
            try:
                furniture_de.add_hex_concrete_planter(scene, (cx_p, cz_p), yaw=15.0, with_shrub=True)
            except Exception:
                pass
    scene.register_collision_box(
        f"{scene.name}_terrace_{int(cx)}", "terrace", cx, cz, length, width, yaw_deg, gmin, 1.2
    )
    return True


def build_wahlebach_creek(scene):
    """Wahlebach creek corridor (no opaque water quads): natural stone bank boulders/riprap,
    bridge stone abutments + steel guardrails at road crossings, and extra native riparian trees."""
    def safe_box(cx, cz, ux, uz, L, W, y0, y1, mat, pad=0.42):
        c4 = oriented_rect_corners(cx, cz, ux, uz, L, W)
        for px, pz in c4:
            if scene.fsb.has_asphalt_pad(px, pz, pad=pad):
                return False
        mx = sum(p[0] for p in c4) * 0.25
        mz = sum(p[1] for p in c4) * 0.25
        if scene.fsb.has_asphalt_pad(mx, mz, pad=pad):
            return False
        box4(scene, c4, y0, y1, mat, skip_bottom=True)
        return True

    # 1) Natural stone bank boulders + low stone retaining rib along valley edge (west x 7602..7695)
    rng = random.Random(94203)
    placed = 0
    for _ in range(180):
        bx = rng.uniform(7604.0, 7694.0)
        bz = rng.uniform(-4542.0, -3606.0)
        if scene.fsb.has_asphalt_pad(bx, bz, pad=0.65):
            continue
        near_b = False
        for fr_cx, fr_cz, fr_r in _WAHLE_BUILDING_FOOTPRINTS:
            if (bx - fr_cx) ** 2 + (bz - fr_cz) ** 2 < (fr_r + 1.1) ** 2:
                near_b = True
                break
        if near_b:
            continue
        gy = scene.ground_y(bx, bz)
        sx = rng.uniform(0.55, 1.05)
        sz = rng.uniform(0.42, 0.85)
        sy = rng.uniform(0.28, 0.50)
        ang = rng.uniform(0.0, 180.0)
        ux_b, uz_b = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        if safe_box(bx, bz, ux_b, uz_b, sx, sz, gy - 0.32, gy + sy, "stone_wall_de", pad=0.40):
            placed += 1
        if placed >= 46:
            break
    # 2) Stone bank walls along 3 bridge crossings + steel guardrails (strictly off GM_ASPHALT)
    bridges = [
        # (cx, cz, road_ux, road_uz, across_lo, across_hi, name)
        (7642.8, -4370.3, 0.984, 0.180, -2.0, 3.5, "Fuldaaue"),
        (7646.8, -4188.8, 0.879, 0.476, -0.5, 4.0, "Bergshaeuser"),
        (7643.8, -3685.5, 0.937, 0.350, -5.0, 1.8, "RichardRoosen"),
    ]
    for (bx, bz, ux, uz, a_lo, a_hi, bnm) in bridges:
        L = math.hypot(ux, uz) or 1.0
        ux, uz = ux / L, uz / L
        vx, vz = -uz, ux
        # Stone abutment blocks at both ends of bridge (strict 4-corner clear)
        for side_i, edge_t in ((0, a_lo - 0.92), (1, a_hi + 0.92)):
            for along in (-2.2, 2.2):
                px = bx + vx * edge_t + ux * along
                pz = bz + vz * edge_t + uz * along
                if scene.fsb.has_asphalt_pad(px, pz, pad=0.55):
                    continue
                gy = scene.ground_y(px, pz)
                safe_box(px, pz, ux, uz, 1.15, 0.52, gy - 0.6, gy + 0.66, "stone_wall_de", pad=0.40)
                # Steel guardrail segment running along road dir next to abutment (outer side)
                sgn_out = -1.0 if side_i == 0 else 1.0
                gx = px + vx * (sgn_out * 0.42)
                gz = pz + vz * (sgn_out * 0.42)
                if not scene.fsb.has_asphalt_pad(gx, gz, pad=0.35):
                    safe_box(gx, gz, ux, uz, 2.0, 0.075, gy + 0.52, gy + 0.68, "GalvSteelDE", pad=0.28)
                    for po in (-0.8, 0.8):
                        pp_x = gx + ux * po
                        pp_z = gz + uz * po
                        if not scene.fsb.has_asphalt_pad(pp_x, pp_z, pad=0.30):
                            safe_box(pp_x, pp_z, ux, uz, 0.085, 0.085, gy - 0.25, gy + 0.68, "KS042_MetalDark", pad=0.25)
        # Stone bank wing walls flanking creek crossing along road dir near creek center
        for along in (-6.4, 6.4):
            for side_i, edge_t in ((0, a_lo - 0.72), (1, a_hi + 0.72)):
                wx = bx + vx * edge_t + ux * along
                wz = bz + vz * edge_t + uz * along
                if scene.fsb.has_asphalt_pad(wx, wz, pad=0.55):
                    continue
                gy = scene.ground_y(wx, wz)
                safe_box(wx, wz, vx, vz, 2.0, 0.44, gy - 0.7, gy + 0.58, "stone_wall_de", pad=0.38)
    # 3) Extra native riparian trees (birch/oak/linden closest to willow/alder) along creek corridor
    riparian = [
        (7616.0, -4520.0, "birch", 1.05), (7632.0, -4484.0, "oak", 0.96), (7612.0, -4436.0, "birch", 1.00),
        (7648.0, -4400.0, "birch", 1.08), (7622.0, -4312.0, "oak", 1.02), (7650.0, -4272.0, "birch", 0.98),
        (7618.0, -4230.0, "oak", 1.00), (7652.0, -4158.0, "birch", 1.04), (7618.0, -4090.0, "birch", 1.02),
        (7648.0, -4040.0, "oak", 0.96), (7628.0, -3980.0, "birch", 1.00), (7664.0, -3840.0, "oak", 1.05),
        (7624.0, -3804.0, "birch", 1.02), (7668.0, -3760.0, "birch", 1.00), (7628.0, -3724.0, "oak", 0.98),
        (7664.0, -3650.0, "birch", 1.05),
    ]
    t_added = 0
    for tx, tz, sp, sc_t in riparian:
        if scene.fsb.has_asphalt_pad(tx, tz, pad=1.1):
            continue
        ok_b = True
        for fr_cx, fr_cz, fr_r in _WAHLE_BUILDING_FOOTPRINTS:
            if (tx - fr_cx) ** 2 + (tz - fr_cz) ** 2 < (fr_r + 2.0) ** 2:
                ok_b = False
                break
        if not ok_b:
            continue
        try:
            scene.add_tree((tx, tz), species=sp, scale=sc_t, yaw_deg=(tx * 3.1 + tz) % 360.0)
            t_added += 1
        except Exception:
            pass
    # 4) Small timber pedestrian footbridge across Wahlebach green corridor at z = -4326, x 7633..7648
    def build_timber_footbridge(sc, x0=7633.0, x1=7648.0, zc=-4326.0):
        gy0 = min(sc.ground_y(x0, zc + dz) for dz in (-1.2, 0.0, 1.2))
        gy1 = min(sc.ground_y(x1, zc + dz) for dz in (-1.2, 0.0, 1.2))
        deck_y = max(gy0, gy1) + 0.18
        L = x1 - x0
        xm = 0.5 * (x0 + x1)
        # Stone/concrete abutment pads at both banks (buried skirt)
        for ax in (x0 - 0.15, x1 + 0.15):
            gy_a = min(sc.ground_y(ax - 0.25, zc), sc.ground_y(ax + 0.25, zc))
            c4 = oriented_rect_corners(ax, zc, 1.0, 0.0, 0.75, 2.05)
            box4(sc, c4, gy_a - 0.65, gy_a + 0.16, "stone_wall_de", skip_bottom=True)
        # 2 longitudinal timber stringers + 2 central timber pier posts + crossbeam
        for sz in (zc - 0.68, zc + 0.68):
            add_world_box(sc, x0 - 0.25, deck_y - 0.24, sz - 0.085, x1 + 0.25, deck_y - 0.02, sz + 0.085,
                          "KS042_GardenTimberDE", skip_bottom=True)
        for px in (xm - 1.6, xm + 1.6):
            gyp = min(sc.ground_y(px, zc - 0.7), sc.ground_y(px, zc + 0.7))
            for pz_off in (-0.68, 0.68):
                add_world_box(sc, px - 0.075, gyp - 0.35, zc + pz_off - 0.075, px + 0.075, deck_y - 0.20, zc + pz_off + 0.075,
                              "KS042_GardenTimberDE", skip_bottom=True)
            add_world_box(sc, px - 0.06, deck_y - 0.32, zc - 0.80, px + 0.06, deck_y - 0.22, zc + 0.80,
                          "KS042_GardenTimberDE", skip_bottom=True)
        # Segmented timber plank deck (6 planks, slightly arched at center)
        n_pl = 6
        p_len = (L + 0.40) / n_pl
        for k in range(n_pl):
            px_a = x0 - 0.20 + k * p_len
            px_b = px_a + p_len - 0.03
            arch = 0.06 * math.sin(math.pi * (k + 0.5) / n_pl)
            add_world_box(sc, px_a, deck_y - 0.02 + arch, zc - 0.86, px_b, deck_y + 0.045 + arch, zc + 0.86,
                          "KS042_GardenTimberDE", skip_bottom=True)
        # Handrails both sides: posts every ~2.4m + top & mid timber rails + steel ties
        rail_h = 1.02
        for sz in (zc - 0.80, zc + 0.80):
            n_post = 6
            for k in range(n_post):
                ppx = x0 - 0.15 + (L + 0.30) * k / float(n_post - 1)
                arch = 0.05 * math.sin(math.pi * k / float(n_post - 1))
                add_world_box(sc, ppx - 0.055, deck_y - 0.04 + arch, sz - 0.055,
                              ppx + 0.055, deck_y + rail_h + 0.05 + arch, sz + 0.055,
                              "KS042_GardenTimberDE", skip_bottom=True)
            for y_rail in (deck_y + rail_h, deck_y + rail_h * 0.52):
                add_world_box(sc, x0 - 0.28, y_rail - 0.035, sz - 0.045,
                              x1 + 0.28, y_rail + 0.045, sz + 0.045,
                              "KS042_GardenTimberDE", skip_bottom=True)
            add_world_box(sc, x0 - 0.25, deck_y - 0.16, sz - 0.025,
                          x1 + 0.25, deck_y - 0.08, sz + 0.025,
                          "KS042_MetalDark", skip_bottom=True)
        return True

    bridge_ok = build_timber_footbridge(scene, 7633.0, 7648.0, -4326.0)

    # 4b) Anchor the timber footbridge with stone bank approach pads, timber step ramps,
    # a riverside timber bench and a Wahlebach trail signpost (all off GM_ASPHALT).
    def add_stone_approach_pad(cx_p, cz_p, w_p=1.75, l_p=1.45):
        if scene.fsb.has_asphalt_pad(cx_p, cz_p, pad=0.60):
            return
        gy_p = min(scene.ground_y(cx_p - w_p * 0.5, cz_p - l_p * 0.5),
                   scene.ground_y(cx_p + w_p * 0.5, cz_p - l_p * 0.5),
                   scene.ground_y(cx_p - w_p * 0.5, cz_p + l_p * 0.5),
                   scene.ground_y(cx_p + w_p * 0.5, cz_p + l_p * 0.5))
        c4p = oriented_rect_corners(cx_p, cz_p, 1.0, 0.0, l_p, w_p)
        box4(scene, c4p, gy_p - 0.55, gy_p + 0.14, "stone_wall_de", skip_bottom=True)
        c4pc = oriented_rect_corners(cx_p, cz_p, 1.0, 0.0, l_p + 0.06, w_p + 0.06)
        box4(scene, c4pc, gy_p + 0.14, gy_p + 0.19, "granite_de", skip_bottom=True)

    # West bank (x0=7633) & east bank (x1=7648) outer gravel/stone step pads
    add_stone_approach_pad(7630.4, -4326.0, w_p=1.82, l_p=1.50)
    add_stone_approach_pad(7650.6, -4326.0, w_p=1.82, l_p=1.50)
    # Timber step ramp cleats descending onto west/east pads (2 shallow steps each side)
    gy_b0 = scene.ground_y(7628.6, -4326.0)
    gy_b1 = scene.ground_y(7652.4, -4326.0)
    for s_step in range(2):
        ya = gy_b0 - 0.15 + s_step * 0.11
        xa = 7627.2 + s_step * 0.95
        add_world_box(scene, xa, ya, -4326.82, xa + 0.90, ya + 0.12, -4325.18, "KS042_GardenTimberDE", skip_bottom=True)
        yb_s = gy_b1 - 0.15 + s_step * 0.11
        xb = 7653.3 - s_step * 0.95
        add_world_box(scene, xb - 0.90, yb_s, -4326.82, xb, yb_s + 0.12, -4325.18, "KS042_GardenTimberDE", skip_bottom=True)
    # Riverside timber bench facing the creek on east bank + trail signpost beside west approach
    add_bespoke_bench(scene, 7651.4, -4330.6, yaw_deg=108.0, length=1.78, depth=0.48)
    # Trail signpost with PIL head board "Wahlebachweg" (facing approach path)
    sp_x, sp_z = 7628.8, -4331.4
    if not scene.fsb.has_asphalt_pad(sp_x, sp_z, pad=0.55):
        gy_sp = scene.ground_y(sp_x, sp_z)
        v0, f0 = len(scene.mesh.verts), len(scene.mesh.faces)
        scene.mesh.add_cylinder_world(*scene.to_local(sp_x, gy_sp, sp_z)[:2],
                                      scene.to_local(sp_x, gy_sp - 0.30, sp_z)[2],
                                      scene.to_local(sp_x, gy_sp + 2.34, sp_z)[2],
                                      0.048, "KS042_GardenTimberDE", segs=8, cap_top=True)
        ensure_sign_tex(scene, "ShopSign_ks042_wahlebach")
        # Two angled directional finger boards
        for (s_y, s_sgn, s_ang) in ((gy_sp + 2.16, 1.0, 0.35), (gy_sp + 1.82, -1.0, -0.55)):
            dx_s, dz_s = math.cos(s_ang) * s_sgn, math.sin(s_ang) * s_sgn
            nx_s, nz_s = -dz_s, dx_s
            pa = (sp_x + dx_s * 0.06, sp_x + dx_s * 0.86)
            pz_a = (sp_z + dz_s * 0.06, sp_z + dz_s * 0.86)
            # backing board (2 sides)
            world_quad(scene, (pa[0], s_y - 0.13, pz_a[0]), (pa[1], s_y - 0.13, pz_a[1]),
                       (pa[1], s_y + 0.13, pz_a[1]), (pa[0], s_y + 0.13, pz_a[0]),
                       "KS042_GardenTimberDE", expected_n=(nx_s, 0.0, nz_s), uv_scale=1.0)
            world_quad(scene, (pa[0], s_y - 0.13, pz_a[0]), (pa[1], s_y - 0.13, pz_a[1]),
                       (pa[1], s_y + 0.13, pz_a[1]), (pa[0], s_y + 0.13, pz_a[0]),
                       "KS042_GardenTimberDE", expected_n=(-nx_s, 0.0, -nz_s), uv_scale=1.0)
            # PIL plaque mounted on outer face
            world_quad(scene, (pa[0] + nx_s * 0.015, s_y - 0.11, pz_a[0] + nz_s * 0.015),
                       (pa[1] + nx_s * 0.015, s_y - 0.11, pz_a[1] + nz_s * 0.015),
                       (pa[1] + nx_s * 0.015, s_y + 0.11, pz_a[1] + nz_s * 0.015),
                       (pa[0] + nx_s * 0.015, s_y + 0.11, pz_a[0] + nz_s * 0.015),
                       "ShopSign_ks042_wahlebach", expected_n=(nx_s, 0.0, nz_s), uv=(0.0, 0.0, 1.0, 1.0))

    # 5) Dense alphaMode=MASK reed / riparian shrub clumps along the dry green Wahlebach corridor banks
    shrub_sites = [
        (7624.0, -4498.0, 2.4, 1.00), (7652.0, -4482.0, 2.5, 1.05), (7624.0, -4442.0, 2.2, 0.95),
        (7648.0, -4434.0, 2.5, 1.08), (7628.0, -4368.0, 2.2, 0.95), (7620.0, -4318.0, 2.3, 1.00),
        (7656.0, -4332.0, 2.5, 1.05), (7662.0, -4296.0, 2.3, 0.98), (7622.0, -4266.0, 2.2, 0.95),
        (7654.0, -4256.0, 2.4, 1.02), (7664.0, -4204.0, 2.3, 0.96), (7624.0, -4122.0, 2.5, 1.06),
        (7656.0, -4114.0, 2.2, 0.95), (7640.0, -4044.0, 2.4, 1.00), (7662.0, -3998.0, 2.2, 0.94),
        (7622.0, -3928.0, 2.3, 0.98), (7656.0, -3886.0, 2.5, 1.05), (7642.0, -3718.0, 2.3, 0.96),
    ]
    n_shrubs = 0
    for si, (sx_c, sz_c, s_len, s_h) in enumerate(shrub_sites):
        if scene.fsb.has_asphalt_pad(sx_c, sz_c, pad=0.85):
            continue
        near_b = False
        for fr_cx, fr_cz, fr_r in _WAHLE_BUILDING_FOOTPRINTS:
            if (sx_c - fr_cx) ** 2 + (sz_c - fr_cz) ** 2 < (fr_r + 1.4) ** 2:
                near_b = True
                break
        if near_b:
            continue
        if si >= 11:
            continue
        ang_s = (si * 53.0) % 180.0
        rad_s = math.radians(ang_s)
        p0s = (sx_c - math.cos(rad_s) * s_len * 0.5, sz_c - math.sin(rad_s) * s_len * 0.5)
        p1s = (sx_c + math.cos(rad_s) * s_len * 0.5, sz_c + math.sin(rad_s) * s_len * 0.5)
        if scene.fsb.has_asphalt_pad(p0s[0], p0s[1], pad=0.75) or scene.fsb.has_asphalt_pad(p1s[0], p1s[1], pad=0.75):
            continue
        try:
            scene.add_hedge([p0s, (sx_c, sz_c), p1s], height=s_h, width=0.95,
                            style="wild_shrub_slope", seed=94200 + si * 19)
            n_shrubs += 1
        except Exception:
            pass
    return placed, t_added, bridge_ok, n_shrubs


# ------------------------------------------------------------------------------
# Grounded StVO sign, streetlamp, props, shelters, trees
# ------------------------------------------------------------------------------
def add_lean_car(scene, wx, wz, yaw_deg, style="sedan", color_rgb=(176, 180, 186), paint_mat="CarPaintSilverDE"):
    """Curated compact sculpted German passenger car (~250-310 verts) with 3D greenhouse glass,
    pillars, bumpers, 4 flush 8-seg wheels & alloy rims seated flush on live FSB ground."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w, w_w = 4.90, 1.90, 1.88, 0.34, 0.20
        belt = 0.96
        stations = [
            (-2.44, 0.76, 0.30, 0.78), (-2.20, 0.90, 0.23, 0.98),
            (-0.80, 0.95, 0.22, 1.06), (0.60, 0.95, 0.22, 1.06),
            (1.25, 0.93, 0.23, 1.02), (2.05, 0.88, 0.25, 0.88), (2.42, 0.78, 0.30, 0.74),
        ]
        roof_z = 1.86
        glass_x0, glass_x1 = -2.05, 1.18
        wheel_x = (-1.52, 1.52)
    elif style == "wagon":
        L, W, H, r_w, w_w = 4.65, 1.82, 1.50, 0.32, 0.19
        belt = 0.86
        stations = [
            (-2.32, 0.72, 0.28, 0.70), (-2.10, 0.86, 0.23, 0.86),
            (-0.70, 0.90, 0.22, 0.94), (0.55, 0.90, 0.22, 0.94),
            (1.32, 0.88, 0.23, 0.88), (2.02, 0.82, 0.25, 0.78), (2.30, 0.72, 0.29, 0.66),
        ]
        roof_z = 1.48
        glass_x0, glass_x1 = -1.95, 1.20
        wheel_x = (-1.42, 1.44)
    else:
        L, W, H, r_w, w_w = 4.46, 1.78, 1.44, 0.31, 0.19
        belt = 0.84
        stations = [
            (-2.20, 0.70, 0.28, 0.70), (-2.02, 0.84, 0.23, 0.84),
            (-0.95, 0.88, 0.22, 0.92), (0.45, 0.88, 0.22, 0.92),
            (1.15, 0.86, 0.23, 0.86), (1.82, 0.80, 0.25, 0.74), (2.18, 0.70, 0.29, 0.64),
        ]
        roof_z = 1.42
        glass_x0, glass_x1 = -1.45, 1.05
        wheel_x = (-1.35, 1.36)

    a = math.radians(yaw_deg)
    ca, sa = math.cos(a), math.sin(a)
    # Flush seating: lowest terrain point under wheel contact patch (+0.006 m so tires never sink or levitate)
    ys = []
    for lx in (-1.8, 0.0, 1.8):
        for lz in (-0.85, 0.0, 0.85):
            ys.append(scene.ground_y(wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca)))
    yg = min(ys) + 0.008

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * ca - lz * sa, y + yg, wz - (lx * sa + lz * ca))

    def quad(pts, mat, uv=(0, 0, 0.5, 0.4), exp_c=None, up=False):
        lp = [WL(*pt) for pt in pts]
        if up:
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            if e1[0] * e2[1] - e1[1] * e2[0] < 0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
        elif exp_c is not None:
            ec = WL(*exp_c)
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[2][0] - lp[0][0], lp[2][1] - lp[0][1], lp[2][2] - lp[0][2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            qx = sum(p[0] for p in lp) * 0.25 - ec[0]
            qy = sum(p[1] for p in lp) * 0.25 - ec[1]
            qz = sum(p[2] for p in lp) * 0.25 - ec[2]
            if nx * qx + ny * qy + nz * qz < 0:
                lp = [lp[3], lp[2], lp[1], lp[0]]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    rings = []
    for (sx, hw_b, yb, hw_s) in stations:
        rings.append({
            "b_r": (sx, yb + 0.03, -hw_b), "b_l": (sx, yb + 0.03, hw_b),
            "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
            "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96),
        })
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for key_a, key_b in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            quad((r0[key_a], r1[key_a], r1[key_b], r0[key_b]), paint_mat, exp_c=(mid_x, 0.52, 0.0))
    # Front & rear end caps (flush with station ends - no 0.45 m overhang!)
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.05), (rings[-1], stations[-1][0] + 0.05)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.80 + 0.10, 0.0)),
                 paint_mat, exp_c=(sx_end, 0.55, 0.0))
    # Cabin greenhouse loft with dark glass + roof
    gl = []
    for gx, hw_c, zt in ((glass_x0, 0.65, roof_z), (glass_x0 + 0.42, 0.75, roof_z),
                         (glass_x1 - 0.55, 0.75, roof_z), (glass_x1, 0.65, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -0.78 if abs(gx) < 1.9 else -0.70),
                   (gx, belt + 0.02, 0.78 if abs(gx) < 1.9 else 0.70),
                   (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        quad((a0[0], a1[0], a1[2], a0[2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, -1.0))
        quad((a0[1], a1[1], a1[3], a0[3]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, 1.0))
        quad((a0[2], a1[2], a1[3], a0[3]), "CarRoofLiteDE", up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))
    quad((gl[0][2], gl[1][2], gl[1][3], gl[0][3]), "CarRoofLiteDE", up=True)
    quad((gl[-2][2], gl[-1][2], gl[-1][3], gl[-2][3]), "CarRoofLiteDE", up=True)
    # 4 flush octagonal tires + rims (bottom of tires exactly at yg)
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            sgn_w = 1.0 if wz_l > 0 else -1.0
            for k in range(segs):
                ang = math.tau * k / segs
                cx_w = wx_l + math.cos(ang) * r_w
                cy_w = math.sin(ang) * r_w + r_w
                outer.append((cx_w, cy_w, wz_l + 0.10 * sgn_w))
                inner.append((cx_w, cy_w, wz_l - 0.10 * sgn_w))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            for cap_pts, exp_z in ((outer, wz_l + 0.5 * sgn_w), (inner, wz_l - 0.5 * sgn_w)):
                lpts = [WL(*pp) for pp in cap_pts]
                idxs = [scene.mesh.add_vert(*pp) for pp in (lpts[0], lpts[2], lpts[4], lpts[6])]
                idxs2 = [scene.mesh.add_vert(*pp) for pp in (lpts[2], lpts[4], lpts[6], lpts[0])]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                scene.mesh.add_face(idxs2, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                rl = []
                for k in range(4):
                    ang = math.tau * k / 4 + math.pi * 0.25
                    rl.append((wx_l + math.cos(ang) * r_w * 0.56, math.sin(ang) * r_w * 0.56 + r_w, wz_l + 0.104 * sgn_w))
                quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))
    scene.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3), "anchor_y": round(yg, 3), "bottom_y": round(yg, 3),
        "embed_m": 0.0, "overridden_base": True,
    })
    return {"y_ground": yg, "length": L, "width": W, "height": H}


def add_bicycle_rack(scene, wx, wz, yaw_deg=0.0, n_hoops=3):
    """Compact German galvanized steel bicycle stand (ground bar + inverted-U hoops, ~72 verts)."""
    gy = min(scene.ground_y(wx + dx, wz + dz) for dx in (-0.9, 0.0, 0.9) for dz in (-0.25, 0.25))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # Ground rail
    add_oriented_box(scene, wx, wz, ca, sa, n_hoops * 0.74 + 0.16, 0.09, gy - 0.12, gy + 0.05, "GalvSteelDE")
    offsets = [(-((n_hoops - 1) * 0.37) + k * 0.74, 0.0) for k in range(n_hoops)]
    for off, _ in offsets:
        hx = wx + ca * off
        hz = wz + sa * off
        # 2 vertical posts + top bar forming inverted U (0.86 m high, 0.44 m wide across bike slot)
        for s_side in (-0.22, 0.22):
            px = hx - sa * s_side
            pz = hz + ca * s_side
            add_oriented_box(scene, px, pz, ca, sa, 0.055, 0.055, gy - 0.05, gy + 0.86, "GalvSteelDE")
        add_oriented_box(scene, hx, hz, -sa, ca, 0.50, 0.055, gy + 0.82, gy + 0.875, "GalvSteelDE")
    return True


def add_waste_bin(scene, wx, wz, yaw_deg=0.0):
    """Compact German street waste bin (Muelleimer): dark steel post + open-top cylindrical bin (~64 verts)."""
    gy = min(scene.ground_y(wx, wz), scene.ground_y(wx + 0.2, wz), scene.ground_y(wx - 0.2, wz))
    c_loc = scene.to_local(wx, gy, wz)
    lx, ly = c_loc[0], c_loc[1]
    z_base = gy - scene.anchor_y
    scene.mesh.add_cylinder_world(lx, ly, z_base - 0.15, z_base + 0.86, 0.032, "GalvSteelDE", segs=6, cap_top=True)
    # Cylindrical waste bin belly + dark rim
    scene.mesh.add_cylinder_world(lx, ly, z_base + 0.32, z_base + 0.78, 0.18, "KS042_MetalDark", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_base + 0.78, z_base + 0.83, 0.195, "GalvSteelDE", segs=8, cap_top=True)
    return True


def add_grounded_stvo_sign(scene, wx, wz, yaw, code="Z205", height=2.2):
    from mapkit.props import STVO_ATLAS_UV
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return False
    gy = float(scene.ground_y(wx, wz))
    z_bot = gy - 0.35 - scene.anchor_y
    z_top = gy + height - scene.anchor_y
    c_loc = scene.to_local(wx, gy, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    pw, ph = (0.76, 0.68) if code in ("Z205", "Z101") else ((0.62, 0.62) if code == "Z350" else (0.66, 0.66))
    rad = math.radians(float(yaw))
    fx, fy = math.cos(rad), math.sin(rad)
    rx, ry = fy, -fx
    plate_cz = z_top - ph * 0.5 - 0.05
    hw_f, hh_f = pw * 0.5, ph * 0.5
    u0, v0, u1, v1 = uv_rect
    p_f = [
        (lx + fx * 0.025 - rx * hw_f, ly + fy * 0.025 - ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.025 + rx * hw_f, ly + fy * 0.025 + ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.025 + rx * hw_f, ly + fy * 0.025 + ry * hw_f, plate_cz + hh_f),
        (lx + fx * 0.025 - rx * hw_f, ly + fy * 0.025 - ry * hw_f, plate_cz + hh_f),
    ]
    f_idxs = [scene.mesh.add_vert(*p) for p in (p_f[0], p_f[3], p_f[2], p_f[1])]
    scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
    p_b = [
        (lx + fx * 0.008 - rx * hw_f, ly + fy * 0.008 - ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.008 + rx * hw_f, ly + fy * 0.008 + ry * hw_f, plate_cz - hh_f),
        (lx + fx * 0.008 + rx * hw_f, ly + fy * 0.008 + ry * hw_f, plate_cz + hh_f),
        (lx + fx * 0.008 - rx * hw_f, ly + fy * 0.008 - ry * hw_f, plate_cz + hh_f),
    ]
    b_idxs = [scene.mesh.add_vert(*p) for p in p_b]
    scene.mesh.add_face(b_idxs, "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def add_safe_streetlamp(scene, wx, wz, domain, footprints, height=6.2):
    if not _in_domain(domain, wx, wz, 3.0):
        return False
    if not is_clear_of_asphalt(scene, wx, wz, pad=0.8):
        return False
    if not is_clear_of_buildings(wx, wz, footprints, margin=2.5):
        return False
    try:
        if not scene.register_lamp(wx, wz, min_dedup_m=11.0):
            return False
    except Exception:
        return False
    gy = float(scene.ground_y(wx, wz))
    z_bot = gy - 0.35 - scene.anchor_y
    z_top = gy + height - scene.anchor_y
    c_loc = scene.to_local(wx, gy, wz)
    lx, ly = c_loc[0], c_loc[1]
    scene.mesh.add_cylinder_world(lx, ly, z_bot, z_bot + 0.55, 0.11, "plinth_dark_de", segs=8, cap_top=True)
    scene.mesh.add_cylinder_world(lx, ly, z_bot + 0.45, z_top, 0.060, "GalvSteelDE", segs=8, cap_top=False)
    scene.mesh.add_box_world((lx - 0.32, ly - 0.15, z_top - 0.04), (lx + 0.32, ly + 0.15, z_top + 0.11), "plinth_dark_de")
    scene.mesh.add_box_world((lx - 0.24, ly - 0.10, z_top - 0.065), (lx + 0.24, ly + 0.10, z_top - 0.035), "SpandrelPanelDE")
    return True


def _in_domain(domain, x, z, margin=1.5):
    return domain[0] + margin <= x <= domain[1] - margin and domain[2] + margin <= z <= domain[3] - margin


def add_safe_prop(scene, domain, wx, wz, fn, footprints, b_margin=3.0, **kwargs):
    if not _in_domain(domain, wx, wz, 2.0):
        return False
    if not is_clear_of_asphalt(scene, wx, wz, pad=1.2):
        return False
    if not is_clear_of_buildings(wx, wz, footprints, margin=b_margin):
        return False
    try:
        fn(scene, (wx, wz), **kwargs)
        return True
    except Exception:
        return False


def nearest_street_yaw(gt, wx, wz):
    best_d = 1e9
    yaw = 0.0
    for st in gt["osm"].get("streets", []):
        if st.get("highway") not in ("residential", "secondary", "tertiary", "unclassified", "footway", "path", "service"):
            continue
        geom = st.get("geometry_world") or []
        for i in range(len(geom) - 1):
            ax, az = float(geom[i][0]), float(geom[i][1])
            bx, bz = float(geom[i + 1][0]), float(geom[i + 1][1])
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            d = math.hypot(mx - wx, mz - wz)
            if d < best_d:
                best_d = d
                dx, dz = bx - ax, bz - az
                L = math.hypot(dx, dz)
                if L > 0.2:
                    yaw = math.degrees(math.atan2(-dz / L, dx / L))
    return yaw


def add_stops_shelters(scene, gt, domain, footprints, strip_idx, stats):
    """Place bespoke NVV glass shelters + pylons at verified OSM transit stop poles within this strip."""
    x0, x1, z0, z1 = domain
    # Verified exact shelter spots (wx, wz, yaw_deg, pylon_dx, pylon_dz)
    SPOTS = [
        (7755.8, -4367.3, 4.0, -2.85, 0.0),      # Zehntscheune west (strip 0)
        (7829.4, -4330.7, -172.3, 2.85, 0.0),    # Zehntscheune east (strip 1)
        (8074.9, -3662.8, 86.7, 0.0, -2.85),     # Friedhof (strip 3)
        (8089.1, -4124.8, 70.2, 2.85, 0.0),      # Kasseler Str (strip 3)
        (8200.3, -4436.1, -62.5, 0.0, -2.85),    # Breslauer Str (strip 3)
        (8446.1, -4468.6, 175.9, 2.85, 0.0),     # Liegnitzer Str (strip 5)
        (8403.0, -4013.5, 70.0, -2.85, 0.0),     # Buergerhaus Waldau (strip 5)
        (8538.9, -4237.9, -113.4, -2.85, 0.0),   # Waldemar-Petersen 1 (strip 6)
        (8522.4, -4228.3, -118.2, -2.85, 0.0),   # Waldemar-Petersen 2 (strip 6)
        (8735.7, -3938.4, -5.8, 2.85, 0.0),      # Gesamtschule Waldau 1 (strip 7/8)
        (8825.9, -3907.3, 100.1, 0.0, -2.85),    # Gesamtschule Waldau 2 (strip 8)
    ]
    shelters = 0
    pylons = 0
    for (wx, wz, yaw, pdx, pdz) in SPOTS:
        if not ((x0 + 3.0 <= wx <= x1 - 3.0) and (z0 + 4.0 <= wz <= z1 - 4.0)):
            continue
        if not is_clear_of_buildings(wx, wz, footprints, margin=1.8):
            continue
        if add_bespoke_shelter(scene, wx, wz, yaw, name_tag=f"shelter_{strip_idx}_{shelters}"):
            shelters += 1
            # Place NVV stop pylon beside shelter
            placed_p = False
            for sgn in (1.0, -1.0):
                px, pz = wx + pdx * sgn, wz + pdz * sgn
                if _in_domain(domain, px, pz, 2.0) and is_clear_of_asphalt(scene, px, pz, pad=1.1) \
                        and is_clear_of_buildings(px, pz, footprints, margin=2.6):
                    try:
                        furniture_de.add_nvv_stop_pylon(scene, (px, pz), yaw=yaw)
                        pylons += 1
                        placed_p = True
                        break
                    except Exception:
                        pass
            if not placed_p:
                for r in (2.2, 3.0, 3.8):
                    for ang in range(0, 360, 45):
                        a = math.radians(ang)
                        px, pz = wx + math.cos(a) * r, wz + math.sin(a) * r
                        if _in_domain(domain, px, pz, 2.0) and is_clear_of_asphalt(scene, px, pz, pad=1.1):
                            try:
                                furniture_de.add_nvv_stop_pylon(scene, (px, pz), yaw=yaw)
                                pylons += 1
                                placed_p = True
                                break
                            except Exception:
                                pass
                    if placed_p:
                        break
    stats["shelters"] = stats.get("shelters", 0) + shelters
    stats["pylons"] = stats.get("pylons", 0) + pylons
    return shelters, pylons


def add_bespoke_bench(scene, wx, wz, yaw_deg=0.0, length=1.80, depth=0.48):
    """Lean grounded German park bench: timber seat + backrest slats + 2 steel leg frames (~7 faces)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def l2w(lx, ly):
        return (wx + lx * ca - ly * sa, wz - (lx * sa + ly * ca))

    corners = [l2w(-length * 0.5, -depth * 0.5), l2w(length * 0.5, -depth * 0.5),
               l2w(length * 0.5, depth * 0.5), l2w(-length * 0.5, depth * 0.5)]
    gy = min(scene.ground_y(px, pz) for px, pz in corners)
    base = gy - 0.30
    seat_y = gy + 0.45
    # Seat top + front lip
    world_quad(scene,
               (corners[0][0], seat_y, corners[0][1]), (corners[1][0], seat_y, corners[1][1]),
               (corners[2][0], seat_y, corners[2][1]), (corners[3][0], seat_y, corners[3][1]),
               "block_warm_de", expected_n=(0.0, 1.0, 0.0), uv_scale=1.5)
    # Backrest slanted along -ly edge (back side)
    b0 = _bench_pt = l2w(-length * 0.5, -depth * 0.5)
    b1 = l2w(length * 0.5, -depth * 0.5)
    bt0 = l2w(-length * 0.5, -depth * 0.5 - 0.10)
    bt1 = l2w(length * 0.5, -depth * 0.5 - 0.10)
    en_back = (sa, 0.0, ca)
    world_quad(scene, (b0[0], seat_y, b0[1]), (b1[0], seat_y, b1[1]),
               (bt1[0], seat_y + 0.42, bt1[1]), (bt0[0], seat_y + 0.42, bt0[1]),
               "block_warm_de", expected_n=en_back, uv_scale=1.5)
    # 2 steel leg blocks from buried base to seat_y
    for lx in (-length * 0.5 + 0.20, length * 0.5 - 0.20):
        c4 = [l2w(lx - 0.035, -depth * 0.40), l2w(lx + 0.035, -depth * 0.40),
              l2w(lx + 0.035, depth * 0.40), l2w(lx - 0.035, depth * 0.40)]
        box4(scene, c4, base, seat_y - 0.01, "KS042_MetalDark", skip_bottom=True)
    return True


def add_block_props(scene, gt, domain, footprints, strip_idx, stats):
    x0, x1, z0, z1 = domain
    # Lamps: 2 per block
    lamps_added = 0
    for fx, fz in ((0.26, 0.24), (0.72, 0.62)):
        if lamps_added >= 2:
            break
        bx = x0 + (x1 - x0) * fx
        bz = z0 + (z1 - z0) * fz
        done = False
        for r in (0, 3, 6, 9, 12, 16):
            for ang in range(0, 360, 45):
                a = math.radians(ang)
                px, pz = bx + math.cos(a) * r, bz + math.sin(a) * r
                if add_safe_streetlamp(scene, px, pz, domain, footprints):
                    lamps_added += 1
                    done = True
                    break
            if done:
                break
    stats["lamps"] = stats.get("lamps", 0) + lamps_added

    # Bench: 1 bespoke lean German park bench per block (wood slats + 2 steel legs, ~7 faces)
    n_bench = 0
    for bn in gt["osm"].get("benches", []):
        wx, wz = bn.get("wx"), bn.get("wz")
        if wx is None or wz is None:
            continue
        if not (x0 + 2.0 <= wx <= x1 - 2.0 and z0 + 2.0 <= wz <= z1 - 2.0):
            continue
        px, pz = float(wx), float(wz)
        if not _in_domain(domain, px, pz, 2.0):
            continue
        placed_b = False
        for r in (0.0, 2.5, 5.0):
            for ang in range(0, 360, 45):
                cx = px + math.cos(math.radians(ang)) * r
                cz = pz + math.sin(math.radians(ang)) * r
                if not _in_domain(domain, cx, cz, 2.0):
                    continue
                if not (is_clear_of_asphalt(scene, cx, cz, pad=1.4) and is_clear_of_buildings(cx, cz, footprints, margin=2.5)):
                    continue
                if add_bespoke_bench(scene, cx, cz, nearest_street_yaw(gt, cx, cz)):
                    n_bench += 1
                    placed_b = True
                    break
            if placed_b:
                break
        if placed_b:
            break
    stats["benches"] = stats.get("benches", 0) + n_bench

    # Hedges: 1 compact segment per block (skipped in strip 0 which has dense riparian shrubs)
    hedge_done = 0
    for frac_x, frac_z, ang in ((0.30, 0.26, 12), (0.72, 0.72, 82)):
        if hedge_done >= (0 if strip_idx == 0 else 1):
            break
        hx = x0 + (x1 - x0) * frac_x
        hz = z0 + (z1 - z0) * frac_z
        for r in (0, 4, 8, 12, 16):
            for dx, dz in ((r, 0), (0, r), (-r, 0), (0, -r)):
                cx, cz = hx + dx, hz + dz
                if not (_in_domain(domain, cx, cz, 6.0) and is_clear_of_asphalt(scene, cx, cz, pad=1.6)
                        and is_clear_of_buildings(cx, cz, footprints, margin=4.5)):
                    continue
                rad = math.radians(ang)
                p0 = (cx - math.cos(rad) * 1.5, cz - math.sin(rad) * 1.5)
                p1 = (cx + math.cos(rad) * 1.5, cz + math.sin(rad) * 1.5)
                if is_clear_of_asphalt(scene, p0[0], p0[1], pad=1.5) and is_clear_of_asphalt(scene, p1[0], p1[1], pad=1.5):
                    try:
                        scene.add_hedge([p0, (cx, cz), p1], height=1.10, width=0.76,
                                        style="privet_trimmed", seed=142 + strip_idx * 17 + hedge_done)
                        hedge_done += 1
                    except Exception:
                        pass
                    break
            if hedge_done >= 1:
                break
    stats["hedges"] = stats.get("hedges", 0) + hedge_done

    # StVO signs: 3 per block (very cheap: 18 faces / 25 verts)
    sign_codes = ["Z205", "Z274-30", "H", "Z350", "Z206", "Z215"]
    placed_signs = 0
    for fx, fz in ((0.30, 0.32), (0.62, 0.58), (0.48, 0.80), (0.76, 0.24)):
        if placed_signs >= 3:
            break
        cx = x0 + (x1 - x0) * fx
        cz = z0 + (z1 - z0) * fz
        if is_clear_of_asphalt(scene, cx, cz, pad=1.6) and is_clear_of_buildings(cx, cz, footprints, margin=3.5):
            try:
                add_grounded_stvo_sign(scene, cx, cz, yaw=20.0 * placed_signs,
                                       code=sign_codes[(placed_signs + strip_idx) % len(sign_codes)], height=2.2)
                placed_signs += 1
            except Exception:
                pass
    stats["signs"] = stats.get("signs", 0) + placed_signs

    # Hex concrete planters: 1 per block
    placed_planter = 0
    for fx, fz in ((0.42, 0.42), (0.62, 0.78), (0.22, 0.62)):
        if placed_planter >= 1:
            break
        cx = x0 + (x1 - x0) * fx
        cz = z0 + (z1 - z0) * fz
        done = False
        for r in (0, 4, 8, 12):
            if done:
                break
            for ang in (0, 60, 120, 180, 240, 300):
                px = cx + math.cos(math.radians(ang)) * r
                pz = cz + math.sin(math.radians(ang)) * r
                if add_safe_prop(scene, domain, px, pz, furniture_de.add_hex_concrete_planter, footprints,
                                 b_margin=3.0, yaw=15.0, with_shrub=True):
                    placed_planter += 1
                    done = True
                    break
    stats["planters"] = stats.get("planters", 0) + placed_planter

    # StVO bollards: 1 per block
    n_boll = 0
    for fx, fz in ((0.36, 0.52), (0.68, 0.36)):
        if n_boll >= 1:
            break
        cx = x0 + (x1 - x0) * fx
        cz = z0 + (z1 - z0) * fz
        for r in (0, 4, 8):
            if add_safe_prop(scene, domain, cx + r, cz, furniture_de.add_stvo_bollard, footprints,
                             b_margin=2.4, yaw=0.0, style="drop_post"):
                n_boll += 1
                break
    stats["bollards"] = stats.get("bollards", 0) + n_boll
    return lamps_added, n_bench


def pt_seg_dist(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    L2 = dx * dx + dz * dz
    if L2 < 1e-9:
        return math.hypot(px - ax, pz - az)
    t = max(0.0, min(1.0, ((px - ax) * dx + (pz - az) * dz) / L2))
    return math.hypot(px - (ax + dx * t), pz - (az + dz * t))


def pt_in_poly(px, pz, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def near_any_building(px, pz, bld_boxes, margin=2.2):
    m2 = margin * margin
    for (x0, x1, z0, z1, poly) in bld_boxes:
        if px < x0 - margin or px > x1 + margin or pz < z0 - margin or pz > z1 + margin:
            continue
        dx = max(x0 - px, 0.0, px - x1)
        dz = max(z0 - pz, 0.0, pz - z1)
        if dx * dx + dz * dz > m2:
            continue
        if pt_in_poly(px, pz, poly):
            return True
        n = len(poly)
        for i in range(n):
            ax, az = poly[i]
            bx, bz = poly[(i + 1) % n]
            if pt_seg_dist(px, pz, ax, az, bx, bz) < margin:
                return True
    return False


def in_sightline_keepout(px, pz, pad=0.0):
    for (kx, kz, kr) in SIGHTLINE_KEEPOUTS:
        if (px - kx) ** 2 + (pz - kz) ** 2 < (kr + pad) ** 2:
            return True
    return False


def try_add_tree(scene, tx, tz, species, scale, yaw, bbox, all_tree_pts, bld_boxes, min_sep=7.4,
                 bld_margin=2.2, asphalt_pad=1.0, stats=None, kind="scatter", keepout_pad=0.0):
    if not (bbox[0] + 2.0 <= tx <= bbox[1] - 2.0 and bbox[2] + 2.0 <= tz <= bbox[3] - 2.0):
        return False
    if in_sightline_keepout(tx, tz, pad=keepout_pad):
        return False
    if scene.fsb.has_asphalt_pad(tx, tz, pad=asphalt_pad):
        return False
    if near_any_building(tx, tz, bld_boxes, margin=bld_margin):
        return False
    for px, pz in all_tree_pts:
        if (tx - px) ** 2 + (tz - pz) ** 2 < min_sep * min_sep:
            return False
    try:
        scene.add_tree((tx, tz), species=species, scale=scale, yaw_deg=yaw)
        all_tree_pts.append((tx, tz))
        if stats is not None:
            key = "trees_corridor" if kind == "corridor" else "trees_scatter"
            stats[key] = stats.get(key, 0) + 1
        return True
    except Exception:
        return False


def place_trees(scene, gt, domain, bbox, all_tree_pts, bld_boxes, strip_idx, stats):
    x0, x1, z0, z1 = domain
    streets = gt["osm"].get("streets", [])
    tree_streets = set(CURB_STREET_PRIORITY + ["Am Stege", "Im Kreutzhof", "Feldbachring", "Am F\u00f6rsterhof", "Vautswiesenweg"])
    corridor_cands = []
    for st in streets:
        nm = st.get("name") or ""
        hwy = st.get("highway") or ""
        if hwy not in ("residential", "secondary", "tertiary", "unclassified", "footway", "path"):
            continue
        geom = st.get("geometry_world") or []
        if len(geom) < 2:
            continue
        run = []
        for p in geom:
            px, pz = float(p[0]), float(p[1])
            if (x0 + 1.5) <= px <= (x1 - 1.5) and (z0 + 1.5) <= pz <= (z1 - 1.5):
                run.append((px, pz))
            else:
                if len(run) >= 2:
                    corridor_cands.append((nm, hwy, run))
                run = []
        if len(run) >= 2:
            corridor_cands.append((nm, hwy, run))
    corridor_cands.sort(key=lambda t: (0 if t[0] in tree_streets else 1, -len(t[2])))
    rng = random.Random(9420 + strip_idx * 37)
    trees_corridor = 0
    target_corridor = 34
    used_st = collections.Counter()
    for nm, hwy, raw in corridor_cands:
        if trees_corridor >= target_corridor:
            break
        dense = densify_pts(raw, 2.5)
        if len(dense) < 4:
            continue
        seg_len = sum(math.hypot(dense[i + 1][0] - dense[i][0], dense[i + 1][1] - dense[i][1]) for i in range(len(dense) - 1))
        if seg_len < 8.0:
            continue
        spacing = 11.5 if nm in ("Breslauer Stra\u00dfe", "Kasseler Stra\u00dfe", "Liegnitzer Stra\u00dfe") else 13.0
        for side in (+1, -1):
            if trees_corridor >= target_corridor:
                break
            if used_st[(nm, side)] >= 14:
                continue
            edge, dists = offset_edge_from_road(scene, dense, side, pad=0.85, max_scan=9.0)
            if edge is None:
                continue
            if max(dists) > 8.5:
                continue
            normals = polyline_normals(edge)
            acc = spacing * (0.55 if side < 0 else 0.0)
            for i in range(len(edge)):
                if i > 0:
                    acc += math.hypot(edge[i][0] - edge[i - 1][0], edge[i][1] - edge[i - 1][1])
                if acc < spacing:
                    continue
                acc = 0.0
                ex, ez = edge[i]
                nx, nz = normals[i]
                ox, oz = nx * side, nz * side
                if nm in ("Breslauer Stra\u00dfe", "Kasseler Stra\u00dfe", "Liegnitzer Stra\u00dfe"):
                    sp = "linden" if (trees_corridor % 3 != 2) else "oak"
                elif nm == "Bergsh\u00e4user Stra\u00dfe":
                    sp = "oak" if (trees_corridor % 2 == 0) else "linden"
                elif nm == "Marie-Curie-Stra\u00dfe":
                    sp = "conifer" if (trees_corridor % 2 == 0) else "birch"
                elif nm in ("Am Stege", "Feldbachring", "Vautswiesenweg", "Am F\u00f6rsterhof"):
                    sp = "birch" if (trees_corridor % 2 == 0) else "oak"
                else:
                    sp = ("linden", "oak", "birch")[trees_corridor % 3]
                sc_t = round(rng.uniform(0.84, 1.08), 2)
                yaw = round(rng.uniform(0.0, 360.0), 1)
                for push in (2.75, 2.35, 3.15, 1.98):
                    tx, tz = ex + ox * push, ez + oz * push
                    if try_add_tree(scene, tx, tz, sp, sc_t, yaw, bbox, all_tree_pts, bld_boxes,
                                    min_sep=7.1, bld_margin=1.9, asphalt_pad=1.05, stats=stats,
                                    kind="corridor", keepout_pad=1.0):
                        trees_corridor += 1
                        used_st[(nm, side)] += 1
                        break

    # Open-space scatter (gardens, parks, school grounds, churchyard edge)
    scatter_target = 12
    scatter_added = 0
    attempts = 0
    species_pool = ("linden", "oak", "birch", "oak", "linden", "conifer", "oak")
    while scatter_added < scatter_target and attempts < 600:
        attempts += 1
        tx = rng.uniform(max(bbox[0] + 6, x0 + 5), min(bbox[1] - 6, x1 - 5))
        tz = rng.uniform(max(bbox[2] + 6, z0 + 6), min(bbox[3] - 6, z1 - 6))
        sp = species_pool[(scatter_added + strip_idx) % len(species_pool)]
        sc_t = round(rng.uniform(0.80, 1.05), 2)
        yaw = round(rng.uniform(0.0, 360.0), 1)
        if try_add_tree(scene, tx, tz, sp, sc_t, yaw, bbox, all_tree_pts, bld_boxes,
                        min_sep=8.2, bld_margin=3.8, asphalt_pad=2.6, stats=stats,
                        kind="scatter", keepout_pad=1.5):
            scatter_added += 1
    return trees_corridor, scatter_added


def load_neighbor_trees(bbox):
    pts = []
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm = json.load(f)
        for b in lm.get("buildings", []) or []:
            if str(b.get("sectorId", "")).upper() == "KS-042":
                continue
            bid = str(b.get("id", "")).lower()
            glb = str(b.get("glb", "")).lower()
            if "_tree_" in bid or "tree_" in glb:
                tx, tz = float(b.get("x", 0.0)), float(b.get("z", 0.0))
                if bbox[0] - 14.0 <= tx <= bbox[1] + 14.0 and bbox[2] - 14.0 <= tz <= bbox[3] + 14.0:
                    pts.append((tx, tz))
    except Exception:
        pass
    return pts


# ------------------------------------------------------------------------------
# Main
# ------------------------------------------------------------------------------
_WAHLE_BUILDING_FOOTPRINTS = []


def add_parking_stall_line(scene, wx0, wz0, wx1, wz1, width=0.11, lift=0.025):
    """Flush painted white parking stall divider line (RM_ParkingLineDE) conforming to ground terrain."""
    L = math.hypot(wx1 - wx0, wz1 - wz0)
    if L < 0.8:
        return 0
    dx, dz = (wx1 - wx0) / L, (wz1 - wz0) / L
    nx, nz = -dz * width * 0.5, dx * width * 0.5
    corners = [(wx0 - nx, wz0 - nz), (wx1 - nx, wz1 - nz), (wx1 + nx, wz1 + nz), (wx0 + nx, wz0 + nz)]
    if any(scene.fsb.has_asphalt_pad(px, pz, pad=0.16) for px, pz in corners):
        return 0
    ys = [scene.ground_y(px, pz) + lift for px, pz in corners]
    world_quad(scene, (corners[0][0], ys[0], corners[0][1]), (corners[1][0], ys[1], corners[1][1]),
               (corners[2][0], ys[2], corners[2][1]), (corners[3][0], ys[3], corners[3][1]),
               "RM_ParkingLineDE", expected_n=(0.0, 1.0, 0.0), uv_scale=1.0)
    return 1


def build_kerb_island(scene, cx, cz, length=3.2, width=1.10, yaw_deg=0.0):
    """Low kerbed retail parking planting island: granite kerb ring, lawn/gravel fill, shrub tuft."""
    rad = math.radians(yaw_deg)
    ux, uz = math.cos(rad), math.sin(rad)
    c4 = oriented_rect_corners(cx, cz, ux, uz, length, width)
    if any(scene.fsb.has_asphalt_pad(px, pz, pad=0.42) for px, pz in c4):
        return False
    mx = sum(p[0] for p in c4) * 0.25
    mz = sum(p[1] for p in c4) * 0.25
    if scene.fsb.has_asphalt_pad(mx, mz, pad=0.42):
        return False
    gy_i = min(scene.ground_y(px, pz) for px, pz in c4)
    # Kerb ring (granite curb walls, 0.16 m proud) + grass fill
    box4(scene, c4, gy_i - 0.30, gy_i + 0.15, "granite_de", skip_bottom=True)
    c4_in = oriented_rect_corners(cx, cz, ux, uz, max(0.8, length - 0.28), max(0.4, width - 0.28))
    box4(scene, c4_in, gy_i + 0.12, gy_i + 0.175, "grass", skip_bottom=True)
    # Small rounded shrub tuft in center (alphaMode=MASK)
    gys = scene.ground_y(mx, mz)
    sr = min(length * 0.34, 0.68)
    for ang_d in (0.0, 90.0):
        ar = math.radians(ang_d + yaw_deg)
        dxs, dzs = math.cos(ar), math.sin(ar)
        p_l = (mx - dxs * sr, gys + 0.16, mz - dzs * sr)
        p_r = (mx + dxs * sr, gys + 0.16, mz + dzs * sr)
        p_tl = (mx - dxs * sr * 0.62, gys + 0.82, mz - dzs * sr * 0.62)
        p_tr = (mx + dxs * sr * 0.62, gys + 0.82, mz + dzs * sr * 0.62)
        p_tm = (mx, gys + 1.12, mz)
        p_bm = (mx, gys + 0.14, mz)
        for (p0q, p1q, p2q, p3q) in (
                (p_l, p_tl, p_tm, p_bm), (p_bm, p_tm, p_tr, p_r),
                (p_l, p_bm, p_tm, p_tl), (p_bm, p_r, p_tr, p_tm)):
            b0 = scene.to_local(p0q[0], p0q[1], p0q[2])
            b1 = scene.to_local(p1q[0], p1q[1], p1q[2])
            b2 = scene.to_local(p2q[0], p2q[1], p2q[2])
            b3 = scene.to_local(p3q[0], p3q[1], p3q[2])
            i1 = [scene.mesh.add_vert(*p) for p in (b0, b1, b2, b3)]
            scene.mesh.add_face(i1, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
            i2 = [scene.mesh.add_vert(*p) for p in (b3, b2, b1, b0)]
            scene.mesh.add_face(i2, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    return True


def add_parked_bike(scene, wx, wz, yaw_deg=0.0):
    """Lean parked bicycle silhouette (~150 verts): 2 8-seg spoked wheels, frame triangle, saddle & bar in the bike plane."""
    gy = min(scene.ground_y(wx + dx, wz + dz) for dx in (-0.5, 0.5) for dz in (-0.2, 0.2))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    # plane normal (perp to bike heading)
    nx, nz = -sa, ca

    def wpt(lx, ly, off=0.0):
        return (wx + lx * ca - ly * sa + nx * off, gy + ly, wz - (lx * sa + ly * ca) + nz * off)

    def tube(x0, y0, x1, y1, thick=0.018):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1.0
        px, py = -dy / L * thick, dx / L * thick
        for sgn, off in ((1.0, 0.012), (-1.0, -0.012)):
            p0 = wpt(x0 - px, y0 - py, off)
            p1 = wpt(x1 - px, y1 - py, off)
            p2 = wpt(x1 + px, y1 + py, off)
            p3 = wpt(x0 + px, y0 + py, off)
            world_quad(scene, p0, p1, p2, p3, "KS042_MetalDark",
                       expected_n=(nx * sgn, 0.0, nz * sgn), uv_scale=1.0)

    # Wheels: 8-segment dark tire ring (outer r=0.33, inner r=0.25)
    r_o, r_i = 0.33, 0.25
    for wxl in (-0.52, 0.52):
        for k in range(8):
            a0 = math.tau * k / 8.0
            a1 = math.tau * (k + 1) / 8.0
            for sgn, off in ((1.0, 0.014), (-1.0, -0.014)):
                p0 = wpt(wxl + math.cos(a0) * r_o, r_o + 0.02 + math.sin(a0) * r_o, off)
                p1 = wpt(wxl + math.cos(a1) * r_o, r_o + 0.02 + math.sin(a1) * r_o, off)
                p2 = wpt(wxl + math.cos(a1) * r_i, r_o + 0.02 + math.sin(a1) * r_i, off)
                p3 = wpt(wxl + math.cos(a0) * r_i, r_o + 0.02 + math.sin(a0) * r_i, off)
                world_quad(scene, p0, p1, p2, p3, "CarTireDE",
                           expected_n=(nx * sgn, 0.0, nz * sgn), uv_scale=1.0)
        # 2 crossed thin spokes
        tube(wxl - r_i, 0.02 + r_o, wxl + r_i, 0.02 + r_o, thick=0.012)
        tube(wxl, 0.02 + r_o - r_i, wxl, 0.02 + r_o + r_i, thick=0.012)
    # Frame triangle + fork + chainstay (dark steel tubes)
    for (x0, y0, x1, y1) in ((-0.52, 0.35, -0.06, 0.24), (-0.06, 0.24, 0.36, 0.84),
                             (-0.06, 0.24, -0.20, 0.78), (0.36, 0.84, -0.20, 0.78),
                             (0.52, 0.35, 0.36, 0.84), (-0.52, 0.35, -0.06, 0.24),
                             (-0.20, 0.78, -0.20, 0.90), (0.36, 0.84, 0.36, 0.94)):
        tube(x0, y0, x1, y1, thick=0.016)
    # Saddle + handlebar (horizontal bars across the plane)
    c_xs, c_zs = wx - 0.20 * ca, wz + 0.20 * sa
    add_oriented_box(scene, c_xs, c_zs, ca, sa, 0.24, 0.10, gy + 0.89, gy + 0.94, "KS042_MetalDark", skip_bottom=True)
    c_xh, c_zh = wx + 0.36 * ca, wz - 0.36 * sa
    add_oriented_box(scene, c_xh, c_zh, -sa, ca, 0.46, 0.04, gy + 0.93, gy + 0.97, "GalvSteelDE", skip_bottom=True)
    return True


def build_school_bike_shed(scene, cx, cz, yaw_deg=0.0):
    """Offene Schule / Turnhalle covered bicycle shelter: gravel pad, 4 steel posts, mono-pitch dark roof,
    timber wind-screen panel, 2 galvanized hoop racks inside."""
    L, D = 5.2, 2.2
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def l2w(lx, ly):
        return (cx + lx * ca - ly * sa, cz - (lx * sa + ly * ca))

    RL, RD = L + 0.44, D + 0.44
    for lx in (-RL * 0.5, 0.0, RL * 0.5):
        for ly in (-RD * 0.5, 0.0, RD * 0.5):
            px, pz = l2w(lx, ly)
            if scene.fsb.has_asphalt_pad(px, pz, pad=0.45):
                return False
    ys = [scene.ground_y(*l2w(lx, ly)) for lx in (-RL * 0.5, 0.0, RL * 0.5) for ly in (-RD * 0.5, 0.0, RD * 0.5)]
    if max(ys) - min(ys) > 0.65:
        return False
    gmin = min(ys)
    base = gmin - 0.42
    pad_top = gmin + 0.07
    H_back = gmin + 2.25
    H_front = gmin + 2.58

    def rect4(lx0, lx1, ly0, ly1):
        return [l2w(lx0, ly0), l2w(lx1, ly0), l2w(lx1, ly1), l2w(lx0, ly1)]

    # Crushed-stone / concrete pad
    box4(scene, rect4(-RL * 0.5, RL * 0.5, -RD * 0.5, RD * 0.5), base, pad_top, "concrete_block_de", skip_bottom=True)
    # 4 corner steel posts
    for lx in (-L * 0.5, L * 0.5):
        for ly in (-D * 0.5, D * 0.5):
            box4(scene, rect4(lx - 0.05, lx + 0.05, ly - 0.05, ly + 0.05), base, H_front if ly > 0 else H_back, "GalvSteelDE", skip_bottom=True)
    # Mono-pitch corrugated metal/slate roof sloping from back to front
    p_b0 = l2w(-RL * 0.5, -RD * 0.5); p_b1 = l2w(RL * 0.5, -RD * 0.5)
    p_f0 = l2w(-RL * 0.5, RD * 0.5); p_f1 = l2w(RL * 0.5, RD * 0.5)
    world_quad(scene, (p_b0[0], H_back, p_b0[1]), (p_b1[0], H_back, p_b1[1]),
               (p_f1[0], H_front, p_f1[1]), (p_f0[0], H_front, p_f0[1]),
               "roof_slate_de", expected_n=(sa * 0.24, 0.97, -ca * 0.24), uv_scale=0.8)
    # Front fascia + back timber privacy panel (Cycle 7: lower 0.95 m screen so hoop racks & bikes read clearly)
    box4(scene, rect4(-L * 0.5 - 0.10, L * 0.5 + 0.10, D * 0.5 - 0.03, D * 0.5 + 0.03), H_front - 0.16, H_front + 0.02, "KS042_MetalDark", skip_bottom=True)
    box4(scene, rect4(-L * 0.5, L * 0.5, -D * 0.5 - 0.03, -D * 0.5 + 0.03), pad_top + 0.05, gmin + 0.95, "KS042_GardenTimberDE", skip_bottom=True)
    # 2 galvanized hoop bicycle racks inside the shed + 3 parked bicycles leaning on the hoops
    for rxk in (-1.35, 0.35):
        wxr, wzr = l2w(rxk + 0.7, 0.0)
        add_bicycle_rack(scene, wxr, wzr, yaw_deg=yaw_deg + 90.0, n_hoops=3)
    for (bx_l, by_l) in ((-1.25, 0.18), (0.20, -0.16), (1.15, 0.20)):
        bxp, bzp = l2w(bx_l, by_l)
        try:
            add_parked_bike(scene, bxp, bzp, yaw_deg=yaw_deg + 90.0)
        except Exception:
            pass
    # External visitor rack + 2 street bins beside the west end of the shelter (clear of asphalt)
    _ext = [(l2w(L * 0.5 + 1.15, 0.25), "rack"), (l2w(L * 0.5 + 1.15, -0.85), "bin"), (l2w(-L * 0.5 - 0.95, 0.55), "bin")]
    for (ex_p, ekind) in _ext:
        if scene.fsb.has_asphalt_pad(ex_p[0], ex_p[1], pad=0.65):
            continue
        try:
            if ekind == "rack":
                add_bicycle_rack(scene, ex_p[0], ex_p[1], yaw_deg=yaw_deg + 90.0, n_hoops=3)
            else:
                add_waste_bin(scene, ex_p[0], ex_p[1], 0.0)
        except Exception:
            pass
    return True


def add_street_life_for_block(scene, gt, domain, footprints, strip_idx, stats):
    """Curated flush-seated parked cars, bicycle racks, waste bins, parking stall lines & islands per strip."""
    x0, x1, z0, z1 = domain
    # Curated parked cars: (strip_idx, wx, wz, yaw_deg, style, paint_mat)
    CARS = [
        # Strip 0: TuSpo Vereinsheim + Siebert Technischer Grosshandel lot
        (0, 7660.0, -4401.0, 0.0, "wagon", "CarPaintNavyDE"),
        (0, 7660.0, -4393.0, 0.0, "sedan", "CarPaintSilverDE"),
        (0, 7611.5, -3725.0, 90.0, "van", "CarPaintWhiteDE"),
        (0, 7611.5, -3717.5, 0.0, "sedan", "CarPaintAnthraciteDE"),
        (0, 7604.0, -3732.5, 0.0, "wagon", "CarPaintBlueDE"),
        (0, 7604.0, -3725.0, 0.0, "sedan", "CarPaintRedDE"),
        # Strip 1: 2 visitor cars near Entenstadl / Kirche south parking
        (1, 7902.5, -4258.0, 90.0, "sedan", "CarPaintSilverDE"),
        (1, 7902.5, -4252.0, 90.0, "wagon", "CarPaintBlueDE"),
        # Strip 2: Baeckerei Ehmer Nuernberger Str. lay-by
        (2, 7914.0, -4245.0, 0.0, "sedan", "CarPaintSilverDE"),
        (2, 7918.0, -4241.0, 0.0, "wagon", "CarPaintNavyDE"),
        (2, 7910.0, -4213.0, 0.0, "sedan", "CarPaintWhiteDE"),
        (2, 7914.0, -4209.0, 0.0, "wagon", "CarPaintRedDE"),
        # Strip 3: REWE parking lot (east row bays + west/mid bays; 6 cars)
        (3, 8132.0, -4317.0, 0.0, "sedan", "CarPaintSilverDE"),
        (3, 8139.0, -4317.0, 0.0, "wagon", "CarPaintNavyDE"),
        (3, 8146.0, -4317.0, 0.0, "sedan", "CarPaintRedDE"),
        (3, 8132.0, -4331.0, 0.0, "van", "CarPaintWhiteDE"),
        (3, 8172.8, -4338.6, 0.0, "sedan", "CarPaintWhiteDE"),
        (3, 8172.8, -4315.8, 0.0, "sedan", "CarPaintAnthraciteDE"),
        # Strip 4: Liegnitzer Str. lay-by + apartment lots (enriched in Cycles 5 & 6)
        (4, 8240.0, -4458.0, 0.0, "sedan", "CarPaintWhiteDE"),
        (4, 8246.0, -4458.0, 0.0, "wagon", "CarPaintBlueDE"),
        (4, 8239.5, -4482.5, 0.0, "sedan", "CarPaintWhiteDE"),
        (4, 8239.5, -4475.0, 0.0, "wagon", "CarPaintRedDE"),
        (4, 8256.0, -4462.0, 0.0, "sedan", "CarPaintBlueDE"),
        (4, 8250.0, -4464.3, 0.0, "sedan", "CarPaintSilverDE"),
        (4, 8253.5, -4460.2, 0.0, "wagon", "CarPaintAnthraciteDE"),
        (4, 8306.0, -4478.0, 90.0, "wagon", "CarPaintNavyDE"),
        (4, 8318.0, -4478.0, 90.0, "sedan", "CarPaintSilverDE"),
        (4, 8324.0, -4478.0, 90.0, "sedan", "CarPaintSilverDE"),
        (4, 8330.0, -4478.0, 90.0, "wagon", "CarPaintAnthraciteDE"),
        (4, 8336.0, -4478.0, 90.0, "sedan", "CarPaintBlueDE"),
        (4, 8342.0, -4478.0, 90.0, "sedan", "CarPaintRedDE"),
        (4, 8348.0, -4478.0, 90.0, "wagon", "CarPaintWhiteDE"),
        # Strip 5: Breslauer/Kasseler/Nuernberger mid
        (5, 8390.0, -3987.5, 0.0, "sedan", "CarPaintAnthraciteDE"),
        (5, 8395.0, -3997.5, 90.0, "wagon", "CarPaintBlueDE"),
        (5, 8380.0, -4495.0, 0.0, "sedan", "CarPaintSilverDE"),
        (5, 8380.0, -4487.5, 0.0, "wagon", "CarPaintNavyDE"),
        # Strip 6: Waldemar-Petersen Str. lay-by
        (6, 8515.0, -4472.5, 0.0, "sedan", "CarPaintWhiteDE"),
        (6, 8515.0, -4480.0, 0.0, "wagon", "CarPaintSilverDE"),
        (6, 8522.5, -4487.5, 0.0, "van", "CarPaintNavyDE"),
        # Strip 7: Kasseler Str. mid lay-by
        (7, 8646.0, -3952.0, 0.0, "sedan", "CarPaintRedDE"),
        (7, 8656.0, -3952.0, 0.0, "wagon", "CarPaintSilverDE"),
        (7, 8668.0, -3955.0, 0.0, "sedan", "CarPaintAnthraciteDE"),
        (7, 8714.0, -3942.0, 0.0, "wagon", "CarPaintBlueDE"),
        # Strip 8: Penny + Netto retail parking lots (front-lot bays on real P / S paving)
        (8, 8758.3, -3931.5, 90.0, "wagon", "CarPaintBlueDE"),
        (8, 8765.75, -3921.4, 90.0, "sedan", "CarPaintSilverDE"),
        (8, 8768.45, -3921.4, 90.0, "wagon", "CarPaintNavyDE"),
        (8, 8776.55, -3921.4, 90.0, "van", "CarPaintWhiteDE"),
        (8, 8781.95, -3921.4, 90.0, "wagon", "CarPaintRedDE"),
        (8, 8787.35, -3921.4, 90.0, "sedan", "CarPaintAnthraciteDE"),
        (8, 8849.5, -3927.0, 336.0, "sedan", "CarPaintSilverDE"),
        (8, 8854.0, -3924.9, 336.0, "wagon", "CarPaintBlueDE"),
        (8, 8858.4, -3922.8, 336.0, "sedan", "CarPaintWhiteDE"),
        (8, 8862.9, -3920.8, 336.0, "van", "CarPaintAnthraciteDE"),
        (8, 8867.3, -3918.7, 336.0, "wagon", "CarPaintRedDE"),
        # Strip 9: Offene Schule / Turnhalle Waldau staff parking
        (9, 8896.0, -4088.0, 0.0, "sedan", "CarPaintSilverDE"),
        (9, 8902.0, -4080.0, 0.0, "wagon", "CarPaintNavyDE"),
        (9, 8908.0, -4074.0, 0.0, "van", "CarPaintWhiteDE"),
        (9, 8892.0, -4160.0, 0.0, "sedan", "CarPaintRedDE"),
        (9, 8892.0, -4152.0, 0.0, "wagon", "CarPaintAnthraciteDE"),
        (9, 8935.0, -4090.0, 0.0, "sedan", "CarPaintSilverDE"),
        (9, 8941.0, -4088.0, 0.0, "wagon", "CarPaintBlueDE"),
        (9, 8947.0, -4086.0, 0.0, "sedan", "CarPaintRedDE"),
        (9, 9024.0, -4125.0, 0.0, "sedan", "CarPaintAnthraciteDE"),
        (9, 9030.0, -4125.0, 0.0, "wagon", "CarPaintWhiteDE"),
        # Cycle 8 balance additions (strips 2, 4, 6, 8)
        (2, 7968.0, -4240.0, 0.0, "sedan", "CarPaintSilverDE"),
        (2, 7990.0, -4058.0, 90.0, "wagon", "CarPaintNavyDE"),
        (2, 8008.0, -4212.0, 0.0, "sedan", "CarPaintBlueDE"),
        (2, 7985.0, -4218.0, 0.0, "wagon", "CarPaintWhiteDE"),
        (2, 8040.0, -4095.0, 0.0, "van", "CarPaintAnthraciteDE"),
        (2, 8018.0, -4040.0, 0.0, "sedan", "CarPaintRedDE"),
        (4, 8338.0, -4466.0, 0.0, "sedan", "CarPaintSilverDE"),
        (4, 8344.0, -4468.0, 0.0, "wagon", "CarPaintBlueDE"),
        (4, 8320.0, -4282.0, 0.0, "sedan", "CarPaintWhiteDE"),
        (4, 8326.0, -4282.0, 0.0, "wagon", "CarPaintNavyDE"),
        (4, 8332.0, -4282.0, 0.0, "sedan", "CarPaintAnthraciteDE"),
        (4, 8298.0, -4168.0, 0.0, "sedan", "CarPaintBlueDE"),
        (4, 8304.0, -4168.0, 0.0, "wagon", "CarPaintRedDE"),
        (4, 8310.0, -4168.0, 0.0, "sedan", "CarPaintSilverDE"),
        (6, 8538.0, -4230.0, 0.0, "sedan", "CarPaintSilverDE"),
        (6, 8544.0, -4232.0, 0.0, "wagon", "CarPaintNavyDE"),
        (6, 8550.0, -4234.0, 0.0, "sedan", "CarPaintBlueDE"),
        (6, 8556.0, -4236.0, 0.0, "van", "CarPaintWhiteDE"),
        (6, 8588.0, -4228.0, 0.0, "sedan", "CarPaintRedDE"),
        (6, 8594.0, -4230.0, 0.0, "wagon", "CarPaintAnthraciteDE"),
        (6, 8600.0, -4150.0, 0.0, "sedan", "CarPaintSilverDE"),
        (6, 8575.0, -4138.0, 0.0, "wagon", "CarPaintBlueDE"),
        (6, 8582.0, -4140.0, 0.0, "sedan", "CarPaintWhiteDE"),
        (8, 8852.0, -3931.0, 336.0, "sedan", "CarPaintSilverDE"),
        (8, 8856.0, -3929.0, 336.0, "wagon", "CarPaintBlueDE"),
        (8, 8860.0, -3927.0, 336.0, "sedan", "CarPaintWhiteDE"),
        (8, 8864.0, -3925.0, 336.0, "wagon", "CarPaintRedDE"),
        (8, 8868.0, -3923.0, 336.0, "sedan", "CarPaintAnthraciteDE"),
    ]
    n_cars = 0
    dims = {"sedan": (4.46, 1.78), "wagon": (4.65, 1.82), "van": (4.90, 1.90)}
    for (si, wx0, wz0, yw0, style, pmat) in CARS:
        if si != strip_idx:
            continue
        if not _in_domain(domain, wx0, wz0, 3.5):
            continue
        Lc, Wc = dims[style]
        placed_ok = False
        # Try curated spot first, then subtle 1.5-3m nudges & 180-deg flip to fit tight lay-bys
        for ox, oz in ((0.0, 0.0), (1.5, 0.0), (-1.5, 0.0), (0.0, 1.5), (0.0, -1.5),
                       (2.6, 1.6), (-2.6, 1.6), (2.6, -1.6), (-2.6, -1.6), (3.0, 0.0), (-3.0, 0.0)):
            if placed_ok:
                break
            wx, wz = wx0 + ox, wz0 + oz
            if not _in_domain(domain, wx, wz, 2.2):
                continue
            if not is_clear_of_buildings(wx, wz, footprints, margin=2.6):
                continue
            for yw in (yw0, yw0 + 180.0):
                a = math.radians(yw)
                ca, sa = math.cos(a), math.sin(a)
                asph_bad = False
                for lx in (-Lc * 0.50, -Lc * 0.25, 0.0, Lc * 0.25, Lc * 0.50):
                    for lz in (-Wc * 0.45, 0.0, Wc * 0.45):
                        if scene.fsb.has_asphalt_pad(wx + lx * ca - lz * sa, wz - (lx * sa + lz * ca), pad=0.10):
                            asph_bad = True
                            break
                    if asph_bad:
                        break
                if asph_bad:
                    continue
                try:
                    add_lean_car(scene, wx, wz, yw, style=style, paint_mat=pmat)
                    n_cars += 1
                    placed_ok = True
                    if os.environ.get("KS042_DEBUG_BLOCKS"):
                        print(f"[KS-042 CAR] strip={strip_idx} ({wx:.1f},{wz:.1f}) yaw={yw:.0f} {style}")
                    break
                except Exception:
                    pass

    def _nudge_site(wx0, wz0, pad_asph, b_margin, max_r=5.0):
        for ox, oz in ((0.0, 0.0), (1.8, 0.0), (-1.8, 0.0), (0.0, 1.8), (0.0, -1.8),
                       (2.8, 2.8), (-2.8, 2.8), (2.8, -2.8), (-2.8, -2.8), (4.2, 0.0), (-4.2, 0.0), (0.0, 4.2), (0.0, -4.2)):
            px, pz = wx0 + ox, wz0 + oz
            if not _in_domain(domain, px, pz, 2.2):
                continue
            if not is_clear_of_asphalt(scene, px, pz, pad=pad_asph):
                continue
            if not is_clear_of_buildings(px, pz, footprints, margin=b_margin):
                continue
            return (px, pz)
        return None

    # Bicycle racks: (strip_idx, wx, wz, yaw_deg, n_hoops)
    RACKS = [
        (0, 7679.5, -4391.0, 85.0, 3),      # TuSpo Waldau Vereinsheim
        (0, 7627.0, -3708.0, 12.0, 3),      # Siebert Technischer Grosshandel
        (1, 7803.5, -4191.5, 4.0, 2),       # Kirche Waldau churchyard entrance
        (2, 7919.5, -4225.0, 88.0, 3),      # Baeckerei Ehmer Nuernberger
        (3, 8185.0, -4302.0, 4.0, 3),       # REWE entrance
        (3, 8170.0, -4256.0, 88.0, 2),      # REWE Getraenkemarkt
        (5, 8433.0, -4008.0, 75.0, 4),      # Alte Schule / Buergerhaus
        (6, 8470.0, -4064.0, 12.0, 3),      # Freiwillige Feuerwehr
        (7, 8739.0, -3907.0, 10.0, 3),      # Waldauer Imbiss / Kasseler shops
        (8, 8762.0, -3918.0, 85.0, 4),      # Penny / Baeckerei Ehmer
        (8, 8787.5, -3917.0, 86.0, 3),      # Penny east frontage rack
        (8, 8858.0, -3912.0, 82.0, 4),      # Netto Marken-Discount
        (8, 8874.0, -3912.5, 84.0, 3),      # Netto east frontage rack
        (9, 8906.0, -4135.0, 5.0, 5),       # Offene Schule Waldau
        (9, 8970.0, -4128.0, 4.0, 4),       # Turnhalle Waldau
    ]
    n_racks = 0
    for (si, wx, wz, yw, nh) in RACKS:
        if si != strip_idx:
            continue
        spot = _nudge_site(wx, wz, pad_asph=1.05, b_margin=1.9)
        if spot is None:
            continue
        try:
            add_bicycle_rack(scene, spot[0], spot[1], yw, n_hoops=nh)
            n_racks += 1
        except Exception:
            pass

    # Waste bins: (strip_idx, wx, wz, yaw_deg)
    # Strip 1 visitor parking bin + Strip 9 school yard bins added
    BINS = [
        (0, 7692.0, -4274.0, 0.0), (0, 7632.0, -3900.0, 0.0),
        (1, 7905.5, -4255.0, 0.0),
        (3, 8168.0, -4326.0, 0.0), (3, 8210.0, -4248.0, 0.0),
        (4, 8332.0, -4468.0, 0.0),
        (5, 8420.0, -4018.0, 0.0),
        (6, 8516.0, -4236.0, 0.0),
        (7, 8700.0, -3938.0, 0.0),
        (8, 8780.0, -3908.0, 0.0), (8, 8892.0, -3914.0, 0.0),
        (8, 8769.5, -3916.8, 0.0), (8, 8864.5, -3910.8, 0.0),
        (9, 8928.0, -4144.0, 0.0), (9, 9031.0, -4135.0, 0.0), (9, 8937.0, -4074.0, 0.0),
    ]
    n_bins = 0
    for (si, wx, wz, yw) in BINS:
        if si != strip_idx:
            continue
        spot = _nudge_site(wx, wz, pad_asph=0.75, b_margin=1.8)
        if spot is None:
            continue
        try:
            add_waste_bin(scene, spot[0], spot[1], yw)
            n_bins += 1
        except Exception:
            pass

    # Deutsche Post boxes: (strip_idx, wx, wz, yaw_deg)
    POSTBOXES = [
        (2, 7992.0, -4050.0, 0.0),
        (3, 8172.0, -4342.0, 0.0),
        (6, 8505.0, -4152.0, 0.0),
        (7, 8688.0, -3850.0, 0.0),
        (8, 8806.0, -3942.0, 0.0),
        (8, 8790.0, -3915.0, 0.0),
    ]
    n_post = 0
    for (si, wx, wz, yw) in POSTBOXES:
        if si != strip_idx:
            continue
        spot = _nudge_site(wx, wz, pad_asph=0.95, b_margin=1.9)
        if spot is None:
            continue
        try:
            furniture_de.add_deutsche_post_box(scene, spot, yaw=yw, base_y=scene.ground_y(spot[0], spot[1]))
            n_post += 1
        except Exception:
            pass

    stats["cars"] = stats.get("cars", 0) + n_cars
    stats["bike_racks"] = stats.get("bike_racks", 0) + n_racks
    stats["waste_bins"] = stats.get("waste_bins", 0) + n_bins
    stats["postboxes"] = stats.get("postboxes", 0) + n_post

    # Painted white parking stall lines (RM_ParkingLineDE) around marked retail bays
    n_lines = 0
    STALL_LINES = []
    if strip_idx == 3:  # REWE lot
        # 3 bays along z=-4317 (slots at x 8125.6, 8132.2, 8138.8, 8145.4, 8152.0)
        for x_div in (8125.5, 8132.2, 8138.9, 8145.6, 8152.2):
            STALL_LINES.append((x_div, -4319.5, x_div, -4314.2))
        # Van bay at z=-4331 (single bay 8132)
        STALL_LINES += [(8129.2, -4333.4, 8129.2, -4328.6), (8134.8, -4333.4, 8134.8, -4328.6)]
        # East paving row along x=8172.8 (z -4341..-4309): 6 marked bays facing the REWE east wall
        for z_div in (-4341.0, -4336.4, -4331.8, -4327.2, -4322.6, -4318.0, -4313.4, -4309.0):
            STALL_LINES.append((8169.6, z_div, 8176.0, z_div))
    elif strip_idx == 2:  # Baeckerei Ehmer Nuernberger Str. lay-by
        STALL_LINES += [(7911.6, -4247.0, 7914.2, -4247.0), (7911.6, -4243.2, 7914.2, -4243.2),
                        (7915.6, -4243.2, 7918.2, -4243.2), (7915.6, -4239.4, 7918.2, -4239.4),
                        (7907.5, -4215.2, 7910.2, -4215.2), (7907.5, -4211.2, 7910.2, -4211.2),
                        (7911.5, -4211.2, 7914.2, -4211.2), (7911.5, -4207.2, 7914.2, -4207.2)]
    elif strip_idx == 8:  # Penny + Netto lots (on real FSB paving / sett bays)
        # Penny front row (P paving band z -3924..-3918, pitch 2.7 m, 12 bays)
        for k_bay in range(13):
            bx = round(8759.0 + k_bay * 2.7, 2)
            STALL_LINES.append((bx, -3924.4, bx, -3918.6))
        # Penny west front strip bays (x 8756..8761, z -3934..-3925)
        for z_div in (-3934.6, -3929.6, -3924.6):
            STALL_LINES.append((8755.2, z_div, 8761.4, z_div))
        # Netto diagonal sett row (cars aligned with sett band yaw 336 deg, dividers perpendicular)
        _nfx, _nfz = 0.90, 0.42
        _npx, _npz = -_nfz, _nfx
        for k_bay in range(8):
            bx = 8849.3 + 4.45 * k_bay
            bz = -3927.1 + 2.06 * k_bay
            STALL_LINES.append((bx - _npx * 2.3, bz - _npz * 2.3, bx + _npx * 2.3, bz + _npz * 2.3))
    elif strip_idx == 4:  # Liegnitzer lay-by + apartment parking bays
        STALL_LINES += [(8237.0, -4461.0, 8237.0, -4456.0), (8243.2, -4461.2, 8243.2, -4456.2),
                        (8249.4, -4461.2, 8249.4, -4456.2), (8255.6, -4461.5, 8255.6, -4456.5),
                        (8237.5, -4484.2, 8243.5, -4484.2), (8237.5, -4478.7, 8243.5, -4478.7),
                        (8237.5, -4473.2, 8243.5, -4473.2),
                        (8302.5, -4480.2, 8302.5, -4475.4), (8312.0, -4480.2, 8312.0, -4475.4),
                        (8321.0, -4480.2, 8321.0, -4475.4), (8340.0, -4480.2, 8340.0, -4475.4),
                        (8351.0, -4480.2, 8351.0, -4475.4)]
    for (lx0, lz0, lx1, lz1) in STALL_LINES:
        n_lines += add_parking_stall_line(scene, lx0, lz0, lx1, lz1)

    # Low kerbed planting islands in REWE / Penny / Netto / Ehmer lots
    n_islands = 0
    ISLANDS = [
        (3, 8125.8, -4327.0, 2.6, 1.00, 0.0),    # REWE central planting island between rows
        (3, 8171.5, -4324.8, 3.2, 1.00, 90.0),   # REWE east row planting island
        (8, 8761.5, -3930.2, 3.0, 0.95, 0.0),    # Penny island south of road
        (8, 8774.5, -3929.8, 3.2, 0.95, 0.0),    # Penny mid-lot meadow island
        (8, 8787.0, -3930.2, 3.0, 0.95, 0.0),    # Penny east lot island
        (8, 8769.5, -3915.6, 3.2, 1.05, 0.0),    # Penny green strip island 1
        (8, 8782.5, -3915.6, 3.2, 1.05, 0.0),    # Penny green strip island 2
        (8, 8851.5, -3929.0, 3.4, 1.00, 0.0),    # Netto island
        (8, 8866.0, -3925.0, 3.0, 1.00, 14.0),   # Netto diagonal island
        (8, 8874.0, -3911.8, 3.0, 1.05, 14.0),   # Netto east green strip island
        (2, 7922.0, -4231.0, 2.6, 1.00, 0.0),    # Ehmer Nuernberger island
        (4, 8336.0, -4462.0, 3.0, 1.00, 0.0),    # Liegnitzer west parking island
        (4, 8348.0, -4468.0, 2.6, 0.95, 90.0),   # Liegnitzer east parking island
    ]
    for (is_si, isx, isz, isl, isw, isyaw) in ISLANDS:
        if is_si == strip_idx:
            if build_kerb_island(scene, isx, isz, length=isl, width=isw, yaw_deg=isyaw):
                n_islands += 1

    # Covered school bicycle shed in strip 9 (Offene Schule Waldau entrance yard)
    n_shed = 0
    if strip_idx == 9:
        for (shx, shz, shyaw) in ((9034.0, -4132.0, 0.0), (8935.0, -4072.0, 0.0)):
            if build_school_bike_shed(scene, shx, shz, yaw_deg=shyaw):
                n_shed += 1

    stats["stall_lines"] = stats.get("stall_lines", 0) + n_lines
    stats["parking_islands"] = stats.get("parking_islands", 0) + n_islands
    stats["bike_sheds"] = stats.get("bike_sheds", 0) + n_shed
    return n_cars, n_racks, n_bins, n_post


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = [float(v) for v in sec["bbox_world"]]
    tiles = sec["tiles"]
    buildings = gt["buildings"]
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(SDIR, "build"), exist_ok=True)
    print(f"[KS-042 C5] loaded {len(buildings)} matched buildings, bbox={bbox}")

    # Map OSM/LoD2 building IDs -> matched FSB LoD2 eave heights for accurate vernacular heights
    _FSB_BLD_BY_IDX.clear()
    fsb_blds = gt["fsb"].get("buildings") or []
    for b in buildings:
        cx_b, cz_b = float(b["cx"]), float(b["cz"])
        best = min(fsb_blds, key=lambda fb: (fb["cx"] - cx_b) ** 2 + (fb["cz"] - cz_b) ** 2)
        if math.hypot(best["cx"] - cx_b, best["cz"] - cz_b) < 2.4:
            _FSB_BLD_BY_IDX[str(b.get("id") or "")] = best
    print(f"[KS-042 C5] matched FSB LoD2 eave heights for {len(_FSB_BLD_BY_IDX)} buildings")

    bld_boxes = []
    _WAHLE_BUILDING_FOOTPRINTS.clear()
    for b in buildings:
        poly = uniq_poly(b.get("polygon_world") or [])
        if len(poly) < 3:
            continue
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        bld_boxes.append((min(xs), max(xs), min(zs), max(zs), poly))
        cx_b, cz_b = float(b["cx"]), float(b["cz"])
        if cx_b < 7790.0:
            r_b = math.sqrt(max(float(b.get("area_m2") or 40.0), 16.0) / math.pi) + 0.5
            _WAHLE_BUILDING_FOOTPRINTS.append((cx_b, cz_b, r_b))

    all_tree_pts = load_neighbor_trees(bbox)
    print(f"[KS-042 C4] neighbor tree seeds: {len(all_tree_pts)}")

    # Populate street segments for street-facing dormer / PV slope biasing
    _STREET_SEGS.clear()
    for st in gt["osm"].get("streets", []):
        if st.get("highway") not in ("residential", "secondary", "tertiary", "unclassified", "living_street", "footway", "path", "service"):
            continue
        geom = st.get("geometry_world") or []
        for i in range(len(geom) - 1):
            ax_s, az_s = float(geom[i][0]), float(geom[i][1])
            bx_s, bz_s = float(geom[i + 1][0]), float(geom[i + 1][1])
            if 7590.0 <= ax_s <= 9110.0 and -4560.0 <= az_s <= -3590.0:
                _STREET_SEGS.append((ax_s, az_s, bx_s, bz_s))
    print(f"[KS-042 C4] street bias segments: {len(_STREET_SEGS)}")

    debug_blocks = os.environ.get("KS042_DEBUG_BLOCKS", "").strip()
    debug_idx = None
    if debug_blocks:
        try:
            debug_idx = [int(v) for v in debug_blocks.split(",") if v.strip() != ""]
        except Exception:
            debug_idx = None

    # Zebra crossings (strip index assigned by crossing x)
    ZEBRAS = [
        (8254.3, -4222.0, 0.983, 0.185, -2.25, 2.25),   # Goerlitzer Str. zebra
        (8416.6, -4032.1, 0.315, -0.949, -3.50, 4.90),  # Waldemar-Petersen-Str. zebra
        (7870.2, -4171.5, 1.000, -0.017, -2.25, 2.35),  # Bergshaeuser Str. zebra
    ]
    # Beer-garden terraces (strip index assigned by center x)
    TERRACES = [
        # (strip_idx, cx, cz, yaw_deg, length, width, parasol_mat, seed)
        (1, 7904.5, -4249.0, -56.5, 7.6, 3.8, "KS042_ParasolBordeauxDE", 183),
        (3, 8121.5, -3994.5, 152.8, 8.2, 3.8, "KS042_ParasolCreamDE", 213),
    ]

    scene_specs = []
    g_stats = {
        "shelters": 0, "pylons": 0, "lamps": 0, "benches": 0, "hedges": 0,
        "signs": 0, "planters": 0, "bollards": 0, "trees_corridor": 0, "trees_scatter": 0,
        "zebras": 0, "terraces": 0, "creek_boulders": 0, "creek_trees": 0, "curbs_m": 0.0,
        "creek_bridge": 0, "creek_shrubs": 0, "cars": 0, "bike_racks": 0, "waste_bins": 0, "postboxes": 0,
        "stall_lines": 0, "parking_islands": 0, "bike_sheds": 0,
    }
    for strip_idx, (eid, ename, x0, x1, anc_x, anc_z) in enumerate(STRIPS):
        if debug_idx is not None and strip_idx not in debug_idx:
            continue
        domain = (x0, x1, -4550.0, -3600.0)
        sc = MapScene(name=eid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=470.0)
        sc.mesh.uv_meters = 2.0
        register_mats(sc)

        sub_blds = [b for b in buildings if assign_building_strip(b) == strip_idx]
        footprints = []
        added = 0
        for idx, bld in enumerate(sub_blds):
            bh, tag = add_detailed_building(sc, bld, idx, bbox)
            if tag == "church":
                continue
            if bh is not None:
                added += 1
                cx, cz = float(bld["cx"]), float(bld["cz"])
                r = math.sqrt(max(float(bld.get("area_m2") or 40.0), 16.0) / math.pi)
                footprints.append((cx, cz, r))

        # Cycle 6 extra 3D details on strip 4 (Liegnitzer West): balconies on remaining 3-storey blocks,
        # and street planters to balance density with peer strips.
        if strip_idx == 4:
            _added_balc = 0
            for bld in sub_blds:
                if _added_balc >= 5:
                    break
                if (bld.get("building_type") or "").lower() not in ("apartments", "terrace", "yes"):
                    continue
                if float(bld.get("area_m2") or 0.0) < 140.0:
                    continue
                cx_b, cz_b = float(bld["cx"]), float(bld["cz"])
                if not (-4530.0 <= cz_b <= -4430.0 or -4210.0 <= cz_b <= -4120.0):
                    continue
                fp_b, _isb = choose_footprint(sc, bld.get("polygon_world") or [], bbox, min_area=20.0)
                if fp_b is None or len(fp_b) != 4:
                    continue
                _tx = sum(float(p[0]) for p in fp_b) * 0.25
                _tz = sum(float(p[1]) for p in fp_b) * 0.25
                _gy = sc.ground_y(_tx, _tz)
                # Build 2 stacked concrete balconies on the street-facing face
                _f0 = make_face_frame(fp_b[0], fp_b[1], _gy, _gy + 9.0)
                _f1 = make_face_frame(fp_b[1], fp_b[2], _gy, _gy + 9.0)
                _f2 = make_face_frame(fp_b[2], fp_b[3], _gy, _gy + 9.0)
                _f3 = make_face_frame(fp_b[3], fp_b[0], _gy, _gy + 9.0)
                # Choose the face whose outward normal points most north (-z) toward the street
                _cand = sorted((_f0, _f1, _f2, _f3), key=lambda f: f["nz"])[0]
                _Lm = _cand["L"]
                if _Lm < 6.0:
                    continue
                _uc = _Lm * (0.34 if (_added_balc % 2 == 0) else 0.66)
                _ok = 0
                for _fl in (2, 3):
                    _yb = _gy + 0.65 + (_fl - 1) * 2.95
                    if emit_balcony(sc, _cand, _uc, _yb, width=min(2.10, _Lm * 0.27), depth=0.95):
                        _ok += 1
                if _ok > 0:
                    _added_balc += 1
            for _px, _pz in ((8290.0, -4460.0), (8358.0, -4460.0)):
                if not sc.fsb.has_asphalt_pad(_px, _pz, pad=0.85) and is_clear_of_buildings(_px, _pz, footprints, margin=2.4):
                    try:
                        furniture_de.add_hex_concrete_planter(sc, (_px, _pz), yaw=12.0, with_shrub=True)
                    except Exception:
                        pass

        # Cycle 8: balance detail density on strips 2, 4, 6, 8, 9 (extra 3D balconies on walk-ups + planters)
        if strip_idx in (2, 4, 6, 8, 9):
            _badd = 0
            _btarget = {2: 8, 4: 8, 6: 8, 8: 4, 9: 10}.get(strip_idx, 8)
            for bld in sub_blds:
                if _badd >= _btarget:
                    break
                _bt = (bld.get("building_type") or "").lower()
                _ar = float(bld.get("area_m2") or 0.0)
                if _bt not in ("apartments", "terrace", "yes", "detached", "semidetached_house") or _ar < 120.0:
                    continue
                fp_b, _isb = choose_footprint(sc, bld.get("polygon_world") or [], bbox, min_area=20.0)
                if fp_b is None or len(fp_b) != 4:
                    continue
                _tx = sum(float(p[0]) for p in fp_b) * 0.25
                _tz = sum(float(p[1]) for p in fp_b) * 0.25
                _gy = sc.ground_y(_tx, _tz)
                # Find building height/floors roughly
                _fl = 2 if _ar < 190.0 else 3
                _frs = [make_face_frame(fp_b[i], fp_b[(i + 1) % 4], _gy, _gy + 9.0) for i in range(4)]
                _cand = sorted(_frs, key=lambda f: f["nz"])[0] if (_badd % 2 == 0) else sorted(_frs, key=lambda f: -f["nx"])[0]
                _Lm = _cand["L"]
                if _Lm < 5.4:
                    continue
                _uc = _Lm * (0.34 if (_badd % 2 == 0) else 0.66)
                _ok = 0
                for _f in (1, 2)[:max(1, _fl - 1)]:
                    _yb = _gy + 0.65 + _f * 2.95
                    if emit_balcony(sc, _cand, _uc, _yb, width=min(2.0, _Lm * 0.26), depth=0.92):
                        _ok += 1
                if _ok > 0:
                    _badd += 1

        # Kirche Waldau hero lives in strip 1 (x center 7807.5)
        if strip_idx == 1:
            build_kirche_waldau(sc)
            footprints.append((7807.5, -4206.3, 15.0))
            footprints.append((7792.4, -4203.2, 4.8))

        # Wahlebach creek corridor in strip 0 (x 7600..7789)
        if strip_idx == 0:
            n_b, n_rt, b_ok, n_sh = build_wahlebach_creek(sc)
            g_stats["creek_boulders"] += n_b
            g_stats["creek_trees"] += n_rt
            g_stats["creek_bridge"] += (1 if b_ok else 0)
            g_stats["creek_shrubs"] += n_sh

        # Beer-garden terraces
        for (ts_idx, tcx, tcz, tyaw, tlen, twid, pmat, tseed) in TERRACES:
            if ts_idx == strip_idx:
                if build_beer_garden_terrace(sc, tcx, tcz, tyaw, tlen, twid, parasol_mat=pmat, seed=tseed):
                    g_stats["terraces"] += 1
                    footprints.append((tcx, tcz, max(tlen, twid) * 0.55))

        # Verified flush RM_ZebraWhiteDE crossings
        for (zcx, zcz, zux, zuz, zlo, zhi) in ZEBRAS:
            if x0 <= zcx < x1:
                nb = add_zebra_crossing(sc, zcx, zcz, zux, zuz, zlo, zhi, band_len=2.8)
                g_stats["zebras"] += nb

        curb_budget = CURB_LEN_BY_STRIP[strip_idx] if strip_idx < len(CURB_LEN_BY_STRIP) else 105.0
        curbs_added, curb_stations, curb_m = add_curbs_for_block(sc, gt, domain, max_runs=8, max_meters=curb_budget)
        g_stats["curbs_m"] += curb_m
        shelters, pylons = add_stops_shelters(sc, gt, domain, footprints, strip_idx, g_stats)
        n_cars, n_racks, n_bins, n_post = add_street_life_for_block(sc, gt, domain, footprints, strip_idx, g_stats)
        lamps_added, n_bench = add_block_props(sc, gt, domain, footprints, strip_idx, g_stats)
        t_cor, t_sca = place_trees(sc, gt, domain, bbox, all_tree_pts, bld_boxes, strip_idx, g_stats)

        glb_path = os.path.join(OUT_DIR, f"{eid}.glb")
        man_path = os.path.join(SDIR, "build", f"{eid}_manifest.json")
        print(f"[KS-042 DBG] {eid}: raw_verts={len(sc.mesh.verts)} faces={len(sc.mesh.faces)} tris={sc.mesh.triangle_count()} "
              f"blds={added} curbs={curbs_added} ({curb_m:.0f}m) shelters={shelters} pylons={pylons} "
              f"cars={n_cars} racks={n_racks} bins={n_bins} post={n_post} lamps={lamps_added} benches={n_bench} trees={t_cor}+{t_sca}")

        try:
            ok, report = sc.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=man_path, raise_on_fail=False)
        except Exception as exc:
            print(f"[KS-042 C5] {eid} raw_verts={len(sc.mesh.verts)} faces={len(sc.mesh.faces)} tris={sc.mesh.triangle_count()} build_and_verify EXCEPTION: {exc}")
            if debug_idx is not None and "exceeds 2.2 MiB" in str(exc):
                continue
            raise
        size_mib = report.get("size_mib") or (os.path.getsize(glb_path) / 1048576.0 if os.path.exists(glb_path) else 99.0)
        print(f"[KS-042 C4] {eid}: ok={ok} size={size_mib:.2f}MiB verts={report.get('verts')} tris={report.get('tris')} "
              f"blds={added}/{len(sub_blds)} curbs={curbs_added}({curb_m:.0f}m) shelters={shelters} pylons={pylons} "
              f"cars={n_cars} racks={n_racks} bins={n_bins} post={n_post} "
              f"lamps={lamps_added} benches={n_bench} trees_corridor={t_cor} trees_scatter={t_sca} "
              f"total_trees={len(report.get('tree_instances', []))} road_hits={report.get('road_hits')} "
              f"lev={report.get('max_levitation_m')} wavy={report.get('wavy_curb_max_curv')} errs={report.get('errors')}")
        scene_specs.append({"scene": sc, "id": eid, "name": ename, "glb": glb_path, "report": report})

    print("[KS-042 C4] global stats:", {k: v for k, v in g_stats.items() if not k.startswith("_")})
    if debug_idx is not None:
        print("[KS-042 C4] DEBUG mode: skipping registration")
        return

    # Preserve true mixed tree species (oak/birch/conifer/linden) in kbk registration:
    # MapScene.register_tree stores glb filename without a 'species' key; kbk uses t.get('species', 'linden').
    for sp in scene_specs:
        for tlist in (sp["report"].get("tree_instances") or [], sp["scene"].tree_instances):
            for t in tlist:
                if "species" not in t:
                    g = str(t.get("glb", "")).lower()
                    if "oak" in g:
                        t["species"] = "oak"
                    elif "birch" in g:
                        t["species"] = "birch"
                    elif "conifer" in g or "pine" in g:
                        t["species"] = "conifer"
                    else:
                        t["species"] = "linden"

    res = kbk.register_sector_scenes(
        SECTOR_ID, scene_specs,
        supersedes=sec.get("existing_landmark_ids") or [
            "kassel_eastbank_waldau_village_park", "kassel_waldau_historic_village",
        ],
    )
    print("[KS-042 C3] register_sector_scenes:",
          {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in res.items()} if isinstance(res, dict) else res)

    keep_ids = {sp["id"] for sp in scene_specs}
    for old in (
        "ks042_00_village_core", "ks042_01_village_mid", "ks042_02_central_west",
        "ks042_03_central_east", "ks042_04_east_campus",
        "ks042_00_village_west", "ks042_01_village_east", "ks042_02_sporthalle_rewe",
        "ks042_03_breslauer_mid", "ks042_04_feuerwehr_schule", "ks042_05_liegnitzer_mid",
        "ks042_06_kasseler_shops", "ks042_07_school_netto",
        "ks042_00_creek_village_west", "ks042_01_kirche_entenstadl", "ks042_02_curreli_friedhof",
        "ks042_03_sporthalle_hof", "ks042_04_liegnitzer_west", "ks042_05_feuerwehr_kasseler",
        "ks042_06_kasseler_mid", "ks042_07_imbiss_gesamtschule", "ks042_08_schule_netto",
    ):
        if old not in keep_ids:
            for p in (os.path.join(OUT_DIR, old + ".glb"), os.path.join(SDIR, "build", old + "_manifest.json")):
                try:
                    if os.path.exists(p):
                        os.remove(p)
                except Exception:
                    pass


if __name__ == "__main__":
    main()
