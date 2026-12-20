#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-017 -- Wilhelmshoeher Allee Mid-West (Tier 1 Hero, Vorderer Westen) Cycle 2 Builder.

Splits the sector into 6 disjoint sub-block GLBs (<= 3.45 MiB each):
  1. ks017_wehlheider_platz_nw    -- Wehlheider Platz cobble plaza, Einkaufsecke kiosk,
                                     AWO-Hort, NW blocks, boulevard curbs/rails/catenary.
  2. ks017_rudolphsplatz_sw       -- SW blocks (MIK, Wohn- und Aerztehaus, Herkulesschule),
                                     Kirchweg platforms, boulevard south side.
  3. ks017_allee_mitte_ne         -- Mid boulevard Gruenderzeit frontage (Erker, cornices,
                                     dormers, extended OSM shopfronts), school complex.
  4. ks017_gesundheitszentrum_ne  -- Gesundheitszentrum + AWO-Pflegeheim, forecourt paving,
                                     boulevard east, furniture & courtyard greenery.
  5. ks017_adventskirche_sw_se    -- Bespoke Adventskirche (stone nave, Gothic lancet tracery,
                                     recessed rose window, louvered belfry, railed churchyard),
                                     Rudolphsplatz / Goethestraße west, SW-SE blocks.
  6. ks017_fachgericht_se         -- Multi-wing Fachgerichtszentrum (true articulated polygon
                                     wings + light-well courtyards + portico), Goethestraße east.
