#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-034 -- Auestadion / Eissporthalle / Damaschke (Tier 2, Suedstadt)
Cycle 1 Builder: builds 5 spatial sub-block GLBs (<= 2.20 MiB each) using
mapkit + kassel_builder_kit + bespoke hero architecture:
  1. ks034_auestadion_arena.glb            -- Auestadion HERO: terrain-flush football pitch &
                                              400m terracotta running track, 4 curved sweeping grandstands
                                              (Haupttribuene, Osttribuene, Nordtribuene, Suedtribuene) +
                                              4 curved corner stands & cantilevered truss roofs, 4 tall
                                              steel floodlight pylons, forecourt, hedges & trees.
  2. ks034_eissporthalle_hub.glb           -- Eissporthalle Kassel / Probonio Arena bespoke barrel-vault
                                              ice arena + annex, Auestadion Tram Hub twin platforms (A/B)
                                              + Vorplatz stop C/D, glass shelters, NVV pylons, catenary
                                              masts & wires, crosswalks, catenary corridor, trees.
  3. ks034_auepark_north.glb               -- Auepark Grosssporthalle (bespoke portal-frame roof)
                                              + task-Halle, Sportwissenschaft pavilion, park trees,
                                              hedges, parking bays & eastern Auepark edge.
  4. ks034_suedstadt_west_government.glb   -- Suedstadt west & government district: 26-28m institutional
                                              high-rises (Hessisches Landesamt, SVLFG + Neubau towers),
                                              perimeter apartment blocks, street trees & hedges.
  5. ks034_damaschke_south.glb             -- Damaschkestrasse / Beethovenstrasse / Haydnstrasse
                                              residential blocks, Frankfurter Strasse shops, Park
                                              Schoenfeld tram stop, street trees, hedges & furniture.

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

import numpy as np

SECTOR_ID = "KS-034"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-034"
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
EXPORTS_DIR = os.path.join(SECTOR_DIR, "exports")
LANDMARKS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
MODELS_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend/models"

for _p in (
    os.path.join(MODELS_ROOT, "kassel_v400", "tools"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300"),
    os.path.join(MODELS_ROOT, "baunatal_redzone_v300", "mapkit"),
    os.path.join(MODELS_ROOT, "baunatal_v300"),
):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw

from mapkit import MapScene, furniture_de
from mapkit.core import _load_font, _draw_centered, _save_baseline_jpeg
import kassel_builder_kit as kbk

TILES = [(410, 388), (410, 389), (410, 390), (411, 388), (411, 389), (411, 390), (412, 388), (412, 389), (412, 390)]
BBOX = (5300.0, 6000.0, -5450.0, -4850.0)
ANCHOR_XZ = (5650.0, -5150.0)
SUPERSEDES = ["kassel_auestadion_tram_hub", "kassel_eissporthalle_damaschke"]

GLB_ARENA = "ks034_auestadion_arena"
GLB_EIS_HUB = "ks034_eissporthalle_hub"
GLB_AUEPARK = "ks034_auepark_north"
GLB_WEST_GOV = "ks034_suedstadt_west_government"
GLB_DAMASCHKE = "ks034_damaschke_south"
GLB_LOT = "ks034_eiss_parking_lot"

# Disjoint sub-block world regions: (min_x, max_x, min_z, max_z)
BLK_RECTS = {
    1: (5664.0, 5860.0, -5300.0, -5050.0),
    2: (5540.0, 5664.0, -5300.0, -5020.0),
    3: (5540.0, 6000.0, -5300.0, -4850.0),
    4: (5300.0, 5540.0, -5450.0, -5150.0),
    5: (5300.0, 5860.0, -5450.0, -4850.0),
    6: (5664.0, 5860.0, -5050.0, -5020.0),
}


def blk_of(x: float, z: float) -> int:
    """Assign a world XZ point/building center to one of 6 strictly disjoint sub-blocks."""
    if 5664.0 <= x <= 5860.0 and -5050.0 <= z <= -5020.0:
        return 6
    if 5664.0 <= x <= 5860.0 and -5300.0 <= z < -5050.0:
        return 1
    if 5540.0 <= x < 5664.0 and -5300.0 <= z <= -5020.0:
        return 2
    if (5540.0 <= x <= 6000.0 and -5020.0 < z <= -4850.0) or (5860.0 < x <= 6000.0 and -5300.0 <= z <= -5020.0):
        return 3
    if 5300.0 <= x < 5540.0 and -5450.0 <= z < -5150.0:
        return 4
    if (5300.0 <= x < 5540.0 and -5150.0 <= z <= -4850.0) or (5540.0 <= x <= 5860.0 and -5450.0 <= z < -5300.0):
        return 5
    return 1


def rect_of(blk: int):
    """Return a tight bbox (x0, x1, z0, z1) enclosing all mask rectangles assigned to blk."""
    if blk == 3:
        return (5540.0, 6000.0, -5300.0, -4850.0)
    if blk == 5:
        return (5300.0, 5860.0, -5450.0, -4850.0)
    return BLK_RECTS[blk]


def extra_masks_for(blk: int):
    if blk == 1:
        return [{"minX": 5664.0, "maxX": 5860.0, "minZ": -5300.0, "maxZ": -5050.0}]
    if blk == 2:
        return [{"minX": 5540.0, "maxX": 5664.0, "minZ": -5300.0, "maxZ": -5020.0}]
    if blk == 3:
        return [
            {"minX": 5540.0, "maxX": 6000.0, "minZ": -5020.0, "maxZ": -4850.0},
            {"minX": 5860.0, "maxX": 6000.0, "minZ": -5300.0, "maxZ": -5020.0},
        ]
    if blk == 4:
        return [{"minX": 5300.0, "maxX": 5540.0, "minZ": -5450.0, "maxZ": -5150.0}]
    if blk == 6:
        return [{"minX": 5664.0, "maxX": 5860.0, "minZ": -5050.0, "maxZ": -5020.0}]
    return [
        {"minX": 5300.0, "maxX": 5540.0, "minZ": -5150.0, "maxZ": -4850.0},
        {"minX": 5540.0, "maxX": 5860.0, "minZ": -5450.0, "maxZ": -5300.0},
    ]


# ==============================================================================
# Sign textures & custom materials
# ==============================================================================
SIGN_MAP = {
    "SignAuestadionDE": "ShopSign_ks034_auestadion",
    "SignProbonioDE": "ShopSign_ks034_probonio",
    "SignEissporthalleDE": "ShopSign_ks034_eissporthalle",
    "SignAueparkDE": "ShopSign_ks034_auepark",
    "SignTramA_DE": "ShopSign_ks034_tram_a",
    "SignTramB_DE": "ShopSign_ks034_tram_b",
    "SignVorplatzDE": "ShopSign_ks034_vorplatz",
    "SignSiemesDE": "ShopSign_ks034_siemes",
    "SignEdekaDE": "ShopSign_ks034_edeka",
    "SignKampsDE": "ShopSign_ks034_kamps",
    "SignOekoDE": "ShopSign_ks034_oeko",
    "SignHotGrillDE": "ShopSign_ks034_hotgrill",
    "SignUhrenDE": "ShopSign_ks034_uhren",
    "PitchTurfLightDE": "ShopSign_ks034_pitch_light",
    "PitchTurfDarkDE": "ShopSign_ks034_pitch_dark",
    "TrackTerracottaTexDE": "ShopSign_ks034_track_tex",
    "SignBoardKSVDE": "ShopSign_ks034_board_ksv",
    "SignBoardAuestDE": "ShopSign_ks034_board_auest",
    "SignScoreboardDE": "ShopSign_ks034_scoreboard",
    "SignParkPDE": "ShopSign_ks034_park_p",
    "SignSiemesParkDE": "ShopSign_ks034_siemes_park",
    "SignHuskiesDE": "ShopSign_ks034_huskies",
    "SignEissEntranceDE": "ShopSign_ks034_eiss_entrance",
    "SignBusTeamDE": "ShopSign_ks034_team_bus",
    "SignCoachIdleDE": "ShopSign_ks034_coach_idle",
    "SignCoachPDE": "ShopSign_ks034_coach_p",
    "SignNvvBoardDE": "ShopSign_ks034_nvv_board",
    "SignAueTrailDE": "ShopSign_ks034_aue_trail",
    "SignAueMapDE": "ShopSign_ks034_aue_map",
    "SignVorplatzLedDE": "ShopSign_ks034_vorplatz_led",
    "SignEbikeDockDE": "ShopSign_ks034_ebike_dock",
    "SignCoachDestDE": "ShopSign_ks034_coach_dest",
}


def rmat(name: str) -> str:
    return SIGN_MAP.get(name, name)


def make_pbr_tex(scene, name: str, base_rgb, mode="grass", seed=3411, size=192, quality=80):
    """Generate tileable procedural baseline SOF0 JPEG texture and register in MaterialBank._proc_files."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    if mode == "grass":
        noise = rng.normal(0.0, 1.0, (size, size))
        # Seamless periodic multi-scale blade/clump grain
        nb = (noise + np.roll(noise, 1, 0) + np.roll(noise, -1, 0) + np.roll(noise, 1, 1) + np.roll(noise, -1, 1)) / 5.0
        nb2 = (np.roll(nb, 2, 0) + np.roll(nb, -2, 0) + np.roll(nb, 2, 1) + np.roll(nb, -2, 1) + nb * 2.0) / 6.0
        grain = nb * 13.0 + (noise * 4.5)
        # Faint mown roller micro-bands & subtle cross-mow diagonal sheen
        k = 2.0 * math.pi / (size / 8.0)
        stripes = np.sin(yy * k) * 5.5 + np.sin(xx * (2.0 * math.pi / (size / 3.0)) + 0.7) * 3.5
        patch = np.sin(xx * (2.0 * math.pi / size)) * np.cos(yy * (2.0 * math.pi / size)) * 4.5
        arr = np.zeros((size, size, 3), dtype=np.float32)
        for c, mult in enumerate((0.86, 1.0, 0.80)):
            arr[:, :, c] = base_rgb[c] + grain * mult + (stripes + patch) * (0.75 + 0.25 * mult)
    elif mode == "asphalt":
        # Weathered German parking-lot tarmac: fine aggregate grain + subtle blotchy patch variation
        grain = rng.normal(0.0, 8.5, (size, size))
        speck = (rng.random((size, size)) > 0.965).astype(np.float32) * 17.0
        patch_v = (np.sin(xx * (2.0 * math.pi / size) + 0.4) * np.cos(yy * (2.0 * math.pi / size) - 0.3) * 3.8
                   + np.sin((xx + yy) * (2.0 * math.pi / (size / 2.0))) * 2.2)
        arr = np.zeros((size, size, 3), dtype=np.float32)
        for c, mult in enumerate((0.95, 0.97, 1.0)):
            arr[:, :, c] = base_rgb[c] + grain * mult + speck * 0.9 + patch_v
    else:
        # Running track terracotta rubber: fine porous grain + longitudinal lane-wear bands
        grain = rng.normal(0.0, 8.2, (size, size))
        speck = (rng.random((size, size)) > 0.955).astype(np.float32) * 22.0
        lanes = np.sin(xx * (2.0 * math.pi / (size / 8.0))) * 4.8
        wear = np.cos(xx * (2.0 * math.pi / (size / 4.0)) + 0.35) * 3.8
        arr = np.zeros((size, size, 3), dtype=np.float32)
        for c, mult in enumerate((1.0, 0.66, 0.56)):
            arr[:, :, c] = base_rgb[c] + (grain + speck) * mult + (lanes + wear) * (0.8 + 0.2 * mult)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    _save_baseline_jpeg(im, path, quality=quality)
    return full


def make_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, w - 3, h - 3], outline=fg_rgb, width=3)
    fsize = 56 if len(text) <= 11 else (44 if len(text) <= 16 else (34 if len(text) <= 22 else 26))
    if sub_text:
        _draw_centered(dr, (10, 4, w - 10, int(h * 0.70)), text, _load_font(fsize), fg_rgb)
        _draw_centered(dr, (10, int(h * 0.66), w - 10, h - 5), sub_text, _load_font(22), sub_rgb or fg_rgb)
    else:
        _draw_centered(dr, (10, 5, w - 10, h - 7), text, _load_font(fsize), fg_rgb)
    _save_baseline_jpeg(im, path, quality=82)
    return full


def register_custom_materials(scene):
    mb = scene.mat_bank
    # Stadium & sports architecture materials
    mb.register_solid_mat("StadiumConcreteDE", (0.56, 0.57, 0.58), roughness=0.84, metallic=0.02, spec=0.22)
    mb.register_solid_mat("StadiumConcreteDarkDE", (0.34, 0.35, 0.37), roughness=0.86, metallic=0.04, spec=0.20)
    mb.register_solid_mat("TerraceConcreteDE", (0.58, 0.56, 0.52), roughness=0.86, metallic=0.02, spec=0.20)
    mb.register_solid_mat("TerraceRiserDarkDE", (0.34, 0.33, 0.32), roughness=0.86, metallic=0.02, spec=0.20)
    mb.register_solid_mat("StadiumRoofWhiteDE", (0.84, 0.85, 0.86), roughness=0.46, metallic=0.18, spec=0.38)
    mb.register_solid_mat("StadiumRoofRibDE", (0.68, 0.70, 0.73), roughness=0.36, metallic=0.42, spec=0.44)
    mb.register_solid_mat("StadiumRoofTrimDE", (0.74, 0.14, 0.12), roughness=0.52, metallic=0.12, spec=0.32)
    mb.register_solid_mat("StadiumSeatBlueDE", (0.05, 0.16, 0.42), roughness=0.58, metallic=0.05, spec=0.28)
    mb.register_solid_mat("StadiumSeatWarmDE", (0.72, 0.23, 0.05), roughness=0.56, metallic=0.04, spec=0.26)
    # Vibrant KSV / Auestadion iconic seat colors (red / warm orange / white / blue) & pale concrete stair aisles
    mb.register_solid_mat("StadiumSeatOrangeDE", (0.86, 0.22, 0.02), roughness=0.50, metallic=0.04, spec=0.30)
    mb.register_solid_mat("StadiumSeatOrangeLightDE", (0.95, 0.36, 0.035), roughness=0.50, metallic=0.04, spec=0.32)
    mb.register_solid_mat("StadiumSeatKsvRedDE", (0.80, 0.045, 0.045), roughness=0.50, metallic=0.04, spec=0.30)
    mb.register_solid_mat("StadiumSeatKsvWhiteDE", (0.93, 0.93, 0.90), roughness=0.52, metallic=0.04, spec=0.28)
    # Cycle 7: subtle sun-bleached seat tone variants for per-bay-block patchwork (zero textures)
    mb.register_solid_mat("StadiumSeatKsvRedBleachedDE", (0.86, 0.145, 0.09), roughness=0.52, metallic=0.04, spec=0.28)
    mb.register_solid_mat("StadiumSeatRedSunDE", (0.75, 0.08, 0.065), roughness=0.52, metallic=0.04, spec=0.28)
    mb.register_solid_mat("StadiumSeatOrangePaleDE", (0.82, 0.27, 0.075), roughness=0.52, metallic=0.04, spec=0.28)
    # Cycle 7: course markings, park furniture & timber trail signs
    mb.register_solid_mat("CoachBayYellowDE", (0.92, 0.72, 0.06), roughness=0.72, metallic=0.0, spec=0.20)
    mb.register_solid_mat("CoachBayYellowDarkDE", (0.68, 0.50, 0.04), roughness=0.76, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ParkBinGreenDE", (0.09, 0.20, 0.12), roughness=0.56, metallic=0.25, spec=0.32)
    mb.register_solid_mat("AueTrailTimberDE", (0.33, 0.23, 0.13), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("StairAisleConcreteDE", (0.74, 0.72, 0.67), roughness=0.82, metallic=0.02, spec=0.22)
    mb.register_solid_mat("StairHandrailYellowDE", (0.88, 0.64, 0.04), roughness=0.46, metallic=0.12, spec=0.34)
    mb.register_solid_mat("RoofSoffitLightStripDE", (0.97, 0.96, 0.88), roughness=0.25, metallic=0.05, spec=0.65)
    mb.register_solid_mat("RoofGravelGreyDE", (0.50, 0.49, 0.47), roughness=0.90, metallic=0.0, spec=0.16)
    mb.register_solid_mat("RoofBitumenGreyDE", (0.40, 0.40, 0.40), roughness=0.86, metallic=0.02, spec=0.18)
    mb.register_solid_mat("RoofCopingPaleDE", (0.80, 0.82, 0.84), roughness=0.58, metallic=0.18, spec=0.30)
    mb.register_solid_mat("StadiumSteelDE", (0.30, 0.33, 0.37), roughness=0.42, metallic=0.68, spec=0.40)
    mb.register_solid_mat("FloodLampWhiteDE", (0.96, 0.97, 0.98), roughness=0.18, metallic=0.15, spec=0.75)
    # Cycle 8: LED display, rooftop skylight/vents, e-bike dock & bicycle materials (texture-free solids)
    mb.register_solid_mat("LcdDisplayPanelDE", (0.045, 0.062, 0.080), roughness=0.18, metallic=0.10, spec=0.62)
    mb.register_solid_mat("LcdAmberIndicatorDE", (0.95, 0.70, 0.07), roughness=0.32, metallic=0.0, spec=0.40)
    mb.register_solid_mat("LcdGreenIndicatorDE", (0.16, 0.86, 0.30), roughness=0.32, metallic=0.0, spec=0.40)
    mb.register_solid_mat("SkylightGlassBlueDE", (0.14, 0.25, 0.34), roughness=0.16, metallic=0.38, spec=0.72)
    mb.register_solid_mat("EbikeDockTealDE", (0.045, 0.40, 0.42), roughness=0.40, metallic=0.36, spec=0.42)
    mb.register_solid_mat("EbikeDockAccentDE", (0.90, 0.62, 0.06), roughness=0.42, metallic=0.15, spec=0.36)
    mb.register_solid_mat("BikeFrameBlueDE", (0.06, 0.24, 0.54), roughness=0.42, metallic=0.35, spec=0.38)
    mb.register_solid_mat("BikeFrameRedDE", (0.72, 0.08, 0.08), roughness=0.42, metallic=0.35, spec=0.38)
    mb.register_solid_mat("BikeFrameCharcoalDE", (0.14, 0.16, 0.19), roughness=0.46, metallic=0.45, spec=0.36)
    mb.register_solid_mat("BikeSaddleDE", (0.08, 0.07, 0.065), roughness=0.78, metallic=0.0, spec=0.16)
    # Pitch & running track materials
    mb.register_solid_mat("PitchGreenDarkDE", (0.075, 0.28, 0.075), roughness=0.92, metallic=0.0, spec=0.12)
    mb.register_solid_mat("PitchGreenLightDE", (0.115, 0.35, 0.098), roughness=0.92, metallic=0.0, spec=0.12)
    mb.register_solid_mat("TrackTerracottaDE", (0.46, 0.145, 0.085), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("TrackLineWhiteDE", (0.93, 0.93, 0.91), roughness=0.68, metallic=0.0, spec=0.20)
    # Arena / Eissporthalle materials
    mb.register_solid_mat("ArenaBlueMetalDE", (0.08, 0.20, 0.38), roughness=0.44, metallic=0.50, spec=0.42)
    mb.register_solid_mat("ArenaRoofGreyDE", (0.48, 0.54, 0.60), roughness=0.46, metallic=0.45, spec=0.40)
    mb.register_solid_mat("ArenaRoofLightDE", (0.60, 0.66, 0.72), roughness=0.33, metallic=0.54, spec=0.50)
    mb.register_solid_mat("ArenaRoofDarkDE", (0.39, 0.45, 0.52), roughness=0.38, metallic=0.52, spec=0.45)
    mb.register_solid_mat("ParkPathSlabDE", (0.64, 0.61, 0.55), roughness=0.86, metallic=0.0, spec=0.20)
    mb.register_solid_mat("ArenaWallWhiteDE", (0.76, 0.77, 0.78), roughness=0.74, metallic=0.05, spec=0.22)
    mb.register_solid_mat("ArenaGlassDE", (0.06, 0.14, 0.20), roughness=0.16, metallic=0.26, spec=0.68)
    mb.register_solid_mat("ArenaRedDE", (0.62, 0.08, 0.09), roughness=0.50, metallic=0.12, spec=0.32)
    # Infrastructure / street materials
    mb.register_solid_mat("GalvSteelDE", (0.50, 0.53, 0.56), roughness=0.40, metallic=0.68, spec=0.38)
    mb.register_solid_mat("CatenaryWireDE", (0.12, 0.13, 0.14), roughness=0.50, metallic=0.58, spec=0.32)
    mb.register_solid_mat("TactileYellowDE", (0.86, 0.66, 0.05), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("PlatformSlabDE", (0.64, 0.64, 0.62), roughness=0.82, metallic=0.0, spec=0.20)
    mb.register_solid_mat("KvgBlueDE", (0.045, 0.16, 0.52), roughness=0.42, metallic=0.08, spec=0.32)
    mb.register_solid_mat("DarkMetalFrameDE", (0.16, 0.18, 0.20), roughness=0.44, metallic=0.55, spec=0.34)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), roughness=0.72, metallic=0.0, spec=0.20)

    make_sign_tex(scene, "SignAuestadionDE", "AUESTADION", (28, 34, 46), (248, 250, 252), "KASSEL  .  SPORTSTADION", (226, 62, 52), w=512, h=128)
    make_sign_tex(scene, "SignProbonioDE", "PROBONIO ARENA", (16, 36, 68), (248, 250, 252), "EISSPORTHALLE KASSEL", (230, 72, 58), w=512, h=128)
    make_sign_tex(scene, "SignEissporthalleDE", "EISSPORTHALLE", (18, 40, 76), (248, 250, 252), "KASSEL", (232, 198, 72), w=384, h=128)
    make_sign_tex(scene, "SignAueparkDE", "AUEPARK", (30, 56, 44), (246, 248, 246), "SPORTHALLE KASSEL", (212, 220, 196), w=384, h=128)
    make_sign_tex(scene, "SignTramA_DE", "A", (16, 62, 144), (252, 252, 252), "AUESTADION", (232, 236, 240), w=256, h=128)
    make_sign_tex(scene, "SignTramB_DE", "B", (16, 62, 144), (252, 252, 252), "AUESTADION", (232, 236, 240), w=256, h=128)
    make_sign_tex(scene, "SignVorplatzDE", "AUESTADION", (16, 62, 144), (252, 252, 252), "VORPLATZ  C / D", (232, 236, 240), w=384, h=128)
    make_sign_tex(scene, "SignSiemesDE", "SIEMES", (248, 248, 248), (196, 26, 28), "SCHUHCENTER", (22, 48, 118), w=512, h=128)
    make_sign_tex(scene, "SignEdekaDE", "EDEKA", (250, 218, 38), (18, 58, 138), "ASCHOFF", (196, 28, 28), w=512, h=128)
    make_sign_tex(scene, "SignKampsDE", "KAMPS", (118, 22, 18), (248, 236, 208), "BAECKEREI", (236, 206, 140), w=384, h=128)
    make_sign_tex(scene, "SignOekoDE", "OEKO BAU", (22, 112, 62), (248, 250, 246), "ZENTRUM", (220, 238, 226), w=384, h=128)
    make_sign_tex(scene, "SignHotGrillDE", "HOT GRILL", (172, 26, 20), (252, 214, 48), "KASSEL", (248, 248, 248), w=384, h=128)
    make_sign_tex(scene, "SignUhrenDE", "UHREN HECK", (24, 28, 38), (244, 246, 250), "SEIT 1954", (214, 182, 86), w=384, h=128)
    make_sign_tex(scene, "SignHuskiesDE", "KASSEL HUSKIES", (14, 34, 68), (250, 250, 252), "EISHOCKEY  .  PROBONIO ARENA", (232, 188, 48), w=512, h=128)
    make_sign_tex(scene, "SignEissEntranceDE", "EISSPORTHALLE KASSEL", (16, 40, 78), (250, 250, 252), "EINGANG  .  KASSEN  .  PROBONIO ARENA", (234, 72, 58), w=512, h=128)
    make_sign_tex(scene, "SignBusTeamDE", "KSV HESSEN 1893", (16, 54, 128), (250, 250, 252), "TEAMBUS  .  KASSEL", (228, 66, 54), w=512, h=128)

    # Procedural pitch turf mowing sheen & terracotta track wear textures (Block 1 Hero only)
    if scene.name == GLB_ARENA:
        make_pbr_tex(scene, "PitchTurfLightDE", (92, 164, 88), mode="grass", seed=3411)
        make_pbr_tex(scene, "PitchTurfDarkDE", (70, 138, 74), mode="grass", seed=3412)
        make_pbr_tex(scene, "TrackTerracottaTexDE", (182, 108, 86), mode="track", seed=3471)
        make_sign_tex(scene, "SignBoardKSVDE", "KSV HESSEN 1893", (18, 54, 132), (250, 250, 252), "KASSEL  .  LIONS", (228, 66, 54), w=512, h=96)
        make_sign_tex(scene, "SignBoardAuestDE", "AUESTADION KASSEL", (178, 28, 26), (252, 252, 250), "SPORTSTADION  .  NORDHESSEN", (248, 224, 178), w=512, h=96)
        make_scoreboard_tex(scene, "SignScoreboardDE")
    else:
        # Keep material list tight in non-hero blocks; banner signs only needed in Block 1
        pass
    if scene.name == GLB_WEST_GOV:
        make_sign_tex(scene, "SignParkPDE", "P", (16, 72, 164), (250, 250, 252), w=128, h=128)
        make_sign_tex(scene, "SignSiemesParkDE", "P  SIEMES", (16, 70, 162), (250, 250, 252), "KUNDENPARKPLATZ", (252, 218, 56), w=384, h=128)
    if scene.name in (GLB_LOT, GLB_WEST_GOV, GLB_DAMASCHKE):
        make_sign_tex(scene, "SignCoachIdleDE", "REISEBUS PARKPLATZ", (246, 206, 24), (18, 20, 24),
                      "MOTOR AUS  .  LEERLAUF VERBOTEN", (18, 20, 24), w=512, h=160)
    if scene.name == GLB_LOT:
        make_sign_tex(scene, "SignCoachPDE", "P REISEBUSSE", (16, 72, 164), (250, 250, 252),
                      "TOURENBUS STELLPLATZ", (248, 218, 52), w=384, h=160)
        make_sign_tex(scene, "SignCoachDestDE", "KASSEL  .  TEAMBUS", (14, 16, 20), (250, 176, 30),
                      "KSV HESSEN 1893", (246, 248, 252), w=384, h=72)
    if scene.name == GLB_EIS_HUB:
        make_nvv_board_tex(scene, "SignNvvBoardDE")
        make_led_platform_tex(scene, "SignVorplatzLedDE")
    if scene.name == GLB_AUEPARK:
        make_sign_tex(scene, "SignAueTrailDE", "AUEPARK RUNDWEG 1.2 km", (28, 86, 54), (248, 250, 246),
                      "KARLS-AUE 650 m  .  SPORTHALLE 180 m", (236, 224, 156), w=512, h=128)
        make_auepark_map_tex(scene, "SignAueMapDE")
        make_sign_tex(scene, "SignEbikeDockDE", "AUEPARK E-BIKE", (200, 242, 240), (12, 48, 52),
                      "LEIHSTATION  .  24 H LADEN", (252, 224, 72), w=384, h=128)
    # Lightweight plaza/stadium timber bench wood material
    mb.register_solid_mat("PlazaBenchWoodDE", (0.44, 0.27, 0.13), roughness=0.78, metallic=0.0, spec=0.18)


def make_scoreboard_tex(scene, name: str, w=512, h=192):
    """Bespoke stadium video scoreboard texture: KSV Hessen Kassel vs guest + clock + sponsor ticker."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), (14, 20, 30))
    dr = ImageDraw.Draw(im)
    # Outer steel bezel
    dr.rectangle([2, 2, w - 3, h - 3], outline=(200, 206, 214), width=4)
    # Top header bar
    dr.rectangle([8, 8, w - 9, 44], fill=(24, 44, 92))
    _draw_centered(dr, (12, 6, w - 12, 46), "AUESTADION KASSEL", _load_font(28), (246, 248, 252))
    # Left home block (KSV red) & right guest block (blue)
    dr.rectangle([10, 52, 176, 146], fill=(158, 26, 26))
    _draw_centered(dr, (12, 54, 174, 144), "KSV", _load_font(42), (252, 250, 248))
    dr.rectangle([w - 176, 52, w - 10, 146], fill=(22, 58, 124))
    _draw_centered(dr, (w - 174, 54, w - 12, 144), "GAST", _load_font(42), (252, 250, 248))
    # Center scoreboard panel
    dr.rectangle([184, 50, w - 184, 148], fill=(10, 12, 16))
    _draw_centered(dr, (186, 52, w - 186, 148), "2 : 1", _load_font(56), (252, 224, 56))
    # Bottom ticker strip with digital clock + period
    dr.rectangle([8, 152, w - 9, h - 8], fill=(28, 34, 44))
    _draw_centered(dr, (14, 152, 190, h - 8), "78:42", _load_font(28), (252, 208, 56))
    _draw_centered(dr, (200, 152, w - 14, h - 8), "2. HALBZEIT  .  AUESTADION KASSEL", _load_font(20), (224, 230, 238))
    _save_baseline_jpeg(im, path, quality=82)
    return full


def make_nvv_board_tex(scene, name: str, w=384, h=256):
    """Crisp NVV tram/bus departure timetable board (Auestadion Hub A/B)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), (246, 248, 250))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, w - 3, h - 3], outline=(22, 28, 38), width=4)
    # NVV blue header bar
    dr.rectangle([6, 6, w - 7, 58], fill=(14, 66, 136))
    _draw_centered(dr, (12, 6, 116, 58), "NVV", _load_font(34), (252, 212, 48))
    _draw_centered(dr, (116, 8, w - 14, 56), "AUESTADION  A / B", _load_font(24), (248, 250, 252))
    # Sub-header line
    dr.rectangle([6, 58, w - 7, 82], fill=(232, 236, 240))
    _draw_centered(dr, (14, 58, 122, 82), "LINIE", _load_font(16), (40, 46, 56))
    _draw_centered(dr, (118, 58, 272, 82), "ZIEL", _load_font(16), (40, 46, 56))
    _draw_centered(dr, (268, 58, w - 16, 82), "ABFAHRT", _load_font(16), (40, 46, 56))
    rows = [
        ("RT 4", "DRUSELTAL", "3 min"),
        ("RT 5", "BAUNATAL", "7 min"),
        ("RT 6", "WOLFSANGER", "12 min"),
        ("RT 1", "WILLEMSHAEHEN", "16 min"),
        ("BUS 14", "AUESTADION", "21 min"),
    ]
    y0 = 86
    rh = 28
    for ri, (ln, dst, mins) in enumerate(rows):
        yb = y0 + ri * rh
        bg = (252, 252, 250) if ri % 2 == 0 else (238, 242, 246)
        dr.rectangle([6, yb, w - 7, yb + rh - 2], fill=bg)
        dr.rectangle([8, yb + 3, 70, yb + rh - 5], fill=(14, 66, 136))
        _draw_centered(dr, (8, yb + 2, 70, yb + rh - 4), ln, _load_font(15), (250, 250, 252))
        _draw_centered(dr, (74, yb + 2, 272, yb + rh - 4), dst, _load_font(16), (22, 26, 32))
        _draw_centered(dr, (268, yb + 2, w - 10, yb + rh - 4), mins, _load_font(17), (18, 104, 48))
    dr.rectangle([6, h - 22, w - 7, h - 6], fill=(28, 34, 44))
    _draw_centered(dr, (12, h - 23, w - 12, h - 5), "KASSELER VERKEHRS-GMBH  .  NVV", _load_font(14), (236, 240, 244))
    _save_baseline_jpeg(im, path, quality=82)
    return full


def make_led_platform_tex(scene, name: str, w=320, h=112):
    """Crisp dark-matrix DFI LED platform indicator (non-blown-out): yellow C/D VORPLATZ + green RT lines."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), (14, 18, 24))
    dr = ImageDraw.Draw(im)
    dr.rectangle([1, 1, w - 2, h - 2], outline=(58, 66, 78), width=2)
    # Top amber platform header bar
    dr.rectangle([8, 8, 126, 42], fill=(190, 138, 12))
    _draw_centered(dr, (8, 6, 126, 42), "C / D", _load_font(26), (16, 16, 14))
    _draw_centered(dr, (134, 6, w - 10, 42), "VORPLATZ", _load_font(26), (245, 190, 34))
    # Divider line
    dr.line([(8, 48), (w - 9, 48)], fill=(52, 58, 68), width=2)
    # Line 1: RT 4 -> DRUSELTAL 2 min (green LED text)
    dr.rectangle([8, 54, 72, 74], fill=(22, 98, 46))
    _draw_centered(dr, (8, 53, 72, 74), "RT 4", _load_font(17), (220, 250, 224))
    _draw_centered(dr, (76, 53, 232, 74), "DRUSELTAL", _load_font(18), (92, 232, 122))
    _draw_centered(dr, (230, 53, w - 10, 74), "2 min", _load_font(18), (245, 196, 36))
    # Line 2: RT 5 -> AUESTADION / BAUNATAL 6 min
    dr.rectangle([8, 79, 72, 100], fill=(22, 98, 46))
    _draw_centered(dr, (8, 78, 72, 100), "RT 5", _load_font(17), (220, 250, 224))
    _draw_centered(dr, (76, 78, 232, 100), "BAUNATAL", _load_font(18), (92, 232, 122))
    _draw_centered(dr, (230, 78, w - 10, 100), "6 min", _load_font(18), (245, 196, 36))
    _save_baseline_jpeg(im, path, quality=82)
    return full


def make_auepark_map_tex(scene, name: str, w=384, h=256):
    """Crisp Auepark Kassel park trail map & info lectern board."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), (238, 240, 232))
    dr = ImageDraw.Draw(im)
    dr.rectangle([2, 2, w - 3, h - 3], outline=(34, 46, 38), width=4)
    dr.rectangle([6, 6, w - 7, 46], fill=(28, 86, 54))
    _draw_centered(dr, (14, 6, w - 14, 46), "AUEPARK KASSEL", _load_font(26), (248, 250, 246))
    # Stylized green park zones & blue Fulda/Aue ponds
    dr.rectangle([14, 54, w - 15, h - 26], fill=(176, 214, 152), outline=(74, 96, 72), width=2)
    dr.ellipse([220, 68, 340, 150], fill=(124, 178, 214), outline=(72, 124, 164), width=2)
    dr.ellipse([48, 146, 150, 206], fill=(124, 178, 214), outline=(72, 124, 164), width=2)
    dr.rectangle([70, 78, 158, 126], fill=(198, 192, 170), outline=(110, 102, 86), width=2)
    dr.rectangle([248, 162, 332, 208], fill=(198, 192, 170), outline=(110, 102, 86), width=2)
    # Main promenade & trail ribbon
    dr.line([(34, 196), (120, 164), (198, 148), (270, 128), (350, 96)], fill=(226, 184, 78), width=6)
    dr.line([(198, 148), (216, 92), (270, 72)], fill=(226, 184, 78), width=4)
    # Red current-location dot
    dr.ellipse([190, 136, 214, 160], fill=(190, 36, 32), outline=(250, 250, 250), width=2)
    _draw_centered(dr, (14, h - 25, w - 14, h - 4), "STANDORT  .  RUNDWEG 1.2 km", _load_font(15), (28, 44, 34))
    _save_baseline_jpeg(im, path, quality=82)
    return full


# ==============================================================================
# World-space geometry helpers (consistent outward normals, terrain-grounded)
# ==============================================================================

def _flip_for_normal(scene, p0, p1, p2, p3, expected_n):
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    c = scene.to_local(*p2)
    if expected_n is None:
        return (p0, p1, p2, p3), False
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
        return (p0, p3, p2, p1), True
    return (p0, p1, p2, p3), False


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.5, smooth=False, expected_n=None, uv_rect=None):
    mat = rmat(mat)
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, expected_n)
    loc = [scene.to_local(*p) for p in pts]
    if uv_rect is not None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    else:
        inv = 1.0 / max(0.1, float(uv_scale))
        w = math.sqrt(sum((pts[1][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        h = math.sqrt(sum((pts[3][k] - pts[0][k]) ** 2 for k in range(3))) * inv
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
        if flipped:
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_box_world(scene, wx0, wx1, wy0, wy1, wz0, wz1, mat, uv_scale=2.5, skip_bottom=True):
    mat = rmat(mat)
    if wx1 < wx0:
        wx0, wx1 = wx1, wx0
    if wy1 < wy0:
        wy0, wy1 = wy1, wy0
    if wz1 < wz0:
        wz0, wz1 = wz1, wz0
    lx0, lx1 = wx0 - scene.anchor_x, wx1 - scene.anchor_x
    ly0, ly1 = -(wz1 - scene.anchor_z), -(wz0 - scene.anchor_z)
    lz0, lz1 = wy0 - scene.anchor_y, wy1 - scene.anchor_y
    scene.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), mat, uv_scale=1.0 / max(0.1, float(uv_scale)), skip_bottom=skip_bottom)


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.5, skip_bottom=True):
    """Build oriented 3D box in world (wx, wy, wz) centered at (cx, cz), yaw in degrees."""
    mat = rmat(mat)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    c000 = pt(u0, v0, wy0); c100 = pt(u1, v0, wy0); c110 = pt(u1, v1, wy0); c010 = pt(u0, v1, wy0)
    c001 = pt(u0, v0, wy1); c101 = pt(u1, v0, wy1); c111 = pt(u1, v1, wy1); c011 = pt(u0, v1, wy1)
    add_quad_world(scene, c001, c101, c111, c011, mat, uv_scale, expected_n=(0, 1, 0))
    if not skip_bottom:
        add_quad_world(scene, c000, c010, c110, c100, mat, uv_scale, expected_n=(0, -1, 0))
    add_quad_world(scene, c000, c100, c101, c001, mat, uv_scale, expected_n=(vu, 0, vv))
    add_quad_world(scene, c110, c010, c011, c111, mat, uv_scale, expected_n=(-vu, 0, -vv))
    add_quad_world(scene, c010, c000, c001, c011, mat, uv_scale, expected_n=(-cu, 0, -su))
    add_quad_world(scene, c100, c110, c111, c101, mat, uv_scale, expected_n=(cu, 0, su))


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=12, uv_scale=2.0, cap_top=True, cap_bottom=False):
    mat = rmat(mat)
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom, uv_scale=1.0 / max(0.1, float(uv_scale)))


def add_beam(scene, p0, p1, radius, mat, segs=6):
    """Build a 3D beam (square/hex strut) between two world 3D points p0, p1."""
    mat = rmat(mat)
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    # pick perpendicular basis
    if abs(uy) < 0.9:
        rx, ry, rz = -uz, 0.0, ux
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    rl = math.hypot(rx, ry, rz) or 1.0
    rx, ry, rz = rx / rl, ry / rl, rz / rl
    sx, sy, sz = (uy * rz - uz * ry, uz * rx - ux * rz, ux * ry - uy * rx)
    ring_a = []
    ring_b = []
    for k in range(segs):
        ang = math.tau * k / segs
        ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
        ox, oy, oz = rx * ca + sx * sa, ry * ca + sy * sa, rz * ca + sz * sa
        ring_a.append((a[0] + ox, a[1] + oy, a[2] + oz))
        ring_b.append((b[0] + ox, b[1] + oy, b[2] + oz))
    for k in range(segs):
        j = (k + 1) % segs
        add_quad_world(
            scene,
            (ring_a[k][0] + scene.anchor_x, a[1] - scene.anchor_y, -(ring_a[k][2] + scene.anchor_z)),
            (ring_a[j][0] + scene.anchor_x, a[1] - scene.anchor_y, -(ring_a[j][2] + scene.anchor_z)),
            (ring_b[j][0] + scene.anchor_x, b[1] - scene.anchor_y, -(ring_b[j][2] + scene.anchor_z)),
            (ring_b[k][0] + scene.anchor_x, b[1] - scene.anchor_y, -(ring_b[k][2] + scene.anchor_z)),
            mat,
            uv_scale=1.5,
            smooth=True,
        )


def add_beam_world(scene, p0, p1, radius, mat, segs=6):
    """Convenience wrapper: build a cylinder-like beam in world (wx, wy, wz) directly using local mesh verts."""
    # Triangle-prism beam for thin poles/handrails/braces (segs=3) saves ~35% GLB bytes with identical distant silhouette
    if radius <= 0.095 and segs >= 4:
        segs = 3
    elif radius <= 0.20 and segs > 4:
        segs = 4
    mat = rmat(mat)
    a = scene.to_local(*p0)
    b = scene.to_local(*p1)
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ux, uy, uz = dx / L, dy / L, dz / L
    if abs(uy) < 0.9:
        rx, ry, rz = -uz, 0.0, ux
    else:
        rx, ry, rz = 1.0, 0.0, 0.0
    rl = math.hypot(rx, ry, rz) or 1.0
    rx, ry, rz = rx / rl, ry / rl, rz / rl
    sx, sy, sz = (uy * rz - uz * ry, uz * rx - ux * rz, ux * ry - uy * rx)
    ring_a, ring_b = [], []
    for k in range(segs):
        ang = math.tau * k / segs
        ca, sa = math.cos(ang) * radius, math.sin(ang) * radius
        ox, oy, oz = rx * ca + sx * sa, ry * ca + sy * sa, rz * ca + sz * sa
        ring_a.append((a[0] + ox, a[1] + oy, a[2] + oz))
        ring_b.append((b[0] + ox, b[1] + oy, b[2] + oz))

    def to_world(pl):
        return (pl[0] + scene.anchor_x, pl[2] + scene.anchor_y, scene.anchor_z - pl[1])

    for k in range(segs):
        j = (k + 1) % segs
        add_quad_world(
            scene,
            to_world(ring_a[k]),
            to_world(ring_a[j]),
            to_world(ring_b[j]),
            to_world(ring_b[k]),
            mat,
            uv_scale=1.5,
            smooth=True,
        )


def add_fascia_sign(scene, wx, wy, wz, nx, nz, width, height, sign_mat, depth=0.24, double_sided=False):
    sign_mat = rmat(sign_mat)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    # Cycle 9 FIX: viewer's-right tangent in world (X East, Z South) is (nz, -nx) so u=0->u=1 reads left-to-right!
    tx, tz = nz, -nx
    hw, hh, hd = width * 0.5, height * 0.5, depth * 0.5

    def P(su, sy, sn):
        return (wx + tx * su * hw + nx * sn * hd, wy + sy * hh, wz + tz * su * hw + nz * sn * hd)

    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1), sign_mat,
                   expected_n=(nx, 0, nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    if double_sided:
        # Back face starts at P(1)=+tx (viewer's left from behind) -> reads left-to-right on back too
        add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), sign_mat,
                       expected_n=(-nx, 0, -nz), uv_rect=(0.0, 0.0, 1.0, 1.0))
    else:
        add_quad_world(scene, P(1, -1, -1), P(-1, -1, -1), P(-1, 1, -1), P(1, 1, -1), "DarkMetalFrameDE", expected_n=(-nx, 0, -nz))
    add_quad_world(scene, P(-1, 1, 1), P(1, 1, 1), P(1, 1, -1), P(-1, 1, -1), "DarkMetalFrameDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(1, -1, 1), P(1, -1, -1), P(-1, -1, -1), "DarkMetalFrameDE", expected_n=(0, -1, 0))
    add_quad_world(scene, P(-1, -1, 1), P(-1, 1, 1), P(-1, 1, -1), P(-1, -1, -1), "DarkMetalFrameDE", expected_n=(-tx, 0, -tz))
    add_quad_world(scene, P(1, -1, 1), P(1, 1, 1), P(1, 1, -1), P(1, -1, -1), "DarkMetalFrameDE", expected_n=(tx, 0, tz))


def safe_spot(scene, wx, wz, blk, pad=0.75, max_r=8.0, margin=1.2):
    """Nudge (wx, wz) clear of GM_ASPHALT and strictly inside sub-block blk bounds."""
    fsb = scene.fsb
    rx0, rx1, rz0, rz1 = rect_of(blk)
    bx0, bx1, bz0, bz1 = max(BBOX[0] + 1.0, rx0 + margin), min(BBOX[1] - 1.0, rx1 - margin), max(BBOX[2] + 1.0, rz0 + margin), min(BBOX[3] - 1.0, rz1 - margin)

    def ok(x, z):
        if not (bx0 <= x <= bx1 and bz0 <= z <= bz1):
            return False
        if blk_of(x, z) != blk:
            return False
        if fsb.has_asphalt_pad(x, z, pad=pad):
            return False
        if scene.is_asphalt(x, z):
            return False
        return True

    if ok(wx, wz):
        return wx, wz
    for r in (0.8, 1.5, 2.3, 3.2, 4.3, 5.6, 7.2, max_r):
        for k in range(12):
            a = math.tau * k / 12.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if ok(tx, tz):
                return tx, tz
    # fallback: clamp inside block rect
    return max(bx0, min(bx1, wx)), max(bz0, min(bz1, wz))


def add_bench_safe(scene, blk, wx, wz, yaw_deg=0.0, length=1.80):
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.9, max_r=8.0, margin=1.5)
    try:
        furniture_de.add_german_park_bench(scene, pos_xz=(wx, wz), yaw=yaw_deg, length=length)
    except Exception as exc:
        print(f"  [warn] bench skipped: {exc}")


def add_planter_safe(scene, blk, wx, wz, yaw_deg=0.0, seed=42):
    wx, wz = safe_spot(scene, wx, wz, blk, pad=1.1, max_r=8.0, margin=2.0)
    try:
        furniture_de.add_hex_concrete_planter(scene, pos_xz=(wx, wz), yaw=yaw_deg, seed=seed)
    except Exception as exc:
        print(f"  [warn] planter skipped: {exc}")


def add_bollard_safe(scene, blk, wx, wz, style="drop_post"):
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.55, max_r=6.0, margin=1.2)
    try:
        furniture_de.add_stvo_bollard(scene, pos_xz=(wx, wz), yaw=0.0, style=style)
    except Exception as exc:
        print(f"  [warn] bollard skipped: {exc}")


def add_nvv_pylon_safe(scene, blk, wx, wz, yaw_deg=0.0):
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.85, max_r=9.0, margin=1.8)
    try:
        furniture_de.add_nvv_stop_pylon(scene, pos_xz=(wx, wz), yaw=yaw_deg)
    except Exception as exc:
        print(f"  [warn] NVV pylon skipped: {exc}")


def add_light_bench(scene, blk, wx, wz, yaw_deg=0.0, length=1.75):
    """Lightweight grounded park/plaza bench (6 boxes, ~120 verts) for tight byte-budget sub-blocks."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.9, max_r=8.0, margin=1.5)
    gy = scene.ground_y(wx, wz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    hl = length * 0.5

    def pt(u, v):
        return (wx + u * cu + v * vu, wz + u * su + v * vv)

    # 2 cast steel leg frames (buried 0.15m)
    for du in (-hl + 0.20, hl - 0.20):
        px, pz = pt(du, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.035, 0.035, gy - 0.18, gy + 0.43, -0.22, 0.22, "StadiumSteelDE", uv_scale=1.5)
    # 2 backrest support posts
    for du in (-hl + 0.20, hl - 0.20):
        px, pz = pt(du, -0.21)
        add_oriented_box(scene, px, pz, yaw_deg, -0.030, 0.030, gy + 0.40, gy + 0.86, -0.025, 0.025, "StadiumSteelDE", uv_scale=1.5)
    # Timber seat slat block + backrest slat block
    px, pz = pt(0.0, 0.03)
    add_oriented_box(scene, px, pz, yaw_deg, -hl, hl, gy + 0.43, gy + 0.485, -0.20, 0.22, "PlazaBenchWoodDE", uv_scale=1.5)
    px, pz = pt(0.0, -0.225)
    add_oriented_box(scene, px, pz, yaw_deg, -hl, hl, gy + 0.56, gy + 0.86, -0.028, 0.028, "PlazaBenchWoodDE", uv_scale=1.5)


def add_tactile_landing_pad(scene, cx, cz, sx=1.80, sz=1.70, blk=2, y_off=0.020):
    """Terrain-conforming tactile yellow crossing landing pad (2x2 grid + buried -0.22m skirt + raised rib bars).
    Returns True if placed clear of GM_ASPHALT, False otherwise."""
    fsb = scene.fsb
    hx, hz = sx * 0.5, sz * 0.5
    # Check 3x3 grid corners & center clear of asphalt
    for ix in range(3):
        for iz in range(3):
            qx = cx - hx + sx * ix / 2.0
            qz = cz - hz + sz * iz / 2.0
            if blk_of(qx, qz) != blk or fsb.has_asphalt(qx, qz) or fsb.has_asphalt_pad(qx, qz, pad=0.10):
                return False
    # 2x2 terrain-conforming top grid
    nx, nz = 2, 2
    pts = []
    for ix in range(nx + 1):
        x = cx - hx + sx * ix / nx
        row = []
        for iz in range(nz + 1):
            z = cz - hz + sz * iz / nz
            row.append((x, scene.ground_y(x, z) + y_off, z))
        pts.append(row)
    for ix in range(nx):
        for iz in range(nz):
            p00, p10, p11, p01 = pts[ix][iz], pts[ix + 1][iz], pts[ix + 1][iz + 1], pts[ix][iz + 1]
            add_quad_world(scene, p00, p10, p11, p01, "TactileYellowDE", uv_scale=1.6, expected_n=(0, 1, 0))
    # Raised tactile guidance rib bars (5 thin strips along X, lifted +0.009 m -> connected & grounded)
    for ri in range(5):
        rz = cz - hz + 0.22 + (sz - 0.44) * ri / 4.0
        for ix in range(nx):
            x0 = cx - hx + sx * ix / nx
            x1 = cx - hx + sx * (ix + 1) / nx
            y0 = scene.ground_y(x0, rz) + y_off + 0.009
            y1 = scene.ground_y(x1, rz) + y_off + 0.009
            add_quad_world(scene, (x0, y0, rz - 0.035), (x1, y1, rz - 0.035),
                           (x1, y1, rz + 0.035), (x0, y0, rz + 0.035),
                           "CoachBayYellowDarkDE", uv_scale=1.2, expected_n=(0, 1, 0))
    # Buried perimeter skirts (-0.22m) to guarantee 0 levitation on sloped landings
    top_e = [pts[ix][0] for ix in range(nx + 1)]
    bot_e = [(x, y - 0.22, z) for (x, y, z) in top_e]
    for ix in range(nx):
        add_quad_world(scene, bot_e[ix], bot_e[ix + 1], top_e[ix + 1], top_e[ix], "CoachBayYellowDarkDE",
                       uv_scale=1.5, expected_n=(0, 0, -1))
    top_s = [pts[nx][iz] for iz in range(nz + 1)]
    bot_s = [(x, y - 0.22, z) for (x, y, z) in top_s]
    for iz in range(nz):
        add_quad_world(scene, bot_s[iz], bot_s[iz + 1], top_s[iz + 1], top_s[iz], "CoachBayYellowDarkDE",
                       uv_scale=1.5, expected_n=(1, 0, 0))
    return True


def add_nvv_departure_board(scene, wx, wz, nx, nz, blk=2, width=1.42, height=0.96):
    """Crisp double-sided NVV tram departure timetable board on twin galvanized posts with concrete footings & rain hood."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.80, max_r=8.0, margin=1.8)
    gy = float(scene.ground_y(wx, wz))
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    # Twin galvanized posts at +/- 0.52 m along board width + concrete footings
    for sgn in (-0.52, 0.52):
        px, pz = wx + tx * sgn, wz + tz * sgn
        g_p = float(scene.ground_y(px, pz))
        add_cyl_world(scene, px, pz, g_p - 0.45, g_p + 2.66, 0.046, "GalvSteelDE", segs=6, cap_top=True)
        add_box_world(scene, px - 0.16, px + 0.16, g_p - 0.40, g_p + 0.16, pz - 0.16, pz + 0.16, "StadiumConcreteDE", uv_scale=1.5)
    cy = gy + 2.08
    # Double-sided departure board: crisp NVV timetable on both sides + rain hood
    add_fascia_sign(scene, wx, cy, wz, nx, nz, width=width, height=height, sign_mat="SignNvvBoardDE", depth=0.14, double_sided=True)
    # Dark steel rain hood cap + top NVV blue header accent bar
    add_beam_world(scene, (wx - tx * 0.78, gy + 2.64, wz - tz * 0.78),
                   (wx + tx * 0.78, gy + 2.64, wz + tz * 0.78), 0.075, "DarkMetalFrameDE", segs=4)
    add_beam_world(scene, (wx - nx * 0.12, gy + 2.62, wz - nz * 0.12),
                   (wx + nx * 0.16, gy + 2.62, wz + nz * 0.16), 0.045, "DarkMetalFrameDE", segs=3)
    scene.register_collision_box(f"{scene.name}_nvv_board_{len(scene.collision_boxes) + 1:02d}", "post",
                                 wx, wz, 1.5, 0.24, -math.degrees(math.atan2(nz, nx)), gy, 2.7)


def add_hub_glass_railing(scene, p0, p1, blk=2, h_m=1.06, n_posts=None):
    """Galvanized post-and-rail glass windbreak railing between p0 and p1 (buried posts, BusShelterGlassDE panels).
    Returns True if placed clear of GM_ASPHALT, False otherwise."""
    fsb = scene.fsb
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.5:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    n_bays = max(2, int(round(L / 2.6))) if n_posts is None else max(1, int(n_posts))
    # Verify centerline + edges clear of asphalt and inside block
    for k in range(n_bays * 2 + 1):
        t = k / (n_bays * 2.0)
        cx_q, cz_q = x0 + dx * t, z0 + dz * t
        for lat in (-0.10, 0.0, 0.10):
            qx, qz = cx_q + vx * lat, cz_q + vz * lat
            if blk_of(qx, qz) != blk or fsb.has_asphalt(qx, qz) or fsb.has_asphalt_pad(qx, qz, pad=0.24):
                return False
    # Nodes (n_bays + 1 stations)
    nodes = []
    for i in range(n_bays + 1):
        t = i / n_bays
        px, pz = x0 + dx * t, z0 + dz * t
        nodes.append((px, float(scene.ground_y(px, pz)), pz))
    # Buried galvanized posts with cap
    for (px, gy, pz) in nodes:
        add_cyl_world(scene, px, pz, gy - 0.40, gy + h_m + 0.03, 0.044, "GalvSteelDE", segs=6, cap_top=True)
    # Bottom shoe rail (+0.16 m) & top handrail (+h_m)
    for i in range(n_bays):
        ax, gaya, az = nodes[i]
        bx, gyb, bz = nodes[i + 1]
        add_beam_world(scene, (ax, gaya + h_m, az), (bx, gyb + h_m, bz), 0.036, "GalvSteelDE", segs=4)
        add_beam_world(scene, (ax, gaya + 0.15, az), (bx, gyb + 0.15, bz), 0.034, "GalvSteelDE", segs=3)
        # Tinted safety glass infill panel touching both posts & rails (double-sided BusShelterGlassDE)
        add_quad_world(scene, (ax, gaya + 0.18, az), (bx, gyb + 0.18, bz),
                       (bx, gyb + h_m - 0.03, bz), (ax, gaya + h_m - 0.03, az),
                       "BusShelterGlassDE", uv_scale=1.6, expected_n=(vx, 0, vz))
    return True


def add_coach_bay_markings(scene, x0, x1, z0, z1, y_off=0.022, edge_w=0.14, hatch=True):
    """Crisp painted yellow/white tour-coach bay outline (conforms to terrain, 0 road hits, 0 levitation)."""
    fsb = scene.fsb
    # Verify perimeter & interior samples clear of asphalt
    for ix in range(5):
        for iz in range(4):
            qx = x0 + (x1 - x0) * ix / 4.0
            qz = z0 + (z1 - z0) * iz / 3.0
            if fsb.has_asphalt(qx, qz) or fsb.has_asphalt_pad(qx, qz, pad=0.16):
                return False

    def paint_rect(rx0, rx1, rz0, rz1, mat, lift=0.0, nseg=2):
        for k in range(nseg):
            xa = rx0 + (rx1 - rx0) * k / nseg
            xb = rx0 + (rx1 - rx0) * (k + 1) / nseg
            # 2-point slope strip along X
            ya0 = scene.ground_y(xa, rz0) + y_off + lift
            ya1 = scene.ground_y(xa, rz1) + y_off + lift
            yb0 = scene.ground_y(xb, rz0) + y_off + lift
            yb1 = scene.ground_y(xb, rz1) + y_off + lift
            add_quad_world(scene, (xa, ya0, rz0), (xb, yb0, rz0), (xb, yb1, rz1), (xa, ya1, rz1),
                           mat, uv_scale=1.4, expected_n=(0, 1, 0))

    W = x1 - x0
    D = z1 - z0
    # Yellow perimeter border frame (outer edge + inner edge, 0.14m thick lines subdivided along length)
    nx_s = max(3, int(round(W / 3.0)))
    nz_s = max(2, int(round(D / 2.0)))
    # North (-Z) and South (+Z) yellow edges along X
    for z_edge, dz_s in ((z0, 1.0), (z1 - edge_w, 1.0)):
        for k in range(nx_s):
            xa = x0 + W * k / nx_s
            xb = x0 + W * (k + 1) / nx_s
            za, zb = z_edge, z_edge + edge_w
            y0a, y0b = scene.ground_y(xa, za) + y_off, scene.ground_y(xb, za) + y_off
            y1a, y1b = scene.ground_y(xa, zb) + y_off, scene.ground_y(xb, zb) + y_off
            add_quad_world(scene, (xa, y0a, za), (xb, y0b, za), (xb, y1b, zb), (xa, y1a, zb),
                           "CoachBayYellowDE", uv_scale=1.4, expected_n=(0, 1, 0))
    # West (-X) and East (+X) yellow edges along Z
    for x_edge in (x0, x1 - edge_w):
        for k in range(nz_s):
            za = z0 + D * k / nz_s
            zb = z0 + D * (k + 1) / nz_s
            xa, xb = x_edge, x_edge + edge_w
            y0a, y0b = scene.ground_y(xa, za) + y_off, scene.ground_y(xa, zb) + y_off
            y1a, y1b = scene.ground_y(xb, za) + y_off, scene.ground_y(xb, zb) + y_off
            add_quad_world(scene, (xa, y0a, za), (xa, y0b, zb), (xb, y1b, zb), (xb, y1a, za),
                           "CoachBayYellowDE", uv_scale=1.4, expected_n=(0, 1, 0))
    # Crisp white centre guide dashed line along coach wheel axis (3 dashes)
    zc = 0.5 * (z0 + z1)
    for di in range(3):
        cx0 = x0 + W * (0.24 + di * 0.21)
        cx1 = cx0 + W * 0.10
        paint_rect(cx0, cx1, zc - 0.06, zc + 0.06, "WhiteStripeDE", lift=0.005, nseg=2)
    # Crisp white nose & tail transverse T-stop bars at both ends of bay
    for xe in (x0 + 0.32, x1 - 0.46):
        paint_rect(xe, xe + 0.14, z0 + 0.26, z1 - 0.26, "WhiteStripeDE", lift=0.005, nseg=1)
    # Diagonal yellow hatch ticks at the 4 corner shoulders for authentic German Reisebus bay look
    if hatch:
        for (hx, hz, sgnx) in ((x0 + 0.30, z0 + 0.30, 1), (x1 - 0.30, z0 + 0.30, -1),
                               (x0 + 0.30, z1 - 0.30, 1), (x1 - 0.30, z1 - 0.30, -1)):
            hx2 = hx + sgnx * 0.55
            pA = (hx, scene.ground_y(hx, hz - 0.05) + y_off, hz - 0.05)
            pB = (hx, scene.ground_y(hx, hz + 0.05) + y_off, hz + 0.05)
            pC = (hx2, scene.ground_y(hx2, hz + 0.05) + y_off, hz + 0.05)
            pD = (hx2, scene.ground_y(hx2, hz - 0.05) + y_off, hz - 0.05)
            add_quad_world(scene, pA, pB, pC, pD, "CoachBayYellowDE", uv_scale=1.4, expected_n=(0, 1, 0))
    return True


def add_park_trash_bin(scene, wx, wz, blk=3, yaw_deg=0.0):
    """German park steel Abfallbehaelter: buried post, dark green drum, steel rim/lid & opening hood."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.65, max_r=6.0, margin=1.5)
    gy = float(scene.ground_y(wx, wz))
    # Buried steel center post
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + 1.14, 0.052, "DarkMetalFrameDE", segs=6, cap_top=True)
    # Cylindrical dark green bin drum
    add_cyl_world(scene, wx, wz, gy + 0.50, gy + 1.08, 0.21, "ParkBinGreenDE", segs=10, cap_top=True)
    # Dark steel collar + domed lid hood
    add_cyl_world(scene, wx, wz, gy + 1.07, gy + 1.13, 0.228, "StadiumSteelDE", segs=10, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 1.13, gy + 1.22, 0.19, "DarkMetalFrameDE", segs=10, cap_top=True)
    # Subtle recycle/collection band ring around drum
    add_cyl_world(scene, wx, wz, gy + 0.78, gy + 0.84, 0.216, "GalvSteelDE", segs=10, cap_top=False)
    # Hood opening block on top
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.14, 0.14, gy + 1.22, gy + 1.30, -0.15, 0.15, "DarkMetalFrameDE", uv_scale=1.2)


def add_u_bike_rack_cluster(scene, wx, wz, yaw_deg=0.0, n_hoops=3, spacing=0.88, blk=3):
    """Cluster of U-shaped galvanized steel bicycle hoops along row axis yaw_deg (legs buried -0.30m)."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    for i in range(n_hoops):
        u_off = (i - 0.5 * (n_hoops - 1)) * spacing
        cx, cz = wx + u_off * cu, wz + u_off * su
        cx, cz = safe_spot(scene, cx, cz, blk, pad=0.55, max_r=4.5, margin=1.2)
        gy = float(scene.ground_y(cx, cz))
        # Inverted U hoop: 2 legs (-0.45,+0.45 along perpendicular) + top crossbar + mid brace bar
        pL0 = (cx - vu * 0.44, gy, cz - vv * 0.44)
        pR0 = (cx + vu * 0.44, gy, cz + vv * 0.44)
        add_cyl_world(scene, pL0[0], pL0[2], gy - 0.30, gy + 0.86, 0.034, "GalvSteelDE", segs=6, cap_top=True)
        add_cyl_world(scene, pR0[0], pR0[2], gy - 0.30, gy + 0.86, 0.034, "GalvSteelDE", segs=6, cap_top=True)
        add_beam_world(scene, (pL0[0], gy + 0.86, pL0[2]), (pR0[0], gy + 0.86, pR0[2]), 0.034, "GalvSteelDE", segs=4)
        add_beam_world(scene, (pL0[0], gy + 0.46, pL0[2]), (pR0[0], gy + 0.46, pR0[2]), 0.026, "GalvSteelDE", segs=3)


def add_auepark_signpost(scene, wx, wz, yaw_deg=0.0):
    """Crisp timber Auepark walking-trail signpost cluster: treated timber post + 4 fanned directional fingerboards."""
    wx, wz = safe_spot(scene, wx, wz, 3, pad=0.65, max_r=6.0, margin=1.5)
    gy = float(scene.ground_y(wx, wz))
    # Buried treated timber post (0.17m square) + steel post cap
    add_oriented_box(scene, wx, wz, yaw_deg, -0.085, 0.085, gy - 0.45, gy + 2.82, -0.085, 0.085, "AueTrailTimberDE", uv_scale=1.2)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.12, 0.12, gy + 2.82, gy + 2.90, -0.12, 0.12, "DarkMetalFrameDE", uv_scale=1.2)
    # 4 staggered directional fingerboards pointing in 4 fanned compass quadrants
    finger_specs = [
        (gy + 2.45, yaw_deg - 28.0),
        (gy + 2.12, yaw_deg + 42.0),
        (gy + 1.78, yaw_deg + 122.0),
        (gy + 1.42, yaw_deg + 198.0),
    ]
    for fy, arm_deg in finger_specs:
        ar = math.radians(arm_deg)
        ax, az = math.cos(ar), math.sin(ar)
        nx, nz = -az, ax  # horizontal board face normal perpendicular to arm
        cx = wx + ax * 0.65
        cz = wz + az * 0.65
        add_fascia_sign(scene, cx, fy, cz, nx, nz, width=1.16, height=0.27, sign_mat="SignAueTrailDE", depth=0.04, double_sided=True)
        # Pointed forest-green arrow tip extending 0.17m beyond board outer end along arm
        tip_cx = wx + ax * 1.30
        tip_cz = wz + az * 1.30
        add_oriented_box(scene, tip_cx, tip_cz, arm_deg, 0.0, 0.17, fy - 0.105, fy + 0.105, -0.035, 0.035,
                         "ParkBinGreenDE", uv_scale=1.2)


def add_auepark_map_lectern(scene, wx, wz, nx, nz, blk=3):
    """Timber & steel angled Auepark trail map lectern with crisp AUEPARK KASSEL map board."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.85, max_r=7.0, margin=1.8)
    gy = float(scene.ground_y(wx, wz))
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = nz, -nx
    # 2 concrete footings + timber/steel side supports
    for sgn in (-0.40, 0.40):
        px, pz = wx + tx * sgn, wz + tz * sgn
        add_box_world(scene, px - 0.14, px + 0.14, gy - 0.35, gy + 0.12, pz - 0.14, pz + 0.14, "StadiumConcreteDE", uv_scale=1.4)
        add_oriented_box(scene, px, pz, math.degrees(math.atan2(nz, nx)), -0.05, 0.05, gy + 0.05, gy + 0.96, -0.06, 0.06, "AueTrailTimberDE", uv_scale=1.2)
    # Angled map board tilted 58 deg from horizontal facing (nx, nz): bottom near viewer (gy+0.58), top away (gy+1.12)
    cy = gy + 0.86
    half_w = 0.52
    # Local board vectors: u along tx/tz, v tilted up & away along (-nx, +0.85 vertical, -nz)
    vx_b, vy_b, vz_b = -nx * 0.50, 0.86, -nz * 0.50
    p_bl = (wx - tx * half_w - vx_b * 0.42, cy - vy_b * 0.42, wz - tz * half_w - vz_b * 0.42)
    p_br = (wx + tx * half_w - vx_b * 0.42, cy - vy_b * 0.42, wz + tz * half_w - vz_b * 0.42)
    p_tr = (wx + tx * half_w + vx_b * 0.42, cy + vy_b * 0.42, wz + tz * half_w + vz_b * 0.42)
    p_tl = (wx - tx * half_w + vx_b * 0.42, cy + vy_b * 0.42, wz - tz * half_w + vz_b * 0.42)
    # Upward/outward board normal ~ (nx*0.86, 0.50, nz*0.86)
    bn = (nx * 0.86, 0.50, nz * 0.86)
    add_quad_world(scene, p_bl, p_br, p_tr, p_tl, "SignAueMapDE", expected_n=bn, uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Dark metal frame rim around map board + timber backing slab
    off = (-nx * 0.045, -0.025, -nz * 0.045)
    add_quad_world(scene, (p_tr[0] + off[0], p_tr[1] + off[1], p_tr[2] + off[2]),
                   (p_tl[0] + off[0], p_tl[1] + off[1], p_tl[2] + off[2]),
                   (p_bl[0] + off[0], p_bl[1] + off[1], p_bl[2] + off[2]),
                   (p_br[0] + off[0], p_br[1] + off[1], p_br[2] + off[2]),
                   "DarkMetalFrameDE", expected_n=(-bn[0], -bn[1], -bn[2]))
    # Small top hood spanning board width (v) and depth along nx (u)
    add_oriented_box(scene, wx, wz, math.degrees(math.atan2(nz, nx)), -0.06, 0.24, gy + 1.13, gy + 1.18, -0.56, 0.56, "AueTrailTimberDE", uv_scale=1.2)


def add_light_planter(scene, blk, wx, wz, yaw_deg=0.0, seed=1):
    """Ultra-light planted concrete bowl planter (octagonal bowl + dark soil + crossed BotanicalLeafMaskDE shrub cards)."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.95, max_r=8.0, margin=1.8)
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.15, gy + 0.52, 0.58, "StadiumConcreteDE", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.52, gy + 0.57, 0.60, "StadiumConcreteDarkDE", segs=8, cap_top=True)
    rng = random.Random(int(seed))
    # Crossed leafy ALPHA_MASK shrub cards + grounded dark core from bowl interior
    add_cyl_world(scene, wx, wz, gy + 0.45, gy + 0.74, 0.42, "BotanicalLeafDarkDE", segs=6, cap_top=True)
    for k in range(4):
        ang = (seed * 1.7) + k * (math.pi / 4.0) + rng.uniform(-0.18, 0.18)
        u_vec = (math.cos(ang) * 0.48, 0.05, math.sin(ang) * 0.48)
        v_vec = (-math.sin(ang) * 0.44, 0.10, math.cos(ang) * 0.44)
        c_loc = scene.to_local(wx, gy + 0.88 + 0.04 * (k % 2), wz)
        scene.add_foliage_card(c_loc, u_vec, v_vec, 0.46, 0.44, mat_name="BotanicalLeafMaskDE")


def add_curbside_parallel_bay(scene, x0, x1, z0, z1, blk, cars=None):
    """Marked 2-stall parallel cobble curbside parking bay with grounded sculpted compact cars (0 wheel sink)."""
    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    try:
        scene.add_parking_bay(corners, bays=2, angle_deg=0, surface="cobble_cool_de", with_cars=False, depth=z1 - z0)
    except Exception as exc:
        print(f"  [warn] curbside bay ({x0},{z0}) skipped: {exc}")
        return
    y_fn = scene.parking_surfaces[-1]["y_fn"] if scene.parking_surfaces else None
    bw = (x1 - x0) / 2.0
    cz = 0.5 * (z0 + z1)
    from mapkit import terrain_math as _tm
    for (slot, style, col) in (cars or []):
        cx = x0 + (slot + 0.5) * bw
        # Validate car footprint against GM_ASPHALT (3x3 grid, yaw=0: length along X, width along Z)
        ok = True
        for su in (-0.42, 0.0, 0.42):
            for sv in (-0.42, 0.0, 0.42):
                if blk_of(cx + su * 4.4, cz + sv * 1.72) != blk or _tm.is_asphalt(scene.fsb, cx + su * 4.4, cz + sv * 1.72):
                    ok = False
                    break
            if not ok:
                break
        if not ok:
            continue
        y_bay = y_fn(cx, cz) if y_fn else scene.ground_y(cx, cz) + 0.02
        add_parked_car_compact(scene, (cx, cz), 0.0, style=style, color=col, base_y_override=y_bay)


def add_bus_road_stencil(scene, cx, cz, width=3.4, height=1.35, y_off=0.025):
    """Cycle 8: Crisp painted white 'BUS' road apron stencil conforming to terrain (+y_off, 0 road hits, 0 levitation)."""
    fsb = scene.fsb
    hw = width * 0.5
    hh = height * 0.5
    # Validate stencil bounds clear of GM_ASPHALT
    for sx in (-hw - 0.1, 0.0, hw + 0.1):
        for sz in (-hh - 0.1, 0.0, hh + 0.1):
            if scene.is_asphalt(cx + sx, cz + sz) or fsb.has_asphalt_pad(cx + sx, cz + sz, pad=0.16):
                return False

    def paint_strip(x0, x1, z0, z1, lift=0.0, nseg=2):
        # Subdivide along longer axis so quad hugs terrain smoothly
        if (x1 - x0) >= (z1 - z0):
            for k in range(nseg):
                xa = x0 + (x1 - x0) * k / nseg
                xb = x0 + (x1 - x0) * (k + 1) / nseg
                ya0 = scene.ground_y(xa, z0) + y_off + lift
                ya1 = scene.ground_y(xa, z1) + y_off + lift
                yb0 = scene.ground_y(xb, z0) + y_off + lift
                yb1 = scene.ground_y(xb, z1) + y_off + lift
                add_quad_world(scene, (xa, ya0, z0), (xb, yb0, z0), (xb, yb1, z1), (xa, ya1, z1),
                               "WhiteStripeDE", expected_n=(0, 1, 0))
        else:
            for k in range(nseg):
                za = z0 + (z1 - z0) * k / nseg
                zb = z0 + (z1 - z0) * (k + 1) / nseg
                y0a = scene.ground_y(x0, za) + y_off + lift
                y0b = scene.ground_y(x0, zb) + y_off + lift
                y1a = scene.ground_y(x1, za) + y_off + lift
                y1b = scene.ground_y(x1, zb) + y_off + lift
                add_quad_world(scene, (x0, y0a, za), (x1, y1a, za), (x1, y1b, zb), (x0, y0b, zb),
                               "WhiteStripeDE", expected_n=(0, 1, 0))

    def rect(rx0, rx1, rz0, rz1):
        paint_strip(cx + rx0, cx + rx1, cz + rz0, cz + rz1, nseg=2)

    # 3 crisp block letters 'B', 'U', 'S' spanning width=3.4m, height=1.25m, stroke=0.26m
    H_l = 1.25
    y0, y1 = -H_l * 0.5, H_l * 0.5
    ym = 0.0
    sw = 0.24
    # Letter B (x = -1.45 .. -0.52, width 0.93)
    bx0, bx1 = -1.48, -0.56
    rect(bx0, bx0 + sw, y0, y1)                       # left stem
    rect(bx0 + sw, bx1, y1 - sw, y1)                  # top bar
    rect(bx0 + sw, bx1, ym - sw * 0.5, ym + sw * 0.5) # mid bar
    rect(bx0 + sw, bx1, y0, y0 + sw)                  # bottom bar
    rect(bx1 - sw, bx1, ym, y1 - sw)                  # upper right loop
    rect(bx1 - sw, bx1, y0 + sw, ym)                  # lower right loop
    # Letter U (x = -0.36 .. +0.52, width 0.88)
    ux0, ux1 = -0.36, 0.52
    rect(ux0, ux0 + sw, y0, y1)                       # left stem
    rect(ux1 - sw, ux1, y0, y1)                       # right stem
    rect(ux0 + sw, ux1 - sw, y0, y0 + sw)             # bottom bar
    # Letter S (x = +0.64 .. +1.56, width 0.92)
    sx0, sx1 = 0.64, 1.56
    rect(sx0, sx1, y1 - sw, y1)                       # top bar
    rect(sx0, sx1, ym - sw * 0.5, ym + sw * 0.5)      # mid bar
    rect(sx0, sx1, y0, y0 + sw)                       # bottom bar
    rect(sx0, sx0 + sw, ym, y1 - sw)                  # upper-left stem
    rect(sx1 - sw, sx1, y0 + sw, ym)                  # lower-right stem
    return True


def add_urban_bollard_light(scene, wx, wz, blk=2):
    """Cycle 9: Lean 8-seg anthracite urban steel bollard with white reflective collar (~64 verts vs 799)."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.55, max_r=6.0, margin=1.2)
    gy = float(scene.ground_y(wx, wz))
    add_cyl_world(scene, wx, wz, gy - 0.20, gy + 0.045, 0.095, "DarkMetalFrameDE", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.045, gy + 0.84, 0.058, "StadiumSteelDE", segs=8, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.67, gy + 0.77, 0.062, "RoofCopingPaleDE", segs=8, cap_top=False)
    add_cyl_world(scene, wx, wz, gy + 0.84, gy + 0.91, 0.040, "DarkMetalFrameDE", segs=8, cap_top=True)


def add_bike_or_scooter(scene, wx, wz, yaw_deg=0.0, kind="bike", frame_mat="BikeFrameBlueDE", ground_offset=0.0):
    """Cycle 8: Lightweight sculpted commuter bicycle / kick-scooter locked at Auepark racks/dock.
    Wheels rest flush at local terrain (0 levitation, 0 wheel sink)."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    gy = float(scene.ground_y(wx, wz)) + ground_offset

    def LW(u, v, y):
        return (wx + u * cu + v * vu, gy + y, wz + u * su + v * vv)

    def ring_wheel(u_c, radius=0.33, tire_r=0.028, segs=10):
        # 2 concentric rings in local u-y plane with thin side faces -> crisp wheel, flush at y=radius
        for side, mat_w in ((-0.020, "CarTireDE"), (0.020, "CarRimDE")):
            rr = radius if mat_w == "CarTireDE" else radius - tire_r * 0.75
            for i in range(segs):
                a0 = math.tau * i / segs
                a1 = math.tau * (i + 1) / segs
                p0 = LW(u_c + math.cos(a0) * rr, side, radius + math.sin(a0) * rr)
                p1 = LW(u_c + math.cos(a1) * rr, side, radius + math.sin(a1) * rr)
                add_beam_world(scene, p0, p1, 0.022 if mat_w == "CarTireDE" else 0.012, mat_w, segs=4)
        # Hub + 4 thin spoke rods
        hub_p0 = LW(u_c, -0.024, radius)
        hub_p1 = LW(u_c, 0.024, radius)
        add_beam_world(scene, hub_p0, hub_p1, 0.032, "CarRimDE", segs=5)
        for k in range(4):
            ang = k * (math.pi / 4.0)
            sp0 = LW(u_c - math.cos(ang) * radius * 0.85, 0.0, radius - math.sin(ang) * radius * 0.85)
            sp1 = LW(u_c + math.cos(ang) * radius * 0.85, 0.0, radius + math.sin(ang) * radius * 0.85)
            add_beam_world(scene, sp0, sp1, 0.008, "GalvSteelDE", segs=3)

    if kind == "scooter":
        # Compact e-scooter (optional) with tiny wheels & deck
        ring_wheel(-0.42, radius=0.11, tire_r=0.022, segs=8)
        ring_wheel(0.45, radius=0.11, tire_r=0.022, segs=8)
        # Low deck slab
        add_oriented_box(scene, wx, wz, yaw_deg, -0.38, 0.34, gy + 0.11, gy + 0.16, -0.075, 0.075, "DarkMetalFrameDE", uv_scale=1.2)
        # Steering stem tilted upright
        add_beam_world(scene, LW(0.42, 0.0, 0.12), LW(0.34, 0.0, 1.02), 0.024, frame_mat, segs=5)
        add_beam_world(scene, LW(0.34, -0.22, 1.02), LW(0.34, 0.22, 1.02), 0.018, "BikeSaddleDE", segs=4)
        return

    # Commuter / e-bike: front wheel at u=+0.52, rear wheel at u=-0.52, wheel radius 0.33m
    wb_f, wb_r = 0.54, -0.54
    ring_wheel(wb_f, radius=0.33)
    ring_wheel(wb_r, radius=0.33)
    # Bottom bracket & seat tube junction, head tube
    bb = LW(-0.04, 0.0, 0.34)
    head_b = LW(0.42, 0.0, 0.68)
    head_t = LW(0.39, 0.0, 0.86)
    seat_t = LW(-0.20, 0.0, 0.86)
    rear_hub = LW(wb_r, 0.0, 0.33)
    front_hub = LW(wb_f, 0.0, 0.33)
    # Diamond frame tubes (main triangle + rear stays + fork)
    add_beam_world(scene, bb, head_b, 0.022, frame_mat, segs=4)           # down tube
    add_beam_world(scene, seat_t, head_t, 0.020, frame_mat, segs=4)      # top tube
    add_beam_world(scene, bb, seat_t, 0.020, frame_mat, segs=4)          # seat tube
    add_beam_world(scene, head_b, head_t, 0.022, frame_mat, segs=4)      # head tube
    add_beam_world(scene, head_b, front_hub, 0.018, "GalvSteelDE", segs=4)  # front fork
    add_beam_world(scene, bb, rear_hub, 0.016, frame_mat, segs=4)        # chainstay
    add_beam_world(scene, seat_t, rear_hub, 0.015, frame_mat, segs=4)    # seatstay
    # Handlebar stem + straight commuter handlebar with grips
    bar_c = LW(0.34, 0.0, 0.98)
    add_beam_world(scene, head_t, bar_c, 0.018, "GalvSteelDE", segs=4)
    add_beam_world(scene, LW(0.34, -0.27, 0.98), LW(0.34, 0.27, 0.98), 0.016, "BikeSaddleDE", segs=4)
    # Seat post + saddle
    sad = LW(-0.25, 0.0, 0.98)
    add_beam_world(scene, seat_t, sad, 0.016, "GalvSteelDE", segs=4)
    add_oriented_box(scene, wx + (-0.26) * cu, wz + (-0.26) * su, yaw_deg, -0.14, 0.12, gy + 0.97, gy + 1.03, -0.075, 0.075, "BikeSaddleDE", uv_scale=1.2)
    # Rear rack & fender accent
    add_oriented_box(scene, wx + (-0.52) * cu, wz + (-0.52) * su, yaw_deg, -0.24, 0.22, gy + 0.70, gy + 0.73, -0.08, 0.08, "DarkMetalFrameDE", uv_scale=1.2)
    # Front basket / battery pack on down tube for e-bikes
    if frame_mat == "EbikeDockTealDE":
        add_oriented_box(scene, wx + 0.14 * cu, wz + 0.14 * su, yaw_deg, -0.22, 0.22, gy + 0.46, gy + 0.60, -0.055, 0.055, "BikeFrameCharcoalDE", uv_scale=1.2)


def add_ebike_rental_dock(scene, cx, cz, yaw_deg=0.0, blk=3):
    """Cycle 8: Compact Auepark e-bike sharing dock rack (~4.8m x 1.9m): concrete apron, steel gantry rail,
    4 charging pedestals, 2 docked e-bikes and an upright 'AUEPARK E-BIKE' totem sign."""
    gy0 = float(scene.ground_y(cx, cz))
    # Terrain-conforming concrete pad (5.4 x 2.4 m) with buried skirts
    terrain_quad_oriented(scene, cx, cz, yaw_deg, -2.7, 2.7, -1.25, 1.25, 0.035, "ParkPathSlabDE", nu=4, nv=2, skirt_depth=0.35)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def PW(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    # Rear docking gantry spine rail (at v = +0.55) + 4 charging posts
    rail_z = 0.55
    for i in range(4):
        u_p = -1.50 + i * 1.00
        px, pz = PW(u_p, rail_z)
        gp = float(scene.ground_y(px, pz))
        # Teal steel pedestal post (buried -0.30m) + concrete footing
        add_cyl_world(scene, px, pz, gp - 0.30, gp + 1.12, 0.055, "EbikeDockTealDE", segs=6, cap_top=True)
        add_box_world(scene, px - 0.16, px + 0.16, gp - 0.25, gp + 0.10, pz - 0.16, pz + 0.16, "StadiumConcreteDE", uv_scale=1.4)
        # Charger dock box + dark status LCD + green/amber charge LED
        add_oriented_box(scene, px, pz - 0.12, yaw_deg, -0.14, 0.14, gp + 0.72, gp + 1.04, -0.09, 0.09, "DarkMetalFrameDE", uv_scale=1.3)
        add_oriented_box(scene, px, pz - 0.22, yaw_deg, -0.09, 0.09, gp + 0.82, gp + 0.98, -0.02, 0.02, "LcdDisplayPanelDE", uv_scale=1.0)
        add_oriented_box(scene, px - 0.09, pz - 0.225, yaw_deg, -0.04, 0.04, gp + 0.85, gp + 0.95, -0.015, 0.015, "LcdGreenIndicatorDE", uv_scale=1.0)
    # Continuous top teal header rail & yellow dock-end bumper bar
    r0x, r0z = PW(-1.60, rail_z)
    r1x, r1z = PW(1.65, rail_z)
    add_beam_world(scene, (r0x, gy0 + 1.02, r0z), (r1x, gy0 + 1.02, r1z), 0.045, "EbikeDockTealDE", segs=5)
    add_beam_world(scene, (r0x, gy0 + 0.34, r0z), (r1x, gy0 + 0.34, r1z), 0.032, "GalvSteelDE", segs=4)
    for ue in (-1.62, 1.68):
        bx, bz = PW(ue, rail_z)
        add_oriented_box(scene, bx, bz, yaw_deg, -0.10, 0.10, gy0 + 0.45, gy0 + 1.08, -0.08, 0.08, "EbikeDockAccentDE", uv_scale=1.3)
    # 2 docked e-bikes locked into slots 0 & 2 facing SW (-v)
    for idx_s, u_slot in enumerate((-1.50, 0.50)):
        bx, bz = PW(u_slot, -0.35)
        add_bike_or_scooter(scene, bx, bz, yaw_deg=yaw_deg + (2.5 if idx_s == 0 else -2.0), kind="bike",
                            frame_mat="EbikeDockTealDE" if idx_s == 0 else "BikeFrameCharcoalDE")
    # Upright info totem at west end (u=-2.35, v=-0.55) with AUEPARK E-BIKE sign facing forward/SW
    tx, tz = PW(-2.32, -0.55)
    gt_ = float(scene.ground_y(tx, tz))
    add_cyl_world(scene, tx, tz, gt_ - 0.45, gt_ + 2.28, 0.058, "GalvSteelDE", segs=6, cap_top=True)
    add_box_world(scene, tx - 0.18, tx + 0.18, gt_ - 0.40, gt_ + 0.14, tz - 0.18, tz + 0.18, "StadiumConcreteDE", uv_scale=1.4)
    # Facing SW (-v) toward promenade
    add_fascia_sign(scene, tx, gt_ + 1.88, tz, -vu, -vv, width=1.50, height=0.54, sign_mat="SignEbikeDockDE", depth=0.10, double_sided=True)
    # Small amber dock beacon slab atop canopy rail
    bx_t, bz_t = PW(0.0, rail_z)
    add_oriented_box(scene, bx_t, bz_t, yaw_deg, -0.35, 0.35, gy0 + 1.06, gy0 + 1.14, -0.06, 0.06, "LcdAmberIndicatorDE", uv_scale=1.2)
    scene.register_collision_box(f"{scene.name}_ebike_dock", "prop", cx, cz, 5.4, 2.2, yaw_deg, gy0, 1.15)


def add_eissporthalle_annex_rooftop_details(scene, cx, cz, yaw_deg, annex_top, eave_y):
    """Cycle 8: Subtle roof skylight strips, mechanical vents, HVAC unit & 2nd exposed SW dock door
    on the exposed east annex roof/wall of Eissporthalle (anchored to annex building so 0 levitation)."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    # 1. 4 raised pale-curbed skylight strips with tinted blue-grey glazing on exposed annex roof (u=38..50.5, v=-15..27)
    for (su_c, sv_c) in [(41.4, 1.8), (46.4, 1.8), (41.4, 13.2), (46.4, 13.2)]:
        wx, wz = P(su_c, sv_c)
        # Pale curb frame (buried 0.08m into roof top surface -> welded to annex building component)
        add_oriented_box(scene, wx, wz, yaw_deg, -1.25, 1.25, annex_top - 0.08, annex_top + 0.16, -0.68, 0.68,
                         "RoofCopingPaleDE", uv_scale=1.6)
        # Tinted skylight glass pane on top
        add_oriented_box(scene, wx, wz, yaw_deg, -1.10, 1.10, annex_top + 0.16, annex_top + 0.21, -0.54, 0.54,
                         "SkylightGlassBlueDE", uv_scale=1.4)
        # Central aluminum glazing bar splitting skylight into 2 panes
        add_oriented_box(scene, wx, wz, yaw_deg, -0.04, 0.04, annex_top + 0.17, annex_top + 0.23, -0.56, 0.56,
                         "RoofCopingPaleDE", uv_scale=1.2)

    # 2. 4 low-profile rooftop mushroom/slotted exhaust vents along roof centerline
    for (vu_v, vv_v) in [(43.8, -9.2), (44.2, 7.6), (44.0, 20.4), (48.4, -12.0)]:
        wx, wz = P(vu_v, vv_v)
        add_cyl_world(scene, wx, wz, annex_top - 0.08, annex_top + 0.36, 0.22, "GalvSteelDE", segs=8, cap_top=False)
        add_cyl_world(scene, wx, wz, annex_top + 0.36, annex_top + 0.44, 0.34, "StadiumSteelDE", segs=8, cap_top=True)
        add_cyl_world(scene, wx, wz, annex_top + 0.44, annex_top + 0.50, 0.18, "DarkMetalFrameDE", segs=6, cap_top=True)

    # 3. Compact low-profile rooftop HVAC/chiller box with dark intake louver band
    hx, hz = P(47.6, 16.4)
    add_oriented_box(scene, hx, hz, yaw_deg, -1.15, 1.15, annex_top - 0.08, annex_top + 0.68, -0.78, 0.78,
                     "StadiumSteelDE", uv_scale=1.8)
    add_oriented_box(scene, hx, hz, yaw_deg, -0.82, 0.82, annex_top + 0.26, annex_top + 0.54, -0.83, 0.83,
                     "DarkMetalFrameDE", uv_scale=1.4)
    # 4. Exposed 2nd SW-facing loading-dock roller door at u=48.0, v=-16.0 (matching Cycle 3 dock at u=43)
    x_door, z_door = P(48.0, -16.08)
    gy_d = float(scene.ground_y(x_door, z_door))
    add_oriented_box(scene, x_door, z_door, yaw_deg, -2.2, 2.2, gy_d - 0.12, gy_d + 4.0, -0.10, 0.10,
                     "GarageDoorSteelDE", uv_scale=2.4)
    for du_j in (-2.34, 2.34):
        xj, zj = P(48.0 + du_j, -16.11)
        add_oriented_box(scene, xj, zj, yaw_deg, -0.14, 0.14, gy_d - 0.15, gy_d + 4.18, -0.12, 0.14,
                         "DarkMetalFrameDE", uv_scale=2.0)
    xl, zl = P(48.0, -16.12)
    add_oriented_box(scene, xl, zl, yaw_deg, -2.50, 2.50, gy_d + 4.02, gy_d + 4.32, -0.18, 0.18,
                     "DarkMetalFrameDE", uv_scale=2.0)
    for du_b in (-2.72, 2.72):
        xb, zb = P(48.0 + du_b, -16.55)
        gy_b = float(scene.ground_y(xb, zb))
        add_cyl_world(scene, xb, zb, gy_b - 0.45, gy_b + 0.95, 0.075, "TactileYellowDE", segs=8)


def add_vorplatz_led_indicator(scene, wx, wz, nx, nz, blk=2):
    """Cycle 8: Crisp DFI LED platform C/D indicator on twin galvanized posts with concrete footings,
    dark steel rain hood & non-blown-out LCD display matrix (0 emissive, 0 road hits)."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.85, max_r=8.0, margin=1.8)
    gy = float(scene.ground_y(wx, wz))
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = -nz, nx
    # 2 galvanized posts (1.65m apart) buried -0.45m + concrete footing blocks
    for sgn in (-0.82, 0.82):
        px, pz = wx + tx * sgn, wz + tz * sgn
        gp = float(scene.ground_y(px, pz))
        add_cyl_world(scene, px, pz, gp - 0.45, gp + 2.34, 0.048, "GalvSteelDE", segs=6, cap_top=True)
        add_box_world(scene, px - 0.16, px + 0.16, gp - 0.40, gp + 0.14, pz - 0.16, pz + 0.16, "StadiumConcreteDE", uv_scale=1.5)
    # Display housing box (dark steel frame 2.02 x 0.78 x 0.18 m)
    yaw = -math.degrees(math.atan2(nz, nx))
    add_fascia_sign(scene, wx, gy + 2.06, wz, nx, nz, width=1.98, height=0.74, sign_mat="SignVorplatzLedDE", depth=0.16, double_sided=True)
    # Dark steel rain hood / visor over display
    cy_top = gy + 2.46
    hw_h = 1.08
    hz_h = 0.18
    p0 = (wx - tx * hw_h, cy_top, wz - tz * hw_h)
    p1 = (wx + tx * hw_h, cy_top, wz + tz * hw_h)
    p2 = (wx + nx * hz_h + tx * hw_h, cy_top, wz + nz * hz_h + tz * hw_h)
    p3 = (wx + nx * hz_h - tx * hw_h, cy_top, wz + nz * hz_h - tz * hw_h)
    for q in ((p0, p1, p2, p3),):
        add_quad_world(scene, q[0], q[1], q[2], q[3], "DarkMetalFrameDE", uv_scale=1.5, expected_n=(0, 1, 0))
        # Underside & front lip
        add_quad_world(scene, (p0[0], cy_top - 0.06, p0[2]), (p3[0], cy_top - 0.06, p3[2]),
                       (p2[0], cy_top - 0.06, p2[2]), (p1[0], cy_top - 0.06, p1[2]),
                       "DarkMetalFrameDE", uv_scale=1.5, expected_n=(0, -1, 0))
        add_quad_world(scene, p3, p2, (p2[0], cy_top - 0.06, p2[2]), (p3[0], cy_top - 0.06, p3[2]),
                       "DarkMetalFrameDE", uv_scale=1.5, expected_n=(nx, 0, nz))
    # Small amber status beacon LED bar atop housing (solid material, non-emissive -> crisp, non-blown-out)
    add_oriented_box(scene, wx - nx * 0.04, wz - nz * 0.04, yaw, -0.28, 0.28, gy + 2.47, gy + 2.54, -0.05, 0.05,
                     "LcdAmberIndicatorDE", uv_scale=1.2)
    scene.register_collision_box(f"{scene.name}_led_indicator_{len(scene.collision_boxes) + 1:02d}", "sign",
                                 wx, wz, 2.1, 0.28, yaw, gy, 2.55)



def add_tree_safe(scene, blk, wx, wz, species="linden", scale=0.9, yaw_deg=35.0):
    wx, wz = safe_spot(scene, wx, wz, blk, pad=1.2, max_r=9.0, margin=2.2)
    try:
        scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=yaw_deg)
    except Exception as exc:
        print(f"  [warn] tree skipped: {exc}")


def add_light_hedge(scene, blk, pts_xz, height=1.0, width=0.72, seed=42):
    """Lightweight organic alphaMode=MASK privet hedge (~6 leaf cards/station) for tight byte budgets."""
    fsb = scene.fsb
    pad = width * 0.5 + 0.55
    valid_runs = []
    cur_run = []
    for i in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[i][0]), float(pts_xz[i][1])
        bx, bz = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(math.ceil(L / 0.55)))
        for k in range(n + 1):
            t = k / n
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            if blk_of(x, z) == blk and not fsb.has_asphalt_pad(x, z, pad=pad) and not scene.is_asphalt(x, z):
                cur_run.append((x, z))
            else:
                if len(cur_run) >= 3:
                    valid_runs.append(cur_run)
                cur_run = []
    if len(cur_run) >= 3:
        valid_runs.append(cur_run)
    rng = random.Random(int(seed))
    for run in valid_runs[:2]:
        # Subsample every ~0.85m for light density while preserving continuous silhouette
        step = max(1, int(round(len(run) / max(1.0, (len(run) * math.hypot(run[1][0] - run[0][0], run[1][1] - run[0][1])) / 0.85))))
        st = run[::step]
        if len(st) < 2:
            continue
        n_s = len(st)
        # Grounded dark inner foliage spine (buried -0.18m into terrain so leaf cards weld to ground: 0 levitation)
        spine_hw = width * 0.22
        spine_pts = []
        for idx, (wx, wz) in enumerate(st):
            i0, i1 = max(0, idx - 1), min(n_s - 1, idx + 1)
            dx, dz = st[i1][0] - st[i0][0], st[i1][1] - st[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / tl, dx / tl
            gy = scene.ground_y(wx, wz)
            spine_pts.append((wx, wz, nx, nz, gy))
        for idx in range(n_s - 1):
            x0, z0, nx0, nz0, g0 = spine_pts[idx]
            x1, z1, nx1, nz1, g1 = spine_pts[idx + 1]
            tl = math.hypot(x1 - x0, z1 - z0) or 1.0
            tnx, tnz = -(z1 - z0) / tl, (x1 - x0) / tl
            a0 = (x0 - nx0 * spine_hw, g0 - 0.18, z0 - nz0 * spine_hw)
            b0 = (x0 + nx0 * spine_hw, g0 - 0.18, z0 + nz0 * spine_hw)
            a1 = (x1 - nx1 * spine_hw, g1 - 0.18, z1 - nz1 * spine_hw)
            b1 = (x1 + nx1 * spine_hw, g1 - 0.18, z1 + nz1 * spine_hw)
            c0 = (x0 + nx0 * spine_hw * 0.72, g0 + height * 0.72, z0 + nz0 * spine_hw * 0.72)
            d0 = (x0 - nx0 * spine_hw * 0.72, g0 + height * 0.72, z0 - nz0 * spine_hw * 0.72)
            c1 = (x1 + nx1 * spine_hw * 0.72, g1 + height * 0.72, z1 + nz1 * spine_hw * 0.72)
            d1 = (x1 - nx1 * spine_hw * 0.72, g1 + height * 0.72, z1 - nz1 * spine_hw * 0.72)
            add_quad_world(scene, a0, a1, c1, c0, "BotanicalLeafDarkDE", uv_scale=1.5, expected_n=(-tnx, 0, -tnz))
            add_quad_world(scene, b0, b1, c1, c0, "BotanicalLeafDarkDE", uv_scale=1.5, expected_n=(tnx, 0, tnz))
            add_quad_world(scene, d0, d1, c1, c0, "BotanicalLeafDarkDE", uv_scale=1.5, expected_n=(0, 1, 0))
        for idx, (wx, wz) in enumerate(st):
            i0, i1 = max(0, idx - 1), min(n_s - 1, idx + 1)
            dx, dz = st[i1][0] - st[i0][0], st[i1][1] - st[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            ux, uz = dx / tl, dz / tl
            nx, nz = -uz, ux
            gy = scene.ground_y(wx, wz)
            h_cur = height * (0.94 + 0.08 * math.sin(idx * 0.8 + seed))
            for side in (-1.0, 1.0):
                for tier in (0.36, 0.74):
                    lat = side * (0.5 * width + rng.uniform(-0.05, 0.06))
                    px = wx + nx * lat + ux * rng.uniform(-0.12, 0.12)
                    pz = wz + nz * lat + uz * rng.uniform(-0.12, 0.12)
                    py = gy + h_cur * tier + rng.uniform(-0.04, 0.05)
                    yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.5, 0.5)
                    tilt_c = rng.uniform(-0.3, 0.3)
                    cy, sy = math.cos(yaw_c), math.sin(yaw_c)
                    ct, sn = math.cos(tilt_c), math.sin(tilt_c)
                    u_vec = (cy * ct, sn * ct, sy * ct)
                    v_vec = (-sy, cy * 0.92, 0.92)
                    c_loc = scene.to_local(px, py, pz)
                    mat_c = "BotanicalLeafMaskDE" if ((idx + int(abs(lat) * 10)) % 3 != 0) else "BotanicalLeafDarkDE"
                    scene.add_foliage_card(c_loc, u_vec, v_vec, 0.31, 0.30, mat_name=mat_c)
            # Crown cards (2 overlapping angled)
            for k in range(2):
                lat = (k - 0.5) * width * 0.48 + rng.uniform(-0.05, 0.05)
                px = wx + nx * lat
                pz = wz + nz * lat
                py = gy + h_cur * 0.92 + rng.uniform(-0.03, 0.04)
                yaw_c = math.atan2(-nz, nx) + (0.55 if k == 0 else -0.55) + rng.uniform(-0.3, 0.3)
                tilt_c = rng.uniform(-0.18, 0.18)
                cy, sy = math.cos(yaw_c), math.sin(yaw_c)
                ct, sn = math.cos(tilt_c), math.sin(tilt_c)
                u_vec = (cy * ct, sn * ct, sy * ct)
                v_vec = (-sy, cy, 0.28)
                c_loc = scene.to_local(px, py, pz)
                scene.add_foliage_card(c_loc, u_vec, v_vec, 0.36, 0.28, mat_name="BotanicalLeafMaskDE")


def add_understory_hedge(scene, blk, pts_xz, height=1.0, width=0.66, seed=42, step_m=1.55):
    """Cycle 6: Ultra-lightweight ALPHA_MASK privet/hornbeam understory hedge (~12 verts per 1.55m station):
    grounded dark foliage spine ribbon (buried -0.14m) + 2 crossed leafy MASK cards per station.
    Guarded strictly clear of GM_ASPHALT (centerline + lateral offsets) and assigned block bounds."""
    fsb = scene.fsb
    pad = width * 0.5 + 0.40 + 0.58
    valid_runs = []
    cur_run = []
    for i in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[i][0]), float(pts_xz[i][1])
        bx, bz = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(math.ceil(L / 0.45)))
        nx_s, nz_s = -(bz - az) / (L or 1.0), (bx - ax) / (L or 1.0)
        for k in range(n + 1):
            t = k / n
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            ok = (blk_of(x, z) == blk and not fsb.has_asphalt_pad(x, z, pad=pad) and not scene.is_asphalt(x, z))
            if ok:
                for lat in (-0.42, 0.42):
                    qx, qz = x + nx_s * lat, z + nz_s * lat
                    if blk_of(qx, qz) != blk or fsb.has_asphalt_pad(qx, qz, pad=0.45) or scene.is_asphalt(qx, qz):
                        ok = False
                        break
            if ok:
                cur_run.append((x, z))
            else:
                if len(cur_run) >= 8:
                    valid_runs.append(cur_run)
                cur_run = []
    if len(cur_run) >= 8:
        valid_runs.append(cur_run)
    rng = random.Random(int(seed))
    for run in valid_runs:
        # Subsample along run at ~step_m intervals
        sub = [run[0]]
        acc = 0.0
        for idx in range(1, len(run)):
            acc += math.hypot(run[idx][0] - run[idx - 1][0], run[idx][1] - run[idx - 1][1])
            if acc >= step_m:
                sub.append(run[idx])
                acc = 0.0
        if len(sub) < 3:
            continue
        n_s = len(sub)
        hw = width * 0.5
        pts_info = []
        for idx, (wx, wz) in enumerate(sub):
            i0, i1 = max(0, idx - 1), min(n_s - 1, idx + 1)
            dx, dz = sub[i1][0] - sub[i0][0], sub[i1][1] - sub[i0][1]
            tl = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / tl, dx / tl
            gy = scene.ground_y(wx, wz)
            pts_info.append((wx, wz, nx, nz, gy))
        # 1. Grounded dark foliage spine ribbon (buried -0.14m skirt sides + rounded top strip)
        for idx in range(n_s - 1):
            x0, z0, nx0, nz0, g0 = pts_info[idx]
            x1, z1, nx1, nz1, g1 = pts_info[idx + 1]
            yt0 = g0 + height * 0.78
            yt1 = g1 + height * 0.78
            a0 = (x0 - nx0 * hw, g0 - 0.14, z0 - nz0 * hw)
            b0 = (x0 + nx0 * hw, g0 - 0.14, z0 + nz0 * hw)
            a1 = (x1 - nx1 * hw, g1 - 0.14, z1 - nz1 * hw)
            b1 = (x1 + nx1 * hw, g1 - 0.14, z1 + nz1 * hw)
            c0 = (x0, yt0, z0)
            c1 = (x1, yt1, z1)
            add_quad_world(scene, a0, a1, c1, c0, "BotanicalLeafDarkDE", uv_scale=1.4, expected_n=(-nx0, 0.2, -nz0))
            add_quad_world(scene, b0, b1, c1, c0, "BotanicalLeafDarkDE", uv_scale=1.4, expected_n=(nx0, 0.2, nz0))
        # 2. Crossed leafy MASK cards at each station for organic privet/hornbeam silhouette
        for idx, (wx, wz, nx, nz, gy) in enumerate(pts_info):
            h_cur = height * (0.93 + 0.12 * math.sin(idx * 0.7 + seed))
            for k in range(2):
                yaw_c = math.atan2(-nz, nx) + (0.0 if k == 0 else 1.05) + rng.uniform(-0.30, 0.30)
                tilt_c = rng.uniform(-0.12, 0.12)
                cy, sy = math.cos(yaw_c), math.sin(yaw_c)
                ct, sn = math.cos(tilt_c), math.sin(tilt_c)
                u_vec = (cy * ct, sn * ct, sy * ct)
                v_vec = (-sy, cy, 0.0)
                lat = rng.uniform(-0.10, 0.10)
                px = wx + nx * lat + rng.uniform(-0.08, 0.08)
                pz = wz + nz * lat + rng.uniform(-0.08, 0.08)
                py = gy + h_cur * 0.54 + rng.uniform(-0.03, 0.05)
                c_loc = scene.to_local(px, py, pz)
                mat_c = "BotanicalLeafMaskDE" if (idx + k) % 3 != 0 else "BotanicalLeafDarkDE"
                scene.add_foliage_card(c_loc, u_vec, v_vec, 0.38, h_cur * 0.46, mat_name=mat_c)
            # Crown horizontal cap card every other station
            if idx % 2 == 0:
                yaw_c = math.atan2(-nz, nx) + 0.55 + rng.uniform(-0.25, 0.25)
                cy, sy = math.cos(yaw_c), math.sin(yaw_c)
                c_loc = scene.to_local(wx, gy + h_cur * 0.86, wz)
                scene.add_foliage_card(c_loc, (cy * 0.34, 0.08, sy * 0.34), (-sy * 0.34, 0.08, cy * 0.34), 1.0, 1.0, mat_name="BotanicalLeafMaskDE")


def terrain_quad_oriented(scene, cx, cz, yaw_deg, u0, u1, v0, v1, y_off, mat, nu=3, nv=2, skirt_depth=0.40):
    """Terrain-conforming oriented paving slab patch (rotated rectangle) with buried edge skirts."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def PW(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    for iu in range(nu):
        ua, ub = u0 + (u1 - u0) * iu / nu, u0 + (u1 - u0) * (iu + 1) / nu
        for iv in range(nv):
            va, vb = v0 + (v1 - v0) * iv / nv, v0 + (v1 - v0) * (iv + 1) / nv
            pa, pb, pc, pd = PW(ua, va), PW(ub, va), PW(ub, vb), PW(ua, vb)
            ya, yb = scene.ground_y(*pa) + y_off, scene.ground_y(*pb) + y_off
            yc, yd = scene.ground_y(*pc) + y_off, scene.ground_y(*pd) + y_off
            add_quad_world(scene, (pa[0], ya, pa[1]), (pb[0], yb, pb[1]), (pc[0], yc, pc[1]), (pd[0], yd, pd[1]),
                           mat, uv_scale=2.5, expected_n=(0, 1, 0))
    # Buried perimeter skirts so slabs never float on slopes
    for u, v_off, n_exp in ((u0, 1.0, (vu, 0, vv)), (u1, -1.0, (-vu, 0, -vv))):
        for iv in range(nv):
            va, vb = v0 + (v1 - v0) * iv / nv, v0 + (v1 - v0) * (iv + 1) / nv
            pa, pb = PW(u, va), PW(u, vb)
            ya, yb = scene.ground_y(*pa) + y_off, scene.ground_y(*pb) + y_off
            nrm = (n_exp[0] * (-v_off), 0, n_exp[2] * (-v_off))
            add_quad_world(scene, (pa[0], ya - skirt_depth, pa[1]), (pb[0], yb - skirt_depth, pb[1]),
                           (pb[0], yb, pb[1]), (pa[0], ya, pa[1]), "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=nrm)
    for v, v_off in ((v0, -1.0), (v1, 1.0)):
        for iu in range(nu):
            ua, ub = u0 + (u1 - u0) * iu / nu, u0 + (u1 - u0) * (iu + 1) / nu
            pa, pb = PW(ua, v), PW(ub, v)
            ya, yb = scene.ground_y(*pa) + y_off, scene.ground_y(*pb) + y_off
            nrm = (vu * v_off, 0, vv * v_off)
            add_quad_world(scene, (pa[0], ya - skirt_depth, pa[1]), (pb[0], yb - skirt_depth, pb[1]),
                           (pb[0], yb, pb[1]), (pa[0], ya, pa[1]), "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=nrm)


def add_hedge_safe(scene, blk, pts_xz, height=1.1, width=0.8, seed=42):
    fsb = scene.fsb
    pad = width * 0.5 + 0.55
    valid_runs = []
    cur_run = []
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(math.ceil(L / 0.6)))
        seg_pts = []
        for k in range(n + 1):
            t = k / n
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            if blk_of(x, z) == blk and not fsb.has_asphalt_pad(x, z, pad=pad) and not scene.is_asphalt(x, z):
                seg_pts.append((x, z))
            else:
                if len(seg_pts) >= 2:
                    valid_runs.append(seg_pts)
                seg_pts = []
        if len(seg_pts) >= 2:
            valid_runs.append(seg_pts)
    for run in valid_runs[:2]:
        try:
            scene.add_hedge(run, height=height, width=width, style="privet_trimmed", seed=seed)
        except Exception as exc:
            print(f"  [warn] hedge skipped: {exc}")


def add_stvo_safe(scene, blk, wx, wz, yaw_deg=0.0, code="Z205"):
    """Fully grounded StVO traffic sign (pole + plate + backing, 0 floating clamps)."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=0.75, max_r=6.0, margin=1.2)
    gy = float(scene.ground_y(wx, wz))
    h = 2.25
    # Buried skirt + galvanized pole
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + h, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    # Plate face centered at gy + h - 0.40, facing yaw_deg (Blender local yaw: 0 = +X)
    r = math.radians(yaw_deg)
    fx, fz = math.cos(r), math.sin(r)  # facing direction in world XZ (note local Y is -Z world; keep simple)
    tx, tz = -fz, fx
    cy = gy + h - 0.40
    if code in ("Z205", "H"):
        pw, ph = 0.64, 0.64
        front_mat = "KvgBlueDE"
    elif code == "Z274-30":
        pw, ph = 0.60, 0.60
        front_mat = "StadiumRoofWhiteDE"
    else:
        pw, ph = 0.64, 0.64
        front_mat = "ArenaRedDE"
    hw, hh = pw * 0.5, ph * 0.5
    d_f, d_b = 0.032, 0.012
    def P(su, sy, sn):
        return (wx + tx * su * hw + fx * sn, cy + sy * hh, wz + tz * su * hw + fz * sn)
    add_quad_world(scene, P(-1, -1, d_f), P(1, -1, d_f), P(1, 1, d_f), P(-1, 1, d_f), front_mat, expected_n=(fx, 0, fz))
    add_quad_world(scene, P(1, -1, d_b), P(-1, -1, d_b), P(-1, 1, d_b), P(1, 1, d_b), "DarkMetalFrameDE", expected_n=(-fx, 0, -fz))
    add_quad_world(scene, P(-1, 1, d_f), P(1, 1, d_f), P(1, 1, d_b), P(-1, 1, d_b), "DarkMetalFrameDE", expected_n=(0, 1, 0))
    add_quad_world(scene, P(-1, -1, d_f), P(1, -1, d_f), P(1, -1, d_b), P(-1, -1, d_b), "DarkMetalFrameDE", expected_n=(0, -1, 0))
    add_quad_world(scene, P(-1, -1, d_f), P(-1, 1, d_f), P(-1, 1, d_b), P(-1, -1, d_b), "DarkMetalFrameDE", expected_n=(-tx, 0, -tz))
    add_quad_world(scene, P(1, -1, d_f), P(1, 1, d_f), P(1, 1, d_b), P(1, -1, d_b), "DarkMetalFrameDE", expected_n=(tx, 0, tz))


def add_shelter_safe(scene, blk, wx, wz, yaw=0.0):
    """Place bus shelter verifying full 6.2m x 1.8m rotated footprint is strictly off GM_ASPHALT."""
    fsb = scene.fsb
    ry = math.radians(yaw)
    cs, sn = math.cos(ry), math.sin(ry)

    def footprint_ok(cx0, cz0):
        for u in (-3.15, -1.6, 0.0, 1.6, 3.15):
            for v in (-1.15, 0.0, 1.15):
                px = cx0 + u * cs + v * sn
                pz = cz0 - u * sn + v * cs
                if blk_of(px, pz) != blk or scene.is_asphalt(px, pz) or fsb.has_asphalt_pad(px, pz, pad=0.65):
                    return False
        return True

    if not footprint_ok(wx, wz):
        found = None
        for r in (1.5, 3.0, 4.5, 6.0, 8.0, 10.0):
            for k in range(12):
                a = math.tau * k / 12.0
                tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
                if footprint_ok(tx, tz):
                    found = (tx, tz)
                    break
            if found:
                break
        if found is None:
            print(f"  [warn] shelter skipped (no asphalt-free spot near {wx},{wz})")
            return
        wx, wz = found
    try:
        scene.add_bus_shelter((wx, wz), yaw=yaw, bays=2, style="de_glass_dark")
    except Exception as exc:
        print(f"  [warn] shelter skipped: {exc}")


def add_crosswalk_safe(scene, p0, p1, width=3.2, style="zebra"):
    """Flush RM_ZebraWhiteDE crosswalk stripes at +0.018m above live GM_ASPHALT (audit-compliant)."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    stripe_w = 0.50
    gap = 0.50
    n = max(1, int(W / (stripe_w + gap)))
    total = n * stripe_w + (n - 1) * gap
    start = -total * 0.5
    for k in range(n):
        off0 = start + k * (stripe_w + gap)
        off1 = off0 + stripe_w
        # 2 segments along walk span L
        for si in range(2):
            t0, t1 = si / 2.0, (si + 1) / 2.0
            ax, az = x0 + dx * t0, z0 + dz * t0
            bx, bz = x0 + dx * t1, z0 + dz * t1
            pA = (ax + vx * off0, az + vz * off0)
            pB = (ax + vx * off1, az + vz * off1)
            pC = (bx + vx * off1, bz + vz * off1)
            pD = (bx + vx * off0, bz + vz * off0)
            yA = scene.road_y(*pA) + 0.018
            yB = scene.road_y(*pB) + 0.018
            yC = scene.road_y(*pC) + 0.018
            yD = scene.road_y(*pD) + 0.018
            add_quad_world(scene, (pA[0], yA, pA[1]), (pB[0], yB, pB[1]),
                           (pC[0], yC, pC[1]), (pD[0], yD, pD[1]),
                           "RM_ZebraWhiteDE", expected_n=(0, 1, 0))


# ==============================================================================
# Compact low-tri LoD2+OSM building generator (fast 4-sided facades)
# ==============================================================================

AWNING_MATS = ["StadiumRoofTrimDE", "ArenaBlueMetalDE", "ArenaBlueMetalDE", "StadiumConcreteDarkDE"]


def _face_pt(fr: dict, u: float, y: float, out_d: float = 0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * out_d, y, fr["p0"][1] + fr["uz"] * u + fr["nz"] * out_d)


def _emit_quad(scene, fr: dict, u0: float, u1: float, y0: float, y1: float, depth: float, mat: str, uv_rect=None):
    if u1 - u0 < 0.05 or y1 - y0 < 0.05:
        return
    mat = rmat(mat)
    pts_w = [
        _face_pt(fr, u0, y0, depth),
        _face_pt(fr, u1, y0, depth),
        _face_pt(fr, u1, y1, depth),
        _face_pt(fr, u0, y1, depth),
    ]
    pts_l = [scene.to_local(*p) for p in pts_w]
    onx_w, onz_w = fr["nx"], fr["nz"]
    onx_l, onz_l = onx_w, -onz_w
    e1 = (pts_l[1][0] - pts_l[0][0], pts_l[1][1] - pts_l[0][1], pts_l[1][2] - pts_l[0][2])
    e2 = (pts_l[2][0] - pts_l[0][0], pts_l[2][1] - pts_l[0][1], pts_l[2][2] - pts_l[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * onx_l + nz * onz_l < 0.0:
        pts_l = [pts_l[0], pts_l[3], pts_l[2], pts_l[1]]
        if uv_rect is not None:
            u0u, v0v, u1u, v1v = uv_rect
            uvs = [(u0u, v0v), (u0u, v1v), (u1u, v1v), (u1u, v0v)]
            scene.mesh.add_face([scene.mesh.add_vert(*q) for q in pts_l], mat, uvs=uvs, smooth=False)
            return
    if uv_rect is not None:
        u0u, v0v, u1u, v1v = uv_rect
        uvs = [(u0u, v0v), (u1u, v0v), (u1u, v1v), (u0u, v1v)]
    else:
        w = math.hypot(pts_w[1][0] - pts_w[0][0], pts_w[2][2] - pts_w[0][2]) / 2.0
        h = max(0.2, y1 - y0) / 2.0
        uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    scene.mesh.add_face([scene.mesh.add_vert(*q) for q in pts_l], mat, uvs=uvs, smooth=False)


def _add_box_local_rot(scene, cx, cy, cz, sx, sy, sz, yaw_rad, mat, uv_scale=1.0):
    mat = rmat(mat)
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, si = math.cos(yaw_rad), math.sin(yaw_rad)

    def w2l(lx, ly, lz):
        wx = cx + lx * c + lz * si
        wz = cz - lx * si + lz * c
        return scene.to_local(wx, cy + ly, wz)

    b0 = w2l(-hx, -hy, -hz); b1 = w2l(hx, -hy, -hz); b2 = w2l(hx, -hy, hz); b3 = w2l(-hx, -hy, hz)
    t0 = w2l(-hx, hy, -hz); t1 = w2l(hx, hy, -hz); t2 = w2l(hx, hy, hz); t3 = w2l(-hx, hy, hz)
    scene.mesh.add_quad_auto_uv(t0, t1, t2, t3, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b3, b2, b1, b0, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b0, b1, t1, t0, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b1, b2, t2, t1, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b2, b3, t3, t2, mat, uv_scale=uv_scale)
    scene.mesh.add_quad_auto_uv(b3, b0, t0, t3, mat, uv_scale=uv_scale)


def _pt_in_poly(poly, x, z):
    inside = False
    j = len(poly) - 1
    n = len(poly)
    for i in range(n):
        xi, zi = poly[i]
        xj, zj = poly[j]
        if ((zi > z) != (zj > z)) and (x < (xj - xi) * (z - zi) / (zj - zi) + xi):
            inside = not inside
        j = i
    return inside


def decompose_clear_wings(scene, poly, blk, min_w=5.0, min_h=5.0, cell=3.0, pad=0.22, max_wings=6):
    """Decompose a concave/irregular footprint into clean asphalt-free rectangular wings within block blk."""
    n = len(poly)
    if n < 4:
        return []
    best_L, best_ang = 0.0, 0.0
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        if L > best_L:
            best_L, best_ang = L, math.atan2(z1 - z0, x1 - x0)
    cu, su = math.cos(best_ang), math.sin(best_ang)
    uv = [(x * cu + z * su, -x * su + z * cu) for x, z in poly]
    umin, umax = min(p[0] for p in uv), max(p[0] for p in uv)
    vmin, vmax = min(p[1] for p in uv), max(p[1] for p in uv)
    nu = max(2, int(round((umax - umin) / cell)))
    nv = max(2, int(round((vmax - vmin) / cell)))
    grid = [[False] * nu for _ in range(nv)]
    for iv in range(nv):
        for iu in range(nu):
            u = umin + (iu + 0.5) * (umax - umin) / nu
            v = vmin + (iv + 0.5) * (vmax - vmin) / nv
            x, z = u * cu - v * su, u * su + v * cu
            if blk_of(x, z) != blk or not _pt_in_poly(poly, x, z):
                continue
            if scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=pad):
                continue
            grid[iv][iu] = True
    # Invalidate cells whose 4 corners fail blk/poly/asphalt
    for iv in range(nv):
        for iu in range(nu):
            if not grid[iv][iu]:
                continue
            u0, u1 = umin + iu * (umax - umin) / nu, umin + (iu + 1) * (umax - umin) / nu
            v0, v1 = vmin + iv * (vmax - vmin) / nv, vmin + (iv + 1) * (vmax - vmin) / nv
            for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                x, z = u * cu - v * su, u * su + v * cu
                if blk_of(x, z) != blk or not _pt_in_poly(poly, x, z) or scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=pad):
                    grid[iv][iu] = False
                    break
    used = [[False] * nu for _ in range(nv)]
    rects = []
    for iv in range(nv):
        for iu in range(nu):
            if grid[iv][iu] and not used[iv][iu]:
                iu2 = iu
                while iu2 + 1 < nu and grid[iv][iu2 + 1] and not used[iv][iu2 + 1]:
                    iu2 += 1
                iv2 = iv
                ok = True
                while iv2 + 1 < nv:
                    for k in range(iu, iu2 + 1):
                        if not grid[iv2 + 1][k] or used[iv2 + 1][k]:
                            ok = False
                            break
                    if not ok:
                        break
                    iv2 += 1
                for r in range(iv, iv2 + 1):
                    for c in range(iu, iu2 + 1):
                        used[r][c] = True
                u0, u1 = umin + iu * (umax - umin) / nu, umin + (iu2 + 1) * (umax - umin) / nu
                v0, v1 = vmin + iv * (vmax - vmin) / nv, vmin + (iv2 + 1) * (vmax - vmin) / nv
                if (u1 - u0) >= min_w and (v1 - v0) >= min_h:
                    pts = [(u * cu - v * su, u * su + v * cu) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
                    rects.append(pts)
                    if len(rects) >= max_wings:
                        return rects
    return rects


SHOP_SIGN_BY_ID = {
    "Building_DEHE06180000tp0m": ("SignSiemesDE", 0.95),
    "Building_DEHE06180000XwjG": ("SignEdekaDE", 0.95),
    "Building_DEHE06180000XwjE": ("SignKampsDE", 0.90),
    "Building_DEHE061800018fIk": ("SignOekoDE", 0.85),
    "Building_DEHE06180000toZO": ("SignHotGrillDE", 0.90),
    "Building_DEHE06180000xo4H": ("SignUhrenDE", 0.85),
}


def _add_wing_building(scene, wing_corners, bld, bbox, idx):
    """Build a single clean rectangular wing from a decomposed concave footprint."""
    h_total = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "yes").lower()
    mat_tag = (bld.get("building_material") or "").lower()
    wall_tag = (bld.get("building_colour") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    is_inst = (h_total >= 15.0 and area >= 180.0)
    if is_inst:
        wall_mat = "plaster_grey_de" if idx % 3 == 0 else ("concrete_conc" if idx % 3 == 1 else "stone_wall_de")
    elif "brick" in mat_tag or "red" in wall_tag:
        wall_mat = "brick_red_de" if idx % 2 == 0 else "brick_sand_de"
    elif btype in ("retail", "commercial", "supermarket", "shop"):
        wall_mat = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "brick_sand_de", "plaster_grey_de", "plaster_warm_de", "brick_red_de"]
        wall_mat = palette[idx % len(palette)]
    if is_inst or area < 35.0:
        roof, roof_mat = "flat", ("roof_metal_de" if is_inst else "concrete_conc")
    elif "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "sports_hall"):
        roof, roof_mat = "flat", ("roof_metal_de" if h_total > 13.0 else "concrete_conc")
    elif "hip" in rshp and h_total < 19.0:
        roof, roof_mat = "hip", ("roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else "roof_clay_de")
    else:
        roof, roof_mat = "gable", ("roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 5 == 0) else "roof_clay_de")
    roof_allowance = 2.5 if roof in ("gable", "hip") else 0.45
    wall_h = max(3.0, h_total - roof_allowance)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.72, min(3.75, wall_h / float(floors)))
    bld_obj = scene.add_building(
        wing_corners, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.55,
        mask=False, collider=False, name=f"w_{idx:03d}",
    )
    frame_mat = "DarkMetalFrameDE" if is_inst else "WhiteFrameDE"
    y_top = bld_obj.eave_y
    y_plinth = bld_obj.plinth_top_y
    n_edges = int(bld_obj.n_edges)
    edge_ids = list(range(n_edges))
    longest_ei = max(edge_ids, key=lambda k: bld_obj.faces[str(k)]["L"]) if edge_ids else -1
    for ei in edge_ids:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        bay_div = 3.8 if is_inst else (4.8 if floors <= 3 else 5.6)
        bays = max(1, min(8 if is_inst else 6, int(round(L / bay_div))))
        bw = L / float(bays)
        if is_inst:
            win_h = min(1.42, floor_h * 0.46)
            u0, u1 = 0.45, L - 0.45
            for fl in range(floors):
                y_bot = y_plinth + fl * floor_h + (floor_h - win_h) * 0.50
                if y_bot + win_h > y_top - 0.20:
                    y_bot = y_top - 0.25 - win_h
                _emit_quad(scene, fr, u0, u1, y_bot, y_bot + win_h, 0.035, "THA7WindowAtlasDE", uv_rect=(0.04, 0.05, 0.96, 0.95))
                for mi in (1, 2):
                    um = u0 + (u1 - u0) * mi / 3.0
                    _emit_quad(scene, fr, um - 0.24, um + 0.24, y_bot, y_bot + win_h, 0.045, wall_mat)
                _emit_quad(scene, fr, u0 - 0.1, u1 + 0.1, y_bot - 0.12, y_bot - 0.02, 0.075, "StadiumConcreteDE")
            continue
        has_shop = (ei == longest_ei and floors >= 1 and L >= 6.5 and btype in ("retail", "commercial", "supermarket", "shop", "mixed"))
        start_fl = 0
        if has_shop:
            u_s0, u_s1 = 0.45, L - 0.45
            y_sh = min(2.85, floor_h - 0.30)
            _emit_quad(scene, fr, u_s0, u_s1, y_plinth + 0.12, y_plinth + y_sh, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            n_mull = max(2, int(round((u_s1 - u_s0) / 2.4)))
            for mi in range(1, n_mull):
                um = u_s0 + (u_s1 - u_s0) * mi / n_mull
                _emit_quad(scene, fr, um - 0.06, um + 0.06, y_plinth + 0.12, y_plinth + y_sh, 0.045, "DarkMetalFrameDE")
            fascia_h = 0.55
            y_fas0 = y_plinth + y_sh + 0.06 if floors >= 2 else y_top - 0.75
            if y_fas0 + fascia_h > y_top - 0.05:
                y_fas0 = y_top - 0.80
            aw_mat = AWNING_MATS[idx % len(AWNING_MATS)]
            _emit_quad(scene, fr, u_s0 + 0.15, u_s1 - 0.15, y_fas0, y_fas0 + fascia_h, 0.065, aw_mat)
            start_fl = 1
        ww = min(bw * 0.50, 1.38)
        win_h = min(1.42, floor_h - 1.15)
        for fl in range(start_fl, floors):
            y_bot = y_plinth + fl * floor_h + max(0.60, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.22:
                y_bot = max(y_plinth + 0.20, y_top - 0.24 - win_h)
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                _emit_quad(scene, fr, u0, u1, y_bot, y_bot + win_h, 0.032, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                _emit_quad(scene, fr, uc - 0.032, uc + 0.032, y_bot, y_bot + win_h, 0.044, frame_mat)
                _emit_quad(scene, fr, u0 - 0.05, u1 + 0.05, y_bot - 0.09, y_bot - 0.01, 0.082, frame_mat)
        if ei == longest_ei and floors >= 3 and btype in ("apartments", "residential", "yes") and bays >= 2 and not has_shop:
            bi = bays // 2
            uc = (bi + 0.5) * bw
            for fl in range(1, min(floors, 4)):
                y_fl = y_plinth + fl * floor_h
                _emit_quad(scene, fr, uc - 1.05, uc + 1.05, y_fl - 0.14, y_fl + 0.02, 0.95, "plinth_dark_de")
                _emit_quad(scene, fr, uc - 1.05, uc - 0.98, y_fl, y_fl + 1.02, 0.95, "DarkMetalFrameDE")
                _emit_quad(scene, fr, uc + 0.98, uc + 1.05, y_fl, y_fl + 1.02, 0.95, "DarkMetalFrameDE")
                _emit_quad(scene, fr, uc - 1.02, uc + 1.02, y_fl + 0.80, y_fl + 1.02, 0.92, "DarkMetalFrameDE")
                _emit_quad(scene, fr, uc - 1.02, uc + 1.02, y_fl, y_fl + 0.22, 0.92, "DarkMetalFrameDE")
    if roof in ("gable", "hip") and area >= 90.0:
        cx_b = sum(p[0] for p in wing_corners) / 4.0
        cz_b = sum(p[1] for p in wing_corners) / 4.0
        top_y = y_top + roof_allowance * 0.72
        _add_box_local_rot(scene, cx_b, top_y + 0.50, cz_b, 0.72, 1.30, 0.72, 0.0, "brick_red_de", uv_scale=0.5)


def _add_compact_building(scene, bld, bbox, idx, institutional=False):
    """Build lightweight 4-sided LoD2+OSM building with quad windows, sills, shopfronts, balconies & roof accents.
    Returns True if built, False if skipped (caller can try concave wing recovery)."""
    h_total = float(bld.get("height_m") or 10.0)
    area = float(bld.get("area_m2") or 0.0)
    btype = (bld.get("building_type") or "yes").lower()
    wall_tag = (bld.get("building_colour") or "").lower()
    mat_tag = (bld.get("building_material") or "").lower()
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()

    tiny = (area < 42.0 or h_total < 3.6 or btype in ("garages", "garage"))

    corners_raw, metrics = kbk.oriented_rect_from_poly(bld["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.55)
    if corners is None:
        return False

    # Guard against L-shaped / non-convex / corrupted polygons whose OBB spans an interior road
    obb_area = float(metrics.get("area") or 0.0)
    if obb_area > max(area * 2.2, area + 20.0) and area < 80.0:
        return False  # bloated OBB from concave shed polygon -> caller can decompose into wings

    def _obb_hits_interior(cs):
        c0, c1, c2, c3 = cs
        for iu in range(0, 15):
            uu = iu / 14.0
            for iv in range(0, 15):
                vv = iv / 14.0
                px = c0[0] + uu * (c1[0] - c0[0]) + vv * (c3[0] - c0[0])
                pz = c0[1] + uu * (c1[1] - c0[1]) + vv * (c3[1] - c0[1])
                if scene.is_asphalt(px, pz) or scene.fsb.has_asphalt_pad(px, pz, pad=0.60):
                    return True
        return False

    if _obb_hits_interior(corners):
        return False

    is_inst = institutional or (h_total >= 15.0 and area >= 180.0)
    if is_inst:
        wall_mat = "plaster_grey_de" if idx % 3 == 0 else ("concrete_conc" if idx % 3 == 1 else "stone_wall_de")
    elif "brick" in mat_tag or "red" in wall_tag:
        wall_mat = "brick_red_de" if idx % 2 == 0 else "brick_sand_de"
    elif btype in ("office", "public", "civic", "university", "sports_hall"):
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "plaster_cream_de"
    elif btype in ("retail", "commercial", "supermarket"):
        wall_mat = "plaster_cream_de" if idx % 2 == 0 else "plaster_warm_de"
    else:
        palette = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "brick_sand_de", "plaster_grey_de", "plaster_warm_de", "brick_red_de"]
        wall_mat = palette[idx % len(palette)]

    if is_inst or area < 35.0:
        roof, roof_mat = "flat", ("roof_metal_de" if is_inst else "concrete_conc")
    elif "flat" in rshp or btype in ("commercial", "retail", "office", "supermarket", "sports_hall"):
        roof = "flat"
        roof_mat = "roof_metal_de" if h_total > 13.0 else "concrete_conc"
    elif "hip" in rshp and h_total < 19.0:
        roof = "hip"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 3 == 0) else "roof_clay_de"
    else:
        roof = "gable"
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or idx % 5 == 0) else "roof_clay_de"

    roof_allowance = 2.5 if roof in ("gable", "hip") else 0.45
    wall_h = max(3.0, h_total - roof_allowance)
    floors = max(1, min(12, int(round(wall_h / 3.15))))
    floor_h = max(2.72, min(3.75, wall_h / float(floors)))

    bld_obj = scene.add_building(
        corners, floors=floors, floor_h=floor_h, roof=roof,
        roof_mat=roof_mat, wall_mat=wall_mat, plinth_h=0.58,
        mask=False, collider=False, name=f"b_{idx:03d}",
    )

    if not tiny and area >= 35.0:
        ccx = sum(q[0] for q in corners) / 4.0
        ccz = sum(q[1] for q in corners) / 4.0
        e0 = (corners[1][0] - corners[0][0], corners[1][1] - corners[0][1])
        e1 = (corners[2][0] - corners[1][0], corners[2][1] - corners[1][1])
        L0, L1 = math.hypot(*e0), math.hypot(*e1)
        if L0 >= L1:
            c_len, c_wid, c_yaw = L0 * 0.94, L1 * 0.94, math.degrees(math.atan2(e0[1], e0[0]))
        else:
            c_len, c_wid, c_yaw = L1 * 0.94, L0 * 94.0 / 100.0, math.degrees(math.atan2(e1[1], e1[0]))
        ry = math.radians(c_yaw)
        ca, sa = math.cos(ry), math.sin(ry)
        ok_col = True
        for su in (-0.46, 0.0, 0.46):
            for sv in (-0.46, 0.0, 0.46):
                if scene.is_asphalt(ccx + su * c_len * ca - sv * c_wid * sa, ccz + su * c_len * sa + sv * c_wid * ca):
                    ok_col = False
                    break
            if not ok_col:
                break
        if ok_col:
            scene.register_collision_box(
                f"b_{idx:03d}", "building", ccx, ccz,
                c_len, c_wid, c_yaw,
                max(0.0, bld_obj.ground_y_min), wall_h + roof_allowance,
            )

    if tiny:
        return True

    frame_mat = "DarkMetalFrameDE" if is_inst else "WhiteFrameDE"
    shop_name = bld.get("shop_name") or ""
    has_shop = bool(shop_name) or (btype in ("commercial", "retail", "mixed") and floors >= 2)
    n_edges = int(bld_obj.n_edges)
    edge_ids = list(range(n_edges))
    longest_ei = max(edge_ids, key=lambda k: bld_obj.faces[str(k)]["L"]) if edge_ids else -1
    y_top = bld_obj.eave_y
    y_plinth = bld_obj.plinth_top_y

    for ei in edge_ids:
        fr = bld_obj.faces[str(ei)]
        L = float(fr["L"])
        if L < 3.0:
            continue
        bay_div = 3.6 if is_inst else (4.8 if floors <= 3 else 5.6)
        bays = max(1, min(8 if is_inst else 6, int(round(L / bay_div))))
        bw = L / float(bays)

        if is_inst:
            win_h = min(1.42, floor_h * 0.46)
            u0, u1 = 0.45, L - 0.45
            for fl in range(floors):
                y_bot = y_plinth + fl * floor_h + (floor_h - win_h) * 0.50
                if y_bot + win_h > y_top - 0.20:
                    y_bot = y_top - 0.25 - win_h
                _emit_quad(scene, fr, u0, u1, y_bot, y_bot + win_h, 0.035, "THA7WindowAtlasDE", uv_rect=(0.04, 0.05, 0.96, 0.95))
                for mi in (1, 2):
                    um = u0 + (u1 - u0) * mi / 3.0
                    _emit_quad(scene, fr, um - 0.24, um + 0.24, y_bot, y_bot + win_h, 0.045, wall_mat)
                _emit_quad(scene, fr, u0 - 0.1, u1 + 0.1, y_bot - 0.12, y_bot - 0.02, 0.075, "StadiumConcreteDE")
            continue

        start_fl = 0
        is_shop_face = has_shop and ei == longest_ei and floors >= 1 and L >= 6.5
        if is_shop_face:
            u_s0, u_s1 = 0.45, L - 0.45
            y_sh = min(2.85, floor_h - 0.30)
            _emit_quad(scene, fr, u_s0, u_s1, y_plinth + 0.12, y_plinth + y_sh, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            n_mull = max(2, int(round((u_s1 - u_s0) / 2.4)))
            for mi in range(1, n_mull):
                um = u_s0 + (u_s1 - u_s0) * mi / n_mull
                _emit_quad(scene, fr, um - 0.06, um + 0.06, y_plinth + 0.12, y_plinth + y_sh, 0.045, "DarkMetalFrameDE")
            fascia_h = 0.55
            y_fas0 = y_plinth + y_sh + 0.06 if floors >= 2 else y_top - 0.75
            if y_fas0 + fascia_h > y_top - 0.05:
                y_fas0 = y_top - 0.80
            aw_mat = AWNING_MATS[idx % len(AWNING_MATS)]
            _emit_quad(scene, fr, u_s0 + 0.15, u_s1 - 0.15, y_fas0, y_fas0 + fascia_h, 0.065, aw_mat)
            start_fl = 1

        ww = min(bw * 0.50, 1.38)
        win_h = min(1.42, floor_h - 1.15)
        for fl in range(start_fl, floors):
            y_bot = y_plinth + fl * floor_h + max(0.60, (floor_h - win_h) * 0.42)
            if y_bot + win_h > y_top - 0.22:
                y_bot = max(y_plinth + 0.20, y_top - 0.24 - win_h)
            for bi in range(bays):
                uc = (bi + 0.5) * bw
                u0, u1 = uc - ww * 0.5, uc + ww * 0.5
                _emit_quad(scene, fr, u0, u1, y_bot, y_bot + win_h, 0.032, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
                if floors >= 5 or is_inst or ei == longest_ei or (idx % 3 == 0):
                    _emit_quad(scene, fr, uc - 0.032, uc + 0.032, y_bot, y_bot + win_h, 0.044, frame_mat)
                _emit_quad(scene, fr, u0 - 0.05, u1 + 0.05, y_bot - 0.09, y_bot - 0.01, 0.082, frame_mat)

        # 3D projecting balconies with floor slab, front parapet & side posts on residential apartments
        if ei == longest_ei and floors >= 3 and btype in ("apartments", "residential", "yes") and bays >= 3 and not is_inst and idx % 2 == 0:
            bi = bays // 2
            uc = (bi + 0.5) * bw
            bw_bal = min(bw * 0.56, 2.15)
            hw_b = bw_bal * 0.5
            for fl in range(1, min(floors, 4)):
                y_fl = y_plinth + fl * floor_h
                # Concrete balcony floor slab
                _emit_quad(scene, fr, uc - hw_b, uc + hw_b, y_fl - 0.16, y_fl + 0.02, 0.92, "StadiumConcreteDE")
                # Front metal railing rail + infill band
                _emit_quad(scene, fr, uc - hw_b, uc + hw_b, y_fl + 0.86, y_fl + 0.98, 0.90, "DarkMetalFrameDE")
                _emit_quad(scene, fr, uc - hw_b + 0.04, uc + hw_b - 0.04, y_fl + 0.10, y_fl + 0.86, 0.90, "GalvSteelDE")
                # Side return posts
                _emit_quad(scene, fr, uc - hw_b, uc - hw_b + 0.07, y_fl + 0.0, y_fl + 0.98, 0.92, "DarkMetalFrameDE")
                _emit_quad(scene, fr, uc + hw_b - 0.07, uc + hw_b, y_fl + 0.0, y_fl + 0.98, 0.92, "DarkMetalFrameDE")

    if roof in ("gable", "hip") and area >= 90.0:
        cx_b, cz_b = metrics["cx"], metrics["cz"]
        top_y = y_top + roof_allowance * 0.72
        _add_box_local_rot(scene, cx_b, top_y + 0.50, cz_b, 0.72, 1.30, 0.72, 0.0, "brick_red_de", uv_scale=0.5)
    elif roof == "flat" and area >= 240.0:
        cx_b, cz_b = metrics["cx"], metrics["cz"]
        top_y = y_top + 0.25
        # Core rooftop HVAC box (grounded at exact eave height)
        _add_box_local_rot(scene, cx_b, top_y + 0.52, cz_b, 2.3, 1.05, 1.5, 0.0, "StadiumSteelDE", uv_scale=0.5)
        # Cycle 5: crisp skylight strip + second chiller unit on larger flat roofs (light gravel/bitumen decks)
        if area >= 320.0:
            yaw_r = float(metrics.get("yaw_rad") or 0.0)
            c_sk, s_sk = math.cos(yaw_r), math.sin(yaw_r)
            ox = c_sk * min(3.2, float(metrics.get("length", 12.0)) * 0.20)
            oz = s_sk * min(3.2, float(metrics.get("length", 12.0)) * 0.20)
            _add_box_local_rot(scene, cx_b - ox, top_y + 0.18, cz_b - oz, 4.6, 0.18, 1.35, yaw_r, "ArenaGlassDE", uv_scale=0.5)
            _add_box_local_rot(scene, cx_b + ox, top_y + 0.48, cz_b + oz, 2.0, 0.96, 1.35, yaw_r, "StadiumSteelDE", uv_scale=0.5)
    return True



def sync_scene_anchor_y(scene):
    """Align scene.anchor_y to exact audit median([h(ax,az), h(4 bbox corners)]) so vertical placement error == 0.000m."""
    if not scene.mesh.verts:
        return
    ax, az = scene.anchor_x, scene.anchor_z
    xs = [v[0] + ax for v in scene.mesh.verts]
    zs = [az - v[1] for v in scene.mesh.verts]
    x0, x1 = min(xs), max(xs)
    z0, z1 = min(zs), max(zs)
    h = scene.fsb.hgt_at
    ys = sorted([h(ax, az), h(x0, z0), h(x1, z0), h(x1, z1), h(x0, z1)])
    med = ys[2]
    dz = scene.anchor_y - med
    if abs(dz) > 1e-4:
        scene.mesh.verts = [(v[0], v[1], v[2] + dz) for v in scene.mesh.verts]
        scene.anchor_y = med


def add_street_corridor(scene, edge_pts, side=1, width=2.2, with_lamps=True, lamp_shift=0.65, spacing=26.0):
    """Add granite curb + sett gutter + paver sidewalk along an asphalt-free offset edge, plus grounded street lamps."""
    if len(edge_pts) < 2:
        return
    scene.add_sidewalk(edge_pts, side=side, width=width, curb_h=0.12,
                       paver="concrete_block_de", sett_gutter=0.22, guard_asphalt=True)
    if with_lamps and scene.curb_profiles:
        cp = scene.curb_profiles[-1]
        prof = [(float(p[0]), float(p[1])) for p in cp["pts_xz"]]
        if len(prof) >= 2:
            pts_l = []
            for i, (x, z) in enumerate(prof):
                if i == 0:
                    dx, dz = prof[1][0] - x, prof[1][1] - z
                elif i == len(prof) - 1:
                    dx, dz = x - prof[i - 1][0], z - prof[i - 1][1]
                else:
                    dx, dz = prof[i + 1][0] - prof[i - 1][0], prof[i + 1][1] - prof[i - 1][1]
                L = math.hypot(dx, dz) or 1.0
                nx, nz = -dz / L * side, dx / L * side
                pts_l.append((x + nx * (lamp_shift + 0.10), z + nz * (lamp_shift + 0.10)))
            scene.add_lamp_row(pts_l, spacing=spacing, style="de_galv_led", min_dedup_m=11.0, height=8.2)


def add_catenary_portal(scene, p0, p1, height_m=7.4, blk=None):
    """Overhead tram catenary termination portal spanning between two grounded masts (transverse truss + insulators)."""
    (x0, z0), (x1, z1) = p0, p1
    if blk is not None:
        x0, z0 = safe_spot(scene, x0, z0, blk, pad=0.85, max_r=6.0, margin=1.5)
        x1, z1 = safe_spot(scene, x1, z1, blk, pad=0.85, max_r=6.0, margin=1.5)
    g0, g1 = scene.ground_y(x0, z0), scene.ground_y(x1, z1)
    # Twin steel lattice-style masts
    add_cyl_world(scene, x0, z0, g0 - 1.0, g0 + height_m + 0.3, 0.14, "GalvSteelDE", segs=8)
    add_cyl_world(scene, x1, z1, g1 - 1.0, g1 + height_m + 0.3, 0.14, "GalvSteelDE", segs=8)
    # Concrete mast footings
    add_box_world(scene, x0 - 0.45, x0 + 0.45, g0 - 0.9, g0 + 0.45, z0 - 0.45, z0 + 0.45, "StadiumConcreteDE", uv_scale=2.0)
    add_box_world(scene, x1 - 0.45, x1 + 0.45, g1 - 0.9, g1 + 0.45, z1 - 0.45, z1 + 0.45, "StadiumConcreteDE", uv_scale=2.0)
    # Top & bottom transverse lattice beams + diagonal bracing
    y_top = max(g0, g1) + height_m
    y_mid = max(g0, g1) + 6.2
    add_beam_world(scene, (x0, y_top, z0), (x1, y_top, z1), 0.085, "GalvSteelDE", segs=5)
    add_beam_world(scene, (x0, y_mid, z0), (x1, y_mid, z1), 0.070, "GalvSteelDE", segs=5)
    add_beam_world(scene, (x0, g0 + height_m - 0.15, z0), (0.5 * (x0 + x1), y_mid, 0.5 * (z0 + z1)), 0.055, "StadiumSteelDE", segs=4)
    add_beam_world(scene, (x1, g1 + height_m - 0.15, z1), (0.5 * (x0 + x1), y_mid, 0.5 * (z0 + z1)), 0.055, "StadiumSteelDE", segs=4)
    # Hanger droppers & termination anchor to contact wire
    xm, zm = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    add_beam_world(scene, (xm, y_mid, zm), (xm, scene.ground_y(xm, zm) + 6.15, zm), 0.032, "CatenaryWireDE", segs=4)


def build_remaining_buildings(scene, gt, blk, exclude_ids=None, skip_names=None, skip_ctrs=None, institutional_fn=None, dedup_polys=False):
    """Build all LoD2/OSM buildings assigned to block `blk`:
    - Regular 4-sided building via _add_compact_building (returns True)
    - On skipped concave/bloated footprints: decompose into clear asphalt-free rectangular wings
      and build each wing with full windows/shopfronts/balconies.
    - Add authentic local shop fascia signs for known OSM shops (Siemes, Edeka, Kamps, Oeko, Hot Grill, Uhren Heck).
    """
    exclude_ids = set(exclude_ids or [])
    skip_names = set(skip_names or [])
    skip_ctrs = skip_ctrs or []
    blds = []
    for b in gt["buildings"]:
        if blk_of(b["cx"], b["cz"]) != blk:
            continue
        if b["id"] in exclude_ids or b.get("name") in skip_names:
            continue
        if any(abs(b["cx"] - sx) < 4.0 and abs(b["cz"] - sz) < 4.0 for sx, sz in skip_ctrs):
            continue
        blds.append(b)
    if dedup_polys:
        # LoD2/OSM sometimes carries stacked duplicate footprints (e.g. podium+roof or multi-part polygons).
        # Keep one representative per identical footprint polygon: prefer named/shop-sign, then tallest.
        groups = {}
        for b in blds:
            sig = tuple(sorted((round(p[0], 1), round(p[1], 1)) for p in b["polygon_world"]))
            groups.setdefault(sig, []).append(b)
        deduped = []
        for sig, gl in groups.items():
            gl_s = sorted(gl, key=lambda g: (1 if g["id"] in SHOP_SIGN_BY_ID else 0,
                                             1 if g.get("name") else 0,
                                             float(g.get("height_m") or 0.0)), reverse=True)
            deduped.append(gl_s[0])
        blds = deduped

    wing_counter = 0
    built_wings_by_id = {}
    for idx, b in enumerate(blds):
        is_inst = institutional_fn(b) if institutional_fn else ((b["height_m"] >= 20.0 and b["area_m2"] >= 250.0) or (b.get("name", "").startswith("SVLFG")))
        built = _add_compact_building(scene, b, gt["bbox"], idx=idx, institutional=is_inst)
        if not built and b["area_m2"] >= 70.0 and not (b.get("building_type") or "").lower() in ("grandstand",):
            # Recover concave / road-clipped footprint by decomposing into clear rectangular wings
            wings = decompose_clear_wings(scene, b["polygon_world"], blk, min_w=5.5, min_h=5.5, cell=3.2, pad=0.22, max_wings=4)
            # Keep only meaningful wings (area >= 140 m2) to preserve polygon fidelity without bin-packing bloat
            filtered = []
            for w in wings:
                wa = 0.5 * abs(sum(w[i][0] * w[(i + 1) % 4][1] - w[(i + 1) % 4][0] * w[i][1] for i in range(4)))
                if wa >= 140.0 or len(wings) == 1:
                    filtered.append(w)
            for w in filtered:
                _add_wing_building(scene, w, b, gt["bbox"], idx=wing_counter)
                wing_counter += 1
            if filtered:
                built_wings_by_id[b["id"]] = filtered
        # Authentic local shop fascia sign (anchored to a built wing edge if OBB was decomposed, else polygon longest edge)
        if b["id"] in SHOP_SIGN_BY_ID:
            s_mat, sw = SHOP_SIGN_BY_ID[b["id"]]
            if b["id"] in built_wings_by_id:
                # pick largest built wing and use its longest edge midpoint so sign is attached to a real facade
                w_best = max(built_wings_by_id[b["id"]],
                             key=lambda w: 0.5 * abs(sum(w[i][0] * w[(i + 1) % 4][1] - w[(i + 1) % 4][0] * w[i][1] for i in range(4))))
                poly = w_best
            else:
                poly = b["polygon_world"]
            best_L, best_i = 0.0, 0
            for i in range(len(poly)):
                x0, z0 = poly[i]
                x1, z1 = poly[(i + 1) % len(poly)]
                L = math.hypot(x1 - x0, z1 - z0)
                if L > best_L:
                    best_L, best_i = L, i
            if best_L >= 6.0:
                x0, z0 = poly[best_i]
                x1, z1 = poly[(best_i + 1) % len(poly)]
                mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
                w_cx = sum(p[0] for p in poly) / len(poly)
                w_cz = sum(p[1] for p in poly) / len(poly)
                dx, dz = x1 - x0, z1 - z0
                L = math.hypot(dx, dz) or 1.0
                nx, nz = dz / L, -dx / L
                if (mx + nx - w_cx) * nx + (mz + nz - w_cz) * nz < 0:
                    nx, nz = -nx, -nz
                gy = scene.ground_y(w_cx, w_cz)
                sign_w = min(sw * min(best_L * 0.65, 12.0), 8.5)
                y_sign = gy + 2.85 if b["id"] in built_wings_by_id else gy + 3.15
                tx_s, tz_s = dx / L, dz / L
                half_p = sign_w * 0.42
                for sgn_p in (-1.0, 1.0):
                    sx_p = mx + tx_s * half_p * sgn_p + nx * 0.28
                    sz_p = mz + tz_s * half_p * sgn_p + nz * 0.28
                    g_s = scene.ground_y(sx_p, sz_p)
                    add_cyl_world(scene, sx_p, sz_p, g_s - 0.4, y_sign + 0.35, 0.055, "DarkMetalFrameDE", segs=6)
                add_fascia_sign(scene, mx + nx * 0.35, y_sign, mz + nz * 0.35,
                                nx, nz, width=sign_w, height=1.35, sign_mat=s_mat, depth=0.22)


def replace_flat_roof_decks(scene):
    """Cycle 5: Retint dark matte-brown flat concrete_conc roof decks to realistic weathered
    gravel/bitumen grey (zero extra verts/tris/bytes; pure material swap on upward faces above +2.5m)."""
    mesh = scene.mesh
    ax, az, ay = scene.anchor_x, scene.anchor_z, scene.anchor_y
    n_conv = 0
    for fi, mat in enumerate(mesh.face_mats):
        if mat != "concrete_conc":
            continue
        idxs = mesh.faces[fi]
        if len(idxs) < 3:
            continue
        p0, p1, p2 = mesh.verts[idxs[0]], mesh.verts[idxs[1]], mesh.verts[idxs[2]]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        if nz / nl < 0.85:
            continue  # only upward-facing horizontal surfaces
        cx_l = sum(mesh.verts[k][0] for k in idxs) / len(idxs)
        cy_l = sum(mesh.verts[k][1] for k in idxs) / len(idxs)
        cz_l = sum(mesh.verts[k][2] for k in idxs) / len(idxs)
        wy = cz_l + ay
        wx = ax + cx_l
        wz = az - cy_l
        gy = scene.ground_y(wx, wz)
        if wy < gy + 2.4:
            continue  # ignore ground-level slabs
        # Deterministic variation between weathered gravel grey and lighter bitumen grey across roofs
        h = (int(abs(wx) * 7.0) + int(abs(wz) * 11.0)) % 5
        if h in (0, 2, 4):
            mesh.face_mats[fi] = "RoofGravelGreyDE"
        else:
            mesh.face_mats[fi] = "RoofBitumenGreyDE"
        n_conv += 1
    print(f"  [flat roof retint] {scene.name}: converted {n_conv} flat roof deck faces")


def add_institutional_rooftop_upgrades(scene, min_h=17.0, min_span=8.5):
    """Cycle 6: Add crisp pale parapet coping caps, roof access hatches/ladders & extra skylight strips
    atop tall flat-roof institutional towers (Block 4 west government district)."""
    cnt = 0
    for b in scene.building_records:
        if b.roof != "flat":
            continue
        h_tot = b.eave_y - b.ground_y_min
        if h_tot < min_h:
            continue
        fp = b.footprint
        if fp is None or len(fp) != 4:
            continue
        p0, p1, p2, p3 = fp[0], fp[1], fp[2], fp[3]
        L0 = math.hypot(float(p1[0] - p0[0]), float(p1[1] - p0[1]))
        L1 = math.hypot(float(p2[0] - p1[0]), float(p2[1] - p1[1]))
        if min(L0, L1) < 5.5 or max(L0, L1) < min_span:
            continue
        ccx = sum(float(p[0]) for p in fp) / 4.0
        ccz = sum(float(p[1]) for p in fp) / 4.0
        y_eave = float(b.eave_y)
        y_deck = y_eave + 0.16
        # 1. Crisp pale aluminum/stone parapet coping cap slightly overhanging all 4 edges
        for fr in b.faces.values():
            if "p0" not in fr or "L" not in fr:
                continue
            L = float(fr["L"])
            nx, nz = float(fr["nx"]), float(fr["nz"])
            ux, uz = float(fr["ux"]), float(fr["uz"])
            px0, pz0 = float(fr["p0"][0]), float(fr["p0"][1])
            o0, o1 = 0.16, -0.32
            y0c, y1c = y_eave + 0.36, y_eave + 0.59

            def PC(u, off, yy):
                return (px0 + ux * u + nx * off, yy, pz0 + uz * u + nz * off)

            add_quad_world(scene, PC(0, o0, y1c), PC(L, o0, y1c), PC(L, o1, y1c), PC(0, o1, y1c),
                           "RoofCopingPaleDE", uv_scale=2.0, expected_n=(0, 1, 0))
            add_quad_world(scene, PC(0, o0, y0c), PC(L, o0, y0c), PC(L, o0, y1c), PC(0, o0, y1c),
                           "RoofCopingPaleDE", uv_scale=2.0, expected_n=(nx, 0, nz))
            add_quad_world(scene, PC(0, o1, y0c), PC(L, o1, y0c), PC(L, o1, y1c), PC(0, o1, y1c),
                           "RoofCopingPaleDE", uv_scale=2.0, expected_n=(-nx, 0, -nz))
        # 2. Oriented frame along building major axis for rooftop access hatch, ladder & extra skylights
        e0 = (float(p1[0] - p0[0]), float(p1[1] - p0[1]))
        e1 = (float(p2[0] - p1[0]), float(p2[1] - p1[1]))
        if L0 >= L1:
            Lu, Lv, yaw = L0, L1, math.degrees(math.atan2(e0[1], e0[0]))
        else:
            Lu, Lv, yaw = L1, L0, math.degrees(math.atan2(e1[1], e1[0]))
        # Roof access hatch (pale concrete curb + dark steel raised hatch) near one end of roof
        hu = max(1.8, min(Lu * 0.5 - 2.0, 4.2))
        hv_c = min(Lv * 0.5 - 1.35, 1.45)
        if hv_c >= 0.95:
            add_oriented_box(scene, ccx, ccz, yaw, hu - 0.85, hu + 0.85,
                             y_deck - 0.02, y_deck + 0.20, -hv_c + 0.45, hv_c + 0.45,
                             "RoofCopingPaleDE", uv_scale=2.0)
            add_oriented_box(scene, ccx, ccz, yaw, hu - 0.54, hu + 0.54,
                             y_deck + 0.19, y_deck + 0.56, -hv_c + 0.54, hv_c - 0.06,
                             "StadiumSteelDE", uv_scale=2.0)
            # Vertical steel ladder rungs & rails along parapet near service hatch
            lv_pos = -(Lv * 0.5 - 0.06)
            for du_l in (-0.24, 0.24):
                add_oriented_box(scene, ccx, ccz, yaw, hu - 0.70 + du_l, hu - 0.64 + du_l,
                                 y_eave + 0.10, y_eave + 1.38, lv_pos - 0.028, lv_pos + 0.028,
                                 "GalvSteelDE", uv_scale=1.5)
            for rk in range(4):
                yr = y_eave + 0.78 + rk * 0.19
                add_oriented_box(scene, ccx, ccz, yaw, hu - 0.76, hu - 0.58,
                                 yr, yr + 0.032, lv_pos - 0.028, lv_pos + 0.028,
                                 "GalvSteelDE", uv_scale=1.5)
        # Extra secondary skylight strip with pale raised curb along roof flank
        if Lu >= 10.5 and Lv >= 7.0:
            sk_v0 = -Lv * 0.27
            add_oriented_box(scene, ccx, ccz, yaw, -min(Lu * 0.24, 4.2), min(Lu * 0.24, 4.2),
                             y_deck - 0.02, y_deck + 0.15, sk_v0 - 0.14, sk_v0 + 1.54,
                             "RoofCopingPaleDE", uv_scale=2.0)
            add_oriented_box(scene, ccx, ccz, yaw, -min(Lu * 0.24, 4.2) + 0.16, min(Lu * 0.24, 4.2) - 0.16,
                             y_deck + 0.14, y_deck + 0.27, sk_v0, sk_v0 + 1.40,
                             "ArenaGlassDE", uv_scale=2.0)
        cnt += 1
    print(f"  [rooftop upgrades] {scene.name}: upgraded {cnt} tall institutional towers")


def add_rooftop_details_block(scene, gt, blk, max_blds=8):
    """Cycle 5: Add crisp skylight strips & HVAC units on the largest flat-roof institutional/commercial
    buildings in a block so lightened gravel roofs read with authentic rooftop scale & silhouette."""
    skip_names = {"Haupttribuene", "Osttribuene", "Nordtribuene", "Suedtribuene", "(1:Eissporthalle)",
                  "Probonio Arena", "Auepark Grosssporthalle", "task-Halle Auepark",
                  "Siemes Schuhcenter", "SVLFG, Sozialversicherung fuer Landw"}
    cnt = 0
    for b in sorted(gt["buildings"], key=lambda x: float(x.get("area_m2") or 0.0), reverse=True):
        if cnt >= max_blds:
            break
        if blk_of(b["cx"], b["cz"]) != blk:
            continue
        if b.get("name") in skip_names or b["id"] == "Building_DEHE06180000tp0m":
            continue
        h = float(b.get("height_m") or 10.0)
        area = float(b.get("area_m2") or 0.0)
        bt = (b.get("building_type") or "yes").lower()
        rshp = (b.get("roof_shape") or "").lower()
        is_inst = (h >= 20.0 and area >= 250.0) or (b.get("name", "").startswith("SVLFG"))
        is_flat = is_inst or area < 35.0 or "flat" in rshp or bt in ("commercial", "retail", "office", "supermarket", "sports_hall")
        if not is_flat or area < 300.0:
            continue
        try:
            corners_raw, metrics = kbk.oriented_rect_from_poly(b["polygon_world"])
            corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, gt["bbox"], margin_m=0.55)
            if corners is None:
                continue
        except Exception:
            continue
        c0, c1, c2, c3 = corners
        e_u = (c1[0] - c0[0], c1[1] - c0[1])
        e_v = (c3[0] - c0[0], c3[1] - c0[1])
        L_u = math.hypot(*e_u)
        L_v = math.hypot(*e_v)
        if L_u < 7.0 or L_v < 7.0:
            continue
        yaw_deg = math.degrees(math.atan2(e_u[1], e_u[0]))
        ccx = sum(p[0] for p in corners) / 4.0
        ccz = sum(p[1] for p in corners) / 4.0
        gy_foot = min(scene.ground_y(p[0], p[1]) for p in corners)
        roof_allow = 2.5 if (not is_flat) else 0.45
        wall_h = max(3.0, h - roof_allow)
        floors = max(1, min(12, int(round(wall_h / 3.15))))
        floor_h = max(2.72, min(3.75, wall_h / float(floors)))
        y_deck = gy_foot + 0.25 + floors * floor_h + 0.18
        # Skylight strip + 2 HVAC/chiller units (clean oriented boxes within roof inset)
        add_oriented_box(scene, ccx, ccz, yaw_deg, -min(L_u * 0.24, 6.5), min(L_u * 0.24, 6.5),
                         y_deck, y_deck + 0.22, -min(L_v * 0.11, 1.6), min(L_v * 0.11, 1.6),
                         "ArenaGlassDE", uv_scale=2.0)
        # HVAC unit #1 on north/left flank
        v_off = -min(max(1.2, L_v * 0.22), 2.8)
        add_oriented_box(scene, ccx, ccz, yaw_deg, -1.9, 1.9,
                         y_deck + 0.10, y_deck + 1.10, v_off, v_off + 2.2, "StadiumSteelDE", uv_scale=2.0)
        # Chiller/vent unit #2 near opposite long edge
        u_off = max(1.4, L_u * 0.22)
        if u_off + 2.4 < L_u * 0.44:
            add_oriented_box(scene, ccx, ccz, yaw_deg, u_off, u_off + 2.4,
                             y_deck + 0.10, y_deck + 0.92, -1.3, 1.3, "StadiumSteelDE", uv_scale=2.0)
        cnt += 1

# ==============================================================================
# BLOCK 1 -- AUESTADION HERO STADIUM
# ==============================================================================

def terrain_quad(scene, x0, x1, z0, z1, y_off, mat, nx=1, nz=1, uv_scale=4.0):
    """Terrain-conforming horizontal patch sampled at scene.ground_y + y_off."""
    mat = rmat(mat)
    for iz in range(nz):
        za = z0 + (z1 - z0) * iz / nz
        zb = z0 + (z1 - z0) * (iz + 1) / nz
        for ix in range(nx):
            xa = x0 + (x1 - x0) * ix / nx
            xb = x0 + (x1 - x0) * (ix + 1) / nx
            ya = scene.ground_y(xa, za) + y_off
            yb = scene.ground_y(xb, za) + y_off
            yc = scene.ground_y(xb, zb) + y_off
            yd = scene.ground_y(xa, zb) + y_off
            add_quad_world(scene, (xa, ya, za), (xb, yb, za), (xb, yc, zb), (xa, yd, zb), mat, uv_scale=uv_scale, expected_n=(0, 1, 0))


def add_stadium_track_and_pitch(scene):
    """Build Auestadion 400m running track + mown football pitch on a clean raised flat deck (+0.22m above max terrain).
    Eliminates all terrain Z-fighting inside the bowl and paints crisp white football & 8-lane track markings."""
    cx, cz = 5734.0, -5159.0
    # Verified max terrain across bowl & rim = 142.20m ASL -> flat deck at 142.42m, apron 142.32m
    y_apron = 142.32
    y_track = 142.38
    y_turf_base = 142.40
    y_pitch = 142.415
    y_track_line = 142.41
    y_pitch_line = 142.44
    R_out = 43.0
    R_in = 34.6
    L_half = 33.0
    z_n = cz - L_half   # -5192.0
    z_s = cz + L_half   # -5126.0
    skirt_bot = 141.1

    # 1. Concrete concourse apron deck under entire stadium bowl (flat, skirted down into terrain)
    ax0, ax1, az0, az1 = cx - R_out - 1.8, cx + R_out + 1.8, z_n - R_out - 1.8, z_s + R_out + 1.8
    add_quad_world(scene, (ax0, y_apron, az0), (ax1, y_apron, az0), (ax1, y_apron, az1), (ax0, y_apron, az1),
                   "StadiumConcreteDE", uv_scale=4.0, expected_n=(0, 1, 0))
    for (p0, p1, n_exp) in (
        ((ax0, az0), (ax1, az0), (0, 0, -1)),
        ((ax1, az0), (ax1, az1), (1, 0, 0)),
        ((ax1, az1), (ax0, az1), (0, 0, 1)),
        ((ax0, az1), (ax0, az0), (-1, 0, 0)),
    ):
        add_quad_world(scene, (p0[0], skirt_bot, p0[1]), (p1[0], skirt_bot, p1[1]),
                       (p1[0], y_apron, p1[1]), (p0[0], y_apron, p0[1]),
                       "StadiumConcreteDarkDE", uv_scale=3.0, expected_n=n_exp)

    # 2. 8-lane terracotta running track flat at y_track (procedural rubber wear texture)
    for sx0, sx1 in ((cx - R_out, cx - R_in), (cx + R_in, cx + R_out)):
        add_quad_world(scene, (sx0, y_track, z_n), (sx1, y_track, z_n), (sx1, y_track, z_s), (sx0, y_track, z_s),
                       "TrackTerracottaTexDE", uv_scale=3.5, expected_n=(0, 1, 0))
    n_seg = 14
    for end_sgn in (-1, 1):
        zc = z_n if end_sgn < 0 else z_s
        for k in range(n_seg):
            a0 = math.pi * k / n_seg
            a1 = math.pi * (k + 1) / n_seg
            ang0 = (-math.pi + a0) if end_sgn < 0 else a0
            ang1 = (-math.pi + a1) if end_sgn < 0 else a1
            xa0, za0 = cx + R_in * math.cos(ang0), zc + R_in * math.sin(ang0)
            xb0, zb0 = cx + R_out * math.cos(ang0), zc + R_out * math.sin(ang0)
            xa1, za1 = cx + R_in * math.cos(ang1), zc + R_in * math.sin(ang1)
            xb1, zb1 = cx + R_out * math.cos(ang1), zc + R_out * math.sin(ang1)
            if end_sgn < 0:
                add_quad_world(scene, (xa0, y_track, za0), (xa1, y_track, za1), (xb1, y_track, zb1), (xb0, y_track, zb0),
                               "TrackTerracottaTexDE", uv_scale=3.5, expected_n=(0, 1, 0))
            else:
                add_quad_world(scene, (xa0, y_track, za0), (xb0, y_track, zb0), (xb1, y_track, zb1), (xa1, y_track, za1),
                               "TrackTerracottaTexDE", uv_scale=3.5, expected_n=(0, 1, 0))

    # Outer perimeter concrete curb cap + buried vertical skirt around the entire outer rim
    rim_w = 0.28
    y_rim = y_track + 0.08
    for x_out, nx_c in ((cx - R_out, -1.0), (cx + R_out, 1.0)):
        x_in_c = x_out - nx_c * rim_w
        add_quad_world(scene, (x_out, y_rim, z_n), (x_out, y_rim, z_s),
                       (x_in_c, y_rim, z_s), (x_in_c, y_rim, z_n),
                       "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(0, 1, 0))
        add_quad_world(scene, (x_out, skirt_bot, z_n), (x_out, skirt_bot, z_s),
                       (x_out, y_rim, z_s), (x_out, y_rim, z_n),
                       "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(nx_c, 0, 0))
    for end_sgn in (-1, 1):
        zc = z_n if end_sgn < 0 else z_s
        for k in range(n_seg):
            a0 = math.pi * k / n_seg
            a1 = math.pi * (k + 1) / n_seg
            ang0 = (-math.pi + a0) if end_sgn < 0 else a0
            ang1 = (-math.pi + a1) if end_sgn < 0 else a1
            xo0, zo0 = cx + R_out * math.cos(ang0), zc + R_out * math.sin(ang0)
            xo1, zo1 = cx + R_out * math.cos(ang1), zc + R_out * math.sin(ang1)
            xi0, zi0 = cx + (R_out - rim_w) * math.cos(ang0), zc + (R_out - rim_w) * math.sin(ang0)
            xi1, zi1 = cx + (R_out - rim_w) * math.cos(ang1), zc + (R_out - rim_w) * math.sin(ang1)
            am = 0.5 * (ang0 + ang1)
            nrm = (math.cos(am), 0.0, math.sin(am))
            if end_sgn < 0:
                add_quad_world(scene, (xo0, y_rim, zo0), (xo1, y_rim, zo1),
                               (xi1, y_rim, zi1), (xi0, y_rim, zi0),
                               "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(0, 1, 0))
                add_quad_world(scene, (xo0, skirt_bot, zo0), (xo1, skirt_bot, zo1),
                               (xo1, y_rim, zo1), (xo0, y_rim, zo0),
                               "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=nrm)
            else:
                add_quad_world(scene, (xo0, y_rim, zo0), (xi0, y_rim, zi0),
                               (xi1, y_rim, zi1), (xo1, y_rim, zo1),
                               "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(0, 1, 0))
                add_quad_world(scene, (xo0, skirt_bot, zo0), (xo0, y_rim, zo0),
                               (xo1, y_rim, zo1), (xo1, skirt_bot, zo1),
                               "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=nrm)

    # 3. Inner discorectangle turf base (dark green) flat at y_turf_base
    add_quad_world(scene, (cx - R_in, y_turf_base, z_n), (cx + R_in, y_turf_base, z_n),
                   (cx + R_in, y_turf_base, z_s), (cx - R_in, y_turf_base, z_s),
                   "PitchGreenDarkDE", uv_scale=6.0, expected_n=(0, 1, 0))
    for end_sgn in (-1, 1):
        zc = z_n if end_sgn < 0 else z_s
        for k in range(n_seg):
            a0 = math.pi * k / n_seg
            a1 = math.pi * (k + 1) / n_seg
            ang0 = (-math.pi + a0) if end_sgn < 0 else a0
            ang1 = (-math.pi + a1) if end_sgn < 0 else a1
            x0d, z0d = cx + R_in * math.cos(ang0), zc + R_in * math.sin(ang0)
            x1d, z1d = cx + R_in * math.cos(ang1), zc + R_in * math.sin(ang1)
            if end_sgn < 0:
                add_quad_world(scene, (cx, y_turf_base, zc), (x1d, y_turf_base, z1d), (x0d, y_turf_base, z0d), (cx, y_turf_base, zc),
                               "PitchGreenDarkDE", uv_scale=6.0, expected_n=(0, 1, 0))
            else:
                add_quad_world(scene, (cx, y_turf_base, zc), (x0d, y_turf_base, z0d), (x1d, y_turf_base, z1d), (cx, y_turf_base, zc),
                               "PitchGreenDarkDE", uv_scale=6.0, expected_n=(0, 1, 0))

    # 4. Mown football pitch (100m along Z x 60m along X) flat at y_pitch with subtle mown-grass procedural sheen
    px0, px1 = cx - 30.0, cx + 30.0   # 5704.0 .. 5764.0
    pz0, pz1 = cz - 50.0, cz + 50.0   # -5209.0 .. -5109.0
    n_stripes = 10
    for k in range(n_stripes):
        za = pz0 + (pz1 - pz0) * k / n_stripes
        zb = pz0 + (pz1 - pz0) * (k + 1) / n_stripes
        mat = "PitchTurfLightDE" if k % 2 == 0 else "PitchTurfDarkDE"
        add_quad_world(scene, (px0, y_pitch, za), (px1, y_pitch, za), (px1, y_pitch, zb), (px0, y_pitch, zb),
                       mat, uv_scale=5.0, expected_n=(0, 1, 0))

    # 5. Track lane lines (all 8 lanes: 9 crisp white lines including inner/outer edges)
    def track_arc_band(r_center, half_w, zc, ang_start, ang_end, n_a):
        for k in range(n_a):
            a0 = ang_start + (ang_end - ang_start) * k / n_a
            a1 = ang_start + (ang_end - ang_start) * (k + 1) / n_a
            r0, r1 = r_center - half_w, r_center + half_w
            xa0, za0 = cx + r0 * math.cos(a0), zc + r0 * math.sin(a0)
            xa1, za1 = cx + r1 * math.cos(a0), zc + r1 * math.sin(a0)
            xb0, zb0 = cx + r0 * math.cos(a1), zc + r0 * math.sin(a1)
            xb1, zb1 = cx + r1 * math.cos(a1), zc + r1 * math.sin(a1)
            add_quad_world(scene, (xa0, y_track_line, za0), (xa1, y_track_line, za1),
                           (xb1, y_track_line, zb1), (xb0, y_track_line, zb0),
                           "TrackLineWhiteDE", uv_scale=4.0, expected_n=(0, 1, 0))

    for li in range(0, 9):
        frac = li / 8.0
        r_lane = R_in + (R_out - R_in) * frac
        lw = 0.05 if 0 < li < 8 else 0.09
        for sx in (cx - r_lane, cx + r_lane):
            add_quad_world(scene, (sx - lw, y_track_line, z_n), (sx + lw, y_track_line, z_n),
                           (sx + lw, y_track_line, z_s), (sx - lw, y_track_line, z_s),
                           "TrackLineWhiteDE", uv_scale=4.0, expected_n=(0, 1, 0))
        track_arc_band(r_lane, lw, z_n, -math.pi, 0.0, 10)
        track_arc_band(r_lane, lw, z_s, 0.0, math.pi, 10)

    # White start/finish line across the west straight
    add_quad_world(scene, (cx - R_out, y_pitch_line, cz), (cx - R_in, y_pitch_line, cz),
                   (cx - R_in, y_pitch_line, cz + 0.16), (cx - R_out, y_pitch_line, cz + 0.16),
                   "TrackLineWhiteDE", uv_scale=4.0, expected_n=(0, 1, 0))

    # 6. Pitch white markings (flat +0.025m above pitch surface, crisp & zero Z-fight)
    def pitch_line(xa, za, xb, zb, w=0.15):
        dx, dz = xb - xa, zb - za
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L * w * 0.5, dx / L * w * 0.5
        add_quad_world(scene, (xa - nx, y_pitch_line, za - nz), (xa + nx, y_pitch_line, za + nz),
                       (xb + nx, y_pitch_line, zb + nz), (xb - nx, y_pitch_line, zb - nz),
                       "TrackLineWhiteDE", expected_n=(0, 1, 0))

    # Outer pitch boundary
    pitch_line(px0, pz0, px1, pz0)
    pitch_line(px1, pz0, px1, pz1)
    pitch_line(px1, pz1, px0, pz1)
    pitch_line(px0, pz1, px0, pz0)
    # Halfway line & center circle + center spot
    pitch_line(px0, cz, px1, cz)
    for k in range(24):
        a0 = math.tau * k / 24.0
        a1 = math.tau * (k + 1) / 24.0
        r_c = 9.15
        pitch_line(cx + r_c * math.cos(a0), cz + r_c * math.sin(a0),
                   cx + r_c * math.cos(a1), cz + r_c * math.sin(a1), w=0.13)
    pitch_line(cx - 0.25, cz, cx + 0.25, cz, w=0.5)
    # Penalty boxes (16.5m deep x 36m wide) + goal boxes (5.5m deep x 18.32m wide) + penalty arcs
    for z_goal, sgn in ((pz0, 1), (pz1, -1)):
        zz = z_goal + sgn * 16.5
        pitch_line(px0 + 12.0, z_goal, px0 + 12.0, zz)
        pitch_line(px1 - 12.0, z_goal, px1 - 12.0, zz)
        pitch_line(px0 + 12.0, zz, px1 - 12.0, zz)
        z_gb = z_goal + sgn * 5.5
        pitch_line(cx - 9.16, z_goal, cx - 9.16, z_gb)
        pitch_line(cx + 9.16, z_goal, cx + 9.16, z_gb)
        pitch_line(cx - 9.16, z_gb, cx + 9.16, z_gb)
        # Penalty arc (radius 9.15 around penalty spot 11m from goal)
        z_spot = z_goal + sgn * 11.0
        for k in range(8):
            a0 = -0.60 + 1.20 * k / 8.0
            a1 = -0.60 + 1.20 * (k + 1) / 8.0
            x_a = cx + 9.15 * math.sin(a0)
            z_a = z_spot + sgn * 9.15 * math.cos(a0)
            x_b = cx + 9.15 * math.sin(a1)
            z_b = z_spot + sgn * 9.15 * math.cos(a1)
            if sgn * (z_a - z_goal) > 16.5 or sgn * (z_b - z_goal) > 16.5:
                pitch_line(x_a, z_a, x_b, z_b, w=0.12)
    # Corner arcs
    for cx_c, cz_c, a_start in ((px0, pz0, 0.0), (px1, pz0, math.pi * 0.5), (px1, pz1, math.pi), (px0, pz1, -math.pi * 0.5)):
        for k in range(4):
            a0 = a_start + (math.pi * 0.5) * (k / 4.0)
            a1 = a_start + (math.pi * 0.5) * ((k + 1) / 4.0)
            pitch_line(cx_c + 1.0 * math.cos(a0), cz_c + 1.0 * math.sin(a0),
                       cx_c + 1.0 * math.cos(a1), cz_c + 1.0 * math.sin(a1), w=0.10)

    # 7. Goalposts at North & South ends (standing on flat deck)
    for z_g, sgn in ((pz0 - 1.4, 1), (pz1 + 1.4, -1)):
        gy = y_pitch
        for sx in (cx - 3.66, cx + 3.66):
            add_cyl_world(scene, sx, z_g, gy - 0.25, gy + 2.44, 0.075, "TrackLineWhiteDE", segs=8)
        add_beam_world(scene, (cx - 3.66, gy + 2.44, z_g), (cx + 3.66, gy + 2.44, z_g), 0.075, "TrackLineWhiteDE", segs=8)
        for sx in (cx - 3.66, cx + 3.66):
            add_beam_world(scene, (sx, gy + 2.44, z_g), (sx, gy + 1.85, z_g - sgn * 1.8), 0.035, "GalvSteelDE", segs=4)
            add_beam_world(scene, (sx, gy + 0.05, z_g), (sx, gy + 1.85, z_g - sgn * 1.8), 0.035, "GalvSteelDE", segs=4)
        add_beam_world(scene, (cx - 3.66, gy + 1.85, z_g - sgn * 1.8), (cx + 3.66, gy + 1.85, z_g - sgn * 1.8), 0.035, "GalvSteelDE", segs=4)


def add_sweeping_grandstand(scene, name, side, z_len, x_front, x_back, depth, top_h, red_trim=False, sign_mat=None):
    """Build a curved sweeping grandstand with stepped terracotta-orange & KSV red-white seating tiers,
    cantilevered standing-seam ribbed roof, underside truss bracing, perimeter handrails & rear retaining skirts.
    side: 'W' (Haupttribuene, faces East), 'E' (Osttribuene, faces West),
          'N' (Nordtribuene, faces South), 'S' (Suedtribuene, faces North).
    """
    # Grandstands seating tiers: vibrant KSV red / warm orange / white rows + crisp pale concrete stair aisles & safety handrails
    cx_st, cz_st = 5734.0, -5159.0
    # Center along the stand length
    if side in ("W", "E"):
        y_center = 142.38
        n_seg = 8
        half_len = z_len * 0.5
        curve_bow = 6.0 if side == "E" else 3.5
        # Iconic Auestadion seat palette: alternating KSV red / warm orange / white rows broken by crisp concrete aisles
        def seat_mat_for_tier(ti, n_tiers):
            if red_trim:
                # Haupttribuene (West): bold KSV red / white / warm orange / blue VIP-accent pattern
                blocks = ("StadiumSeatKsvRedDE", "StadiumSeatKsvWhiteDE", "StadiumSeatKsvRedDE", "StadiumSeatOrangeLightDE",
                          "StadiumSeatBlueDE", "StadiumSeatBlueDE", "StadiumSeatOrangeLightDE", "StadiumSeatKsvWhiteDE",
                          "StadiumSeatKsvRedDE", "StadiumSeatKsvRedDE")
                return blocks[ti % len(blocks)]
            # Osttribuene & other stands: vibrant KSV red, warm orange & crisp white horizontal ribs
            if ti in (0, 9):
                return "StadiumSeatKsvRedDE"
            if ti in (3, 6):
                return "StadiumSeatKsvWhiteDE"
            return "StadiumSeatOrangeLightDE" if (ti % 2 == 1) else "StadiumSeatOrangeDE"

        def bleached_seat(mat, bay_i, tier_i):
            # Cycle 7: subtle sun-bleached per-bay-block terracotta/red tone alternation (0 extra verts/textures)
            h = (bay_i * 3 + tier_i * 5 + (1 if side == "E" else 0)) % 7
            if mat in ("StadiumSeatKsvRedDE", "StadiumSeatKsvRedBleachedDE", "StadiumSeatRedSunDE"):
                if h in (1, 4):
                    return "StadiumSeatKsvRedBleachedDE"
                if h in (2, 6):
                    return "StadiumSeatRedSunDE"
                return "StadiumSeatKsvRedDE"
            if mat in ("StadiumSeatOrangeDE", "StadiumSeatOrangeLightDE", "StadiumSeatOrangePaleDE"):
                if h in (0, 3):
                    return "StadiumSeatOrangePaleDE"
                return "StadiumSeatOrangeLightDE" if (tier_i % 2 == 0) else "StadiumSeatOrangeDE"
            if mat == "StadiumSeatKsvWhiteDE" and h in (0, 4):
                return "StadiumSeatWarmDE" if False else "StadiumSeatKsvWhiteDE"
            return mat

        def x_curve(s):
            bow = (1.0 - s * s) * curve_bow
            if side == "W":
                return x_front - bow * 0.30, x_back - bow * 0.55
            else:
                return x_front + bow * 0.30, x_back + bow * 0.50

        s_vals = [-1.0 + 2.0 * i / n_seg for i in range(n_seg + 1)]

        def xf(s):
            return x_curve(s)[0]

        def xb(s):
            return x_curve(s)[1]

        # 1. Rear structural wall with plinth, glazed VIP/concourse strip, top wall & parapet
        for i in range(n_seg):
            s0, s1 = s_vals[i], s_vals[i + 1]
            z0, z1 = cz_st + s0 * half_len, cz_st + s1 * half_len
            xb0, xb1 = xb(s0), xb(s1)
            gy0, gy1 = scene.ground_y(xb0, z0), scene.ground_y(xb1, z1)
            base0, base1 = gy0 - 1.8, gy1 - 1.8
            top = y_center + top_h
            nx_out = (-1.0, 0.0) if side == "W" else (1.0, 0.0)
            # Lower concrete wall
            add_quad_world(scene, (xb0, base0, z0), (xb1, base1, z1), (xb1, top, z1), (xb0, top, z0),
                           "StadiumConcreteDE", uv_scale=3.5, expected_n=(nx_out[0], 0, nx_out[1]))
            # Upper fascia trim band
            add_quad_world(scene, (xb0 + nx_out[0]*0.06, top - 0.90, z0), (xb1 + nx_out[0]*0.06, top - 0.90, z1),
                           (xb1 + nx_out[0]*0.06, top, z1), (xb0 + nx_out[0]*0.06, top, z0),
                           "StadiumRoofTrimDE" if red_trim else "StadiumConcreteDarkDE",
                           uv_scale=2.5, expected_n=(nx_out[0], 0, nx_out[1]))
            # Glazed concourse / VIP band on rear facade
            g0, g1 = max(gy0, gy1) + 3.0, top - 2.6
            inw0, inw1 = xb0 + nx_out[0]*0.03, xb1 + nx_out[0]*0.03
            add_quad_world(scene, (inw0, g0, z0 + 0.3), (inw1, g0, z1 - 0.3), (inw1, g1, z1 - 0.3), (inw0, g1, z0 + 0.3),
                           "ArenaGlassDE", uv_scale=3.0, expected_n=(nx_out[0], 0, nx_out[1]))
            for frac in (0.0, 0.5):
                zf = z0 + (z1 - z0) * frac
                xf_c = xb0 + (xb1 - xb0) * frac
                add_quad_world(scene, (xf_c + nx_out[0]*0.14, g0, zf - 0.35), (xf_c + nx_out[0]*0.14, g0, zf + 0.35),
                               (xf_c + nx_out[0]*0.14, g1, zf + 0.35), (xf_c + nx_out[0]*0.14, g1, zf - 0.35),
                               "StadiumConcreteDE", uv_scale=2.0, expected_n=(nx_out[0], 0, nx_out[1]))
            # Rear stepped retaining skirt & buttress wall into the eastern hillside (Osttribuene) or rear apron
            if side == "E":
                # Deep solid retaining wall plunging below the hillside ridge (max gy ~148.2m) down to 139.0m
                x_ret = xb0 + 2.4
                add_quad_world(scene, (x_ret, 139.0, z0), (x_ret, 139.0, z1), (x_ret, top - 0.60, z1), (x_ret, top - 0.60, z0),
                               "StadiumConcreteDarkDE", uv_scale=4.0, expected_n=(1.0, 0, 0))
                add_quad_world(scene, (xb0, g0 - 0.4, z0), (x_ret, g0 - 0.4, z0),
                               (x_ret, g0 - 0.4, z1), (xb0, g0 - 0.4, z1),
                               "StadiumConcreteDE", uv_scale=4.0, expected_n=(0, 1, 0))
            else:
                # Rear concrete apron / buttress footing
                x_ret = xb0 - 2.0
                skirt_y = min(gy0, gy1) - 1.4
                add_quad_world(scene, (x_ret, skirt_y, z0), (xb0, skirt_y, z0), (xb0, gy0 + 0.45, z0), (x_ret, gy0 + 0.45, z0),
                               "StadiumConcreteDE", uv_scale=3.0, expected_n=(-1.0, 0, 0))
                add_quad_world(scene, (x_ret, gy0 + 0.45, z0), (xb0, gy0 + 0.45, z0),
                               (xb1, gy1 + 0.45, z1), (x_ret, gy1 + 0.45, z1),
                               "StadiumConcreteDE", uv_scale=3.0, expected_n=(0, 1, 0))

        # 2. Stepped concrete terraces lined with vibrant forward-facing KSV/terracotta seating rows
        #    Cycle 6: tall inward-facing colored seat-back walls (0.76m) + segmented 3D seat-shell micro-fins
        #    so pitch-level eye-level renders show unmistakable orange/red/white/blue stadium seats.
        n_tiers = 10
        for ti in range(n_tiers):
            f0 = ti / n_tiers
            f1 = (ti + 1) / n_tiers
            y_tread = y_center + 0.45 + (top_h - 2.0) * f0
            y_next = y_center + 0.45 + (top_h - 2.0) * f1
            rise = y_next - y_tread
            row_mat = seat_mat_for_tier(ti, n_tiers)
            n_face = (1.0, 0.0) if side == "W" else (-1.0, 0.0)
            for i in range(n_seg):
                row_mat_i = bleached_seat(row_mat, i, ti)
                s0, s1 = s_vals[i], s_vals[i + 1]
                z0, z1 = cz_st + s0 * half_len, cz_st + s1 * half_len
                xfa, xfb = xf(s0), xf(s1)
                xba, xbb = xb(s0), xb(s1)
                x0a, x1a = xfa + (xba - xfa) * f0, xfa + (xba - xfa) * f1
                x0b, x1b = xfb + (xbb - xfb) * f0, xfb + (xbb - xfb) * f1
                # Lower concrete step riser (crisp pale concrete kerb facing pitch)
                y_step = y_tread + min(0.34, rise * 0.28)
                add_quad_world(scene, (x1a, y_tread, z0), (x1b, y_tread, z1), (x1b, y_step, z1), (x1a, y_step, z0),
                               "StadiumConcreteDE", uv_scale=2.5, expected_n=(n_face[0], 0, n_face[1]))
                # Upper forward-facing vertical colored seat-back wall (0.76m tall so eye-level sightlines read vibrant seating)
                y_sb_top = y_next - min(0.14, rise * 0.12)
                add_quad_world(scene, (x1a, y_step, z0), (x1b, y_step, z1), (x1b, y_sb_top, z1), (x1a, y_sb_top, z0),
                               row_mat_i, uv_scale=2.5, expected_n=(n_face[0], 0, n_face[1]))
                # Crisp dark upper shadow slot under next row nosing
                add_quad_world(scene, (x1a, y_sb_top, z0), (x1b, y_sb_top, z1), (x1b, y_next, z1), (x1a, y_next, z0),
                               "TerraceRiserDarkDE", uv_scale=2.0, expected_n=(n_face[0], 0, n_face[1]))
                # Concrete walking tread + front concrete step nosing band
                add_quad_world(scene, (x0a, y_tread, z0), (x0b, y_tread, z1), (x1b, y_tread, z1), (x1a, y_tread, z0),
                               "TerraceConcreteDE", uv_scale=2.5, expected_n=(0, 1, 0))
                # Installed seating row pan + forward seat-back panel (vibrant KSV red / warm orange / white)
                xs_a = x0a + (x1a - x0a) * 0.20
                xs_b = x0a + (x1a - x0a) * 0.72
                xsb_a = x0b + (x1b - x0b) * 0.20
                xsb_b = x0b + (x1b - x0b) * 0.72
                add_quad_world(scene, (xs_a, y_tread + 0.06, z0), (xsb_a, y_tread + 0.06, z1),
                               (xsb_b, y_tread + 0.06, z1), (xs_b, y_tread + 0.06, z0),
                               row_mat_i, uv_scale=2.5, expected_n=(0, 1, 0))
                # Forward-facing colored seat-shell backrest at 72% of tread (0.74m tall, ground-connecting to front step)
                add_quad_world(scene, (xs_b, y_tread + 0.06, z0), (xsb_b, y_tread + 0.06, z1),
                               (xsb_b, y_tread + min(0.80, rise * 0.66), z1), (xs_b, y_tread + min(0.80, rise * 0.66), z0),
                               row_mat_i, uv_scale=2.4, expected_n=(n_face[0], 0, n_face[1]))
                # Segmented 3D seat-shell micro-fins / armrest dividers along each seating row (4 per segment every ~2.6m)
                for fin_k in range(4):
                    sf = s0 + (s1 - s0) * ((fin_k + 0.5) / 4.0)
                    zf = cz_st + sf * half_len
                    xff = xf(sf) + (xb(sf) - xf(sf)) * f0
                    xbf = xf(sf) + (xb(sf) - xf(sf)) * f1
                    x_f0 = xff + (xbf - xff) * 0.44
                    x_f1 = xff + (xbf - xff) * 0.73
                    y_f0 = y_tread + 0.06
                    y_f1 = y_tread + min(0.84, rise * 0.69)
                    fin_mat = row_mat_i if fin_k % 2 == 0 else "TerraceRiserDarkDE"
                    add_quad_world(scene, (x_f0, y_f0, zf - 0.055), (x_f1, y_f0, zf - 0.055),
                                   (x_f1, y_f1, zf - 0.055), (x_f0, y_f1, zf - 0.055),
                                   fin_mat, uv_scale=1.8, expected_n=(0, 0, -1))
            # Crisp pale concrete vertical stair aisles + grounded yellow safety handrails with posts
            for sa in (-0.5, 0.0, 0.5):
                za = cz_st + sa * half_len
                xfa, xba = xf(sa), xb(sa)
                x_ais0 = xfa + (xba - xfa) * f0 + 0.08
                x_ais1 = xfa + (xba - xfa) * f1 - 0.16
                add_quad_world(scene, (x_ais0, y_tread + 0.075, za - 0.34), (x_ais1, y_tread + 0.075, za - 0.34),
                               (x_ais1, y_tread + 0.075, za + 0.34), (x_ais0, y_tread + 0.075, za + 0.34),
                               "StairAisleConcreteDE", uv_scale=2.0, expected_n=(0, 1, 0))
                add_quad_world(scene, (x_ais1, y_tread + 0.075, za - 0.34), (x_ais1, y_tread + 0.075, za + 0.34),
                               (x_ais1, y_next + 0.075, za + 0.34), (x_ais1, y_next + 0.075, za - 0.34),
                               "StairAisleConcreteDE", uv_scale=2.0, expected_n=(n_face[0], 0, n_face[1]))
                # Yellow/grey steel stair-aisle safety handrail along aisle center + vertical posts
                if ti % 2 == 0:
                    add_beam_world(scene, (x_ais0 + 0.1, y_tread + 0.98, za), (x_ais1 - 0.1, y_next + 0.98, za),
                                   0.032, "StairHandrailYellowDE", segs=4)
                    add_beam_world(scene, (x_ais0 + 0.22, y_tread, za), (x_ais0 + 0.22, y_tread + 0.98, za),
                                   0.026, "StairHandrailYellowDE", segs=4)
                    add_beam_world(scene, (x_ais1 - 0.22, y_next, za), (x_ais1 - 0.22, y_next + 0.98, za),
                                   0.026, "StairHandrailYellowDE", segs=4)

        # Front perimeter steel handrail along concourse & mid-stand aisle rails
        rake_x_off = 0.45
        for hr_f in (0.02, 0.50):
            y_hr = y_center + 0.5 + (top_h - 2.0) * hr_f
            for i in range(n_seg):
                s0, s1 = s_vals[i], s_vals[i + 1]
                z0, z1 = cz_st + s0 * half_len, cz_st + s1 * half_len
                pa = xf(s0) + (-1.0 if side == "E" else 1.0) * rake_x_off
                pb = xf(s1) + (-1.0 if side == "E" else 1.0) * rake_x_off
                pb = 0.5 * (xf(s0) + xf(s1)) + (-1.0 if side == "E" else 1.0) * rake_x_off
                add_beam_world(scene, (pa, y_hr + 0.95, z0), (pb, y_hr + 0.95, z1), 0.045, "GalvSteelDE", segs=4)
                add_beam_world(scene, (pa, y_hr + 0.50, z0), (pb, y_hr + 0.50, z1), 0.032, "GalvSteelDE", segs=4)
                for frac in (0.0, 0.5):
                    zf = z0 + (z1 - z0) * frac
                    xf_h = xf(s0) + (xf(s1) - xf(s0)) * frac + (-1.0 if side == "E" else 1.0) * rake_x_off
                    add_beam_world(scene, (xf_h, y_hr, zf), (xf_h, y_hr + 0.95, zf), 0.04, "GalvSteelDE", segs=4)

        # 3. Sweeping cantilevered stadium roof shell + standing-seam ribs + underside truss bracing
        roof_y_back = top + 1.3
        roof_y_front = top + 3.9
        overhang = 8.5
        thick = 0.44
        sgn_out = 1.0 if side == "W" else -1.0
        for i in range(n_seg):
            s0, s1 = s_vals[i], s_vals[i + 1]
            z0, z1 = cz_st + s0 * half_len, cz_st + s1 * half_len
            xba, xbb = xb(s0), xb(s1)
            xfa, xfb = xf(s0), xf(s1)
            x_roof_back_a, x_roof_back_b = xba - sgn_out * 1.2, xbb - sgn_out * 1.2
            x_roof_tip_a = xfa + sgn_out * overhang
            x_roof_tip_b = xfb + sgn_out * overhang
            # Top roof skin
            add_quad_world(scene, (x_roof_back_a, roof_y_back, z0), (x_roof_back_b, roof_y_back, z1),
                           (x_roof_tip_b, roof_y_front, z1), (x_roof_tip_a, roof_y_front, z0),
                           "StadiumRoofWhiteDE", uv_scale=4.0, expected_n=(0, 1, 0))
            # Underside soffit
            add_quad_world(scene, (x_roof_back_a, roof_y_back - thick, z0), (x_roof_tip_a, roof_y_front - thick, z0),
                           (x_roof_tip_b, roof_y_front - thick, z1), (x_roof_back_b, roof_y_back - thick, z1),
                           "StadiumConcreteDE", uv_scale=4.0, expected_n=(0, -1, 0))
            # Crisp interior roof soffit lighting strips under the canopy (Cycle 5)
            for lw_f in (0.36, 0.78):
                xl_a = x_roof_back_a + (x_roof_tip_a - x_roof_back_a) * lw_f
                xl_b = x_roof_back_b + (x_roof_tip_b - x_roof_back_b) * lw_f
                yl_a = roof_y_back - thick + (roof_y_front - roof_y_back) * lw_f - 0.035
                add_quad_world(scene, (xl_a - 0.09, yl_a, z0 + 0.15), (xl_a + 0.09, yl_a, z0 + 0.15),
                               (xl_b + 0.09, yl_a, z1 - 0.15), (xl_b - 0.09, yl_a, z1 - 0.15),
                               "RoofSoffitLightStripDE", uv_scale=2.0, expected_n=(0, -1, 0))
            # Leading edge fascia
            edge_mat = "StadiumRoofTrimDE" if red_trim else "StadiumConcreteDarkDE"
            add_quad_world(scene, (x_roof_tip_a, roof_y_front - thick, z0), (x_roof_tip_b, roof_y_front - thick, z1),
                           (x_roof_tip_b, roof_y_front, z1), (x_roof_tip_a, roof_y_front, z0),
                           edge_mat, uv_scale=2.5, expected_n=(-sgn_out, 0, 0))
            # Standing-seam roof cladding ribs running down the roof slope every 2.4m (deduplicated segment seams)
            n_ribs_seg = 4
            for ri in range(n_ribs_seg):
                sf = s0 + (s1 - s0) * (ri / n_ribs_seg)
                zr = cz_st + sf * half_len
                xb_r, xf_r = xb(sf), xf(sf)
                xrb = xb_r - sgn_out * 1.2
                xrt = xf_r + sgn_out * overhang
                add_beam_world(scene, (xrb, roof_y_back + 0.07, zr), (xrt, roof_y_front + 0.07, zr),
                               0.055, "StadiumRoofRibDE", segs=4)
            # Underside roof truss bracing: horizontal purlins + diagonal V/X braces between ribs
            for frac in (0.0, 0.5):
                sf = s0 + (s1 - s0) * frac
                zf = cz_st + sf * half_len
                xb_f, xf_f = xb(sf), xf(sf)
                x_rb = xb_f - sgn_out * 1.2
                x_rt = xf_f + sgn_out * overhang
                # Raking rear support column
                add_quad_world(scene, (xb_f, top - 0.5, zf - 0.35),
                               (xb_f + sgn_out * 1.0, roof_y_back - 0.3, zf - 0.35),
                               (xb_f + sgn_out * 1.0, roof_y_back - 0.3, zf + 0.35),
                               (xb_f, top - 0.5, zf + 0.35),
                               "StadiumSteelDE", uv_scale=2.0, expected_n=(0, 0, 1))
                # Full-width roof truss: bottom chord, top chord, diagonals
                y_bot_rear = top + 0.3
                y_bot_tip = roof_y_front - thick - 1.35
                p_bot_r = (xb_f + sgn_out * 0.4, y_bot_rear, zf)
                p_bot_t = (x_rt, y_bot_tip, zf)
                p_tip = (x_rt, roof_y_front - thick * 0.6, zf)
                p_rb = (x_rb, roof_y_back - thick * 0.6, zf)
                add_beam_world(scene, p_bot_r, p_bot_t, 0.15, "StadiumSteelDE", segs=5)
                add_beam_world(scene, p_bot_r, p_tip, 0.18, "StadiumSteelDE", segs=5)
                add_beam_world(scene, p_bot_r, p_rb, 0.17, "StadiumSteelDE", segs=5)
                # Diagonal web members (V-bracing under the soffit)
                for wi in range(4):
                    fa = wi / 4.0
                    fb = (wi + 1) / 4.0
                    xa_c = x_rb + (x_rt - x_rb) * fa
                    xb_c = x_rb + (x_rt - x_rb) * fb
                    ya_soffit = roof_y_back - thick + (roof_y_front - roof_y_back) * fa
                    yb_soffit = roof_y_back - thick + (roof_y_front - roof_y_back) * fb
                    ya_chord = y_bot_rear + (y_bot_tip - y_bot_rear) * fa
                    yb_chord = y_bot_rear + (y_bot_tip - y_bot_rear) * fb
                    if wi % 2 == 0:
                        add_beam_world(scene, (xa_c, ya_soffit, zf), (xb_c, yb_chord, zf), 0.075, "StadiumSteelDE", segs=4)
                    else:
                        add_beam_world(scene, (xa_c, ya_chord, zf), (xb_c, yb_soffit, zf), 0.075, "StadiumSteelDE", segs=4)
            # Longitudinal purlin tying trusses together
            x_pur_a = xba - sgn_out * 0.4
            x_pur_b = xbb - sgn_out * 0.4
            add_beam_world(scene, (x_pur_a, top + 0.35, z0), (x_pur_b, top + 0.35, z1), 0.09, "StadiumSteelDE", segs=4)
            x_pur2_a = xfa + sgn_out * (overhang - 2.0)
            x_pur2_b = xfb + sgn_out * (overhang - 2.0)
            add_beam_world(scene, (x_pur2_a, roof_y_front - thick - 1.55, z0),
                           (x_pur2_b, roof_y_front - thick - 1.55, z1), 0.09, "StadiumSteelDE", segs=4)

        # 4. Rear fascia sign (e.g., AUESTADION on Haupttribuene) + West VIP press-box glazing under roof eaves
        if sign_mat:
            sx = xb(0.0) + (-0.35 if side == "W" else 0.35)
            add_fascia_sign(scene, sx, top - 1.9, cz_st + 8.0, -1.0 if side == "W" else 1.0, 0.0,
                            width=26.0, height=3.6, sign_mat=sign_mat, depth=0.35)
            add_fascia_sign(scene, sx, top - 1.9, cz_st - 17.0, -1.0 if side == "W" else 1.0, 0.0,
                            width=14.0, height=3.0, sign_mat=sign_mat, depth=0.35)
        # VIP / Press-box glazed frontage under West roof eaves (Haupttribuene Cycle 5)
        if red_trim:
            y_vip0 = top - 3.1
            y_vip1 = top - 0.85
            # Press box recessed glass wall spanning central 64 m of Haupttribuene rear-top band
            add_quad_world(scene, (xb(0.0) - 0.24, y_vip0, cz_st - 32.0),
                           (xb(0.0) - 0.24, y_vip0, cz_st + 32.0),
                           (xb(0.0) - 0.24, y_vip1, cz_st + 32.0),
                           (xb(0.0) - 0.24, y_vip1, cz_st - 32.0),
                           "ArenaGlassDE", uv_scale=2.8, expected_n=(-1.0, 0, 0))
            # Vertical aluminum mullions across press-box glazing every 2.2 m
            for mi in range(-14, 15):
                mz = cz_st + mi * 2.3
                add_quad_world(scene, (xb(0.0) - 0.32, y_vip0, mz - 0.07),
                               (xb(0.0) - 0.32, y_vip0, mz + 0.07),
                               (xb(0.0) - 0.32, y_vip1, mz + 0.07),
                               (xb(0.0) - 0.32, y_vip1, mz - 0.07),
                               "WhiteFrameDE", uv_scale=1.8, expected_n=(-1.0, 0, 0))
            # Horizontal press-box sill & header rails
            for y_rail in (y_vip0, y_vip1):
                add_quad_world(scene, (xb(0.0) - 0.34, y_rail - 0.10, cz_st - 32.2),
                               (xb(0.0) - 0.34, y_rail - 0.10, cz_st + 32.2),
                               (xb(0.0) - 0.34, y_rail + 0.10, cz_st + 32.2),
                               (xb(0.0) - 0.34, y_rail + 0.10, cz_st - 32.2),
                               "WhiteFrameDE", uv_scale=2.0, expected_n=(-1.0, 0, 0))
            # Warm lit press-box interior ceiling strip
            add_quad_world(scene, (xb(0.0) - 0.10, y_vip1 - 0.05, cz_st - 30.0),
                           (xb(0.0) - 0.10, y_vip1 - 0.05, cz_st + 30.0),
                           (xb(0.0) - 0.10, y_vip1 + 0.06, cz_st + 30.0),
                           (xb(0.0) - 0.10, y_vip1 + 0.06, cz_st - 30.0),
                           "RoofSoffitLightStripDE", uv_scale=2.0, expected_n=(-1.0, 0, 0))

    else:
        # North ('N') and South ('S') end stands, spanning X from cx_st - half_w to cx_st + half_w
        zf_line = x_front  # z closest to pitch
        zb_line = x_back   # z furthest from pitch
        n_seg = 8
        y_center = 142.38
        sign_face_n = (0.0, 1.0) if side == "N" else (0.0, -1.0)
        # Cycle 6: Fix inward pitch-facing normal sign (+Z for North stand, -Z for South stand)
        # so N/S grandstand roofs cantilever 8 m over the pitch and seat-back risers face the pitch.
        inp_n = sign_face_n[1]

        def z_bow(s):
            bow = (1.0 - s * s) * 0.8
            if side == "N":
                return zf_line + bow * 0.3, zb_line + bow * 0.6
            else:
                return zf_line - bow * 0.3, zb_line - bow * 0.6

        s_vals = [-1.0 + 2.0 * i / n_seg for i in range(n_seg + 1)]

        # Rear concrete wall
        for i in range(n_seg):
            s0, s1 = s_vals[i], s_vals[i + 1]
            x0, x1 = cx_st + s0 * (z_len * 0.5), cx_st + s1 * (z_len * 0.5)
            zb0, zb1 = z_bow(s0)[1], z_bow(s1)[1]
            g0, g1 = scene.ground_y(x0, zb0) - 1.8, scene.ground_y(x1, zb1) - 1.8
            top = y_center + top_h
            nz_out = 1.0 if side == "N" else -1.0
            add_quad_world(scene, (x0, g0, zb0), (x1, g1, zb1), (x1, top, zb1), (x0, top, zb0),
                           "StadiumConcreteDE", uv_scale=3.5, expected_n=(0, 0, nz_out))
            add_quad_world(scene, (x0, top - 0.85, zb0 + nz_out * 0.06), (x1, top - 0.85, zb1 + nz_out * 0.06),
                           (x1, top, zb1 + nz_out * 0.06), (x0, top, zb0 + nz_out * 0.06),
                           "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(0, 0, nz_out))

        # Stepped terracotta-orange terraces facing pitch (inp_n direction)
        # Cycle 6: vibrant forward-facing colored seat-back walls + 3D micro-fins & handrail posts
        n_tiers = 9
        for ti in range(n_tiers):
            f0 = ti / n_tiers
            f1 = (ti + 1) / n_tiers
            y_tread = y_center + 0.45 + (top_h - 2.0) * f0
            y_next = y_center + 0.45 + (top_h - 2.0) * f1
            rise = y_next - y_tread
            # Vibrant KSV red / white / warm orange alternating rows (North & South curved stands)
            if ti in (0, 8):
                row_mat_ns = "StadiumSeatKsvRedDE"
            elif ti in (3, 6):
                row_mat_ns = "StadiumSeatKsvWhiteDE"
            else:
                row_mat_ns = "StadiumSeatOrangeDE" if (ti % 2 == 0) else "StadiumSeatOrangeLightDE"
            for i in range(n_seg):
                h_ns = (i * 3 + ti * 5 + (2 if side == "S" else 0)) % 7
                if row_mat_ns in ("StadiumSeatKsvRedDE",):
                    row_mat = "StadiumSeatKsvRedBleachedDE" if h_ns in (1, 4) else ("StadiumSeatRedSunDE" if h_ns in (2, 6) else "StadiumSeatKsvRedDE")
                elif row_mat_ns in ("StadiumSeatOrangeDE", "StadiumSeatOrangeLightDE"):
                    row_mat = "StadiumSeatOrangePaleDE" if h_ns in (0, 3) else row_mat_ns
                else:
                    row_mat = row_mat_ns
                s0, s1 = s_vals[i], s_vals[i + 1]
                x0, x1 = cx_st + s0 * (z_len * 0.5), cx_st + s1 * (z_len * 0.5)
                zf0, zb0 = z_bow(s0)
                zf1, zb1 = z_bow(s1)
                z0a, z1a = zf0 + (zb0 - zf0) * f0, zf0 + (zb0 - zf0) * f1
                z0b, z1b = zf1 + (zb1 - zf1) * f0, zf1 + (zb1 - zf1) * f1
                # Lower concrete step riser
                y_step = y_tread + min(0.34, rise * 0.28)
                add_quad_world(scene, (x0, y_tread, z1a), (x1, y_tread, z1b), (x1, y_step, z1b), (x0, y_step, z1a),
                               "StadiumConcreteDE", uv_scale=2.5, expected_n=(0, 0, inp_n))
                # Upper forward-facing colored seat-back wall facing pitch
                y_sb_top = y_next - min(0.14, rise * 0.12)
                add_quad_world(scene, (x0, y_step, z1a), (x1, y_step, z1b), (x1, y_sb_top, z1b), (x0, y_sb_top, z1a),
                               row_mat, uv_scale=2.5, expected_n=(0, 0, inp_n))
                add_quad_world(scene, (x0, y_sb_top, z1a), (x1, y_sb_top, z1b), (x1, y_next, z1b), (x0, y_next, z1a),
                               "TerraceRiserDarkDE", uv_scale=2.0, expected_n=(0, 0, inp_n))
                add_quad_world(scene, (x0, y_tread, z0a), (x0, y_tread, z1a), (x1, y_tread, z1b), (x1, y_tread, z0b),
                               "TerraceConcreteDE", uv_scale=2.5, expected_n=(0, 1, 0))
                # Vibrant colored seating band atop each terrace tread + forward seat-back
                zs_a0 = z0a + (z1a - z0a) * 0.20
                zs_a1 = z0a + (z1a - z0a) * 0.72
                zs_b0 = z0b + (z1b - z0b) * 0.20
                zs_b1 = z0b + (z1b - z0b) * 0.72
                add_quad_world(scene, (x0, y_tread + 0.06, zs_a0), (x0, y_tread + 0.06, zs_a1),
                               (x1, y_tread + 0.06, zs_b1), (x1, y_tread + 0.06, zs_b0),
                               row_mat, uv_scale=2.5, expected_n=(0, 1, 0))
                add_quad_world(scene, (x0, y_tread + 0.06, zs_a1), (x1, y_tread + 0.06, zs_b1),
                               (x1, y_tread + min(0.80, rise * 0.66), zs_b1), (x0, y_tread + min(0.80, rise * 0.66), zs_a1),
                               row_mat, uv_scale=2.4, expected_n=(0, 0, inp_n))
                # Segmented 3D seat-shell micro-fins along N/S rows (4 per segment)
                for fin_k in range(4):
                    sf = s0 + (s1 - s0) * ((fin_k + 0.5) / 4.0)
                    xf_f = cx_st + sf * (z_len * 0.5)
                    zff, zbf = z_bow(sf)
                    z_f0 = zff + (zbf - zff) * f0 + (zbf - zff) * (f1 - f0) * 0.44
                    z_f1 = zff + (zbf - zff) * f0 + (zbf - zff) * (f1 - f0) * 0.73
                    y_f0 = y_tread + 0.06
                    y_f1 = y_tread + min(0.84, rise * 0.69)
                    fin_mat = row_mat if fin_k % 2 == 0 else "TerraceRiserDarkDE"
                    add_quad_world(scene, (xf_f - 0.055, y_f0, z_f0), (xf_f - 0.055, y_f0, z_f1),
                                   (xf_f - 0.055, y_f1, z_f1), (xf_f - 0.055, y_f1, z_f0),
                                   fin_mat, uv_scale=1.8, expected_n=(-1, 0, 0))
            # Crisp pale concrete vertical stair aisles + grounded yellow safety handrails
            for sa in (-0.5, 0.0, 0.5):
                xa = cx_st + sa * (z_len * 0.5)
                zfa, zba = z_bow(sa)
                z_ais0 = zfa + (zba - zfa) * f0 + 0.08
                z_ais1 = zfa + (zba - zfa) * f1 - 0.18
                add_quad_world(scene, (xa - 0.32, y_tread + 0.075, z_ais0), (xa + 0.32, y_tread + 0.075, z_ais0),
                               (xa + 0.32, y_tread + 0.075, z_ais1), (xa - 0.32, y_tread + 0.075, z_ais1),
                               "StairAisleConcreteDE", uv_scale=2.0, expected_n=(0, 1, 0))
                if ti % 2 == 0:
                    add_beam_world(scene, (xa, y_tread + 0.98, z_ais0 + 0.1), (xa, y_next + 0.98, z_ais1 - 0.1),
                                   0.030, "StairHandrailYellowDE", segs=4)
                    add_beam_world(scene, (xa, y_tread, z_ais0 + 0.22), (xa, y_tread + 0.98, z_ais0 + 0.22),
                                   0.025, "StairHandrailYellowDE", segs=4)
                    add_beam_world(scene, (xa, y_next, z_ais1 - 0.22), (xa, y_next + 0.98, z_ais1 - 0.22),
                                   0.025, "StairHandrailYellowDE", segs=4)

        # Front perimeter steel handrail along concourse
        for hr_f in (0.02, 0.55):
            y_hr = y_center + 0.5 + (top_h - 2.0) * hr_f
            for i in range(n_seg):
                s0, s1 = s_vals[i], s_vals[i + 1]
                x0, x1 = cx_st + s0 * (z_len * 0.5), cx_st + s1 * (z_len * 0.5)
                zf0, zb0 = z_bow(s0)
                zf1, zb1 = z_bow(s1)
                zha = zf0 + (zb0 - zf0) * hr_f + inp_n * 0.4
                zhb = zf1 + (zb1 - zf1) * hr_f + inp_n * 0.4
                add_beam_world(scene, (x0, y_hr + 0.95, zha), (x1, y_hr + 0.95, zhb), 0.045, "GalvSteelDE", segs=4)
                for frac in (0.0, 0.5):
                    xf = x0 + (x1 - x0) * frac
                    zh = zha + (zhb - zha) * frac
                    add_beam_world(scene, (xf, y_hr, zh), (xf, y_hr + 0.95, zh), 0.04, "GalvSteelDE", segs=4)

        # Sweeping cantilevered roof with ribs & truss bracing
        roof_y_back = top + 1.2
        roof_y_front = top + 3.5
        overhang = 8.0
        thick = 0.42
        for i in range(n_seg):
            s0, s1 = s_vals[i], s_vals[i + 1]
            x0, x1 = cx_st + s0 * (z_len * 0.5), cx_st + s1 * (z_len * 0.5)
            zf0, zb0 = z_bow(s0)
            zf1, zb1 = z_bow(s1)
            z_rb0, z_rb1 = zb0 + nz_out * 1.0, zb1 + nz_out * 1.0
            z_rt0, z_rt1 = zf0 + inp_n * overhang, zf1 + inp_n * overhang
            add_quad_world(scene, (x0, roof_y_back, z_rb0), (x1, roof_y_back, z_rb1),
                           (x1, roof_y_front, z_rt1), (x0, roof_y_front, z_rt0),
                           "StadiumRoofWhiteDE", uv_scale=4.0, expected_n=(0, 1, 0))
            add_quad_world(scene, (x0, roof_y_back - thick, z_rb0), (x0, roof_y_front - thick, z_rt0),
                           (x1, roof_y_front - thick, z_rt1), (x1, roof_y_back - thick, z_rb1),
                           "StadiumConcreteDE", uv_scale=4.0, expected_n=(0, -1, 0))
            # Interior soffit lighting strips under North & South stand canopies (Cycle 5)
            for lw_f in (0.38, 0.78):
                xl0 = x0 + (x1 - x0) * lw_f
                zl_a = z_rb0 + (z_rt0 - z_rb0) * lw_f - 0.09
                zl_b = z_rb1 + (z_rt1 - z_rb1) * lw_f - 0.09
                add_quad_world(scene, (x0 + 0.2, roof_y_back - thick + (roof_y_front - roof_y_back) * lw_f - 0.035, zl_a),
                               (x1 - 0.2, roof_y_back - thick + (roof_y_front - roof_y_back) * lw_f - 0.035, zl_b),
                               (x1 - 0.2, roof_y_back - thick + (roof_y_front - roof_y_back) * lw_f - 0.035, zl_b + 0.18),
                               (x0 + 0.2, roof_y_back - thick + (roof_y_front - roof_y_back) * lw_f - 0.035, zl_a + 0.18),
                               "RoofSoffitLightStripDE", uv_scale=2.0, expected_n=(0, -1, 0))
            add_quad_world(scene, (x0, roof_y_front - thick, z_rt0), (x1, roof_y_front - thick, z_rt1),
                           (x1, roof_y_front, z_rt1), (x0, roof_y_front, z_rt0),
                           "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(0, 0, inp_n))
            # Standing-seam roof ribs (deduplicated segment seams)
            for ri in range(4):
                xr = x0 + (x1 - x0) * (ri / 4.0)
                add_beam_world(scene, (xr, roof_y_back + 0.07, z_rb0), (xr, roof_y_front + 0.07, z_rt0),
                               0.055, "StadiumRoofRibDE", segs=4)
            for frac in (0.0, 0.5):
                sf = s0 + (s1 - s0) * frac
                xf = cx_st + sf * (z_len * 0.5)
                zf_f, zb_f = z_bow(sf)
                p_bot = (xf, top - 0.8, zb_f - nz_out * 0.4)
                p_tip = (xf, roof_y_front - thick * 0.6, zf_f + inp_n * overhang)
                p_rb = (xf, roof_y_back - thick * 0.6, zb_f + nz_out * 1.0)
                p_bt = (xf, roof_y_front - thick - 1.25, zf_f + inp_n * overhang)
                p_br = (xf, top + 0.25, zb_f - nz_out * 0.4)
                add_beam_world(scene, p_br, p_bt, 0.14, "StadiumSteelDE", segs=5)
                add_beam_world(scene, p_bot, p_tip, 0.19, "StadiumSteelDE", segs=5)
                add_beam_world(scene, p_bot, p_rb, 0.17, "StadiumSteelDE", segs=5)
                add_beam_world(scene, p_br, p_tip, 0.15, "StadiumSteelDE", segs=5)
                # Diagonal braces under roof
                add_beam_world(scene, (xf, roof_y_back - thick, zb_f + nz_out * 0.2),
                               (xf, roof_y_front - thick - 1.25, zf_f + inp_n * overhang), 0.085, "StadiumSteelDE", segs=4)


def add_corner_stand_wedge(scene, corner, cx_c, cz_c, radius, height_m, angle_center_deg):
    """Curved corner stand wedge connecting adjacent grandstands to form an enclosed oval bowl."""
    y0 = 142.38
    n_ang = 4
    span_deg = 24.0
    r_in, r_out = 12.0, radius
    top = y0 + height_m
    for ai in range(n_ang):
        a0 = math.radians(angle_center_deg - span_deg * 0.5 + span_deg * ai / n_ang)
        a1 = math.radians(angle_center_deg - span_deg * 0.5 + span_deg * (ai + 1) / n_ang)

        def P(r, ang, y):
            return (cx_c + r * math.cos(ang), y, cz_c + r * math.sin(ang))

        # Outer rear wall segment plunging deep to terrain
        add_quad_world(scene, P(r_out, a0, y0 - 2.0), P(r_out, a1, y0 - 2.0), P(r_out, a1, top), P(r_out, a0, top),
                       "StadiumConcreteDE", uv_scale=3.0, expected_n=(math.cos((a0 + a1) * 0.5), 0, math.sin((a0 + a1) * 0.5)))
        # Stepped terracotta-orange seating rings (7 tiers) -- Cycle 6 forward-facing colored seat-backs & fins
        n_t = 7
        ang_mid = (a0 + a1) * 0.5
        for ti in range(n_t):
            r0 = r_in + (r_out - r_in) * ti / n_t
            r1 = r_in + (r_out - r_in) * (ti + 1) / n_t
            yt = y0 + 0.45 + (height_m - 1.8) * ti / n_t
            yn = y0 + 0.45 + (height_m - 1.8) * (ti + 1) / n_t
            rise = yn - yt
            if ti in (0, 6):
                c_mat = "StadiumSeatKsvRedDE"
            elif ti == 3:
                c_mat = "StadiumSeatKsvWhiteDE"
            else:
                c_mat = "StadiumSeatOrangeDE" if ti % 2 == 0 else "StadiumSeatOrangeLightDE"
            hc = (ai * 3 + ti * 5 + (1 if corner in ("NE", "SE") else 0)) % 7
            if c_mat == "StadiumSeatKsvRedDE":
                c_mat = "StadiumSeatKsvRedBleachedDE" if hc in (1, 4) else ("StadiumSeatRedSunDE" if hc in (2, 6) else "StadiumSeatKsvRedDE")
            elif c_mat in ("StadiumSeatOrangeDE", "StadiumSeatOrangeLightDE"):
                c_mat = "StadiumSeatOrangePaleDE" if hc in (0, 3) else c_mat
            add_quad_world(scene, P(r0, a0, yt), P(r0, a1, yt), P(r1, a1, yt), P(r1, a0, yt),
                           "TerraceConcreteDE", uv_scale=2.5, expected_n=(0, 1, 0))
            # Lower concrete riser + upper forward-facing colored seat-back wall
            y_step = yt + min(0.32, rise * 0.28)
            y_sb_top = yn - min(0.13, rise * 0.12)
            add_quad_world(scene, P(r1, a1, yt), P(r1, a0, yt), P(r1, a0, y_step), P(r1, a1, y_step),
                           "StadiumConcreteDE", uv_scale=2.5,
                           expected_n=(-math.cos(ang_mid), 0, -math.sin(ang_mid)))
            add_quad_world(scene, P(r1, a1, y_step), P(r1, a0, y_step), P(r1, a0, y_sb_top), P(r1, a1, y_sb_top),
                           c_mat, uv_scale=2.5, expected_n=(-math.cos(ang_mid), 0, -math.sin(ang_mid)))
            add_quad_world(scene, P(r1, a1, y_sb_top), P(r1, a0, y_sb_top), P(r1, a0, yn), P(r1, a1, yn),
                           "TerraceRiserDarkDE", uv_scale=2.0, expected_n=(-math.cos(ang_mid), 0, -math.sin(ang_mid)))
            # Vibrant KSV red / orange / white seating band + forward-facing seat-shell backrest
            rs0 = r0 + (r1 - r0) * 0.20
            rs1 = r0 + (r1 - r0) * 0.72
            add_quad_world(scene, P(rs0, a0, yt + 0.06), P(rs0, a1, yt + 0.06),
                           P(rs1, a1, yt + 0.06), P(rs1, a0, yt + 0.06),
                           c_mat, uv_scale=2.5, expected_n=(0, 1, 0))
            add_quad_world(scene, P(rs1, a0, yt + 0.06), P(rs1, a1, yt + 0.06),
                           P(rs1, a1, yt + min(0.74, rise * 0.66)), P(rs1, a0, yt + min(0.74, rise * 0.66)),
                           c_mat, uv_scale=2.4, expected_n=(-math.cos(ang_mid), 0, -math.sin(ang_mid)))
            # 2D-derived 3D seat-shell micro-fins per angle segment
            for ff in (0.25, 0.75):
                af = a0 + (a1 - a0) * ff
                add_quad_world(scene, P(r0 + (r1 - r0) * 0.46, af, yt + 0.06),
                               P(r0 + (r1 - r0) * 0.73, af, yt + 0.06),
                               P(r0 + (r1 - r0) * 0.73, af, yt + min(0.78, rise * 0.70)),
                               P(r0 + (r1 - r0) * 0.46, af, yt + min(0.78, rise * 0.70)),
                               c_mat, uv_scale=1.8, expected_n=(-math.sin(af), 0, math.cos(af)))
        # Crisp pale concrete corner stair aisles + grounded yellow handrails
        for af_ais in (0.25, 0.75):
            aa = a0 + (a1 - a0) * af_ais
            add_quad_world(scene, P(r_in + 0.6, aa, yt + 0.075), P(r_in + 0.95, aa, yt + 0.075),
                           P(r_out - 0.5, aa, yt + 0.075), P(r_out - 0.85, aa, yt + 0.075),
                           "StairAisleConcreteDE", uv_scale=2.0, expected_n=(0, 1, 0))
            add_beam_world(scene, P(r_in + 0.75, aa, y0 + 1.50), P(r_out - 0.55, aa, y0 + 1.95),
                           0.030, "StairHandrailYellowDE", segs=4)
            add_beam_world(scene, P(r_in + 0.78, aa, y0 + 0.75), P(r_in + 0.78, aa, y0 + 1.50),
                           0.024, "StairHandrailYellowDE", segs=4)
        # Roof canopy over corner wedge + ribs
        r_roof_in = r_in - 4.5
        roof_back = top + 1.1
        roof_front = top + 2.6
        add_quad_world(scene, P(r_out + 1.0, a0, roof_back), P(r_out + 1.0, a1, roof_back),
                       P(r_roof_in, a1, roof_front), P(r_roof_in, a0, roof_front),
                       "StadiumRoofWhiteDE", uv_scale=4.0, expected_n=(0, 1, 0))
        add_quad_world(scene, P(r_out + 1.0, a0, roof_back - 0.4), P(r_roof_in, a0, roof_front - 0.4),
                       P(r_roof_in, a1, roof_front - 0.4), P(r_out + 1.0, a1, roof_back - 0.4),
                       "StadiumConcreteDE", uv_scale=4.0, expected_n=(0, -1, 0))
        add_quad_world(scene, P(r_roof_in, a0, roof_front - 0.4), P(r_roof_in, a1, roof_front - 0.4),
                       P(r_roof_in, a1, roof_front), P(r_roof_in, a0, roof_front),
                       "StadiumConcreteDarkDE", uv_scale=2.0,
                       expected_n=(math.cos((a0 + a1) * 0.5), 0, math.sin((a0 + a1) * 0.5)))
        # Ribs & strut
        for frac in (0.2, 0.8):
            af = a0 + (a1 - a0) * frac
            add_beam_world(scene, P(r_out + 1.0, af, roof_back + 0.06), P(r_roof_in, af, roof_front + 0.06),
                           0.05, "StadiumRoofRibDE", segs=4)
        add_beam_world(scene, P(r_out * 0.85, (a0 + a1) * 0.5, top - 0.6), P(r_roof_in, (a0 + a1) * 0.5, roof_front - 0.3),
                       0.16, "StadiumSteelDE", segs=5)
        # Perimeter handrail
        add_beam_world(scene, P(r_in + 0.4, a0, y0 + 1.45), P(r_in + 0.4, a1, y0 + 1.45), 0.045, "GalvSteelDE", segs=4)


def add_floodlight_pylon(scene, blk, wx, wz, aim_xz, height=32.5):
    """Tall steel stadium floodlight pylon with lattice bracing & angled floodlight lamp bank."""
    wx, wz = safe_spot(scene, wx, wz, blk, pad=1.5, max_r=6.0, margin=2.5)
    gy = scene.ground_y(wx, wz)
    y_bot = gy - 1.5
    y_top = gy + height

    # Concrete foundation pedestal
    add_box_world(scene, wx - 1.4, wx + 1.4, y_bot, gy + 0.9, wz - 1.4, wz + 1.4, "StadiumConcreteDE", uv_scale=2.0)

    # Twin steel legs converging near top (tapered lattice mast)
    y_mid = gy + height * 0.58
    for sx, sz in ((-0.85, -0.85), (0.85, -0.85), (0.85, 0.85), (-0.85, 0.85)):
        # Bottom to mid
        add_beam_world(scene, (wx + sx, gy + 0.8, wz + sz), (wx + sx * 0.38, y_mid, wz + sz * 0.38), 0.14, "StadiumSteelDE", segs=6)
        # Mid to top
        add_beam_world(scene, (wx + sx * 0.38, y_mid, wz + sz * 0.38), (wx + sx * 0.18, y_top, wz + sz * 0.18), 0.11, "StadiumSteelDE", segs=6)

    # Horizontal & diagonal lattice bracing rings (crisp X-braced steel tower look)
    ring_fracs = (0.22, 0.50, 0.78, 0.96)
    rings = []
    for frac in ring_fracs:
        y = gy + height * frac
        r = 0.85 * (1.0 - frac * 0.78)
        rings.append((y, [(wx - r, y, wz - r), (wx + r, y, wz - r), (wx + r, y, wz + r), (wx - r, y, wz + r)]))
    for ri, (y, corners) in enumerate(rings):
        for k in range(4):
            p0, p1 = corners[k], corners[(k + 1) % 4]
            add_beam_world(scene, p0, p1, 0.055, "StadiumSteelDE", segs=4)
        if ri + 1 < len(rings):
            corners_hi = rings[ri + 1][1]
            for k in range(4):
                k2 = (k + 1) % 4
                # Alternating diagonal X-brace on each of the 4 mast faces
                add_beam_world(scene, corners[k], corners_hi[k2], 0.036, "StadiumSteelDE", segs=3)
                add_beam_world(scene, corners[k2], corners_hi[k], 0.036, "StadiumSteelDE", segs=3)

    # Top catwalk maintenance platform
    add_box_world(scene, wx - 2.4, wx + 2.4, y_top - 0.18, y_top + 0.18, wz - 2.4, wz + 2.4, "StadiumSteelDE", uv_scale=2.0)

    # Floodlight aim direction (toward pitch center)
    dx, dz = aim_xz[0] - wx, aim_xz[1] - wz
    dist = math.hypot(dx, dz) or 1.0
    ux, uz = dx / dist, dz / dist
    tx, tz = -uz, ux
    yaw_deg = math.degrees(math.atan2(uz, ux))

    # Angled lamp support yoke + 2x6 floodlight bank tilted slightly downward toward pitch
    p_head = (wx + ux * 0.6, y_top + 2.4, wz + uz * 0.6)
    add_beam_world(scene, (wx, y_top + 0.2, wz), p_head, 0.16, "StadiumSteelDE", segs=6)

    # 2 rows x 6 cols array of bright lamp housings facing pitch
    for row in range(2):
        dy = row * 1.35 - 0.2
        for col in range(5):
            dt = (col - 2.0) * 1.55
            lx = p_head[0] + tx * dt + ux * 0.25
            lz = p_head[2] + tz * dt + uz * 0.25
            ly = p_head[1] + dy
            # Housing box
            add_oriented_box(scene, lx, lz, yaw_deg, -0.32, 0.32, ly - 0.38, ly + 0.38, -0.55, 0.55, "StadiumSteelDE", uv_scale=2.0)
            # Bright lamp face angled toward pitch
            p0 = (lx - tx * 0.55 + ux * 0.30, ly - 0.45, lz - tz * 0.55 + uz * 0.30)
            p1 = (lx + tx * 0.55 + ux * 0.30, ly - 0.45, lz + tz * 0.55 + uz * 0.30)
            p2 = (lx + tx * 0.55 + ux * 0.30, ly + 0.45, lz + tz * 0.55 + uz * 0.30)
            p3 = (lx - tx * 0.55 + ux * 0.30, ly + 0.45, lz - tz * 0.55 + uz * 0.30)
            add_quad_world(scene, p0, p1, p2, p3, "FloodLampWhiteDE", expected_n=(ux, -0.35, uz))


def add_stadium_concourse_details(scene):
    """Stadium forecourt paving, turnstiles, flagpoles, retaining walls, trees, hedges, benches."""
    # West Vorplatz fan plaza paving (terrain-conforming concrete pavers)
    terrain_quad(scene, 5652.0, 5684.0, -5224.0, -5100.0, 0.03, "StadiumConcreteDE", nx=2, nz=4, uv_scale=4.0)

    # Flagpoles along Haupttribuene forecourt
    for i, fz in enumerate((-5208.0, -5120.0)):
        fx, fz_s = safe_spot(scene, 5664.0, fz, 1, pad=0.8, max_r=5.0, margin=2.0)
        gy = scene.ground_y(fx, fz_s)
        add_cyl_world(scene, fx, fz_s, gy - 0.3, gy + 9.5, 0.07, "GalvSteelDE", segs=6)

    # Perimeter concrete low retaining walls around stadium outer rim (terrain-grounded)
    rim_pts = [
        (5688.0, -5232.0), (5780.0, -5232.0), (5780.0, -5086.0), (5688.0, -5086.0), (5688.0, -5232.0),
    ]
    for i in range(len(rim_pts) - 1):
        ax, az = rim_pts[i]
        bx, bz = rim_pts[i + 1]
        segs = 4
        for k in range(segs):
            x0 = ax + (bx - ax) * k / segs
            z0 = az + (bz - az) * k / segs
            x1 = ax + (bx - ax) * (k + 1) / segs
            z1 = az + (bz - az) * (k + 1) / segs
            y0 = scene.ground_y(x0, z0)
            y1 = scene.ground_y(x1, z1)
            L = math.hypot(x1 - x0, z1 - z0)
            h = 0.55
            nx, nz = (z1 - z0) / L, -(x1 - x0) / L
            add_quad_world(scene, (x0, y0 - 1.2, z0), (x1, y1 - 1.2, z1), (x1, y1 + h, z1), (x0, y0 + h, z0),
                           "StadiumConcreteDE", uv_scale=2.5, expected_n=(nx, 0, nz))
            add_quad_world(scene, (x0, y0 - 1.2, z0), (x0, y0 + h, z0), (x1, y1 + h, z1), (x1, y1 - 1.2, z1),
                           "StadiumConcreteDE", uv_scale=2.5, expected_n=(-nx, 0, -nz))
            add_quad_world(scene, (x0, y0 + h, z0), (x1, y1 + h, z1), (x1 + nx * 0.4, y1 + h, z1 + nz * 0.4), (x0 + nx * 0.4, y0 + h, z0 + nz * 0.4),
                           "StadiumConcreteDarkDE", uv_scale=2.5, expected_n=(0, 1, 0))

    # Ticket / turnstile booths along West forecourt
    for idx_b, bz in enumerate((-5200.0, -5142.0)):
        bx, bz_s = safe_spot(scene, 5668.0, bz, 1, pad=2.0, max_r=6.0, margin=2.0)
        gy = scene.ground_y(bx, bz_s)
        add_box_world(scene, bx - 1.8, bx + 1.8, gy - 1.0, gy + 2.7, bz_s - 1.6, bz_s + 1.6, "StadiumConcreteDE", uv_scale=2.0)
        add_box_world(scene, bx - 2.1, bx + 2.1, gy + 2.5, gy + 2.85, bz_s - 1.9, bz_s + 1.9, "StadiumSteelDE", uv_scale=2.0)

    # Trees around stadium perimeter (native instances are lightweight; z > -5050 handled by Block 6 parking tree-grid)
    tree_pts = [
        (5670.0, -5254.0), (5686.0, -5272.0), (5720.0, -5274.0), (5754.0, -5276.0), (5786.0, -5272.0),
        (5824.0, -5266.0), (5836.0, -5238.0), (5842.0, -5202.0), (5844.0, -5164.0), (5842.0, -5128.0),
        (5836.0, -5094.0), (5822.0, -5062.0), (5670.0, -5068.0), (5668.0, -5094.0),
        (5680.0, -5226.0), (5680.0, -5100.0), (5830.0, -5159.0),
    ]
    for i, (tx, tz) in enumerate(tree_pts):
        add_tree_safe(scene, 1, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=0.88 + 0.04 * (i % 4), yaw_deg=(i * 47) % 360)

    # Benches & bollards on West Vorplatz and East rim
    add_light_bench(scene, 1, 5660.0, -5160.0, yaw_deg=90.0, length=1.75)
    for bx, bz in [(5662.0, -5218.0), (5828.0, -5158.0)]:
        add_bollard_safe(scene, 1, bx, bz, style="drop_post")

    # Outer stadium perimeter galvanized steel post-and-rail pedestrian barriers (Cycle 3)
    # Verified 0 asphalt hits along north rim, east hillside outer shoulder & south rim.
    barrier_runs = [
        [(5692.0, -5256.0), (5714.0, -5256.0), (5736.0, -5256.0), (5774.0, -5256.0)],
        [(5823.0, -5216.0), (5823.0, -5186.0), (5823.0, -5156.0), (5823.0, -5126.0), (5823.0, -5102.0)],
        [(5698.0, -5062.0), (5724.0, -5062.0), (5748.0, -5062.0), (5774.0, -5062.0)],
    ]
    for run in barrier_runs:
        for i in range(len(run) - 1):
            ax, az = run[i]
            bx, bz = run[i + 1]
            L = math.hypot(bx - ax, bz - az)
            nseg = max(2, int(round(L / 2.4)))
            for k in range(nseg):
                t0, t1 = k / nseg, (k + 1) / nseg
                x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
                x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
                y0, y1 = scene.ground_y(x0, z0), scene.ground_y(x1, z1)
                # Buried galvanized post + twin horizontal guard rails
                add_cyl_world(scene, x0, z0, y0 - 0.65, y0 + 1.08, 0.045, "GalvSteelDE", segs=6)
                add_beam_world(scene, (x0, y0 + 1.02, z0), (x1, y1 + 1.02, z1), 0.036, "GalvSteelDE", segs=4)
                add_beam_world(scene, (x0, y0 + 0.56, z0), (x1, y1 + 0.56, z1), 0.030, "GalvSteelDE", segs=4)
            # End post of segment
            xe, ze = run[i + 1]
            ye = scene.ground_y(xe, ze)
            add_cyl_world(scene, xe, ze, ye - 0.65, ye + 1.08, 0.045, "GalvSteelDE", segs=6)

    # Hexagonal concrete planters on stadium outer rim & West Vorplatz (Cycle 3; 5708,-5042 planter moved to Block 6 parking lot)
    for px, pz, seed in [
        (5672.0, -5257.0, 341),
        (5710.0, -5258.0, 342),
        (5708.0, -5056.0, 343),
        (5824.0, -5202.0, 344),
        (5824.0, -5128.0, 345),
    ]:
        add_planter_safe(scene, 1, px, pz, yaw_deg=15.0 * (seed % 6), seed=seed)


def add_stadium_branding_and_scoreboard(scene):
    """Cycle 4: Trackside LED perimeter boards, North grandstand video scoreboard on lattice masts,
    infield team dugouts/shelters, and Auepark transition hedges around Auestadion north rim."""
    # 1. Trackside LED advertising boards (West in front of Haupttribuene facing East, East in front of Osttribuene facing West)
    #    Grounded via buried concrete/steel base skirts down to local terrain (~142.04m) so zero levitation.
    def led_board_row(x_pos, z_segments, nx, sign_mat):
        for zi, (za, zb, sh) in enumerate(z_segments):
            gy = min(scene.ground_y(x_pos, za), scene.ground_y(x_pos, zb))
            # Sit flush atop the stadium apron deck (142.32m) with buried concrete footings down to terrain
            y_bot = 142.28
            y_top = y_bot + 1.14
            cx_b, cz_b = x_pos, 0.5 * (za + zb)
            length = abs(zb - za)
            # Dark steel backing housing + top LED cap rail + 2 support legs per segment
            add_oriented_box(scene, cx_b, cz_b, 0.0, -0.12, 0.12, y_bot, y_top, -(length * 0.5), length * 0.5,
                             "DarkMetalFrameDE", uv_scale=1.6)
            add_oriented_box(scene, cx_b, cz_b, 0.0, -0.15, 0.15, y_top, y_top + 0.07, -(length * 0.5), length * 0.5,
                             "StadiumSteelDE", uv_scale=1.6)
            for z_leg in (za + 0.6, zb - 0.6):
                add_box_world(scene, cx_b - 0.18, cx_b + 0.18, gy - 0.35, gy + 0.10, z_leg - 0.16, z_leg + 0.16,
                              "StadiumConcreteDarkDE", uv_scale=1.5)
            # Crisp LED graphic face oriented toward pitch (fully above the 142.32 apron deck)
            x_face = x_pos + nx * 0.135
            add_fascia_sign(scene, x_face, 142.84, cz_b, nx, 0.0, width=length - 0.35, height=0.96,
                            sign_mat=sign_mat, depth=0.05)

    led_board_row(5690.95,
                  [(-5202.0, -5190.5, 0), (-5189.5, -5178.0, 1), (-5177.0, -5165.5, 2),
                   (-5164.5, -5153.0, 1), (-5151.5, -5140.0, 0), (-5138.0, -5126.5, 2), (-5125.5, -5114.0, 1)],
                  nx=1.0, sign_mat="SignBoardKSVDE")
    # East boards alternate Auestadion / KSV banner
    led_board_row(5777.15,
                  [(-5188.0, -5176.5, 0), (-5175.5, -5164.0, 1), (-5163.0, -5151.5, 2), (-5150.5, -5139.0, 0)],
                  nx=-1.0, sign_mat="SignBoardAuestDE")

    # 2. North grandstand video scoreboard on twin lattice masts behind Nordtribuene (z=-5255.8)
    sb_x0, sb_x1, sb_z = 5727.8, 5740.2, -5255.8
    sb_top_y = 159.4
    for mx in (sb_x0, sb_x1):
        gy_m = scene.ground_y(mx, sb_z)
        add_box_world(scene, mx - 0.55, mx + 0.55, gy_m - 1.2, gy_m + 0.55, sb_z - 0.55, sb_z + 0.55,
                      "StadiumConcreteDE", uv_scale=2.0)
        # Twin-tube stepped steel mast column with cross ties
        for dx_m in (-0.22, 0.22):
            add_beam_world(scene, (mx + dx_m, gy_m + 0.4, sb_z), (mx + dx_m * 0.55, sb_top_y, sb_z), 0.085,
                           "StadiumSteelDE", segs=6)
        for frac in (0.28, 0.56, 0.84):
            yy = gy_m + (sb_top_y - gy_m) * frac
            add_beam_world(scene, (mx - 0.20, yy, sb_z), (mx + 0.20, yy, sb_z), 0.045, "GalvSteelDE", segs=4)
        # Rear diagonal brace strut
        add_beam_world(scene, (mx, gy_m + 3.2, sb_z - 1.6), (mx, sb_top_y - 1.4, sb_z - 0.15), 0.065, "StadiumSteelDE", segs=5)
    gy_avg = 0.5 * (scene.ground_y(sb_x0, sb_z) + scene.ground_y(sb_x1, sb_z))
    # Horizontal steel truss beams supporting scoreboard frame
    add_beam_world(scene, (sb_x0 - 0.3, 156.1, sb_z), (sb_x1 + 0.3, 156.1, sb_z), 0.10, "StadiumSteelDE", segs=6)
    add_beam_world(scene, (sb_x0 - 0.3, 158.3, sb_z), (sb_x1 + 0.3, 158.3, sb_z), 0.10, "StadiumSteelDE", segs=6)
    for k in range(5):
        xd = sb_x0 + (sb_x1 - sb_x0) * k / 4.0
        add_beam_world(scene, (xd, 156.1, sb_z), (xd + 1.4, 158.3, sb_z), 0.045, "StadiumSteelDE", segs=4)
        add_beam_world(scene, (xd + 1.4, 156.1, sb_z), (xd, 158.3, sb_z), 0.045, "StadiumSteelDE", segs=4)
    # Scoreboard LED screen + housing box facing South (+Z toward stadium pitch)
    add_fascia_sign(scene, 5734.0, 157.15, sb_z + 0.12, 0.0, 1.0, width=11.8, height=4.35,
                    sign_mat="SignScoreboardDE", depth=0.42)
    # Top steel rain hood over scoreboard
    add_oriented_box(scene, 5734.0, sb_z, 0.0, -6.15, 6.15, 159.34, 159.50, -0.55, 0.55, "StadiumSteelDE", uv_scale=2.0)

    # 3. Infield team dugouts / benches along West touchline (grounded to FSB below pitch deck, 0.15m buried)
    for dz_dug in (-32.0, 1.0, 33.0):
        zc = -5159.0 + dz_dug
        if abs(dz_dug) > 20.0:
            zc = -5190.0 if dz_dug < 0 else -5128.0
        xc = 5700.5
        gy_d = scene.ground_y(xc, zc)
        y_deck = 142.395
        # 4 buried galvanized posts holding translucent roofline
        for dx_p in (-1.8, 1.8):
            for dz_p in (-1.7, 1.7):
                add_cyl_world(scene, xc + dx_p, zc + dz_p, gy_d - 0.20, y_deck + 2.25, 0.055, "GalvSteelDE", segs=6)
        # Cantilevered light metal canopy roof panel
        add_box_world(scene, xc - 2.15, xc + 2.15, y_deck + 2.18, y_deck + 2.34, zc - 2.15, zc + 2.15,
                      "StadiumRoofWhiteDE", uv_scale=2.0)
        # Team bench seating backboard (3 tier strip facing pitch/East)
        add_box_world(scene, xc - 1.55, xc - 1.15, y_deck - 0.12, y_deck + 0.46, zc - 1.85, zc + 1.85,
                      "StadiumSeatBlueDE", uv_scale=1.5)
        add_box_world(scene, xc - 1.15, xc - 0.55, y_deck - 0.12, y_deck + 0.48, zc - 1.85, zc + 1.85,
                      "PlazaBenchWoodDE", uv_scale=1.5)

    # 4. Auepark transition & stadium outer rim understory hedges (Cycle 6: lightweight ALPHA_MASK privet/hornbeam)
    add_understory_hedge(scene, 1, [(5668.0, -5056.0), (5712.0, -5055.0)], height=1.05, width=0.68, seed=354, step_m=1.45)
    add_understory_hedge(scene, 1, [(5716.0, -5055.0), (5764.0, -5055.0)], height=1.05, width=0.68, seed=355, step_m=1.45)
    add_understory_hedge(scene, 1, [(5768.0, -5055.0), (5818.0, -5055.0)], height=1.05, width=0.68, seed=356, step_m=1.45)
    # Cycle 6: New Auepark/stadium outer rim understory hedges along north rim, south rim & east hillside shoulder
    add_understory_hedge(scene, 1, [(5668.0, -5258.0), (5706.0, -5258.0)], height=1.02, width=0.66, seed=370, step_m=1.55)
    add_understory_hedge(scene, 1, [(5668.0, -5052.0), (5707.0, -5052.0)], height=1.00, width=0.66, seed=371, step_m=1.55)
    add_understory_hedge(scene, 1, [(5826.5, -5220.0), (5826.5, -5165.0)], height=1.04, width=0.66, seed=372, step_m=1.55)
    add_understory_hedge(scene, 1, [(5826.5, -5163.0), (5826.5, -5108.0)], height=1.04, width=0.66, seed=373, step_m=1.55)
    # Rim transition trees kept strictly inside Block 1 (z <= -5054, clear of asphalt)
    for tx, tz, sp, sc in [
        (5672.0, -5060.0, "linden", 0.95),
        (5790.0, -5060.0, "oak", 1.02),
        (5818.0, -5064.0, "birch", 0.88),
        (5828.0, -5058.0, "linden", 0.92),
    ]:
        add_tree_safe(scene, 1, tx, tz, species=sp, scale=sc, yaw_deg=(tx * 7) % 360)


def build_block_1(gt):
    scene = MapScene(name=GLB_ARENA, tiles=TILES, anchor_xz=(5762.0, -5160.0), radius=490.0)
    register_custom_materials(scene)

    # 1. Pitch & running track flush on .fsb
    add_stadium_track_and_pitch(scene)

    # 2. Sweeping curved grandstands & cantilevered roofs
    # Haupttribuene (West): front x~5691.5, back x~5662, z_len~114m, h=14.2m
    add_sweeping_grandstand(scene, "haupttribuene", "W", z_len=114.0, x_front=5691.8, x_back=5662.0,
                            depth=29.8, top_h=14.2, red_trim=True, sign_mat="SignAuestadionDE")
    # Osttribuene (East): front x~5776.2, back x~5816, z_len~172m, h=14.5m
    add_sweeping_grandstand(scene, "osttribuene", "E", z_len=170.0, x_front=5776.2, x_back=5816.0,
                            depth=39.8, top_h=14.5, red_trim=False, sign_mat=None)
    # Nordtribuene (North): front z~-5234, back z~-5250, span x~84m, h=10.9m
    add_sweeping_grandstand(scene, "nordtribuene", "N", z_len=82.0, x_front=-5235.0, x_back=-5251.0,
                            depth=16.0, top_h=10.9, red_trim=False, sign_mat=None)
    # Suedtribuene (South): front z~-5083, back z~-5056, span x~84m, h=10.9m
    add_sweeping_grandstand(scene, "suedtribuene", "S", z_len=84.0, x_front=-5082.5, x_back=-5057.0,
                            depth=25.5, top_h=10.9, red_trim=False, sign_mat=None)

    # 3. Four curved corner stand wedges completing the oval stadium bowl
    add_corner_stand_wedge(scene, "NW", 5702.0, -5222.0, 24.0, 11.0, 135.0)
    add_corner_stand_wedge(scene, "NE", 5770.0, -5220.0, 24.0, 11.2, 45.0)
    add_corner_stand_wedge(scene, "SW", 5702.0, -5094.0, 24.0, 11.0, 225.0)
    add_corner_stand_wedge(scene, "SE", 5770.0, -5092.0, 24.0, 11.2, 315.0)

    # 4. Four tall steel stadium floodlight pylons (32.5m)
    pitch_ctr = (5734.0, -5159.0)
    add_floodlight_pylon(scene, 1, 5672.0, -5248.0, pitch_ctr, height=32.5)
    add_floodlight_pylon(scene, 1, 5804.0, -5250.0, pitch_ctr, height=32.5)
    add_floodlight_pylon(scene, 1, 5672.0, -5068.0, pitch_ctr, height=32.5)
    add_floodlight_pylon(scene, 1, 5804.0, -5068.0, pitch_ctr, height=32.5)

    # 5. Forecourt, turnstiles, flagpoles, trees, hedges, benches
    add_stadium_concourse_details(scene)
    # 5b. Cycle 4: Trackside LED boards, video scoreboard, infield dugouts & park transition hedges/trees
    add_stadium_branding_and_scoreboard(scene)

    # 6. Remaining non-grandstand LoD2/OSM buildings in Block 1 (with concave recovery)
    # Exclude skipped/orphaned arches xo2m & xo22 (overlapped stadium stands), and shed 17FNa (handled in Block 6)
    skip_ids = {b["id"] for b in gt["buildings"] if b.get("name") in (
        "Haupttribuene", "Osttribuene", "Nordtribuene", "Suedtribuene",
        "(1:Eissporthalle)", "Probonio Arena", "Building_DEHE061800018YRI",
    )} | {"Building_DEHE06180000xo2m", "Building_DEHE06180000xo22", "Building_DEHE061800017FNa"}
    build_remaining_buildings(scene, gt, 1, exclude_ids=skip_ids)
    replace_flat_roof_decks(scene)

    sync_scene_anchor_y(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_ARENA}.glb")
    ok_b, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_ARENA}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')}")
    return {"scene": scene, "id": GLB_ARENA, "name": "KS-034 Auestadion Stadium Bowl", "glb": glb_path, "report": rep, "extra_masks": extra_masks_for(1)}


# ==============================================================================
# BLOCK 2 -- EISSPORTHALLE KASSEL / PROBONIO ARENA + AUESTADION TRAM HUB
# ==============================================================================

def add_barrel_vault_arena(scene):
    """Bespoke Eissporthalle Kassel / Probonio Arena barrel-vault ice arena + annex."""
    # Main arena orientation along SW-NE (~-24 deg), centered at (5627, -5076)
    cx, cz = 5627.0, -5076.0
    yaw_deg = -24.0
    L_hall = 74.0   # length along u
    W_hall = 56.0   # width along v
    wall_h = 7.6    # concrete lower wall height
    arch_rise = 6.8 # barrel vault rise above wall top
    gys = [scene.ground_y(cx + du * math.cos(math.radians(yaw_deg)) - dv * math.sin(math.radians(yaw_deg)),
                          cz + du * math.sin(math.radians(yaw_deg)) + dv * math.cos(math.radians(yaw_deg)))
           for du in (-L_hall * 0.5, 0.0, L_hall * 0.5) for dv in (-W_hall * 0.5, 0.0, W_hall * 0.5)]
    g_min, g_max = min(gys), max(gys)
    base_y = g_min - 1.8
    eave_y = g_max + wall_h

    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    def P2(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    def arch_y(v):
        return eave_y + arch_rise * math.sqrt(max(0.0, 1.0 - (v / (W_hall * 0.5)) ** 2))

    # 1. Lower concrete/white walls (4 sides) with dark blue metal upper fascia band + glazing & pilasters
    n_u = 10
    for sgn_v in (-1, 1):
        v_line = sgn_v * W_hall * 0.5
        for i in range(n_u):
            u0 = -L_hall * 0.5 + L_hall * i / n_u
            u1 = -L_hall * 0.5 + L_hall * (i + 1) / n_u
            um = 0.5 * (u0 + u1)
            # Lower concrete plinth-to-1.6m
            add_quad_world(scene, P(u0, v_line, base_y), P(u1, v_line, base_y), P(u1, v_line, g_max + 1.6), P(u0, v_line, g_max + 1.6),
                           "StadiumConcreteDarkDE", uv_scale=3.5, expected_n=(vu * sgn_v, 0, vv * sgn_v))
            # Mid white wall band 1.6..4.6m
            add_quad_world(scene, P(u0, v_line, g_max + 1.6), P(u1, v_line, g_max + 1.6), P(u1, v_line, g_max + 4.6), P(u0, v_line, g_max + 4.6),
                           "ArenaWallWhiteDE", uv_scale=3.5, expected_n=(vu * sgn_v, 0, vv * sgn_v))
            # Ribbon glazing band in mid-wall on every bay
            add_quad_world(scene, P(u0 + 0.55, v_line + vu * 0.06 * sgn_v, g_max + 2.15),
                           P(u1 - 0.55, v_line + vu * 0.06 * sgn_v, g_max + 2.15),
                           P(u1 - 0.55, v_line + vu * 0.06 * sgn_v, g_max + 4.15),
                           P(u0 + 0.55, v_line + vu * 0.06 * sgn_v, g_max + 4.15),
                           "ArenaGlassDE", uv_scale=3.2, expected_n=(vu * sgn_v, 0, vv * sgn_v))
            # Vertical glazing mullions inside ribbon
            for mi in (0.33, 0.66):
                um_m = u0 + (u1 - u0) * mi
                add_quad_world(scene, P(um_m - 0.10, v_line + vu * 0.10 * sgn_v, g_max + 2.15),
                               P(um_m + 0.10, v_line + vu * 0.10 * sgn_v, g_max + 2.15),
                               P(um_m + 0.10, v_line + vu * 0.10 * sgn_v, g_max + 4.15),
                               P(um_m - 0.10, v_line + vu * 0.10 * sgn_v, g_max + 4.15),
                               "ArenaBlueMetalDE", uv_scale=2.0, expected_n=(vu * sgn_v, 0, vv * sgn_v))
            # Upper blue-grey corrugated metal fascia band to eave
            add_quad_world(scene, P(u0, v_line, g_max + 4.6), P(u1, v_line, g_max + 4.6), P(u1, v_line, eave_y), P(u0, v_line, eave_y),
                           "ArenaBlueMetalDE", uv_scale=3.0, expected_n=(vu * sgn_v, 0, vv * sgn_v))
            # Vertical concrete pilasters every bay + horizontal banding stringcourse
            add_quad_world(scene, P(u0 - 0.35, v_line + vu * 0.38 * sgn_v, g_max - 0.2),
                           P(u0 + 0.35, v_line + vu * 0.38 * sgn_v, g_max - 0.2),
                           P(u0 + 0.35, v_line + vu * 0.38 * sgn_v, eave_y + 0.15),
                           P(u0 - 0.35, v_line + vu * 0.38 * sgn_v, eave_y + 0.15),
                           "StadiumConcreteDE", uv_scale=2.0, expected_n=(vu * sgn_v, 0, vv * sgn_v))
        # Horizontal dark blue belt cornice at eave
        add_quad_world(scene, P(-L_hall * 0.5 - 0.2, v_line + vu * 0.45 * sgn_v, eave_y - 0.35),
                       P(L_hall * 0.5 + 0.2, v_line + vu * 0.45 * sgn_v, eave_y - 0.35),
                       P(L_hall * 0.5 + 0.2, v_line + vu * 0.45 * sgn_v, eave_y + 0.25),
                       P(-L_hall * 0.5 - 0.2, v_line + vu * 0.45 * sgn_v, eave_y + 0.25),
                       "ArenaBlueMetalDE", uv_scale=3.0, expected_n=(vu * sgn_v, 0, vv * sgn_v))

    # East/West gable end walls (u = +-L_hall/2) with matching glazing & banding
    n_v = 8
    for sgn_u in (-1, 1):
        u_line = sgn_u * L_hall * 0.5
        for j in range(n_v):
            v0 = -W_hall * 0.5 + W_hall * j / n_v
            v1 = -W_hall * 0.5 + W_hall * (j + 1) / n_v
            add_quad_world(scene, P(u_line, v0, base_y), P(u_line, v1, base_y), P(u_line, v1, g_max + 1.6), P(u_line, v0, g_max + 1.6),
                           "StadiumConcreteDarkDE", uv_scale=3.5, expected_n=(cu * sgn_u, 0, su * sgn_u))
            add_quad_world(scene, P(u_line, v0, g_max + 1.6), P(u_line, v1, g_max + 1.6), P(u_line, v1, g_max + 4.6), P(u_line, v0, g_max + 4.6),
                           "ArenaWallWhiteDE", uv_scale=3.5, expected_n=(cu * sgn_u, 0, su * sgn_u))
            add_quad_world(scene, P(u_line + cu * 0.06 * sgn_u, v0 + 0.55, g_max + 2.15),
                           P(u_line + cu * 0.06 * sgn_u, v1 - 0.55, g_max + 2.15),
                           P(u_line + cu * 0.06 * sgn_u, v1 - 0.55, g_max + 4.15),
                           P(u_line + cu * 0.06 * sgn_u, v0 + 0.55, g_max + 4.15),
                           "ArenaGlassDE", uv_scale=3.2, expected_n=(cu * sgn_u, 0, su * sgn_u))
            add_quad_world(scene, P(u_line, v0, g_max + 4.6), P(u_line, v1, g_max + 4.6), P(u_line, v1, eave_y), P(u_line, v0, eave_y),
                           "ArenaBlueMetalDE", uv_scale=3.0, expected_n=(cu * sgn_u, 0, su * sgn_u))
            # Gable infill up to arch profile
            add_quad_world(scene, P(u_line, v0, eave_y), P(u_line, v1, eave_y),
                           P(u_line, v1, arch_y(v1)), P(u_line, v0, arch_y(v0)),
                           "ArenaRoofGreyDE", uv_scale=3.0, expected_n=(cu * sgn_u, 0, su * sgn_u))
        # Vertical pilasters on gable end
        for j in range(0, n_v + 1, 2):
            vp = -W_hall * 0.5 + W_hall * j / n_v
            add_quad_world(scene, P(u_line + cu * 0.32 * sgn_u, vp - 0.30, g_max - 0.2),
                           P(u_line + cu * 0.32 * sgn_u, vp + 0.30, g_max - 0.2),
                           P(u_line + cu * 0.32 * sgn_u, vp + 0.30, eave_y),
                           P(u_line + cu * 0.32 * sgn_u, vp - 0.30, eave_y),
                           "StadiumConcreteDE", uv_scale=2.0, expected_n=(cu * sgn_u, 0, su * sgn_u))

    # 2. Continuous ribbed barrel-vault steel roof along u with alternating metallic panel sheen bays + crown cap
    n_seg_u = 14
    n_arch = 14
    for i in range(n_seg_u):
        u0 = -L_hall * 0.5 + L_hall * i / n_seg_u
        u1 = -L_hall * 0.5 + L_hall * (i + 1) / n_seg_u
        for k in range(n_arch):
            v0 = -W_hall * 0.5 + W_hall * k / n_arch
            v1 = -W_hall * 0.5 + W_hall * (k + 1) / n_arch
            # Subtle metallic panel sheen alternation across vault bays & longitudinal panels
            if k == n_arch // 2 - 1 or k == n_arch // 2:
                mat_panel = "ArenaRoofLightDE"
            elif (i // 2 + k) % 2 == 0:
                mat_panel = "ArenaRoofGreyDE"
            else:
                mat_panel = "ArenaRoofLightDE" if (k % 2 == 0) else "ArenaRoofDarkDE"
            add_quad_world(scene, P(u0, v0, arch_y(v0)), P(u1, v0, arch_y(v0)),
                           P(u1, v1, arch_y(v1)), P(u0, v1, arch_y(v1)),
                           mat_panel, uv_scale=4.0, smooth=True, expected_n=(0, 1, 0))
        # Transverse structural steel arch rib at u0
        for k in range(n_arch):
            v0 = -W_hall * 0.5 + W_hall * k / n_arch
            v1 = -W_hall * 0.5 + W_hall * (k + 1) / n_arch
            add_beam_world(scene, P(u0, v0, arch_y(v0) + 0.09), P(u0, v1, arch_y(v1) + 0.09),
                           0.11, "StadiumSteelDE", segs=4)
    # Longitudinal standing-seam metal cladding ribs along the vault every ~4.0m
    n_long_ribs = 15
    for k in range(1, n_arch):
        vk = -W_hall * 0.5 + W_hall * k / n_arch
        yk = arch_y(vk) + 0.055
        for i in range(n_seg_u):
            u0 = -L_hall * 0.5 + L_hall * i / n_seg_u
            u1 = -L_hall * 0.5 + L_hall * (i + 1) / n_seg_u
            add_beam_world(scene, P(u0, vk, yk), P(u1, vk, yk), 0.05, "StadiumSteelDE", segs=3)
    # Light metallic ridge cap strip along vault crown (v=0)
    for i in range(n_seg_u):
        u0 = -L_hall * 0.5 + L_hall * i / n_seg_u
        u1 = -L_hall * 0.5 + L_hall * (i + 1) / n_seg_u
        add_quad_world(scene, P(u0, -0.75, arch_y(-0.75) + 0.04), P(u1, -0.75, arch_y(-0.75) + 0.04),
                       P(u1, 0.75, arch_y(0.75) + 0.04), P(u0, 0.75, arch_y(0.75) + 0.04),
                       "ArenaRoofLightDE", uv_scale=3.0, expected_n=(0, 1, 0))
    # Gable arch trim fascia rings (white/grey metal capping)
    for sgn_u in (-1, 1):
        u_line = sgn_u * (L_hall * 0.5 + 0.12)
        for k in range(n_arch):
            v0 = -W_hall * 0.5 + W_hall * k / n_arch
            v1 = -W_hall * 0.5 + W_hall * (k + 1) / n_arch
            add_beam_world(scene, P(u_line, v0, arch_y(v0) + 0.08), P(u_line, v1, arch_y(v1) + 0.08),
                           0.16, "StadiumRoofWhiteDE", segs=4)

    # 3. Glazed entrance foyer protruding on SW-facing side (towards tram hub)
    fy0 = g_max + 0.05
    add_oriented_box(scene, cx - 8.0 * cu - (W_hall * 0.5 + 3.5) * vu,
                     cz - 8.0 * su - (W_hall * 0.5 + 3.5) * vv,
                     yaw_deg, -13.0, 13.0, g_min - 1.6, fy0 + 4.2, -3.5, 3.5,
                     "ArenaWallWhiteDE", uv_scale=2.5)
    # Glazed foyer front curtain wall (facing SW, normal -vu, -vv) + vertical mullions
    p_f0 = P(-8.0 - 11.5, -(W_hall * 0.5 + 6.9), fy0 + 0.4)
    p_f1 = P(-8.0 + 11.5, -(W_hall * 0.5 + 6.9), fy0 + 0.4)
    p_f2 = P(-8.0 + 11.5, -(W_hall * 0.5 + 6.9), fy0 + 3.7)
    p_f3 = P(-8.0 - 11.5, -(W_hall * 0.5 + 6.9), fy0 + 3.7)
    add_quad_world(scene, p_f0, p_f1, p_f2, p_f3, "ArenaGlassDE", uv_scale=3.0, expected_n=(-vu, 0, -vv))
    for mi in range(-4, 5):
        um = -8.0 + mi * 2.4
        add_quad_world(scene, P(um - 0.10, -(W_hall * 0.5 + 7.02), fy0 + 0.4),
                       P(um + 0.10, -(W_hall * 0.5 + 7.02), fy0 + 0.4),
                       P(um + 0.10, -(W_hall * 0.5 + 7.02), fy0 + 3.7),
                       P(um - 0.10, -(W_hall * 0.5 + 7.02), fy0 + 3.7),
                       "ArenaBlueMetalDE", uv_scale=2.0, expected_n=(-vu, 0, -vv))
    # Protruding canopy over entrance
    add_oriented_box(scene, cx - 8.0 * cu - (W_hall * 0.5 + 5.0) * vu,
                     cz - 8.0 * su - (W_hall * 0.5 + 5.0) * vv,
                     yaw_deg, -14.5, 14.5, fy0 + 4.1, fy0 + 4.55, -6.5, 4.0,
                     "ArenaBlueMetalDE", uv_scale=2.5)
    # Signage: PROBONIO ARENA on foyer canopy + EISSPORTHALLE on west/Frankfurter fascia + gable PROBONIO ARENA
    mx = cx - 8.0 * cu - (W_hall * 0.5 + 9.2) * vu
    mz = cz - 8.0 * su - (W_hall * 0.5 + 9.2) * vv
    add_fascia_sign(scene, mx, fy0 + 5.7, mz, -vu, -vv, width=20.0, height=2.6, sign_mat="SignProbonioDE", depth=0.30)
    mx2 = cx + 14.0 * cu - (W_hall * 0.5 + 0.55) * vu
    mz2 = cz + 14.0 * su - (W_hall * 0.5 + 0.55) * vv
    add_fascia_sign(scene, mx2, eave_y - 1.45, mz2, -vu, -vv, width=18.0, height=2.4, sign_mat="SignEissporthalleDE", depth=0.28)
    # West gable wall large sign above entrance
    mx3, mz3 = P(-L_hall * 0.5 - 0.35, 0.0, 0.0)[0], P(-L_hall * 0.5 - 0.35, 0.0, 0.0)[2]
    add_fascia_sign(scene, mx3, g_max + 5.4, mz3, -cu, -su, width=22.0, height=2.6, sign_mat="SignProbonioDE", depth=0.30)

    # 4. Rooftop HVAC / chiller units on the vault
    for u_h in (-22.0, -4.0, 14.0):
        for v_h in (-12.0, 10.0):
            yv = arch_y(v_h)
            hx = cx + u_h * cu + v_h * vu
            hz = cz + u_h * su + v_h * vv
            add_oriented_box(scene, hx, hz, yaw_deg, -2.6, 2.6, yv - 0.2, yv + 1.35, -1.8, 1.8, "StadiumSteelDE", uv_scale=2.0)

    # 5. Attached eastern annex hall (matching LoD2 idx 73) with alternating metal bay bands, dock doors & spawns
    ax_u, ax_v = 34.0, 6.0
    ax, az = cx + ax_u * cu + ax_v * vu, cz + ax_u * su + ax_v * vv
    annex_top = eave_y - 1.6
    add_oriented_box(scene, ax, az, yaw_deg, -17.0, 17.0, g_min - 1.5, annex_top, -22.0, 22.0,
                     "ArenaWallWhiteDE", uv_scale=3.5)
    # Alternating metallic fascia panels along annex top band (subtle sheen bay rhythm)
    for bi in range(6):
        u_p0 = -17.0 + 34.0 * bi / 6.0
        u_p1 = -17.0 + 34.0 * (bi + 1) / 6.0
        band_mat = "ArenaRoofLightDE" if bi % 2 == 0 else "ArenaRoofGreyDE"
        for v_sign in (-1.0, 1.0):
            v_off = 22.06
            # Both long sides of annex (SW-facing and NE-facing)
            p0 = P(ax_u + u_p0, ax_v + v_sign * v_off, annex_top - 1.8)
            p1 = P(ax_u + u_p1, ax_v + v_sign * v_off, annex_top - 1.8)
            p2 = P(ax_u + u_p1, ax_v + v_sign * v_off, annex_top - 0.2)
            p3 = P(ax_u + u_p0, ax_v + v_sign * v_off, annex_top - 0.2)
            add_quad_world(scene, p0, p1, p2, p3, band_mat, uv_scale=2.5, expected_n=(vu * v_sign, 0, vv * v_sign))
    # Annex SW-facing wall (v = ax_v - 22 = -16): exposed ribbed steel loading-dock roller door + concrete hoods & bollards
    v_sw = ax_v - 22.0
    # Cycle 9: Only build exposed SW dock door at du_d=9 (u=43); du_d=-9,0 were inside main hall volume
    for du_d in (9.0,):
        x_door, z_door = P2(ax_u + du_d, v_sw - 0.08)
        gy_d = scene.ground_y(x_door, z_door)
        # Ribbed GarageDoorSteelDE panel (4.4m wide x 4.1m tall, grounded plinth)
        add_oriented_box(scene, x_door, z_door, yaw_deg, -2.2, 2.2, gy_d - 0.12, gy_d + 4.0, -0.10, 0.10,
                         "GarageDoorSteelDE", uv_scale=2.4)
        # Dark steel door frame jambs & lintel
        for du_j in (-2.34, 2.34):
            xj, zj = P2(ax_u + du_d + du_j, v_sw - 0.11)
            add_oriented_box(scene, xj, zj, yaw_deg, -0.14, 0.14, gy_d - 0.15, gy_d + 4.18, -0.12, 0.14,
                             "DarkMetalFrameDE", uv_scale=2.0)
        xl, zl = P2(ax_u + du_d, v_sw - 0.12)
        add_oriented_box(scene, xl, zl, yaw_deg, -2.50, 2.50, gy_d + 4.02, gy_d + 4.32, -0.18, 0.18,
                         "DarkMetalFrameDE", uv_scale=2.0)
        # Yellow/black dock corner bollards flanking each roller door
        for du_b in (-2.72, 2.72):
            xb, zb = P2(ax_u + du_d + du_b, v_sw - 0.55)
            gy_b = scene.ground_y(xb, zb)
            add_cyl_world(scene, xb, zb, gy_b - 0.45, gy_b + 0.95, 0.075, "TactileYellowDE", segs=8)
    # Annex NE-facing wall (v = +28): 2 pedestrian / spawn steel doors with small canopy hoods & wall lamps
    v_ne = ax_v + 22.0
    for du_s in (-8.0, 8.0):
        x_sd, z_sd = P2(ax_u + du_s, v_ne + 0.08)
        gy_s = scene.ground_y(x_sd, z_sd)
        add_oriented_box(scene, x_sd, z_sd, yaw_deg, -0.85, 0.85, gy_s - 0.12, gy_s + 2.45, -0.09, 0.10,
                         "GarageDoorSteelDE", uv_scale=1.8)
        add_oriented_box(scene, x_sd, z_sd, yaw_deg, -0.98, 0.98, gy_s - 0.15, gy_s + 2.58, -0.10, 0.11,
                         "DarkMetalFrameDE", uv_scale=1.5)
        # Small pitched metal rain hood above door
        x_hd, z_hd = P2(ax_u + du_s, v_ne + 0.45)
        add_oriented_box(scene, x_hd, z_hd, yaw_deg, -1.15, 1.15, gy_s + 2.58, gy_s + 2.74, -0.52, 0.52,
                         "ArenaRoofLightDE", uv_scale=2.0)

    # 6. Bespoke glazed foyer ticket/cloakroom kiosk near SW entrance (P(9.5, -36.5), 0 asphalt pad 0.45)
    ku, kv = 9.5, -(W_hall * 0.5 + 8.5)
    kx, kz = P2(ku, kv)
    gy_k = scene.ground_y(kx, kz)
    fq_k = gy_k + 0.24
    # Concrete plinth base buried into terrain
    add_oriented_box(scene, kx, kz, yaw_deg, -2.45, 2.45, gy_k - 0.9, fq_k, -1.75, 1.75,
                     "StadiumConcreteDarkDE", uv_scale=2.4)
    # Kiosk walls (white enclosure + blue corner columns)
    add_oriented_box(scene, kx, kz, yaw_deg, -2.25, 2.25, fq_k, fq_k + 2.55, -1.55, 1.55,
                     "ArenaWallWhiteDE", uv_scale=2.4)
    for cu_k in (-2.25, 2.25):
        for cv_k in (-1.55, 1.55):
            cx_k, cz_k = P2(ku + cu_k, kv + cv_k)
            add_oriented_box(scene, cx_k, cz_k, yaw_deg, -0.14, 0.14, fq_k, fq_k + 2.65, -0.14, 0.14,
                             "ArenaBlueMetalDE", uv_scale=2.0)
    # Front (SW-facing, -vu/-vv) ticket service windows (glazed with blue mullions)
    for du_w in (-1.35, 0.0, 1.35):
        xw, zw = P2(ku + du_w, kv - 1.59)
        add_oriented_box(scene, xw, zw, yaw_deg, -0.52, 0.52, fq_k + 0.95, fq_k + 2.18, -0.05, 0.05,
                         "ArenaGlassDE", uv_scale=2.0)
        # Service counter sill lip
        xc, zc = P2(ku + du_w, kv - 1.72)
        add_oriented_box(scene, xc, zc, yaw_deg, -0.58, 0.58, fq_k + 0.88, fq_k + 0.96, -0.15, 0.15,
                         "ArenaBlueMetalDE", uv_scale=1.8)
    # Side glazed window on east/west returns of kiosk
    for du_e in (-2.29, 2.29):
        xe, ze = P2(ku + du_e, kv)
        add_oriented_box(scene, xe, ze, yaw_deg, -0.05, 0.05, fq_k + 0.95, fq_k + 2.18, -0.95, 0.95,
                         "ArenaGlassDE", uv_scale=2.0)
    # Overhanging blue metal kiosk canopy roof with light metal edge trim
    add_oriented_box(scene, kx, kz, yaw_deg, -2.65, 2.65, fq_k + 2.55, fq_k + 2.86, -1.95, 1.95,
                     "ArenaBlueMetalDE", uv_scale=2.4)
    add_oriented_box(scene, kx, kz, yaw_deg, -2.72, 2.72, fq_k + 2.82, fq_k + 2.96, -2.02, 2.02,
                     "StadiumRoofWhiteDE", uv_scale=2.4)
    # Mini kiosk fascia sign facing SW
    skx, skz = P2(ku, kv - 1.58)
    add_fascia_sign(scene, skx, fq_k + 2.15, skz, -vu, -vv, width=3.2, height=0.45, sign_mat="SignProbonioDE", depth=0.10)

    # 7. Cycle 5: EISSPORTHALLE KASSEL / KASSEL HUSKIES entrance fascia signage & illuminated ticket booth details
    # Crisp EISSPORTHALLE entrance header band across top of glazed foyer (just under canopy edge, facing SW plaza)
    ex_can, ez_can = P2(-8.0, -(W_hall * 0.5 + 7.04))
    add_fascia_sign(scene, ex_can, fy0 + 3.88, ez_can, -vu, -vv, width=19.2, height=0.46,
                    sign_mat="SignEissEntranceDE", depth=0.14)
    # KASSEL HUSKIES ice-hockey fascia sign over west gable foyer side + east annex plaza edge
    gx_w, gz_w = P2(-L_hall * 0.5 - 0.45, -(W_hall * 0.5 - 6.0))
    add_fascia_sign(scene, gx_w, g_max + 3.4, gz_w, -cu, -su, width=16.5, height=1.65,
                    sign_mat="SignHuskiesDE", depth=0.26)
    # Illuminated ticket booth fascia strip + warm interior light + over-counter header sign
    hud_u0, hud_u1 = ku - 2.2, ku + 2.2
    tx_h, tz_h = P2(ku, kv - 1.78)
    add_oriented_box(scene, tx_h, tz_h, yaw_deg, -2.25, 2.25, fq_k + 2.24, fq_k + 2.46, -0.10, 0.10,
                     "RoofSoffitLightStripDE", uv_scale=2.0)
    # "KASSEN" / EISSPORTHALLE header sign on ticket booth front
    add_fascia_sign(scene, skx, fq_k + 2.66, skz - vv * 0.05, -vu, -vv, width=3.9, height=0.50,
                    sign_mat="SignEissEntranceDE", depth=0.12)
    # Illuminated ticket-window glow panels flanking the 3 service counters
    for du_w in (-1.35, 0.0, 1.35):
        xw, zw = P2(ku + du_w, kv - 1.60)
        add_oriented_box(scene, xw, zw, yaw_deg, -0.44, 0.44, fq_k + 2.02, fq_k + 2.14, -0.04, 0.04,
                         "RoofSoffitLightStripDE", uv_scale=1.8)
    # 2 extra plaza lamp posts flanking foyer entrance walkway (min sep > 10m from existing 4 lamps)
    extra_lamp_pts = []
    for (lu, lv) in [(-12.8, -41.2), (12.0, -40.8)]:
        lx, lz = P2(lu, lv)
        extra_lamp_pts.append((lx, lz))
    scene.add_lamp_row(extra_lamp_pts, spacing=100.0, style="de_galv_led", min_dedup_m=8.0, height=5.4)
    # Ticket queue guidance bollards (2 drop posts near kiosk front corners)
    for bx, bz in [P2(7.6, -39.2), P2(12.2, -38.8)]:
        add_bollard_safe(scene, 2, bx, bz, style="drop_post")
    # Cycle 8: Subtle roof skylight strips, mushroom vents, HVAC box & 2nd exposed SW dock door on annex
    add_eissporthalle_annex_rooftop_details(scene, cx, cz, yaw_deg, annex_top, eave_y)


def add_tram_platform(scene, blk, p0, p1, width_m=3.2, height_m=0.24, sign_mat=None, with_tactile=True):
    """Build raised concrete tram platform islands strictly clear of GM_ASPHALT, conforming to terrain."""
    fsb = scene.fsb
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    if L < 1.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    n_seg = max(6, int(L / 2.5))
    hw = width_m * 0.5
    last_safe = None
    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        ax, az = p0[0] + dx * t0, p0[1] + dz * t0
        bx, bz = p0[0] + dx * t1, p0[1] + dz * t1
        # Check all 4 corners + midpoint + edge mids clear of GM_ASPHALT
        chk = [
            (ax - vx * hw, az - vz * hw), (ax + vx * hw, az + vz * hw),
            (bx - vx * hw, bz - vz * hw), (bx + vx * hw, bz + vz * hw),
            (0.5 * (ax + bx), 0.5 * (az + bz)),
            (0.5 * (ax + bx) - vx * hw, 0.5 * (az + bz) - vz * hw),
            (0.5 * (ax + bx) + vx * hw, 0.5 * (az + bz) + vz * hw),
        ]
        if any(fsb.has_asphalt_pad(qx, qz, pad=0.28) or scene.is_asphalt(qx, qz) for qx, qz in chk):
            continue
        if any(blk_of(qx, qz) != blk for qx, qz in chk):
            continue
        ya = scene.ground_y(ax, az) + height_m
        yb = scene.ground_y(bx, bz) + height_m
        ya_b = scene.ground_y(ax, az) - 0.55
        yb_b = scene.ground_y(bx, bz) - 0.55
        aL = (ax - vx * hw, ya, az - vz * hw)
        aR = (ax + vx * hw, ya, az + vz * hw)
        bL = (bx - vx * hw, yb, bz - vz * hw)
        bR = (bx + vx * hw, yb, bz + vz * hw)
        add_quad_world(scene, aL, aR, bR, bL, "PlatformSlabDE", uv_scale=2.0, expected_n=(0, 1, 0))
        add_quad_world(scene, (aL[0], ya_b, aL[2]), (bL[0], yb_b, bL[2]), bL, aL, "StadiumConcreteDE", uv_scale=2.0, expected_n=(-vx, 0, -vz))
        add_quad_world(scene, (aR[0], ya_b, aR[2]), aR, bR, (bR[0], yb_b, bR[2]), "StadiumConcreteDE", uv_scale=2.0, expected_n=(vx, 0, vz))
        if with_tactile:
            tv = hw - 0.28
            add_quad_world(scene,
                           (ax + vx * tv - vx * 0.14, ya + 0.015, az + vz * tv - vz * 0.14),
                           (ax + vx * tv + vx * 0.14, ya + 0.015, az + vz * tv + vz * 0.14),
                           (bx + vx * tv + vx * 0.14, yb + 0.015, bz + vz * tv + vz * 0.14),
                           (bx + vx * tv - vx * 0.14, yb + 0.015, bz + vz * tv - vz * 0.14),
                           "TactileYellowDE", expected_n=(0, 1, 0))
        last_safe = (0.5 * (ax + bx), 0.5 * (az + bz), ya)
    if sign_mat and last_safe:
        sx, sz = safe_spot(scene, last_safe[0], last_safe[1], blk, pad=1.0, max_r=4.0, margin=1.5)
        gy = scene.ground_y(sx, sz)
        yaw = math.degrees(math.atan2(uz, ux))
        add_cyl_world(scene, sx, sz, gy - 0.4, gy + 3.2, 0.07, "GalvSteelDE", segs=8)
        add_oriented_box(scene, sx, sz, yaw, -1.0, 1.0, gy + 2.55, gy + 3.35, -0.08, 0.08, sign_mat, uv_scale=1.0)


def add_catenary_line(scene, pts_xz, height_m=6.2, mast_step=28.0):
    """Catenary masts and overhead contact wire along a tram polyline."""
    if len(pts_xz) < 2:
        return
    all_masts = []
    # Place masts along polyline segments
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 2.0:
            continue
        n = max(1, int(round(L / mast_step)))
        for k in range(n):
            t = (k + 0.5) / n
            mx, mz = ax + (bx - ax) * t, az + (bz - az) * t
            sx, sz = safe_spot(scene, mx, mz, 2, pad=1.3, max_r=5.0, margin=2.0)
            gy = scene.ground_y(sx, sz)
            add_cyl_world(scene, sx, sz, gy - 0.8, gy + height_m, 0.11, "GalvSteelDE", segs=8)
            # Cantilever arm toward wire
            add_beam_world(scene, (sx, gy + height_m - 0.2, sz), (mx, gy + height_m - 0.1, mz), 0.05, "GalvSteelDE", segs=4)
            all_masts.append((sx, sz, gy))
    # Overhead contact wire following polyline
    for i in range(len(pts_xz) - 1):
        ax, az = pts_xz[i]
        bx, bz = pts_xz[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(L / 8.0))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
            x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
            y0 = scene.ground_y(x0, z0) + height_m - 0.15
            y1 = scene.ground_y(x1, z1) + height_m - 0.15
            add_beam_world(scene, (x0, y0, z0), (x1, y1, z1), 0.025, "CatenaryWireDE", segs=3)


def build_block_2(gt):
    scene = MapScene(name=GLB_EIS_HUB, tiles=TILES, anchor_xz=(5602.0, -5160.0), radius=490.0)
    register_custom_materials(scene)

    # 1. Eissporthalle / Probonio Arena bespoke hero
    add_barrel_vault_arena(scene)

    # 2. Auestadion Tram Hub (Platforms A & B along Frankfurter Str / Auestadion corridor)
    #    Platform B (outer/west): (5530.2,-5137.8) -> (5565.2,-5245.2)
    add_tram_platform(scene, 2, (5530.2, -5137.8), (5565.2, -5245.2), width_m=3.4, height_m=0.22,
                      sign_mat="SignTramB_DE")
    #    Platform A (inner/east): (5537.8,-5134.2) -> (5572.8,-5242.8)
    add_tram_platform(scene, 2, (5537.8, -5134.2), (5572.8, -5242.8), width_m=3.4, height_m=0.22,
                      sign_mat="SignTramA_DE")
    # Glass shelters, NVV stop pylons, benches, bollards around Hub A/B
    add_shelter_safe(scene, 2, 5544.0, -5178.0, yaw=115.0)
    add_shelter_safe(scene, 2, 5558.0, -5212.0, yaw=115.0)
    add_shelter_safe(scene, 2, 5552.0, -5150.0, yaw=-65.0)
    for px, pz, yaw in [(5532.0, -5152.0, 115.0), (5548.0, -5202.0, 115.0), (5564.0, -5232.0, 115.0), (5556.0, -5166.0, -65.0)]:
        add_nvv_pylon_safe(scene, 2, px, pz, yaw_deg=yaw)
    for bx, bz, yaw in [(5535.0, -5166.0, 205.0), (5560.0, -5142.0, 25.0)]:
        add_light_bench(scene, 2, bx, bz, yaw_deg=yaw, length=1.6)
    for bx, bz in [(5528.0, -5148.0), (5568.0, -5232.0)]:
        add_bollard_safe(scene, 2, bx, bz, style="drop_post")
    # Vorplatz tram stop (Platforms C/D along Vorplatz corridor) + second shelter + tactile guide strips
    add_tram_platform(scene, 2, (5626.0, -5205.0), (5647.0, -5271.0), width_m=3.0, height_m=0.20,
                      sign_mat="SignVorplatzDE")
    add_tram_platform(scene, 2, (5635.5, -5201.4), (5656.2, -5268.1), width_m=3.0, height_m=0.20,
                      sign_mat="SignVorplatzDE")
    add_shelter_safe(scene, 2, 5654.0, -5242.0, yaw=118.0)
    add_shelter_safe(scene, 2, 5664.0, -5234.0, yaw=-62.0)
    add_nvv_pylon_safe(scene, 2, 5650.0, -5224.0, yaw_deg=118.0)
    add_nvv_pylon_safe(scene, 2, 5656.0, -5254.0, yaw_deg=-62.0)
    add_nvv_pylon_safe(scene, 2, 5662.0, -5220.0, yaw_deg=118.0)
    for bx, bz, yaw in [(5652.0, -5222.0, 208.0), (5658.0, -5260.0, 28.0), (5660.0, -5238.0, 28.0)]:
        add_light_bench(scene, 2, bx, bz, yaw_deg=yaw, length=1.6)
    for bx, bz in [(5624.0, -5208.0), (5650.0, -5266.0), (5668.0, -5226.0), (5664.0, -5250.0)]:
        add_bollard_safe(scene, 2, bx, bz, style="drop_post")
    # Bike racks (U-shaped galvanized steel racks) near tram hub and Vorplatz
    for rx, rz in [(5562.0, -5150.0), (5564.0, -5154.0), (5566.0, -5158.0), (5662.0, -5228.0), (5664.0, -5232.0)]:
        gx, gz = safe_spot(scene, rx, rz, 2, pad=0.7, max_r=5.0, margin=1.2)
        gy_b = scene.ground_y(gx, gz)
        for dx_b in (-0.45, 0.45):
            add_cyl_world(scene, gx + dx_b, gz, gy_b - 0.25, gy_b + 0.85, 0.035, "GalvSteelDE", segs=6)
        add_beam_world(scene, (gx - 0.45, gy_b + 0.85, gz), (gx + 0.45, gy_b + 0.85, gz), 0.035, "GalvSteelDE", segs=6)

    # Crosswalks along Hub A/B & Vorplatz (flush RM_ZebraWhiteDE strips at +0.018m above live asphalt)
    add_crosswalk_safe(scene, (5538.0, -5138.0), (5550.0, -5133.0), width=3.0, style="zebra")
    add_crosswalk_safe(scene, (5556.0, -5238.0), (5572.0, -5244.0), width=3.0, style="zebra")
    add_crosswalk_safe(scene, (5628.0, -5206.0), (5637.0, -5202.0), width=3.0, style="zebra")

    # Cycle 3: Crosswalk connector stub sidewalks (curb + paver sidewalk landings) + planters & StVO signs
    add_street_corridor(scene, [(5552.1, -5248.5), (5548.5, -5255.0)], side=-1, width=1.9, with_lamps=False)
    add_street_corridor(scene, [(5577.9, -5228.3), (5582.0, -5221.5)], side=-1, width=1.9, with_lamps=False)
    add_street_corridor(scene, [(5635.4, -5198.3), (5638.0, -5192.0)], side=-1, width=1.9, with_lamps=False)
    # Planters & stop/30 signs near crosswalk landings
    add_planter_safe(scene, 2, 5656.0, -5214.0, yaw_deg=20.0, seed=346)
    add_planter_safe(scene, 2, 5585.0, -5218.0, yaw_deg=45.0, seed=347)
    add_stvo_safe(scene, 2, 5585.0, -5223.0, yaw_deg=118.0, code="Z274-30")
    add_stvo_safe(scene, 2, 5640.0, -5190.0, yaw_deg=118.0, code="Z205")

    # StVO signs
    for sx, sz, cd in [(5532.0, -5146.0, "H"), (5542.0, -5156.0, "Z205"), (5568.0, -5244.0, "Z205"), (5632.0, -5212.0, "H")]:
        add_stvo_safe(scene, 2, sx, sz, yaw_deg=115.0, code=cd)

    # Cycle 7: Auestadion Hub A/B & Vorplatz micro-street-life upgrades
    # 1. Tactile crossing landing pads at verified clear crosswalk landings & platform approaches
    for (tcx, tcz) in [(5547.0, -5130.0), (5572.8, -5244.5), (5638.0, -5201.5), (5644.0, -5199.0), (5576.0, -5178.0), (5544.0, -5242.0)]:
        add_tactile_landing_pad(scene, tcx, tcz, sx=1.80, sz=1.70, blk=2)
    # 2. Crisp NVV departure timetable boards around Hub A/B shelters & Vorplatz
    for (bx, bz, fx, fz) in [(5549.2, -5180.0, 0.42, 0.91), (5560.0, -5206.5, 0.42, 0.91),
                             (5545.0, -5160.0, 0.91, -0.42), (5649.0, -5230.5, -0.42, -0.91)]:
        add_nvv_departure_board(scene, bx, bz, fx, fz, blk=2)
    # 3. Galvanized post-and-rail glass windbreak/railing accents off Hub A/B & Vorplatz shelters (verified clear runs)
    for (rp0, rp1) in [((5548.6, -5175.8), (5546.2, -5180.8)), ((5562.8, -5211.8), (5560.8, -5216.4)),
                       ((5657.6, -5239.6), (5655.6, -5243.2)), ((5556.5, -5193.0), (5554.5, -5197.6)),
                       ((5657.0, -5220.5), (5659.0, -5225.2))]:
        add_hub_glass_railing(scene, rp0, rp1, blk=2)
    # 4. Extra grounded benches, planters & StVO signs along Hub A/B & Vorplatz platforms
    for bx, bz, byaw in [(5553.0, -5196.0, 115.0), (5554.0, -5190.0, 115.0)]:
        add_light_bench(scene, 2, bx, bz, yaw_deg=byaw, length=1.6)
    for (px_l, pz_l, sd) in [(5555.5, -5206.0, 381), (5652.5, -5232.5, 382), (5660.0, -5218.0, 383)]:
        add_light_planter(scene, 2, px_l, pz_l, yaw_deg=15.0 * (sd % 5), seed=sd)
    for (sx_l, sz_l, cd_l) in [(5649.5, -5228.0, "H"), (5563.0, -5230.0, "Z205")]:
        add_stvo_safe(scene, 2, sx_l, sz_l, yaw_deg=115.0, code=cd_l)
    # Cycle 8: Vorplatz C/D tactile connector pads, 6 anthracite curb bollards & crisp DFI LED platform indicator
    for (tcx2, tcz2, sx2, sz2) in [(5643.8, -5204.5, 1.15, 3.20), (5643.8, -5208.4, 1.15, 2.40)]:
        add_tactile_landing_pad(scene, tcx2, tcz2, sx=sx2, sz=sz2, blk=2)
    for (bx_c, bz_c) in [(5641.5, -5203.0), (5647.5, -5204.0), (5654.5, -5212.5),
                         (5658.5, -5235.8), (5660.5, -5254.0), (5645.5, -5214.0)]:
        add_urban_bollard_light(scene, bx_c, bz_c, blk=2)
    add_vorplatz_led_indicator(scene, 5646.2, -5210.2, nx=-0.36, nz=-0.93, blk=2)

    # Overhead tram catenary & masts along corridor + termination portal over hub & Vorplatz
    add_catenary_line(scene, [(5542.0, -5138.0), (5562.0, -5202.0), (5578.0, -5246.0)], height_m=6.2, mast_step=28.0)
    add_catenary_line(scene, [(5632.0, -5208.0), (5648.0, -5264.0)], height_m=6.2, mast_step=26.0)
    add_catenary_portal(scene, (5540.0, -5146.0), (5558.0, -5144.0), height_m=7.4, blk=2)
    add_catenary_portal(scene, (5622.0, -5204.0), (5642.0, -5198.0), height_m=7.2, blk=2)

    # Continuous granite curb + sidewalk + streetlamp row along Frankfurter Strasse (clean offset edge)
    add_street_corridor(scene, [(5571.8, -5199.3), (5601.1, -5294.7)], side=1, width=2.2, with_lamps=True, spacing=26.0)
    # Vorplatz spur sidewalk & lamps
    add_street_corridor(scene, [(5557.1, -5224.3), (5543.9, -5187.1)], side=-1, width=2.1, with_lamps=True, spacing=24.0)

    # Trees, hedges & parking borders around Eissporthalle & Tram Hub
    tree_pts = [
        (5582.0, -5018.0), (5610.0, -5014.0), (5640.0, -5016.0), (5572.0, -5038.0),
        (5586.0, -5130.0), (5608.0, -5138.0), (5634.0, -5142.0), (5656.0, -5134.0),
        (5658.0, -5096.0), (5656.0, -5058.0), (5650.0, -5026.0), (5578.0, -5086.0),
        (5558.0, -5112.0), (5552.0, -5102.0), (5604.0, -5122.0),
        # Cycle 4: Auepark north-edge transition trees
        (5574.0, -5030.0), (5596.0, -5036.0),
    ]
    for i, (tx, tz) in enumerate(tree_pts):
        add_tree_safe(scene, 2, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=0.86 + 0.05 * (i % 3), yaw_deg=(i * 53) % 360)
    # Replace bulky full-density south hedge with lightweight MASK hedge (frees ~110 KB for plaza detail while keeping coverage)
    add_light_hedge(scene, 2, [(5584.0, -5136.0), (5616.0, -5144.0)], height=1.08, width=0.75, seed=344)

    # Cycle 4: Eissporthalle SW entrance plaza seating, lighting, paving aprons, bike racks, planters & signs
    cx_e, cz_e, yaw_e = 5627.0, -5076.0, math.radians(-24.0)
    cu_e, su_e = math.cos(yaw_e), math.sin(yaw_e)
    vu_e, vv_e = -su_e, cu_e

    def PE(u, v):
        return (cx_e + u * cu_e + v * vu_e, cz_e + u * su_e + v * vv_e)

    # Terrain-conforming concrete-paver entry aprons west and east of the foyer protrusion
    terrain_quad_oriented(scene, cx_e, cz_e, -24.0, -20.8, 4.6, -40.2, -35.9, 0.035, "StadiumConcreteDE", nu=5, nv=2, skirt_depth=0.35)
    terrain_quad_oriented(scene, cx_e, cz_e, -24.0, 12.8, 20.8, -38.5, -35.9, 0.035, "StadiumConcreteDE", nu=3, nv=2, skirt_depth=0.35)

    # 4 lightweight timber benches along the SW plaza edge + 1 on the west plaza flank
    for (bu, bv, byaw) in [(-16.0, -38.8, -114.0), (-10.0, -38.8, -114.0), (-4.0, -38.8, -114.0),
                           (15.2, -38.4, -114.0), (19.5, -38.0, -114.0)]:
        bx, bz = PE(bu, bv)
        add_light_bench(scene, 2, bx, bz, yaw_deg=byaw, length=1.75)

    # 2 hex concrete planters flanking the foyer approach
    for (pu, pv, sd) in [(-19.8, -37.3, 364), (17.2, -37.8, 365)]:
        px, pz = PE(pu, pv)
        add_planter_safe(scene, 2, px, pz, yaw_deg=20.0 * (sd % 5), seed=sd)

    # 4 plaza pedestrian lamp posts along SW plaza edge (min sep > 10m -> 0 double lamp)
    lamp_pts = []
    for (lu, lv) in [(-20.0, -40.6), (-8.0, -40.6), (15.0, -39.2), (23.2, -37.6)]:
        lx, lz = PE(lu, lv)
        lamp_pts.append((lx, lz))
    if len(lamp_pts) >= 2:
        scene.add_lamp_row(lamp_pts, spacing=100.0, style="de_galv_led", min_dedup_m=8.0, height=5.4)

    # 2 StVO signs + 2 U-shaped steel bike racks on plaza apron
    add_stvo_safe(scene, 2, *PE(-11.5, -40.9), yaw_deg=156.0, code="Z205")
    add_stvo_safe(scene, 2, *PE(19.2, -38.8), yaw_deg=156.0, code="Z274-30")
    for rx, rz in [PE(13.6, -39.0), PE(14.2, -38.5)]:
        gx, gz = safe_spot(scene, rx, rz, 2, pad=0.7, max_r=5.0, margin=1.2)
        gy_b = scene.ground_y(gx, gz)
        for dx_b in (-0.42, 0.42):
            add_cyl_world(scene, gx + dx_b, gz, gy_b - 0.25, gy_b + 0.80, 0.032, "GalvSteelDE", segs=6)
        add_beam_world(scene, (gx - 0.42, gy_b + 0.80, gz), (gx + 0.42, gy_b + 0.80, gz), 0.032, "GalvSteelDE", segs=6)
    # 3 trees framing the plaza edges (clear of all buildings/foyer/kiosk, >= 6.6m from existing trees)
    for i_t, (tu, tv, sp, sc) in enumerate([(-17.0, -45.0, "linden", 0.92), (13.5, -32.5, "oak", 0.95), (18.0, -33.5, "birch", 0.88)]):
        tx, tz = PE(tu, tv)
        add_tree_safe(scene, 2, tx, tz, species=sp, scale=sc, yaw_deg=(i_t * 67 + 20) % 360)
    # Auepark transition hedges along Block 2 north edge (verified clear run, lightweight MASK privet)
    add_light_hedge(scene, 2, [(5600.0, -5026.0), (5628.0, -5025.6)], height=1.05, width=0.72, seed=360)
    add_light_hedge(scene, 2, [(5630.0, -5025.5), (5656.0, -5025.0)], height=1.05, width=0.72, seed=361)
    # Cycle 7: Extra planted bowl planters around Eissporthalle SW plaza (avoiding HubB sh2 de-dup)
    for (px_l, pz_l, sd) in [(5624.5, -5202.5, 385)]:
        add_light_planter(scene, 2, px_l, pz_l, yaw_deg=15.0 * (sd % 5), seed=sd)

    # Remaining Block 2 buildings (exclude Eissporthalle complex: 64, 73, 79, 176; deduplicate identical LoD2 footprints)
    skip_names = {"(1:Eissporthalle)", "Probonio Arena"}
    skip_ctrs = [(5661.0, -5078.7), (5660.6, -5098.8)]
    build_remaining_buildings(scene, gt, 2, skip_names=skip_names, skip_ctrs=skip_ctrs, dedup_polys=True)
    replace_flat_roof_decks(scene)

    sync_scene_anchor_y(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_EIS_HUB}.glb")
    ok_b, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_EIS_HUB}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')}")
    return {"scene": scene, "id": GLB_EIS_HUB, "name": "KS-034 Eissporthalle & Auestadion Tram Hub", "glb": glb_path, "report": rep, "extra_masks": extra_masks_for(2)}


# ==============================================================================
# BLOCK 3 -- AUEPARK NORTH (Grosssporthalle, task-Halle, Sportwissenschaft)
# ==============================================================================

def add_portal_frame_sports_hall(scene, cx, cz, yaw_deg, length, width, wall_h, roof_h, sign_mat=None):
    """Bespoke Auepark Grosssporthalle: concrete & metal portal-frame hall with sawtooth/skylight roof & glazed lobby."""
    gys = [scene.ground_y(cx + du, cz + dv) for du in (-length * 0.4, 0, length * 0.4) for dv in (-width * 0.4, 0, width * 0.4)]
    g_min, g_max = min(gys), max(gys)
    base_y = g_min - 1.5
    eave_y = g_max + wall_h
    ridge_y = eave_y + roof_h
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    def P2(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    hw, hl = width * 0.5, length * 0.5
    n_len = 10
    # Side walls (v = +-hw)
    for sv in (-1, 1):
        for i in range(n_len):
            u0 = -hl + length * i / n_len
            u1 = -hl + length * (i + 1) / n_len
            add_quad_world(scene, P(u0, sv * hw, base_y), P(u1, sv * hw, base_y), P(u1, sv * hw, eave_y), P(u0, sv * hw, eave_y),
                           "StadiumConcreteDE", uv_scale=4.0, expected_n=(vu * sv, 0, vv * sv))
            # Upper metal band
            add_quad_world(scene, P(u0, sv * hw, eave_y - 1.3), P(u1, sv * hw, eave_y - 1.3), P(u1, sv * hw, eave_y), P(u0, sv * hw, eave_y),
                           "ArenaRoofGreyDE", uv_scale=3.0, expected_n=(vu * sv, 0, vv * sv))
            # Clerestory window strips
            add_quad_world(scene, P(u0 + 1.0, sv * (hw + 0.04), g_max + 4.4), P(u1 - 1.0, sv * (hw + 0.04), g_max + 4.4),
                           P(u1 - 1.0, sv * (hw + 0.04), eave_y - 1.6), P(u0 + 1.0, sv * (hw + 0.04), eave_y - 1.6),
                           "ArenaGlassDE", uv_scale=3.0, expected_n=(vu * sv, 0, vv * sv))
    # Gable end walls (u = +-hl) + triangular gables
    for su_s in (-1, 1):
        add_quad_world(scene, P(su_s * hl, -hw, base_y), P(su_s * hl, hw, base_y), P(su_s * hl, hw, eave_y), P(su_s * hl, -hw, eave_y),
                       "StadiumConcreteDE", uv_scale=4.0, expected_n=(cu * su_s, 0, su * su_s))
        # Gable triangles
        add_quad_world(scene, P(su_s * hl, -hw, eave_y), P(su_s * hl, 0.0, ridge_y), P(su_s * hl, hw, eave_y), P(su_s * hl, hw, eave_y),
                       "ArenaRoofGreyDE", uv_scale=3.0, expected_n=(cu * su_s, 0, su * su_s))
    # Pitched / segmented curved roof slopes
    n_v = 8
    for i in range(n_len):
        u0 = -hl + length * i / n_len
        u1 = -hl + length * (i + 1) / n_len
        for k in range(n_v):
            v0 = -hw + width * k / n_v
            v1 = -hw + width * (k + 1) / n_v
            # Gentle convex arch roof
            y0 = eave_y + roof_h * (1.0 - (v0 / hw) ** 2) ** 0.75
            y1 = eave_y + roof_h * (1.0 - (v1 / hw) ** 2) ** 0.75
            mat = "ArenaRoofGreyDE" if k % 2 == 0 else "roof_metal_de"
            add_quad_world(scene, P(u0, v0, y0), P(u1, v0, y0), P(u1, v1, y1), P(u0, v1, y1),
                           mat, uv_scale=4.0, smooth=True, expected_n=(0, 1, 0))
    # Entrance lobby on south-west side
    add_oriented_box(scene, cx + 0.0 * cu - (hw + 2.6) * vu, cz + 0.0 * su - (hw + 2.6) * vv,
                     yaw_deg, -12.0, 12.0, base_y, g_max + 4.2, -2.8, 2.8, "ArenaGlassDE", uv_scale=2.5)
    add_oriented_box(scene, cx + 0.0 * cu - (hw + 3.2) * vu, cz + 0.0 * su - (hw + 3.2) * vv,
                     yaw_deg, -13.5, 13.5, g_max + 4.1, g_max + 4.5, -4.5, 3.2, "ArenaBlueMetalDE", uv_scale=2.5)
    if sign_mat:
        sx, sz = cx - (hw + 4.9) * vu, cz - (hw + 4.9) * vv
        add_fascia_sign(scene, sx, g_max + 5.8, sz, -vu, -vv, width=15.0, height=2.2, sign_mat=sign_mat, depth=0.26)
    # Rooftop vents
    for du in (-16.0, 0.0, 16.0):
        hx, hz = cx + du * cu, cz + du * su
        add_oriented_box(scene, hx, hz, yaw_deg, -2.4, 2.4, ridge_y - 0.4, ridge_y + 0.85, -2.0, 2.0, "StadiumSteelDE", uv_scale=2.0)


def add_park_footpath(scene, pts_xz, width=2.0, mat="ParkPathSlabDE", blk=3, skirt_depth=0.45):
    """Terrain-conforming pedestrian park footpath (flush paver strip + buried side skirts), guarded off GM_ASPHALT."""
    fsb = scene.fsb
    hw = float(width) * 0.5
    y_off = 0.045
    mat = rmat(mat)
    for i in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[i][0]), float(pts_xz[i][1])
        bx, bz = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        seg_L = math.hypot(bx - ax, bz - az)
        if seg_L < 0.5:
            continue
        n = max(2, int(round(seg_L / 2.6)))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            xa, za = ax + (bx - ax) * t0, az + (bz - az) * t0
            xb, zb = ax + (bx - ax) * t1, az + (bz - az) * t1
            dx, dz = xb - xa, zb - za
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            ux, uz = dx / L, dz / L
            lx, lz = -uz, ux
            # Verify both edges & center stay clear of asphalt and inside block
            chk = [
                (xa, za), (xb, zb),
                (xa + lx * hw, za + lz * hw), (xa - lx * hw, za - lz * hw),
                (xb + lx * hw, zb + lz * hw), (xb - lx * hw, zb - lz * hw),
            ]
            if any(blk_of(qx, qz) != blk or fsb.has_asphalt_pad(qx, qz, pad=0.25) for qx, qz in chk):
                continue
            ya = scene.ground_y(xa, za)
            yb = scene.ground_y(xb, zb)
            yt_a, yt_b = ya + y_off, yb + y_off
            yb_a, yb_b = ya - skirt_depth, yb - skirt_depth
            # Left & right top edges
            aL = (xa + lx * hw, yt_a, za + lz * hw)
            aR = (xa - lx * hw, yt_a, za - lz * hw)
            bL = (xb + lx * hw, yt_b, zb + lz * hw)
            bR = (xb - lx * hw, yt_b, zb - lz * hw)
            add_quad_world(scene, aL, aR, bR, bL, mat, uv_scale=2.0, expected_n=(0, 1, 0))
            # Buried side skirts so path never floats over slopes
            add_quad_world(scene, (aL[0], yb_a, aL[2]), (bL[0], yb_b, bL[2]), bL, aL,
                           "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=(lx, 0, lz))
            add_quad_world(scene, (aR[0], yb_a, aR[2]), aR, bR, (bR[0], yb_b, bR[2]),
                           "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=(-lx, 0, -lz))


def build_block_3(gt):
    scene = MapScene(name=GLB_AUEPARK, tiles=TILES, anchor_xz=(5770.0, -4935.0), radius=490.0)
    register_custom_materials(scene)

    # 1. Auepark Grosssporthalle bespoke hero (idx 168, ctr=(5786, -4955), area=7420, h=10.0)
    gys = [scene.ground_y(5786.0, -4955.0), scene.ground_y(5750.0, -4955.0), scene.ground_y(5822.0, -4955.0)]
    g_y = max(gys)
    add_portal_frame_sports_hall(scene, 5786.0, -4955.0, yaw_deg=14.0, length=66.0, width=54.0,
                                 wall_h=6.6, roof_h=3.6, sign_mat="SignAueparkDE")

    # 2. Park trees, hedges, benches & StVO signs around Auepark
    rng = random.Random(3403)
    # Dense tree cluster along north & east edges + between halls
    for i in range(38):
        tx = rng.uniform(5555.0, 5985.0)
        tz = rng.uniform(-5012.0, -4856.0)
        if 5748.0 <= tx <= 5824.0 and -5008.0 <= tz <= -4900.0:
            continue  # clear grosssporthalle footprint
        if 5814.0 <= tx <= 5880.0 and -5020.0 <= tz <= -4952.0:
            continue  # task-halle footprint
        if tx > 5860.0 and tz < -5020.0:
            continue  # belongs to Blocks 1/2
        add_tree_safe(scene, 3, tx, tz, species=("oak", "linden", "birch")[i % 3], scale=rng.uniform(0.85, 1.18), yaw_deg=rng.uniform(0, 360))
    # Eastern Auepark strip (x in 5862..5995, z in -5295..-5025)
    for i in range(16):
        tx = rng.uniform(5866.0, 5992.0)
        tz = rng.uniform(-5292.0, -5026.0)
        add_tree_safe(scene, 3, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.85, 1.15), yaw_deg=rng.uniform(0, 360))

    # Hedges lining Auepark pathways & parking borders (Cycle 6: lightweight ALPHA_MASK privet/hornbeam)
    add_understory_hedge(scene, 3, [(5714.0, -5012.0), (5752.0, -5012.0)], height=1.08, width=0.70, seed=346, step_m=1.35)
    add_understory_hedge(scene, 3, [(5886.0, -5258.0), (5890.0, -5170.0)], height=1.04, width=0.70, seed=348, step_m=1.45)

    # Cycle 4/6: Auepark transition & east promenade understory hedges
    add_understory_hedge(scene, 3, [(5604.0, -5014.0), (5622.0, -5013.5)], height=1.05, width=0.68, seed=356, step_m=1.50)
    add_understory_hedge(scene, 3, [(5626.0, -5015.0), (5664.0, -5012.2)], height=1.05, width=0.68, seed=357, step_m=1.50)
    add_understory_hedge(scene, 3, [(5868.0, -5124.0), (5882.0, -5121.6)], height=1.05, width=0.68, seed=358, step_m=1.50)
    add_understory_hedge(scene, 3, [(5888.0, -5048.0), (5890.0, -5034.0)], height=1.05, width=0.68, seed=359, step_m=1.50)
    # Cycle 6: New east Auepark promenade & east belt privet/hornbeam understory hedges beneath native trees
    add_understory_hedge(scene, 3, [(5880.5, -5218.0), (5880.5, -5178.0)], height=1.04, width=0.68, seed=374, step_m=1.55)
    add_understory_hedge(scene, 3, [(5880.5, -5176.0), (5880.5, -5136.0)], height=1.04, width=0.68, seed=375, step_m=1.55)
    add_understory_hedge(scene, 3, [(5907.0, -5142.0), (5907.0, -5102.0)], height=1.02, width=0.68, seed=376, step_m=1.55)
    add_understory_hedge(scene, 3, [(5907.0, -5100.0), (5907.0, -5060.0)], height=1.02, width=0.68, seed=377, step_m=1.55)
    add_understory_hedge(scene, 3, [(5925.5, -5224.0), (5925.5, -5184.0)], height=1.06, width=0.68, seed=378, step_m=1.55)
    add_understory_hedge(scene, 3, [(5925.5, -5182.0), (5925.5, -5142.0)], height=1.06, width=0.68, seed=379, step_m=1.55)
    add_understory_hedge(scene, 3, [(5912.0, -5006.0), (5952.0, -5006.0)], height=1.02, width=0.68, seed=380, step_m=1.55)
    auepark_new_trees = [
        (5640.0, -5015.0), (5652.0, -5004.0), (5668.0, -5006.0), (5838.0, -5014.0), (5875.0, -5006.0),
        (5896.0, -5128.0), (5900.0, -5110.0), (5902.0, -5094.0), (5902.0, -5076.0), (5904.0, -5058.0),
        (5906.0, -5040.0), (5908.0, -5022.0), (5914.0, -5004.0), (5928.0, -4988.0), (5942.0, -4972.0),
        (5902.0, -5284.0), (5906.0, -5264.0),
    ]
    for i_t, (tx, tz) in enumerate(auepark_new_trees):
        add_tree_safe(scene, 3, tx, tz, species=("linden", "oak", "birch")[i_t % 3], scale=0.88 + 0.04 * (i_t % 3), yaw_deg=(i_t * 59 + 15) % 360)

    # Cycle 5: 33 new native Auepark / Karlsaue transition trees (47 -> 80 trees in Block 3, min sep >= 6.9m)
    auepark_c5_trees = [
        (5970.0, -5175.0), (5950.0, -5107.0), (5950.0, -5055.0), (5886.0, -5259.0), (5938.0, -5287.0),
        (5962.0, -5239.0), (5990.0, -5179.0), (5954.0, -5099.0), (5910.0, -5087.0), (5966.0, -5231.0),
        (5986.0, -4899.0), (5930.0, -4879.0), (5890.0, -4911.0), (5854.0, -4895.0), (5886.0, -4963.0),
        (5926.0, -4947.0), (5830.0, -5019.0), (5866.0, -4859.0), (5854.0, -4871.0), (5686.0, -4899.0),
        (5654.0, -4875.0), (5750.0, -4939.0), (5698.0, -4875.0), (5670.0, -4931.0), (5722.0, -4895.0),
        (5638.0, -4875.0), (5562.0, -4983.0), (5650.0, -5011.0), (5646.0, -4875.0), (5570.0, -4903.0),
        (5614.0, -4923.0), (5562.0, -4943.0), (5562.0, -4975.0),
    ]
    for i_t, (tx, tz) in enumerate(auepark_c5_trees):
        add_tree_safe(scene, 3, tx, tz, species=("oak", "linden", "birch")[i_t % 3],
                      scale=0.86 + 0.05 * (i_t % 4), yaw_deg=(i_t * 61 + 11) % 360)

    # Benches and StVO signs along paths
    for bx, bz, yaw in [(5736.0, -5006.0, 180.0), (5888.0, -5012.0, 180.0)]:
        add_bench_safe(scene, 3, bx, bz, yaw_deg=yaw)
    for sx, sz, cd in [(5730.0, -5004.0, "Z274-30"), (5896.0, -5022.0, "Z274-30"), (5602.0, -4930.0, "Z205")]:
        add_stvo_safe(scene, 3, sx, sz, yaw_deg=0.0, code=cd)

    # Cycle 3: Terrain-conforming Auepark pedestrian footpaths (east promenade + task-Halle loop + NE spur)
    add_park_footpath(scene, [(5894.0, -5245.0), (5894.0, -5200.0), (5894.0, -5150.0), (5894.0, -5100.0),
                              (5895.0, -5055.0), (5898.0, -5015.0), (5900.0, -4975.0), (5885.0, -4955.0)],
                      width=2.1, blk=3)
    add_park_footpath(scene, [(5872.0, -4998.0), (5880.0, -4980.0), (5895.0, -4970.0), (5910.0, -4965.0)],
                      width=2.0, blk=3)
    add_park_footpath(scene, [(5902.0, -5010.0), (5916.0, -4992.0), (5926.0, -4970.0), (5932.0, -4948.0)],
                      width=2.0, blk=3)
    # Benches, planters, bollards & park signs along Auepark footpaths
    for bx, bz, yaw in [(5899.0, -5175.0, 90.0), (5899.0, -5078.0, 90.0), (5912.0, -4962.0, 180.0)]:
        add_bench_safe(scene, 3, bx, bz, yaw_deg=yaw)
    for sx, sz, cd in [(5897.0, -5232.0, "Z274-30"), (5901.0, -5005.0, "Z274-30"), (5920.0, -4942.0, "Z205")]:
        add_stvo_safe(scene, 3, sx, sz, yaw_deg=0.0, code=cd)
    for bx, bz in [(5900.0, -5180.0), (5900.0, -5080.0), (5905.0, -4968.0)]:
        add_bollard_safe(scene, 3, bx, bz, style="drop_post")

    # Cycle 7: Auepark east promenade park furniture (block 3 has ~1.0 MiB headroom)
    # 1. German park steel trash bins along east promenade & south spur (7 bins)
    for (tx_bin, tz_bin) in [(5891.2, -5214.8), (5891.2, -5173.2), (5891.2, -5112.0), (5891.2, -5062.0),
                             (5892.0, -5024.0), (5896.2, -4974.5), (5872.5, -4991.5)]:
        add_park_trash_bin(scene, tx_bin, tz_bin, blk=3, yaw_deg=20.0)
    # 2. U-shaped galvanized bicycle rack clusters (10 hoops across 3 promenade/spur rows)
    add_u_bike_rack_cluster(scene, 5901.8, -5139.5, yaw_deg=0.0, n_hoops=4, spacing=0.88, blk=3)
    add_u_bike_rack_cluster(scene, 5909.4, -4963.5, yaw_deg=0.0, n_hoops=3, spacing=0.88, blk=3)
    add_u_bike_rack_cluster(scene, 5902.0, -5068.0, yaw_deg=0.0, n_hoops=3, spacing=0.88, blk=3)
    # 3. Crisp timber Auepark walking-trail signpost clusters (3 junctions) + 2 park map lecterns
    add_auepark_signpost(scene, 5903.5, -5148.0, yaw_deg=22.0)
    add_auepark_signpost(scene, 5900.5, -5073.0, yaw_deg=15.0)
    add_auepark_signpost(scene, 5897.2, -5003.5, yaw_deg=30.0)
    add_auepark_signpost(scene, 5899.5, -4966.0, yaw_deg=18.0)
    add_auepark_map_lectern(scene, 5905.2, -5150.5, nx=-0.25, nz=0.97, blk=3)
    add_auepark_map_lectern(scene, 5872.5, -4996.5, nx=0.45, nz=0.89, blk=3)
    # 4. 2 extra lightweight promenade benches beneath native trees
    add_light_bench(scene, 3, 5899.0, -5126.0, yaw_deg=90.0, length=1.8)
    add_light_bench(scene, 3, 5899.0, -5024.0, yaw_deg=90.0, length=1.8)
    # Cycle 8: 2 parked commuter bicycles + 1 kick-scooter locked at Auepark bike racks + compact e-bike rental dock
    add_bike_or_scooter(scene, 5900.92, -5139.5, yaw_deg=90.0, kind="bike", frame_mat="BikeFrameBlueDE")
    add_bike_or_scooter(scene, 5902.68, -5139.5, yaw_deg=88.0, kind="scooter", frame_mat="EbikeDockTealDE")
    add_bike_or_scooter(scene, 5901.56, -5068.0, yaw_deg=90.0, kind="bike", frame_mat="BikeFrameRedDE")
    add_ebike_rental_dock(scene, 5901.8, -5102.0, yaw_deg=0.0, blk=3)

    # All Block 3 buildings (exclude Auepark Grosssporthalle idx 168 since bespoke), with concave recovery & shop signs
    gs_id = gt["buildings"][168]["id"]
    build_remaining_buildings(scene, gt, 3, exclude_ids={gs_id})
    replace_flat_roof_decks(scene)

    sync_scene_anchor_y(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_AUEPARK}.glb")
    ok_b, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_AUEPARK}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')}")
    return {"scene": scene, "id": GLB_AUEPARK, "name": "KS-034 Auepark Sports Halls & Institute", "glb": glb_path, "report": rep, "extra_masks": extra_masks_for(3)}


# ==============================================================================
# BLOCK 4 -- SUEDSTADT WEST & GOVERNMENT HIGH-RISES
# ==============================================================================

def add_siemes_schuhcenter(scene, blk=4):
    """Bespoke L-shaped Siemes Schuhcenter (Building_DEHE06180000tp0m, Frankfurter Str 128a) retail complex.
    Built as 3 strict-asphalt-free disjoint wings inside the actual concave OSM/LoD2 footprint:
      - SE_FRONTAGE_BAR (56.3m x 4.9m, ~278 m2) along Frankfurter Strasse
      - CEN_SALES_HALL  (27.4m x 10.2m, ~279 m2) central main sales floor
      - NE_RETURN_WING  (8.4m x 15.8m, ~132 m2) NE return leg completing the L-profile
    Includes continuous retail display glazing, blue/red fascia bands, upper clerestory windows,
    bold SIEMES SCHUHCENTER signage, flat roof parapets with HVAC boxes & skylight strips, and collision boxes.
    """
    wings = [
        ("se_front", [(5466.5, -5239.7), (5520.2, -5222.7), (5518.7, -5218.0), (5465.0, -5235.0)], 2, 4.55),
        ("cen_hall", [(5489.4, -5221.0), (5515.5, -5212.7), (5512.4, -5203.0), (5486.3, -5211.3)], 2, 4.55),
        ("ne_ret", [(5525.2, -5219.8), (5533.2, -5217.4), (5529.0, -5202.2), (5521.0, -5204.6)], 2, 4.55),
    ]
    sign_used = False
    for wi, (wname, corners, floors, floor_h) in enumerate(wings):
        bld_obj = scene.add_building(
            corners, floors=floors, floor_h=floor_h, roof="flat",
            roof_mat="concrete_conc", wall_mat="plaster_cream_de", plinth_h=0.52,
            mask=False, collider=False, name=f"siemes_{wname}",
        )
        y_top = bld_obj.eave_y
        y_pl = bld_obj.plinth_top_y
        # Collision box (verified 0 asphalt hits for 3x3 interior grid)
        c0, c1, c2, c3 = corners
        dx_e, dz_e = c1[0] - c0[0], c1[1] - c0[1]
        wx_e, wz_e = c3[0] - c0[0], c3[1] - c0[1]
        L_c = math.hypot(dx_e, dz_e)
        W_c = math.hypot(wx_e, wz_e)
        yaw_c = math.degrees(math.atan2(dz_e, dx_e))
        cx_c = sum(p[0] for p in corners) / 4.0
        cz_c = sum(p[1] for p in corners) / 4.0
        scene.register_collision_box(
            f"siemes_{wname}", "building", cx_c, cz_c, L_c, W_c, yaw_c,
            max(0.0, bld_obj.ground_y_min), (y_top - bld_obj.ground_y_min) + 0.45,
        )
        # Facade articulation on all 4 sides: retail display glazing, blue/red fascia, upper clerestory
        edge_list = []
        for ei in range(int(bld_obj.n_edges)):
            fr = bld_obj.faces[str(ei)]
            L = float(fr["L"])
            edge_list.append((L, ei, fr))
            if L < 3.0:
                continue
            # Ground-floor showcase glazing
            u_s0, u_s1 = 0.40, L - 0.40
            y_gl0 = y_pl + 0.16
            y_gl1 = y_pl + 3.25
            _emit_quad(scene, fr, u_s0, u_s1, y_gl0, y_gl1, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.04, 0.46, 0.96))
            n_mull = max(2, int(round((u_s1 - u_s0) / 2.6)))
            for mi in range(1, n_mull):
                um = u_s0 + (u_s1 - u_s0) * mi / n_mull
                _emit_quad(scene, fr, um - 0.07, um + 0.07, y_gl0, y_gl1, 0.050, "DarkMetalFrameDE")
            # Base kickplate plinth band under display windows
            _emit_quad(scene, fr, u_s0, u_s1, y_pl, y_pl + 0.18, 0.055, "DarkMetalFrameDE")
            # Siemes brand fascia band above shopfront (corporate blue/red)
            y_f0 = y_gl1 + 0.22
            y_f1 = y_f0 + 0.86
            _emit_quad(scene, fr, 0.30, L - 0.30, y_f0, y_f1, 0.075, "ArenaBlueMetalDE")
            _emit_quad(scene, fr, 0.30, L - 0.30, y_f1, y_f1 + 0.15, 0.085, "ArenaRedDE")
            # Upper clerestory ribbon windows
            y_c0 = y_f1 + 0.15 + 0.55
            y_c1 = min(y_top - 0.55, y_c0 + 2.55)
            if y_c1 - y_c0 > 0.8:
                _emit_quad(scene, fr, u_s0, u_s1, y_c0, y_c1, 0.032, "THA7WindowAtlasDE", uv_rect=(0.05, 0.04, 0.46, 0.96))
                for mi in range(1, n_mull):
                    um = u_s0 + (u_s1 - u_s0) * mi / n_mull
                    _emit_quad(scene, fr, um - 0.055, um + 0.055, y_c0, y_c1, 0.045, "DarkMetalFrameDE")
                _emit_quad(scene, fr, u_s0 - 0.05, u_s1 + 0.05, y_c0 - 0.10, y_c0 - 0.02, 0.075, "StadiumConcreteDE")
            # Roof parapet cap trim
            _emit_quad(scene, fr, 0.0, L, y_top - 0.28, y_top + 0.20, 0.09, "StadiumConcreteDE")
        # Rooftop HVAC units & skylight strip on flat roof
        if wi in (0, 1):
            rx = cx_c + (0.0 if wi == 0 else -1.0) * 1.2
            _add_box_local_rot(scene, rx - 8.0 * (1 if wi == 0 else -1), y_top + 0.85, cz_c, 4.2, 1.15, 2.4, math.radians(17.6), "StadiumSteelDE", uv_scale=0.8)
            _add_box_local_rot(scene, rx, y_top + 0.20, cz_c, 7.5, 0.18, 1.7, math.radians(17.6), "ArenaGlassDE", uv_scale=0.8)
            if wi == 1:
                _add_box_local_rot(scene, cx_c + 6.0, y_top + 0.85, cz_c + 3.5, 3.6, 1.10, 2.2, math.radians(17.6), "StadiumSteelDE", uv_scale=0.8)
        # Mount bold SIEMES SCHUHCENTER fascia signs on the two long faces of the Frankfurter Strasse front bar
        if wi == 0:
            edge_list.sort(key=lambda t: t[0], reverse=True)
            for rank_i, (L_e, ei_e, fr_e) in enumerate(edge_list[:2]):
                sw = min(14.5, max(9.0, L_e * 0.28)) if rank_i == 0 else min(11.5, max(8.0, L_e * 0.22))
                sh = 1.55 if rank_i == 0 else 1.35
                uc = L_e * (0.44 if rank_i == 0 else 0.52)
                cx_s = fr_e["p0"][0] + fr_e["ux"] * uc + fr_e["nx"] * 0.42
                cz_s = fr_e["p0"][1] + fr_e["uz"] * uc + fr_e["nz"] * 0.42
                add_fascia_sign(scene, cx_s, y_pl + 4.05, cz_s, fr_e["nx"], fr_e["nz"],
                                width=sw, height=sh, sign_mat="SignSiemesDE", depth=0.26)
        elif wi == 2:
            # Secondary SIEMES sign on the NE return wing facing east/Frankfurter corridor
            edge_list.sort(key=lambda t: t[0], reverse=True)
            L_e, ei_e, fr_e = edge_list[0]
            cx_s = fr_e["p0"][0] + fr_e["ux"] * (L_e * 0.50) + fr_e["nx"] * 0.36
            cz_s = fr_e["p0"][1] + fr_e["uz"] * (L_e * 0.50) + fr_e["nz"] * 0.36
            add_fascia_sign(scene, cx_s, y_pl + 4.00, cz_s, fr_e["nx"], fr_e["nz"],
                            width=8.0, height=1.30, sign_mat="SignSiemesDE", depth=0.22)


def build_block_4(gt):
    scene = MapScene(name=GLB_WEST_GOV, tiles=TILES, anchor_xz=(5420.0, -5300.0), radius=490.0)
    register_custom_materials(scene)

    # Continuous street corridors (sidewalks + granite curbs + streetlamp rows) in Block 4
    add_street_corridor(scene, [(5302.4, -5389.5), (5365.1, -5329.6)], side=-1, width=2.2, with_lamps=True, spacing=26.0)
    add_street_corridor(scene, [(5384.8, -5332.7), (5305.1, -5407.9)], side=1, width=2.2, with_lamps=True, spacing=26.0)
    add_street_corridor(scene, [(5409.1, -5306.6), (5384.7, -5332.0)], side=1, width=2.1, with_lamps=True, spacing=24.0)

    # Crosswalks across Ludwig-Mond-Strasse (Blk 4)
    add_crosswalk_safe(scene, (5490.0, -5166.0), (5508.0, -5172.0), width=3.0, style="zebra")
    add_crosswalk_safe(scene, (5430.0, -5250.0), (5448.0, -5256.0), width=3.0, style="zebra")

    # Cycle 3: Crosswalk connector stub sidewalks + planters on Ludwig-Mond crossings
    add_street_corridor(scene, [(5509.3, -5168.2), (5513.5, -5169.0)], side=1, width=1.9, with_lamps=False)
    add_street_corridor(scene, [(5428.7, -5253.8), (5424.5, -5254.4)], side=1, width=1.9, with_lamps=False)
    add_street_corridor(scene, [(5449.3, -5252.2), (5454.0, -5251.6)], side=1, width=1.9, with_lamps=False)
    add_planter_safe(scene, 4, 5518.0, -5165.0, yaw_deg=30.0, seed=348)
    add_planter_safe(scene, 4, 5446.0, -5246.0, yaw_deg=10.0, seed=349)
    add_stvo_safe(scene, 4, 5516.0, -5171.0, yaw_deg=15.0, code="Z205")
    add_stvo_safe(scene, 4, 5442.0, -5256.0, yaw_deg=20.0, code="Z274-30")

    # Bespoke L-shaped Siemes Schuhcenter (Building_DEHE06180000tp0m)
    add_siemes_schuhcenter(scene, blk=4)

    # Cycle 4: Siemes Schuhcenter customer forecourt parking bays (3 marked bays + 3 sculpted parked cars, 0 wheel sink)
    # Located in the flat, strictly asphalt-free pocket east of the NE return wing along Frankfurter Strasse.
    bay_corners = [(5538.0, -5218.4), (5538.0, -5226.8), (5533.2, -5226.8), (5533.2, -5218.4)]
    try:
        scene.add_parking_bay(bay_corners, bays=3, angle_deg=90, surface="cobble_cool_de", with_cars=True, depth=4.8)
    except Exception as exc:
        print(f"  [warn] Siemes parking bay skipped: {exc}")
    # Customer parking totem sign ('P SIEMES KUNDENPARKPLATZ') + German Parkscheinautomat + StVO plate
    psx, psz = safe_spot(scene, 5528.8, -5228.2, 4, pad=1.0, max_r=4.0, margin=2.0)
    gy_ps = scene.ground_y(psx, psz)
    add_cyl_world(scene, psx, psz, gy_ps - 0.45, gy_ps + 2.85, 0.075, "GalvSteelDE", segs=8)
    add_fascia_sign(scene, psx, gy_ps + 2.25, psz, 1.0, 0.15, width=2.35, height=0.82,
                    sign_mat="SignSiemesParkDE", depth=0.14)
    # Parking ticket machine (Parkscheinautomat) beside bay curb
    pmx, pmz = safe_spot(scene, 5532.2, -5227.6, 4, pad=0.85, max_r=4.0, margin=2.0)
    try:
        furniture_de.add_parking_meter_de(scene, pos_xz=(pmx, pmz), yaw=18.0)
    except Exception as exc:
        print(f"  [warn] parking meter skipped: {exc}")
    add_stvo_safe(scene, 4, 5528.6, -5229.4, yaw_deg=18.0, code="Z205")

    # Tall institutional office high-rises get modern ribbon/curtain wall styling; concave blocks recovered via wings
    build_remaining_buildings(scene, gt, 4, exclude_ids={"Building_DEHE06180000tp0m"})
    replace_flat_roof_decks(scene)
    # Cycle 6: parallax-rich pale parapet coping, roof access hatches/ladders & extra skylights on tall towers
    add_institutional_rooftop_upgrades(scene, min_h=17.0, min_span=9.0)

    # Street trees, hedges, benches, bollards in Block 4
    rng = random.Random(3404)
    for i in range(20):
        tx = rng.uniform(5312.0, 5530.0)
        tz = rng.uniform(-5438.0, -5164.0)
        add_tree_safe(scene, 4, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.82, 1.08), yaw_deg=rng.uniform(0, 360))
    # Cycle 4: 3 forecourt shade trees framing Siemes customer parking lot
    for i_t, (tx, tz, sp, sc) in enumerate([(5521.0, -5228.5, "linden", 0.94), (5524.2, -5212.4, "oak", 0.90), (5529.2, -5231.8, "birch", 0.86)]):
        add_tree_safe(scene, 4, tx, tz, species=sp, scale=sc, yaw_deg=(i_t * 73 + 10) % 360)
    add_understory_hedge(scene, 4, [(5368.0, -5268.0), (5420.0, -5254.0)], height=1.08, width=0.70, seed=350, step_m=1.45)
    for bx, bz, yaw in [(5424.0, -5234.0, 45.0), (5472.0, -5144.0, 90.0)]:
        add_light_bench(scene, 4, bx, bz, yaw_deg=yaw)
    for sx, sz, cd in [(5440.0, -5218.0, "Z205"), (5358.0, -5226.0, "Z205"), (5444.0, -5290.0, "Z274-30")]:
        add_stvo_safe(scene, 4, sx, sz, yaw_deg=0.0, code=cd)

    # Cycle 7: Suedstadt West / Ludwig-Mond corridor curbside parallel bay, curb stub, benches & planter
    add_curbside_parallel_bay(scene, 5377.0, 5387.4, -5415.75, -5413.4, 4, cars=[
        (0, "wagon", (206, 210, 214)),
        (1, "sedan", (38, 74, 132)),
    ])
    add_street_corridor(scene, [(5376.2, -5417.55), (5392.0, -5417.55)], side=1, width=1.85, with_lamps=False)
    add_light_bench(scene, 4, 5383.5, -5419.0, yaw_deg=0.0)
    add_light_planter(scene, 4, 5379.0, -5419.4, yaw_deg=15.0, seed=388)

    sync_scene_anchor_y(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_WEST_GOV}.glb")
    ok_b, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_WEST_GOV}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')}")
    return {"scene": scene, "id": GLB_WEST_GOV, "name": "KS-034 Suedstadt West & Government District", "glb": glb_path, "report": rep, "extra_masks": extra_masks_for(4)}


# ==============================================================================
# BLOCK 5 -- DAMASCHKESTRASSE SOUTH & RESIDENTIAL BLOCKS
# ==============================================================================

def build_block_5(gt):
    scene = MapScene(name=GLB_DAMASCHKE, tiles=TILES, anchor_xz=(5580.0, -5150.0), radius=490.0)
    register_custom_materials(scene)

    # Park Schoenfeld tram stop platforms at (5400, -4857) / (5407, -4866)
    add_tram_platform(scene, 5, (5392.0, -4854.0), (5412.0, -4884.0), width_m=2.8, height_m=0.20)
    add_tram_platform(scene, 5, (5401.0, -4854.0), (5419.0, -4882.0), width_m=2.8, height_m=0.20)
    add_shelter_safe(scene, 5, 5406.0, -4868.0, yaw=60.0)
    add_nvv_pylon_safe(scene, 5, 5400.0, -4864.0, yaw_deg=60.0)
    add_crosswalk_safe(scene, (5396.0, -4858.0), (5406.0, -4856.0), width=2.8, style="zebra")

    # Continuous street corridors (granite curbs + paver sidewalks + streetlamp rows) across Block 5
    add_street_corridor(scene, [(5482.5, -5021.4), (5404.5, -4887.6)], side=1, width=2.2, with_lamps=True, spacing=26.0)
    add_street_corridor(scene, [(5466.5, -4948.3), (5511.1, -5029.0), (5527.6, -5072.2)], side=1, width=2.2, with_lamps=True, spacing=26.0)
    add_street_corridor(scene, [(5508.8, -5091.8), (5482.2, -5020.8)], side=1, width=2.1, with_lamps=True, spacing=24.0)
    add_street_corridor(scene, [(5616.1, -5393.3), (5596.1, -5334.0)], side=-1, width=2.2, with_lamps=True, spacing=26.0)
    add_street_corridor(scene, [(5581.5, -5339.4), (5569.7, -5308.9)], side=1, width=2.1, with_lamps=True, spacing=24.0)

    # Crosswalks across Frankfurter Strasse south & Ludwig-Mond
    add_crosswalk_safe(scene, (5578.0, -5306.0), (5596.0, -5311.0), width=3.0, style="zebra")
    add_crosswalk_safe(scene, (5584.0, -5326.0), (5602.0, -5331.0), width=3.0, style="zebra")
    add_crosswalk_safe(scene, (5444.0, -4944.0), (5458.0, -4940.0), width=3.0, style="zebra")

    # Cycle 3: Crosswalk connector stub sidewalks + StVO sign along Frankfurter Str south
    add_street_corridor(scene, [(5576.3, -5312.2), (5572.5, -5314.0)], side=1, width=1.9, with_lamps=False)
    add_street_corridor(scene, [(5582.9, -5329.9), (5578.5, -5332.2)], side=1, width=1.9, with_lamps=False)
    add_street_corridor(scene, [(5605.2, -5319.4), (5609.0, -5316.5)], side=-1, width=1.9, with_lamps=False)
    add_stvo_safe(scene, 5, 5624.0, -5322.0, yaw_deg=118.0, code="Z205")

    # Street trees, hedges, benches, bollards across Damaschke / Beethoven / Haydn / Ludwig-Mond blocks
    rng = random.Random(3405)
    for i in range(28):
        tx = rng.uniform(5312.0, 5848.0)
        tz = rng.uniform(-5440.0, -4856.0)
        if blk_of(tx, tz) != 5:
            continue
        add_tree_safe(scene, 5, tx, tz, species=("linden", "oak", "birch")[i % 3], scale=rng.uniform(0.82, 1.10), yaw_deg=rng.uniform(0, 360))

    add_understory_hedge(scene, 5, [(5606.0, -5310.0), (5644.0, -5320.0)], height=1.08, width=0.70, seed=352, step_m=1.45)
    add_light_bench(scene, 5, 5584.0, -5312.0, yaw_deg=20.0)
    for sx, sz, cd in [(5592.0, -5306.0, "Z274-30"), (5624.0, -5384.0, "Z205"), (5466.0, -5106.0, "Z205")]:
        add_stvo_safe(scene, 5, sx, sz, yaw_deg=0.0, code=cd)

    # Cycle 7: Damaschkestrasse / Park Schoenfeld / Haydn corridor street life
    # 1. Curbside parallel cobble parking bays with grounded sculpted compact cars (0 wheel sink, 0 road hits)
    add_curbside_parallel_bay(scene, 5745.0, 5755.4, -5379.8, -5377.45, 5, cars=[
        (0, "sedan", (88, 96, 104)),
        (1, "van", (214, 210, 198)),
    ])
    add_curbside_parallel_bay(scene, 5350.0, 5360.4, -4880.0, -4877.65, 5, cars=[
        (0, "wagon", (34, 38, 46)),
    ])
    # 2. Bus-bay / parking curb stubs beside bays (granite curb + paver sidewalk, 0 curb_wavy, 0 road hits)
    add_street_corridor(scene, [(5744.4, -5377.45), (5757.8, -5377.45)], side=1, width=1.85, with_lamps=False)
    add_street_corridor(scene, [(5349.2, -4881.80), (5362.6, -4881.80)], side=1, width=1.80, with_lamps=False)
    # 3. Extra benches & lightweight planter along Damaschke / Park Schoenfeld corridor
    for bx, bz, byaw in [(5748.0, -5383.2, 0.0), (5486.0, -4876.0, 0.0)]:
        add_light_bench(scene, 5, bx, bz, yaw_deg=byaw, length=1.75)
    add_light_planter(scene, 5, 5741.0, -5384.2, yaw_deg=15.0, seed=372)

    # All Block 5 buildings (with concave wing recovery, 3D balconies & local shop fascia signs; dedup identical footprints)
    build_remaining_buildings(scene, gt, 5, dedup_polys=True)
    replace_flat_roof_decks(scene)

    sync_scene_anchor_y(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_DAMASCHKE}.glb")
    ok_b, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_DAMASCHKE}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')}")
    return {"scene": scene, "id": GLB_DAMASCHKE, "name": "KS-034 Damaschkestrasse South & Residential", "glb": glb_path, "report": rep, "extra_masks": extra_masks_for(5)}


def _add_compact_wheel(scene, wx, wz, base_y, yaw_deg, lx, ly, lz_center, radius, width, segs=8):
    """Lightweight sculpted wheel (horizontal axle along local Y, 8-seg tire + outer alloy rim disc + dark arch backing quad).
    Bottom of tire sits exactly at local z=0 (base_y) -> zero wheel sink, ~65% fewer verts than 16-seg dual-rim wheel."""
    import mapkit.props as mp

    def to_loc(px, py, pz):
        return scene.to_local(*mp._xform_point(wx, wz, base_y, yaw_deg, px, py, pz))

    y_in, y_out = ly - width * 0.5, ly + width * 0.5
    r_sh = radius * 0.90
    rings = [
        (y_in, r_sh),
        (y_in + width * 0.18, radius),
        (y_out - width * 0.18, radius),
        (y_out, r_sh),
    ]
    rv = []
    for yy, rr in rings:
        ring_v = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ring_v.append(scene.mesh.add_vert(*to_loc(lx + math.cos(ang) * rr, yy, lz_center + math.sin(ang) * rr)))
        rv.append(ring_v)
    for ri in range(3):
        ra, rb = rv[ri], rv[ri + 1]
        for i in range(segs):
            jn = (i + 1) % segs
            scene.mesh.add_face((ra[i], rb[i], rb[jn], ra[jn]), "CarTireDE",
                                uvs=[(0.0, 0.0), (0.2, 0.0), (0.2, 0.4), (0.0, 0.4)], smooth=True)
    # Outer alloy rim disc + dark hub cap on the visible outboard side only
    out_sgn = 1.0 if ly >= 0 else -1.0
    yy_rim = y_out + out_sgn * 0.005
    c_idx = scene.mesh.add_vert(*to_loc(lx, yy_rim, lz_center))
    rim_r = radius * 0.64
    hub_r = radius * 0.22
    rim_ring = [scene.mesh.add_vert(*to_loc(lx + math.cos(2.0 * math.pi * i / segs) * rim_r, yy_rim,
                                            lz_center + math.sin(2.0 * math.pi * i / segs) * rim_r)) for i in range(segs)]
    hub_ring = [scene.mesh.add_vert(*to_loc(lx + math.cos(2.0 * math.pi * i / segs) * hub_r, yy_rim - out_sgn * 0.012,
                                            lz_center + math.sin(2.0 * math.pi * i / segs) * hub_r)) for i in range(segs)]
    for i in range(segs):
        jn = (i + 1) % segs
        if out_sgn > 0:
            scene.mesh.add_face((c_idx, rim_ring[jn], rim_ring[i]), "CarRimDE", uvs=[(0.5, 0.5), (1, 0), (0, 0)])
            scene.mesh.add_face((c_idx, hub_ring[i], hub_ring[jn]), "plinth_dark_de", uvs=[(0.5, 0.5), (0, 0), (1, 0)])
        else:
            scene.mesh.add_face((c_idx, rim_ring[i], rim_ring[jn]), "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)])
            scene.mesh.add_face((c_idx, hub_ring[jn], hub_ring[i]), "plinth_dark_de", uvs=[(0.5, 0.5), (1, 0), (0, 0)])
    # Single dark wheel-arch backing quad behind tire (visible double-sided; replaces 6-face box)
    y_back = ly - out_sgn * (width * 0.56)
    p0 = to_loc(lx - radius * 1.05, y_back, lz_center - radius * 0.96)
    p1 = to_loc(lx + radius * 1.05, y_back, lz_center - radius * 0.96)
    p2 = to_loc(lx + radius * 1.05, y_back, lz_center + radius * 0.96)
    p3 = to_loc(lx - radius * 1.05, y_back, lz_center + radius * 0.96)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p0, p1, p2, p3)], "plinth_dark_de",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_parked_car_compact(scene, pos_xz, yaw, style="sedan", color=(192, 195, 198), base_y_override=None):
    """Cycle 6: Compact high-detail sculpted German parked car (identical smooth lofted body + greenhouse glass
    + pillars + mirrors + grille + lights) with lighter 8-seg single-rim wheels (~370 KB saved in Block 6 GLB)."""
    import mapkit.props as mp

    wx, wz = float(pos_xz[0]), float(pos_xz[1])
    style = str(style).lower()

    def ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
        return [
            (-hw_b, z_bot), (-hw_m, z_mid), (-hw_t, z_top),
            (0.0, z_top + 0.045),
            (hw_t, z_top), (hw_m, z_mid), (hw_b, z_bot),
        ]

    if style == "van":
        L, W, H = 4.95, 1.92, 1.96
        wheel_r, wheel_w = 0.34, 0.22
        wheel_x_front, wheel_x_rear = 1.52, -1.52
        wheel_y = W * 0.5 - 0.10
        belt_z = 0.96
        body_secs = [
            (-2.46, ring(0.76, 0.86, 0.72, 0.32, 1.02, 1.68)),
            (-2.28, ring(0.86, 0.93, 0.80, 0.26, 1.06, 1.90)),
            (-0.85, ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)),
            (0.55,  ring(0.90, 0.95, 0.82, 0.24, 1.08, 1.94)),
            (1.20,  ring(0.89, 0.94, 0.80, 0.24, 1.05, 1.90)),
            (2.05,  ring(0.85, 0.90, 0.78, 0.26, 0.92, 1.18)),
            (2.42,  ring(0.76, 0.82, 0.70, 0.30, 0.72, 0.96)),
        ]
        glass_secs = [
            (-2.02, [(-0.70, 1.22), (0.70, 1.22), (0.72, 1.72), (-0.72, 1.72)]),
            (-0.85, [(-0.74, 1.22), (0.74, 1.22), (0.74, 1.78), (-0.74, 1.78)]),
            (0.55,  [(-0.74, 1.22), (0.74, 1.22), (0.74, 1.78), (-0.74, 1.78)]),
            (1.16,  [(-0.72, 1.20), (0.72, 1.20), (0.68, 1.32), (-0.68, 1.32)]),
        ]
        pillar_xs = [(-2.02, -1.92), (-0.25, -0.15), (0.56, 0.66)]
        roof_x0, roof_x1 = -2.02, 0.62
        mirror_x = 1.08
    elif style == "wagon":
        L, W, H = 4.62, 1.80, 1.49
        wheel_r, wheel_w = 0.32, 0.21
        wheel_x_front, wheel_x_rear = 1.38, -1.32
        wheel_y = W * 0.5 - 0.09
        belt_z = 0.90
        body_secs = [
            (-2.30, ring(0.70, 0.80, 0.68, 0.26, 0.74, 0.96)),
            (-2.08, ring(0.80, 0.86, 0.74, 0.22, 0.78, 1.04)),
            (-1.18, ring(0.84, 0.89, 0.74, 0.21, 0.80, 1.40)),
            (-0.20, ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.46)),
            (0.58,  ring(0.84, 0.90, 0.74, 0.21, 0.82, 1.44)),
            (1.12,  ring(0.83, 0.88, 0.76, 0.21, 0.78, 0.94)),
            (1.92,  ring(0.80, 0.85, 0.74, 0.22, 0.72, 0.84)),
            (2.30,  ring(0.68, 0.76, 0.66, 0.26, 0.60, 0.74)),
        ]
        glass_secs = [
            (-1.78, ring(0.69, 0.72, 0.64, 0.96, 1.06, 1.34)),
            (-0.25, ring(0.72, 0.74, 0.64, 0.94, 1.12, 1.40)),
            (0.55,  ring(0.72, 0.74, 0.63, 0.94, 1.10, 1.38)),
            (1.05,  ring(0.71, 0.73, 0.65, 0.92, 0.98, 1.04)),
        ]
        pillar_xs = [(-1.80, -1.70), (-0.45, -0.35), (0.55, 0.65)]
        roof_x0, roof_x1 = -1.85, 0.60
        mirror_x = 0.72
    else:
        L, W, H = 4.46, 1.78, 1.45
        wheel_r, wheel_w = 0.31, 0.21
        wheel_x_front, wheel_x_rear = 1.34, -1.28
        wheel_y = W * 0.5 - 0.09
        belt_z = 0.88
        body_secs = [
            (-2.22, ring(0.68, 0.78, 0.66, 0.26, 0.72, 0.94)),
            (-1.98, ring(0.79, 0.86, 0.73, 0.22, 0.78, 1.02)),
            (-1.28, ring(0.83, 0.88, 0.73, 0.21, 0.82, 1.34)),
            (-0.35, ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.43)),
            (0.42,  ring(0.83, 0.89, 0.72, 0.21, 0.84, 1.42)),
            (0.98,  ring(0.82, 0.88, 0.75, 0.21, 0.78, 0.92)),
            (1.86,  ring(0.79, 0.84, 0.73, 0.22, 0.70, 0.82)),
            (2.22,  ring(0.67, 0.75, 0.65, 0.26, 0.58, 0.72)),
        ]
        glass_secs = [
            (-1.62, ring(0.66, 0.69, 0.61, 0.94, 1.04, 1.28)),
            (-0.35, ring(0.70, 0.72, 0.62, 0.92, 1.10, 1.38)),
            (0.38,  ring(0.70, 0.72, 0.61, 0.92, 1.08, 1.36)),
            (0.90,  ring(0.69, 0.71, 0.63, 0.90, 0.96, 1.02)),
        ]
        pillar_xs = [(-1.48, -1.38), (-0.34, -0.24), (0.38, 0.48)]
        roof_x0, roof_x1 = -1.22, 0.46
        mirror_x = 0.68

    if base_y_override is not None:
        y_ground = float(base_y_override) + 0.002
    else:
        gmin = mp.footprint_min_ground_y(scene.fsb, wx, wz, footprint_r=0.5 * L * 0.75)
        y_ground = gmin + 0.004

    paint_rgb = tuple(float(c) / 255.0 for c in color[:3])
    paint_name = scene.mat_bank.register_car_paint(paint_rgb)
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)

    mp._add_loft_world(scene, wx, wz, y_ground, yaw, body_secs, paint_name, smooth=True, close_ends=True)
    mp._add_loft_world(scene, wx, wz, y_ground, yaw, glass_secs, "THA7WindowAtlasDE", smooth=True, close_ends=True)

    hw_win = W * 0.5 - 0.085
    z_belt = belt_z
    z_roof = H - 0.09 if style != "van" else H - 0.06
    for px0, px1 in pillar_xs:
        for side in (-1.0, 1.0):
            mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw,
                                       0.5 * (px0 + px1), side * (hw_win - 0.02),
                                       z_belt, z_roof, px1 - px0, 0.055, paint_name)
    # Single roof crown rail strip spanning cabin top (replaces 2 boxes)
    mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw,
                               0.5 * (roof_x0 + roof_x1), 0.0,
                               z_roof - 0.04, z_roof + 0.025, roof_x1 - roof_x0, hw_win * 1.82, paint_name)
    for side in (-1.0, 1.0):
        mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw,
                                   mirror_x, side * (W * 0.5 + 0.06),
                                   z_belt + 0.08, z_belt + 0.19, 0.14, 0.18, paint_name)
    front_x = L * 0.5 - 0.06
    rear_x = -L * 0.5 + 0.06
    mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw, front_x - 0.01, 0.0, 0.42, 0.62, 0.06, W * 0.48, "plinth_dark_de")
    for side in (-1.0, 1.0):
        mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw, front_x - 0.02, side * (W * 0.33), 0.52, 0.66, 0.07, 0.32, "GalvSteelDE")
        mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw, rear_x + 0.02, side * (W * 0.32), 0.64, 0.80, 0.06, 0.34, "RedSteelDE")
    mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw, front_x - 0.02, 0.0, 0.26, 0.38, 0.08, W * 0.72, "plinth_dark_de")
    mp._add_oriented_box_world(scene, wx, wz, y_ground, yaw, rear_x + 0.02, 0.0, 0.26, 0.38, 0.08, W * 0.72, "plinth_dark_de")
    for wlx in (wheel_x_front, wheel_x_rear):
        for side in (-1.0, 1.0):
            _add_compact_wheel(scene, wx, wz, y_ground, yaw, wlx, side * wheel_y, wheel_r, wheel_r, wheel_w, segs=8)

    scene.prop_anchors.append({
        "kind": f"car_{style}",
        "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(y_ground, 3),
        "anchor_y": round(y_ground, 3),
        "bottom_y": round(y_ground, 3),
        "embed_m": 0.0,
        "overridden_base": base_y_override is not None,
    })
    scene.register_collision_box(f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
                                 wx, wz, L, W, -float(yaw), y_ground, H)
    return {"y_ground": y_ground, "length": L, "width": W, "height": H}


def add_team_bus(scene, cx, cz, yaw_deg, body_color=(24, 72, 132), roof_mat="StadiumRoofWhiteDE",
                 sign_mat="SignBusTeamDE", length=11.3, width=2.48):
    """Cycle 6: Smoothly sculpted modern German tour/team coach (Reisebus):
    lofted curved body shell with rounded roof crown, sloped windshield, panoramic side glazing,
    recessed wheel arches with 6 horizontal-axle wheels, wing mirrors, rear engine cooling louvres & roof AC pods."""
    import mapkit.props as mp
    r = math.radians(yaw_deg)
    ca, sa = math.cos(r), math.sin(r)
    vu, vv = -sa, ca
    # mapkit.props/_xform_point uses Blender Z-up yaw (world angle = -lyaw), so pass -yaw_deg for world +yaw_deg.
    lyaw = -float(yaw_deg)

    def PW(u, v):
        return (cx + u * ca + v * vu, cz + u * sa + v * vv)

    def to_loc(px, py, pz):
        return scene.to_local(*mp._xform_point(cx, cz, y0, lyaw, px, py, pz))

    # Sample terrain under wheels/body corners -> wheels seat flush at terrain min ground
    gs = []
    for su in (-0.46, -0.24, 0.0, 0.24, 0.46):
        for sv in (-0.46, 0.0, 0.46):
            gs.append(scene.ground_y(*PW(su * length, sv * width)))
    y0 = min(gs) - 0.015
    paint = scene.mat_bank.register_car_paint(tuple(c / 255.0 for c in body_color))
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)
    body_mat = paint
    nonlocal_scene = scene

    hl = length * 0.5
    hw = width * 0.5

    def b_ring(hw_b, hw_m, hw_t, z_bot, z_mid, z_top):
        # 11-point rounded coach cross-section: flat-underbody -> curved lower skirt -> belt -> tumblehome -> crowned roof
        return [
            (-hw_b, z_bot),
            (-hw_m, z_bot + 0.42),
            (-hw_m, z_mid),
            (-hw_t, z_top - 0.48),
            (-hw_t * 0.60, z_top - 0.09),
            (0.0, z_top + 0.05),
            (hw_t * 0.60, z_top - 0.09),
            (hw_t, z_top - 0.48),
            (hw_m, z_mid),
            (hw_m, z_bot + 0.42),
            (hw_b, z_bot),
        ]

    # 1. Sculpted lofted coach body (rounded roof crown, tapered tail, raked front windshield nose)
    body_secs = [
        (-hl + 0.04, b_ring(hw - 0.16, hw - 0.06, hw - 0.20, 0.46, 1.42, 3.16)),
        (-hl + 0.34, b_ring(hw - 0.09, hw - 0.015, hw - 0.10, 0.40, 1.40, 3.36)),
        (-hl + 1.05, b_ring(hw - 0.045, hw, hw - 0.055, 0.36, 1.38, 3.43)),
        (-1.10,      b_ring(hw - 0.04, hw, hw - 0.055, 0.36, 1.38, 3.46)),
        (1.90,       b_ring(hw - 0.04, hw, hw - 0.055, 0.36, 1.38, 3.46)),
        (4.35,       b_ring(hw - 0.045, hw, hw - 0.06, 0.37, 1.38, 3.38)),
        (hl - 0.28,  b_ring(hw - 0.08, hw - 0.02, hw - 0.11, 0.40, 1.34, 3.12)),
        (hl - 0.04,  b_ring(hw - 0.14, hw - 0.08, hw - 0.20, 0.44, 1.08, 2.20)),
        (hl + 0.02,  b_ring(hw - 0.20, hw - 0.16, hw - 0.28, 0.50, 0.92, 1.38)),
    ]
    mp._add_loft_world(scene, cx, cz, y0, lyaw, body_secs, body_mat, smooth=True, close_ends=True)

    # 2. Raked panoramic front windshield + rear panoramic glass + destination header board
    wb_t, wb_b = 1.62, 1.08
    p_w0 = to_loc(hl - 0.02, -wb_b, 1.58)
    p_w1 = to_loc(hl - 0.02, wb_b, 1.58)
    p_w2 = to_loc(hl - 0.29, wb_t, 2.96)
    p_w3 = to_loc(hl - 0.29, -wb_t, 2.96)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_w0, p_w1, p_w2, p_w3)], "ArenaGlassDE",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
    # Front destination board strip & wiper cowl
    mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, hl - 0.34, 0.0, 2.98, 3.18, 0.06, 1.92, "DarkMetalFrameDE")
    # Cycle 9: crisp amber-on-black front destination header board (un-mirrored UVs)
    _rad_b = math.radians(yaw_deg)
    _fx_b, _fz_b = math.cos(_rad_b), math.sin(_rad_b)
    _vx_b, _vz_b = -_fz_b, _fx_b
    _du_b = hl - 0.28
    _p_d0 = (cx + _fx_b * _du_b + _vx_b * 0.86, y0 + 2.985, cz + _fz_b * _du_b + _vz_b * 0.86)
    _p_d1 = (cx + _fx_b * _du_b - _vx_b * 0.86, y0 + 2.985, cz + _fz_b * _du_b - _vz_b * 0.86)
    _p_d2 = (_p_d1[0], y0 + 3.165, _p_d1[2])
    _p_d3 = (_p_d0[0], y0 + 3.165, _p_d0[2])
    add_quad_world(scene, _p_d0, _p_d1, _p_d2, _p_d3, "SignCoachDestDE", expected_n=(_fx_b, 0.0, _fz_b), uv_rect=(0.0, 0.0, 1.0, 1.0))
    mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, hl - 0.01, 0.0, 1.42, 1.56, 0.05, 2.02, "DarkMetalFrameDE")
    # Rear panoramic window
    rb_w, rt_w = 1.00, 0.96
    p_r0 = to_loc(-hl - 0.02, -rb_w, 1.68)
    p_r1 = to_loc(-hl - 0.02, rb_w, 1.68)
    p_r2 = to_loc(-hl - 0.05, rt_w, 2.86)
    p_r3 = to_loc(-hl - 0.05, -rt_w, 2.86)
    scene.mesh.add_face([scene.mesh.add_vert(*p) for p in (p_r0, p_r1, p_r2, p_r3)], "ArenaGlassDE",
                        uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)

    # 3. Side panoramic tinted window band + dark A/B/C/D pillars + belt stripe + luggage bay seams
    win_len = max(6.0, length - 1.70)
    for sv in (-1.0, 1.0):
        v_face = sv * (hw - 0.015)
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, 0.0, v_face, 1.54, 2.94, win_len, 0.032, "ArenaGlassDE")
        # Tinted glass mullion pillars
        for pu in (-hl + 1.15, -hl + 3.05, -hl + 5.15, -hl + 7.15, hl - 0.85):
            mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, pu, v_face + sv * 0.012, 1.52, 2.96, 0.11, 0.045, "DarkMetalFrameDE")
        # Colored belt stripe / livery band along upper flank
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, 0.0, v_face + sv * 0.012, 3.00, 3.18, length - 0.75, 0.04,
                                   "ArenaRedDE" if sv > 0 else "StadiumRoofWhiteDE")
        # Dark rocker skirt & luggage bay latch seams
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, 0.0, v_face + sv * 0.015, 0.44, 0.64, length - 1.0, 0.035, "DarkMetalFrameDE")
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, -3.05, v_face + sv * 0.02, 0.68, 1.38, 3.8, 0.025, "DarkMetalFrameDE")
        # Recessed dark wheel-arch surrounds
        for wu in (hl - 1.85, -hl + 2.85, -hl + 4.15):
            mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, wu, v_face + sv * 0.022, 0.24, 1.10, 1.28, 0.045, "DarkMetalFrameDE")

    # 4. Rooftop AC pods / ventilation hatches (streamlined low-profile)
    mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, -1.45, 0.0, 3.43, 3.68, 3.05, 1.50, roof_mat)
    mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, 1.95, 0.0, 3.42, 3.60, 1.85, 1.24, "StadiumSteelDE")
    mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, -3.65, 0.0, 3.36, 3.50, 1.25, 0.92, "StadiumSteelDE")

    # 5. 6 horizontal-axle wheels (front 2 + rear 4 duals) grounded flush at y0 with outer alloy rims
    wheel_r, wheel_w = 0.51, 0.30
    for wu in (hl - 1.85, -hl + 2.85, -hl + 4.15):
        for sv in (-1.0, 1.0):
            _add_compact_wheel(scene, cx, cz, y0, lyaw, wu, sv * (hw - 0.08), wheel_r, wheel_r, wheel_w, segs=10)

    # 6. Wing mirrors on stalks near front corners
    for sv in (-1.0, 1.0):
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, hl - 0.55, sv * (hw + 0.22), 2.08, 2.46, 0.17, 0.24, "DarkMetalFrameDE")
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, hl - 0.55, sv * (hw + 0.08), 2.22, 2.31, 0.08, 0.22, "DarkMetalFrameDE")

    # 7. Rear engine cooling louvres (dark rear hatch + 6 horizontal vents) & tail lights
    mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, -hl - 0.025, 0.0, 0.74, 1.46, 0.06, 1.82, "DarkMetalFrameDE")
    for li in range(6):
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, -hl - 0.055, 0.0, 0.82 + li * 0.105, 0.875 + li * 0.105, 0.05, 1.66, "StadiumSteelDE")
    # 8. Team/franchise lettering sign on both flanks (between axles below window belt)
    for sv in (-1.0, 1.0):
        sx_b, sz_b = PW(0.35, sv * (hw + 0.032))
        add_fascia_sign(scene, sx_b, y0 + 1.12, sz_b, sv * vu, sv * vv,
                        width=min(5.8, length * 0.48), height=0.52, sign_mat=sign_mat, depth=0.06)
    # 9. Headlights & tail lamps
    for sv in (-1.0, 1.0):
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, hl + 0.02, sv * (hw - 0.52), 0.90, 1.14, 0.07, 0.36, "FloodLampWhiteDE")
        mp._add_oriented_box_world(scene, cx, cz, y0, lyaw, -hl - 0.04, sv * (hw - 0.48), 0.96, 1.28, 0.06, 0.32, "ArenaRedDE")
    # Collision box for the bus (aligned with bus yaw)
    scene.register_collision_box(f"{scene.name}_bus_{int(abs(cx))}", "vehicle", cx, cz, length, width, yaw_deg, y0, 3.45)


def add_parking_aisle_patch(scene, x0, x1, z0, z1, blk=6, y_off=0.014, mat="StadiumConcreteDarkDE", skirt_depth=0.32):
    """Cycle 6: Terrain-hugging grey asphalt parking-lot aisle patch strictly inside clear off-road lot interior.
    Subdivided grid conforms to live FSB terrain (zero floating / flat-water quads), buried perimeter skirts."""
    if x1 - x0 < 1.2 or z1 - z0 < 1.2:
        return
    nx = max(2, int(math.ceil((x1 - x0) / 2.4)))
    nz = max(2, int(math.ceil((z1 - z0) / 1.6)))
    # Verify all 9 sample points inside block & clear of asphalt pad
    for ix in range(0, nx + 1):
        x = x0 + (x1 - x0) * ix / nx
        for iz in range(0, nz + 1):
            z = z0 + (z1 - z0) * iz / nz
            if blk_of(x, z) != blk or scene.is_asphalt(x, z) or scene.fsb.has_asphalt_pad(x, z, pad=0.28):
                return
    # Grid points
    pts = []
    for ix in range(nx + 1):
        x = x0 + (x1 - x0) * ix / nx
        row = []
        for iz in range(nz + 1):
            z = z0 + (z1 - z0) * iz / nz
            row.append((x, scene.ground_y(x, z) + y_off, z))
        pts.append(row)
    for ix in range(nx):
        for iz in range(nz):
            p00 = pts[ix][iz]
            p10 = pts[ix + 1][iz]
            p11 = pts[ix + 1][iz + 1]
            p01 = pts[ix][iz + 1]
            add_quad_world(scene, p00, p10, p11, p01, mat, uv_scale=2.6, expected_n=(0, 1, 0))
    # Buried perimeter skirts (4 edges, subdivided to follow terrain slope)
    for ix in range(nx):
        for iz_edge, n_exp in ((0, (0, 0, -1)), (nz, (0, 0, 1))):
            pa, pb = pts[ix][iz_edge], pts[ix + 1][iz_edge]
            add_quad_world(scene, (pa[0], pa[1] - skirt_depth, pa[2]), (pb[0], pb[1] - skirt_depth, pb[2]),
                           pb, pa, "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=n_exp)
    for iz in range(nz):
        for ix_edge, n_exp in ((0, (-1, 0, 0)), (nx, (1, 0, 0))):
            pa, pb = pts[ix_edge][iz], pts[ix_edge][iz + 1]
            add_quad_world(scene, (pa[0], pa[1] - skirt_depth, pa[2]), (pb[0], pb[1] - skirt_depth, pb[2]),
                           pb, pa, "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=n_exp)


def add_tree_pit_grate(scene, tx, tz, size=1.55):
    """Dark square cast-steel/soil tree-pit frame flush on terrain (+0.018m) with buried -0.22m skirt
    around a parking-grid tree (conforms to sloping ground; 0 levitation, 0 road hits)."""
    h = size * 0.5
    corners = [(tx - h, tz - h), (tx + h, tz - h), (tx + h, tz + h), (tx - h, tz + h)]
    gs = [scene.ground_y(cx, cz) for cx, cz in corners]
    top = [(corners[i][0], gs[i] + 0.018, corners[i][1]) for i in range(4)]
    bot = [(corners[i][0], gs[i] - 0.22, corners[i][1]) for i in range(4)]
    add_quad_world(scene, top[0], top[1], top[2], top[3], "StadiumConcreteDarkDE", uv_scale=1.2, expected_n=(0, 1, 0))
    nrm_list = [(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)]
    for i in range(4):
        j = (i + 1) % 4
        add_quad_world(scene, bot[i], bot[j], top[j], top[i], "StadiumConcreteDarkDE",
                       uv_scale=1.2, expected_n=nrm_list[i])


def add_lot_footpath(scene, pts_xz, width=1.8, blk=6, ex_rects=None, ex_trees=None, skirt_depth=0.42):
    """Block 6 pedestrian paver path along tree-grid parking aisles (terrain-flush + buried skirts),
    guarded off GM_ASPHALT, parking bays, buses, shed, Eissporthalle & trees."""
    fsb = scene.fsb
    hw = float(width) * 0.5
    y_off = 0.04
    ex_rects = ex_rects or []
    ex_trees = ex_trees or []
    for i in range(len(pts_xz) - 1):
        ax, az = float(pts_xz[i][0]), float(pts_xz[i][1])
        bx, bz = float(pts_xz[i + 1][0]), float(pts_xz[i + 1][1])
        seg_L = math.hypot(bx - ax, bz - az)
        if seg_L < 0.5:
            continue
        n = max(2, int(round(seg_L / 2.6)))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            xa, za = ax + (bx - ax) * t0, az + (bz - az) * t0
            xb, zb = ax + (bx - ax) * t1, az + (bz - az) * t1
            dx, dz = xb - xa, zb - za
            L = math.hypot(dx, dz)
            if L < 0.2:
                continue
            ux, uz = dx / L, dz / L
            lx, lz = -uz, ux
            chk = [
                (xa, za), (xb, zb),
                (xa + lx * hw, za + lz * hw), (xa - lx * hw, za - lz * hw),
                (xb + lx * hw, zb + lz * hw), (xb - lx * hw, zb - lz * hw),
                (0.5 * (xa + xb), 0.5 * (za + zb)),
            ]
            blocked = False
            for qx, qz in chk:
                if blk_of(qx, qz) != blk or fsb.has_asphalt_pad(qx, qz, pad=0.24) or scene.is_asphalt(qx, qz):
                    blocked = True; break
                for (x0, x1, z0, z1) in ex_rects:
                    if x0 - 0.25 <= qx <= x1 + 0.25 and z0 - 0.25 <= qz <= z1 + 0.25:
                        blocked = True; break
                if blocked: break
                for (tx, tz) in ex_trees:
                    if math.hypot(qx - tx, qz - tz) < 2.1:
                        blocked = True; break
                if blocked: break
            if blocked:
                continue
            ya, yb = scene.ground_y(xa, za), scene.ground_y(xb, zb)
            yt_a, yt_b = ya + y_off, yb + y_off
            yb_a, yb_b = ya - skirt_depth, yb - skirt_depth
            aL = (xa + lx * hw, yt_a, za + lz * hw)
            aR = (xa - lx * hw, yt_a, za - lz * hw)
            bL = (xb + lx * hw, yt_b, zb + lz * hw)
            bR = (xb - lx * hw, yt_b, zb - lz * hw)
            add_quad_world(scene, aL, aR, bR, bL, "ParkPathSlabDE", uv_scale=2.0, expected_n=(0, 1, 0))
            add_quad_world(scene, (aL[0], yb_a, aL[2]), (bL[0], yb_b, bL[2]), bL, aL,
                           "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=(lx, 0, lz))
            add_quad_world(scene, (aR[0], yb_a, aR[2]), aR, bR, (bR[0], yb_b, bR[2]),
                           "StadiumConcreteDarkDE", uv_scale=2.0, expected_n=(-lx, 0, -lz))


def build_block_6(gt):
    """Block 6 -- Eissporthalle Tree-Grid Parking Lot (Cycle 5 split from Block 1 north strip).
    Contains painted stalls with 23 flush-seated sculpted German parked cars, 2 team/charter buses,
    terrain-conforming paver pedestrian aisles, 18 native tree-grid shade trees, maintenance shed
    and parking signage. Strictly disjoint mask [5664,5860]x[-5050,-5020]."""
    scene = MapScene(name=GLB_LOT, tiles=TILES, anchor_xz=(5770.0, -5025.0), radius=490.0)
    register_custom_materials(scene)

    # 1. Rebuild tiny maintenance shed Building_DEHE061800017FNa at (5749.9,-5044.2) inside Block 6
    for b in gt["buildings"]:
        if b["id"] == "Building_DEHE061800017FNa":
            try:
                _add_compact_building(scene, b, gt["bbox"], idx=0, institutional=False)
            except Exception as exc:
                print(f"  [warn] shed build skipped: {exc}")

    # 2. Marked parking bays (cobble surface, 0 wheel sink) + sculpted flush parked cars
    bay_specs = [
        ("W_south", 5666.0, 5676.6, -5039.2, -5034.2, 4),
        ("E_close", 5756.0, 5766.6, -5044.6, -5039.4, 4),
        ("EP1",     5798.0, 5819.2, -5034.4, -5029.6, 8),
        ("EP2",     5823.5, 5844.7, -5038.4, -5033.6, 8),
    ]
    car_styles = ("sedan", "wagon", "van")
    car_colors = [(196, 198, 202), (34, 38, 46), (146, 38, 36), (36, 72, 130), (214, 210, 198),
                  (88, 96, 104), (228, 228, 226), (54, 96, 66), (112, 60, 42)]
    placed_car_pts = []
    bay_rects = []
    car_i = 0
    for bname, x0, x1, z0, z1, nb in bay_specs:
        corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        try:
            scene.add_parking_bay(corners, bays=nb, angle_deg=90, surface="cobble_cool_de", with_cars=False, depth=5.0)
        except Exception as exc:
            print(f"  [warn] bay {bname} skipped: {exc}")
            continue
        bay_rects.append((x0, x1, z0, z1))
        y_fn = scene.parking_surfaces[-1]["y_fn"] if scene.parking_surfaces else None
        bw = (x1 - x0) / nb
        cz = 0.5 * (z0 + z1)
        for s in range(nb):
            cx_c = x0 + (s + 0.5) * bw
            # Leave 1-2 stalls empty in each bay for natural realism
            if (bname == "W_south" and s == 3) or (bname == "EP1" and s == 5) or (bname == "EP2" and s in (2, 6)):
                continue
            # Per-slot validation against asphalt (3x3 collision grid) and terrain flatness
            L_c, W_c = 4.46, 1.80
            ca_c, sa_c = math.cos(math.radians(90.0)), math.sin(math.radians(90.0))
            ok = True
            from mapkit import terrain_math as _tm
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    px = cx_c + su * L_c * ca_c - sv * W_c * sa_c
                    pz = cz + su * L_c * sa_c + sv * W_c * ca_c
                    if _tm.is_asphalt(scene.fsb, px, pz):
                        ok = False; break
                if not ok: break
            if not ok:
                continue
            wg = [scene.ground_y(cx_c + su * L_c * ca_c - sv * W_c * sa_c, cz + su * L_c * sa_c + sv * W_c * ca_c)
                  for su in (-0.30, 0.30) for sv in (-0.42, 0.42)]
            if max(wg) - min(wg) > 0.085:
                continue
            y_bay = y_fn(cx_c, cz) if y_fn else scene.ground_y(cx_c, cz) + 0.02
            style = car_styles[(car_i + s) % len(car_styles)]
            col = car_colors[(car_i * 2 + s) % len(car_colors)]
            try:
                add_parked_car_compact(scene, (cx_c, cz), 90.0, style=style, color=col, base_y_override=y_bay)
                placed_car_pts.append((cx_c, cz))
            except Exception as exc:
                print(f"  [warn] car skipped at {cx_c:.1f},{cz:.1f}: {exc}")
            car_i += 1

    # 3. Two sculpted team/charter buses in verified flat open east lot clear bays (0 road hits, 0 wheel sink)
    bus_specs = [
        (5810.0, -5024.0, 0.0, (22, 66, 128), "StadiumRoofWhiteDE", "SignBusTeamDE"),
        (5837.0, -5025.0, -6.0, (24, 102, 68), "StadiumRoofWhiteDE", "SignBusTeamDE"),
    ]
    bus_rects = []
    for bx, bz, byaw, bcol, rmat, smat in bus_specs:
        try:
            add_team_bus(scene, bx, bz, byaw, body_color=bcol, roof_mat=rmat, sign_mat=smat)
            ca_b, sa_b = math.cos(math.radians(byaw)), math.sin(math.radians(byaw))
            xs_b = [bx + su * 6.2 * ca_b - sv * 1.5 * sa_b for su in (-1, 1) for sv in (-1, 1)]
            zs_b = [bz + su * 6.2 * sa_b + sv * 1.5 * ca_b for su in (-1, 1) for sv in (-1, 1)]
            bus_rects.append((min(xs_b), max(xs_b), min(zs_b), max(zs_b)))
        except Exception as exc:
            print(f"  [warn] bus skipped: {exc}")

    # 3b. Cycle 5: Small customer/visitor parking bays + 4 cars in Block 3 north edge of parking lot (west side)
    # Cycle 7: Painted tour-coach staging bay outlines (yellow/white) + dedicated coach apron paving around coaches
    for (ax0, ax1, az0, az1) in [(5804.6, 5816.0, -5026.2, -5021.2), (5816.4, 5830.2, -5028.4, -5021.2),
                                 (5830.4, 5844.4, -5026.3, -5021.2), (5844.6, 5856.8, -5026.3, -5021.2)]:
        add_parking_aisle_patch(scene, ax0, ax1, az0, az1, blk=6, y_off=0.014, mat="StadiumConcreteDarkDE")
    # Crisp yellow/white perimeter outlines + white axis dashes/nose bars + corner hatching on all 3 coach bays
    for (c_x0, c_x1, c_z0, c_z1) in [(5804.4, 5816.6, -5026.0, -5022.3),
                                     (5831.0, 5844.4, -5027.2, -5023.6),
                                     (5845.5, 5857.5, -5031.0, -5027.6)]:
        add_coach_bay_markings(scene, c_x0, c_x1, c_z0, c_z1, y_off=0.022, edge_w=0.14, hatch=True)
    # Dedicated engine-idling double-post sign between Bay 1 & Bay 2 facing south (+Z) & north (-Z)
    _ix0, _ix1, _iz = 5823.4, 5826.0, -5022.6
    for _ipx in (_ix0, _ix1):
        _igy = float(scene.ground_y(_ipx, _iz))
        add_cyl_world(scene, _ipx, _iz, _igy - 0.45, _igy + 2.85, 0.055, "GalvSteelDE", segs=6, cap_top=True)
        add_box_world(scene, _ipx - 0.20, _ipx + 0.20, _igy - 0.40, _igy + 0.18, _iz - 0.20, _iz + 0.20, "StadiumConcreteDE", uv_scale=1.6)
    _sy_idle = 0.5 * (float(scene.ground_y(_ix0, _iz)) + float(scene.ground_y(_ix1, _iz))) + 2.18
    add_fascia_sign(scene, 0.5 * (_ix0 + _ix1), _sy_idle, _iz, 0.0, 1.0, width=2.55, height=0.95,
                    sign_mat="SignCoachIdleDE", depth=0.14)
    # Matching engine-idling sign board on the rear (-Z) face pointing toward the east lot
    add_quad_world(scene, 
                   (0.5 * (_ix0 + _ix1) - 1.275, _sy_idle - 0.475, _iz - 0.085),
                   (0.5 * (_ix0 + _ix1) + 1.275, _sy_idle - 0.475, _iz - 0.085),
                   (0.5 * (_ix0 + _ix1) + 1.275, _sy_idle + 0.475, _iz - 0.085),
                   (0.5 * (_ix0 + _ix1) - 1.275, _sy_idle + 0.475, _iz - 0.085),
                   "SignCoachIdleDE", expected_n=(0.0, 0.0, -1.0), uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Top rain hood bar over idling sign
    add_beam_world(scene, (_ix0 - 0.18, _sy_idle + 0.55, _iz), (_ix1 + 0.18, _sy_idle + 0.55, _iz), 0.065, "DarkMetalFrameDE", segs=4)
    scene.register_collision_box("ks034_eiss_parking_lot_coach_idle_sign", "sign", 0.5 * (_ix0 + _ix1), _iz, 2.7, 0.24, 90.0, _sy_idle - 0.5, 1.35)
    # Blue 'P REISEBUSSE' coach parking totem sign beside spare Bay 3 (5843.8,-5031.8)
    _px_pt, _pz_pt = 5843.8, -5031.8
    _gy_pt = float(scene.ground_y(_px_pt, _pz_pt))
    add_cyl_world(scene, _px_pt, _pz_pt, _gy_pt - 0.45, _gy_pt + 2.85, 0.06, "GalvSteelDE", segs=6, cap_top=True)
    add_box_world(scene, _px_pt - 0.20, _px_pt + 0.20, _gy_pt - 0.40, _gy_pt + 0.18, _pz_pt - 0.20, _pz_pt + 0.20, "StadiumConcreteDE", uv_scale=1.6)
    add_fascia_sign(scene, _px_pt, _gy_pt + 2.32, _pz_pt, 0.0, 1.0, width=1.10, height=1.05, sign_mat="SignCoachPDE", depth=0.12)
    scene.register_collision_box("ks034_eiss_parking_lot_coach_p_totem", "sign", _px_pt, _pz_pt, 1.2, 0.24, 90.0, _gy_pt + 1.8, 1.15)
    # Cycle 8: crisp painted white 'BUS' road apron stencils on coach paving + spare Bay 3
    add_bus_road_stencil(scene, 5824.7, -5027.4, width=3.3, height=1.25, y_off=0.026)
    add_bus_road_stencil(scene, 5851.5, -5029.2, width=3.2, height=1.20, y_off=0.026)

    b3_bay = (5672.0, 5685.2, -5008.5, -5003.5, 5)
    x0b, x1b, z0b, z1b, nbb = b3_bay
    try:
        scene.add_parking_bay([(x0b, z0b), (x1b, z0b), (x1b, z1b), (x0b, z1b)], bays=nbb, angle_deg=90,
                              surface="cobble_cool_de", with_cars=False, depth=5.0)
        y_fn3 = scene.parking_surfaces[-1]["y_fn"]
        bwb = (x1b - x0b) / nbb
        for sb in (0, 1, 3):
            cxb = x0b + (sb + 0.5) * bwb
            czb = 0.5 * (z0b + z1b)
            from mapkit import terrain_math as _tm
            ok = True
            for su in (-0.42, 0.0, 0.42):
                for sv in (-0.42, 0.0, 0.42):
                    if _tm.is_asphalt(scene.fsb, cxb - sv * 1.8, czb + su * 4.46):
                        ok = False
            if not ok:
                continue
            col = [(196, 198, 202), (34, 38, 46), (146, 38, 36)][sb % 3]
            add_parked_car_compact(scene, (cxb, czb), 90.0, style=("sedan", "wagon", "van")[sb % 3], color=col,
                                   base_y_override=y_fn3(cxb, czb))
    except Exception as exc:
        print(f"  [warn] Block3 north bay skipped: {exc}")

    # 4. 18 native tree-grid shade trees (>= 6.8m separation, strictly clear of asphalt & bays/buses)
    grid_trees = [
        (5675.0, -5024.0), (5681.0, -5036.0), (5687.0, -5024.0), (5699.0, -5040.0), (5702.0, -5028.0),
        (5711.0, -5046.0), (5714.0, -5032.0), (5723.0, -5024.0), (5759.0, -5032.0), (5768.0, -5024.0),
        (5777.0, -5034.0), (5789.0, -5028.0), (5810.0, -5038.0), (5821.5, -5029.8), (5831.0, -5046.0),
        (5831.0, -5030.0), (5849.0, -5036.0), (5852.0, -5024.0),
    ]
    for i_t, (tx, tz) in enumerate(grid_trees):
        add_tree_safe(scene, 6, tx, tz, species=("linden", "oak", "birch")[i_t % 3],
                      scale=0.88 + 0.04 * (i_t % 4), yaw_deg=(i_t * 67 + 23) % 360)

    # 4b. Cycle 6: Continuous terrain-hugging grey asphalt parking-lot aisles & tree-pit grates
    #     Strictly inside clear off-road lot interior (~2,180 m2 in validated blocks; road_hits=0).
    #     Each entry is the exact verified cell extent [x0, x1, z0, z1] (cell grid: 2m x 1m centered on even x / int z).
    aisle_rects = [
        (5799, 5857, -5044.5, -5039.5),
        (5715, 5743, -5048.5, -5039.5),
        (5743, 5785, -5030.5, -5024.5),
        (5667, 5687, -5048.5, -5039.5),
        (5667, 5685, -5032.5, -5024.5),
        (5717, 5753, -5033.5, -5029.5),
        (5805, 5829, -5048.5, -5043.5),
        (5833, 5857, -5048.5, -5043.5),
        (5833, 5857, -5031.5, -5026.5),
        (5783, 5795, -5037.5, -5029.5),
        (5769, 5781, -5048.5, -5041.5),
        (5701, 5713, -5044.5, -5037.5),
        (5791, 5807, -5040.5, -5036.5),
        (5749, 5765, -5025.5, -5021.5),
        (5761, 5783, -5032.5, -5029.5),
        (5813, 5821, -5040.5, -5035.5),
        (5677, 5685, -5025.5, -5020.5),
        (5757, 5769, -5048.5, -5045.5),
        (5705, 5717, -5030.5, -5027.5),
        (5667, 5673, -5025.5, -5020.5),
        (5697, 5707, -5038.5, -5035.5),
        (5715, 5735, -5022.5, -5020.5),
        (5753, 5773, -5022.5, -5020.5),
        (5781, 5787, -5048.5, -5044.5),
        (5679, 5685, -5040.5, -5036.5),
        (5737, 5743, -5030.5, -5026.5),
        (5771, 5779, -5025.5, -5022.5),
    ]
    for ax0, ax1, az0, az1 in aisle_rects:
        # Clamp strictly inside Block 6 interior [-5049.5..-5020.5] x [5665..5859]
        add_parking_aisle_patch(scene, float(ax0), float(ax1), max(-5049.5, float(az0)), min(-5020.5, float(az1)),
                                blk=6, y_off=0.014, mat="StadiumConcreteDarkDE")
    # Square dark tree-pit grates around each of the 18 grid trees so they arise cleanly from paved aisles/pits
    for tx, tz in grid_trees:
        add_tree_pit_grate(scene, tx, tz, size=1.55)

    # 5. Pedestrian paver footpaths threading between parking rows and tree grid
    ex_rects = bay_rects + bus_rects + [(5746.0, 5754.5, -5049.0, -5040.5), (5666.0, 5858.0, -5050.0, -5020.0)]
    # Exclude outer bounds (use inner rect) so path stays inside block interior
    ex_rects[-1] = (0.0, 0.0, 0.0, 0.0)  # replaced by explicit bounds check below
    ex_trees = grid_trees
    # Path A: East-west pedestrian spine along north side of the lot (z=-5026.5) from x=5690 to 5845
    add_lot_footpath(scene, [(5690.0, -5026.8), (5730.0, -5026.8), (5770.0, -5026.8)], width=1.8, blk=6,
                     ex_rects=ex_rects, ex_trees=ex_trees)
    # Path B: West-south connection along z=-5031.8 between W_south bay and mid trees
    add_lot_footpath(scene, [(5678.6, -5031.5), (5716.0, -5031.5), (5752.0, -5031.5)], width=1.8, blk=6,
                     ex_rects=ex_rects, ex_trees=ex_trees)
    # Path C: East pedestrian link along z=-5046.2 north of EP1/EP2 bays
    add_lot_footpath(scene, [(5798.0, -5046.0), (5830.0, -5046.0), (5854.0, -5044.0)], width=1.8, blk=6,
                     ex_rects=ex_rects, ex_trees=ex_trees)

    # 6. Parking lot street furniture: 2 light benches + 2 StVO P/30 signs + 1 P totem sign
    for bx, bz, byaw in [(5722.0, -5027.6, 0.0), (5791.0, -5023.2, 180.0)]:
        add_light_bench(scene, 6, bx, bz, yaw_deg=byaw, length=1.75)
    for sx, sz, cd in [(5688.0, -5029.0, "Z205"), (5844.0, -5026.0, "Z274-30")]:
        add_stvo_safe(scene, 6, sx, sz, yaw_deg=180.0, code=cd)
    # Blue 'P' parking totem sign at west lot entrance
    px_p, pz_p = safe_spot(scene, 5680.0, -5044.0, 6, pad=0.9, max_r=4.0, margin=2.0)
    gy_p = scene.ground_y(px_p, pz_p)
    add_cyl_world(scene, px_p, pz_p, gy_p - 0.45, gy_p + 3.05, 0.07, "GalvSteelDE", segs=8)
    add_fascia_sign(scene, px_p, gy_p + 2.55, pz_p, 0.0, 1.0, width=1.05, height=1.05, sign_mat="SignParkPDE", depth=0.14)

    replace_flat_roof_decks(scene)

    sync_scene_anchor_y(scene)
    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_LOT}.glb")
    ok_b, rep = scene.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_LOT}] ok={rep.get('ok')} size={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} wheel_sink={rep.get('wheel_sink_m')}")
    return {"scene": scene, "id": GLB_LOT, "name": "KS-034 Eissporthalle Tree-Grid Parking Lot", "glb": glb_path, "report": rep, "extra_masks": extra_masks_for(6)}


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    gt = kbk.load_sector_gt(SECTOR_ID)
    specs = []
    for builder in (build_block_1, build_block_2, build_block_3, build_block_4, build_block_5, build_block_6):
        spec = builder(gt)
        if not spec["report"].get("ok", False):
            print(f"[WARN] {spec['id']} build_and_verify reported issues: {spec['report'].get('issues')}")
        specs.append(spec)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    print("Registered sector scenes:", json.dumps({
        k: (len(v) if isinstance(v, list) else v) for k, v in res.items() if k in ("entries", "glbs", "total_masks", "landmarks_json")
    }))
    summary_path = os.path.join(BUILD_DIR, "cycle9_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "specs": [{
                "id": s["id"], "glb": s["glb"],
                "ok": s["report"].get("ok"),
                "size_mib": s["report"].get("size_mib"),
                "tris": s["report"].get("tris"),
                "road_hits": s["report"].get("road_hits"),
                "max_levitation": s["report"].get("max_levitation"),
                "wheel_sink": s["report"].get("wheel_sink"),
                "tree_instances": len(s["report"].get("tree_instances") or s["scene"].tree_instances or []),
            } for s in specs],
        }, f, indent=2)
    print("Saved summary:", summary_path)


if __name__ == "__main__":
    main()