"""
from __future__ import annotations

import math
import os
import sys

TOOLS_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools"
for _p in (
    TOOLS_DIR,
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from mapkit import MapScene, furniture_de
import mapkit.architecture as mka
import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk

SECTOR_ID = "KS-017"
GLB_DIR = os.path.join(ksh.ASSETS_DIR, "landmarks")

# Materials (strictly ASCII, safe names: RM_* for asphalt-flush rails/markings)
CUSTOM_MATS = {
    "RM_TramRailDE": ((0.075, 0.080, 0.085), 0.42, 0.72, 0.35),
    "RM_ZebraStripeDE": ((0.86, 0.87, 0.85), 0.74, 0.0, 0.18),
    "CatenaryMastDE": ((0.17, 0.19, 0.20), 0.52, 0.65, 0.30),
    "CatenaryWireDE": ((0.06, 0.065, 0.07), 0.50, 0.75, 0.30),
    "KioskAwningDE": ((0.14, 0.36, 0.20), 0.78, 0.0, 0.20),
    # Cycle 2 Kassel Gruenderzeit / civic trim & street palette (solid, zero texture cost)
    "StuccoCorniceDE": ((0.78, 0.73, 0.62), 0.86, 0.0, 0.18),
    "KasselOchreTrimDE": ((0.64, 0.50, 0.30), 0.85, 0.0, 0.20),
    "SandstoneTrimDE": ((0.69, 0.61, 0.47), 0.88, 0.0, 0.18),
    "ErkerStuccoDE": ((0.76, 0.69, 0.55), 0.84, 0.0, 0.20),
    "ChurchStoneTrimDE": ((0.54, 0.50, 0.43), 0.88, 0.0, 0.18),
    "LouverSlateDE": ((0.10, 0.11, 0.13), 0.60, 0.25, 0.30),
    "RailIronDE": ((0.055, 0.060, 0.065), 0.46, 0.72, 0.32),
    "TactileGuideDE": ((0.72, 0.63, 0.38), 0.82, 0.0, 0.22),
    "NVVBlueDE": ((0.045, 0.17, 0.44), 0.62, 0.10, 0.26),
    # Cycle 3: burgundy Raffstore exterior blinds on Kassel Gruenderzeit facades
    "BurgundyShutterDE": ((0.36, 0.075, 0.10), 0.72, 0.0, 0.22),
    "HeritageLanternGlassDE": ((0.78, 0.70, 0.50), 0.28, 0.05, 0.30),
    # Ceramic catenary / high-voltage insulators & track hardware
    "PorcelainInsulatorDE": ((0.80, 0.78, 0.72), 0.26, 0.0, 0.46),
    "BronzeHeritageDE": ((0.12, 0.13, 0.12), 0.48, 0.55, 0.30),
    # Cycle 4 solid materials (zero texture budget):
    "PlanterSoilDE": ((0.13, 0.085, 0.048), 0.96, 0.0, 0.08),
    "WeatheredStoneDE": ((0.47, 0.44, 0.37), 0.92, 0.0, 0.14),
    "ChurchRoofRidgeDE": ((0.11, 0.12, 0.14), 0.58, 0.28, 0.30),
}


# Shared crisp shop / stop signage atlas per GLB (Cycle 5: 512x512 baseline SOF0 JPEG,
# 8 full-width 512x64 cells per atlas; crisp 93% cell-height Noto font with taller 0.78 m
# fascias and aspect-clamped sign plates -> readable across the boulevard).
SIGN_ATLAS_W = 512
SIGN_ATLAS_H = 512
SIGN_ATLAS_ROWS = 8
SIGN_ATLAS_SLOTS_PER = 8
_SIGN_ATLAS_DEFS: dict[str, list[tuple[str, str, tuple, tuple, str, int]]] = {}
_STAINED_GLASS_PATH = None
_KS017_STVO_PATH = None


def _enable_fast_architecture() -> None:
    """Monkeypatch mapkit architecture emitters with lightweight equivalents BEFORE any building creation."""
    # Cycle 4 fix: mapkit._load_font only looks for DejaVu/Liberation paths, which are absent on this
    # host (falls back to PIL's tiny 8px bitmap font -> microscopic shop signs & StVO digits).
    # Point it at the installed Noto Sans Bold first so 512x64 fascia cells render at full legibility.
    import mapkit.core as _mkc
    from PIL import ImageFont as _IF
    _font_cache: dict[int, object] = {}

    def _load_font_bold(size, bold=True):
        key = int(size)
        if key not in _font_cache:
            paths = (
                "/usr/share/fonts/noto/NotoSans-Bold.ttf",
                "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf",
            ) if bold else (
                "/usr/share/fonts/noto/NotoSans-Regular.ttf",
                "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf",
            )
            fnt = None
            import os as _os
            for p in paths:
                if _os.path.exists(p):
                    try:
                        fnt = _IF.truetype(p, key)
                        break
                    except Exception:
                        pass
            if fnt is None:
                fnt = _mkc.__dict__.get("_ORIG_LOAD_FONT", lambda s: _IF.load_default())(size)
            _font_cache[key] = fnt
        return _font_cache[key]

    if "_ORIG_LOAD_FONT" not in _mkc.__dict__:
        _mkc._ORIG_LOAD_FONT = _mkc._load_font
    _mkc._load_font = _load_font_bold

    mka._emit_window_recessed = fast_recessed_window
    mka._emit_face_entry_portal = fast_entry_portal
    # Cycle 4: compact furniture & hedge emitters keep silhouettes/textures while cutting
    # ~8-15k redundant vertices per GLB (frees budget for 512px PBR maps & facade upgrades).
    furniture_de.add_german_park_bench = fast_park_bench
    furniture_de.add_nvv_stop_pylon = fast_nvv_pylon
    furniture_de.add_hex_concrete_planter = fast_hex_planter
    furniture_de.add_deutsche_post_box = fast_post_box
    furniture_de.add_stvo_bollard = fast_bollard
    furniture_de.add_glass_recycling_bank = fast_recycling_bank
    furniture_de.add_parking_meter_de = fast_parking_meter
    MapScene.add_hedge = add_hedge_fast
    MapScene.add_bus_shelter = fast_bus_shelter
    mka._emit_face_box = fast_emit_face_box


def _reg_mats(scene: MapScene) -> None:
    mb = scene.mat_bank
    for nm, (rgb, rough, met, sp) in CUSTOM_MATS.items():
        mb.register_solid_mat(nm, rgb, roughness=rough, metallic=met, spec=sp)
    # Cycle 3 roof & flat-roof palette correction:
    # warm weathered terracotta/brick-red clay tiles, medium blue-grey slate, pale light-grey gravel/bitumen flat membranes
    if "roof_clay_de" in mb._tex_specs:
        # Warm weathered terracotta / brick-red clay tiles (majority of Gruenderzeit gables)
        mb._tex_specs["roof_clay_de"]["tint"] = (1.34, 1.38, 1.66)
        mb._tex_specs["roof_clay_de"]["roughness"] = 0.84
    if "roof_slate_de" in mb._tex_specs:
        # Medium blue-grey slate (historic heroes & mansards)
        mb._tex_specs["roof_slate_de"]["tint"] = (0.73, 0.84, 1.04)
        mb._tex_specs["roof_slate_de"]["roughness"] = 0.72
    if "roof_metal_de" in mb._tex_specs:
        mb._tex_specs["roof_metal_de"]["tint"] = (0.82, 0.88, 0.96)
    if "concrete_conc" in mb._tex_specs:
        # Pale gravel / weathered light-grey bitumen membrane for flat commercial & institutional roofs
        mb._tex_specs["concrete_conc"]["tint"] = (2.07, 2.33, 2.68)
    if "stone_wall_de" in mb._tex_specs:
        # Sandstone blocks (church walls / courthouse portico) at 256px keeps crisp masonry
        # while saving ~130 KiB of texture budget per GLB vs 512px.
        mb._tex_specs["stone_wall_de"]["max_dim"] = 256
    # Granite-setts / cobble tram track bed decal strip (RM_* exempt from road_hits, strictly +0.012m over surface)
    mb._tex_specs["RM_TrackBedSettDE"] = {
        "diff": "cobblestone_03_diff.jpg",
        "nor": "cobblestone_03_nor.jpg",
        "rough": "cobblestone_03_rough.jpg",
        "tint": (1.24, 1.27, 1.31),
        "roughness": 0.86,
        "metallic": 0.0,
        "nor_strength": 0.85,
        "max_dim": 256,
    }
    # Shared furniture/prop materials (timber, post yellow, anthracite steel...) resolved once per scene;
    # only materials actually referenced by faces are embedded in the GLB.
    furniture_de._bind_furniture_materials(scene)
    # Compact crisp 512x256 StVO sign atlas (~7 KiB PNG) replacing mapkit's 1024x512 53 KiB atlas.
    stvo_path = ensure_stvo_atlas_512(mb.cache_dir)

    def _ks017_stvo_atlas():
        mb._proc_files["StvoSignsAtlasDE"] = stvo_path
        return stvo_path

    mb._ensure_stvo_sign_atlas = _ks017_stvo_atlas


def ensure_stvo_atlas_512(cache_dir: str) -> str:
    """Generate compact crisp 512x256 RGBA German StVO sign atlas (4x2 cells, same UV layout as mapkit)."""
    global _KS017_STVO_PATH
    path = os.path.join(cache_dir, "ks017_stvo_atlas_512.png")
    if _KS017_STVO_PATH == path and os.path.exists(path):
        return path
    from PIL import Image, ImageDraw
    import mapkit.core as _mkc
    import numpy as np

    W, H = 512, 256
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)

    def cell(i, j):
        return i * 128, j * 128

    # (0,0) Z205 Vorfahrt gewaehren
    x0, y0 = cell(0, 0)
    dr.polygon([(x0 + 9, y0 + 12), (x0 + 119, y0 + 12), (x0 + 64, y0 + 118)], fill=(210, 26, 26, 255))
    dr.polygon([(x0 + 32, y0 + 27), (x0 + 96, y0 + 27), (x0 + 64, y0 + 93)], fill=(246, 246, 244, 255))
    # (1,0) Z215 Kreisverkehr
    x0, y0 = cell(1, 0); cx, cy = x0 + 64, y0 + 64
    dr.ellipse([cx - 57, cy - 57, cx + 57, cy + 57], fill=(246, 246, 246, 255))
    dr.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], fill=(14, 74, 166, 255))
    dr.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], outline=(248, 248, 248, 255), width=8)
    for k in range(3):
        a1 = k * (math.tau / 3.0) + 0.35
        ax, ay = cx + math.cos(a1) * 41, cy + math.sin(a1) * 41
        tx, ty = -math.sin(a1), math.cos(a1)
        nx, ny = math.cos(a1), math.sin(a1)
        dr.polygon([(ax - tx * 12 + nx * 9, ay - ty * 12 + ny * 9),
                    (ax - tx * 12 - nx * 9, ay - ty * 12 - ny * 9), (ax + tx * 7, ay + ty * 7)], fill=(248, 248, 248, 255))
    # (2,0) Z274-30 Tempo 30
    x0, y0 = cell(2, 0); cx, cy = x0 + 64, y0 + 64
    dr.ellipse([cx - 57, cy - 57, cx + 57, cy + 57], fill=(210, 26, 26, 255))
    dr.ellipse([cx - 43, cy - 43, cx + 43, cy + 43], fill=(246, 246, 244, 255))
    font = _mkc._load_font(46); bb = dr.textbbox((0, 0), "30", font=font)
    dr.text((cx - (bb[2] - bb[0]) // 2 - bb[0], cy - (bb[3] - bb[1]) // 2 - bb[1]), "30", font=font, fill=(18, 18, 20, 255))
    # (3,0) Z283 Absolutes Haltverbot
    x0, y0 = cell(3, 0); cx, cy = x0 + 64, y0 + 64
    dr.ellipse([cx - 57, cy - 57, cx + 57, cy + 57], fill=(210, 26, 26, 255))
    dr.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=(14, 74, 166, 255))
    dr.line([(cx - 28, cy - 28), (cx + 28, cy + 28)], fill=(210, 26, 26, 255), width=12)
    dr.line([(cx + 28, cy - 28), (cx - 28, cy + 28)], fill=(210, 26, 26, 255), width=12)
    # (0,1) Z350 Fussgaengerueberweg
    x0, y0 = cell(0, 1)
    dr.rounded_rectangle([x0 + 10, y0 + 10, x0 + 118, y0 + 118], radius=8,
                         fill=(14, 74, 166, 255), outline=(246, 246, 244, 255), width=4)
    dr.polygon([(x0 + 64, y0 + 20), (x0 + 108, y0 + 103), (x0 + 20, y0 + 103)], fill=(246, 246, 244, 255))
    for zb in range(5):
        zx = x0 + 39 + zb * 11
        dr.rectangle([zx, y0 + 89, zx + 5, y0 + 99], fill=(20, 20, 22, 255))
    dr.ellipse([x0 + 59, y0 + 47, x0 + 69, y0 + 57], fill=(20, 20, 22, 255))
    dr.line([(x0 + 64, y0 + 59), (x0 + 64, y0 + 78)], fill=(20, 20, 22, 255), width=5)
    dr.line([(x0 + 64, y0 + 77), (x0 + 56, y0 + 94)], fill=(20, 20, 22, 255), width=4)
    dr.line([(x0 + 64, y0 + 77), (x0 + 72, y0 + 94)], fill=(20, 20, 22, 255), width=4)
    # (1,1) H Haltestelle
    x0, y0 = cell(1, 1); cx, cy = x0 + 64, y0 + 64
    dr.ellipse([cx - 57, cy - 57, cx + 57, cy + 57], fill=(22, 132, 52, 255))
    dr.ellipse([cx - 44, cy - 44, cx + 44, cy + 44], fill=(246, 196, 22, 255))
    font = _mkc._load_font(60); bb = dr.textbbox((0, 0), "H", font=font)
    dr.text((cx - (bb[2] - bb[0]) // 2 - bb[0], cy - (bb[3] - bb[1]) // 2 - bb[1]), "H", font=font, fill=(22, 110, 44, 255))
    # (2,1) Z101 Gefahrstelle
    x0, y0 = cell(2, 1)
    dr.polygon([(x0 + 64, y0 + 8), (x0 + 120, y0 + 114), (x0 + 8, y0 + 114)], fill=(210, 26, 26, 255))
    dr.polygon([(x0 + 64, y0 + 25), (x0 + 104, y0 + 103), (x0 + 24, y0 + 103)], fill=(246, 246, 244, 255))
    dr.rectangle([x0 + 59, y0 + 48, x0 + 69, y0 + 78], fill=(20, 20, 22, 255))
    dr.ellipse([x0 + 59, y0 + 84, x0 + 69, y0 + 94], fill=(20, 20, 22, 255))
    # (3,1) Z286 eingeschraenktes Haltverbot
    x0, y0 = cell(3, 1); cx, cy = x0 + 64, y0 + 64
    dr.ellipse([cx - 57, cy - 57, cx + 57, cy + 57], fill=(210, 26, 26, 255))
    dr.ellipse([cx - 43, cy - 43, cx + 43, cy + 43], fill=(14, 74, 166, 255))
    dr.line([(cx - 28, cy - 28), (cx + 28, cy + 28)], fill=(210, 26, 26, 255), width=12)
    a = np.asarray(im).copy()
    mask = a[..., 3] >= 128
    a[..., 3] = np.where(mask, 255, 0).astype(np.uint8)
    a[~mask, :3] = 0
    Image.fromarray(a, "RGBA").save(path, format="PNG", optimize=True, compress_level=9)
    _KS017_STVO_PATH = path
    return path


def sign_atlas_register(scene: MapScene, key: str, text: str, bg=(36, 44, 52), fg=(244, 242, 236)) -> None:
    arr = _SIGN_ATLAS_DEFS.setdefault(scene.name, [])
    if any(row[0] == key for row in arr):
        return
    if len(arr) >= SIGN_ATLAS_SLOTS_PER * 2:
        print(f"WARN sign atlas full in {scene.name}: skipping {key}", flush=True)
        return
    idx = len(arr)
    atlas_i = idx // SIGN_ATLAS_SLOTS_PER
    slot = idx % SIGN_ATLAS_SLOTS_PER
    mat_name = "ShopSign_AtlasDE" if atlas_i == 0 else f"ShopSign_Atlas{atlas_i + 1}DE"
    arr.append((key, text, tuple(int(c) for c in bg), tuple(int(c) for c in fg), mat_name, slot))


def sign_atlas_lookup(scene: MapScene, key: str):
    """Return (material_name, uv_rect) for a registered sign (512x64 full-width crisp cell)."""
    arr = _SIGN_ATLAS_DEFS.get(scene.name, [])
    for row in arr:
        if row[0] == key:
            _k, _t, _bg, _fg, mat_name, slot = row
            v_top = 1.0 - slot / float(SIGN_ATLAS_ROWS)
            v_bot = 1.0 - (slot + 1) / float(SIGN_ATLAS_ROWS)
            return mat_name, (0.0, v_bot, 1.0, v_top)
    return "ShopSign_AtlasDE", (0.0, 0.0, 1.0, 1.0 / float(SIGN_ATLAS_ROWS))


def sign_atlas_uv(scene: MapScene, key: str) -> tuple[float, float, float, float]:
    return sign_atlas_lookup(scene, key)[1]


def sign_atlas_finalize(scene: MapScene) -> None:
    """Render the shared baseline SOF0 JPEG signage atlas(es) for this sub-block and register them."""
    arr = _SIGN_ATLAS_DEFS.get(scene.name, [])
    if not arr:
        return
    from PIL import Image, ImageDraw
    import mapkit.core as _mkc
    H = SIGN_ATLAS_H
    cell_h = H // SIGN_ATLAS_ROWS
    by_mat: dict[str, list[tuple]] = {}
    for row in arr:
        by_mat.setdefault(row[4], []).append(row)
    for mat_name, rows in by_mat.items():
        W = SIGN_ATLAS_W
        im = Image.new("RGB", (W, H), (22, 26, 32))
        dr = ImageDraw.Draw(im)
        for (_key, text, bg, fg, _mn, slot) in rows:
            y0 = slot * cell_h
            dr.rectangle([0, y0, W - 1, y0 + cell_h - 1], fill=bg)
            dr.rectangle([2, y0 + 2, W - 3, y0 + cell_h - 3], outline=fg, width=2)
            # subtle inner dark trim line for crisp fascia border
            dr.rectangle([5, y0 + 5, W - 6, y0 + cell_h - 6], outline=tuple(int(c * 0.45) for c in bg), width=1)
            is_stop = str(_key).startswith("STOP_")
            # Cycle 5: fill ~93% of the 64 px cell height with Noto Sans Bold for crisp large lettering.
            fsize = int(cell_h * 0.93)
            font = _mkc._load_font(fsize)
            bb = dr.textbbox((0, 0), text, font=font)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            max_w = (W - 22) if not is_stop else int((W - 16) / 2.1)
            while (tw > max_w or th > cell_h - 8) and fsize > 12:
                fsize -= 1
                font = _mkc._load_font(fsize)
                bb = dr.textbbox((0, 0), text, font=font)
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if is_stop:
                # Stop mast fascia quad is 1.92 x 0.42 m (~4.6:1): pre-stretch text ~2.1x horizontally.
                tmp = Image.new("RGBA", (tw + 8, th + 8), (0, 0, 0, 0))
                dd = ImageDraw.Draw(tmp)
                dd.text((4 - bb[0], 4 - bb[1]), text, font=font, fill=tuple(fg) + (255,))
                tmp = tmp.resize((min(W - 10, int(tmp.width * 2.1)), tmp.height), Image.LANCZOS)
                im.paste(tmp, ((W - tmp.width) // 2, y0 + (cell_h - tmp.height) // 2), tmp)
            else:
                dr.text(((W - tw) // 2 - bb[0], y0 + (cell_h - th) // 2 - bb[1]), text, font=font, fill=fg)
        suffix = "" if mat_name == "ShopSign_AtlasDE" else "_" + mat_name.replace("ShopSign_", "")
        path = os.path.join(scene.mat_bank.cache_dir, f"ks017_signs_atlas_{scene.name}{suffix}.jpg")
        _mkc._save_baseline_jpeg(im, path, quality=84)
        scene.mat_bank._proc_files[mat_name] = path


def ensure_stained_glass_tex(scene: MapScene) -> str:
    """Generate a crisp 512x512 leaded Gothic stained-glass texture (cobalt/ruby/amber/emerald panes) once."""
    global _STAINED_GLASS_PATH
    key = "ShopSign_ChurchStainedGlassDE"
    path = os.path.join(scene.mat_bank.cache_dir, "ks017_church_stained_glass.jpg")
    if _STAINED_GLASS_PATH is None or not os.path.exists(path):
        from PIL import Image, ImageDraw
        import numpy as np
        import mapkit.core as _mkc
        W = H = 512
        im = Image.new("RGB", (W, H), (14, 14, 20))
        dr = ImageDraw.Draw(im)
        palette = [
            (28, 64, 148),   # cobalt blue
            (154, 30, 50),   # ruby red
            (214, 156, 44),  # amber gold
            (32, 114, 82),   # emerald
            (98, 50, 124),   # violet
            (216, 190, 96),  # pale gold
            (44, 102, 164),  # sky blue
            (176, 66, 42),   # warm terracotta red
        ]
        # 8x8 Gothic leaded quarry panes with diagonal medallions
        cell = W // 8
        for r in range(8):
            for c in range(8):
                x0, y0 = c * cell, r * cell
                col = palette[(c * 3 + r * 5 + (c * r) % 3) % len(palette)]
                hi = tuple(min(255, int(v * 1.24 + 16)) for v in col)
                dr.rectangle([x0 + 3, y0 + 3, x0 + cell - 4, y0 + cell - 4], fill=col)
                # Luminous diagonal glass sheen inside each pane
                dr.polygon(
                    [(x0 + 7, y0 + 9), (x0 + cell - 10, y0 + 9), (x0 + 9, y0 + cell - 10), (x0 + 7, y0 + cell - 10)],
                    fill=hi,
                )
                # Inner diamond lead came
                cx, cy = x0 + cell // 2, y0 + cell // 2
                r2 = cell // 3
                dr.polygon([(cx, cy - r2), (cx + r2, cy), (cx, cy + r2), (cx - r2, cy)], fill=palette[(c + r * 2 + 4) % len(palette)])
                dr.line([(cx, cy - r2), (cx + r2, cy), (cx, cy + r2), (cx - r2, cy), (cx, cy - r2)], fill=(12, 12, 18), width=3)
        # Subtle vertical leaded glass texture grain
        arr = np.asarray(im, dtype=np.float32)
        yy = np.linspace(0.0, 1.0, H)[:, None]
        arr *= (0.94 + 0.10 * yy[:, :, None])
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
        _mkc._save_baseline_jpeg(im, path, quality=88)
        _STAINED_GLASS_PATH = path
    scene.mat_bank._proc_files[key] = path
    return key


def _z_allee(x: float) -> float:
    """Boulevard centerline z(x) fitted to FSB tram rails across KS-017."""
    pts = [(4250.0, -6698.6), (4456.0, -6683.8), (4950.0, -6648.5)]
    if x <= pts[0][0]:
        return pts[0][1]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return z0 + t * (z1 - z0)
    return pts[-1][1]


def wbox(scene: MapScene, wx0, wy0, wz0, wx1, wy1, wz1, mat_name, uv_scale=None, skip_bottom=True, skip_top=False):
    """World-space axis-aligned box converted to Blender local coords."""
    p0 = scene.to_local(min(wx0, wx1), min(wy0, wy1), min(wz0, wz1))
    p1 = scene.to_local(max(wx0, wx1), max(wy0, wy1), max(wz0, wz1))
    lx0, lx1 = sorted((p0[0], p1[0]))
    ly0, ly1 = sorted((p0[1], p1[1]))
    lz0, lz1 = sorted((p0[2], p1[2]))
    if skip_top:
        # emit only the 5 non-top faces (saves hidden caps on rail/wall overlaps)
        u0 = 0.5 if uv_scale is None else float(uv_scale)
        def q(pts, uw, vh):
            idxs = [scene.mesh.add_vert(*p) for p in pts]
            scene.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)], smooth=False)
        dx, dy, dz = (lx1 - lx0) * u0, (ly1 - ly0) * u0, (lz1 - lz0) * u0
        if not skip_bottom:
            q(((lx0, ly0, lz0), (lx1, ly0, lz0), (lx1, ly1, lz0), (lx0, ly1, lz0)), dx, dy)
        q(((lx0, ly0, lz0), (lx1, ly0, lz0), (lx1, ly0, lz1), (lx0, ly0, lz1)), dx, dz)  # -Y
        q(((lx1, ly1, lz0), (lx0, ly1, lz0), (lx0, ly1, lz1), (lx1, ly1, lz1)), dx, dz)  # +Y
        q(((lx0, ly1, lz0), (lx0, ly0, lz0), (lx0, ly0, lz1), (lx0, ly1, lz1)), dy, dz)  # -X
        q(((lx1, ly0, lz0), (lx1, ly1, lz0), (lx1, ly1, lz1), (lx1, ly0, lz1)), dy, dz)  # +X
        return
    scene.mesh.add_box_world((lx0, ly0, lz0), (lx1, ly1, lz1), mat_name, uv_scale=uv_scale, skip_bottom=skip_bottom)


def wcylinder(scene: MapScene, wx, wz, wy0, wy1, radius, mat_name, segs=12, cap_top=True):
    lx, ly, lz0 = scene.to_local(wx, wy0, wz)
    _, _, lz1 = scene.to_local(wx, wy1, wz)
    scene.mesh.add_cylinder_world(lx, ly, min(lz0, lz1), max(lz0, lz1), radius, mat_name, segs=segs, cap_top=cap_top)


def _prop_basis(yaw_deg: float):
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    # World directions of prop-local +X, +Y, +Z (matches mapkit.props._xform_point)
    return c, s, (c, 0.0, -s), (-s, 0.0, -c), (0.0, 1.0, 0.0)


def _plocal_poly(scene: MapScene, wx, wz, base_y, yaw, pts_l, normal_l, mat, uvs=None, smooth=False, uv_scale=None):
    """Emit an arbitrary local-frame polygon (prop frame) at world placement (wx,wz,base_y,yaw)."""
    import mapkit.props as _mprops
    ws = [_mprops._xform_point(wx, wz, base_y, yaw, p[0], p[1], p[2]) for p in pts_l]
    ls = [scene.to_local(*p) for p in ws]
    # prop local (x, y=front/south, z=up) maps to Blender-local (x, -y, z) at yaw=0
    n_l = (normal_l[0], -normal_l[1], normal_l[2])
    a, b, cc, dd = ls[0], ls[1], ls[2], ls[3] if len(ls) > 3 else (ls[0], ls[1], ls[2], ls[2])
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (cc[0] - a[0], cc[1] - a[1], cc[2] - a[2])
    fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
    if fn[0] * n_l[0] + fn[1] * n_l[1] + fn[2] * n_l[2] < 0.0:
        ls = [ls[0]] + ls[:0:-1]
        if uvs is not None:
            uvs = [uvs[0]] + list(uvs[:0:-1])
    if uvs is None:
        s = (1.0 / float(scene.mesh.uv_meters)) if uv_scale is None else float(uv_scale)
        eu = math.sqrt((ls[1][0] - ls[0][0]) ** 2 + (ls[1][1] - ls[0][1]) ** 2 + (ls[1][2] - ls[0][2]) ** 2) * s
        if len(ls) == 4:
            ev = math.sqrt((ls[3][0] - ls[0][0]) ** 2 + (ls[3][1] - ls[0][1]) ** 2 + (ls[3][2] - ls[0][2]) ** 2) * s
            uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
        else:
            ev = math.sqrt((ls[2][0] - ls[0][0]) ** 2 + (ls[2][1] - ls[0][1]) ** 2 + (ls[2][2] - ls[0][2]) ** 2) * s
            uvs = [(0.0, 0.0), (eu, 0.0), (0.0, ev)]
    idxs = [scene.mesh.add_vert(*p) for p in ls]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def _pbox(scene: MapScene, wx, wz, base_y, yaw, x0, x1, y0, y1, z0, z1, mat, skip_bottom=True, skip_top=False, skip_front=False, skip_back=False, skip_ends=False, uv_scale=0.5, smooth=False):
    """Compact oriented box in prop-local frame, emitting only visible faces (default 5, skip bottom)."""
    def quad(pts_l, normal_l):
        _plocal_poly(scene, wx, wz, base_y, yaw, pts_l, normal_l, mat, smooth=smooth, uv_scale=uv_scale)

    if not skip_top:
        quad([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0.0, 0.0, 1.0))
    if not skip_bottom:
        quad([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0.0, 0.0, -1.0))
    if not skip_front:
        quad([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0.0, 1.0, 0.0))
    if not skip_back:
        quad([(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)], (0.0, -1.0, 0.0))
    if not skip_ends:
        quad([(x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)], (1.0, 0.0, 0.0))
        quad([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1.0, 0.0, 0.0))


# ==============================================================================
# Compact furniture & hedge emitters (Cycle 4: same look, ~1/4-1/8 vertices)
# ==============================================================================

def fast_park_bench(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, length=1.80, add_collider=True, name=None, **kwargs):
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    L = float(length)
    hl = L * 0.5
    yaw_f = float(yaw)
    # concrete footing slab (grounded, slightly buried)
    _pbox(scene, wx, wz, base_y, yaw_f, -hl + 0.10, hl - 0.10, -0.26, 0.28, -0.12, 0.035, "concrete_conc", skip_top=False)
    # galvanized side frames (legs + upright back support)
    for fx in (-hl + 0.22, hl - 0.22):
        _pbox(scene, wx, wz, base_y, yaw_f, fx - 0.03, fx + 0.03, -0.20, 0.22, 0.03, 0.43, "GalvSteelDE", skip_bottom=True, skip_ends=True)
        _pbox(scene, wx, wz, base_y, yaw_f, fx - 0.03, fx + 0.03, -0.29, -0.23, 0.43, 0.86, "GalvSteelDE", skip_bottom=True, skip_ends=True)
        # armrest bar
        _pbox(scene, wx, wz, base_y, yaw_f, fx - 0.035, fx + 0.035, -0.30, 0.24, 0.63, 0.675, "GalvSteelDE", skip_bottom=True, skip_ends=True)
    # two warm timber seat slats (front + rear) and three backrest slats
    _pbox(scene, wx, wz, base_y, yaw_f, -hl + 0.13, hl - 0.13, 0.0, 0.26, 0.42, 0.468, "FurnDE_Timber", skip_bottom=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -hl + 0.13, hl - 0.13, -0.22, -0.025, 0.42, 0.468, "FurnDE_Timber", skip_bottom=True)
    for z_b in (0.56, 0.68, 0.80):
        _pbox(scene, wx, wz, base_y, yaw_f, -hl + 0.13, hl - 0.13, -0.325, -0.265, z_b, z_b + 0.085, "FurnDE_Timber", skip_bottom=True, skip_ends=True)
    furniture_de._register_prop(scene, wx, wz, base_y, "german_park_bench", L, 0.62, 0.88, yaw_f, add_collider=add_collider)
    return {"kind": "german_park_bench", "base_y": base_y, "height": 0.88}


def fast_hex_planter(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, radius=0.78, height=0.60, with_shrub=True, seed=42, add_collider=True, name=None, **kwargs):
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    R = float(radius)
    H = float(height)
    if not _rect_clear(scene, wx, wz, R * 0.82, R * 0.82):
        return None
    yaw_f = float(yaw)
    phase = math.radians(30.0)
    r_bot, r_mid, r_top, r_in = R * 0.74, R * 0.97, R, R * 0.84
    z_foot, z_rim0, z_top, z_in = 0.04, H - 0.09, H, H - 0.16
    # Rings (bottom -> chamfer -> rim) in prop-local coords
    def ring(r, z):
        return [(math.cos(phase + k * math.pi / 3.0) * r, math.sin(phase + k * math.pi / 3.0) * r, z) for k in range(6)]
    rings = [ring(r_bot, 0.0), ring(r_mid, z_rim0), ring(r_top, z_top)]
    for ra, rb in zip(rings, rings[1:]):
        for k in range(6):
            kn = (k + 1) % 6
            a, b, c, d = ra[k], ra[kn], rb[kn], rb[k]
            nrm = ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, 0.0)
            _plocal_poly(scene, wx, wz, base_y, yaw_f, [a, b, c, d], nrm, "concrete_conc")
    # top rim ring
    r_rim_in = ring(r_top, z_top)
    r_in_ring = ring(r_in, z_top)
    for k in range(6):
        kn = (k + 1) % 6
        _plocal_poly(scene, wx, wz, base_y, yaw_f, [r_rim_in[k], r_rim_in[kn], r_in_ring[kn], r_in_ring[k]], (0, 0, 1), "concrete_conc")
    # inner bowl wall
    r_bowl = ring(r_in, z_in)
    for k in range(6):
        kn = (k + 1) % 6
        _plocal_poly(scene, wx, wz, base_y, yaw_f, [r_in_ring[k], r_in_ring[kn], r_bowl[kn], r_bowl[k]], (-(r_in_ring[k][0] + r_in_ring[kn][0]) * 0.5, -(r_in_ring[k][1] + r_in_ring[kn][1]) * 0.5, 0.0), "concrete_conc")
    # soil disc
    ctr = (0.0, 0.0, z_in + 0.02)
    for k in range(6):
        kn = (k + 1) % 6
        _plocal_poly(scene, wx, wz, base_y, yaw_f, [ctr, r_bowl[k], r_bowl[kn]], (0, 0, 1), "PlanterSoilDE", uvs=[(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)])
    if with_shrub:
        # crossed alpha-mask shrub cards (6 cards -> full rounded silhouette)
        import random as _rnd
        rng = _rnd.Random(int(seed))
        c_loc = scene.to_local(wx, base_y + z_in + 0.22, wz)
        rad_yaw = math.radians(yaw_f)
        for k in range(6):
            ang = k * math.pi / 6.0 + rng.uniform(-0.2, 0.2)
            ca, sa = math.cos(ang), math.sin(ang)
            u_w = (ca, 0.0, -sa)
            v_w = (-sa * 0.35, 0.94, -ca * 0.35)
            u_l = (u_w[0], -u_w[2], u_w[1])
            v_l = (v_w[0], -v_w[2], v_w[1])
            off_l = (math.cos(k * math.tau / 6.0) * R * 0.18, math.sin(k * math.tau / 6.0) * R * 0.18, 0.0)
            cc = (c_loc[0] + off_l[0], c_loc[1] + off_l[1], c_loc[2] + off_l[2])
            scene.add_foliage_card(cc, u_l, v_l, 0.36, 0.22, mat_name="BotanicalLeafMaskDE")
    furniture_de._register_prop(scene, wx, wz, base_y, "hex_concrete_planter", R * 1.6, R * 1.6, H + (0.40 if with_shrub else 0.0), yaw_f, add_collider=add_collider)
    return {"kind": "hex_concrete_planter", "base_y": base_y, "height": H + (0.40 if with_shrub else 0.0)}


def fast_post_box(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, mount="pedestal", add_collider=True, name=None, **kwargs):
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    yaw_f = float(yaw)
    # dark pedestal foot
    _pbox(scene, wx, wz, base_y, yaw_f, -0.20, 0.20, -0.17, 0.18, -0.08, 0.18, "FurnDE_AnthraciteSteel", skip_bottom=True)
    # yellow letter box body
    _pbox(scene, wx, wz, base_y, yaw_f, -0.27, 0.27, -0.17, 0.21, 0.18, 1.08, "FurnDE_PostYellow", skip_bottom=True)
    # bevelled anthracite rain hood
    _pbox(scene, wx, wz, base_y, yaw_f, -0.295, 0.295, -0.19, 0.25, 1.08, 1.145, "FurnDE_AnthraciteSteel", skip_bottom=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.24, 0.24, -0.14, 0.22, 1.145, 1.20, "FurnDE_PostYellow", skip_bottom=True)
    # dark mail slot lip + recessed slot
    _pbox(scene, wx, wz, base_y, yaw_f, -0.215, 0.215, 0.205, 0.235, 0.80, 0.855, "FurnDE_AnthraciteSteel", skip_bottom=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.185, 0.185, 0.215, 0.232, 0.812, 0.843, "FurnDE_RubberBlack", skip_bottom=True, skip_ends=True)
    # raised door panel seam (thin dark strip outline)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.225, 0.225, 0.21, 0.222, 0.24, 0.30, "FurnDE_AnthraciteSteel", skip_bottom=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.225, 0.225, 0.21, 0.222, 0.72, 0.76, "FurnDE_AnthraciteSteel", skip_bottom=True, skip_ends=True)
    # Posthorn decal + white Leerung plate on front (+Y local)
    import mapkit.props as _mprops
    P = lambda lx, ly, lz: _mprops._xform_point(wx, wz, base_y, yaw_f, lx, ly, lz)
    front_n = _prop_basis(yaw_f)[3]
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(0.16, 0.224, 0.38), P(-0.16, 0.224, 0.38), P(-0.16, 0.224, 0.66), P(0.16, 0.224, 0.66)],
                 (0, 1, 0), "FurnDE_PostHorn", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(0.15, 0.224, 0.90), P(-0.15, 0.224, 0.90), P(-0.15, 0.224, 0.985), P(0.15, 0.224, 0.985)],
                 (0, 1, 0), "FurnDE_PostLeerung", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    furniture_de._register_prop(scene, wx, wz, base_y, "deutsche_post_box", 0.62, 0.52, 1.20, yaw_f, add_collider=add_collider)
    return {"kind": "deutsche_post_box", "base_y": base_y, "height": 1.20}


def fast_bollard(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, style="drop_post", height=0.95, add_collider=True, name=None, **kwargs):
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    if not _rect_clear(scene, wx, wz, 0.18, 0.18):
        return None
    H = float(height)
    st = str(style).lower()
    wcylinder(scene, wx, wz, base_y - 0.04, base_y + 0.035, 0.095, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
    if st in ("urban_bollard", "bollard", "urban", "anthracite"):
        wcylinder(scene, wx, wz, base_y + 0.03, base_y + H, 0.065, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
        wcylinder(scene, wx, wz, base_y + H - 0.24, base_y + H - 0.16, 0.068, "FurnDE_WhiteReflective", segs=6, cap_top=False)
    else:
        wcylinder(scene, wx, wz, base_y + 0.03, base_y + H, 0.056, "FurnDE_WhiteReflective", segs=6, cap_top=True)
        for zr in (0.46, 0.68):
            wcylinder(scene, wx, wz, base_y + zr, base_y + zr + 0.11, 0.060, "FurnDE_RedReflective", segs=6, cap_top=False)
    furniture_de._register_prop(scene, wx, wz, base_y, "stvo_bollard", 0.22, 0.22, H, yaw, add_collider=add_collider)
    return {"kind": "stvo_bollard", "base_y": base_y, "height": H}


def fast_nvv_pylon(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, with_timetable=True, with_bin=True, add_collider=True, name=None, **kwargs):
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    yaw_f = float(yaw)
    wcylinder(scene, wx, wz, base_y - 0.04, base_y + 0.055, 0.135, "concrete_conc", segs=6, cap_top=True)
    wcylinder(scene, wx, wz, base_y + 0.055, base_y + 3.54, 0.044, "GalvSteelDE", segs=6, cap_top=True)
    # octagonal H Haltestelle sign facing +Y local
    import mapkit.props as _mprops
    P = lambda lx, ly, lz: _mprops._xform_point(wx, wz, base_y, yaw_f, lx, ly, lz)
    rs, zs, ys = 0.30, 3.02, 0.066
    ring = [(math.cos(math.tau * k / 8.0) * rs, math.sin(math.tau * k / 8.0) * rs) for k in range(8)]
    for k in range(8):
        kn = (k + 1) % 8
        xa, za = ring[k]; xb, zb = ring[kn]
        uvs = [(0.5 - 0.0 / (2 * rs), 0.5 + 0.0 / (2 * rs)),
               (0.5 - xa / (2 * rs), 0.5 + za / (2 * rs)),
               (0.5 - xb / (2 * rs), 0.5 + zb / (2 * rs))]
        _plocal_poly(scene, wx, wz, base_y, yaw_f,
                     [P(0.0, ys + 0.004, zs), P(xa, ys + 0.004, zs + za), P(xb, ys + 0.004, zs + zb)],
                     (0, 1, 0), "FurnDE_HSign", uvs=uvs)
        _plocal_poly(scene, wx, wz, base_y, yaw_f,
                     [P(0.0, ys - 0.010, zs), P(xb, ys - 0.010, zs + zb), P(xa, ys - 0.010, zs + za)],
                     (0, -1, 0), "SignBackDE", uvs=[(0.5, 0.5), (0.5, 0.5), (0.5, 0.5)])
    # mounting brackets
    _pbox(scene, wx, wz, base_y, yaw_f, -0.06, 0.06, -0.04, 0.06, zs - 0.10, zs - 0.04, "FurnDE_AnthraciteSteel", skip_bottom=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.06, 0.06, -0.04, 0.06, zs + 0.04, zs + 0.10, "FurnDE_AnthraciteSteel", skip_bottom=True, skip_ends=True)
    # route sub-plate + timetable vitrine + rain hood
    _pbox(scene, wx, wz, base_y, yaw_f, -0.265, 0.265, 0.04, 0.075, 2.485, 2.635, "FurnDE_AnthraciteSteel", skip_bottom=True)
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(0.25, 0.079, 2.50), P(-0.25, 0.079, 2.50), P(-0.25, 0.079, 2.62), P(0.25, 0.079, 2.62)],
                 (0, 1, 0), "FurnDE_NVV_SubSign", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if with_timetable:
        _pbox(scene, wx, wz, base_y, yaw_f, -0.28, 0.28, 0.05, 0.102, 1.12, 1.98, "FurnDE_AnthraciteSteel", skip_bottom=True, skip_back=True)
        _plocal_poly(scene, wx, wz, base_y, yaw_f,
                     [P(0.24, 0.105, 1.18), P(-0.24, 0.105, 1.18), P(-0.24, 0.105, 1.92), P(0.24, 0.105, 1.92)],
                     (0, 1, 0), "FurnDE_NVV_Timetable", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        _pbox(scene, wx, wz, base_y, yaw_f, -0.30, 0.30, 0.02, 0.13, 1.98, 2.01, "FurnDE_AnthraciteSteel", skip_bottom=True)
    if with_bin:
        lx_b, lz_b = 0.0, 0.155 + 0.30  # small local offset toward front (+Y)
        wcylinder(scene, wx - math.sin(math.radians(yaw_f)) * 0.15, wz - math.cos(math.radians(yaw_f)) * 0.15,
                  base_y + 0.56, base_y + 0.90, 0.115, "FurnDE_AnthraciteSteel", segs=6, cap_top=False)
        wcylinder(scene, wx - math.sin(math.radians(yaw_f)) * 0.15, wz - math.cos(math.radians(yaw_f)) * 0.15,
                  base_y + 0.90, base_y + 0.955, 0.14, "RedSteelDE", segs=6, cap_top=True)
    furniture_de._register_prop(scene, wx, wz, base_y, "nvv_stop_pylon", 0.56, 0.38, 3.56, yaw_f, add_collider=add_collider)
    return {"kind": "nvv_stop_pylon", "base_y": base_y, "height": 3.56}


def fast_recycling_bank(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, bins=("weiss", "braun", "gruen"), add_collider=True, name=None, **kwargs):
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    if not _rect_clear(scene, wx, wz, 1.75, 0.62):
        return None
    yaw_f = float(yaw)
    bin_list = list(bins)
    n = len(bin_list)
    pitch = 1.16
    length = n * pitch + 0.24
    import mapkit.props as _mprops
    P = lambda lx, ly, lz: _mprops._xform_point(wx, wz, base_y, yaw_f, lx, ly, lz)
    # concrete pad
    _pbox(scene, wx, wz, base_y, yaw_f, -length * 0.5, length * 0.5, -0.56, 0.56, -0.08, 0.045, "concrete_conc", skip_bottom=True)
    mats = {"weiss": "FurnDE_GlassWhite", "braun": "FurnDE_GlassBrown", "gruen": "FurnDE_GlassGreen"}
    segs = 6
    for i, bt in enumerate(bin_list):
        cx = -length * 0.5 + 0.12 + (i + 0.5) * pitch
        mat = mats.get(bt, "FurnDE_GlassWhite")
        # low-poly dome rings from base z=0.045 up to apex z=0.96
        levels = [(0.52, 0.045), (0.505, 0.30), (0.44, 0.55), (0.32, 0.76), (0.16, 0.90)]
        rings = []
        for r, z in levels:
            rings.append([(cx + math.cos(math.tau * k / segs) * r, math.sin(math.tau * k / segs) * r, z) for k in range(segs)])
        for ra, rb in zip(rings, rings[1:]):
            for k in range(segs):
                kn = (k + 1) % segs
                mid = ((ra[k][0] + ra[kn][0]) * 0.5, (ra[k][1] + ra[kn][1]) * 0.5, (ra[k][2] + rb[k][2]) * 0.5)
                nrm = ((mid[0] - cx) * 0.4, mid[1], (mid[2] - 0.15) * 1.2)
                _plocal_poly(scene, wx, wz, base_y, yaw_f, [ra[k], ra[kn], rb[kn], rb[k]], nrm, mat)
        apex = (cx, 0.0, 0.96)
        for k in range(segs):
            kn = (k + 1) % segs
            _plocal_poly(scene, wx, wz, base_y, yaw_f, [apex, rings[-1][k], rings[-1][kn]], (0, 0, 1), mat)
        # dark circular drop opening on front (+Y) side
        cy_o = 0.44 * 0.72
        oz = 0.45
        r_o = 0.115
        ring_o = [(cx + math.cos(math.tau * k / 8) * r_o, cy_o + 0.03, oz + math.sin(math.tau * k / 8) * r_o) for k in range(8)]
        for k in range(8):
            kn = (k + 1) % 8
            _plocal_poly(scene, wx, wz, base_y, yaw_f, [(cx, cy_o + 0.035, oz), ring_o[k], ring_o[kn]], (0, 1, 0), "FurnDE_AnthraciteSteel", uvs=[(0.5, 0.5), (0.1, 0.1), (0.9, 0.1)])
    furniture_de._register_prop(scene, wx, wz, base_y, "glass_recycling_bank", length, 1.14, 0.98, yaw_f, add_collider=add_collider)
    return {"kind": "glass_recycling_bank", "base_y": base_y, "height": 0.98}


def fast_emit_face_box(scene, frame, u0, u1, y0, y1, d0, d1, mat_name, uv_scale=None):
    """Compact oriented facade box: 1-5 quads (omits wall-buried back, tiny side slivers & ends)."""
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    if d1 < d0:
        d0, d1 = d1, d0
    u0 = float(u0); u1 = float(u1); y0 = float(y0); y1 = float(y1); d0 = float(d0); d1 = float(d1)
    uv_m = float(scene.mesh.uv_meters) if uv_scale is None else float(uv_scale)
    du_m = u1 - u0
    dh_m = y1 - y0
    dd_m = d1 - d0
    du = du_m / uv_m
    dd = dd_m / uv_m
    dh = dh_m / uv_m

    def quad(pts_w, expect_w, uw, vh):
        # orient via world-space outward normal check
        a_w, b_w, c_w = pts_w[0], pts_w[1], pts_w[2]
        e1 = (b_w[0] - a_w[0], b_w[1] - a_w[1], b_w[2] - a_w[2])
        e2 = (c_w[0] - a_w[0], c_w[1] - a_w[1], c_w[2] - a_w[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        uvs = [(0.0, 0.0), (uw, 0.0), (uw, vh), (0.0, vh)]
        if nx * expect_w[0] + ny * expect_w[1] + nz * expect_w[2] < 0.0:
            pts_w = [pts_w[0], pts_w[3], pts_w[2], pts_w[1]]
            uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
        ls = [scene.to_local(*p) for p in pts_w]
        idxs = [scene.mesh.add_vert(*p) for p in ls]
        scene.mesh.add_face(idxs, mat_name, uvs=uvs, smooth=False)

    nx, nz = frame["nx"], frame["nz"]
    ux, uz = frame["ux"], frame["uz"]
    # +outward front face (d1)
    quad([mka._face_pt(frame, u0, y0, d1), mka._face_pt(frame, u1, y0, d1),
          mka._face_pt(frame, u1, y1, d1), mka._face_pt(frame, u0, y1, d1)], (nx, 0.0, nz), du, dh)
    # back face only when clearly detached from wall plane (Cycle 5: d0 > 0.055)
    if d0 > 0.055:
        quad([mka._face_pt(frame, u0, y0, d0), mka._face_pt(frame, u1, y0, d0),
              mka._face_pt(frame, u1, y1, d0), mka._face_pt(frame, u0, y1, d0)], (-nx, 0.0, -nz), du, dh)
    # top & bottom ledges (skip top/bottom slivers on tiny cross-section vertical bars)
    if not (du_m < 0.13 and dd_m < 0.13 and dh_m > 0.40):
        quad([mka._face_pt(frame, u0, y1, d0), mka._face_pt(frame, u1, y1, d0),
              mka._face_pt(frame, u1, y1, d1), mka._face_pt(frame, u0, y1, d1)], (0.0, 1.0, 0.0), du, dd)
        quad([mka._face_pt(frame, u0, y0, d0), mka._face_pt(frame, u1, y0, d0),
              mka._face_pt(frame, u1, y0, d1), mka._face_pt(frame, u0, y0, d1)], (0.0, -1.0, 0.0), du, dd)
    # side caps only for clearly deep boxes with non-sliver cross-section
    if dd_m > 0.045 and not (min(du_m, dh_m) < 0.16 and dd_m < 0.16):
        quad([mka._face_pt(frame, u1, y0, d0), mka._face_pt(frame, u1, y0, d1),
              mka._face_pt(frame, u1, y1, d1), mka._face_pt(frame, u1, y1, d0)], (ux, 0.0, uz), dd, dh)
        quad([mka._face_pt(frame, u0, y0, d0), mka._face_pt(frame, u0, y0, d1),
              mka._face_pt(frame, u0, y1, d1), mka._face_pt(frame, u0, y1, d0)], (-ux, 0.0, -uz), dd, dh)


def fast_bus_shelter(scene, pos_xz=(0.0, 0.0), yaw=0.0, bays=2, style="de_glass_dark", base_y=None, **kwargs):
    """Compact modern NVV/KVG glass tram-stop shelter (~120 verts vs ~500): steel posts,
    cantilevered glass roof with frame, rear & side glass windbreak, timber bench, blue NVV header."""
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    bays = max(1, int(bays))
    yaw_f = float(yaw)
    L = bays * 2.45
    D = 1.55
    H = 2.48
    hw = L * 0.5
    hy = D * 0.5
    import mapkit.props as _mprops
    P = lambda lx, ly, lz: _mprops._xform_point(wx, wz, base_y, yaw_f, lx, ly, lz)
    ax_x, ax_y, ax_z = _prop_basis(yaw_f)[2:5]
    # concrete pad (top + 4 thin sides, buried 0.10)
    _pbox(scene, wx, wz, base_y, yaw_f, -hw - 0.12, hw + 0.12, -hy - 0.15, hy + 0.15, -0.10, 0.035, "granite_de", skip_bottom=True)
    # 3 pairs of tubular steel posts (front & rear) - slim 6-sided columns
    for px in (-hw + 0.12, 0.0, hw - 0.12) if bays > 1 else (-hw + 0.12, hw - 0.12):
        for py in (-hy + 0.10, hy - 0.10):
            wl_b = scene.to_local(*P(px, py, 0.03))
            wl_t = scene.to_local(*P(px, py, H))
            scene.mesh.add_cylinder_world(wl_b[0], wl_b[1], wl_b[2], wl_t[2], 0.045, "DarkMetalFrameDE", segs=6, cap_top=False)
    # slightly arched glass canopy: 2-slope faceted strip (glass top + galvanized frame rim)
    roof_y_back = H + 0.30
    roof_y_front = H + 0.18
    # top glass (two quads split at ridge)
    ridge_y = roof_y_front + 0.12
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [(-hw - 0.25, hy + 0.32, roof_y_front), (hw + 0.25, hy + 0.32, roof_y_front),
                  (hw + 0.25, 0.0, ridge_y), (-hw - 0.25, 0.0, ridge_y)], (0.0, 0.05, 1.0), "BusShelterGlassDE", uv_scale=0.5, smooth=True)
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [(-hw - 0.25, 0.0, ridge_y), (hw + 0.25, 0.0, ridge_y),
                  (hw + 0.25, -hy - 0.28, roof_y_back), (-hw - 0.25, -hy - 0.28, roof_y_back)], (0.0, -0.05, 1.0), "BusShelterGlassDE", uv_scale=0.5, smooth=True)
    # thin galvanized roof fascia/rafters: front eave, back eave & 2 end ribs
    _pbox(scene, wx, wz, base_y, yaw_f, -hw - 0.26, hw + 0.26, hy + 0.26, hy + 0.34, roof_y_front - 0.07, roof_y_front + 0.015, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -hw - 0.26, hw + 0.26, -hy - 0.32, -hy - 0.24, roof_y_back - 0.07, roof_y_back + 0.015, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    for ex in (-hw - 0.20, hw + 0.20):
        _pbox(scene, wx, wz, base_y, yaw_f, ex - 0.035, ex + 0.035, -hy - 0.28, 0.0, roof_y_back - 0.05, roof_y_back + 0.03, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
        _pbox(scene, wx, wz, base_y, yaw_f, ex - 0.035, ex + 0.035, 0.0, hy + 0.32, ridge_y - 0.05, ridge_y + 0.03, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    # rear tinted glass windbreak (double-sided glass is single quad with double-sided mat) + rails
    g_bot, g_top = 0.26, H - 0.14
    glass_y = -hy + 0.10
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.08, hw - 0.08, glass_y - 0.012, glass_y + 0.012, g_bot, g_top, "BusShelterGlassDE", skip_bottom=True, skip_top=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.06, hw - 0.06, glass_y - 0.035, glass_y + 0.035, g_bot - 0.06, g_bot, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.06, hw - 0.06, glass_y - 0.035, glass_y + 0.035, g_top, g_top + 0.07, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    if bays >= 2:
        _pbox(scene, wx, wz, base_y, yaw_f, -0.03, 0.03, glass_y - 0.04, glass_y + 0.04, g_bot, g_top, "DarkMetalFrameDE", skip_bottom=True, skip_top=True, skip_ends=True)
    # red/white NVV safety stripe band across rear glass (red + white strips)
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.12, hw - 0.12, glass_y + 0.013, glass_y + 0.020, 0.98, 1.16, "RedSteelDE", skip_bottom=True, skip_top=True, skip_ends=True)
    # side glass screen at -X end
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.075, -hw + 0.10, glass_y + 0.04, hy - 0.10, g_bot, g_top, "BusShelterGlassDE", skip_bottom=True, skip_top=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.05, -hw + 0.125, glass_y + 0.04, hy - 0.10, g_bot - 0.06, g_bot, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    # timber bench along rear wall
    _pbox(scene, wx, wz, base_y, yaw_f, -hw + 0.55, hw - 0.55, glass_y + 0.12, glass_y + 0.52, 0.40, 0.465, "FurnDE_Timber", skip_bottom=True)
    for bx in (-hw + 0.72, hw - 0.72):
        _pbox(scene, wx, wz, base_y, yaw_f, bx - 0.03, bx + 0.03, glass_y + 0.18, glass_y + 0.46, 0.02, 0.40, "DarkMetalFrameDE", skip_bottom=True, skip_ends=True)
    # NVV backlit info vitrine on the right-bay rear glass (blue NVV header + pale timetable panel)
    _pbox(scene, wx, wz, base_y, yaw_f, hw - 0.72, hw - 0.24, glass_y + 0.015, glass_y + 0.075, 1.02, 1.98, "DarkMetalFrameDE", skip_bottom=True)
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(hw - 0.28, glass_y + 0.082, 1.08), P(hw - 0.68, glass_y + 0.082, 1.08), P(hw - 0.68, glass_y + 0.082, 1.76), P(hw - 0.28, glass_y + 0.082, 1.76)],
                 (0, 1, 0), "WhiteFrameDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(hw - 0.28, glass_y + 0.082, 1.78), P(hw - 0.68, glass_y + 0.082, 1.78), P(hw - 0.68, glass_y + 0.082, 1.94), P(hw - 0.28, glass_y + 0.082, 1.94)],
                 (0, 1, 0), "NVVBlueDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # blue header strip on front fascia
    _pbox(scene, wx, wz, base_y, yaw_f, -hw * 0.55, hw * 0.55, hy + 0.335, hy + 0.35, roof_y_front - 0.045, roof_y_front - 0.005, "NVVBlueDE", skip_bottom=True, skip_ends=True)
    # Grounded pad collider/registration
    if hasattr(scene, "prop_anchors"):
        scene.prop_anchors.append({
            "kind": "bus_shelter", "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(base_y, 3), "anchor_y": round(base_y, 3),
            "bottom_y": round(base_y, 3), "embed_m": 0.0, "local_base_z": 0.0,
        })
    if hasattr(scene, "register_collision_box"):
        scene.register_collision_box(f"{scene.name}_bus_shelter_{len(scene.collision_boxes)+1:02d}", "bus_shelter", wx, wz, L, D, yaw_f, base_y, H + 0.35)
    return {"kind": "bus_shelter", "base_y": base_y, "height": H + 0.35}


def fast_parking_meter(scene, pos_xz=(0.0, 0.0), yaw=0.0, base_y=None, with_solar=True, add_collider=True, name=None, **kwargs):
    """Compact grounded German Parkscheinautomat (~14 quads vs ~200): foot, steel body, blue P header,
    tilted solar cap, LCD screen & coin slot."""
    wx, wz, base_y = furniture_de._resolve_base_and_pos(scene, pos_xz, base_y)
    yaw_f = float(yaw)
    import mapkit.props as _mprops
    P = lambda lx, ly, lz: _mprops._xform_point(wx, wz, base_y, yaw_f, lx, ly, lz)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.20, 0.20, -0.17, 0.17, -0.06, 0.05, "FurnDE_AnthraciteSteel", skip_bottom=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.16, 0.16, -0.12, 0.12, 0.05, 1.42, "FurnDE_AnthraciteSteel", skip_bottom=True, skip_ends=True)
    _pbox(scene, wx, wz, base_y, yaw_f, -0.17, 0.17, -0.13, 0.13, 1.42, 1.56, "FurnDE_AnthraciteSteel", skip_bottom=True)
    # blue P header cap
    _pbox(scene, wx, wz, base_y, yaw_f, -0.165, 0.165, 0.121, 0.135, 1.24, 1.40, "NVVBlueDE", skip_bottom=True, skip_top=True, skip_ends=True)
    # front LCD screen + coin/keypad slot
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(0.11, 0.126, 0.88), P(-0.11, 0.126, 0.88), P(-0.11, 0.126, 1.18), P(0.11, 0.126, 1.18)],
                 (0, 1, 0), "THA7WindowAtlasDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    _plocal_poly(scene, wx, wz, base_y, yaw_f,
                 [P(0.09, 0.125, 0.66), P(-0.09, 0.125, 0.66), P(-0.09, 0.125, 0.80), P(0.09, 0.125, 0.80)],
                 (0, 1, 0), "GalvSteelDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    if with_solar:
        _plocal_poly(scene, wx, wz, base_y, yaw_f,
                     [P(-0.22, -0.20, 1.66), P(0.22, -0.20, 1.66), P(0.22, 0.22, 1.54), P(-0.22, 0.22, 1.54)],
                     (0.0, 0.25, 1.0), "DarkMetalFrameDE", uv_scale=0.5)
        _plocal_poly(scene, wx, wz, base_y, yaw_f,
                     [P(0.22, -0.20, 1.64), P(-0.22, -0.20, 1.64), P(-0.22, 0.22, 1.52), P(0.22, 0.22, 1.52)],
                     (0.0, -0.25, -1.0), "DarkMetalFrameDE", uv_scale=0.5)
    furniture_de._register_prop(scene, wx, wz, base_y, "parking_meter_de", 0.44, 0.44, 1.66, yaw_f, add_collider=add_collider)
    return {"kind": "parking_meter_de", "base_y": base_y, "height": 1.66}


def add_parked_car_safe(scene: MapScene, wx: float, wz: float, yaw_deg: float, style: str = "sedan", color=(150, 154, 160), bld_polys=None, tree_min: float = 3.4) -> bool:
    """Cycle 5: compact sculpted parked German car (~280-340 verts, 8-seg flush wheels) placed only on a
    verified clear, flat (<=0.038 m), off-asphalt courtyard/off-street spot. Grounded bottom = min terrain + 0.004."""
    style = str(style).lower()
    if style == "van":
        L, W, H, r_w, belt, roof_z = 4.85, 1.90, 1.90, 0.34, 0.96, 1.88
        stations = [(-2.42,0.76,0.32,0.78),(-2.18,0.90,0.24,0.98),(-0.80,0.95,0.22,1.06),(0.60,0.95,0.22,1.06),(1.25,0.93,0.23,1.02),(2.05,0.88,0.26,0.88),(2.40,0.78,0.30,0.74)]
        glass_x0, glass_x1, wheel_x = -2.05, 1.18, (-1.52, 1.52)
        glass_hw, glass_hw_end = 0.78, 0.70
    elif style == "wagon":
        L, W, H, r_w, belt, roof_z = 4.65, 1.82, 1.50, 0.32, 0.86, 1.48
        stations = [(-2.32,0.72,0.30,0.70),(-2.10,0.86,0.24,0.86),(-0.70,0.90,0.22,0.94),(0.55,0.90,0.22,0.94),(1.32,0.88,0.24,0.88),(2.02,0.82,0.26,0.78),(2.30,0.72,0.30,0.66)]
        glass_x0, glass_x1, wheel_x = -1.95, 1.20, (-1.42, 1.44)
        glass_hw, glass_hw_end = 0.76, 0.68
    else:
        L, W, H, r_w, belt, roof_z = 4.45, 1.78, 1.44, 0.31, 0.84, 1.42
        stations = [(-2.20,0.70,0.30,0.70),(-2.02,0.84,0.24,0.84),(-0.95,0.88,0.22,0.92),(0.45,0.88,0.22,0.92),(1.15,0.86,0.24,0.86),(1.82,0.80,0.26,0.74),(2.18,0.70,0.30,0.64)]
        glass_x0, glass_x1, wheel_x = -1.45, 1.05, (-1.35, 1.36)
        glass_hw, glass_hw_end = 0.72, 0.64

    # Placement clearance / flatness audit (visual footprint mapped by props._xform_point: dx=lx*c-ly*s, dz=-(lx*s+ly*c))
    r = math.radians(float(yaw_deg))
    c, s = math.cos(r), math.sin(r)
    ys = []
    for iu in (-0.48, -0.32, -0.16, 0.0, 0.16, 0.32, 0.48):
        for iv in (-0.48, 0.0, 0.48):
            lx, ly = iu * L, iv * W
            px = wx + lx * c - ly * s
            pz = wz - (lx * s + ly * c)
            if scene.is_asphalt(px, pz) or not _rect_clear(scene, px, pz, 0.10, 0.10):
                return False
            if bld_polys and _near_buildings(px, pz, bld_polys, pad=0.55):
                return False
            ys.append(scene.ground_y(px, pz))
    if not ys or (max(ys) - min(ys)) > 0.040:
        return False
    for t in scene.tree_instances:
        tx = float(t.get("x", t.get("wx", 0.0)))
        tz = float(t.get("z", t.get("wz", 0.0)))
        if math.hypot(tx - wx, tz - wz) < tree_min:
            return False
    for cb in scene.collision_boxes:
        try:
            if str(cb.get("kind", "")).lower() == "building":
                continue
            rad_cb = 0.5 * math.hypot(float(cb["length"]), float(cb["width"]))
            if math.hypot(float(cb["cx"]) - wx, float(cb["cz"]) - wz) < rad_cb + 2.4:
                return False
        except Exception:
            pass

    yg = float(min(ys)) + 0.004
    paint_rgb = tuple(float(v) / 255.0 for v in color[:3])
    paint_name = scene.mat_bank.register_car_paint(paint_rgb)
    scene.mat_bank.register_solid_mat("CarTireDE", (0.045, 0.046, 0.050), roughness=0.84, metallic=0.0)
    scene.mat_bank.register_solid_mat("CarRimDE", (0.70, 0.72, 0.75), roughness=0.28, metallic=0.82)

    def WL(lx, y, lz):
        return scene.to_local(wx + lx * c - lz * s, y + yg, wz - (lx * s + lz * c))

    def quad(pts, mat, uv=(0.0, 0.0, 0.5, 0.4), exp_c=None, up=False):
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
        rings.append({"b_r": (sx, yb + 0.02, -hw_b), "b_l": (sx, yb + 0.02, hw_b),
                      "s_r": (sx, belt, -hw_s), "s_l": (sx, belt, hw_s),
                      "t_r": (sx, belt + 0.055, -hw_s * 0.96), "t_l": (sx, belt + 0.055, hw_s * 0.96)})
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid_x = 0.5 * (stations[i][0] + stations[i + 1][0])
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("b_l", "t_l"), ("t_l", "s_l"), ("t_l", "t_r")):
            quad((r0[ka], r1[ka], r1[kb], r0[kb]), paint_name, exp_c=(mid_x, 0.45, 0.0))
    for r_end, sx_end in ((rings[0], stations[0][0] - 0.36), (rings[-1], stations[-1][0] + 0.36)):
        for ka, kb in (("b_r", "s_r"), ("s_r", "t_r"), ("t_r", "t_l"), ("t_l", "s_l"), ("s_l", "b_r")):
            quad((r_end[ka], r_end[kb], (sx_end, r_end[kb][1] * 0.85 + 0.25, 0.0), (sx_end, r_end[ka][1] * 0.8 + 0.1, 0.0)),
                 paint_name, exp_c=(sx_end, 0.6, 0.0))
    gl = []
    for gx, hw_c, zt in ((glass_x0, glass_hw_end, roof_z), (glass_x0 + 0.42, glass_hw, roof_z),
                         (glass_x1 - 0.55, glass_hw, roof_z), (glass_x1, glass_hw_end, roof_z - 0.06)):
        gl.append(((gx, belt + 0.02, -glass_hw), (gx, belt + 0.02, glass_hw), (gx, zt, -hw_c), (gx, zt, hw_c)))
    for i in range(len(gl) - 1):
        a0, a1 = gl[i], gl[i + 1]
        mx_ = 0.5 * (a0[0][0] + a1[0][0])
        for side_idx in (0, 1):
            pts = (a0[0], a1[0], a1[2], a0[2]) if side_idx == 0 else (a0[1], a0[3], a1[3], a1[1])
            quad(pts, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(mx_, belt + 0.4, (-1.0 if side_idx == 0 else 1.0)))
        quad((a0[2], a1[2], a1[3], a0[3]), paint_name, up=True)
    quad((gl[0][2], gl[0][3], gl[1][3], gl[1][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x0 - 1.0, 1.1, 0.0))
    quad((gl[-1][2], gl[-1][3], gl[-2][3], gl[-2][2]), "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.6), exp_c=(glass_x1 + 1.0, 1.1, 0.0))

    # 4 octagonal flush wheels + rims (bottom exactly at yg)
    for wx_l in wheel_x:
        for wz_l in (-W * 0.5 + 0.09, W * 0.5 - 0.09):
            segs = 8
            outer, inner = [], []
            for k in range(segs):
                ang = math.tau * k / segs
                cx = wx_l + math.cos(ang) * r_w
                cy = math.sin(ang) * r_w + r_w
                outer.append((cx, cy, wz_l + 0.10 * (1 if wz_l > 0 else -1)))
                inner.append((cx, cy, wz_l - 0.10 * (1 if wz_l > 0 else -1)))
            for k in range(segs):
                kn = (k + 1) % segs
                quad((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", exp_c=(wx_l, r_w * 2, wz_l))
            for cap_pts in (outer, inner):
                lpts = [WL(*pp) for pp in cap_pts]
                idxs = [scene.mesh.add_vert(*pp) for pp in (lpts[0], lpts[2], lpts[4], lpts[6])]
                idxs2 = [scene.mesh.add_vert(*pp) for pp in (lpts[2], lpts[4], lpts[6], lpts[0])]
                scene.mesh.add_face(idxs, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                scene.mesh.add_face(idxs2, "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
                rl = []
                for k in range(4):
                    ang = math.tau * k / 4 + math.pi * 0.25
                    rl.append((wx_l + math.cos(ang) * r_w * 0.56, math.sin(ang) * r_w * 0.56 + r_w, wz_l + 0.104 * (1 if wz_l > 0 else -1)))
                quad((rl[0], rl[1], rl[2], rl[3]), "CarRimDE", exp_c=(wx_l, r_w * 2, wz_l))

    scene.prop_anchors.append({
        "kind": f"car_{style}", "pos_xz": (round(wx, 2), round(wz, 2)),
        "min_ground_y": round(yg, 3), "anchor_y": round(yg, 3), "bottom_y": round(yg, 3),
        "embed_m": 0.0, "overridden_base": True,
    })
    # Collision box strictly off asphalt (3x3 interior sampling matches audit), aligned with body axes
    yaw_col = -float(yaw_deg)
    cr, sr = math.cos(math.radians(yaw_col)), math.sin(math.radians(yaw_col))
    box_ok = True
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            qx = wx + su * (L * 0.96) * cr - sv * (W * 0.92) * sr
            qz = wz + su * (L * 0.96) * sr + sv * (W * 0.92) * cr
            if scene.is_asphalt(qx, qz):
                box_ok = False
                break
        if not box_ok:
            break
    if box_ok:
        scene.register_collision_box(
            f"{scene.name}_car_{len(scene.collision_boxes) + 1:02d}", "vehicle",
            wx, wz, round(L * 0.96, 2), round(W * 0.92, 2), yaw_col, yg, H,
        )
    return True


def add_hedge_fast(scene, pts_xz, height=1.15, width=0.80, style="privet_trimmed", seed=42):
    """Lightweight clipped-privet hedge using alpha-mask leaf cards (organic, ~1/4 the vertices)."""
    import random as _rnd
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    rng = _rnd.Random(int(seed))
    height = float(height)
    width = float(width)
    is_wild = (style == "wild_shrub_slope")
    # Build sample stations every ~0.85 m along polyline
    stations = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        sl = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(sl / 0.85)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            stations.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, x1 - x0, z1 - z0))
    if len(stations) < 2:
        return
    for idx, (wx, wz, tx, tz) in enumerate(stations):
        i0 = max(0, idx - 1); i1 = min(len(stations) - 1, idx + 1)
        dx = stations[i1][0] - stations[i0][0]
        dz = stations[i1][1] - stations[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        gy = scene.ground_y(wx, wz)
        h_cur = height * (0.86 + 0.20 * (0.5 + 0.5 * math.sin(idx * 0.7 + seed * 0.31)) if is_wild else (0.96 + 0.05 * math.sin(idx * 0.8 + seed)))
        # Side cards on both flanks (slightly overlapping), plus a rounded top crown card.
        for side in (-1.0, 1.0):
            lat = side * (0.5 * width * (0.86 if side > 0 else 0.92))
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            c_w = (px, gy + h_cur * 0.52, pz)
            c_loc = scene.to_local(*c_w)
            # card plane aligned with tangent; tilted organically
            tilt = rng.uniform(-0.16, 0.16)
            u_w = (ux, 0.0, uz)
            v_w = (nx * side * (0.22 + tilt), 0.94, nz * side * (0.22 + tilt))
            u_l = (u_w[0], -u_w[2], u_w[1])
            v_l = (v_w[0], -v_w[2], v_w[1])
            mat_c = "BotanicalLeafMaskDE" if ((idx + (1 if side > 0 else 0)) % 3 != 0) else "BotanicalLeafDarkDE"
            scene.add_foliage_card(c_loc, u_l, v_l, 0.54, h_cur * 0.56, mat_name=mat_c)
        # Top crown card (horizontal-ish) every station to close the rounded top
        if idx % 1 == 0:
            px = wx + ux * rng.uniform(-0.12, 0.12)
            pz = wz + uz * rng.uniform(-0.12, 0.12)
            c_loc = scene.to_local(px, gy + h_cur - 0.02, pz)
            ang = rng.uniform(0.0, math.pi)
            ca, sa = math.cos(ang), math.sin(ang)
            tilt = rng.uniform(0.35, 0.75)
            u_w = (ca, 0.0, -sa)
            v_w = (-sa * 0.85, tilt, -ca * 0.85)
            u_l = (u_w[0], -u_w[2], u_w[1])
            v_l = (v_w[0], -v_w[2], v_w[1])
            scene.add_foliage_card(c_loc, u_l, v_l, 0.46, width * 0.56, mat_name="BotanicalLeafMaskDE")
        # Rounded end caps
        if idx in (0, len(stations) - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for lat in (-0.22, 0.22):
                px = wx + ux * sgn * 0.10 + nx * lat * width
                pz = wz + uz * sgn * 0.10 + nz * lat * width
                c_loc = scene.to_local(px, gy + h_cur * 0.45, pz)
                tilt = rng.uniform(-0.2, 0.2)
                u_w = (nx, 0.0, nz)
                v_w = (ux * sgn * (0.2 + tilt), 0.94, uz * sgn * (0.2 + tilt))
                u_l = (u_w[0], -u_w[2], u_w[1])
                v_l = (v_w[0], -v_w[2], v_w[1])
                scene.add_foliage_card(c_loc, u_l, v_l, width * 0.35, h_cur * 0.54, mat_name="BotanicalLeafDarkDE")


def add_quad_w(scene: MapScene, a, b, c, d, mat_name, uv_scale=0.5, force_up=False):
    """World-space quad -> local coords."""
    la = scene.to_local(*a)
    lb = scene.to_local(*b)
    lc = scene.to_local(*c)
    ld = scene.to_local(*d)
    scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat_name, uv_scale=uv_scale, force_up=force_up)


def _emit_wtri(scene: MapScene, a, b, c, normal_w, mat_name, uv_scale=None):
    """World-space triangle oriented toward normal_w."""
    ls = [scene.to_local(*p) for p in (a, b, c)]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[2][0] - ls[0][0], ls[2][1] - ls[0][1], ls[2][2] - ls[0][2])
    # cross in Blender local (x east, y north, z up) -> world (x, z_world=-y, y_world=z)
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    wn = (nx, nz, -ny)
    if wn[0] * normal_w[0] + wn[1] * normal_w[1] + wn[2] * normal_w[2] < 0.0:
        ls = [ls[0], ls[2], ls[1]]
    s = (1.0 / float(scene.mesh.uv_meters)) if uv_scale is None else float(uv_scale)
    eu = math.dist(ls[0], ls[1]) * s
    ev = math.dist(ls[0], ls[2]) * s
    idxs = [scene.mesh.add_vert(*p) for p in ls]
    scene.mesh.add_face(idxs, mat_name, uvs=[(0.0, 0.0), (eu, 0.0), (0.5 * eu, ev)], smooth=False)


def emit_oriented_quad(scene: MapScene, pts_w, normal_w, mat, uv_scale=None):
    """Emit world-space quad oriented so its normal matches normal_w (axis identity local<->world)."""
    ls = [scene.to_local(*p) for p in pts_w]
    a, b, c = ls[0], ls[1], ls[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    if nx * normal_w[0] + ny * normal_w[1] + nz * normal_w[2] < 0.0:
        ls = [ls[0], ls[3], ls[2], ls[1]]
    scene.mesh.add_quad_auto_uv(ls[0], ls[1], ls[2], ls[3], mat, uv_scale=uv_scale)


def emit_face_poly(scene: MapScene, fr, uy_pts, out_d, mat, uv_rect=None, uv_bounds=None):
    """Emit convex polygon in a facade (u, y) plane at out_d, oriented outward.

    UVs: meter-scaled (u/2, y/2) for textured walls/stone by default; when uv_rect is given
    (stained glass / tracery panes) the polygon (or uv_bounds rectangle) maps into uv_rect.
    """
    ws = [mka._face_pt(fr, u, y, out_d) for (u, y) in uy_pts]
    ls = [scene.to_local(*p) for p in ws]
    onx, ony = fr["nx"], -fr["nz"]
    e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
    e2 = (ls[2][0] - ls[0][0], ls[2][1] - ls[0][1], ls[2][2] - ls[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    if nx * onx + ny * ony < 0.0:
        ls = ls[::-1]
        uy_pts = list(uy_pts)[::-1]
    if uv_rect is not None:
        if uv_bounds is None:
            us_b = [p[0] for p in uy_pts]
            ys_b = [p[1] for p in uy_pts]
            umin, umax, ymin, ymax = min(us_b), max(us_b), min(ys_b), max(ys_b)
        else:
            umin, umax, ymin, ymax = uv_bounds
        u0, v0, u1, v1 = uv_rect
        du = max(1e-6, umax - umin)
        dy = max(1e-6, ymax - ymin)
        uvs = [(u0 + (u - umin) / du * (u1 - u0), v0 + (y - ymin) / dy * (v1 - v0)) for (u, y) in uy_pts]
    else:
        uvs = [(u / 2.0, y / 2.0) for (u, y) in uy_pts]
    idxs = [scene.mesh.add_vert(*p) for p in ls]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def _box_hits_asphalt(scene: MapScene, x0, x1, z0, z1, step=2.0):
    x = x0
    while x <= x1:
        z = z0
        while z <= z1:
            if scene.is_asphalt(x, z):
                return True
            z += step
        x += step
    return False


def _rect_clear(scene: MapScene, wx, wz, half_x, half_z=None, pad=0.0):
    if half_z is None:
        half_z = half_x
    hx = half_x + pad
    hz = half_z + pad
    for ix in (-1.0, -0.5, 0.0, 0.5, 1.0):
        for iz in (-1.0, -0.5, 0.0, 0.5, 1.0):
            if scene.is_asphalt(wx + ix * hx, wz + iz * hz):
                return False
    return True


def _rect_clear_dense(scene: MapScene, x0, x1, z0, z1, pad=0.1, step=0.6):
    a0, a1, b0, b1 = x0 - pad, x1 + pad, z0 - pad, z1 + pad
    if a1 < a0:
        a0, a1 = a1, a0
    if b1 < b0:
        b0, b1 = b1, b0
    x = a0
    while x <= a1 + 1e-6:
        z = b0
        while z <= b1 + 1e-6:
            if scene.is_asphalt(x, z):
                return False
            z += step
        x += step
    return True


def _rot_rect_clear(scene: MapScene, wx: float, wz: float, yaw_deg: float, hx: float, hz: float, n: int = 3):
    """Clear-of-asphalt test for a rectangle rotated by yaw_deg (prop local +X along yaw)."""
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            lx = i / n * hx
            ly = j / n * hz
            px = wx + lx * c - ly * s
            pz = wz + (lx * s + ly * c)   # note: world dz for local +Y is +Z south when yaw=0? verified via _xform_point: dz = -(lx*s + ly*c)
            # Consistent with props._xform_point: dx = lx*c - ly*s, dz = -(lx*s + ly*c)
            px = wx + lx * c - ly * s
            pz = wz - (lx * s + ly * c)
            if scene.is_asphalt(px, pz):
                return False
    return True


def _point_in_poly(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i][0], poly[i][1]
        x2, z2 = poly[(i + 1) % n][0], poly[(i + 1) % n][1]
        if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1 + 1e-12) + x1:
            inside = not inside
    return inside


def _poly_clear_of_asphalt(scene: MapScene, poly, pad=1.0):
    """Strict check: all vertices, dense edge samples (every 0.5m), outward-padded edge points, and interior grid."""
    n = len(poly)
    if n < 3:
        return False
    xs = [p[0] for p in poly]
    zs = [p[1] for p in poly]
    cx, cz = sum(xs) / n, sum(zs) / n
    for i in range(n):
        x0, z0 = poly[i]
        x1, z1 = poly[(i + 1) % n]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        if nx * ((x0 + x1) * 0.5 - cx) + nz * ((z0 + z1) * 0.5 - cz) < 0:
            nx, nz = -nx, -nz
        n_steps = max(2, int(math.ceil(L / 0.5)))
        for k in range(n_steps + 1):
            t = k / n_steps
            ex, ez = x0 + dx * t, z0 + dz * t
            if scene.is_asphalt(ex, ez):
                return False
            if pad > 0:
                for pp in (0.35 * pad, 0.7 * pad, pad):
                    if scene.is_asphalt(ex + nx * pp, ez + nz * pp):
                        return False
    x = min(xs) + 0.75
    while x <= max(xs) - 0.75:
        z = min(zs) + 0.75
        while z <= max(zs) - 0.75:
            if _point_in_poly(x, z, poly) and scene.is_asphalt(x, z):
                return False
            z += 1.5
        x += 1.5
    return True


def _near_buildings(wx, wz, bld_polys, pad=1.5):
    for poly, x0, x1, z0, z1 in bld_polys:
        if wx < x0 - pad or wx > x1 + pad or wz < z0 - pad or wz > z1 + pad:
            continue
        if _point_in_poly(wx, wz, poly):
            return True
        for p in poly:
            if (p[0] - wx) ** 2 + (p[1] - wz) ** 2 < pad * pad:
                return True
    return False


def _face_fully_blocked(fr, own_fp, built_polys) -> bool:
    """Cycle 5: True if another building footprint completely hides this facade plane
    (party-wall / zero-separation building). Those hidden compact window grids are pruned."""
    if not built_polys:
        return False
    L = float(fr["L"])
    if L < 3.6:
        return False
    xa, za = fr["p0"]
    bx0 = min(xa, xa + fr["ux"] * L) - 2.4
    bx1 = max(xa, xa + fr["ux"] * L) + 2.4
    bz0 = min(za, za + fr["uz"] * L) - 2.4
    bz1 = max(za, za + fr["uz"] * L) + 2.4
    cand = []
    for fp, x0, x1, z0, z1 in built_polys:
        if fp is own_fp:
            continue
        if x1 < bx0 or x0 > bx1 or z1 < bz0 or z0 > bz1:
            continue
        # skip tiny outbuildings/sheds (own area < ~30 m2) as blockers
        if (x1 - x0) * (z1 - z0) < 30.0:
            continue
        cand.append(fp)
    if not cand:
        return False
    for frac in (0.10, 0.30, 0.50, 0.70, 0.90):
        u = L * frac
        for d in (0.55, 1.2, 1.9):
            px = xa + fr["ux"] * u + fr["nx"] * d
            pz = za + fr["uz"] * u + fr["nz"] * d
            hit = False
            for fp in cand:
                if _point_in_poly(px, pz, fp):
                    hit = True
                    break
            if not hit:
                return False
    return True


def _face_exposed(fr, own_fp, built_polys, probe_d: float = 2.2) -> bool:
    """True if facade midpoint + probe_d outward is not swallowed by an adjacent building."""
    L = float(fr["L"])
    mx = fr["p0"][0] + fr["ux"] * L * 0.5 + fr["nx"] * probe_d
    mz = fr["p0"][1] + fr["uz"] * L * 0.5 + fr["nz"] * probe_d
    for fp, x0, x1, z0, z1 in (built_polys or []):
        if fp is own_fp:
            continue
        if mx < x0 or mx > x1 or mz < z0 or mz > z1:
            continue
        if _point_in_poly(mx, mz, fp):
            return False
    return True


# ==============================================================================
# Facade enrichment helpers (Erker bays, stucco cornices, string courses, dormers)
# ==============================================================================

def emit_proj_band(scene: MapScene, fr, u0: float, u1: float, y0: float, y1: float, d0: float, d1: float, mat: str, top: bool = True, bot: bool = True):
    """Lightweight 2/3-quad projecting band (cornice/string course) on a facade frame.

    Emits outward face at d1 plus optional top/bottom ledges (skip hidden back/end caps),
    cutting facade ornament vertex cost by ~50% vs full oriented boxes.
    """
    mka._emit_face_quad(scene, fr, u0, u1, y0, y1, d1, mat)
    if top:
        a = mka._face_pt(fr, u0, y1, d0)
        b = mka._face_pt(fr, u1, y1, d0)
        c = mka._face_pt(fr, u1, y1, d1)
        d = mka._face_pt(fr, u0, y1, d1)
        emit_oriented_quad(scene, [a, b, c, d], (0.0, 1.0, 0.0), mat)
    if bot:
        a = mka._face_pt(fr, u0, y0, d0)
        b = mka._face_pt(fr, u1, y0, d0)
        c = mka._face_pt(fr, u1, y0, d1)
        d = mka._face_pt(fr, u0, y0, d1)
        emit_oriented_quad(scene, [a, b, c, d], (0.0, -1.0, 0.0), mat)


def add_eave_cornice(scene: MapScene, bh, mat="StuccoCorniceDE", h=0.26, proj=0.20):
    """Projecting stucco/sandstone cornice band around all facades just below eave/parapet."""
    if bh.roof == "flat":
        y1 = bh.eave_y - 0.04
        y0 = y1 - h
        pj = proj * 0.55
    else:
        y1 = bh.eave_y - 0.02
        y0 = y1 - h
        pj = proj
    for i in range(bh.n_edges):
        fr = bh.faces[str(i)]
        L = float(fr["L"])
        if L < 2.2:
            continue
        emit_proj_band(scene, fr, -0.02, L + 0.02, y0, y1, -0.01, pj, mat, top=True, bot=True)


def add_string_course(scene: MapScene, fr, y, mat="KasselOchreTrimDE", h=0.16, proj=0.085):
    L = float(fr["L"])
    if L < 3.0:
        return
    emit_proj_band(scene, fr, -0.02, L + 0.02, y - h * 0.5, y + h * 0.5, -0.01, proj, mat, top=True, bot=False)


def fast_recessed_window(
    scene, frame, u_center, y_bot, width, height,
    recess=0.10, style="casement_de", frame_mat="WhiteFrameDE",
    glass_mat="THA7WindowAtlasDE", railing=False, wall_mat="plaster_cream_de",
):
    """Lightweight true-3D recessed window (~52 verts vs ~150): recessed glass pane, 4 wall-colored
    reveal jambs forming a genuine recess cavity, 4 proud frame bars, mullion+transom and 3D sill.
    Drop-in replacement for mapkit.architecture._emit_window_recessed."""
    if width < 0.15 or height < 0.15:
        return
    fr = frame
    u0 = u_center - width * 0.5
    u1 = u_center + width * 0.5
    y0 = y_bot
    y1 = y_bot + height
    rec = float(recess)
    fw = 0.062

    # 1) Recessed glass pane (THA7)
    mka._emit_face_quad(
        scene, fr, u0 + 0.02, u1 - 0.02, y0 + 0.02, y1 - 0.02, -rec,
        glass_mat, uv_rect=(0.05, 0.05, 0.45, 0.95),
    )

    # 2) Three inward reveal jambs (left / right / top; bottom is closed by the 3D sill below),
    #    wall material -> genuine recess cavity at ~40 verts/window.
    outer_d = 0.010
    c_loc = scene.to_local(*mka._face_pt(fr, u_center, 0.5 * (y0 + y1), -0.5 * rec))

    def emit_reveal(pa_w, pb_w, pc_w, pd_w):
        q = [scene.to_local(*p) for p in (pa_w, pb_w, pc_w, pd_w)]
        cx = sum(v[0] for v in q) * 0.25
        cy = sum(v[1] for v in q) * 0.25
        cz = sum(v[2] for v in q) * 0.25
        tc = (c_loc[0] - cx, c_loc[1] - cy, c_loc[2] - cz)
        a, b, c = q[0], q[1], q[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * tc[0] + ny * tc[1] + nz * tc[2] >= 0.0:
            pts = (q[0], q[1], q[2], q[3])
        else:
            pts = (q[0], q[3], q[2], q[1])
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, wall_mat, uvs=[(0, 0), (rec * 0.6, 0), (rec * 0.6, 0.4), (0, 0.4)], smooth=False)

    for su in (u0, u1):
        emit_reveal(
            mka._face_pt(fr, su, y0, outer_d), mka._face_pt(fr, su, y1, outer_d),
            mka._face_pt(fr, su, y1, -rec), mka._face_pt(fr, su, y0, -rec),
        )
    emit_reveal(
        mka._face_pt(fr, u0, y1, outer_d), mka._face_pt(fr, u1, y1, outer_d),
        mka._face_pt(fr, u1, y1, -rec), mka._face_pt(fr, u0, y1, -rec),
    )

    # 3) Proud outer frame (left, right & top bars; bottom is covered by the sill)
    fd = 0.045
    mka._emit_face_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    mka._emit_face_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    mka._emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)

    # 4) Projecting 3D sill (front + top ledges)
    emit_proj_band(scene, fr, u0 - 0.08, u1 + 0.08, y0 - 0.06, y0 + 0.008, -0.02, 0.15, frame_mat, top=True, bot=False)

    # 5) Mullions / transoms by style (thin proud quads)
    iu0, iu1 = u0 + fw, u1 - fw
    iy0, iy1 = y0 + fw, y1 - fw
    iw = max(0.05, iu1 - iu0)
    ih = max(0.05, iy1 - iy0)
    mw = 0.040
    if style == "casement_de" or style == "raffstore_burgundy":
        mka._emit_face_quad(scene, fr, u_center - mw * 0.5, u_center + mw * 0.5, iy0, iy1, fd - 0.008, frame_mat)
    elif style == "ribbon":
        n_mull = max(2, int(round(iw / 1.35)))
        for k in range(1, n_mull):
            um = iu0 + iw * k / n_mull
            mka._emit_face_quad(scene, fr, um - mw * 0.5, um + mw * 0.5, iy0, iy1, fd - 0.008, frame_mat)
        ym = 0.5 * (iy0 + iy1)
        mka._emit_face_quad(scene, fr, iu0, iu1, ym - mw * 0.5, ym + mw * 0.5, fd - 0.008, frame_mat)
    elif style == "curtain_wall":
        n_mull = max(2, int(round(iw / 1.10)))
        for k in range(1, n_mull):
            um = iu0 + iw * k / n_mull
            mka._emit_face_quad(scene, fr, um - mw * 0.45, um + mw * 0.45, iy0, iy1, fd - 0.008, frame_mat)
        for frac in (0.34, 0.68):
            yt = iy0 + ih * frac
            mka._emit_face_quad(scene, fr, iu0, iu1, yt - mw * 0.45, yt + mw * 0.45, fd - 0.008, frame_mat)
        mka._emit_face_quad(scene, fr, iu0, iu1, iy0, iy0 + min(0.38, ih * 0.22), -rec + 0.012, "SpandrelPanelDE")

    # 6) Raffstore burgundy shutter box above window if requested via style
    if style == "raffstore_burgundy":
        emit_proj_band(scene, fr, u0 - 0.04, u1 + 0.04, y1, y1 + 0.22, -rec * 0.5, 0.12, "BurgundyShutterDE", top=True, bot=False)
        mka._emit_face_quad(scene, fr, iu0, iu1, iy1 - ih * 0.22, iy1 - 0.01, fd - 0.02, "BurgundyShutterDE")

    # 7) Optional French balcony safety railing (2 stiles + top rail + mid bar, 4 quads)
    if railing:
        for su in (u0 + 0.08, u1 - 0.11):
            mka._emit_face_quad(scene, fr, su, su + 0.045, y0, y0 + 0.92, 0.06, "GalvSteelDE")
        mka._emit_face_quad(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.88, y0 + 0.93, 0.07, "GalvSteelDE")
        mka._emit_face_quad(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.44, y0 + 0.48, 0.065, "GalvSteelDE")


def fast_entry_portal(
    scene, bld, face, center_u=None, width=1.05, height=2.22,
    frame_mat="DarkMetalFrameDE", door_mat="plinth_dark_de", with_canopy=True,
    portal_mat="granite_de",
):
    """Lightweight proud German Haustuer entry portal (~60 verts vs ~400)."""
    fr = bld._resolve_face(face)
    u_c = float(fr["L"] * 0.5 if center_u is None else center_u)
    y0 = bld.plinth_top_y
    y1 = y0 + float(height)
    u0, u1 = u_c - 0.5 * float(width), u_c + 0.5 * float(width)
    # Stone portal jambs + lintel (proud band quads with top ledges)
    emit_proj_band(scene, fr, u0 - 0.18, u0, y0, y1 + 0.16, 0.0, 0.11, portal_mat, top=True, bot=False)
    emit_proj_band(scene, fr, u1, u1 + 0.18, y0, y1 + 0.16, 0.0, 0.11, portal_mat, top=True, bot=False)
    emit_proj_band(scene, fr, u0 - 0.22, u1 + 0.22, y1, y1 + 0.20, 0.0, 0.14, portal_mat, top=True, bot=False)
    # Door leaf + raised panels + kickplate + handle
    dw = 0.050
    mka._emit_face_quad(scene, fr, u0 + 0.04, u1 - 0.04, y0 + 0.02, y1 - 0.02, dw, door_mat)
    mka._emit_face_quad(scene, fr, u0 + 0.12, u1 - 0.12, y0 + 0.18, y0 + 0.98, dw + 0.012, frame_mat)
    mka._emit_face_quad(scene, fr, u0 + 0.12, u1 - 0.12, y0 + 1.12, y1 - 0.18, dw + 0.012, frame_mat)
    mka._emit_face_quad(scene, fr, u0 + 0.10, u1 - 0.10, y0 + 0.05, y0 + 0.20, dw + 0.014, "GalvSteelDE")
    mka._emit_face_quad(scene, fr, u1 - 0.16, u1 - 0.10, y0 + 0.88, y1 - 0.40, dw + 0.03, "GalvSteelDE")
    # Grounded stone threshold step (2 quads)
    emit_proj_band(scene, fr, u0 - 0.25, u1 + 0.25, y0 - 0.12, y0 + 0.02, 0.0, 0.30, portal_mat, top=True, bot=False)
    if with_canopy:
        emit_proj_band(scene, fr, u0 - 0.25, u1 + 0.25, y1 + 0.36, y1 + 0.47, 0.05, 0.58, frame_mat, top=True, bot=True)


def add_erker_bay(
    scene: MapScene,
    bh,
    fk: str,
    u_c: float | None = None,
    width: float = 2.45,
    proj: float = 0.98,
    mat_wall: str = "ErkerStuccoDE",
    mat_trim: str = "StuccoCorniceDE",
    frame_mat: str = "WhiteFrameDE",
):
    """Projecting 3-sided Gruenderzeit Erker bay window stack attached to a facade."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 6.2 or bh.floors < 3:
        return
    if u_c is None:
        u_c = L * 0.5
    w = min(width, L * 0.36)
    u0 = max(0.45, u_c - w * 0.5)
    u1 = min(L - 0.45, u_c + w * 0.5)
    if u1 - u0 < 1.5:
        return
    u_c = 0.5 * (u0 + u1)
    y_bot = bh.plinth_top_y + bh.floor_h * 0.86
    y_top = bh.eave_y - 0.62
    if y_top - y_bot < 2.0:
        return

    # Main bay body (emits front + both side cheeks + top/bottom)
    mka._emit_face_box(scene, fr, u0, u1, y_bot, y_top, -0.03, proj, mat_wall)
    # Projecting cornice cap + string bands per floor
    mka._emit_face_box(scene, fr, u0 - 0.14, u1 + 0.14, y_top, y_top + 0.24, -0.03, proj + 0.15, mat_trim)
    mka._emit_face_box(scene, fr, u0 - 0.10, u1 + 0.10, y_top - 0.16, y_top, -0.02, proj + 0.08, mat_trim)
    # Corbel base
    mka._emit_face_box(scene, fr, u0 + 0.14, u1 - 0.14, y_bot - 0.42, y_bot, 0.0, proj * 0.72, mat_trim)
    mka._emit_face_box(scene, fr, u0 - 0.06, u1 + 0.06, y_bot, y_bot + 0.18, -0.02, proj + 0.07, mat_trim)
    # Corner pilaster strips on bay front
    for uu in (u0 + 0.02, u1 - 0.20):
        mka._emit_face_box(scene, fr, uu, uu + 0.18, y_bot + 0.18, y_top - 0.16, proj - 0.01, proj + 0.05, mat_trim)

    # Per-floor bay windows (glass + frame + sill) on bay front plane
    win_w = min(1.22, (u1 - u0) * 0.50)
    win_h = min(1.42, bh.floor_h * 0.52)
    front_d = proj + 0.012
    for fl in range(1, min(bh.floors, 4)):
        cy = bh.plinth_top_y + fl * bh.floor_h + bh.floor_h * 0.54
        y0 = cy - win_h * 0.5
        y1 = cy + win_h * 0.5
        if y1 > y_top - 0.25:
            continue
        # Frame quad
        mka._emit_face_quad(scene, fr, u_c - win_w * 0.5 - 0.08, u_c + win_w * 0.5 + 0.08, y0 - 0.07, y1 + 0.07, front_d, frame_mat)
        # Glass quad (THA7)
        mka._emit_face_quad(scene, fr, u_c - win_w * 0.5, u_c + win_w * 0.5, y0, y1, front_d + 0.014, "THA7WindowAtlasDE")
        # Projecting sill
        mka._emit_face_box(scene, fr, u_c - win_w * 0.5 - 0.1, u_c + win_w * 0.5 + 0.1, y0 - 0.09, y0 - 0.02, proj, proj + 0.14, mat_trim)


def add_roof_dormers(
    scene: MapScene,
    bh,
    fk: str,
    count: int = 2,
    wall_mat: str = "StuccoCorniceDE",
    roof_mat: str | None = None,
    frame_mat: str = "WhiteFrameDE",
):
    """Box/gable roof dormers (Dachgauben) perched along the primary pitched roof slope."""
    if bh.roof not in ("gable", "hip") or bh.n_edges != 4:
        return
    if float(bh.roof_h) < 2.0:
        return
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 6.5:
        return
    if roof_mat is None:
        roof_mat = bh.roof_mat
    count = max(1, min(3, int(count)))
    w = 1.28
    dh = 1.38
    proj = 0.56
    depth_in = 0.85
    y_base = bh.eave_y - 0.18
    y_top = y_base + dh + 0.30
    margin = max(1.2, L * 0.14)
    for k in range(count):
        if count == 1:
            u_c = L * 0.5
        else:
            u_c = margin + (L - 2.0 * margin) * k / (count - 1)
            # Avoid exact center when erker could be present
            if count == 2:
                u_c = L * (0.28 + 0.44 * k)
        u0, u1 = u_c - w * 0.5, u_c + w * 0.5
        if u0 < 0.5 or u1 > L - 0.5:
            continue
        # Dormer body
        mka._emit_face_box(scene, fr, u0, u1, y_base, y_base + dh, -depth_in, proj, wall_mat)
        # Front window frame + glass
        wu0, wu1 = u0 + 0.19, u1 - 0.19
        wy0, wy1 = y_base + 0.30, y_base + 1.06
        mka._emit_face_quad(scene, fr, wu0 - 0.07, wu1 + 0.07, wy0 - 0.06, wy1 + 0.06, proj + 0.012, frame_mat)
        mka._emit_face_quad(scene, fr, wu0, wu1, wy0, wy1, proj + 0.026, "THA7WindowAtlasDE")
        # Sill
        mka._emit_face_box(scene, fr, wu0 - 0.10, wu1 + 0.10, wy0 - 0.09, wy0 - 0.02, proj, proj + 0.11, wall_mat)
        # Front gable triangle
        emit_face_poly(scene, fr, [(u0, y_base + dh), (u1, y_base + dh), (u_c, y_top)], proj + 0.002, wall_mat)
        # Two pitched mini-roof slopes (force_up)
        y_eave = y_base + dh
        y_ridge = y_top + 0.04
        d_front = proj + 0.12
        d_back = -depth_in - 0.06
        # Left slope
        add_quad_w(
            scene,
            mka._face_pt(fr, u0 - 0.10, y_eave, d_front),
            mka._face_pt(fr, u0 - 0.10, y_eave, d_back),
            mka._face_pt(fr, u_c, y_ridge, d_back),
            mka._face_pt(fr, u_c, y_ridge, d_front),
            roof_mat, uv_scale=0.5, force_up=True,
        )
        # Right slope
        add_quad_w(
            scene,
            mka._face_pt(fr, u1 + 0.10, y_eave, d_front),
            mka._face_pt(fr, u1 + 0.10, y_eave, d_back),
            mka._face_pt(fr, u_c, y_ridge, d_back),
            mka._face_pt(fr, u_c, y_ridge, d_front),
            roof_mat, uv_scale=0.5, force_up=True,
        )


def add_oriented_box(scene: MapScene, cx, cz, y0, y1, ux, uz, hu, hn, mat, top_mat=None, uv_scale=0.5):
    """Compact 5-face oriented box (4 walls + top) for skylights, HVAC units & rooftop plant."""
    vx, vz = -uz, ux

    def P(su, y, sv):
        return (cx + ux * su * hu + vx * sv * hn, y, cz + uz * su * hu + vz * sv * hn)

    emit_oriented_quad(scene, [P(-1, y0, 1), P(1, y0, 1), P(1, y1, 1), P(-1, y1, 1)], (vx, 0, vz), mat, uv_scale=uv_scale)
    emit_oriented_quad(scene, [P(1, y0, -1), P(-1, y0, -1), P(-1, y1, -1), P(1, y1, -1)], (-vx, 0, -vz), mat, uv_scale=uv_scale)
    emit_oriented_quad(scene, [P(1, y0, 1), P(1, y0, -1), P(1, y1, -1), P(1, y1, 1)], (ux, 0, uz), mat, uv_scale=uv_scale)
    emit_oriented_quad(scene, [P(-1, y0, -1), P(-1, y0, 1), P(-1, y1, 1), P(-1, y1, -1)], (-ux, 0, -uz), mat, uv_scale=uv_scale)
    emit_oriented_quad(scene, [P(-1, y1, 1), P(1, y1, 1), P(1, y1, -1), P(-1, y1, -1)], (0, 1, 0), top_mat or mat, uv_scale=uv_scale)


def add_shopfront_batched(scene: MapScene, bh, fk: str, ground_h: float, sign_key: str, awning=None, frame_mat: str = "DarkMetalFrameDE"):
    """Glazed shopfront with awning + full-width dark fascia band carrying an aspect-clamped,
    shared-atlas sign plate (0.78 m tall, 512x64 cell -> large crisp readable lettering)."""
    # Cycle 5: keep awnings strictly off GM_ASPHALT (probe outer awning edge across the facade span)
    use_awning = awning
    if awning is not None:
        _fr_a = bh.faces[fk]
        _La = float(_fr_a["L"])
        for _uff in (0.06, 0.22, 0.38, 0.50, 0.62, 0.78, 0.94):
            for _dd in (0.85, 1.02):
                _px = _fr_a["p0"][0] + _fr_a["ux"] * (_La * _uff) + _fr_a["nx"] * _dd
                _pz = _fr_a["p0"][1] + _fr_a["uz"] * (_La * _uff) + _fr_a["nz"] * _dd
                if scene.is_asphalt(_px, _pz):
                    use_awning = None
                    break
            if use_awning is None:
                break
    bh.add_shopfront(fk, ground_h=ground_h, sign_text=None, awning_color=use_awning)
    if not sign_key:
        return
    bg_col = tuple(awning) if awning else (36, 44, 52)
    sign_atlas_register(scene, sign_key, sign_key, bg=bg_col)
    sign_mat, uv_rect = sign_atlas_lookup(scene, sign_key)
    fr = bh.faces[fk]
    L = float(fr["L"])
    m_u = L * 0.045
    su0 = max(0.20, m_u)
    su1 = min(L - 0.20, L - m_u)
    if su1 - su0 < 1.4:
        return
    sy0 = bh.plinth_top_y + 0.05
    sh = ground_h - 0.60
    fascia_y0 = sy0 + sh + 0.02
    # Taller fascia (0.78 m) gives larger world-height lettering readable across the boulevard.
    fascia_y1 = fascia_y0 + 0.78
    fh = fascia_y1 - fascia_y0
    # 1) Full-width dark metal fascia band backing (frame_mat) across the shopfront
    mka._emit_face_quad(scene, fr, su0, su1, fascia_y0, fascia_y1, 0.082, frame_mat)
    # Slim fascia surround rails (top & bottom projecting trims)
    emit_proj_band(scene, fr, su0 - 0.04, su1 + 0.04, fascia_y0 - 0.05, fascia_y0 + 0.02, -0.02, 0.105, frame_mat, top=True, bot=False)
    emit_proj_band(scene, fr, su0 - 0.04, su1 + 0.04, fascia_y1 - 0.02, fascia_y1 + 0.05, -0.02, 0.105, frame_mat, top=False, bot=True)
    # 2) Centered aspect-clamped sign plate (512x64 cell -> crisp long German names in 0.68 m tall plate)
    plate_w = min(su1 - su0, fh * 8.0 * 1.32)
    uc = 0.5 * (su0 + su1)
    pu0, pu1 = uc - plate_w * 0.5, uc + plate_w * 0.5
    mka._emit_face_quad(scene, fr, pu0, pu1, fascia_y0 + 0.05, fascia_y1 - 0.05, 0.102, sign_mat, uv_rect=uv_rect)
    # Thin raised trim frame around the sign plate (top & bottom strips only, ultra-light)
    emit_proj_band(scene, fr, pu0 - 0.04, pu1 + 0.04, fascia_y1 - 0.055, fascia_y1 - 0.005, 0.085, 0.115, "SandstoneTrimDE" if frame_mat == "WhiteFrameDE" else "GalvSteelDE", top=True, bot=False)


def add_compact_raffstores(scene: MapScene, bh, fk: str, floors: int, bays: int, with_shop_ground: bool):
    """Burgundy Raffstore roller-shutter cassettes + partly lowered slats above compact windows."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_base = float(fr["y_base"])
    y_top = float(fr["y_top"])
    fl_h = (y_top - y_base) / max(1, floors)
    margin = min(0.85, L * 0.10)
    span = max(0.5, L - 2.0 * margin)
    bay_w = span / max(1, bays)
    win_w = min(1.55, bay_w * 0.56)
    win_h = min(1.55, fl_h * 0.54)
    start_fl = 1 if with_shop_ground else 0
    for fl in range(start_fl, floors):
        cy = y_base + fl * fl_h + fl_h * 0.54
        y0 = max(y_base + 0.35, cy - win_h * 0.5)
        y1 = min(y_top - 0.28, cy + win_h * 0.5)
        if y1 - y0 < 0.45:
            continue
        slat_y0 = y1 - (y1 - y0) * 0.26
        for b in range(bays):
            cu = margin + (b + 0.5) * bay_w
            u0, u1 = cu - win_w * 0.5, cu + win_w * 0.5
            emit_proj_band(scene, fr, u0 - 0.06, u1 + 0.06, y1 + 0.02, y1 + 0.24, 0.025, 0.095, "BurgundyShutterDE", top=True, bot=False)
            mka._emit_face_quad(scene, fr, u0, u1, slat_y0, y1 + 0.01, 0.070, "BurgundyShutterDE")


def add_deep_raffstores(scene: MapScene, bh, fk: str, floors: int, bays: int, with_shop_ground: bool):
    """Burgundy Raffstore cassettes aligned to deep recessed mapkit window layout."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    y_bot = float(fr["y_base"])
    y_top_w = float(fr["y_top"])
    nb = max(1, int(bays))
    bw = L / float(nb)
    ww = min(bw * 0.56, 1.55)
    wh = min(1.50, bh.floor_h - 1.15)
    for fl in range(1 if with_shop_ground else 0, floors):
        fl_y0 = y_bot + fl * bh.floor_h
        wy0 = fl_y0 + 0.88
        if wy0 + wh > y_top_w - 0.30:
            wy0 = max(fl_y0 + 0.2, y_top_w - 0.30 - wh)
        y0, y1 = wy0, wy0 + wh
        slat_y0 = y1 - (y1 - y0) * 0.26
        for b in range(nb):
            uc = (b + 0.5) * bw
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            emit_proj_band(scene, fr, u0 - 0.06, u1 + 0.06, y1 + 0.02, y1 + 0.24, 0.025, 0.14, "BurgundyShutterDE", top=True, bot=False)
            mka._emit_face_quad(scene, fr, u0, u1, slat_y0, y1 + 0.01, 0.040, "BurgundyShutterDE")


def add_plinth_moulding(scene: MapScene, bh, fk: str, mat: str = "SandstoneTrimDE"):
    """Near-field water-table / plinth cap moulding band along a facade base (2 quads, 8 verts)."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 3.2:
        return
    y = float(bh.plinth_top_y)
    emit_proj_band(scene, fr, -0.02, L + 0.02, y - 0.02, y + 0.115, -0.015, 0.095, mat, top=True, bot=False)


def add_downspout(scene: MapScene, bh, fk: str, u: float | None = None, mat: str = "GalvSteelDE"):
    """Slim grounded galvanized rain downspout with plinth elbow shoe & eave hopper (near-field detail)."""
    fr = bh.faces[fk]
    L = float(fr["L"])
    if L < 4.6:
        return
    uu = 0.18 if u is None else max(0.16, min(L - 0.34, float(u)))
    y_bot = float(bh.plinth_top_y) - 0.35
    y_top = float(bh.eave_y) - 0.06
    if y_top - y_bot < 2.0:
        return
    # vertical pipe (single outward face survives fast_emit_face_box sliver rule -> 4 verts)
    mka._emit_face_box(scene, fr, uu, uu + 0.085, y_bot, y_top, 0.0, 0.09, mat)
    # plinth elbow shoe + top hopper along the wall
    mka._emit_face_box(scene, fr, uu - 0.02, uu + 0.14, bh.plinth_top_y - 0.02, bh.plinth_top_y + 0.16, 0.0, 0.15, mat)
    mka._emit_face_box(scene, fr, uu - 0.02, uu + 0.16, bh.eave_y - 0.12, bh.eave_y + 0.02, 0.0, 0.145, mat)


def add_flat_roof_details(scene: MapScene, bh, corners, area: float, idx: int, skylights: int = 0, hvac: int = 0, penthouses: int = 0):
    """Skylight strips + rooftop HVAC units + stair/machine penthouses on flat membrane roofs."""
    if bh.roof != "flat" or bh.n_edges != 4:
        return
    p0, p1, p2, p3 = corners
    cx = 0.25 * (p0[0] + p1[0] + p2[0] + p3[0])
    cz = 0.25 * (p0[1] + p1[1] + p2[1] + p3[1])
    m03 = (0.5 * (p0[0] + p3[0]), 0.5 * (p0[1] + p3[1]))
    m12 = (0.5 * (p1[0] + p2[0]), 0.5 * (p1[1] + p2[1]))
    m01 = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    m32 = (0.5 * (p3[0] + p2[0]), 0.5 * (p3[1] + p2[1]))
    dux, duz = m12[0] - m03[0], m12[1] - m03[1]
    dvx, dvz = m32[0] - m01[0], m32[1] - m01[1]
    Lu = math.hypot(dux, duz) or 1.0
    Lv = math.hypot(dvx, dvz) or 1.0
    ux, uz = dux / Lu, duz / Lu
    vx, vz = dvx / Lv, dvz / Lv
    # Ensure hu axis is along longer dimension
    if Lv > Lu:
        ux, uz, vx, vz = vx, vz, ux, uz
        Lu, Lv = Lv, Lu
    deck_y = float(bh.eave_y) + 0.18
    # Elongated skylight / rooflight strips (dark curb + glazed top)
    for k in range(skylights):
        if skylights >= 3:
            frac_u = (-0.28 + 0.28 * k)
        else:
            frac_u = (-0.18 + 0.36 * k) if skylights > 1 else 0.0
        frac_v = 0.16 if (k % 2 == 0 and Lv > 9.0) else (-0.14 if Lv > 9.0 else 0.0)
        px = cx + ux * frac_u * Lu + vx * frac_v * Lv
        pz = cz + uz * frac_u * Lu + vz * frac_v * Lv
        hu = min(2.4, Lu * 0.14)
        hn = min(0.82, Lv * 0.10)
        add_oriented_box(scene, px, pz, deck_y - 0.02, deck_y + 0.22, ux, uz, hu + 0.10, hn + 0.10, "DarkMetalFrameDE", top_mat="THA7WindowAtlasDE", uv_scale=0.5)
    # Rooftop HVAC / air-handling units
    for k in range(hvac):
        frac_u = 0.30 - 0.60 * k if hvac > 1 else 0.0
        frac_v = -0.16 if k % 2 == 0 else 0.16
        px = cx + ux * frac_u * Lu + vx * frac_v * Lv
        pz = cz + uz * frac_u * Lu + vz * frac_v * Lv
        hu = min(1.7, Lu * 0.10)
        hn = min(1.25, Lv * 0.12)
        add_oriented_box(scene, px, pz, deck_y - 0.02, deck_y + 1.15, ux, uz, hu, hn, "concrete_conc", top_mat="roof_metal_de", uv_scale=0.5)
        # louvre/intake dark band on one side for readable mechanical silhouette
        emit_oriented_quad(scene, [
            (px - ux * hu + vx * (hn + 0.01), deck_y + 0.35, pz - uz * hu + vz * (hn + 0.01)),
            (px + ux * hu + vx * (hn + 0.01), deck_y + 0.35, pz + uz * hu + vz * (hn + 0.01)),
            (px + ux * hu + vx * (hn + 0.01), deck_y + 0.92, pz + uz * hu + vz * (hn + 0.01)),
            (px - ux * hu + vx * (hn + 0.01), deck_y + 0.92, pz - uz * hu + vz * (hn + 0.01)),
        ], (vx, 0.0, vz), "DarkMetalFrameDE", uv_scale=0.5)
    # Stair / machine penthouses toward one roof corner
    for k in range(penthouses):
        frac_u = 0.26 if k == 0 else -0.24
        frac_v = 0.18 if k == 0 else -0.15
        px = cx + ux * frac_u * Lu + vx * frac_v * Lv
        pz = cz + uz * frac_u * Lu + vz * frac_v * Lv
        hu = min(3.2, Lu * 0.16)
        hn = min(2.3, Lv * 0.20)
        ph = 2.35
        add_oriented_box(scene, px, pz, deck_y - 0.02, deck_y + ph, ux, uz, hu, hn, bh.wall_mat, top_mat="roof_metal_de", uv_scale=0.5)
        # capping overhang + small service door on one side
        add_oriented_box(scene, px, pz, deck_y + ph, deck_y + ph + 0.16, ux, uz, hu + 0.14, hn + 0.14, "roof_metal_de", top_mat="roof_metal_de", uv_scale=0.5)
        emit_oriented_quad(scene, [
            (px - 0.45 * ux + (hn + 0.012) * vx, deck_y + 0.02, pz - 0.45 * uz + (hn + 0.012) * vz),
            (px + 0.45 * ux + (hn + 0.012) * vx, deck_y + 0.02, pz + 0.45 * uz + (hn + 0.012) * vz),
            (px + 0.45 * ux + (hn + 0.012) * vx, deck_y + 1.98, pz + 0.45 * uz + (hn + 0.012) * vz),
            (px - 0.45 * ux + (hn + 0.012) * vx, deck_y + 1.98, pz - 0.45 * uz + (hn + 0.012) * vz),
        ], (vx, 0.0, vz), "DarkMetalFrameDE", uv_scale=0.5)


def add_building_compact(
    scene: MapScene,
    bld: dict,
    bbox,
    idx: int,
    wall_mat: str | None = None,
    roof: str | None = None,
    roof_mat: str | None = None,
    win_style: str | None = None,
    deep_primary: bool = False,
    with_balcony: bool = False,
    shop_sign: str | None = None,
    awning=None,
    erker: bool = False,
    dormers: int = 0,
    cornice: bool = True,
    string_courses: int = 1,
    entry_door: bool = False,
    tight: bool = False,
    raffstore: bool = False,
    erker_extra: bool = False,
    skylights: int = 0,
    hvac: int = 0,
    penthouses: int = 0,
    deep_sides: bool = False,
    deep_max_floors: int = 6,
    plinth_trim: bool = False,
    downspouts: bool = False,
    erker_mode: int = 0,
):
    corners_raw, _ = kbk.oriented_rect_from_poly(bld["polygon_world"])
    cx = sum(p[0] for p in corners_raw) / len(corners_raw)
    cz = sum(p[1] for p in corners_raw) / len(corners_raw)
    cur = list(corners_raw)
    corners = None
    # Maximise footprint fidelity: try the largest scale first, relaxing the asphalt clearance pad
    # (1.1 m -> 0.25 m) before shrinking further.
    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52, 0.46, 0.40):
        cand = [
            (max(bbox[0] + 1.2, min(bbox[1] - 1.2, cx + (p[0] - cx) * scale)),
             max(bbox[2] + 1.2, min(bbox[3] - 1.2, cz + (p[1] - cz) * scale)))
            for p in cur
        ]
        xs = [p[0] for p in cand]
        zs = [p[1] for p in cand]
        if (max(xs) - min(xs)) < 2.5 or (max(zs) - min(zs)) < 2.5:
            break
        if _poly_clear_of_asphalt(scene, cand, pad=1.1):
            corners = cand
            break
        if scale <= 0.82 and _poly_clear_of_asphalt(scene, cand, pad=0.45):
            corners = cand
            break
    if corners is None:
        return None

    w_mat, r_type, r_mat, w_sty = kbk.pick_kassel_materials(bld, idx)
    btype = str(bld.get("building_type") or "").lower()
    rshp = str(bld.get("roof_shape") or "").lower()
    # Keep the compact 3-wall plaster palette (cream / warm) + terracotta brick: map the rare
    # grey plaster variant to cream so no GLB pays ~45 KiB for a handful of tiny grey boxes.
    if w_mat == "plaster_grey_de":
        w_mat = "plaster_cream_de"
    # Cycle 3: authentic Kassel Vorderer Westen / Wehlheiden palette:
    # warm ochre/cream stucco + red brick; majority weathered terracotta clay roofs,
    # ~30% blue-grey slate, flat roofs pale gravel/bitumen membrane.
    if wall_mat is None:
        is_civic_mod = btype in ("office", "commercial", "retail", "school", "hospital", "industrial", "warehouse")
        if not is_civic_mod:
            opts = ["plaster_warm_de", "plaster_cream_de", "plaster_warm_de", "brick_red_de", "plaster_cream_de", "plaster_warm_de"]
            w_mat = opts[(idx * 5 + int(abs(cx) * 3 + abs(cz))) % len(opts)]
    wall_mat = wall_mat or w_mat
    if wall_mat == "plaster_grey_de":
        wall_mat = "plaster_cream_de"
    if wall_mat == "brick_red_de" and scene.name == "ks017_fachgericht_se":
        # SE block has almost no brick wall area (<600 verts); avoid paying ~133 KiB of red-brick PBR maps
        # so the GLB upgrades to crisp 512 px textures on warm/cream plaster.
        wall_mat = "plaster_warm_de"

    h_total = float(bld.get("height_m") or 10.0)
    roof_explicit = roof is not None
    roof = roof or r_type
    modern_types = (
        "commercial", "retail", "office", "supermarket", "industrial", "warehouse",
        "parking", "school", "hospital", "kindergarten", "garages", "carport", "kiosk",
    )
    roof_pre_allow = 2.6 if roof in ("gable", "hip") else 0.4
    floors_pre = max(1, min(11, int(round(max(3.2, h_total - roof_pre_allow) / 3.15))))
    roof_converted = False
    if (not roof_explicit) and roof == "flat" and "flat" not in rshp and btype not in modern_types and floors_pre <= 8:
        # Restore authentic pitched Gruenderzeit roofs where mapkit defaulted tall res blocks to flat
        roof = "hip" if idx % 3 == 0 else "gable"
        roof_converted = True
    if roof == "mansard":
        roof = "gable"
    roof_mat = roof_mat or r_mat
    if roof == "flat":
        roof_mat = "roof_metal_de"
    elif roof_converted:
        roof_mat = "roof_slate_de" if (idx % 3 == 0) else "roof_clay_de"
    elif roof_mat not in ("roof_clay_de", "roof_slate_de", "roof_metal_de"):
        roof_mat = "roof_slate_de" if (idx % 4 == 0) else "roof_clay_de"
    win_style = win_style or w_sty

    roof_allow = 2.6 if roof in ("gable", "hip") else 0.4
    wall_h = max(3.2, h_total - roof_allow)
    floors = max(1, min(11, int(round(wall_h / 3.15))))
    floor_h = max(2.75, min(3.85, wall_h / floors))

    bname = str(bld.get("id") or f"b{idx}").replace("/", "_").replace(" ", "_")[:28]
    bh = scene.add_building(
        corners,
        floors=floors,
        floor_h=floor_h,
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=0.65,
        mask=False,
        collider=True,
        name=f"b_{idx:03d}_{bname}",
    )

    area = float(bld.get("area_m2") or 50.0)
    frame = "WhiteFrameDE" if wall_mat.startswith("plaster") or wall_mat in ("brick_red_de", "brick_sand_de") else "DarkMetalFrameDE"
    if frame == "WhiteFrameDE" and win_style == "ribbon":
        frame = "DarkMetalFrameDE"

    face_ids = [str(i) for i in range(bh.n_edges)]
    longest = max(face_ids, key=lambda fk: bh.faces[fk]["L"])
    # Cycle 5: classify hidden party-wall faces (fully swallowed by adjacent buildings) so we
    # never spend window vertices inside walls that nobody can see.
    built_polys = getattr(scene, "_ks_built_polys", None)
    if built_polys is None:
        built_polys = []
        scene._ks_built_polys = built_polys
    own_fp = bh.footprint
    blocked_faces = set()
    for fk in face_ids:
        if _face_fully_blocked(bh.faces[fk], own_fp, built_polys):
            blocked_faces.add(fk)
    # If the nominal longest face is buried, pick the longest EXPOSED face as the primary street face.
    if longest in blocked_faces:
        exp_ids = [fk for fk in face_ids if fk not in blocked_faces]
        if exp_ids:
            longest = max(exp_ids, key=lambda fk: bh.faces[fk]["L"])
    # Cycle 5: prefer a street-facing exposed long face (fixes corner blocks whose longest face
    # points into a courtyard, e.g. way/182711478). Probe outward at 1.5..12 m for GM_ASPHALT.
    exp_ids = [fk for fk in face_ids if fk not in blocked_faces]
    if exp_ids:
        maxL = max(float(bh.faces[fk]["L"]) for fk in exp_ids)
        best_street = None
        for fk in exp_ids:
            fr_q = bh.faces[fk]
            Lq = float(fr_q["L"])
            if Lq < maxL * 0.78 or Lq < 3.6:
                continue
            road_score = 999.0
            for d in (2.0, 3.5, 5.0, 6.5, 8.0, 10.0, 12.0):
                for lat in (0.0, -0.25 * Lq, 0.25 * Lq):
                    u_q = 0.5 * Lq + lat
                    px_q = fr_q["p0"][0] + fr_q["ux"] * u_q + fr_q["nx"] * d
                    pz_q = fr_q["p0"][1] + fr_q["uz"] * u_q + fr_q["nz"] * d
                    if scene.is_asphalt(px_q, pz_q):
                        road_score = min(road_score, d)
            if road_score < 999.0:
                cand = (road_score, -Lq, fk)
                if best_street is None or cand < best_street:
                    best_street = cand
        if best_street is not None:
            longest = best_street[2]

    # Cycle 5: consider secondary faces (side-street / corner facades) for Erker bays & deep glazing.
    sec_face_candidates = sorted(
        [fk for fk in face_ids if fk != longest and fk not in blocked_faces and float(bh.faces[fk]["L"]) >= 7.2],
        key=lambda fk: -float(bh.faces[fk]["L"]),
    )

    for fk in face_ids:
        L = float(bh.faces[fk]["L"])
        if L < 3.6:
            continue
        if fk in blocked_faces:
            continue
        is_prim = (fk == longest)
        if area < 22.0:
            bays = 1
            win_floor_ids = [min(1, floors - 1)]
        elif tight:
            bays = max(1, min(4 if is_prim else 3, int(round(L / (5.8 if is_prim else 7.0)))))
            win_floor_ids = list(range(min(floors, 4)))
        else:
            bays = max(1, min(6 if is_prim else 4, int(round(L / (3.9 if is_prim else 5.0)))))
            win_floor_ids = list(range(min(floors, 4)))

        did_shop = False
        did_entry = False
        if is_prim and shop_sign is not None and L >= 6.8:
            if floors >= 2:
                gh = min(floor_h + 0.35, 3.65)
            else:
                gh = max(2.20, floor_h - 0.26)
            add_shopfront_batched(scene, bh, fk, ground_h=gh, sign_key=shop_sign, awning=awning)
            did_shop = True
        elif is_prim and entry_door and floors >= 2 and L >= 6.2:
            bh.add_entry_door(fk, with_canopy=(idx % 5 == 0), frame_mat=frame)
            did_entry = True

        # Cycle 4: deep recessed true-3D window grids cover ALL upper floors on primary hero faces
        # (and optionally corner/side-street faces), never stopping at 2 floors.
        want_deep = (is_prim and deep_primary and floors >= 2 and L >= 5.0) or (
            deep_sides and not is_prim and floors >= 2 and L >= 6.2 and float(bld.get("area_m2") or 0) >= 140.0
        )
        if want_deep:
            nb_deep = min(bays, 3 if tight else 5)
            fl_list = list(range(min(floors, deep_max_floors)))
            if did_shop or (did_entry and is_prim):
                fl_list = [f for f in fl_list if f > 0]
            if not fl_list:
                fl_list = [0]
            bh.add_window_grid(fk, floors=fl_list, bays=nb_deep, style="casement_de" if win_style != "ribbon" else "ribbon", recess=0.11, frame_mat=frame)
            if raffstore:
                add_deep_raffstores(scene, bh, fk, floors=max(fl_list) + 1, bays=nb_deep, with_shop_ground=(did_shop or did_entry))
            if is_prim and with_balcony and bays >= 3 and floors >= 3:
                bh.add_balcony_stack(
                    fk,
                    bay_indices=[min(bays, 3) // 2],
                    floors=[1, 2],
                    depth=1.05,
                    style="chamfered_concrete",
                    parapet_h=1.0,
                    flowers="lush" if idx % 3 == 0 else "none",
                )
        else:
            kbk._emit_compact_facade_windows(
                scene,
                bh,
                fk,
                floors=len(win_floor_ids),
                bays=bays,
                with_shop_ground=(did_shop or did_entry),
                frame_mat=frame,
            )
            if raffstore and L >= 4.2:
                add_compact_raffstores(scene, bh, fk, floors=len(win_floor_ids), bays=bays, with_shop_ground=(did_shop or did_entry))

    bh.flush_faces()
    # Register this building's footprint for subsequent hidden-face detection
    fx = [float(q[0]) for q in own_fp]
    fz = [float(q[1]) for q in own_fp]
    built_polys.append((own_fp, min(fx), max(fx), min(fz), max(fz)))

    # Cycle 2/3/4/5 architectural ornamentation
    if cornice and h_total >= 8.6 and area >= 55.0:
        trim_mat = "KasselOchreTrimDE" if wall_mat == "plaster_cream_de" else "StuccoCorniceDE"
        add_eave_cornice(scene, bh, mat=trim_mat)
        fr_p = bh.faces[longest]
        if string_courses >= 1 and float(fr_p["L"]) >= 6.0 and bh.floors >= 2:
            add_string_course(scene, fr_p, bh.plinth_top_y + bh.floor_h, mat=trim_mat)
        if string_courses >= 2 and float(fr_p["L"]) >= 8.0 and bh.floors >= 3:
            add_string_course(scene, fr_p, bh.plinth_top_y + 2.0 * bh.floor_h, mat=trim_mat)
    # Cycle 5: near-field facade articulation — plinth water-table moulding + galvanized downspouts
    if h_total >= 7.8 and area >= 45.0:
        trim_base = "SandstoneTrimDE" if wall_mat in ("plaster_cream_de", "brick_red_de") else "StuccoCorniceDE"
        if plinth_trim:
            for fk in face_ids:
                if fk not in blocked_faces:
                    add_plinth_moulding(scene, bh, fk, mat=trim_base)
        if downspouts:
            fr_p = bh.faces[longest]
            Lp = float(fr_p["L"])
            if Lp >= 6.0:
                # Two corner downspouts on the primary facade for projected>~14m blocks, else one
                if Lp >= 14.0:
                    add_downspout(scene, bh, longest, u=0.22)
                    add_downspout(scene, bh, longest, u=Lp - 0.34)
                else:
                    add_downspout(scene, bh, longest, u=0.22)
            # One downspout on an exposed secondary face (corner pipe)
            if sec_face_candidates:
                sk = sec_face_candidates[0]
                add_downspout(scene, bh, sk, u=0.20)
    if roof == "flat" and area >= 90.0:
        # Parapet coping trim on flat commercial/institutional decks
        for i in range(bh.n_edges):
            fr = bh.faces[str(i)]
            if float(fr["L"]) >= 2.4:
                emit_proj_band(scene, fr, -0.02, float(fr["L"]) + 0.02, bh.eave_y + 0.46, bh.eave_y + 0.58, -0.01, 0.19, "SandstoneTrimDE" if wall_mat == "plaster_cream_de" else "roof_metal_de", top=True, bot=False)
    if erker and float(bh.faces[longest]["L"]) >= 6.4 and bh.floors >= 3:
        add_erker_bay(scene, bh, longest, frame_mat=frame)
    if erker_extra and bh.floors >= 3:
        # Cycle 5: corner/side-street Erker bays (up to `erker_mode` extra: 1 or 2) on exposed secondary faces
        n_extra = 2 if erker_mode >= 2 else (1 if erker_mode == 1 or erker_extra else 0)
        for sk in sec_face_candidates[:max(1, n_extra)]:
            add_erker_bay(scene, bh, sk, frame_mat=frame)
    if dormers > 0 and roof in ("gable", "hip") and bh.roof_h >= 2.0 and floors >= 2:
        add_roof_dormers(scene, bh, longest, count=dormers, roof_mat=roof_mat, frame_mat=frame)
    if skylights > 0 or hvac > 0 or penthouses > 0:
        add_flat_roof_details(scene, bh, corners, area, idx, skylights=skylights, hvac=hvac, penthouses=penthouses)

    return bh


# ==============================================================================
# Tram rails, boulevard corridor, catenary spans & street furniture
# ==============================================================================

def add_tram_rails_clipped(scene: MapScene, gt: dict, x_min: float, x_max: float, z_min: float = -6950.0, z_max: float = -6480.0):
    """FSB tram track centerlines -> twin steel rails (gauge 1.435m) + cobble/sett track bed strip.

    Rails & track bed use RM_* materials (exempt from road_hits) and are sampled per-corner
    on the live FSB surface (+0.018..0.024 m). Works in the central median (non-asphalt
    FSB mat 9 / heightfield) as well as asphalt street trackage (Goethestraße).
    """
    gauge_half = 0.7175
    rail_half = 0.048
    bed_half = 1.34

    def _emit_strip(ax, az, bx, bz, off_center: float, half_w: float, mat: str, lift: float, uv_scale: float):
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.25:
            return
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        sub = max(1, int(math.ceil(L / 4.0)))
        for k in range(sub):
            u0, u1 = k / sub, (k + 1) / sub
            qax = ax + dx * u0 + nx * off_center
            qaz = az + dz * u0 + nz * off_center
            qbx = ax + dx * u1 + nx * off_center
            qbz = az + dz * u1 + nz * off_center
            mid_z = 0.5 * (qaz + qbz)
            if mid_z < z_min or mid_z > z_max:
                continue
            ex0a, ez0a = qax - nx * half_w, qaz - nz * half_w
            ex0b, ez0b = qax + nx * half_w, qaz + nz * half_w
            ex1a, ez1a = qbx - nx * half_w, qbz - nz * half_w
            ex1b, ez1b = qbx + nx * half_w, qbz + nz * half_w
            # Rails/decals are RM_* (exempt from road_hits). Keep vertices strictly <= +0.038 m
            # over live GM_ASPHALT where present (audit RM lift window +0.005..+0.040 m);
            # use FSB road-or-ground surface for median / cobble trackage.
            def _v_y(px, pz):
                if scene.is_asphalt(px, pz):
                    return scene.fsb.surface_y(px, pz, mode="road") + min(0.037, lift)
                gy = max(scene.ground_y(px, pz), scene.fsb.surface_y(px, pz, mode="road"))
                return gy + max(0.010, lift * 0.62)
            ya0 = _v_y(ex0a, ez0a)
            ya1 = _v_y(ex0b, ez0b)
            yb0 = _v_y(ex1a, ez1a)
            yb1 = _v_y(ex1b, ez1b)
            q0 = scene.to_local(ex0a, ya0, ez0a)
            q1 = scene.to_local(ex0b, ya1, ez0b)
            q2 = scene.to_local(ex1b, yb1, ez1b)
            q3 = scene.to_local(ex1a, yb0, ez1a)
            scene.mesh.add_quad_auto_uv(q0, q1, q2, q3, mat, uv_scale=uv_scale, force_up=True)

    for tr in gt["fsb"].get("tram_rails", []):
        pts = tr.get("pts", [])
        # Subdivide long partial segments to ~5 m pieces while staying inside block bbox
        for a, b in zip(pts, pts[1:]):
            ax, _ay, az = float(a[0]), float(a[1]), float(a[2])
            bx, _by, bz = float(b[0]), float(b[1]), float(b[2])
            if max(ax, bx) < x_min or min(ax, bx) > x_max:
                continue
            if max(az, bz) < z_min - 20.0 or min(az, bz) > z_max + 20.0:
                continue
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.3:
                continue
            t0, t1 = 0.0, 1.0
            if bx != ax:
                if bx > ax:
                    t0 = max(t0, (x_min - ax) / (bx - ax))
                    t1 = min(t1, (x_max - ax) / (bx - ax))
                else:
                    t0 = max(t0, (ax - x_min) / (ax - bx))
                    t1 = min(t1, (ax - x_max) / (ax - bx))
            if t0 >= t1 - 1e-4:
                continue
            p0x = ax + dx * t0
            p0z = az + dz * t0
            p1x = ax + dx * t1
            p1z = az + dz * t1
            seg_len = math.hypot(p1x - p0x, p1z - p0z)
            nsub = max(1, int(math.ceil(seg_len / 5.0)))
            for k in range(nsub):
                u0, u1 = k / nsub, (k + 1) / nsub
                qax = p0x + (p1x - p0x) * u0
                qaz = p0z + (p1z - p0z) * u0
                qbx = p0x + (p1x - p0x) * u1
                qbz = p0z + (p1z - p0z) * u1
                # Cobble/sett track bed strip (RM_* decal at +0.012 m on asphalt, +0.008 on median)
                _emit_strip(qax, qaz, qbx, qbz, 0.0, bed_half, "RM_TrackBedSettDE", 0.014, 0.5)
                # Twin steel rails at gauge offsets (+0.024 m)
                _emit_strip(qax, qaz, qbx, qbz, -gauge_half, rail_half, "RM_TramRailDE", 0.026, 0.5)
                _emit_strip(qax, qaz, qbx, qbz, +gauge_half, rail_half, "RM_TramRailDE", 0.026, 0.5)


def add_zebra_rm(scene: MapScene, cx: float, cz_center: float, width_road=20.0, band_len=3.2, n_bars=7):
    """German zebra crossing across the boulevard using RM_ZebraStripeDE at +0.018m over asphalt."""
    pitch = band_len / n_bars
    bar_w = pitch * 0.52
    z0 = cz_center - width_road * 0.5
    z1 = cz_center + width_road * 0.5
    nz = 6
    for k in range(n_bars):
        bx = cx - band_len * 0.5 + (k + 0.5) * pitch
        xa, xb = bx - bar_w * 0.5, bx + bar_w * 0.5
        for iz in range(nz):
            za = z0 + (z1 - z0) * iz / nz
            zb = z0 + (z1 - z0) * (iz + 1) / nz
            if not scene.is_asphalt(bx, 0.5 * (za + zb)):
                continue
            ya = scene.road_y(xa, za) + 0.018
            yb = scene.road_y(xb, za) + 0.018
            yc = scene.road_y(xb, zb) + 0.018
            yd = scene.road_y(xa, zb) + 0.018
            add_quad_w(scene, (xa, ya, za), (xb, yb, za), (xb, yc, zb), (xa, yd, zb), "RM_ZebraStripeDE", uv_scale=1.0, force_up=True)


def add_smooth_curb_run(scene: MapScene, side: float, xa: float, xb: float, roff: float):
    """Smooth curvature-free granite kerb + paver sidewalk along x in [xa, xb].

    Cycle 3: 1.1 m station spacing for the top kerb cap (curb_wavy audit samples top-facing
    BordsteinGranitDE triangles per 1.0 m bin -> step <= 0.031 m), while vertical kerb faces,
    paver strip & skirt are merged at ~2.2 m spacing to cut vertex cost ~50%.
    """
    if xb - xa < 14.0:
        return
    n_pts = max(2, min(180, int((xb - xa) / 1.1) + 1))
    base_pts = []
    for k in range(n_pts):
        x = xa + (xb - xa) * k / (n_pts - 1)
        zc = _z_allee(x)
        wz = zc + side * (roff + 0.35)
        base_pts.append((x, wz))
    xs = [p[0] for p in base_pts]
    gys = [scene.ground_y(p[0], p[1]) for p in base_pts]
    xm = sum(xs) / len(xs)
    ym = sum(gys) / len(gys)
    num = sum((x - xm) * (y - ym) for x, y in zip(xs, gys))
    den = sum((x - xm) ** 2 for x in xs) or 1.0
    slope = max(-0.028, min(0.028, num / den))

    def y_fit(x):
        return ym + slope * (x - xm)

    curb_h = 0.12
    half_w = 0.13
    # Per-fine-segment geometry & clearance flag
    segs = []
    for i in range(len(base_pts) - 1):
        x0, z0 = base_pts[i]
        x1, z1 = base_pts[i + 1]
        y0 = y_fit(x0)
        y1 = y_fit(x1)
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / L, dx / L
        if nz * side < 0:
            nx, nz = -nx, -nz
        ok = True
        for xx, zz in ((x0, z0), (0.5 * (x0 + x1), 0.5 * (z0 + z1)), (x1, z1)):
            for off in (-half_w, 0.0, half_w, half_w + 0.6, half_w + 1.4, half_w + 2.2):
                if scene.is_asphalt(xx + nx * off, zz + nz * off):
                    ok = False
                    break
            if not ok:
                break
        segs.append({"x0": x0, "z0": z0, "x1": x1, "z1": z1, "y0": y0, "y1": y1, "nx": nx, "nz": nz, "ok": ok})

    def P(s, x, y, z, off):
        return (x + s["nx"] * off, y, z + s["nz"] * off)

    def emit(l0, l1, r1, r0, mat, up=False):
        la = scene.to_local(*l0)
        lb = scene.to_local(*l1)
        lc = scene.to_local(*r1)
        ld = scene.to_local(*r0)
        scene.mesh.add_quad_auto_uv(la, lb, lc, ld, mat, uv_scale=0.5, force_up=up)

    # 1) Top kerb cap at fine 1.1 m resolution
    for s in segs:
        if not s["ok"]:
            continue
        x0, z0, y0, x1, z1, y1 = s["x0"], s["z0"], s["y0"], s["x1"], s["z1"], s["y1"]
        a0_in = P(s, x0, y0 + curb_h, z0, -half_w)
        a0_out = P(s, x0, y0 + curb_h, z0, half_w)
        a1_in = P(s, x1, y1 + curb_h, z1, -half_w)
        a1_out = P(s, x1, y1 + curb_h, z1, half_w)
        emit(a0_in, a1_in, a1_out, a0_out, "BordsteinGranitDE", up=True)

    # 2) Vertical kerb faces, paver sidewalk & buried skirt at coarse 2-segment pairs (~2.2 m)
    i = 0
    nseg = len(segs)
    while i < nseg:
        if not segs[i]["ok"]:
            i += 1
            continue
        j = i
        while j + 1 < nseg and (j - i) < 2 and segs[j + 1]["ok"]:
            j += 1
        s0, s1 = segs[i], segs[j]
        x0, z0, y0 = s0["x0"], s0["z0"], s0["y0"]
        x1, z1, y1 = s1["x1"], s1["z1"], s1["y1"]
        nx, nz = s0["nx"], s0["nz"]  # both fine segments share the same alley tangent normal

        def Pc(x, y, z, off):
            return (x + nx * off, y, z + nz * off)

        emit(Pc(x0, y0 - 0.45, z0, -half_w), Pc(x1, y1 - 0.45, z1, -half_w), Pc(x1, y1 + curb_h, z1, -half_w), Pc(x0, y0 + curb_h, z0, -half_w), "BordsteinGranitDE", up=False)
        emit(Pc(x0, y0 + curb_h, z0, half_w), Pc(x1, y1 + curb_h, z1, half_w), Pc(x1, y1 - 0.45, z1, half_w), Pc(x0, y0 - 0.45, z0, half_w), "BordsteinGranitDE", up=False)
        emit(Pc(x0, y0 + 0.085, z0, half_w), Pc(x1, y1 + 0.085, z1, half_w), Pc(x1, y1 + 0.085, z1, half_w + 2.2), Pc(x0, y0 + 0.085, z0, half_w + 2.2), "concrete_block_de", up=True)
        emit(Pc(x0, y0 + 0.085, z0, half_w + 2.2), Pc(x1, y1 + 0.085, z1, half_w + 2.2), Pc(x1, y1 - 0.45, z1, half_w + 2.2), Pc(x0, y0 - 0.45, z0, half_w + 2.2), "plinth_dark_de", up=False)
        i = j + 1


# Cycle 5: continuous sidewalk/kerb runs re-scanned against live GM_ASPHALT + building footprints
# (was fragmented with large gaps; now fitted with the exact scanned runs; segments < 14 m skipped by builder).
CLEAR_CURB_N = [(4252, 4377, 12.75), (4384, 4453, 13.0), (4460, 4497, 16.0), (4531, 4618, 15.75), (4625, 4714, 17.0), (4717, 4754, 12.0), (4758, 4842, 14.0), (4853, 4945, 16.25)]
CLEAR_CURB_S = [(4252, 4285, 10.5), (4288, 4303, 20.5), (4304, 4403, 13.25), (4404, 4462, 15.75), (4485, 4674, 12.5), (4689, 4823, 15.0), (4838, 4945, 15.75)]


def add_catenary_span(scene: MapScene, pa, pb, y_a: float, y_b: float, drop_to_y=None):
    """Cross-boulevard catenary span wire with hanger droppers + porcelain tension insulators."""
    xa, za = pa
    xb, zb = pb
    L = math.hypot(xb - xa, zb - za) or 1.0
    nx, nz = -(zb - za) / L, (xb - xa) / L
    h = 0.036
    # Vertical ribbon (visible from side/front)
    add_quad_w(scene, (xa, y_a - h, za), (xa, y_a + h, za), (xb, y_b + h, zb), (xb, y_b - h, zb), "CatenaryWireDE", uv_scale=0.5)
    # Horizontal ribbon (visible from above)
    add_quad_w(
        scene,
        (xa - nx * h, y_a, za - nz * h), (xa + nx * h, y_a, za + nz * h),
        (xb + nx * h, y_b, zb + nz * h), (xb - nx * h, y_b, zb - nz * h),
        "CatenaryWireDE", uv_scale=0.5, force_up=True,
    )
    # White ceramic tension insulators near both mast anchors
    for (px, pz, py, sgn) in ((xa, za, y_a, 1.0), (xb, zb, y_b, -1.0)):
        ix = px + (xb - xa) / L * 0.22 * sgn
        iz = pz + (zb - za) / L * 0.22 * sgn
        wcylinder(scene, ix, iz, py - 0.15, py + 0.15, 0.050, "PorcelainInsulatorDE", segs=5)
    # Vertical droppers down to contact wire height (two contact wires at ±1.3 m)
    if drop_to_y is not None:
        for frac in (0.28, 0.50, 0.72):
            dx = xa + (xb - xa) * frac
            dz = za + (zb - za) * frac
            dy = y_a + (y_b - y_a) * frac
            for off_c in (-0.22, 0.22):
                ox = dx + nx * off_c
                oz = dz + nz * off_c
                add_quad_w(
                    scene,
                    (ox - 0.014, drop_to_y, oz), (ox + 0.014, drop_to_y, oz),
                    (ox + 0.014, dy, oz), (ox - 0.014, dy, oz),
                    "CatenaryWireDE", uv_scale=0.5,
                )


def _allee_north_lamp_owner(side: float) -> int:
    """Deterministic ownership bit for x<4600 scenes: +1 side = NW (id 1), -1 side = SW (id 2)."""
    return 1 if side > 0 else 2


def _compute_allee_masts(scene: MapScene, x_min: float, x_max: float, all_bld_polys: list):
    """Deterministic catenary mast positions along Wilhelmshoeher Allee for x in [x_min, x_max], both sides."""
    out = {-1.0: [], 1.0: []}
    for side in (-1.0, 1.0):
        xm = x_min + 15.0
        while xm <= x_max - 10.0:
            zc = _z_allee(xm)
            placed = None
            for extra in (12.5, 13.5, 14.5, 15.5, 16.5, 17.5):
                wz = zc + side * extra
                if _rect_clear(scene, xm, wz, 0.85, 0.85) and not _near_buildings(xm, wz, all_bld_polys, pad=1.0):
                    placed = wz
                    break
            if placed is not None:
                out[side].append((xm, placed, zc))
            xm += 36.0
    return out


def _emit_allee_mast(scene: MapScene, xm: float, wz: float, zc: float, side: float):
    gy = scene.ground_y(xm, wz)
    wcylinder(scene, xm, wz, gy - 0.5, gy + 0.35, 0.15, "plinth_dark_de", segs=8)
    wcylinder(scene, xm, wz, gy + 0.30, gy + 7.6, 0.105, "CatenaryMastDE", segs=8)
    arm_end_z = zc + side * 1.6
    wbox(scene, xm - 0.055, gy + 6.92, min(wz, arm_end_z), xm + 0.055, gy + 7.10, max(wz, arm_end_z), "CatenaryMastDE")
    for tr_off in (-1.3, 1.3):
        tz = zc + tr_off
        wbox(scene, xm - 0.035, gy + 5.95, tz - 0.035, xm + 0.035, gy + 6.95, tz + 0.035, "CatenaryWireDE")
        # Ceramic insulator at cross-arm dropper top
        wcylinder(scene, xm, tz, gy + 6.86, gy + 7.00, 0.042, "PorcelainInsulatorDE", segs=5)
    # Tension stay rod from pole top to cross-arm
    add_quad_w(
        scene,
        (xm, gy + 6.05, wz), (xm, gy + 6.85, zc + side * 2.2),
        (xm + 0.03, gy + 6.85, zc + side * 2.2), (xm + 0.03, gy + 6.05, wz),
        "CatenaryWireDE", uv_scale=0.5,
    )
    return (xm, wz, gy + 6.05, zc, gy)


def add_boulevard_corridor(
    scene: MapScene,
    gt: dict,
    x_min: float,
    x_max: float,
    bld_polys: list,
    z_min: float = -6950.0,
    z_max: float = -6480.0,
    side_owner: float | None = None,
    all_bld_polys: list | None = None,
    span_owner: bool = True,
    lamp_owner: float | None = None,
):
    """Curbs, catenary masts/span & contact wires, rails, lamps for x in [x_min, x_max].

    `side_owner`: if set (+1.0 or -1.0), this scene emits ONLY that side's curb/masts/lamps
    (used to split the NW/SW Allee halves without duplicate geometry). `span_owner` controls
    emission of cross-boulevard span wires; `lamp_owner` optionally restricts lamp emission.
    """
    add_tram_rails_clipped(scene, gt, x_min, x_max, z_min, z_max)

    probe_polys = all_bld_polys if all_bld_polys is not None else bld_polys
    sides_all = (-1.0, 1.0)
    masts_all = _compute_allee_masts(scene, x_min, x_max, probe_polys) if side_owner is not None else None

    masts_by_side = {-1.0: [], 1.0: []}
    for side, runs in ((-1.0, CLEAR_CURB_N), (1.0, CLEAR_CURB_S)):
        if side_owner is not None and side != side_owner:
            continue
        for rx0, rx1, roff in runs:
            xa = max(rx0, x_min)
            xb = min(rx1, x_max)
            add_smooth_curb_run(scene, side, xa, xb, roff)

        m_top = []
        if masts_all is not None:
            mast_list = masts_all[side]
        else:
            mast_list = []
            xm = x_min + 15.0
            while xm <= x_max - 10.0:
                zc = _z_allee(xm)
                for extra in (12.5, 13.5, 14.5, 15.5, 16.5, 17.5):
                    wz = zc + side * extra
                    if _rect_clear(scene, xm, wz, 0.85, 0.85) and not _near_buildings(xm, wz, probe_polys, pad=1.0):
                        mast_list.append((xm, wz, zc))
                        break
                xm += 36.0
        for (xm, wz, zc) in mast_list:
            mt = _emit_allee_mast(scene, xm, wz, zc, side)
            m_top.append(mt)
            masts_by_side[side].append((xm, wz, scene.ground_y(xm, wz), zc))
        for (xa, za, ya, zca, _gya), (xb, zb, yb, zcb, _gyb) in zip(m_top, m_top[1:]):
            if xb - xa > 80.0:
                continue
            for tr_off in (-1.3, 1.3):
                z_a = zca + tr_off
                z_b = zcb + tr_off
                # One thin ribbon per contact wire (single-sided vertical strip)
                add_quad_w(
                    scene,
                    (xa, ya - 0.035, z_a), (xa, ya + 0.005, z_a),
                    (xb, yb + 0.005, z_b), (xb, yb - 0.035, z_b),
                    "CatenaryWireDE", uv_scale=0.5,
                )

    # Cross-boulevard span wires: emitted once per span by the owning scene
    if side_owner is not None:
        north = [(m[0], m[1], m[2]) for m in masts_all[-1.0]]
        south = [(m[0], m[1], m[2]) for m in masts_all[1.0]]
    else:
        north = [(m[0], m[1], m[3]) for m in masts_by_side[-1.0]]
        south = [(m[0], m[1], m[3]) for m in masts_by_side[1.0]]
    if span_owner:
        for (x_n, z_n, zc_n) in north:
            best = None
            for (x_s, z_s, zc_s) in south:
                dx = abs(x_s - x_n)
                if dx < 12.0 and (best is None or dx < best[0]):
                    gy_n = scene.ground_y(x_n, z_n)
                    gy_s = scene.ground_y(x_s, z_s)
                    best = (dx, x_s, z_s, gy_s, zc_s, gy_n)
            if best is not None:
                _, x_s, z_s, gy_s, zc_s, gy_n = best
                y_n = gy_n + 7.30
                y_s = gy_s + 7.30
                add_catenary_span(scene, (x_n, z_n), (x_s, z_s), y_n, y_s, drop_to_y=0.5 * (gy_n + gy_s) + 6.05)

    # Custom LED street lamp masts on verified clear spots (every ~34m)
    xl = x_min + 14.0
    li = 0
    while xl <= x_max - 10.0:
        zc = _z_allee(xl)
        for side in (-1.0, 1.0):
            if lamp_owner is not None and side != lamp_owner:
                continue
            for extra in (14.0, 15.0, 16.0, 17.0):
                wx = xl + (li % 2) * 4.0
                wz = zc + side * extra
                if _rect_clear(scene, wx, wz, 0.9, 0.9) and not _near_buildings(wx, wz, probe_polys, pad=1.0):
                    if scene.register_lamp(wx, wz, min_dedup_m=18.0):
                        gy = scene.ground_y(wx, wz)
                        wcylinder(scene, wx, wz, gy - 0.35, gy + 0.55, 0.13, "plinth_dark_de", segs=8)
                        wcylinder(scene, wx, wz, gy + 0.50, gy + 8.0, 0.065, "GalvSteelDE", segs=8)
                        arm_z = zc + side * 13.0
                        wbox(scene, wx - 0.05, gy + 7.85, min(wz, arm_z), wx + 0.05, gy + 7.98, max(wz, arm_z), "GalvSteelDE")
                        wbox(scene, wx - 0.16, gy + 7.78, arm_z - 0.42, wx + 0.16, gy + 7.92, arm_z + 0.42, "DarkMetalFrameDE")
                        break
        xl += 34.0
        li += 1


def add_tree_safe(scene: MapScene, existing_trees: list, wx: float, wz: float, species="linden", scale=0.9, bld_polys=None, min_sep=9.0):
    """Add native tree only if off asphalt, away from buildings, and >= min_sep from other trees."""
    if bld_polys and _near_buildings(wx, wz, bld_polys, pad=1.5):
        return False
    if not _rect_clear(scene, wx, wz, 0.6, 0.6):
        return False
    for tx, tz in existing_trees:
        if math.hypot(wx - tx, wz - tz) < min_sep:
            return False
    scene.add_tree((wx, wz), species=species, scale=scale, yaw_deg=(wx * 37.0 + wz * 13.0) % 360.0)
    existing_trees.append((wx, wz))
    return True


def add_boulevard_trees(
    scene: MapScene,
    x_min: float,
    x_max: float,
    existing_trees: list,
    bld_polys: list,
    side_owner: float | None = None,
    masts: list | None = None,
):
    """Dense native linden/oak avenue rows along both clear sidewalk bands (~10.5 m spacing)."""
    x = x_min + 11.0
    idx = 0
    sides = (-1.0, 1.0) if side_owner is None else (side_owner,)
    while x <= x_max - 9.0:
        zc = _z_allee(x)
        for side in sides:
            sp = "linden" if idx % 3 != 0 else "oak"
            for extra in (12.4, 13.0, 13.6, 14.2, 14.8, 15.4, 16.0, 16.6, 17.2, 17.8):
                wx = x + (0.0 if idx % 2 == 0 else 0.6)
                wz = zc + side * extra
                if masts and any(math.hypot(wx - mx, wz - mz) < 2.4 for (mx, mz, *_r) in masts):
                    continue
                if add_tree_safe(scene, existing_trees, wx, wz, species=sp, scale=0.88 + 0.06 * (idx % 3), bld_polys=bld_polys, min_sep=10.0):
                    idx += 1
                    break
        x += 10.5

    # Secondary row on the wide outer sidewalk where clear (sparse, keeps canopy continuous)
    x2 = x_min + 16.0
    while x2 <= x_max - 12.0:
        zc = _z_allee(x2)
        for side in sides:
            for extra in (19.6, 20.4, 21.2, 18.4):
                wz = zc + side * extra
                sp = "oak" if (int(x2) // 10) % 2 == 0 else "linden"
                if add_tree_safe(scene, existing_trees, x2, wz, species=sp, scale=0.84 + 0.05 * ((int(x2) // 10) % 3), bld_polys=bld_polys, min_sep=10.0):
                    break
        x2 += 21.0


def _goethe_centerline_z(gt: dict, x: float) -> float | None:
    """Goethestraße double-track centerline z(x) from FSB rails 114 & 729."""
    zs = []
    for tr in gt["fsb"].get("tram_rails", []):
        if int(tr.get("rail_idx", -1)) in (114, 729):
            pts = tr.get("pts", [])
            for a, b in zip(pts, pts[1:]):
                if min(a[0], b[0]) <= x <= max(a[0], b[0]) and abs(b[0] - a[0]) > 0.05:
                    t = (x - a[0]) / (b[0] - a[0])
                    zs.append(a[2] + t * (b[2] - a[2]))
                    break
    return (sum(zs) / len(zs)) if zs else None


def add_goethe_trees(scene: MapScene, gt: dict, x_min: float, x_max: float, existing_trees: list, bld_polys: list):
    """Street trees flanking the Goethestraße tram curve (clear bands outside the asphalt ribbon)."""
    x = x_min
    idx = 0
    while x <= x_max:
        zc = _goethe_centerline_z(gt, x)
        if zc is not None:
            z_p = _goethe_centerline_z(gt, min(x_max, x + 2.0))
            z_m = _goethe_centerline_z(gt, max(x_min, x - 2.0))
            tx, tz = 4.0, (z_p if z_p is not None else zc) - (z_m if z_m is not None else zc)
            L = math.hypot(tx, tz) or 1.0
            ux, uz = tx / L, tz / L
            nx, nz = -uz, ux
            for side in (-1, 1):
                sp = "linden" if idx % 3 != 0 else "oak"
                for off in (8.5, 9.5, 10.5, 11.5, 12.5):
                    wx = x + nx * side * off
                    wz = zc + nz * side * off
                    if add_tree_safe(scene, existing_trees, wx, wz, species=sp, scale=0.88 + 0.06 * (idx % 3), bld_polys=bld_polys, min_sep=10.0):
                        idx += 1
                        break
        x += 13.5


def add_goethe_catenary(scene: MapScene, gt: dict, x_min: float, x_max: float, bld_polys: list):
    """Overhead tram catenary masts + contact wire along Goethestraße curve x in [x_min, x_max]."""
    masts = []
    x = x_min + 8.0
    while x <= x_max - 4.0:
        zc = _goethe_centerline_z(gt, x)
        if zc is None:
            x += 24.0
            continue
        z1 = _goethe_centerline_z(gt, min(x_max, x + 2.0))
        z0 = _goethe_centerline_z(gt, max(x_min, x - 2.0))
        tx, tz = 4.0, (z1 if z1 is not None else zc) - (z0 if z0 is not None else zc)
        L = math.hypot(tx, tz) or 1.0
        ux, uz = tx / L, tz / L
        nx, nz = -uz, ux
        placed = None
        # During the Goethe stop (x 4884..4926) place masts on the south sidewalk side only
        offs = (-6.5, -7.5, -8.5, -9.5) if (4884.0 <= x <= 4926.0) else (6.5, 7.5, 8.5, 9.5, -6.5, -7.5)
        for off in offs:
            wx = x + nx * off
            wz = zc + nz * off
            if _rect_clear(scene, wx, wz, 0.55, 0.55) and not _near_buildings(wx, wz, bld_polys, pad=0.9):
                placed = (wx, wz, off)
                break
        if placed is not None:
            wx, wz, off = placed
            gy = scene.ground_y(wx, wz)
            wcylinder(scene, wx, wz, gy - 0.45, gy + 0.42, 0.14, "plinth_dark_de", segs=6)
            wcylinder(scene, wx, wz, gy + 0.38, gy + 6.85, 0.10, "CatenaryMastDE", segs=6)
            arm_len = max(1.6, abs(off) - 0.6)
            ax = wx - nx * (1.0 if off > 0 else -1.0) * arm_len
            az = wz - nz * (1.0 if off > 0 else -1.0) * arm_len
            add_quad_w(
                scene,
                (wx, gy + 6.55, wz), (ax, gy + 6.62, az),
                (ax, gy + 6.74, az), (wx, gy + 6.67, wz),
                "CatenaryMastDE", uv_scale=0.5,
            )
            wcylinder(scene, ax, az, gy + 5.75, gy + 6.66, 0.028, "CatenaryWireDE", segs=4)
            wcylinder(scene, ax, az, gy + 6.50, gy + 6.64, 0.044, "PorcelainInsulatorDE", segs=5)
            masts.append((wx, wz, gy, x, ax, az, gy + 5.95))
        x += 24.0

    # Contact wires linking consecutive masts along the centreline (2 thin ribbons ±0.72 m)
    for (m0, m1) in zip(masts, masts[1:]):
        if m1[3] - m0[3] > 40.0:
            continue
        zc0 = z0c = _goethe_centerline_z(gt, m0[3])
        zc1 = _goethe_centerline_z(gt, m1[3])
        if zc0 is None or zc1 is None:
            continue
        for off_w in (-0.72, 0.72):
            # Approx offset perpendicular to local tangent
            z0p = _goethe_centerline_z(gt, min(x_max, m0[3] + 2.0)) or zc0
            z0m = _goethe_centerline_z(gt, max(x_min, m0[3] - 2.0)) or zc0
            tx0, tz0 = 4.0, z0p - z0m
            L0 = math.hypot(tx0, tz0) or 1.0
            n0x, n0z = -tz0 / L0, tx0 / L0
            z1p = _goethe_centerline_z(gt, min(x_max, m1[3] + 2.0)) or zc1
            z1m = _goethe_centerline_z(gt, max(x_min, m1[3] - 2.0)) or zc1
            tx1, tz1 = 4.0, z1p - z1m
            L1 = math.hypot(tx1, tz1) or 1.0
            n1x, n1z = -tz1 / L1, tx1 / L1
            wa = (m0[3] + n0x * off_w, m0[6], zc0 + n0z * off_w)
            wb = (m1[3] + n1x * off_w, m1[6], zc1 + n1z * off_w)
            emit_oriented_quad(
                scene,
                [
                    (wa[0], wa[1] - 0.030, wa[2]), (wa[0], wa[1] + 0.004, wa[2]),
                    (wb[0], wb[1] + 0.004, wb[2]), (wb[0], wb[1] - 0.030, wb[2]),
                ],
                (n0x, 0.0, n0z), "CatenaryWireDE", uv_scale=0.5,
            )


def add_avenue_side_trees(scene: MapScene, x_min: float, x_max: float, side: float, existing_trees: list, bld_polys: list, masts: list | None = None):
    """Dense native avenue tree row on ONE side of Wilhelmshoeher Allee (used for NW +1 / SW -1 ownership)."""
    add_boulevard_trees(scene, x_min, x_max, existing_trees, bld_polys, side_owner=side, masts=masts)


def add_safe_prop(scene: MapScene, fn, wx: float, wz: float, yaw=0.0, half=0.6, half_z=None, **kwargs):
    """Place furniture prop only if footprint rectangle is strictly clear of GM_ASPHALT."""
    hx = half
    hz = half if half_z is None else half_z
    if not _rect_clear(scene, wx, wz, hx, hz):
        placed = False
        for rad in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0):
            for ang in range(0, 360, 30):
                nx = wx + math.cos(math.radians(ang)) * rad
                nz = wz + math.sin(math.radians(ang)) * rad
                if _rect_clear(scene, nx, nz, hx, hz):
                    wx, wz = nx, nz
                    placed = True
                    break
            if placed:
                break
        if not placed:
            return None
    is_bound = hasattr(fn, "__self__") and fn.__self__ is not None
    try:
        if is_bound:
            return fn((wx, wz), yaw=yaw, **kwargs)
        return fn(scene, (wx, wz), yaw=yaw, **kwargs)
    except TypeError:
        if is_bound:
            return fn((wx, wz), **kwargs)
        return fn(scene, (wx, wz), **kwargs)


def add_slab_world(scene: MapScene, x0, x1, z0, z1, mat_top="concrete_block_de", lift=0.09, skirt=0.7, mat_side=None, clear_check=True):
    """Level grounded slab spanning [x0,x1]x[z0,z1], top = local max ground + lift, underside buried below min ground - skirt."""
    if clear_check:
        if not _rect_clear_dense(scene, x0, x1, z0, z1, pad=0.12, step=0.65):
            return False
    ys = []
    for x in (x0, 0.5 * (x0 + x1), x1):
        for z in (z0, 0.5 * (z0 + z1), z1):
            ys.append(scene.ground_y(x, z))
    top_y = max(ys) + lift
    bot_y = min(ys) - skirt
    wbox(scene, x0, bot_y, z0, x1, top_y, z1, mat_top, skip_bottom=True)
    if mat_side:
        wbox(scene, x0 - 0.04, bot_y, z0 - 0.04, x1 + 0.04, top_y - 0.02, z1 + 0.04, mat_side, skip_bottom=True)
    return True


def _slab_top_y(scene: MapScene, x0, x1, z0, z1, lift=0.09):
    ys = []
    for x in (x0, 0.5 * (x0 + x1), x1):
        for z in (z0, 0.5 * (z0 + z1), z1):
            ys.append(scene.ground_y(x, z))
    return max(ys) + lift


def add_tactile_strip_x(scene: MapScene, x0, x1, z_c, top_y, width=0.42, mat="TactileGuideDE"):
    wbox(scene, x0, top_y - 0.008, z_c - width * 0.5, x1, top_y + 0.012, z_c + width * 0.5, mat, skip_bottom=True)


def add_tactile_strip_z(scene: MapScene, x_c, z0, z1, top_y, width=0.42, mat="TactileGuideDE"):
    wbox(scene, x_c - width * 0.5, top_y - 0.008, z0, x_c + width * 0.5, top_y + 0.012, z1, mat, skip_bottom=True)


def add_bike_rack(scene: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, count: int = 3, along_z: bool = True):
    """Row of grounded U-shaped bicycle hoops."""
    length = count * 0.72
    hx = 0.45 if along_z else length * 0.5 + 0.12
    hz = length * 0.5 + 0.12 if along_z else 0.45
    if not _rect_clear(scene, wx, wz, hx, hz):
        return False
    for k in range(count):
        off = -length * 0.5 + (k + 0.5) * 0.72
        px = wx if along_z else wx + off
        pz = wz + off if along_z else wz
        gy = scene.ground_y(px, pz)
        # Two posts + top & mid bars (axis aligned)
        if along_z:
            wbox(scene, px - 0.025, gy - 0.35, pz - 0.30, px + 0.025, gy + 0.82, pz - 0.24, "GalvSteelDE")
            wbox(scene, px - 0.025, gy - 0.35, pz + 0.24, px + 0.025, gy + 0.82, pz + 0.30, "GalvSteelDE")
            wbox(scene, px - 0.025, gy + 0.76, pz - 0.30, px + 0.025, gy + 0.82, pz + 0.30, "GalvSteelDE")
            wbox(scene, px - 0.025, gy + 0.44, pz - 0.30, px + 0.025, gy + 0.49, pz + 0.30, "GalvSteelDE")
        else:
            wbox(scene, px - 0.30, gy - 0.35, pz - 0.025, px - 0.24, gy + 0.82, pz + 0.025, "GalvSteelDE")
            wbox(scene, px + 0.24, gy - 0.35, pz - 0.025, px + 0.30, gy + 0.82, pz + 0.025, "GalvSteelDE")
            wbox(scene, px - 0.30, gy + 0.76, pz - 0.025, px + 0.30, gy + 0.82, pz + 0.025, "GalvSteelDE")
            wbox(scene, px - 0.30, gy + 0.44, pz - 0.025, px + 0.30, gy + 0.49, pz + 0.025, "GalvSteelDE")
    return True


def add_ticket_machine(scene: MapScene, wx: float, wz: float, facing: str = "E"):
    """NVV ticket vending machine / automaton on a clear sidewalk/plaza spot."""
    if not _rect_clear(scene, wx, wz, 0.38, 0.32):
        return False
    gy = scene.ground_y(wx, wz)
    wbox(scene, wx - 0.30, gy - 0.35, wz - 0.24, wx + 0.30, gy + 0.18, wz + 0.24, "plinth_dark_de")
    wbox(scene, wx - 0.34, gy + 0.18, wz - 0.28, wx + 0.34, gy + 1.72, wz + 0.28, "DarkMetalFrameDE")
    # NVV blue header cap
    wbox(scene, wx - 0.36, gy + 1.50, wz - 0.30, wx + 0.36, gy + 1.78, wz + 0.30, "NVVBlueDE")
    # Screen face
    if facing == "E":
        emit_oriented_quad(scene, [(wx + 0.352, gy + 0.95, wz + 0.20), (wx + 0.352, gy + 0.95, wz - 0.20), (wx + 0.352, gy + 1.42, wz - 0.20), (wx + 0.352, gy + 1.42, wz + 0.20)], (1, 0, 0), "THA7WindowAtlasDE")
    elif facing == "W":
        emit_oriented_quad(scene, [(wx - 0.352, gy + 0.95, wz - 0.20), (wx - 0.352, gy + 0.95, wz + 0.20), (wx - 0.352, gy + 1.42, wz + 0.20), (wx - 0.352, gy + 1.42, wz - 0.20)], (-1, 0, 0), "THA7WindowAtlasDE")
    elif facing == "S":
        emit_oriented_quad(scene, [(wx - 0.20, gy + 0.95, wz + 0.292), (wx + 0.20, gy + 0.95, wz + 0.292), (wx + 0.20, gy + 1.42, wz + 0.292), (wx - 0.20, gy + 1.42, wz + 0.292)], (0, 0, 1), "THA7WindowAtlasDE")
    else:
        emit_oriented_quad(scene, [(wx + 0.20, gy + 0.95, wz - 0.292), (wx - 0.20, gy + 0.95, wz - 0.292), (wx - 0.20, gy + 1.42, wz - 0.292), (wx + 0.20, gy + 1.42, wz - 0.292)], (0, 0, -1), "THA7WindowAtlasDE")
    return True


def add_timetable_board(scene: MapScene, wx: float, wz: float, facing: str = "N"):
    if not _rect_clear(scene, wx, wz, 0.72, 0.28):
        return False
    gy = scene.ground_y(wx, wz)
    for px in (wx - 0.55, wx + 0.55):
        wbox(scene, px - 0.035, gy - 0.35, wz - 0.035, px + 0.035, gy + 2.05, wz + 0.035, "GalvSteelDE")
    wbox(scene, wx - 0.68, gy + 0.95, wz - 0.09, wx + 0.68, gy + 2.08, wz + 0.09, "DarkMetalFrameDE")
    wbox(scene, wx - 0.70, gy + 2.02, wz - 0.11, wx + 0.70, gy + 2.20, wz + 0.11, "NVVBlueDE")
    if facing in ("S", "E"):
        emit_oriented_quad(scene, [(wx - 0.60, gy + 1.05, wz + 0.094), (wx + 0.60, gy + 1.05, wz + 0.094), (wx + 0.60, gy + 1.95, wz + 0.094), (wx - 0.60, gy + 1.95, wz + 0.094)], (0, 0, 1), "WhiteFrameDE")
    else:
        emit_oriented_quad(scene, [(wx + 0.60, gy + 1.05, wz - 0.094), (wx - 0.60, gy + 1.05, wz - 0.094), (wx - 0.60, gy + 1.95, wz - 0.094), (wx + 0.60, gy + 1.95, wz - 0.094)], (0, 0, -1), "WhiteFrameDE")
    return True


def _emit_atlas_quad(scene: MapScene, pts_w, normal_w, mat, uv_rect):
    ls = [scene.to_local(*p) for p in pts_w]
    a, b, c = ls[0], ls[1], ls[2]
    e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    u0, v0, u1, v1 = uv_rect
    if nx * normal_w[0] + ny * normal_w[1] + nz * normal_w[2] >= 0.0:
        ls2 = ls
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    else:
        ls2 = [ls[0], ls[3], ls[2], ls[1]]
        uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
    idxs = [scene.mesh.add_vert(*p) for p in ls2]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_stvo_sign_clean(scene: MapScene, wx: float, wz: float, yaw: float = 0.0, code: str = "Z205", height: float = 2.2):
    """Grounded German StVO sign (pole + atlas plate), no floating mounting clamps."""
    import mapkit.props as _mprops
    uv_rect = _mprops.STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return False
    if not _rect_clear(scene, wx, wz, 0.34, 0.34):
        placed = False
        for rad in (0.6, 1.2, 1.8, 2.5, 3.2):
            for ang in range(0, 360, 30):
                nx = wx + math.cos(math.radians(ang)) * rad
                nz = wz + math.sin(math.radians(ang)) * rad
                if _rect_clear(scene, nx, nz, 0.34, 0.34):
                    wx, wz = nx, nz
                    placed = True
                    break
            if placed:
                break
        if not placed:
            return False
    gy = scene.ground_y(wx, wz)
    wcylinder(scene, wx, wz, gy - 0.45, gy + height + 0.08, 0.032, "GalvSteelDE", segs=8)
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    hw, hh = pw * 0.5, ph * 0.5
    cy = gy + height - 0.40
    rad = math.radians(yaw)
    fx, fz = math.cos(rad), -math.sin(rad)
    rx, rz = math.sin(rad), math.cos(rad)
    d_front, d_back = 0.050, 0.034
    pf = [
        (wx + fx * d_front - rx * hw, cy - hh, wz + fz * d_front - rz * hw),
        (wx + fx * d_front + rx * hw, cy - hh, wz + fz * d_front + rz * hw),
        (wx + fx * d_front + rx * hw, cy + hh, wz + fz * d_front + rz * hw),
        (wx + fx * d_front - rx * hw, cy + hh, wz + fz * d_front - rz * hw),
    ]
    pb = [
        (wx + fx * d_back - rx * hw, cy - hh, wz + fz * d_back - rz * hw),
        (wx + fx * d_back + rx * hw, cy - hh, wz + fz * d_back + rz * hw),
        (wx + fx * d_back + rx * hw, cy + hh, wz + fz * d_back + rz * hw),
        (wx + fx * d_back - rx * hw, cy + hh, wz + fz * d_back - rz * hw),
    ]
    _emit_atlas_quad(scene, pf, (fx, 0.0, fz), "StvoSignsAtlasDE", uv_rect)
    emit_oriented_quad(scene, pb, (-fx, 0.0, -fz), "SignBackDE")
    for k in range(4):
        kn = (k + 1) % 4
        nx_k = (rx, 0.0, rz) if k == 0 else ((-rx, 0.0, -rz) if k == 2 else ((fx, 0.0, fz) if k == 1 else (-fx, 0.0, -fz)))
        emit_oriented_quad(scene, [pb[k], pb[kn], pf[kn], pf[k]], nx_k, "SignBackDE")
    # Pole-to-plate clamp brackets (buried weld on grounded pole; attached to pole)
    for dz in (-0.15, 0.15):
        wbox(scene, wx - 0.055, cy + dz - 0.025, wz - 0.055, wx + 0.055, cy + dz + 0.025, wz + 0.055, "DarkMetalFrameDE", skip_bottom=True)
    return True


def add_stop_sign_mast(scene: MapScene, wx: float, wz: float, text: str, facing: str = "S", base_y: float | None = None):
    """Grounded tram/bus stop pole with reused shared-atlas sign fascia naming the stop."""
    if not _rect_clear(scene, wx, wz, 0.85, 0.25):
        return False
    gy = scene.ground_y(wx, wz) if base_y is None else float(base_y)
    wcylinder(scene, wx, wz, gy - 0.4, gy + 3.25, 0.055, "GalvSteelDE", segs=6)
    wbox(scene, wx - 1.0, gy + 2.72, wz - 0.05, wx + 1.0, gy + 3.20, wz + 0.05, "DarkMetalFrameDE")
    sign_key = "STOP_" + text
    sign_atlas_register(scene, sign_key, text, bg=(20, 58, 112), fg=(246, 246, 240))
    sign_mat, uv_rect = sign_atlas_lookup(scene, sign_key)
    if facing == "S":
        _emit_atlas_quad(scene, [(wx - 0.96, gy + 2.75, wz + 0.056), (wx + 0.96, gy + 2.75, wz + 0.056), (wx + 0.96, gy + 3.17, wz + 0.056), (wx - 0.96, gy + 3.17, wz + 0.056)], (0, 0, 1), sign_mat, uv_rect)
        _emit_atlas_quad(scene, [(wx + 0.96, gy + 2.75, wz - 0.056), (wx - 0.96, gy + 2.75, wz - 0.056), (wx - 0.96, gy + 3.17, wz - 0.056), (wx + 0.96, gy + 3.17, wz - 0.056)], (0, 0, -1), sign_mat, uv_rect)
    else:
        _emit_atlas_quad(scene, [(wx + 0.056, gy + 2.75, wz - 0.96), (wx + 0.056, gy + 2.75, wz + 0.96), (wx + 0.056, gy + 3.17, wz + 0.96), (wx + 0.056, gy + 3.17, wz - 0.96)], (1, 0, 0), sign_mat, uv_rect)
        _emit_atlas_quad(scene, [(wx - 0.056, gy + 2.75, wz + 0.96), (wx - 0.056, gy + 2.75, wz - 0.96), (wx - 0.056, gy + 3.17, wz - 0.96), (wx - 0.056, gy + 3.17, wz + 0.96)], (-1, 0, 0), sign_mat, uv_rect)
    return True


def add_waste_bin(scene: MapScene, wx: float, wz: float, base_y: float | None = None):
    if not _rect_clear(scene, wx, wz, 0.3, 0.3):
        return False
    gy = scene.ground_y(wx, wz) if base_y is None else float(base_y)
    wcylinder(scene, wx, wz, gy - 0.35, gy + 0.70, 0.14, "GalvSteelDE", segs=8)
    wcylinder(scene, wx, wz, gy + 0.70, gy + 0.86, 0.24, "DarkMetalFrameDE", segs=8)
    return True


_PLAT_PROFILES: dict[str, list[tuple[float, float]]] = {}


def _band_top_y(scene: MapScene, x: float, d: float, key: str | None = None) -> float:
    """Return sloped Kirchweg platform top height at station x (interpolated from profile)."""
    arrs = [_PLAT_PROFILES[key]] if (key and key in _PLAT_PROFILES) else list(_PLAT_PROFILES.values())
    for arr in arrs:
        xs = [p[0] for p in arr]
        if arr and arr[0][0] - 1.0 <= x <= arr[-1][0] + 1.0:
            if x <= xs[0]:
                return arr[0][1]
            if x >= xs[-1]:
                return arr[-1][1]
            for (xa, ya), (xb, yb) in zip(arr, arr[1:]):
                if xa <= x <= xb:
                    t = (x - xa) / (xb - xa) if xb > xa else 0.0
                    return ya + (yb - ya) * t
    return scene.ground_y(x, _z_allee(x) + d)


def add_sloped_platform(
    scene: MapScene,
    x0: float,
    x1: float,
    d0: float,
    d1: float,
    lift: float = 0.20,
    mat_top: str = "concrete_block_de",
    mat_side: str = "granite_de",
    tactile_side: str | None = "low",
    chunk: float = 3.0,
    profile_key: str | None = None,
    n_cross: int = 2,
):
    """Sloped raised tram platform island following _z_allee(x), with granite kerb skirt & tactile edge strip.

    Emits `n_cross` quads per ~3 m station along x for the top deck, outer & inner kerb skirts down 0.85 m,
    plus a continuous tactile guidance strip along the boarding edge. Zero road_hits (verified clear band).
    """
    n_st = max(2, int(round((x1 - x0) / chunk)) + 1)
    stations = []
    for k in range(n_st):
        x = x0 + (x1 - x0) * k / (n_st - 1)
        zc = _z_allee(x)
        zl = zc + d0
        zh = zc + d1
        gys = []
        for xx in (max(x0, x - chunk * 0.5), x, min(x1, x + chunk * 0.5)):
            zc_x = _z_allee(xx)
            for dd in (d0, 0.5 * (d0 + d1), d1):
                gys.append(scene.ground_y(xx, zc_x + dd))
        top_y = max(gys) + lift
        stations.append((x, zl, zh, top_y, zc))
    if profile_key:
        _PLAT_PROFILES[profile_key] = [(s[0], s[3]) for s in stations]

    # Continuous top deck strips subdivided across width (n_cross quads per station)
    for (xa, zla, zha, ya, zca), (xb, zlb, zhb, yb, zcb) in zip(stations, stations[1:]):
        for j in range(n_cross):
            t0, t1 = j / n_cross, (j + 1) / n_cross
            za0 = zla + (zha - zla) * t0
            za1 = zla + (zha - zla) * t1
            zb0 = zlb + (zhb - zlb) * t0
            zb1 = zlb + (zhb - zlb) * t1
            add_quad_w(scene, (xa, ya, za0), (xa, ya, za1), (xb, yb, zb1), (xb, yb, zb0), mat_top, uv_scale=0.5, force_up=True)
        # Side skirts (buried 0.85 m)
        add_quad_w(scene, (xa, ya - 0.85, zla), (xb, yb - 0.85, zlb), (xb, yb, zlb), (xa, ya, zla), mat_side, uv_scale=0.5)
        add_quad_w(scene, (xa, ya - 0.85, zha), (xa, ya, zha), (xb, yb, zhb), (xb, yb - 0.85, zhb), mat_side, uv_scale=0.5)
    # End caps (buried to 0.85 m below top)
    for (x_e, zl, zh, y_e, _zc_e, flip) in ((stations[0][0], stations[0][1], stations[0][2], stations[0][3], stations[0][4], False),
                                            (stations[-1][0], stations[-1][1], stations[-1][2], stations[-1][3], stations[-1][4], True)):
        pts = [(x_e, y_e - 0.85, zl), (x_e, y_e - 0.85, zh), (x_e, y_e, zh), (x_e, y_e, zl)]
        emit_oriented_quad(scene, pts, (1.0 if flip else -1.0, 0.0, 0.0), mat_side, uv_scale=0.5)
    # Tactile guidance strip (width 0.42) along boarding edge (2.2 cm proud of deck)
    if tactile_side in ("low", "high"):
        d_t = (d1 - 0.34) if tactile_side == "low" else (d0 + 0.34)
        w_half = 0.20
        for (xa, zla, zha, ya, zca), (xb, zlb, zhb, yb, zcb) in zip(stations, stations[1:]):
            ta = zca + d_t
            tb = zcb + d_t
            add_quad_w(
                scene,
                (xa, ya + 0.022, ta - w_half), (xa, ya + 0.022, ta + w_half),
                (xb, yb + 0.022, tb + w_half), (xb, yb + 0.022, tb - w_half),
                "TactileGuideDE", uv_scale=1.0, force_up=True,
            )


def add_rotated_ticket_machine(scene: MapScene, wx: float, wz: float, yaw_deg: float = 0.0, facing: str = "E", base_y: float | None = None):
    """Compact NVV ticket vending machine rotated to yaw_deg (base + blue cap + screen)."""
    if not _rot_rect_clear(scene, wx, wz, yaw_deg, 0.40, 0.32):
        return False
    gy = scene.ground_y(wx, wz) if base_y is None else float(base_y)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)

    def P(lx, y, ly):
        return (wx + lx * c - ly * s, y, wz - (lx * s + ly * c))

    def obox(x0, x1, y0, y1, y2, z0, z1, mat):
        pts = [P(x0, y0, z0), P(x1, y0, z0), P(x1, y2, z0), P(x0, y2, z0),
               P(x0, y0, z1), P(x1, y0, z1), P(x1, y2, z1), P(x0, y2, z1)]
        # 4 sides + top
        for (a, b, d, e, n) in (
            (0, 1, 5, 4, (0, 0, -1)),  # -local Y (world north when yaw 0)
            (3, 2, 6, 7, (0, 0, 1)),
            (0, 3, 7, 4, (-1, 0, 0)),
            (1, 2, 6, 5, (1, 0, 0)),
        ):
            emit_oriented_quad(scene, [pts[a], pts[b], pts[d], pts[e]], (c * n[0] + s * n[2], 0.0, -s * n[0] + c * n[2]) if False else _yaw_n(n, c, s), mat, uv_scale=0.5)
        emit_oriented_quad(scene, [pts[3], pts[2], pts[6], pts[7]], (0.0, 1.0, 0.0), mat, uv_scale=1.0)

    def _yaw_n(n, c, s):
        # local -Y maps to world (-sin? ) compute from P basis: localX=(c,-s) in (x,z); localY=(-s,-c) in (x,z)
        lx_w, lz_w = c, -s
        ly_w, lz_wy = -s, -c
        return (n[0] * lx_w + n[2] * ly_w, 0.0, n[0] * lz_w + n[2] * lz_wy)

    # Base foot, body, blue header cap
    obox(-0.30, 0.30, gy - 0.35, gy + 0.16, gy + 0.18, -0.24, 0.24, "plinth_dark_de")
    obox(-0.34, 0.34, gy + 0.16, gy + 1.72, gy + 1.52, -0.28, 0.28, "DarkMetalFrameDE")
    obox(-0.36, 0.36, gy + 1.50, gy + 1.78, gy + 1.50, -0.30, 0.30, "NVVBlueDE")
    # Screen quad on the chosen face (+local X = east when yaw=0)
    fx, fz = c, -s          # world direction of local +X
    rx, rz = s, c           # world direction of local -Y? just basis perp
    if facing == "E":
        pts = [(wx + fx * 0.352 - (-s) * 0.20, gy + 0.95, wz + fz * 0.352 - (-c) * 0.20),
               (wx + fx * 0.352 + (-s) * 0.20, gy + 0.95, wz + fz * 0.352 + (-c) * 0.20),
               (wx + fx * 0.352 + (-s) * 0.20, gy + 1.42, wz + fz * 0.352 + (-c) * 0.20),
               (wx + fx * 0.352 - (-s) * 0.20, gy + 1.42, wz + fz * 0.352 - (-c) * 0.20)]
        emit_oriented_quad(scene, pts, (fx, 0.0, fz), "THA7WindowAtlasDE")
    else:
        pts = [(wx - fx * 0.352 + (-s) * 0.20, gy + 0.95, wz - fz * 0.352 + (-c) * 0.20),
               (wx - fx * 0.352 - (-s) * 0.20, gy + 0.95, wz - fz * 0.352 - (-c) * 0.20),
               (wx - fx * 0.352 - (-s) * 0.20, gy + 1.42, wz - fz * 0.352 - (-c) * 0.20),
               (wx - fx * 0.352 + (-s) * 0.20, gy + 1.42, wz - fz * 0.352 + (-c) * 0.20)]
        emit_oriented_quad(scene, pts, (-fx, 0.0, -fz), "THA7WindowAtlasDE")
    return True


def add_railing_x(scene: MapScene, x0: float, x1: float, z: float, height: float = 1.02, post_step: float = 2.1, base_mat="ChurchStoneTrimDE", rail_mat="RailIronDE"):
    """Ground-following wrought-iron perimeter railing with low stone base along X (compact spans)."""
    if x1 < x0:
        x0, x1 = x1, x0
    L = x1 - x0
    n = max(1, int(round(L / post_step)))
    seg = L / n
    for k in range(n):
        xa = x0 + k * seg
        xb = xa + seg
        gy = scene.ground_y(0.5 * (xa + xb), z)
        # Low stone base wall: top cap + outward & inward faces
        wbox(scene, xa, gy - 0.45, z - 0.11, xb, gy + 0.36, z + 0.11, base_mat, skip_bottom=True, skip_top=False)
        # Single post at segment start (last segment also adds terminal post)
        posts = [xa] if k else []
        if k == n - 1:
            posts.append(xb)
        for px in posts:
            wbox(scene, px - 0.042, gy + 0.36, z - 0.042, px + 0.042, gy + 0.38 + height, z + 0.042, rail_mat, skip_bottom=True)
        # Three continuous rails (front + back + top faces only via slim boxes)
        for yr, th in ((height, 0.055), (height * 0.62, 0.035), (height * 0.26, 0.035)):
            wbox(scene, xa, gy + 0.38 + yr - th * 0.5, z - 0.018, xb, gy + 0.38 + yr + th * 0.5, z + 0.018, rail_mat, skip_bottom=True)


def add_railing_z(scene: MapScene, x: float, z0: float, z1: float, height: float = 1.02, post_step: float = 2.1, base_mat="ChurchStoneTrimDE", rail_mat="RailIronDE"):
    """Ground-following wrought-iron perimeter railing with low stone base along Z (compact spans)."""
    if z1 < z0:
        z0, z1 = z1, z0
    L = z1 - z0
    n = max(1, int(round(L / post_step)))
    seg = L / n
    for k in range(n):
        za = z0 + k * seg
        zb = za + seg
        gy = scene.ground_y(x, 0.5 * (za + zb))
        wbox(scene, x - 0.11, gy - 0.45, za, x + 0.11, gy + 0.36, zb, base_mat, skip_bottom=True)
        posts = [za] if k else []
        if k == n - 1:
            posts.append(zb)
        for pz in posts:
            wbox(scene, x - 0.042, gy + 0.36, pz - 0.042, x + 0.042, gy + 0.38 + height, pz + 0.042, rail_mat, skip_bottom=True)
        for yr, th in ((height, 0.055), (height * 0.62, 0.035), (height * 0.26, 0.035)):
            wbox(scene, x - 0.018, gy + 0.38 + yr - th * 0.5, za, x + 0.018, gy + 0.38 + yr + th * 0.5, zb, rail_mat, skip_bottom=True)


# ==============================================================================
# Hero 1: Adventskirche + railed churchyard
# ==============================================================================

def add_gothic_lancet(scene: MapScene, fr, u_c: float, width: float, y_sill: float, h_rect: float, h_arch: float, stone_mat="ChurchStoneTrimDE", glass_mat: str | None = "ShopSign_ChurchStainedGlassDE"):
    """Tall pointed-arch Gothic lancet with stone surround, mullion, transom, tracery head & leaded stained glass."""
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    y_spring = y_sill + h_rect
    y_ap = y_spring + h_arch
    # Stone surround piers & sill
    mka._emit_face_box(scene, fr, u0 - 0.24, u0, y_sill - 0.22, y_spring + h_arch * 0.35, -0.01, 0.20, stone_mat)
    mka._emit_face_box(scene, fr, u1, u1 + 0.24, y_sill - 0.22, y_spring + h_arch * 0.35, -0.01, 0.20, stone_mat)
    mka._emit_face_box(scene, fr, u0 - 0.32, u1 + 0.32, y_sill - 0.26, y_sill, -0.01, 0.28, stone_mat)
    # Pointed stone arch head backing (larger triangle)
    emit_face_poly(scene, fr, [(u0 - 0.24, y_spring + h_arch * 0.20), (u1 + 0.24, y_spring + h_arch * 0.20), (u_c, y_ap + 0.30)], 0.13, stone_mat)
    # Glazed lancet rectangle + pointed arch triangle with leaded stained-glass UVs mapped to full pane
    uv_full = (0.02, 0.02, 0.98, 0.98)
    uv_bounds = (u0, u1, y_sill + 0.02, y_ap)
    if glass_mat:
        # Rectangular lights: left & right of central mullion (two tall stained-glass panels)
        m_u0 = u_c - 0.065
        m_u1 = u_c + 0.065
        mka._emit_face_quad(scene, fr, u0 + 0.02, m_u0 - 0.01, y_sill + 0.03, y_spring, 0.055, glass_mat,
                            uv_rect=(0.04, 0.04, 0.46, 0.64))
        mka._emit_face_quad(scene, fr, m_u1 + 0.01, u1 - 0.02, y_sill + 0.03, y_spring, 0.055, glass_mat,
                            uv_rect=(0.54, 0.04, 0.96, 0.64))
        # Pointed arch stained-glass head
        emit_face_poly(scene, fr, [(u0, y_spring), (u1, y_spring), (u_c, y_ap)], 0.075, glass_mat,
                       uv_rect=(0.04, 0.66, 0.96, 0.98), uv_bounds=(u0, u1, y_spring, y_ap))
    else:
        mka._emit_face_quad(scene, fr, u0, u1, y_sill + 0.02, y_spring, 0.055, "THA7WindowAtlasDE")
        emit_face_poly(scene, fr, [(u0, y_spring), (u1, y_spring), (u_c, y_ap)], 0.075, "THA7WindowAtlasDE")
    # Center stone mullion dividing the two lights + spring transom
    mka._emit_face_box(scene, fr, u_c - 0.065, u_c + 0.065, y_sill, y_spring + h_arch * 0.42, 0.02, 0.19, stone_mat)
    mka._emit_face_box(scene, fr, u0 - 0.04, u1 + 0.04, y_spring - 0.07, y_spring + 0.05, 0.02, 0.18, stone_mat)
    # Tracery rosette / quatrefoil ring in arch head
    rr = min(0.34, width * 0.20)
    cy = y_spring + h_arch * 0.52
    pts_out = [(u_c + (rr + 0.09) * math.cos(2 * math.pi * k / 8), cy + (rr + 0.09) * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    pts_in = [(u_c + rr * math.cos(2 * math.pi * k / 8), cy + rr * math.sin(2 * math.pi * k / 8)) for k in range(8)]
    for k in range(8):
        kn = (k + 1) % 8
        emit_face_poly(scene, fr, [pts_in[k], pts_out[k], pts_out[kn], pts_in[kn]], 0.205, stone_mat)
    # Dark frame inner border around rectangle
    mka._emit_face_box(scene, fr, u0, u0 + 0.05, y_sill, y_spring, 0.04, 0.105, "DarkMetalFrameDE")
    mka._emit_face_box(scene, fr, u1 - 0.05, u1, y_sill, y_spring, 0.04, 0.105, "DarkMetalFrameDE")


def add_rose_window(scene: MapScene, fr, u_c: float, y_c: float, r_out: float = 1.62, r_glass: float = 1.28, segs: int = 16, glass_mat: str = "ShopSign_ChurchStainedGlassDE"):
    """True 3D recessed-style Gothic rose window with stone ring, radial tracery & leaded stained-glass disk."""
    # Stained-glass disk fan behind stone tracery, UVs mapped radially onto the stained-glass texture
    for k in range(16):
        a0 = 2.0 * math.pi * k / 16
        a1 = 2.0 * math.pi * (k + 1) / 16
        uvs = [(0.5, 0.5), (0.5 + 0.48 * math.cos(a0), 0.5 + 0.48 * math.sin(a0)), (0.5 + 0.48 * math.cos(a1), 0.5 + 0.48 * math.sin(a1))]
        pts_w = [mka._face_pt(fr, u_c, y_c, 0.075),
                 mka._face_pt(fr, u_c + r_glass * math.cos(a0), y_c + r_glass * math.sin(a0), 0.075),
                 mka._face_pt(fr, u_c + r_glass * math.cos(a1), y_c + r_glass * math.sin(a1), 0.075)]
        ls = [scene.to_local(*p) for p in pts_w]
        e1 = (ls[1][0] - ls[0][0], ls[1][1] - ls[0][1], ls[1][2] - ls[0][2])
        e2 = (ls[2][0] - ls[0][0], ls[2][1] - ls[0][1], ls[2][2] - ls[0][2])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        if nx * fr["nx"] + ny * (-fr["nz"]) < 0.0:
            ls = [ls[0], ls[2], ls[1]]
            uvs = [uvs[0], uvs[2], uvs[1]]
        idxs = [scene.mesh.add_vert(*p) for p in ls]
        scene.mesh.add_face(idxs, glass_mat, uvs=uvs, smooth=False)
    # Projecting stone ring (front annulus + outer rim)
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        emit_face_poly(
            scene, fr,
            [(u_c + r_glass * c0, y_c + r_glass * s0), (u_c + r_out * c0, y_c + r_out * s0),
             (u_c + r_out * c1, y_c + r_out * s1), (u_c + r_glass * c1, y_c + r_glass * s1)],
            0.30, "ChurchStoneTrimDE",
        )
        # Outer cylindrical rim (world-space)
        pa0 = mka._face_pt(fr, u_c + r_out * c0, y_c + r_out * s0, 0.0)
        pb0 = mka._face_pt(fr, u_c + r_out * c0, y_c + r_out * s0, 0.30)
        pa1 = mka._face_pt(fr, u_c + r_out * c1, y_c + r_out * s1, 0.0)
        pb1 = mka._face_pt(fr, u_c + r_out * c1, y_c + r_out * s1, 0.30)
        mid_ang = 0.5 * (a0 + a1)
        wn = (fr["nx"], 0.0, fr["nz"])
        tan = (fr["ux"], 0.0, fr["uz"])
        rn = (wn[0] * math.cos(mid_ang) + tan[0] * math.sin(mid_ang), 0.0, wn[2] * math.cos(mid_ang) + tan[2] * math.sin(mid_ang))
        emit_oriented_quad(scene, [pa0, pb0, pb1, pa1], rn, "ChurchStoneTrimDE")
    # 8 radial stone tracery spokes + inner ring
    for k in range(8):
        ang = 2.0 * math.pi * k / 8 + math.pi / 8
        ca, sa = math.cos(ang), math.sin(ang)
        tx, ty = -sa * 0.065, ca * 0.065
        r_in = 0.36
        p0 = (u_c + r_in * ca + tx, y_c + r_in * sa + ty)
        p1 = (u_c + r_glass * ca + tx, y_c + r_glass * sa + ty)
        p2 = (u_c + r_glass * ca - tx, y_c + r_glass * sa - ty)
        p3 = (u_c + r_in * ca - tx, y_c + r_in * sa - ty)
        emit_face_poly(scene, fr, [p0, p1, p2, p3], 0.21, "ChurchStoneTrimDE")
    # Center stone boss (octagon)
    r_boss = 0.38
    for k in range(8):
        a0 = 2.0 * math.pi * k / 8
        a1 = 2.0 * math.pi * (k + 1) / 8
        emit_face_poly(
            scene, fr,
            [(u_c, y_c), (u_c + r_boss * math.cos(a0), y_c + r_boss * math.sin(a0)),
             (u_c + r_boss * math.cos(a1), y_c + r_boss * math.sin(a1))],
            0.25, "ChurchStoneTrimDE",
        )


def add_belfry_opening(scene: MapScene, fr, u_c: float, y0: float, y1: float, width: float = 1.85, stone_mat="ChurchStoneTrimDE"):
    """Tall louvered belfry opening with stone surround and slate louver slats."""
    u0, u1 = u_c - width * 0.5, u_c + width * 0.5
    # Stone surround piers + arch sill/head
    mka._emit_face_box(scene, fr, u0 - 0.22, u0, y0 - 0.18, y1 + 0.10, -0.01, 0.17, stone_mat)
    mka._emit_face_box(scene, fr, u1, u1 + 0.22, y0 - 0.18, y1 + 0.10, -0.01, 0.17, stone_mat)
    mka._emit_face_box(scene, fr, u0 - 0.28, u1 + 0.28, y0 - 0.26, y0 - 0.04, -0.01, 0.24, stone_mat)
    mka._emit_face_box(scene, fr, u0 - 0.24, u1 + 0.24, y1 - 0.16, y1 + 0.10, -0.01, 0.20, stone_mat)
    # Dark louver backing panel
    mka._emit_face_quad(scene, fr, u0, u1, y0, y1, 0.035, "LouverSlateDE")
    # Horizontal louver slats
    n_slats = max(6, int((y1 - y0) / 0.30))
    for k in range(n_slats):
        ys = y0 + 0.12 + (y1 - y0 - 0.24) * k / max(1, n_slats - 1)
        mka._emit_face_box(scene, fr, u0 + 0.04, u1 - 0.04, ys - 0.045, ys + 0.045, 0.03, 0.12, "plinth_dark_de")
    # Center stone mullion splitting two lancet louvres
    mka._emit_face_box(scene, fr, u_c - 0.075, u_c + 0.075, y0, y1, 0.03, 0.18, stone_mat)


def add_churchyard_gate(scene: MapScene):
    """Wrought-iron gate piers, open gate leaves & heritage lanterns around Adventskirche west portal."""
    # Two stone gate piers flanking portal walk (x~4626.3, z -6848.9 and -6840.7)
    for pz in (-6848.9, -6840.7):
        gyp = scene.ground_y(4626.3, pz)
        wbox(scene, 4626.0, gyp - 0.5, pz - 0.30, 4626.6, gyp + 1.85, pz + 0.30, "ChurchStoneTrimDE", skip_bottom=True)
        wbox(scene, 4625.9, gyp + 1.85, pz - 0.36, 4626.7, gyp + 2.02, pz + 0.36, "plinth_dark_de", skip_bottom=True)
        wbox(scene, 4626.05, gyp + 2.02, pz - 0.24, 4626.55, gyp + 2.28, pz + 0.24, "ChurchStoneTrimDE", skip_bottom=True)
    # Open wrought-iron gate leaves (hinged at piers, swung inward along x toward portal entrance)
    for pz in (-6848.6, -6841.0):
        gyl = scene.ground_y(4626.9, pz)
        # Gate frame rails extending east from pier to portal walk edge
        zsign = 1.0 if pz < -6845 else -1.0
        seg_z0 = pz + zsign * 0.05
        seg_z1 = pz + zsign * 2.15
        for hy in (0.30, 0.78, 1.28):
            wbox(scene, 4626.74, gyl + hy - 0.025, min(seg_z0, seg_z1), 4626.80, gyl + hy + 0.025, max(seg_z0, seg_z1), "RailIronDE", skip_bottom=True)
        # Vertical bars + spear tips
        n_bars = 6
        for k in range(n_bars + 1):
            bz = seg_z0 + (seg_z1 - seg_z0) * k / n_bars
            wbox(scene, 4626.75, gyl + 0.1, bz - 0.018, 4626.79, gyl + 1.52 + (0.08 if k % 2 == 0 else 0.0), bz + 0.018, "RailIronDE", skip_bottom=True)
    # Heritage lanterns: 2 at gate piers + 4 around railed churchyard perimeter
    for lx, lz in (
        (4625.9, -6849.6), (4625.9, -6839.9),       # portal gate pair
        (4631.5, -6859.5), (4668.5, -6857.0),       # south yard
        (4670.0, -6831.0), (4634.0, -6830.0),       # north yard
    ):
        if not _rect_clear(scene, lx, lz, 0.28, 0.28):
            continue
        gy = scene.ground_y(lx, lz)
        wbox(scene, lx - 0.11, gy - 0.35, lz - 0.11, lx + 0.11, gy + 0.55, lz + 0.11, "ChurchStoneTrimDE", skip_bottom=True)
        wbox(scene, lx - 0.055, gy + 0.50, lz - 0.055, lx + 0.055, gy + 3.05, lz + 0.055, "BronzeHeritageDE", skip_bottom=True)
        wbox(scene, lx - 0.14, gy + 3.00, lz - 0.14, lx + 0.14, gy + 3.08, lz + 0.14, "BronzeHeritageDE", skip_bottom=True)
        # 4-sided tapered lantern housing: glazed core + bronze caps
        wbox(scene, lx - 0.115, gy + 3.08, lz - 0.115, lx + 0.115, gy + 3.50, lz + 0.115, "HeritageLanternGlassDE", skip_bottom=True)
        for px, pz in ((lx - 0.125, lz - 0.125), (lx + 0.125, lz - 0.125), (lx + 0.125, lz + 0.125), (lx - 0.125, lz + 0.125)):
            wbox(scene, px - 0.022, gy + 3.08, pz - 0.022, px + 0.022, gy + 3.52, pz + 0.022, "BronzeHeritageDE", skip_bottom=True)
        # Spire cap + finial
        wbox(scene, lx - 0.17, gy + 3.50, lz - 0.17, lx + 0.17, gy + 3.60, lz + 0.17, "BronzeHeritageDE", skip_bottom=True)
        wcylinder(scene, lx, lz, gy + 3.60, gy + 3.82, 0.11, "BronzeHeritageDE", segs=6, cap_top=True)
        wbox(scene, lx - 0.02, gy + 3.82, lz - 0.02, lx + 0.02, gy + 4.05, lz + 0.02, "BronzeHeritageDE", skip_bottom=True)


def add_adventskirche(scene: MapScene, existing_trees: list, bld_polys: list):
    """Bespoke Adventskirche: Gothic nave with lancets, rose window, louvered belfry, spire, railed churchyard."""
    # Nave (x 4631.5..4669.8, z -6851..-6838.6), ground ~169.2
    nave_poly = [(4631.5, -6851.0), (4669.8, -6851.0), (4669.8, -6838.6), (4631.5, -6838.6)]
    nave = scene.add_building(
        nave_poly, floors=3, floor_h=3.45, roof="gable",
        roof_mat="roof_slate_de", wall_mat="stone_wall_de",
        plinth_h=0.85, mask=False, collider=True, name="adventskirche_nave",
    )
    gy = scene.ground_y(4650.0, -6844.8)

    # Gothic pointed-arch lancet windows along south face 0 (+Z) and north face 2 (-Z)
    # 5 bays west of the corner bell tower (tower starts x=4662.6)
    fr_s = nave.faces["0"]  # p0=(4631.5,-6838.6), u along +X
    fr_n = nave.faces["2"]  # p0=(4669.8,-6851.0), u along -X
    bay_xs = [4635.2, 4641.2, 4647.2, 4653.2, 4659.2]
    for bx in bay_xs:
        u_s = bx - 4631.5
        add_gothic_lancet(scene, fr_s, u_s, width=1.78, y_sill=gy + 2.65, h_rect=4.55, h_arch=1.85)
        u_n = 4669.8 - bx
        add_gothic_lancet(scene, fr_n, u_n, width=1.78, y_sill=gy + 2.65, h_rect=4.55, h_arch=1.85)

    # West gable facade (face 3, normal -X, p0=(4631.5,-6851.0), u along +Z to -6838.6, L=12.4)
    fr_w = nave.faces["3"]
    gy_w = scene.ground_y(4631.5, -6844.8)
    add_rose_window(scene, fr_w, u_c=6.2, y_c=gy_w + 9.65, r_out=1.62, r_glass=1.28)
    # Two flanking small lancets below the rose on west facade
    add_gothic_lancet(scene, fr_w, 2.35, width=1.15, y_sill=gy_w + 2.35, h_rect=3.05, h_arch=1.15)
    add_gothic_lancet(scene, fr_w, 10.05, width=1.15, y_sill=gy_w + 2.35, h_rect=3.05, h_arch=1.15)
    # Gable cross finial on west gable apex
    gable_apex_y = float(nave.eave_y) + float(nave.roof_h)
    wbox(scene, 4631.45, gable_apex_y - 0.6, -6844.96, 4631.75, gable_apex_y + 1.15, -6844.64, "ChurchStoneTrimDE")
    wbox(scene, 4631.40, gable_apex_y + 0.25, -6845.40, 4631.80, gable_apex_y + 0.55, -6844.20, "ChurchStoneTrimDE")
    # East gable face (face 1) compact arched windows above/behind tower
    fr_e = nave.faces["1"]
    add_gothic_lancet(scene, fr_e, 1.9, width=1.35, y_sill=gy + 2.65, h_rect=4.2, h_arch=1.5)

    nave.flush_faces()
    add_eave_cornice(scene, nave, mat="ChurchStoneTrimDE", h=0.30, proj=0.22)

    # Corner bell tower (x 4662.6..4671.0, z -6848.6..-6838.6)
    tower_poly = [(4662.6, -6848.6), (4671.0, -6848.6), (4671.0, -6838.6), (4662.6, -6838.6)]
    tower = scene.add_building(
        tower_poly, floors=7, floor_h=3.25, roof="hip",
        roof_mat="roof_slate_de", wall_mat="stone_wall_de",
        plinth_h=0.85, mask=False, collider=True, name="adventskirche_tower",
    )
    # Lower tower floors: recessed true-3D leaded stained-glass lancet windows on all 4 faces
    tower_lancet_ys = [tower.plinth_top_y + f * 3.25 + 1.05 for f in (1, 2, 3)]
    for fk in ("0", "1", "2", "3"):
        fr_t = tower.faces[fk]
        u_ct = float(fr_t["L"]) * 0.5
        for ly_sill in tower_lancet_ys:
            add_gothic_lancet(scene, fr_t, u_ct, width=1.10, y_sill=ly_sill, h_rect=1.55, h_arch=0.82,
                              stone_mat="ChurchStoneTrimDE", glass_mat="ShopSign_ChurchStainedGlassDE")
    tower.flush_faces()
    add_eave_cornice(scene, tower, mat="ChurchStoneTrimDE", h=0.38, proj=0.30)

    # Belfry louvered openings on all 4 tower faces at floors 5-6 (y ~185..189.3)
    gy_t = tower.plinth_top_y
    belfry_y0 = gy_t + 4.95 * 3.25
    belfry_y1 = gy_t + 6.30 * 3.25
    for fk in ("0", "1", "2", "3"):
        fr = tower.faces[fk]
        add_belfry_opening(scene, fr, u_c=float(fr["L"]) * 0.5, y0=belfry_y0, y1=belfry_y1, width=min(2.1, float(fr["L"]) * 0.26))

    # Stone corner buttress strips / quoins on tower corners (grounded)
    for cxq, czq in ((4662.6, -6838.6), (4671.0, -6838.6), (4671.0, -6848.6), (4662.6, -6848.6)):
        gy_q = scene.ground_y(cxq, czq)
        wbox(scene, cxq - 0.26, gy_q - 0.6, czq - 0.26, cxq + 0.26, gy_q + 22.2, czq + 0.26, "ChurchStoneTrimDE")

    # Octagonal slate spire atop tower
    gy = scene.ground_y(4666.8, -6843.6)
    spire_base = gy + 24.6
    lx, ly, lz = scene.to_local(4666.8, spire_base, -6843.6)
    spire_h = 9.4
    r_base = 3.35
    apex = (lx, ly, lz + spire_h)
    segs = 8
    ring = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs + math.pi / 8.0
        ring.append((lx + math.cos(ang) * r_base, ly + math.sin(ang) * r_base, lz))
    for i in range(segs):
        a = ring[i]
        b = ring[(i + 1) % segs]
        scene.mesh.add_tri_world(a, b, apex, "roof_slate_de")
    # Spire cross & finial
    wcylinder(scene, 4666.8, -6843.6, spire_base + spire_h - 0.3, spire_base + spire_h + 2.5, 0.07, "DarkMetalFrameDE", segs=6)
    wbox(scene, 4666.0, spire_base + spire_h + 1.55, -6843.70, 4667.6, spire_base + spire_h + 1.73, -6843.50, "DarkMetalFrameDE")
    # Four corner pinnacles
    for cx, cz in ((4662.9, -6838.9), (4670.7, -6838.9), (4662.9, -6848.3), (4670.7, -6848.3)):
        wcylinder(scene, cx, cz, spire_base - 0.6, spire_base + 1.7, 0.20, "ChurchStoneTrimDE", segs=6)
        wcylinder(scene, cx, cz, spire_base + 1.7, spire_base + 3.5, 0.02, "roof_slate_de", segs=5, cap_top=False)
    # Small spire lucarnes (slate gabled dormers on 4 cardinal sides of spire base)
    for dx, dz, nx, nz in ((0.0, -3.1, 0.0, -1.0), (0.0, 3.1, 0.0, 1.0), (-3.1, 0.0, -1.0, 0.0), (3.1, 0.0, 1.0, 0.0)):
        px, pz = 4666.8 + dx, -6843.6 + dz
        wbox(scene, px - 0.45, spire_base + 0.3, pz - 0.45, px + 0.45, spire_base + 1.55, pz + 0.45, "roof_slate_de")
        wbox(scene, px - 0.28, spire_base + 0.55, pz - 0.28, px + 0.28, spire_base + 1.25, pz + 0.28, "DarkMetalFrameDE")

    # Stepped Gothic sandstone buttresses with sloped water-table caps & crocketed finials
    # along north/south nave walls (between lancets + west corners, both main faces).
    for out_s, z_face in ((-1.0, -6851.0), (1.0, -6838.6)):  # -1 = north wall, +1 = south wall
        for bx in (4633.4, 4638.2, 4644.2, 4650.2, 4656.2, 4661.6):
            gy_b = scene.ground_y(bx, z_face + out_s * 0.6)
            # embedded plinth base (weathered stone, grounded -0.9 m)
            wbox(scene, bx - 0.46, gy_b - 0.9, z_face + out_s * 0.20 - 0.58, bx + 0.46, gy_b + 0.55, z_face + out_s * 0.20 + 0.58, "WeatheredStoneDE", skip_bottom=True)
            # lower shaft (weathered stone, slightly set back) up to ~60% height
            wbox(scene, bx - 0.38, gy_b + 0.55, z_face + out_s * 0.12 - 0.43, bx + 0.38, gy_b + 6.85, z_face + out_s * 0.12 + 0.43, "WeatheredStoneDE", skip_bottom=True)
            # first sloped water-table cap (outward sloping quad + side cheeks)
            z_a = z_face + out_s * 0.55
            z_b = z_face + out_s * 0.32
            y_cap = gy_b + 7.18
            add_quad_w(scene, (bx - 0.45, gy_b + 6.85, z_a), (bx + 0.45, gy_b + 6.85, z_a),
                       (bx + 0.45, y_cap, z_b), (bx - 0.45, y_cap, z_b), "ChurchStoneTrimDE", uv_scale=0.5, force_up=True)
            for sx_b in (bx - 0.45, bx + 0.45):
                _emit_wtri(scene, (sx_b, gy_b + 6.85, z_a), (sx_b, gy_b + 6.85, z_b), (sx_b, y_cap, z_b),
                           (1.0 if sx_b > bx else -1.0, 0.0, 0.0), "ChurchStoneTrimDE")
            # upper shaft
            wbox(scene, bx - 0.31, gy_b + 7.0, z_face + out_s * 0.02 - 0.30, bx + 0.31, gy_b + 9.52, z_face + out_s * 0.02 + 0.30, "ChurchStoneTrimDE", skip_bottom=True)
            # upper sloped water-table cap
            z_a2 = z_face + out_s * 0.32
            z_b2 = z_face + out_s * 0.18
            y_cap2 = gy_b + 9.84
            add_quad_w(scene, (bx - 0.36, gy_b + 9.52, z_a2), (bx + 0.36, gy_b + 9.52, z_a2),
                       (bx + 0.36, y_cap2, z_b2), (bx - 0.36, y_cap2, z_b2), "ChurchStoneTrimDE", uv_scale=0.5, force_up=True)
            for sx_b in (bx - 0.36, bx + 0.36):
                _emit_wtri(scene, (sx_b, gy_b + 9.52, z_a2), (sx_b, gy_b + 9.52, z_b2), (sx_b, y_cap2, z_b2),
                           (1.0 if sx_b > bx else -1.0, 0.0, 0.0), "ChurchStoneTrimDE")
            # gabled stone pinnacle / finial bowl + crocket tip
            px_f = bx
            pz_f = z_face + out_s * 0.12
            wbox(scene, px_f - 0.23, gy_b + 9.75, pz_f - 0.23, px_f + 0.23, gy_b + 10.45, pz_f + 0.23, "ChurchStoneTrimDE", skip_bottom=True)
            wcylinder(scene, px_f, pz_f, gy_b + 10.45, gy_b + 11.72, 0.115, "ChurchStoneTrimDE", segs=5, cap_top=False)
            wbox(scene, px_f - 0.055, gy_b + 11.60, pz_f - 0.055, px_f + 0.055, gy_b + 12.05, pz_f + 0.055, "ChurchStoneTrimDE", skip_bottom=True)

    # West entrance portal + arched stone surround + granite steps (facing Goethestraße)
    gy_p = scene.ground_y(4631.0, -6844.8)
    wbox(scene, 4628.6, gy_p - 0.5, -6847.6, 4631.6, gy_p + 5.3, -6842.0, "ChurchStoneTrimDE")
    wbox(scene, 4628.35, gy_p + 5.3, -6847.9, 4631.6, gy_p + 5.72, -6841.7, "plinth_dark_de")
    wbox(scene, 4628.85, gy_p - 0.2, -6846.5, 4631.35, gy_p + 3.55, -6843.1, "DarkMetalFrameDE")
    # Pointed portal arch tympanum (triangular stone gable) + carved wooden portal doors
    emit_oriented_quad(scene, [(4628.55, gy_p + 3.60, -6846.3), (4628.55, gy_p + 3.60, -6843.3), (4628.55, gy_p + 5.15, -6844.8), (4628.55, gy_p + 5.15, -6844.8)], (-1, 0, 0), "LouverSlateDE")
    # Recessed dark timber double door panels + bronze handles
    for dz0, dz1 in ((-6846.45, -6844.82), (-6844.78, -6843.15)):
        emit_oriented_quad(scene, [(4628.80, gy_p - 0.05, dz0), (4628.80, gy_p - 0.05, dz1), (4628.80, gy_p + 3.45, dz1), (4628.80, gy_p + 3.45, dz0)], (-1, 0, 0), "BronzeHeritageDE")
    for dz_h in (-6845.25, -6844.35):
        wbox(scene, 4628.62, gy_p + 1.05, dz_h - 0.035, 4628.86, gy_p + 1.48, dz_h + 0.035, "BronzeHeritageDE", skip_bottom=True)
    for k in range(3):
        wbox(scene, 4627.0 + k * 0.45, gy_p - 0.6, -6847.8 + k * 0.22, 4628.8 + k * 0.45, gy_p + 0.24 - k * 0.14, -6841.8 - k * 0.22, "granite_de")

    # Wrought-iron entrance gate piers + open iron gate leaves on the west portal axis (facing Goethestraße)
    add_churchyard_gate(scene)

    # Churchyard paved aprons (south & north of nave, buried skirts)
    add_slab_world(scene, 4630.0, 4672.0, -6861.5, -6852.2, mat_top="concrete_block_de", lift=0.08, skirt=0.9)
    add_slab_world(scene, 4630.0, 4672.0, -6837.8, -6829.5, mat_top="concrete_block_de", lift=0.08, skirt=0.9)

    # Perimeter wrought-iron churchyard railings on stone curb
    add_railing_x(scene, 4630.2, 4671.8, -6861.8, height=1.02)
    add_railing_x(scene, 4630.2, 4670.8, -6828.9, height=1.02)
    add_railing_z(scene, 4629.6, -6862.0, -6852.7, height=1.02)
    add_railing_z(scene, 4629.6, -6837.4, -6830.0, height=1.02)
    add_railing_z(scene, 4671.4, -6862.0, -6852.7, height=1.02)
    add_railing_z(scene, 4671.4, -6837.4, -6830.2, height=1.02)
    # Corner stone gate pillars (grounded)
    for px, pz in ((4630.2, -6861.8), (4671.4, -6861.8), (4629.6, -6852.7), (4629.6, -6830.0), (4671.4, -6852.7), (4671.2, -6830.2)):
        gy_pil = scene.ground_y(px, pz)
        wbox(scene, px - 0.24, gy_pil - 0.5, pz - 0.24, px + 0.24, gy_pil + 1.25, pz + 0.24, "ChurchStoneTrimDE")
        wbox(scene, px - 0.30, gy_pil + 1.25, pz - 0.30, px + 0.30, gy_pil + 1.42, pz + 0.30, "plinth_dark_de")

    # Churchyard paved path network: gate->portal walk, west ambulatory walk, south & north paths
    # (verified clear bands; thin stone slabs with buried skirts).
    add_slab_world(scene, 4626.4, 4628.8, -6847.4, -6842.2, mat_top="granite_de", lift=0.085, skirt=0.7, clear_check=False)
    add_slab_world(scene, 4628.8, 4631.2, -6852.8, -6837.6, mat_top="concrete_block_de", lift=0.075, skirt=0.7, clear_check=False)
    add_slab_world(scene, 4630.8, 4669.5, -6855.1, -6853.0, mat_top="concrete_block_de", lift=0.075, skirt=0.7, clear_check=False)
    add_slab_world(scene, 4630.8, 4669.5, -6837.0, -6834.9, mat_top="concrete_block_de", lift=0.075, skirt=0.7, clear_check=False)

    # Historic churchyard headstones: varied weathered slab, round-top, cross & obelisk markers
    gy_h = scene.ground_y(4650.0, -6858.5)
    headstone_specs = [
        ("slab", 4642.0, -6859.6, 0.96), ("round", 4645.2, -6859.4, 1.14), ("cross", 4648.3, -6859.8, 1.28),
        ("slab", 4652.0, -6859.5, 0.84), ("obelisk", 4655.3, -6859.6, 1.42), ("round", 4658.4, -6859.4, 1.06),
        ("slab", 4651.6, -6830.8, 0.92), ("cross", 4655.0, -6831.0, 1.18), ("round", 4658.4, -6830.7, 1.04),
        ("slab", 4641.8, -6831.2, 0.88), ("obelisk", 4663.6, -6859.4, 1.36), ("cross", 4662.4, -6831.1, 1.22),
    ]
    for kind, hx, hz, hh in headstone_specs:
        if not _rect_clear(scene, hx, hz, 0.30, 0.30):
            continue
        gy_s = scene.ground_y(hx, hz)
        mat_h = "ChurchStoneTrimDE" if kind in ("slab", "round", "obelisk") else "WeatheredStoneDE"
        wbox(scene, hx - 0.27, gy_s - 0.4, hz - 0.24, hx + 0.27, gy_s + 0.16, hz + 0.14, "plinth_dark_de", skip_bottom=True)
        if kind == "slab":
            wbox(scene, hx - 0.24, gy_s + 0.14, hz - 0.14, hx + 0.24, gy_s + hh, hz + 0.07, mat_h, skip_bottom=True)
            wbox(scene, hx - 0.15, gy_s + 0.24, hz + 0.072, hx + 0.15, gy_s + hh - 0.14, hz + 0.085, "plinth_dark_de", skip_bottom=True)
        elif kind == "round":
            wbox(scene, hx - 0.25, gy_s + 0.14, hz - 0.14, hx + 0.25, gy_s + hh - 0.18, hz + 0.07, mat_h, skip_bottom=True)
            wcylinder(scene, hx, hz + 0.02, gy_s + hh - 0.24, gy_s + hh + 0.02, 0.24, mat_h, segs=8, cap_top=True)
            wbox(scene, hx - 0.16, gy_s + 0.26, hz + 0.072, hx + 0.16, gy_s + hh - 0.26, hz + 0.085, "plinth_dark_de", skip_bottom=True)
        elif kind == "cross":
            wbox(scene, hx - 0.30, gy_s + 0.14, hz - 0.16, hx + 0.30, gy_s + 0.42, hz + 0.10, mat_h, skip_bottom=True)
            wbox(scene, hx - 0.085, gy_s + 0.40, hz - 0.07, hx + 0.085, gy_s + hh, hz + 0.06, mat_h, skip_bottom=True)
            wbox(scene, hx - 0.27, gy_s + hh - 0.36, hz - 0.07, hx + 0.27, gy_s + hh - 0.21, hz + 0.06, mat_h, skip_bottom=True)
        else:  # obelisk
            wbox(scene, hx - 0.30, gy_s + 0.14, hz - 0.22, hx + 0.30, gy_s + 0.46, hz + 0.16, mat_h, skip_bottom=True)
            wbox(scene, hx - 0.18, gy_s + 0.44, hz - 0.15, hx + 0.18, gy_s + hh, hz + 0.09, mat_h, skip_bottom=True)
            lx_p, ly_p, lz_p = scene.to_local(hx, gy_s + hh, hz - 0.03)
            apex_w = scene.to_local(hx, gy_s + hh + 0.36, hz - 0.03)
            b0 = scene.to_local(hx - 0.19, gy_s + hh, hz - 0.18)
            b1 = scene.to_local(hx + 0.19, gy_s + hh, hz - 0.18)
            b2 = scene.to_local(hx + 0.19, gy_s + hh, hz + 0.12)
            b3 = scene.to_local(hx - 0.19, gy_s + hh, hz + 0.12)
            for (pa, pb) in ((b0, b1), (b1, b2), (b2, b3), (b3, b0)):
                scene.mesh.add_tri_world(pa, pb, apex_w, mat_h)

    # Churchyard benches, NVV pylon, planters, hedges & trees
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4650.0, -6855.5, yaw=0.0, half=1.0, half_z=0.45)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4658.5, -6833.0, yaw=180.0, half=1.0, half_z=0.45)
    add_safe_prop(scene, furniture_de.add_nvv_stop_pylon, 4627.0, -6845.0, yaw=0.0, half=0.4)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4636.0, -6833.5, yaw=0.0, half=0.45)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4666.0, -6856.0, yaw=15.0, half=0.45)
    for seed, hpts in (
        (31, [(4634.0, -6859.2), (4644.0, -6859.2)]),
        (32, [(4658.0, -6859.2), (4670.0, -6859.2)]),
        (33, [(4634.0, -6831.8), (4646.0, -6831.8)]),
    ):
        if all(not scene.is_asphalt(px, pz) for px, pz in hpts):
            try:
                scene.add_hedge(hpts, height=1.05, width=0.75, style="privet_trimmed", seed=seed)
            except Exception as e:
                print("adv hedge warn:", e)
    for tx, tz, sp, sc in (
        (4634.0, -6862.5, "oak", 1.0),
        (4658.0, -6863.0, "linden", 0.95),
        (4675.0, -6844.0, "linden", 0.95),
        (4640.0, -6826.0, "linden", 0.92),
        (4668.0, -6825.0, "oak", 0.96),
    ):
        add_tree_safe(scene, existing_trees, tx, tz, species=sp, scale=sc, bld_polys=bld_polys, min_sep=8.0)


# ==============================================================================
# Hero 2: Multi-wing Fachgerichtszentrum courthouse
# ==============================================================================

def add_fachgerichtszentrum(scene: MapScene, fg_osm: dict, bbox, existing_trees: list, bld_polys: list):
    """Bespoke multi-wing Fachgerichtszentrum matching the true 30-vertex OSM footprint:
    articulated south pavilions, recessed links, west spine, east & mid wings, open light-well courtyards,
    north annex, plus monumental south portico, forecourt cobbles & rooftop plant."""
    # Disjoint non-overlapping wing rectangles covering the true OSM footprint polygon:
    FG_WINGS = [
        ("fg_west_pav",     4800.5, 4815.2, -6897.3, -6887.0, 4, 3.75, "plaster_warm_de"),
        ("fg_south_w",      4815.2, 4834.4, -6892.9, -6878.0, 4, 3.75, "plaster_cream_de"),
        ("fg_center_pav",   4834.4, 4849.2, -6894.8, -6878.0, 4, 3.75, "plaster_warm_de"),
        ("fg_south_e",      4849.2, 4868.5, -6892.6, -6877.5, 4, 3.75, "plaster_cream_de"),
        ("fg_east_pav",     4868.5, 4883.1, -6895.6, -6885.1, 4, 3.75, "plaster_warm_de"),
        ("fg_east_return",  4868.5, 4876.4, -6885.1, -6877.5, 4, 3.75, "plaster_cream_de"),
        ("fg_east_wing",    4863.9, 4876.4, -6877.5, -6867.8, 4, 3.75, "plaster_cream_de"),
        ("fg_mid_wing",     4836.6, 4845.9, -6878.0, -6870.8, 4, 3.75, "plaster_cream_de"),
        ("fg_west_spine",   4806.4, 4815.2, -6887.0, -6855.1, 4, 3.75, "plaster_warm_de"),
        ("fg_north_annex",  4834.2, 4852.8, -6870.8, -6847.7, 2, 3.50, "plaster_cream_de"),
    ]
    wing_handles = {}
    for (wname, x0, x1, z0, z1, fl, fh, wm) in FG_WINGS:
        if not _rect_clear_dense(scene, x0, x1, z0, z1, pad=0.05, step=1.0):
            print("WARN FG wing near asphalt:", wname)
            continue
        corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bh = scene.add_building(
            corners, floors=fl, floor_h=fh, roof="flat", roof_mat="roof_metal_de",
            wall_mat=wm, plinth_h=0.65, mask=False, collider=True, name=wname,
        )
        for fk in [str(i) for i in range(bh.n_edges)]:
            L = float(bh.faces[fk]["L"])
            if L < 3.2:
                continue
            bays = max(1, int(round(L / 3.3)))
            kbk._emit_compact_facade_windows(
                scene, bh, fk, floors=fl, bays=bays, with_shop_ground=False, frame_mat="DarkMetalFrameDE"
            )
        bh.flush_faces()
        # Sandstone parapet cornice + floor string bands on all faces
        add_eave_cornice(scene, bh, mat="SandstoneTrimDE", h=0.30, proj=0.22)
        # Cycle 5: true parapet coping cap along all 4 roof edges (pale sandstone coping on dark metal membrane)
        for fk in [str(i) for i in range(bh.n_edges)]:
            fr = bh.faces[fk]
            Lf = float(fr["L"])
            if Lf >= 2.2:
                emit_proj_band(scene, fr, -0.03, Lf + 0.03, bh.eave_y + 0.50, bh.eave_y + 0.66, -0.12, 0.26, "SandstoneTrimDE", top=True, bot=True)
                # Parapet inner upstand lip (keeps roof deck visually seated behind coping)
                emit_proj_band(scene, fr, 0.0, Lf, bh.eave_y + 0.14, bh.eave_y + 0.52, 0.08, 0.19, bh.wall_mat, top=False, bot=False)
        # Cycle 5: rooftop skylight strips are emitted after the roof_box units below so each
        # glazed strip is explicitly placed on the clear deck area of its wing (no intersection).
        # Cycle 5: plinth water-table moulding band + corner downspout on street-visible wings
        if wname not in ("fg_north_annex", "fg_mid_wing"):
            for fk in [str(i) for i in range(bh.n_edges)]:
                fr = bh.faces[fk]
                if float(fr["L"]) >= 3.2:
                    add_plinth_moulding(scene, bh, fk, mat="SandstoneTrimDE")
            lng_fk = max([str(i) for i in range(bh.n_edges)], key=lambda q: float(bh.faces[q]["L"]))
            add_downspout(scene, bh, lng_fk, u=0.22)
        for fk in [str(i) for i in range(bh.n_edges)]:
            fr = bh.faces[fk]
            if float(fr["L"]) >= 6.0:
                add_string_course(scene, fr, bh.plinth_top_y + fh * 1.0, mat="SandstoneTrimDE", h=0.16, proj=0.08)
                add_string_course(scene, fr, bh.plinth_top_y + fh * 2.0, mat="SandstoneTrimDE", h=0.16, proj=0.08)
        # Vertical stone pier accents at pavilion corners
        if "pav" in wname:
            for px in (x0 + 0.30, x1 - 0.30):
                for pz in (z0 + 0.30, z1 - 0.30):
                    wbox(scene, px - 0.20, bh.plinth_top_y, pz - 0.20, px + 0.20, bh.eave_y, pz + 0.20, "SandstoneTrimDE")
        wing_handles[wname] = bh

    # Rooftop HVAC boxes / penthouses inside wing footprints (attached to roof decks)
    def roof_box(wname, cx, cz, sx, sz, h, mat="concrete_conc"):
        bh = wing_handles.get(wname)
        if bh is None:
            return
        rd_y = float(bh.eave_y) + 0.14
        ry_top = float(bh.eave_y) + 0.55 + h
        wbox(scene, cx - sx * 0.5, rd_y, cz - sz * 0.5, cx + sx * 0.5, ry_top, cz + sz * 0.5, mat, skip_bottom=True)
        wbox(scene, cx - sx * 0.5 - 0.1, ry_top, cz - sz * 0.5 - 0.1, cx + sx * 0.5 + 0.1, ry_top + 0.14, cz + sz * 0.5 + 0.1, "roof_metal_de", skip_bottom=True)

    roof_box("fg_center_pav", 4841.8, -6886.0, 5.0, 4.2, 1.8)
    roof_box("fg_west_pav", 4807.8, -6892.0, 4.5, 4.0, 1.5)
    roof_box("fg_east_pav", 4876.0, -6890.5, 4.5, 4.0, 1.5)
    roof_box("fg_south_e", 4858.5, -6885.0, 4.0, 3.2, 1.3)
    roof_box("fg_west_spine", 4810.8, -6872.0, 3.2, 4.5, 1.4)
    roof_box("fg_east_wing", 4870.0, -6872.5, 3.0, 4.0, 1.2)
    roof_box("fg_north_annex", 4843.5, -6859.0, 4.5, 3.6, 1.1, "roof_metal_de")
    # Cycle 5: glazed skylight strips on every Fachgerichtszentrum wing roof deck, placed on
    # explicit clear rectangles away from the roof_box plant/HVAC penthouses and antenna mast.
    FG_SKYLIGHTS = [
        # (wing, axis_x, fixed_coord, a0, a1): long skylight strips on clear deck bands,
        # verified strictly inside each wing's inset roof deck and away from roof_box plant.
        ("fg_west_pav",    False, 4811.8, -6893.4, -6891.2),
        ("fg_south_w",     True,  -6891.9, 4820.5, 4829.0),
        ("fg_center_pav",  True,  -6880.3, 4836.0, 4847.6),
        ("fg_south_e",     True,  -6879.6, 4850.5, 4855.6),
        ("fg_south_e",     True,  -6879.6, 4861.4, 4867.0),
        ("fg_east_pav",    False, 4880.5, -6894.4, -6891.2),
        ("fg_east_return", True,  -6879.5, 4869.5, 4875.4),
        ("fg_east_wing",   False, 4866.1, -6876.6, -6869.0),
        ("fg_mid_wing",    True,  -6872.2, 4838.0, 4844.5),
        ("fg_west_spine",  False, 4813.6, -6884.8, -6876.2),
        ("fg_west_spine",  False, 4813.6, -6868.0, -6857.4),
        ("fg_north_annex", True,  -6849.8, 4836.0, 4841.0),
        ("fg_north_annex", True,  -6849.8, 4846.5, 4851.2),
    ]
    for (wname_s, axis_x, fixed, a0, a1) in FG_SKYLIGHTS:
        bh_s = wing_handles.get(wname_s)
        if bh_s is None:
            continue
        rd = float(bh_s.eave_y) + 0.14
        if axis_x:
            cx_s, cz_s = 0.5 * (a0 + a1), fixed
            ux_s, uz_s = 1.0, 0.0
            hu_s = 0.5 * (a1 - a0)
            hn_s = 0.48
        else:
            cx_s, cz_s = fixed, 0.5 * (a0 + a1)
            ux_s, uz_s = 0.0, 1.0
            hu_s = 0.5 * (a1 - a0)
            hn_s = 0.48
        if hu_s >= 1.1:
            add_oriented_box(scene, cx_s, cz_s, rd - 0.02, rd + 0.16, ux_s, uz_s, hu_s + 0.09, hn_s + 0.09, "DarkMetalFrameDE", top_mat="THA7WindowAtlasDE", uv_scale=0.5)
    # Antenna mast on center pavilion roof (grounded on building)
    bh_cp = wing_handles.get("fg_center_pav")
    if bh_cp is not None:
        ry = float(bh_cp.eave_y) + 0.55 + 1.8
        wcylinder(scene, 4840.5, -6884.5, ry - 0.3, ry + 4.6, 0.055, "GalvSteelDE", segs=6)
        wbox(scene, 4840.1, ry + 3.6, -6884.55, 4840.9, ry + 3.68, -6884.45, "GalvSteelDE")

    # Monumental south portico + steps in front of recessed center links
    gy = scene.ground_y(4841.9, -6899.0)
    # Paved forecourt cobble apron (clear zone x 4804..4880, z -6901.2..-6897.6)
    add_slab_world(scene, 4804.5, 4879.5, -6901.2, -6897.6, mat_top="cobble_cool_de", lift=0.07, skirt=0.7)
    # Portico stylobate platform bridging forecourt to recessed facade line
    wbox(scene, 4816.5, gy - 0.6, -6900.2, 4865.5, gy + 0.42, -6892.4, "granite_de", skip_bottom=True)
    # Three broad granite steps down toward Goethestraße
    for k in range(3):
        wbox(scene, 4815.5 - k * 0.55, gy - 0.6, -6900.2 - k * 0.55, 4866.5 + k * 0.55, gy + 0.42 - k * 0.14, -6900.1 - k * 0.35, "granite_de", skip_bottom=True)
    # Six massive sandstone columns with plinth & capital
    col_xs = (4821.0, 4828.4, 4835.8, 4846.2, 4853.6, 4861.0)
    col_z = -6898.7
    for px in col_xs:
        wbox(scene, px - 0.48, gy + 0.42, col_z - 0.48, px + 0.48, gy + 0.68, col_z + 0.48, "SandstoneTrimDE", skip_bottom=True)
        wbox(scene, px - 0.36, gy + 0.68, col_z - 0.36, px + 0.36, gy + 6.55, col_z + 0.36, "stone_wall_de", skip_bottom=True)
        wbox(scene, px - 0.50, gy + 6.55, col_z - 0.50, px + 0.50, gy + 6.92, col_z + 0.50, "SandstoneTrimDE", skip_bottom=True)
    # Entablature / architrave + frieze + cornice over columns
    wbox(scene, 4817.0, gy + 6.92, col_z - 0.85, 4865.0, gy + 7.55, -6893.0, "plaster_warm_de", skip_bottom=True)
    wbox(scene, 4816.4, gy + 7.55, col_z - 1.02, 4865.6, gy + 7.95, -6893.0, "SandstoneTrimDE", skip_bottom=True)
    wbox(scene, 4816.4, gy + 8.15, col_z - 0.72, 4865.6, gy + 8.45, -6893.0, "SandstoneTrimDE", skip_bottom=True)
    # Portico sign fascia "FACHGERICHT" (shared crisp sign atlas cell)
    sign_atlas_register(scene, "FACHGERICHT", "FACHGERICHT", bg=(46, 52, 58), fg=(238, 232, 216))
    fg_mat, fg_uv = sign_atlas_lookup(scene, "FACHGERICHT")
    _emit_atlas_quad(
        scene,
        [(4824.0, gy + 6.98, col_z - 0.87), (4858.0, gy + 6.98, col_z - 0.87), (4858.0, gy + 7.50, col_z - 0.87), (4824.0, gy + 7.50, col_z - 0.87)],
        (0, 0, -1), fg_mat, fg_uv,
    )
    # Dark glazed entrance doors set behind portico between columns
    wbox(scene, 4821.5, gy + 0.42, -6893.15, 4860.5, gy + 3.55, -6892.95, "DarkMetalFrameDE", skip_bottom=True)
    for px in col_xs:
        wbox(scene, px - 0.06, gy + 0.42, -6893.25, px + 0.06, gy + 3.55, -6893.10, "SandstoneTrimDE", skip_bottom=True)
    wbox(scene, 4821.5, gy + 3.45, -6893.25, 4860.5, gy + 3.68, -6893.10, "SandstoneTrimDE", skip_bottom=True)
    # Flagpoles (grounded, buried -0.4m) flanking portico
    for fx in (4811.5, 4872.5, 4819.5, 4862.5):
        if not scene.is_asphalt(fx, -6901.8):
            gyf = scene.ground_y(fx, -6901.8)
            wcylinder(scene, fx, -6901.8, gyf - 0.4, gyf + 9.2, 0.065, "WhiteFrameDE", segs=6)

    # Light-well courtyard A (between west spine & mid wing: x 4817..4834, z -6876..-6857)
    if add_slab_world(scene, 4817.2, 4833.8, -6876.0, -6857.2, mat_top="cobble_cool_de", lift=0.06, skirt=0.7):
        add_safe_prop(scene, furniture_de.add_german_park_bench, 4825.5, -6868.0, yaw=0.0, half=1.0, half_z=0.45)
        add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4820.0, -6861.0, yaw=0.0, half=0.45)
        add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4831.0, -6861.0, yaw=20.0, half=0.45)
    # Light-well courtyard B (between mid wing & east wing: x 4847..4862.5, z -6875..-6869.5)
    if add_slab_world(scene, 4847.2, 4862.4, -6875.6, -6869.4, mat_top="cobble_cool_de", lift=0.06, skirt=0.7):
        add_safe_prop(scene, furniture_de.add_german_park_bench, 4854.5, -6872.5, yaw=0.0, half=1.0, half_z=0.45)
        add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4849.5, -6871.0, yaw=10.0, half=0.45)

    # Forecourt benches, planters & trees on clear apron
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4808.5, -6899.4, yaw=0.0, half=1.0, half_z=0.45)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4875.0, -6899.4, yaw=0.0, half=1.0, half_z=0.45)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4806.5, -6898.6, yaw=0.0, half=0.45)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4877.5, -6898.6, yaw=15.0, half=0.45)
    for tx, tz, sp, sc in ((4822.0, -6852.0, "linden", 0.92), (4840.0, -6844.0, "oak", 0.94), (4858.0, -6862.0, "linden", 0.90)):
        add_tree_safe(scene, existing_trees, tx, tz, species=sp, scale=sc, bld_polys=bld_polys, min_sep=9.0)


def add_gesundheitszentrum_extras(scene: MapScene, ges_bh, existing_trees: list, bld_polys: list):
    """Entrance canopy, forecourt cobble apron, rooftop HVAC, benches/planters/hedges/trees."""
    gy = scene.ground_y(4878.0, -6637.0)
    # Forecourt cobble apron (verified clear x 4850..4894, z -6640..-6636.2)
    add_slab_world(scene, 4850.0, 4894.0, -6640.0, -6636.2, mat_top="cobble_cool_de", lift=0.065, skirt=0.7)
    # East forecourt apron (verified clear x 4897..4930, z -6636..-6628.5)
    add_slab_world(scene, 4897.0, 4930.0, -6636.0, -6628.5, mat_top="concrete_block_de", lift=0.065, skirt=0.7)
    # South entrance canopy
    wbox(scene, 4848.0, gy + 3.7, -6641.0, 4893.0, gy + 4.05, -6636.0, "DarkMetalFrameDE", skip_bottom=True)
    for cx in (4851.0, 4890.0):
        if not scene.is_asphalt(cx, -6638.5):
            gyc = scene.ground_y(cx, -6638.5)
            wcylinder(scene, cx, -6638.5, gyc - 0.4, gy + 3.7, 0.10, "DarkMetalFrameDE", segs=8)
    # Rooftop HVAC boxes attached directly on Gesundheitszentrum roof
    if ges_bh is not None:
        roof_y = float(ges_bh.eave_y) + float(ges_bh.roof_h) + 0.02
        for hx, hz in ((4860.0, -6610.0), (4880.0, -6600.0), (4905.0, -6615.0), (4922.0, -6595.0)):
            wbox(scene, hx - 1.8, roof_y, hz - 1.5, hx + 1.8, roof_y + 1.6, hz + 1.5, "concrete_conc", skip_bottom=True)
            wbox(scene, hx - 2.0, roof_y + 1.6, hz - 1.7, hx + 2.0, roof_y + 1.92, hz + 1.7, "roof_metal_de", skip_bottom=True)

    # Forecourt furniture, bike racks, ticket machine & signage
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4862.0, -6638.0, yaw=180.0, half=1.0, half_z=0.45)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4885.0, -6638.0, yaw=180.0, half=1.0, half_z=0.45)
    add_safe_prop(scene, furniture_de.add_nvv_stop_pylon, 4890.0, -6640.0, yaw=0.0, half=0.4)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4874.0, -6639.0, yaw=15.0, half=0.45)
    add_safe_prop(scene, furniture_de.add_deutsche_post_box, 4925.0, -6636.0, yaw=90.0, half=0.35)
    add_safe_prop(scene, furniture_de.add_glass_recycling_bank, 4910.0, -6633.5, yaw=0.0, half=1.05, half_z=0.55)
    add_safe_prop(scene, furniture_de.add_stvo_bollard, 4852.5, -6637.0, yaw=0.0, half=0.25)
    add_safe_prop(scene, furniture_de.add_stvo_bollard, 4892.0, -6637.0, yaw=0.0, half=0.25)
    add_stvo_sign_clean(scene, 4918.0, -6635.0, yaw=180.0, code="Z205", height=2.2)
    add_bike_rack(scene, 4879.0, -6638.2, count=3, along_z=False)
    # Forecourt hedges on clear lines
    for seed, hpts in ((51, [(4862.0, -6641.0), (4872.0, -6641.0)]), (52, [(4898.0, -6641.0), (4908.0, -6641.0)])):
        if all(not scene.is_asphalt(px, pz) for px, pz in hpts):
            try:
                scene.add_hedge(hpts, height=0.95, width=0.7, style="privet_trimmed", seed=seed)
            except Exception as e:
                print("ges hedge warn:", e)
    for tx, tz, sp, sc in (
        (4855.0, -6646.0, "linden", 0.9),
        (4872.0, -6647.0, "oak", 0.92),
        (4900.0, -6646.0, "linden", 0.9),
        (4922.0, -6635.0, "linden", 0.88),
        (4930.0, -6615.0, "oak", 0.94),
        (4832.0, -6625.0, "linden", 0.9),
    ):
        add_tree_safe(scene, existing_trees, tx, tz, species=sp, scale=sc, bld_polys=bld_polys, min_sep=8.0)


def add_wehlheider_platz(scene: MapScene, existing_trees: list, bld_polys: list):
    """Wehlheider Platz / Einkaufsecke cobble plaza with tactile strips, bike racks, ticket machine & furniture."""
    # Main cobble plaza slab in front of kiosk (clear zone x[4408.5,4426], z[-6668,-6658])
    add_slab_world(scene, 4408.5, 4426.0, -6668.0, -6658.0, mat_top="cobble_cool_de", lift=0.08, skirt=0.8)
    # Expanded west promenade cobble apron x[4397.8,4408.4], z[-6668,-6642]
    add_slab_world(scene, 4397.8, 4408.4, -6668.0, -6642.0, mat_top="cobble_cool_de", lift=0.08, skirt=0.8, mat_side="plinth_dark_de")

    top_main = _slab_top_y(scene, 4408.5, 4426.0, -6668.0, -6658.0, lift=0.08)
    top_west = _slab_top_y(scene, 4397.8, 4408.4, -6668.0, -6642.0, lift=0.08)

    # Tactile guidance strips across plaza & promenade + warning pads
    add_tactile_strip_x(scene, 4399.2, 4408.4, -6663.6, top_west)
    add_tactile_strip_x(scene, 4408.5, 4425.0, -6662.6, top_main)
    add_tactile_strip_z(scene, 4403.4, -6667.0, -6643.2, top_west)
    # Warning field pad (1.0 x 1.0)
    add_tactile_strip_z(scene, 4408.2, -6664.1, -6663.1, max(top_main, top_west), width=1.0)
    add_tactile_strip_z(scene, 4403.4, -6643.8, -6642.8, top_west, width=1.0)

    # Kiosk canopy / awning over Einkaufsecke front (clear zone x[4411..4425], z[-6668.4..-6660])
    gy_k = scene.ground_y(4418.0, -6661.0)
    wbox(scene, 4411.0, gy_k + 3.45, -6668.4, 4424.6, gy_k + 3.72, -6660.0, "KioskAwningDE", skip_bottom=True)
    wbox(scene, 4412.5, gy_k + 2.55, -6668.3, 4423.5, gy_k + 3.45, -6667.5, "DarkMetalFrameDE", skip_bottom=True)

    # Plaza furniture on verified clear spots (west promenade & east apron)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4402.0, -6648.5, yaw=0.0, half=1.0, half_z=0.45, length=1.8)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4429.5, -6662.5, yaw=0.0, half=1.0, half_z=0.45, length=1.8)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4405.8, -6644.2, yaw=0.0, half=0.45)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4400.2, -6654.5, yaw=20.0, half=0.45)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4429.8, -6665.5, yaw=15.0, half=0.45)
    add_safe_prop(scene, furniture_de.add_deutsche_post_box, 4427.5, -6657.2, yaw=90.0, half=0.35)
    for bx, bz in ((4398.6, -6642.8), (4398.6, -6656.0), (4409.2, -6658.4), (4430.4, -6659.2)):
        add_safe_prop(scene, furniture_de.add_stvo_bollard, bx, bz, yaw=0.0, half=0.25)
    add_waste_bin(scene, 4407.2, -6665.8)
    add_bike_rack(scene, 4406.4, -6661.0, count=3, along_z=True)
    add_ticket_machine(scene, 4400.4, -6667.0, facing="E")
    add_timetable_board(scene, 4409.2, -6674.0, facing="S")

    # Plaza trees (spaced >= 9m; two in west promenade)
    for tx, tz, sp, sc in (
        (4402.5, -6645.2, "linden", 0.88),
        (4425.0, -6669.5, "oak", 0.92),
        (4405.0, -6672.0, "linden", 0.88),
        (4427.8, -6652.0, "linden", 0.86),
    ):
        add_tree_safe(scene, existing_trees, tx, tz, species=sp, scale=sc, bld_polys=bld_polys, min_sep=8.5)

    # Organic hedges on clear south-west edge & promenade border
    for seed, hpts in (
        (17, [(4410.5, -6655.5), (4416.5, -6655.0)]),
        (18, [(4399.2, -6641.2), (4405.5, -6641.2)]),
        (19, [(4398.6, -6668.6), (4403.6, -6671.0)]),
    ):
        if all(not scene.is_asphalt(px, pz) for px, pz in hpts):
            try:
                scene.add_hedge(hpts, height=1.0, width=0.75, style="privet_trimmed", seed=seed)
            except Exception as e:
                print("wehl hedge warn:", e)

    # Extra OSM-matched bus stop shelter & bench on the Wehlheider Platz / Kirchweg C+D corner (x~4425..4435, z~-6670..-6660)
    add_safe_prop(scene, scene.add_bus_shelter, 4428.0, -6668.0, yaw=90.0, half=1.9, half_z=1.9, bays=1, style="de_glass_dark")


def add_kirchweg_platforms(scene: MapScene, block: str, existing_trees: list, bld_polys: list):
    """Kirchweg raised tram platforms in the median island (OSM ways 180750000/180750001) + stop furniture."""
    # Platform A (north-of-tracks median side, offsets -5.55..-3.62 from _z_allee) & B (+2.10..+4.00)
    add_sloped_platform(scene, 4362.0, 4456.0, -5.55, -3.62, lift=0.22, mat_top="concrete_block_de", mat_side="granite_de",
                        tactile_side="low", chunk=3.0, profile_key="kirchweg_n")
    add_sloped_platform(scene, 4362.0, 4456.0, 2.10, 4.00, lift=0.22, mat_top="concrete_block_de", mat_side="granite_de",
                        tactile_side="high", chunk=3.0, profile_key="kirchweg_s")

    def _plat_top(x: float, d: float) -> float:
        key_p = "kirchweg_n" if d < 0 else "kirchweg_s"
        return _band_top_y(scene, x, d, key_p)

    # Platform A (north median side, d ~ -4.55): shelter, bench, pylon, ticket machine, stop mast
    zA = lambda x, d: _z_allee(x) + d
    dA = -4.55
    add_rotated_prop(scene, scene.add_bus_shelter, 4418.0, zA(4418.0, dA - 0.05), yaw_deg=4.0, hx=2.55, hz=0.68, bays=2, style="de_glass_dark")
    add_rotated_prop(scene, furniture_de.add_german_park_bench, 4430.5, zA(4430.5, dA), yaw_deg=4.0, hx=0.85, hz=0.32, length=1.8, base_y=_plat_top(4430.5, dA))
    add_safe_prop(scene, furniture_de.add_nvv_stop_pylon, 4408.0, zA(4408.0, -4.25), yaw=180.0, half=0.26, base_y=_plat_top(4408.0, -4.25))
    add_rotated_ticket_machine(scene, 4404.6, zA(4404.6, dA), yaw_deg=4.0, facing="E", base_y=_plat_top(4404.6, dA))
    add_rotated_stop_mast(scene, 4425.5, zA(4425.5, -4.35), "KIRCHWEG", facing="S", yaw_deg=4.0, base_y=_plat_top(4425.5, -4.35))
    # Platform B (south median side, d ~ +3.20): shelter, bench, pylon, planter, stop mast, bin
    dB = 3.20
    add_rotated_prop(scene, scene.add_bus_shelter, 4414.0, zA(4414.0, dB + 0.05), yaw_deg=-4.0, hx=2.55, hz=0.68, bays=2, style="de_glass_dark")
    add_rotated_prop(scene, furniture_de.add_german_park_bench, 4428.0, zA(4428.0, dB), yaw_deg=-4.0, hx=0.85, hz=0.32, length=1.8, base_y=_plat_top(4428.0, dB))
    add_safe_prop(scene, furniture_de.add_nvv_stop_pylon, 4404.0, zA(4404.0, 3.35), yaw=0.0, half=0.26, base_y=_plat_top(4404.0, 3.35))
    add_rotated_prop(scene, furniture_de.add_hex_concrete_planter, 4436.0, zA(4436.0, dB), yaw_deg=15.0, hx=0.42, hz=0.42, radius=0.58, height=0.55, base_y=_plat_top(4436.0, dB))
    add_rotated_stop_mast(scene, 4432.0, zA(4432.0, 3.55), "KIRCHWEG", facing="N", yaw_deg=-4.0, base_y=_plat_top(4432.0, 3.55))
    add_waste_bin(scene, 4421.5, zA(4421.5, 3.72), base_y=_plat_top(4421.5, 3.72))


def add_rotated_prop(scene: MapScene, fn, wx: float, wz: float, yaw_deg: float = 0.0, hx: float = 0.5, hz: float = 0.5, **kwargs):
    """Place a furniture prop rotated by yaw_deg; verifies rotated footprint is clear of GM_ASPHALT."""
    if not _rot_rect_clear(scene, wx, wz, yaw_deg, hx, hz):
        placed = False
        for rad in (0.4, 0.8, 1.2, 1.6):
            for ang in range(0, 360, 30):
                nx = wx + math.cos(math.radians(ang)) * rad
                nz = wz + math.sin(math.radians(ang)) * rad
                if _rot_rect_clear(scene, nx, nz, yaw_deg, hx, hz):
                    wx, wz, placed = nx, nz, True
                    break
            if placed:
                break
        if not placed:
            return None
    is_bound = hasattr(fn, "__self__") and fn.__self__ is not None
    try:
        if is_bound:
            return fn((wx, wz), yaw=yaw_deg, **kwargs)
        return fn(scene, (wx, wz), yaw=yaw_deg, **kwargs)
    except TypeError:
        if is_bound:
            return fn((wx, wz), **kwargs)
        return fn(scene, (wx, wz), **kwargs)


def add_rotated_stop_mast(scene: MapScene, wx: float, wz: float, text: str, facing: str = "S", yaw_deg: float = 0.0, base_y: float | None = None):
    """Compact rotated stop pole with shared-atlas NVV-blue name fascia."""
    if not _rot_rect_clear(scene, wx, wz, yaw_deg, 0.52, 0.18):
        return False
    gy = scene.ground_y(wx, wz) if base_y is None else float(base_y)
    rad = math.radians(yaw_deg)
    c, s = math.cos(rad), math.sin(rad)
    fx, fz = c, -s
    wcylinder(scene, wx, wz, gy - 0.35, gy + 3.05, 0.052, "GalvSteelDE", segs=6)
    # Thin backing beam along local X (yaw-aligned)
    for end in (-0.86, 0.86):
        px = wx + fx * end
        pz = wz + fz * end
        wbox(scene, px - 0.045, gy + 2.58, pz - 0.045, px + 0.045, gy + 2.96, pz + 0.045, "DarkMetalFrameDE", skip_bottom=True)
    sign_key = "STOP_" + text
    sign_atlas_register(scene, sign_key, text, bg=(20, 58, 112), fg=(246, 246, 240))
    sign_mat, uv_rect = sign_atlas_lookup(scene, sign_key)
    # Front & back fascia quads slightly rotated
    for side in (1.0, -1.0):
        yx, yz = -s, -c
        o = 0.05 * side
        p0 = (wx - fx * 0.82 + yx * o, gy + 2.62, wz - fz * 0.82 + yz * o)
        p1 = (wx + fx * 0.82 + yx * o, gy + 2.62, wz + fz * 0.82 + yz * o)
        p2 = (wx + fx * 0.82 + yx * o, gy + 2.94, wz + fz * 0.82 + yz * o)
        p3 = (wx - fx * 0.82 + yx * o, gy + 2.94, wz - fz * 0.82 + yz * o)
        _emit_atlas_quad(scene, [p0, p1, p2, p3], (yx * side, 0.0, yz * side), sign_mat, uv_rect)
    return True


def add_rudolphsplatz_stop(scene: MapScene, existing_trees: list, bld_polys: list):
    """Rudolphsplatz tram/bus platform furniture, stop signage & trees (SW-SE block)."""
    add_safe_prop(scene, furniture_de.add_nvv_stop_pylon, 4721.2, -6915.8, yaw=0.0, half=0.3)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4724.8, -6926.5, yaw=0.0, half=1.0, half_z=0.45, length=1.8)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4727.9, -6924.8, yaw=90.0, half=0.45, half_z=1.0, length=1.8)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4718.6, -6926.9, yaw=0.0, half=1.0, half_z=0.45, length=1.8)
    add_safe_prop(scene, furniture_de.add_deutsche_post_box, 4731.2, -6925.8, yaw=90.0, half=0.36)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4720.0, -6922.4, yaw=10.0, half=0.8)
    add_safe_prop(scene, scene.add_bus_shelter, 4721.2, -6924.6, yaw=0.0, half=2.82, half_z=1.25, bays=2, style="de_glass_dark")
    add_stop_sign_mast(scene, 4716.3, -6924.6, "RUDOLPHSPLATZ", facing="E")
    add_waste_bin(scene, 4724.4, -6923.4)
    for tx, tz, sp, sc in ((4712.0, -6928.0, "linden", 0.92), (4738.0, -6922.0, "oak", 0.9), (4700.0, -6910.0, "linden", 0.88), (4745.0, -6928.0, "linden", 0.9)):
        add_tree_safe(scene, existing_trees, tx, tz, species=sp, scale=sc, bld_polys=bld_polys, min_sep=9.0)


def add_goethestrae_stop(scene: MapScene, existing_trees: list, bld_polys: list):
    """Goethestraße stop platform slab + shelter, NVV pylon, seating, planter, signage, bike rack & trees."""
    # Raised platform slab on verified clear band (x 4894..4926, z -6904.0..-6900.8)
    add_slab_world(scene, 4894.6, 4925.4, -6904.0, -6901.0, mat_top="concrete_block_de", lift=0.14, skirt=0.75, mat_side="granite_de")
    top_y = _slab_top_y(scene, 4894.6, 4925.4, -6904.0, -6901.0, lift=0.14)
    # Tactile guidance strip along the platform edge
    add_tactile_strip_x(scene, 4896.0, 4924.0, -6902.55, top_y, width=0.42)
    add_safe_prop(scene, scene.add_bus_shelter, 4908.0, -6902.35, yaw=0.0, half=2.65, half_z=0.75, bays=2, style="de_glass_dark")
    add_safe_prop(scene, furniture_de.add_nvv_stop_pylon, 4916.0, -6902.30, yaw=180.0, half=0.32, base_y=top_y)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4900.0, -6902.35, yaw=0.0, half=0.9, half_z=0.36, length=1.8, base_y=top_y)
    add_safe_prop(scene, furniture_de.add_german_park_bench, 4921.0, -6902.40, yaw=180.0, half=0.9, half_z=0.36, length=1.8, base_y=top_y)
    add_safe_prop(scene, furniture_de.add_hex_concrete_planter, 4904.0, -6902.90, yaw=0.0, half=0.42, base_y=top_y)
    add_safe_prop(scene, furniture_de.add_deutsche_post_box, 4919.0, -6903.25, yaw=90.0, half=0.32, base_y=top_y)
    add_stop_sign_mast(scene, 4923.0, -6902.95, "GOETHESTRASSE", facing="S", base_y=top_y)
    add_bike_rack(scene, 4896.2, -6902.95, count=3, along_z=False)
    add_waste_bin(scene, 4911.8, -6903.15)
    # Additional street trees on verified clear sidewalk strips
    for i, tx in enumerate((4825.0, 4852.0, 4882.0, 4912.0, 4940.0)):
        add_tree_safe(scene, existing_trees, tx, -6928.0 + (i % 2) * 2.0, species="linden" if i % 2 == 0 else "oak", scale=0.9, bld_polys=bld_polys, min_sep=10.0)
    for tx, tz, sp, sc in ((4790.0, -6901.5, "linden", 0.9), (4860.0, -6901.0, "oak", 0.92), (4932.0, -6901.2, "linden", 0.9)):
        add_tree_safe(scene, existing_trees, tx, tz, species=sp, scale=sc, bld_polys=bld_polys, min_sep=9.0)


def add_stop_corridor_signs_and_props(scene: MapScene, key: str, x0, x1, z0, z1):
    """Street-level StVO signs, bollards, benches & planters along sidewalks (auto-nudged off asphalt)."""
    spots = {
        "ks017_wehlheider_platz_nw": [
            (4330.0, -6672.0, "Z274-30"), (4465.0, -6658.0, "Z205"),
            (4380.0, -6688.0, "H"), (4520.0, -6654.0, "Z274-30"),
        ],
        "ks017_rudolphsplatz_sw": [
            (4360.0, -6725.0, "Z205"), (4430.0, -6730.0, "Z274-30"),
            (4520.0, -6752.0, "H"), (4570.0, -6718.0, "Z274-30"),
        ],
        "ks017_allee_mitte_ne": [
            (4625.0, -6675.0, "Z205"), (4680.0, -6668.0, "Z274-30"),
            (4745.0, -6658.0, "H"), (4710.0, -6708.0, "Z215"),
        ],
        "ks017_gesundheitszentrum_ne": [
            (4800.0, -6658.0, "Z205"), (4860.0, -6655.0, "Z274-30"),
            (4915.0, -6650.0, "H"), (4930.0, -6642.0, "Z215"),
        ],
        "ks017_adventskirche_sw_se": [
            (4630.0, -6898.0, "Z205"), (4695.0, -6912.0, "Z274-30"),
            (4754.0, -6912.0, "H"), (4660.0, -6812.0, "Z274-30"),
        ],
        "ks017_fachgericht_se": [
            (4790.0, -6898.0, "Z205"), (4888.0, -6898.0, "Z274-30"),
            (4925.0, -6872.0, "H"), (4860.0, -6935.0, "Z274-30"),
        ],
    }.get(key, [])
    for wx, wz, code in spots:
        add_stvo_sign_clean(scene, wx, wz, yaw=0.0, code=code, height=2.2)


def add_garden_shed(scene: MapScene, wx: float, wz: float, yaw_axis_x: bool = True) -> bool:
    """Small grounded courtyard garden/storage shed (4.0 x 2.6 x 2.35 m) on verified clear spot."""
    hx, hz = (2.0, 1.3) if yaw_axis_x else (1.3, 2.0)
    if not _rect_clear(scene, wx, wz, hx + 0.15, hz + 0.15) or _box_hits_asphalt(scene, wx - hx, wx + hx, wz - hz, wz + hz, 0.9):
        return False
    ys = [scene.ground_y(wx + sx * (hx - 0.3), wz + sz * (hz - 0.3)) for sx in (-1, 1) for sz in (-1, 1)]
    gy_min, gy_max = min(ys), max(ys)
    top = gy_max + 2.25
    wbox(scene, wx - hx, gy_min - 0.55, wz - hz, wx + hx, top, wz + hz, "brick_red_de" if int(abs(wx)) % 2 == 0 else "WeatheredStoneDE", skip_bottom=True)
    wbox(scene, wx - hx - 0.12, top, wz - hz - 0.12, wx + hx + 0.12, top + 0.14, wz + hz + 0.12, "roof_slate_de", skip_bottom=True)
    # Door on south/front face
    wbox(scene, wx - 0.42, gy_max, wz + hz - 0.02, wx + 0.42, top - 0.35, wz + hz + 0.045, "DarkMetalFrameDE", skip_bottom=True)
    return True


def add_courtyard_features(scene: MapScene, key: str, x0: float, x1: float, z0: float, z1: float, bld_polys: list, existing_trees: list):
    """Fill interior residential courtyards with native trees, hedges, garden sheds & a parking bay."""
    # 1) Extra native courtyard trees (zero GLB cost!) on clear interior spots
    grid_specs = {
        "ks017_wehlheider_platz_nw": (24, 22, 6),
        "ks017_rudolphsplatz_sw": (24, 22, 7),
        "ks017_allee_mitte_ne": (22, 22, 6),
        "ks017_gesundheitszentrum_ne": (22, 22, 5),
        "ks017_adventskirche_sw_se": (22, 22, 7),
        "ks017_fachgericht_se": (22, 22, 6),
    }
    step_x, _step_z, max_trees = grid_specs.get(key, (26, 26, 5))
    added_trees = 0
    # Deterministic scan
    gx = x0 + 20.0
    gi = 0
    while gx <= x1 - 18.0 and added_trees < max_trees:
        gz = z0 + 20.0 + (gi % 3) * 17.0
        while gz <= z1 - 20.0 and added_trees < max_trees:
            sp = "birch" if (int(gx + gz) % 7 == 0) else ("oak" if (gi + int(gz)) % 2 == 0 else "linden")
            if add_tree_safe(scene, existing_trees, gx, gz, species=sp, scale=0.84 + 0.05 * (gi % 3), bld_polys=bld_polys, min_sep=11.0):
                added_trees += 1
            gz += 23.0
        gx += step_x
        gi += 1

    # 2) Clear-yard scan for sheds, hedges, parking bays & benches
    clear_pts = []
    yx = x0 + 26.0
    iy = 0
    while yx <= x1 - 26.0:
        yz = z0 + 26.0 + (iy % 2) * 13.0
        while yz <= z1 - 26.0:
            if _rect_clear_dense(scene, yx - 4.2, yx + 4.2, yz - 3.2, yz + 3.2, pad=0.3, step=1.2) and not _near_buildings(yx, yz, bld_polys, pad=4.6):
                clear_pts.append((yx, yz))
            yz += 21.0
        yx += 24.0
        iy += 1

    n_sheds = 0
    for (sx, sz) in clear_pts:
        if n_sheds >= 3:
            break
        if add_garden_shed(scene, sx, sz, yaw_axis_x=((int(abs(sx)) + n_sheds) % 2 == 0)):
            n_sheds += 1

    # Parking bays in verified large clear courtyard rectangles (Cycle 3: 2 bays per block where clear)
    bay_spots = {
        "ks017_wehlheider_platz_nw": [(4267.0, 4297.0, -6593.0, -6580.0), (4267.0, 4297.0, -6533.0, -6520.0)],
        "ks017_rudolphsplatz_sw": [(4264.0, 4294.0, -6921.0, -6908.0), (4264.0, 4294.0, -6876.0, -6863.0)],
        "ks017_allee_mitte_ne": [(4614.0, 4644.0, -6636.0, -6623.0), (4623.0, 4653.0, -6597.0, -6584.0)],
        "ks017_gesundheitszentrum_ne": [(4792.0, 4822.0, -6534.0, -6521.0), (4855.0, 4885.0, -6555.0, -6542.0)],
        "ks017_adventskirche_sw_se": [(4626.0, 4656.0, -6915.0, -6902.0), (4626.0, 4656.0, -6885.0, -6872.0)],
        "ks017_fachgericht_se": [(4789.0, 4819.0, -6936.0, -6923.0), (4789.0, 4819.0, -6813.0, -6800.0)],
    }.get(key, [])
    for (bx0, bx1, bz0, bz1) in bay_spots:
        if _rect_clear_dense(scene, bx0, bx1, bz0, bz1, pad=0.35, step=0.9) and not _near_buildings(0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1), bld_polys, pad=2.6):
            corners = [(bx0, bz0), (bx1, bz0), (bx1, bz1), (bx0, bz1)]
            if _poly_clear_of_asphalt(scene, corners, pad=0.2):
                try:
                    scene.add_parking_bay(corners, bays=4, angle_deg=90, surface="cobble_cool_de", with_cars=False)
                except Exception as e:
                    print("parking bay warn:", e)

    # Cycle 5: courtyard cobblestone patio patches (NW/SW hero residential courtyards + others)
    # placed on verified clear points away from sheds & asphalt with a bench or planter.
    n_patio = 0
    max_patio = 2 if key in ("ks017_wehlheider_platz_nw", "ks017_rudolphsplatz_sw") else 1
    for (px, pz) in reversed(clear_pts[-4:]):
        if n_patio >= max_patio:
            break
        px0, px1, pz0, pz1 = px - 3.2, px + 3.2, pz - 2.4, pz + 2.4
        if not _rect_clear_dense(scene, px0, px1, pz0, pz1, pad=0.25, step=0.8):
            continue
        if _near_buildings(px, pz, bld_polys, pad=3.2):
            continue
        if _box_hits_asphalt(scene, px0, px1, pz0, pz1, 0.9):
            continue
        if add_slab_world(scene, px0, px1, pz0, pz1, mat_top="cobble_cool_de", lift=0.055, skirt=0.55, clear_check=False):
            n_patio += 1

    # Courtyard hedges (Cycle 3: NW/SW now also get 1-2 organic hedges)
    n_hedges = 0
    max_h = 2 if key in ("ks017_wehlheider_platz_nw", "ks017_rudolphsplatz_sw") else 2
    hedge_pts = clear_pts[:8] if key == "ks017_rudolphsplatz_sw" else clear_pts
    for (hx, hz) in hedge_pts:
        if n_hedges >= max_h:
            break
        hpts = [(hx - 3.5, hz + 3.6), (hx + 3.5, hz + 3.6)] if (int(abs(hx)) + n_hedges) % 2 == 0 else [(hx + 4.4, hz - 2.5), (hx + 4.4, hz + 2.5)]
        if all(not scene.is_asphalt(px, pz) for px, pz in hpts) and _rect_clear_dense(scene, min(hpts[0][0], hpts[1][0]) - 0.5, max(hpts[0][0], hpts[1][0]) + 0.5, min(hpts[0][1], hpts[1][1]) - 0.5, max(hpts[0][1], hpts[1][1]) + 0.5, pad=0.1, step=1.0):
            try:
                scene.add_hedge(hpts, height=1.0, width=0.75, style="privet_trimmed", seed=100 + n_hedges + int(abs(hx)) % 97)
                n_hedges += 1
            except Exception as e:
                print("courtyard hedge warn:", e)

    # Cycle 5: parked cars on verified clear, flat, off-asphalt courtyard spots
    car_specs = {
        "ks017_wehlheider_platz_nw": [
            (4316.0, -6629.0, 0.0, "wagon", (142, 146, 152)), (4446.0, -6609.0, 135.0, "sedan", (168, 172, 176)),
            (4366.0, -6614.0, 0.0, "sedan", (44, 56, 88)), (4512.0, -6564.0, 0.0, "van", (206, 204, 198)),
        ],
        "ks017_rudolphsplatz_sw": [
            (4341.0, -6944.0, 0.0, "sedan", (128, 34, 34)), (4380.0, -6808.0, 0.0, "wagon", (150, 154, 160)),
            (4344.0, -6856.0, 0.0, "van", (208, 206, 200)), (4278.0, -6886.0, 0.0, "sedan", (36, 60, 96)),
        ],
        "ks017_allee_mitte_ne": [
            (4626.0, -6624.0, 45.0, "sedan", (120, 124, 130)), (4646.0, -6624.0, 0.0, "wagon", (72, 78, 84)),
            (4658.0, -6658.0, 0.0, "sedan", (176, 172, 162)),
        ],
        "ks017_gesundheitszentrum_ne": [
            (4811.0, -6574.0, 0.0, "sedan", (148, 152, 158)), (4868.0, -6568.0, 0.0, "wagon", (54, 72, 104)),
            (4931.0, -6729.0, 90.0, "sedan", (190, 190, 188)),
        ],
        "ks017_adventskirche_sw_se": [
            (4661.0, -6929.0, 0.0, "sedan", (138, 142, 148)), (4691.0, -6934.0, 0.0, "wagon", (36, 72, 58)),
            (4688.0, -6802.0, 90.0, "van", (202, 200, 194)), (4712.0, -6802.0, 90.0, "sedan", (112, 38, 40)),
        ],
        "ks017_fachgericht_se": [
            (4826.0, -6864.0, 135.0, "sedan", (128, 132, 138)), (4887.0, -6880.0, 0.0, "wagon", (48, 64, 92)),
            (4923.0, -6802.0, 0.0, "sedan", (186, 184, 178)),
        ],
    }.get(key, [])
    for (cx_c, cz_c, yaw_c, sty_c, col_c) in car_specs:
        add_parked_car_safe(scene, cx_c, cz_c, yaw_c, style=sty_c, color=col_c, bld_polys=bld_polys)

    # Cycle 5: compact Parkscheinautomat near parking bays / courtyard approaches (clear sidewalk spots)
    meter_specs = {
        "ks017_wehlheider_platz_nw": [(4305.0, -6586.0, 180.0), (4428.0, -6546.0, 0.0)],
        "ks017_rudolphsplatz_sw": [(4302.0, -6909.0, 90.0), (4302.0, -6864.0, 90.0)],
        "ks017_allee_mitte_ne": [(4648.0, -6627.0, 0.0), (4696.0, -6634.0, 0.0)],
        "ks017_gesundheitszentrum_ne": [(4826.0, -6530.0, 180.0), (4888.0, -6550.0, 180.0)],
        "ks017_adventskirche_sw_se": [(4659.0, -6908.0, 0.0), (4659.0, -6876.0, 0.0)],
        "ks017_fachgericht_se": [(4823.0, -6926.0, 0.0), (4823.0, -6803.0, 0.0)],
    }.get(key, [])
    for (mx, mz, myaw) in meter_specs:
        ax, az = 0.0, 0.0
        for _rad in (0.0, 1.0, 2.0, 3.0):
            if _rad == 0.0:
                cx_m, cz_m = mx, mz
            else:
                cx_m, cz_m = mx, mz
                placed = False
                for ang in range(0, 360, 30):
                    nx = mx + math.cos(math.radians(ang)) * _rad
                    nz = mz + math.sin(math.radians(ang)) * _rad
                    if _rect_clear(scene, nx, nz, 0.42, 0.42) and not _near_buildings(nx, nz, bld_polys, pad=0.7):
                        cx_m, cz_m = nx, nz
                        placed = True
                        break
                if not placed:
                    continue
            if _rect_clear(scene, cx_m, cz_m, 0.42, 0.42) and not _near_buildings(cx_m, cz_m, bld_polys, pad=0.7):
                add_safe_prop(scene, furniture_de.add_parking_meter_de, cx_m, cz_m, yaw=myaw, half=0.40, half_z=0.40)
                break

    # A couple of courtyard benches on clear spots
    for k, (bx, bz) in enumerate(clear_pts[1:3]):
        if key in ("ks017_wehlheider_platz_nw", "ks017_rudolphsplatz_sw"):
            break
        add_safe_prop(scene, furniture_de.add_german_park_bench, bx, bz + 4.0, yaw=0.0, half=0.95, half_z=0.42, length=1.7)


def main():
    _enable_fast_architecture()
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = gt["bbox"]
    tiles = sec["tiles"]

    HERO_ADVENTSKIRCHE = "way/290642912"
    HERO_FACHGERICHT_OSM = "way/37770630"
    REPLACED_IDS = {
        HERO_ADVENTSKIRCHE,
        "Building_DEHE06180000tkS0",
        "Building_DEHE06180000tkRW",
        "Building_DEHE06180000tkRU",
        "way/667742719",
        HERO_FACHGERICHT_OSM,
    }
    fg_osm = None
    for ob in gt["osm"]["buildings"]:
        if ob.get("id") == HERO_FACHGERICHT_OSM:
            fg_osm = ob
            break

    global_bld_polys = []
    for b in gt["buildings"]:
        poly = b["polygon_world"]
        xs = [p[0] for p in poly]
        zs = [p[1] for p in poly]
        global_bld_polys.append((poly, min(xs), max(xs), min(zs), max(zs)))

    subblocks = [
        ("ks017_wehlheider_platz_nw", "KS-017 Wehlheider Platz NW", 4250.0, 4600.0, -6700.0, -6480.0, (4425.0, -6595.0)),
        ("ks017_rudolphsplatz_sw", "KS-017 Rudolphsplatz SW", 4250.0, 4600.0, -6950.0, -6700.0, (4425.0, -6825.0)),
        ("ks017_allee_mitte_ne", "KS-017 Allee Mitte NE", 4600.0, 4775.0, -6740.0, -6480.0, (4688.0, -6610.0)),
        ("ks017_gesundheitszentrum_ne", "KS-017 Gesundheitszentrum NE", 4775.0, 4950.0, -6740.0, -6480.0, (4862.0, -6610.0)),
        ("ks017_adventskirche_sw_se", "KS-017 Adventskirche SW-SE", 4600.0, 4775.0, -6950.0, -6740.0, (4690.0, -6845.0)),
        ("ks017_fachgericht_se", "KS-017 Fachgericht SE", 4775.0, 4950.0, -6950.0, -6740.0, (4842.0, -6876.0)),
    ]

    scenes = {}
    for key, title, x0, x1, z0, z1, anc in subblocks:
        sc = MapScene(name=key, tiles=tiles, anchor_xz=anc, radius=420.0)
        _reg_mats(sc)
        scenes[key] = {"scene": sc, "title": title, "x0": x0, "x1": x1, "z0": z0, "z1": z1, "blds": []}

    for b in gt["buildings"]:
        bid = str(b.get("id", ""))
        if bid in REPLACED_IDS:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        placed = False
        for key, *_ in subblocks:
            sb = scenes[key]
            if sb["x0"] <= cx <= sb["x1"] and sb["z0"] <= cz <= sb["z1"]:
                sb["blds"].append(b)
                placed = True
                break
        if not placed:
            print("WARN building outside subblocks:", bid, cx, cz)

    # Deep-facade / shop / balcony / Erker priority lists
    deep_ids = {
        "way/186011913",  # AWO-Hort Willi Allee
        "way/40633669",   # tall boulevard block NW
        "way/181088238",  # yellow double_saltbox block NW
        "Building_DEHE06180000tmtE",  # large retail NW
        "way/705150131",  # apartments near Wehlheider Platz
        "way/39267893",   # office SW
        "way/172989754",  # office near Rudolphsplatz
        "way/41896468",   # office west
        "way/199830261",  # Weinhandlung Schluckspecht block
        "way/194082315",  # Thula Fashion SW
        "way/129493387",  # Feiner Stoff SW
        "Building_DEHE06180000tmXH",  # tall apartment NE
        "Building_DEHE06180000tmPW",  # tall apartment NE
        "way/40631631",   # school NE
        "way/155060942",  # Wilhelmshoeher Allee 109 block
        "way/40634541",   # Arokaya Thai block
        "way/147975177",  # Gesundheitszentrum
        "way/148894794",  # AWO-Pflegeheim
        "way/251217953",  # Haarbibis block
        "way/47586328",   # Edelmann Bike block
        "way/39268025",   # apartments SE near Adventskirche
        "way/175546902",  # Aerztehaus SE
        "way/51355534",   # apartments SE
    }
    erker_ids = {
        "way/172989754", "way/199830261", "way/39267893", "way/41896468",
        "way/64166624", "way/155060935", "way/155060942", "way/40634541",
        "Building_DEHE06180000tmPW", "way/40633669", "way/181088238",
        "way/39268025", "way/175546902", "way/186014806", "way/1365693508",
        "way/144736321", "way/131416922",
    }
    # Expanded OSM shopfronts (verified across 32 real OSM shop nodes along the corridor & side streets)
    shop_ids = {
        # NW block
        "way/179810085": ("EINKAUFECK", (28, 92, 52)),
        "Building_DEHE06180000tmtE": ("EDEKA", (156, 34, 34)),
        "Building_DEHE06180000tmtz": ("ROSSMANN", (156, 34, 34)),
        "way/182711478": ("LOST & FOUND", (40, 40, 46)),
        "way/40633670": ("HAARMONIE", (128, 72, 28)),
        "way/186014806": ("AUGENTREND", (28, 68, 128)),
        "way/186014817": ("BEAUTY-WELT", (146, 54, 96)),
        "way/41896468": ("NATURAL FAKE", (36, 60, 72)),
        # SW block
        "way/172989754": ("REBBE OPTIK", (28, 68, 128)),
        "way/199830261": ("WEIN SCHLUCKSPECHT", (112, 30, 44)),
        "way/172989756": ("FOTO STUDIO", (40, 46, 56)),
        "way/199889215": ("BUCHLAND", (44, 82, 60)),
        "way/193580660": ("ZILAN COSMETICS", (146, 54, 96)),
        "way/1365693508": ("TOMS FAHRRAD", (34, 82, 64)),
        "way/194093363": ("HENNIG MODE", (52, 52, 64)),
        "way/194093354": ("HAARPARADIES", (128, 72, 28)),
        "way/194082308": ("JUWELIER NADO", (96, 74, 34)),
        "way/194082315": ("THULA FASHION", (112, 48, 88)),
        "way/129493387": ("FEINER STOFF", (68, 56, 96)),
        "way/194082310": ("BUCHHANDLUNG", (44, 82, 60)),
        # NE mid block
        "way/155060937": ("ERBEN ELEKTRO", (36, 46, 62)),
        "way/155060942": ("ORTHOPAEDIE", (28, 88, 116)),
        "way/155060935": ("FRISEUR ANNIE", (128, 72, 28)),
        "way/40634541": ("AROKAYA THAI", (104, 52, 28)),
        "way/40634539": ("REISEBUERO IKARUS", (28, 68, 128)),
        "way/64166624": ("CORA KOSMETIK", (146, 54, 96)),
        "way/64165347": ("MUSTER & SOHN", (82, 62, 42)),
        "way/131416922": ("WEIN DEPOT", (112, 30, 44)),
        # NE ges block
        "way/147975177": ("GESUNDHEIT", (26, 74, 128)),
        "Building_DEHE06180000tmPD": ("IBO FRISEUR", (128, 72, 28)),
        "Building_DEHE06180000tmQg": ("KRYO KASSEL", (40, 92, 112)),
        "way/251217953": ("HAARBIBIS", (128, 72, 28)),
        "Building_DEHE06180000tmQO": ("KUHN FEUERSCHUTZ", (60, 34, 34)),
        "Building_DEHE06180000tmQy": ("ROSENROT TATTOO", (94, 28, 42)),
        # SE blocks
        "way/47586328": ("EDELMANN BIKE", (34, 82, 64)),
        "way/255440561": ("AFFE UND WOLF", (82, 48, 96)),
        "way/186011913": ("AWO HORT", (28, 92, 52)),
        "Building_DEHE06180000tkSF": ("PIANOHAUS", (64, 44, 34)),
        "way/82451110": ("GOETHESTERN", (128, 72, 28)),
        "way/1363153744": ("KIOSK TREICHEL", (28, 92, 52)),
    }

    for key, title, x0, x1, z0, z1, anc in subblocks:
        sb = scenes[key]
        scene = sb["scene"]
        blds = sb["blds"]
        print(f"[{key}] buildings={len(blds)}", flush=True)

        bld_polys = []
        for b in blds:
            poly = b["polygon_world"]
            xs = [p[0] for p in poly]
            zs = [p[1] for p in poly]
            bld_polys.append((poly, min(xs), max(xs), min(zs), max(zs)))

        ges_bh = None
        # Budget governor per sub-block: NW & SW stay in compact-bay mode (many buildings),
        # with selective deep recessed facades, Erker, dormers & Raffstore shutters on priority blocks.
        tight_budget = key in ("ks017_wehlheider_platz_nw", "ks017_rudolphsplatz_sw")
        nw_sw_hero = {
            "ks017_wehlheider_platz_nw": {"way/40633669", "way/186011913", "way/181088238", "way/41896468", "way/48247535", "way/181088239", "way/181088240", "Building_DEHE06180000tmtE"},
            "ks017_rudolphsplatz_sw": {"way/172989754", "way/39267893", "way/199830261", "way/194082305", "way/194082315", "way/129493387", "way/194082319"},
        }.get(key, set())

        for idx, b in enumerate(blds):
            bid = str(b.get("id", ""))
            h_b = float(b.get("height_m") or 10.0)
            area_b = float(b.get("area_m2") or 0.0)
            bt_low = str(b.get("building_type") or "").lower()
            rf_low = str(b.get("roof_shape") or "").lower()
            if tight_budget:
                is_erker = (bid in {"way/172989754", "way/41896468", "way/40633669", "way/181088238", "way/199830261", "way/39267893"})
                n_dorm = 1 if (bid in nw_sw_hero and h_b >= 13.0 and area_b >= 240.0 and idx % 2 == 0) else 0
                if bid not in nw_sw_hero:
                    n_dorm = 0
            else:
                is_erker = (bid in erker_ids)
                n_dorm = 2 if int(abs(b["cx"]) + idx) % 2 == 0 else 1
                if not (h_b >= 9.8 and area_b >= 90.0 and bid not in REPLACED_IDS):
                    n_dorm = 0
            if area_b < 160.0:
                is_erker = False
            do_cornice = (h_b >= 8.6 and area_b >= 55.0)
            n_string = (1 if bid in nw_sw_hero else 0) if tight_budget else (2 if bid in deep_ids else 1)
            # Cycle 4: classify flat commercial/institutional roofs AFTER the pitched-conversion rule
            _w_m, _r_type, _r_mat, _w_sty = kbk.pick_kassel_materials(b, idx)
            _modern = ("commercial", "retail", "office", "supermarket", "industrial", "warehouse",
                       "parking", "school", "hospital", "kindergarten", "garages", "carport", "kiosk")
            _fl_pre = max(1, min(11, int(round(max(3.2, h_b - (2.6 if _r_type in ("gable", "hip") else 0.4)) / 3.15))))
            is_flat_final = (_r_type == "flat" and ("flat" in rf_low or bt_low in _modern or _fl_pre > 8)) or bid == "way/147975177"
            # Rooftop skylight strips / HVAC / penthouses on all institutional & commercial flat decks
            n_sky, n_hvac, n_pent = 0, 0, 0
            if is_flat_final and bid != "way/147975177" and area_b >= 70.0:
                if tight_budget:
                    if area_b >= 260.0 and bt_low in ("retail", "commercial", "office", "school", "yes", "supermarket"):
                        n_sky, n_hvac = 2, 1
                        n_pent = 1 if (area_b >= 600.0 or h_b >= 12.0) else 0
                else:
                    if area_b >= 150.0:
                        n_sky = 3 if area_b >= 420.0 else 2
                        n_hvac = 2 if area_b >= 420.0 else 1
                        n_pent = 1 if area_b >= 280.0 and h_b >= 6.0 else 0
            # Side-street / courtyard secondary deep facade windows for select landmark & large blocks
            # (kept off tight NW/SW heroes to stay under 3.45 MiB with full 512 px PBR maps)
            deep_sides_extra = bid in {
                "way/147975177", "way/148894794", "way/40631631", "way/39268025",
            }

            if key == "ks017_gesundheitszentrum_ne" and bid == "way/147975177":
                ges_bh = add_building_compact(
                    scene, b, bbox, idx=idx, wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de",
                    win_style="ribbon", deep_primary=True, with_balcony=False,
                    shop_sign="GESUNDHEIT", awning=(26, 74, 128),
                    erker=False, dormers=0, cornice=True, string_courses=2,
                    skylights=3, hvac=0, penthouses=1, deep_sides=True, deep_max_floors=6,
                )
                continue
            if key == "ks017_adventskirche_sw_se" and bid == "way/39268025":
                add_building_compact(
                    scene, b, bbox, idx=idx, wall_mat="plaster_warm_de", roof="mansard", roof_mat="roof_slate_de",
                    deep_primary=True, with_balcony=True, erker=True, dormers=2, cornice=True, string_courses=2,
                    erker_extra=True, raffstore=True, deep_sides=True,
                )
                continue
            if bid in deep_ids:
                shop_sign, awning = shop_ids.get(bid, (None, None))
                add_building_compact(
                    scene, b, bbox, idx=idx, deep_primary=True, with_balcony=(idx % 2 == 0 and key not in ("ks017_wehlheider_platz_nw", "ks017_rudolphsplatz_sw")),
                    shop_sign=shop_sign, awning=awning, erker=is_erker, dormers=n_dorm,
                    cornice=do_cornice, string_courses=n_string, entry_door=(shop_sign is None),
                    tight=tight_budget, raffstore=(bid in nw_sw_hero or (not tight_budget and idx % 3 == 0)),
                    erker_extra=(bid in erker_ids and area_b >= 220.0),
                    skylights=n_sky, hvac=n_hvac, penthouses=n_pent,
                    deep_sides=deep_sides_extra,
                    plinth_trim=(bid in deep_ids or bid in nw_sw_hero or area_b >= 340.0),
                    downspouts=(bid in deep_ids or bid in nw_sw_hero or area_b >= 300.0),
                    erker_mode=(2 if (bid in erker_ids and area_b >= 360.0) else (1 if (bid in erker_ids and area_b >= 220.0) else 0)),
                )
                continue
            if bid in shop_ids:
                shop_sign, awning = shop_ids[bid]
                add_building_compact(
                    scene, b, bbox, idx=idx, shop_sign=shop_sign, awning=awning,
                    erker=is_erker, dormers=n_dorm, cornice=do_cornice,
                    string_courses=n_string, entry_door=(idx % 4 == 0 and not tight_budget),
                    tight=tight_budget,
                    raffstore=((bid in nw_sw_hero and bid in erker_ids) or (not tight_budget and idx % 4 == 1)),
                    skylights=n_sky, hvac=n_hvac, penthouses=n_pent,
                    plinth_trim=(bid in deep_ids or bid in nw_sw_hero or area_b >= 340.0),
                    downspouts=(bid in deep_ids or bid in nw_sw_hero or area_b >= 300.0),
                    erker_mode=(1 if (bid in erker_ids and area_b >= 220.0) else 0),
                )
                continue
            add_building_compact(
                scene, b, bbox, idx=idx, erker=is_erker, dormers=n_dorm,
                cornice=do_cornice, string_courses=n_string,
                entry_door=(idx % 6 == 0 and not tight_budget),
                tight=tight_budget, raffstore=(not tight_budget and idx % 5 == 2),
                skylights=n_sky, hvac=n_hvac, penthouses=n_pent,
                plinth_trim=(bid in deep_ids or area_b >= 360.0), downspouts=(bid in deep_ids or area_b >= 360.0),
            )

        existing_trees = []
        if key == "ks017_wehlheider_platz_nw":
            # NW owns north curb/masts/lamps (+1 side) across x 4250..4600; SW owns -1 side; NW emits cross-spans
            m_all = _compute_allee_masts(scene, 4250.0, 4600.0, global_bld_polys)
            add_boulevard_corridor(scene, gt, 4250.0, 4600.0, bld_polys, -6700.0, -6480.0,
                                   side_owner=1.0, all_bld_polys=global_bld_polys, span_owner=True, lamp_owner=1.0)
            add_avenue_side_trees(scene, 4250.0, 4600.0, 1.0, existing_trees, bld_polys, m_all[1.0])
            add_wehlheider_platz(scene, existing_trees, bld_polys)
            add_kirchweg_platforms(scene, "nw", existing_trees, bld_polys)
            add_zebra_rm(scene, 4372.0, _z_allee(4372.0), width_road=22.0)
            add_stop_corridor_signs_and_props(scene, key, x0, x1, z0, z1)
            add_courtyard_features(scene, key, x0, x1, z0, z1, bld_polys, existing_trees)
        elif key == "ks017_rudolphsplatz_sw":
            m_all = _compute_allee_masts(scene, 4250.0, 4600.0, global_bld_polys)
            add_boulevard_corridor(scene, gt, 4250.0, 4600.0, bld_polys, -6950.0, -6700.0,
                                   side_owner=-1.0, all_bld_polys=global_bld_polys, span_owner=False, lamp_owner=-1.0)
            add_avenue_side_trees(scene, 4250.0, 4600.0, -1.0, existing_trees, bld_polys, m_all[-1.0])
            add_goethe_catenary(scene, gt, 4490.0, 4600.0, bld_polys)
            add_goethe_trees(scene, gt, 4490.0, 4600.0, existing_trees, bld_polys)
            add_stop_corridor_signs_and_props(scene, key, x0, x1, z0, z1)
            add_courtyard_features(scene, key, x0, x1, z0, z1, bld_polys, existing_trees)
        elif key == "ks017_allee_mitte_ne":
            m_all = _compute_allee_masts(scene, 4600.0, 4775.0, global_bld_polys)
            add_boulevard_corridor(scene, gt, 4600.0, 4775.0, bld_polys, -6740.0, -6480.0,
                                   side_owner=None, all_bld_polys=global_bld_polys, span_owner=True, lamp_owner=None)
            add_boulevard_trees(scene, 4600.0, 4775.0, existing_trees, bld_polys, masts=m_all[-1.0] + m_all[1.0])
            add_zebra_rm(scene, 4688.0, _z_allee(4688.0), width_road=22.0)
            add_stop_corridor_signs_and_props(scene, key, x0, x1, z0, z1)
            add_courtyard_features(scene, key, x0, x1, z0, z1, bld_polys, existing_trees)
        elif key == "ks017_gesundheitszentrum_ne":
            m_all = _compute_allee_masts(scene, 4775.0, 4950.0, global_bld_polys)
            add_boulevard_corridor(scene, gt, 4775.0, 4950.0, bld_polys, -6740.0, -6480.0,
                                   side_owner=None, all_bld_polys=global_bld_polys, span_owner=True, lamp_owner=None)
            add_boulevard_trees(scene, 4775.0, 4950.0, existing_trees, bld_polys, masts=m_all[-1.0] + m_all[1.0])
            add_gesundheitszentrum_extras(scene, ges_bh, existing_trees, bld_polys)
            add_stop_corridor_signs_and_props(scene, key, x0, x1, z0, z1)
            add_courtyard_features(scene, key, x0, x1, z0, z1, bld_polys, existing_trees)
        elif key == "ks017_adventskirche_sw_se":
            ensure_stained_glass_tex(scene)
            add_adventskirche(scene, existing_trees, bld_polys)
            add_rudolphsplatz_stop(scene, existing_trees, bld_polys)
            add_goethe_catenary(scene, gt, 4600.0, 4775.0, bld_polys)
            add_goethe_trees(scene, gt, 4600.0, 4775.0, existing_trees, bld_polys)
            add_stop_corridor_signs_and_props(scene, key, x0, x1, z0, z1)
            add_courtyard_features(scene, key, x0, x1, z0, z1, bld_polys, existing_trees)
        elif key == "ks017_fachgericht_se":
            if fg_osm is not None:
                add_fachgerichtszentrum(scene, fg_osm, bbox, existing_trees, bld_polys)
            add_goethestrae_stop(scene, existing_trees, bld_polys)
            add_goethe_catenary(scene, gt, 4775.0, 4950.0, bld_polys)
            add_goethe_trees(scene, gt, 4775.0, 4950.0, existing_trees, bld_polys)
            add_zebra_rm(scene, 4840.0, -6906.0, width_road=9.0, band_len=3.0, n_bars=5)
            add_stop_corridor_signs_and_props(scene, key, x0, x1, z0, z1)
            add_courtyard_features(scene, key, x0, x1, z0, z1, bld_polys, existing_trees)

        # Finalize shared shop/stair signage atlas for this GLB (single JPEG + material)
        sign_atlas_finalize(scene)

        # Coarse disjoint masks: 2x2 quadrants inside each sub-block (strictly inside sector bbox)
        mx0, mx1 = max(bbox[0] + 0.5, x0 + 0.5), min(bbox[1] - 0.5, x1 - 0.5)
        mz0, mz1 = max(bbox[2] + 0.5, z0 + 0.5), min(bbox[3] - 0.5, z1 - 0.5)
        mxm = round(0.5 * (mx0 + mx1), 2)
        mzm = round(0.5 * (mz0 + mz1), 2)
        extra_masks = [
            {"minX": round(mx0, 2), "maxX": mxm, "minZ": round(mz0, 2), "maxZ": mzm},
            {"minX": mxm, "maxX": round(mx1, 2), "minZ": round(mz0, 2), "maxZ": mzm},
            {"minX": round(mx0, 2), "maxX": mxm, "minZ": mzm, "maxZ": round(mz1, 2)},
            {"minX": mxm, "maxX": round(mx1, 2), "minZ": mzm, "maxZ": round(mz1, 2)},
        ]
        sb["extra_masks"] = extra_masks

        glb_path = os.path.join(GLB_DIR, f"{key}.glb")
        man_path = os.path.join(ksh.sector_dir(SECTOR_ID), "exports", f"{key}_manifest.json")
        os.makedirs(os.path.dirname(man_path), exist_ok=True)
        print(f"[{key}] pre-export verts={len(scene.mesh.verts)} tris={scene.mesh.triangle_count()} trees={len(scene.tree_instances)}", flush=True)
        ok, rep = scene.build_and_verify(glb_path, max_mib=3.45, out_manifest_json=man_path, raise_on_fail=False)
        print(f"[{key}] export ok={ok} size_mib={rep.get('size_mib')} tris={rep.get('tris')} road_hits={rep.get('road_hits')} max_lev={rep.get('max_levitation_m')} errors={rep.get('errors')}", flush=True)
        sb["report"] = rep

    specs = []
    for key, title, *_ in subblocks:
        sb = scenes[key]
        specs.append({
            "scene": sb["scene"],
            "id": key,
            "name": title,
            "glb": os.path.join(GLB_DIR, f"{key}.glb"),
            "report": sb["report"],
            "extra_masks": sb["extra_masks"],
        })
    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=sec.get("existing_landmark_ids", []))
    print("REGISTERED:", res, flush=True)


if __name__ == "__main__":
    main()
