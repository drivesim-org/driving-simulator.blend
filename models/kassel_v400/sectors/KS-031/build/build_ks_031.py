#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-031 - Wehlheiden Zentrum / Schoenfelder Strasse (Tier 2) Cycle 3 Builder.

10 strictly disjoint consolidated sub-block GLBs (each <= 2.20 MiB), 100% building recovery:
  - kirche_sw: Wehlheider Kirche hero (3D arched windows, stepped buttresses, belfry
    louvers, clock dials, portal, dormers, skylights, gold cross), Kita Kohlestiftchen,
    Pettenkoferstrasse bus stop, sidewalk/curb ribbons, trees, parked cars.
  - west_landkreis / west_nw / sw_lidl / west_autohaus / west_ne /
    mid_south / mid_center / mid_north_w / mid_north_e / center_se / center_mid / center_n:
    ALL 495 filtered buildings recovered via strict footprint resolver (polygon-first,
    oriented-rect, local shrink), bespoke named landmarks (Lidl, Autohaus Hermann,
    Starke+Reichert, Aral, Esso, Friedhofsverwaltung, Froebelseminar, Landkreis Kassel,
    Tapetenpassage, Kita, Jung Spedition, Betz Grabmale), FSB-safe sidewalk + granite
    curb ribbons with tree pits, 110+ native trees, parked cars, StVO signs, bike racks,
    awnings, balconies, dormers, chimneys, HVAC, hedges, lamps.
Cycle 3 upgrades: 10 consolidated GLBs (down from 13), full-sector radius=1150 m
overview loading, split grade-hugging sidewalk pieces (>=2.8 km sidewalks), dressed
commercial forecourts (RM bays, cart corrals, EV chargers, railings, dock bumpers
and levelers, Aral/Esso canopies and price totems), churchyard sandstone wall +
wrought-iron railings + lanterns + flowerbeds, 10 OSM traffic signal masts,
compact parking meters, 100 parked cars (detailed + compact), lean framed windows
on all facades, pitched/hip roof variety (105+ converted flat roofs), dormers and
chimneys, PBR textures capped to 256/192 px.

Strictly ASCII / English. No Cyrillic. Uses mapkit hedges (leaf cards only).
"""
from __future__ import annotations

import json
import math
import os
import random
import sys

# Pre-import Blender's native numpy & PIL (py3.13) before ksh prepends venv site-packages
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
from mapkit.terrain_math import smooth_road_edge_y
from mapkit.streets import _polyline_normals
import kassel_builder_kit as kbk

SECTOR_ID = "KS-031"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-031"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
os.makedirs(OUT_DIR, exist_ok=True)

CHURCH_ID = "Building_DEHE06180000tlYE"
# Cycle 4: west edge clipped to x>=3501.15 so footprint_min_ground_y sampling (+-0.8m)
# never falls outside the FSB tile at x<3500.75 (which returns bogus 178.66m -> 8m sunken buildings).
BBOX = (3501.15, 4449.6, -6399.6, -5850.6)
COMPACT_TEX_DIR = os.path.join(SDIR, "build", "_compact_tex")
GLOBAL_TREE_PTS = []
ALL_NEW_TREE_PTS = []
_REPROF_STAT = []
_DOP_IMG = None
_OTHER_SECTOR_TREES_LOADED = False

WALL_POOL_A = [
    "plaster_cream_de", "plaster_warm_de", "plaster_grey_de",
    "PlasterOchreDE", "PlasterSageDE", "SandstoneBuffDE",
    "plaster_cream_de", "PlasterRoseDE",
]
SHOP_NAMES = [
    "BACKEREI", "APOTHEKE", "OPTIK", "FRISEUR", "BLUMENHAUS",
    "KONDITOREI", "BUCHHANDLUNG", "CAFE", "MODEHAUS", "RESTAURANT",
]
SHOP_BG = (26, 32, 40)
SHOP_FG = (244, 242, 236)
AWNING_MATS = ["KS031AwnRedDE", "KS031AwnGreenDE", "KS031AwnCreamDE", "KS031AwnBlueDE"]
SHUTTER_MATS = ["KS031ShutterGreenDE", "KS031ShutterBrownDE", "KS031ShutterGreyDE"]


def _make_compact_textures():
    """Cycle 4: build tiny baseline-SOF0 PNG overrides for the huge shared procedural
    sign/leaf/shrub textures (STVO 53KB->~6.5KB, leaf 40KB->~16KB, planter shrub 35KB->~15KB)."""
    global _COMPACT_TEX_READY
    if _COMPACT_TEX_READY:
        return
    _COMPACT_TEX_READY = True
    os.makedirs(COMPACT_TEX_DIR, exist_ok=True)
    src_dir = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache"
    jobs = [
        ("mk_stvo_signs_atlas.png", "stvo_512x256.png", (384, 192)),
        ("mk_botanical_privet_leaf_mask.png", "leaf_256.png", (48, 48)),
        ("furnde_v2_planter_shrub_card.png", "shrub_256.png", (48, 48)),
    ]
    for src_name, dst_name, size in jobs:
        dst = os.path.join(COMPACT_TEX_DIR, dst_name)
        if os.path.exists(dst):
            try:
                im0 = _PIL_Image.open(dst)
                if max(im0.size) <= max(size):
                    continue
            except Exception:
                continue
        src = os.path.join(src_dir, src_name)
        if not os.path.exists(src):
            continue
        try:
            im = _PIL_Image.open(src).convert("RGBA")
            s2 = im.resize(size, _PIL_Image.Resampling.BILINEAR)
            if dst_name != "stvo_512x256.png":
                pal = s2.quantize(colors=24, method=_PIL_Image.Quantize.FASTOCTREE, dither=_PIL_Image.Dither.NONE)
                s2 = pal.convert("RGBA")
            else:
                pal = s2.convert("RGB").quantize(colors=32, method=_PIL_Image.Quantize.FASTOCTREE, dither=_PIL_Image.Dither.NONE)
                s2 = pal.convert("RGB")
            s2.save(dst, format="PNG", optimize=True)
        except Exception as e:
            print("  [compact tex warn]", src_name, e)


_COMPACT_TEX_READY = False
_SIGN_UV = {}
_PIT_DBG = {}
_SOLID_MATS_HINT = {"SignalGreenDE"}
_ROOFY_BLOCKS = {"center_north", "west_north", "autohaus", "west_ne", "center_south", "mid_center"}
_BIG_ROOMY_BLOCKS = {"center_north", "west_north", "autohaus", "west_ne", "center_south"}


def setup_sign_atlas(scene):
    """Cycle 4: route all per-block shop signs into ONE shared baseline-PNG atlas
    (2 cols x 4 rows of 256x48 cells = 512x192) on material 'ShopSign_ATLAS'."""
    scene._sign_defs = []
    scene._sign_map = {}
    mb = scene.mat_bank

    def _make(text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
        tup = (str(text), tuple(int(c) for c in bg_rgb[:3]), tuple(int(c) for c in fg_rgb[:3]))
        if tup in scene._sign_map:
            return scene._sign_map[tup]
        k = len(scene._sign_defs)
        if k >= 10:
            k = 9
            key = f"ShopSignAtlasRef_{scene.name}_{k}"
            for kk, vv in scene._sign_map.items():
                if scene._sign_defs.index(kk) == 9:
                    return vv
        else:
            scene._sign_defs.append(tup)
        key = f"ShopSignAtlasRef_{scene.name}_{len(scene._sign_defs) - 1}"
        col, row = (len(scene._sign_defs) - 1) % 2, (len(scene._sign_defs) - 1) // 2
        u0, u1 = col * 0.5, (col + 1) * 0.5
        v1 = 1.0 - row * 0.20
        v0 = v1 - 0.20
        _SIGN_UV[key] = (u0, v0, u1, v1)
        scene._sign_map[tup] = key
        return key

    mb.make_shop_sign_tex = _make
    return scene


def finalize_sign_atlas(scene):
    """Render the per-scene shared shop-sign atlas (baseline PNG, 512x192) and register it."""
    defs = getattr(scene, "_sign_defs", []) or []
    path = os.path.join(COMPACT_TEX_DIR, f"signs_{scene.name}.png")
    os.makedirs(COMPACT_TEX_DIR, exist_ok=True)
    W, H = 512, 240
    cw, ch = 256, 48
    im = _PIL_Image.new("RGB", (W, H), SHOP_BG)
    dr = _PIL_ImageDraw.Draw(im)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    for i, (text, bg, fg) in enumerate(defs[:10]):
        col, row = i % 2, i // 2
        x0, y0 = col * cw, row * ch
        dr.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=bg)
        dr.rectangle([x0 + 2, y0 + 2, x0 + cw - 3, y0 + ch - 3], outline=fg, width=2)
        fs = 28
        fnt = None
        while fs >= 9:
            try:
                fnt = _PIL_ImageFont.truetype(font_path, fs)
            except Exception:
                fnt = _PIL_ImageFont.load_default()
                break
            bb = dr.textbbox((0, 0), text, font=fnt)
            if (bb[2] - bb[0]) <= cw - 20 and (bb[3] - bb[1]) <= ch - 14:
                break
            fs -= 1
        bb = dr.textbbox((0, 0), text, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text((x0 + (cw - tw) * 0.5 - bb[0], y0 + (ch - th) * 0.5 - bb[1]), text, fill=fg, font=fnt)
    try:
        # Cycle 11: downscale atlas to 384x180 before save so embedded JPEG stays under ~17 KB
        im = im.resize((384, 180), _PIL_Image.Resampling.LANCZOS)
        im_q = im.quantize(colors=32, method=_PIL_Image.Quantize.FASTOCTREE, dither=_PIL_Image.Dither.NONE).convert("RGB")
        im_q.save(path, format="PNG", optimize=True)
        mb = scene.mat_bank
        if not hasattr(mb, "_make_sign_orig"):
            mb._make_sign_orig = mb.make_shop_sign_tex
        mb._proc_files["ShopSign_ATLAS"] = path
        mb.make_shop_sign_tex = mb._make_sign_orig
    except Exception as e:
        print("  [sign atlas warn]", e)


def _load_other_tree_pts():
    """Load tree coords from other sectors/sector entries once to enforce >=6.0m separation globally."""
    global _OTHER_SECTOR_TREES_LOADED
    if _OTHER_SECTOR_TREES_LOADED:
        return
    _OTHER_SECTOR_TREES_LOADED = True
    try:
        import kassel_sector_helpers as _ksh
        data = json.load(open(_ksh.LANDMARKS_JSON, "r", encoding="utf-8"))
        for b in data.get("buildings", []) or []:
            g = str(b.get("glb") or "")
            if "tree_" in os.path.basename(g).lower() and b.get("sectorId") != SECTOR_ID:
                GLOBAL_TREE_PTS.append((float(b.get("x", 0.0)), float(b.get("z", 0.0))))
    except Exception as e:
        print("  [tree merge warn]", e)


def finalize_scene_assets(scene):
    finalize_sign_atlas(scene)
    apply_compact_textures(scene)


def apply_compact_textures(scene):
    """Override mb procedural-texture hooks just before export so the GLB embeds compact PNGs."""
    _make_compact_textures()
    mb = scene.mat_bank
    stvo = os.path.join(COMPACT_TEX_DIR, "stvo_512x256.png")
    leaf = os.path.join(COMPACT_TEX_DIR, "leaf_256.png")
    shrub = os.path.join(COMPACT_TEX_DIR, "shrub_256.png")

    def _stvo(self):
        if os.path.exists(stvo):
            self._proc_files["StvoSignsAtlasDE"] = stvo
            return stvo
        return self._ensure_stvo_sign_atlas_orig()

    def _leaf(self):
        if os.path.exists(leaf):
            self._proc_files["BotanicalLeafMaskDE"] = leaf
            return leaf
        return self._ensure_leaf_mask_tex_orig()

    try:
        if not hasattr(mb, "_ensure_stvo_sign_atlas_orig"):
            mb._ensure_stvo_sign_atlas_orig = mb._ensure_stvo_sign_atlas
            mb._ensure_leaf_mask_tex_orig = mb._ensure_leaf_mask_tex
            mb._ensure_bordstein_granit_orig = mb._ensure_bordstein_granit_tex
        mb._ensure_stvo_sign_atlas = lambda: _stvo(mb)
        mb._ensure_leaf_mask_tex = lambda: _leaf(mb)

        # Cycle 8: compact BordsteinGranitDE PBR maps (256 -> 96 px, ~3x smaller)
        b_cache = os.path.join(SCENE_DIR, "build", "_compact_tex") if False else COMPACT_TEX_DIR
        def _bordstein(self):
            out = {}
            for key, suffix, is_rgb in (("BordsteinGranitDE", "diff", True),
                                        ("BordsteinGranitDE_nor", "nor", False),
                                        ("BordsteinGranitDE_rough", "rough", False)):
                src_p = os.path.join(self.cache_dir, f"mk_bordstein_granit_de_{suffix}.jpg")
                dst_p = os.path.join(b_cache, f"c8_bordstein_{suffix}.jpg")
                if os.path.exists(src_p) and not os.path.exists(dst_p):
                    try:
                        im_b = _PIL_Image.open(src_p).convert("RGB" if is_rgb else "L")
                        im_b = im_b.resize((96, 96), _PIL_Image.Resampling.BILINEAR)
                        im_b.save(dst_p, format="JPEG", quality=76, optimize=True)
                    except Exception:
                        pass
                if os.path.exists(dst_p):
                    self._proc_files[key] = dst_p
                    out[key] = dst_p
                else:
                    out[key] = src_p
            return out.get("BordsteinGranitDE", os.path.join(self.cache_dir, "mk_bordstein_granit_de_diff.jpg"))
        mb._ensure_bordstein_granit_tex = lambda: _bordstein(mb)
    except Exception as e:
        print("  [compact tex hook warn]", e)
    try:
        if os.path.exists(shrub) and furniture_de._TEX_MAT_DEFS.get("FurnDE_PlanterShrub"):
            info = list(furniture_de._TEX_MAT_DEFS["FurnDE_PlanterShrub"])
            info[0] = shrub
            furniture_de._TEX_MAT_DEFS["FurnDE_PlanterShrub"] = tuple(info)
    except Exception:
        pass
    # Cycle 5: compact furniture sign/timber textures to <=128 px to reclaim image bytes per block
    try:
        fd = furniture_de._TEX_MAT_DEFS
        if fd:
            for mat_name, info in list(fd.items()):
                if mat_name == "FurnDE_PlanterShrub":
                    continue  # already compacted to palettized shrub_256.png by Cycle 4
                if not info:
                    continue
                src = info[0]
                if not isinstance(src, str) or not os.path.exists(src):
                    continue
                try:
                    if mat_name == "FurnDE_PlanterShrub":
                        continue
                    if mat_name != "FurnDE_HSign" and (os.path.getsize(src) < 1000 or src.lower().endswith(".png") and os.path.getsize(src) < 12000):
                        continue
                except Exception:
                    continue
                mode = info[5] if len(info) >= 6 else "opaque"
                ext = ".png" if mode in ("mask", "blend") else ".jpg"
                dst = os.path.join(COMPACT_TEX_DIR, f"c8_{mat_name}{ext}")
                if not os.path.exists(dst):
                    try:
                        im = _PIL_Image.open(src)
                        im = im.convert("RGBA") if mode in ("mask", "blend") else im.convert("RGB")
                        w_, h_ = im.size
                        md = max(w_, h_)
                        cap_ = 80 if mat_name == "FurnDE_HSign" else (80 if mat_name == "FurnDE_NVV_SubSign" else 128)
                        if md > cap_:
                            sc_ = float(cap_) / float(md)
                            im = im.resize((max(16, int(round(w_ * sc_))), max(16, int(round(h_ * sc_)))),
                                           _PIL_Image.Resampling.BILINEAR)
                        if ext == ".jpg":
                            im.save(dst, format="JPEG", quality=68 if mat_name in ("FurnDE_HSign", "FurnDE_NVV_SubSign") else 78, optimize=True)
                        else:
                            im.save(dst, format="PNG", optimize=True)
                    except Exception as e_:
                        print("  [compact furn warn]", mat_name, e_)
                        continue
                if os.path.exists(dst):
                    info_l = list(info)
                    info_l[0] = dst
                    fd[mat_name] = tuple(info_l)
    except Exception:
        pass


def dop_rgb(x, z, r_px=2):
    """Sample mean RGB from sector DOP20 orthophoto at world (x,z)."""
    global _DOP_IMG
    try:
        if _DOP_IMG is None:
            _DOP_IMG = _np_preload.asarray(_PIL_Image.open(os.path.join(SDIR, "refs", "aerial_dop20.jpg")).convert("RGB"), dtype=_np_preload.float32)
        h, w, _ = _DOP_IMG.shape
        px = max(0, min(w - 1, int((x - 3500.0) / 950.0 * w)))
        pz = max(0, min(h - 1, int((z + 6400.0) / 550.0 * h)))
        patch = _DOP_IMG[max(0, pz - r_px):pz + r_px + 1, max(0, px - r_px):px + r_px + 1]
        return tuple(float(v) for v in patch.reshape(-1, 3).mean(axis=0))
    except Exception:
        return (128.0, 128.0, 128.0)


def adaptive_plinth(scene, fp, base=0.65, margin=0.36, cap=3.4):
    """Cycle 4: raise plinth_top above the uphill max ground across the footprint so
    sloped sites never bury ground-floor facades/windows; downhill side shows a taller base."""
    try:
        from mapkit.terrain_math import footprint_min_ground_y
        pts = [(float(p[0]), float(p[1])) for p in fp]
        cx, cz = poly_centroid(pts)
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        gmin = float(footprint_min_ground_y(scene.fsb, cx, cz, footprint_r=1.0))
        vals = []
        for px, pz in pts:
            vals.append(float(footprint_min_ground_y(scene.fsb, px, pz, footprint_r=0.8)))
        gmin = min([gmin] + vals)
        samples = list(pts) + [(cx, cz)]
        for i in range(len(pts)):
            a = pts[i]
            b = pts[(i + 1) % len(pts)]
            samples += [(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])),
                        (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]),
                        (0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1])]
        x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
        for i in range(1, 5):
            for j in range(1, 5):
                sx = x0 + (x1 - x0) * i / 5.0
                sz = z0 + (z1 - z0) * j / 5.0
                if point_in_poly(pts, sx, sz):
                    samples.append((sx, sz))
        gmax = max(float(scene.fsb.surface_y(max(px, 3501.2), pz, mode="max_ground")) for px, pz in samples)
        span = max(0.0, gmax - gmin)
        return round(max(float(base), min(float(cap), span + float(margin))), 3)
    except Exception:
        return float(base)


def _roof_eave_clear(fa, fp4, over=0.32, pad_w=0.14):
    """Verify a 4-vert OBB's walls (pad 0.14) and full eaves overhang (+0.32m corners/edges) stay off asphalt."""
    if len(fp4) != 4:
        return False
    if not env_poly_clear(fa, fp4, pad_w, 0.02):
        return False
    pts = ensure_ccw(fp4)
    arr = _np_preload.asarray(pts, dtype=float)
    area2 = 0.0
    for i in range(4):
        area2 += arr[i, 0] * arr[(i + 1) % 4, 1] - arr[(i + 1) % 4, 0] * arr[i, 1]
    if area2 > 0:
        arr = arr[::-1]
    edges = []
    for i in range(4):
        p0 = arr[i]
        p1 = arr[(i + 1) % 4]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz) or 1.0
        edges.append((dx / L, dz / L, -dz / L, dx / L))
    corners = []
    for i in range(4):
        fr_e = edges[i]
        fr_p = edges[(i - 1) % 4]
        px, pz = arr[i]
        corners.append((px + fr_e[2] * over + fr_p[2] * over, pz + fr_e[3] * over + fr_p[3] * over))
    for cx_, cz_ in corners:
        if fa.pad(cx_, cz_, 0.03):
            return False
    for i in range(4):
        a = arr[i]
        b = arr[(i + 1) % 4]
        ca = corners[i]
        cb = corners[(i + 1) % 4]
        for k in range(1, 6):
            t = k / 6.0
            if fa.pad(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.03):
                return False
            if fa.pad(ca[0] + (cb[0] - ca[0]) * t, ca[1] + (cb[1] - ca[1]) * t, 0.03):
                return False
            mx = 0.5 * (a[0] + (b[0] - a[0]) * t + ca[0] + (cb[0] - ca[0]) * t)
            mz = 0.5 * (a[1] + (b[1] - a[1]) * t + ca[1] + (cb[1] - ca[1]) * t)
            if fa.pad(mx, mz, 0.03):
                return False
    return True


def try_pitched_footprint(fa, poly, cur_fp):
    """Cycle 4: convert a non-4-vert (or flat 4-vert) footprint to a 4-vert OBB that
    safely clears the +0.32m eave overhang against live asphalt.
    Returns (new_fp, 'eave4'|'pitched_obb') or (None, None)."""
    try:
        if cur_fp is not None and len(cur_fp) == 4 and _roof_eave_clear(fa, cur_fp):
            return ensure_ccw(list(cur_fp)), "eave4"
        pts2 = ensure_ccw(clean_poly(clip_rect(poly, BBOX[0], BBOX[1], BBOX[2], BBOX[3]), eps=0.20, max_pts=18))
        if len(pts2) < 3:
            return None, None
        obb, meta = kbk.oriented_rect_from_poly(pts2)
        if obb is None:
            return None, None
        obb = clean_poly(obb, eps=0.15, max_pts=4)
        if len(obb) != 4:
            return None, None
        fill = poly_area(pts2) / max(1e-6, float(meta["area"]))
        asp = max(float(meta["length"]), float(meta["width"])) / max(1.0, min(float(meta["length"]), float(meta["width"])))
        if fill < 0.68 or asp > 3.2:
            return None, None
        sf = min(1.0, math.sqrt(fill) * 1.06)
        for ff in (sf, min(1.0, sf * 1.05), 1.0, sf * 0.94):
            cand = clean_poly(shrink_toward_centroid(obb, ff), eps=0.15, max_pts=4)
            if len(cand) == 4 and poly_area(cand) >= 30.0 and _roof_eave_clear(fa, cand) and collision_grid_clear(fa, cand, 0.12):
                return ensure_ccw(cand), "pitched_obb"
    except Exception:
        pass
    return None, None


def register_mats(scene):
    mb = scene.mat_bank
    # Cycle 3: cap PBR texture dimensions (baseline SOF0) to keep each consolidated GLB <= 2.20 MiB
    try:
        for nm_, sp_ in mb._tex_specs.items():
            if not isinstance(sp_, dict):
                continue
            low_ = str(nm_).lower()
            if low_ in ("plaster_cream_de", "plaster_warm_de", "plaster_grey_de"):
                d_ = 128
            elif low_ in ("roof_metal_de", "roof_slate_de"):
                d_ = 96
            elif low_ in ("granite_de", "concrete_block_de", "cobble_cool_de", "cobble_warm_de",
                          "clay_roof_tiles_02", "precast_stone_paving_de", "roof_slates_02",
                          "roof_clay_de", "roof_slate_de"):
                d_ = 96
            else:
                d_ = 128
            sp_["max_dim"] = min(int(sp_.get("max_dim", 512)), int(d_))
    except Exception:
        pass
    for name, rgb, rough, metal, spec in [
        ("KS031ChurchStone", (0.48, 0.44, 0.39), 0.85, 0.0, 0.20),
        ("KS031ChurchStoneDark", (0.38, 0.35, 0.31), 0.86, 0.0, 0.20),
        ("KS031ChurchDarkTrim", (0.16, 0.14, 0.13), 0.70, 0.0, 0.25),
        ("KS031SpireCopper", (0.22, 0.36, 0.30), 0.55, 0.45, 0.35),
        ("KS031GoldAccent", (0.72, 0.56, 0.18), 0.35, 0.75, 0.40),
        ("KS031ClockFaceDE", (0.86, 0.83, 0.74), 0.62, 0.0, 0.22),
        ("KS031DoorWoodDE", (0.24, 0.14, 0.08), 0.72, 0.0, 0.22),
        ("KS031PlayRedDE", (0.72, 0.16, 0.14), 0.58, 0.0, 0.25),
        ("KS031PlayBlueDE", (0.16, 0.34, 0.62), 0.58, 0.0, 0.25),
        ("KS031PlayYellowDE", (0.82, 0.64, 0.16), 0.58, 0.0, 0.25),
        ("KS031AwnRedDE", (0.62, 0.14, 0.13), 0.78, 0.0, 0.16),
        ("KS031AwnGreenDE", (0.13, 0.34, 0.21), 0.78, 0.0, 0.16),
        ("KS031AwnCreamDE", (0.82, 0.76, 0.62), 0.80, 0.0, 0.14),
        ("KS031AwnBlueDE", (0.14, 0.27, 0.48), 0.78, 0.0, 0.16),
        ("SandstoneBuffDE", (0.72, 0.63, 0.49), 0.82, 0.0, 0.25),
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("PlasterSlateBlueDE", (0.55, 0.62, 0.68), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RM_ZebraStripeDE", (0.88, 0.88, 0.86), 0.72, 0.0, 0.18),
        ("RM_BayWhiteDE", (0.88, 0.88, 0.86), 0.74, 0.0, 0.18),
        ("RM_BayYellowDE", (0.84, 0.68, 0.08), 0.74, 0.0, 0.18),
        ("RM_BayBlueDE", (0.14, 0.34, 0.68), 0.74, 0.0, 0.18),
        # solid wall / roof / facade accent palette (zero texture cost)
        ("WallTerracottaDE", (0.66, 0.36, 0.27), 0.84, 0.0, 0.20),
        ("WallBrickRedDE", (0.58, 0.25, 0.20), 0.86, 0.0, 0.18),
        ("WallSageDE", (0.62, 0.68, 0.58), 0.84, 0.0, 0.20),
        ("WallSlateBlueDE", (0.50, 0.58, 0.66), 0.84, 0.0, 0.20),
        ("WallSandDE", (0.74, 0.66, 0.52), 0.84, 0.0, 0.20),
        ("WallRoseDE", (0.74, 0.62, 0.56), 0.84, 0.0, 0.20),
        ("WallCreamDE", (0.82, 0.78, 0.68), 0.84, 0.0, 0.20),
        ("RoofClayDarkDE", (0.46, 0.24, 0.17), 0.82, 0.0, 0.18),
        ("RoofClayLightDE", (0.62, 0.34, 0.22), 0.82, 0.0, 0.18),
        ("RoofSlateDarkDE", (0.24, 0.27, 0.31), 0.76, 0.0, 0.22),
        ("RoofSlateBlueDE", (0.28, 0.33, 0.40), 0.76, 0.0, 0.22),
        ("BrickChimneyDE", (0.54, 0.24, 0.18), 0.88, 0.0, 0.16),
        # window shutters / blinds / reveals / interior variation (solid, no textures)
        ("KS031ShutterGreenDE", (0.17, 0.32, 0.22), 0.74, 0.0, 0.20),
        ("KS031ShutterBrownDE", (0.32, 0.22, 0.13), 0.76, 0.0, 0.20),
        ("KS031ShutterGreyDE", (0.34, 0.36, 0.39), 0.72, 0.0, 0.24),
        ("BlindCreamDE", (0.80, 0.77, 0.69), 0.72, 0.0, 0.22),
        ("BlindGreyDE", (0.60, 0.63, 0.67), 0.68, 0.02, 0.26),
        ("BlindWarmDE", (0.76, 0.67, 0.53), 0.74, 0.0, 0.22),
        # traffic signals, meters, forecourt steel/PV
        ("SignalBlackDE", (0.06, 0.065, 0.07), 0.42, 0.25, 0.34),
        ("SignalRedDE", (0.74, 0.05, 0.04), 0.35, 0.10, 0.50),
        ("SignalAmberDE", (0.84, 0.56, 0.04), 0.35, 0.10, 0.50),
        ("SignalGreenDE", (0.04, 0.62, 0.20), 0.35, 0.10, 0.50),
        ("MeterBlueDE", (0.09, 0.22, 0.44), 0.46, 0.28, 0.36),
        ("MeterScreenDE", (0.74, 0.82, 0.86), 0.30, 0.05, 0.52),
        ("SolarPVDE", (0.06, 0.10, 0.17), 0.26, 0.35, 0.52),
        ("DockYellowDE", (0.88, 0.68, 0.05), 0.66, 0.0, 0.24),
        ("DockRubberDE", (0.045, 0.045, 0.048), 0.86, 0.0, 0.14),
        ("CarPlateDE", (0.86, 0.86, 0.82), 0.42, 0.0, 0.34),
        ("KS031SlabDarkDE", (0.30, 0.31, 0.33), 0.92, 0.0, 0.12),
        ("KS031SlabTintDE", (0.47, 0.46, 0.44), 0.88, 0.0, 0.16),
        ("KS031SlabJointDE", (0.15, 0.16, 0.17), 0.94, 0.0, 0.10),
        ("KS031OilStainDE", (0.085, 0.085, 0.095), 0.58, 0.05, 0.28),
        ("WallSignBlueDE", (0.055, 0.19, 0.42), 0.42, 0.10, 0.34),
        ("WallSignRedDE", (0.52, 0.075, 0.065), 0.44, 0.05, 0.32),
        ("WallSignWhiteDE", (0.84, 0.85, 0.82), 0.42, 0.0, 0.34),
        # Cycle 7: materials for corner shop-fronts, door seals, status lamps, framed tree pits
        ("PlinthDarkDE", (0.18, 0.19, 0.21), 0.86, 0.0, 0.16),
        ("TintRoughPatchDE", (0.36, 0.35, 0.33), 0.94, 0.0, 0.10),
        ("LeafTintedYellowDE", (0.58, 0.44, 0.16), 0.86, 0.0, 0.14),
        ("SoilBedDE", (0.16, 0.11, 0.07), 0.92, 0.0, 0.10),
        ("FlowerRedDE", (0.74, 0.14, 0.14), 0.80, 0.0, 0.16),
        ("FlowerYellowDE", (0.86, 0.72, 0.14), 0.80, 0.0, 0.16),
        ("FlowerWhiteDE", (0.88, 0.86, 0.80), 0.80, 0.0, 0.16),
        ("ShrubDarkDE", (0.14, 0.28, 0.12), 0.86, 0.0, 0.14),
        ("ShrubMidDE", (0.22, 0.36, 0.16), 0.86, 0.0, 0.14),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Fast exact FSB asphalt lookup (single-cell grid, matches fsb.has_asphalt)
# ---------------------------------------------------------------------------

class FastAsphalt:
    """Faster exact GM_ASPHALT point lookup using a prebuilt cell->tri index."""

    def __init__(self, fsb, cell=8.0):
        self.cell = float(cell)
        tris = fsb.tris
        tm = fsb.tri_mats
        a = tris[tm == 0]
        self.a = a
        self.grid = {}
        if len(a) == 0:
            self.den = None
            return
        xs = a[:, :, 0]
        zs = a[:, :, 2]
        c = self.cell
        x0 = _np_preload.floor(xs.min(axis=1) / c).astype(int)
        x1 = _np_preload.floor(xs.max(axis=1) / c).astype(int)
        z0 = _np_preload.floor(zs.min(axis=1) / c).astype(int)
        z1 = _np_preload.floor(zs.max(axis=1) / c).astype(int)
        g = self.grid
        n = len(a)
        for ti in range(n):
            for ix in range(int(x0[ti]), int(x1[ti]) + 1):
                for iz in range(int(z0[ti]), int(z1[ti]) + 1):
                    g.setdefault((ix, iz), []).append(ti)
        self.x0 = a[:, 0, 0]
        self.z0 = a[:, 0, 2]
        self.x1 = a[:, 1, 0]
        self.z1 = a[:, 1, 2]
        self.x2 = a[:, 2, 0]
        self.z2 = a[:, 2, 2]
        self.den = (self.z1 - self.z2) * (self.x0 - self.x2) + (self.x2 - self.x1) * (self.z0 - self.z2)
        self.valid = _np_preload.abs(self.den) > 1e-10

    def has(self, wx, wz, eps=1e-4):
        c = self.cell
        cand = self.grid.get((int(math.floor(wx / c)), int(math.floor(wz / c))))
        if not cand:
            return False
        a = self.a
        tx = a[cand]
        dc = self.den[cand]
        vv = self.valid[cand]
        with _np_preload.errstate(divide="ignore", invalid="ignore"):
            w0 = ((tx[:, 1, 2] - tx[:, 2, 2]) * (wx - tx[:, 2, 0]) + (tx[:, 2, 0] - tx[:, 1, 0]) * (wz - tx[:, 2, 2])) / dc
            w1 = ((tx[:, 2, 2] - tx[:, 0, 2]) * (wx - tx[:, 2, 0]) + (tx[:, 0, 0] - tx[:, 2, 0]) * (wz - tx[:, 2, 2])) / dc
            w2 = 1.0 - w0 - w1
            return bool(_np_preload.any(vv & (w0 >= -eps) & (w1 >= -eps) & (w2 >= -eps)))

    def pad(self, wx, wz, pad):
        if self.has(wx, wz):
            return True
        if pad <= 1e-6:
            return False
        p = float(pad)
        d = p * 0.70710678
        return (self.has(wx + p, wz) or self.has(wx - p, wz) or self.has(wx, wz + p) or self.has(wx, wz - p)
                or self.has(wx + d, wz + d) or self.has(wx - d, wz + d)
                or self.has(wx + d, wz - d) or self.has(wx - d, wz - d))


# ---------------------------------------------------------------------------
# Polygon helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_area(pts):
    return abs(poly_signed_area(pts))


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def ensure_ccw(pts):
    if poly_signed_area(pts) > 0:
        return list(reversed(pts))
    return list(pts)


def clean_poly(pts, eps=0.30, max_pts=12):
    cl = []
    for p in pts:
        pt = (float(p[0]), float(p[1]))
        if not cl or math.hypot(pt[0] - cl[-1][0], pt[1] - cl[-1][1]) > eps:
            cl.append(pt)
    if len(cl) >= 2 and math.hypot(cl[0][0] - cl[-1][0], cl[0][1] - cl[-1][1]) <= eps:
        cl.pop()
    if len(cl) > max_pts:
        # keep vertices with largest deviation instead of blind uniform truncation for n<=max+6
        pts_l = list(cl)
        while len(pts_l) > max_pts:
            best_i, best_d = 1, 1e18
            m = len(pts_l)
            for i in range(m):
                a = pts_l[(i - 1) % m]
                b = pts_l[i]
                c = pts_l[(i + 1) % m]
                dx, dz = c[0] - a[0], c[1] - a[1]
                L = math.hypot(dx, dz) or 1.0
                d = abs((b[0] - a[0]) * dz - (b[1] - a[1]) * dx) / L
                if d < best_d:
                    best_d = d
                    best_i = i
            pts_l.pop(best_i)
        cl = pts_l
    return cl


def clip_rect(pts, x0, x1, z0, z1):
    def clip_edge(inp, inside_fn, inter):
        out = []
        if not inp:
            return out
        prev = inp[-1]
        for cur in inp:
            ci = inside_fn(cur)
            pi = inside_fn(prev)
            if ci:
                if not pi:
                    out.append(inter(prev, cur))
                out.append(cur)
            elif pi:
                out.append(inter(prev, cur))
            prev = cur
        return out

    def ix(xc):
        return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0]))

    def iz(zc):
        return lambda a, b: (a[0] + (b[0] - a[0]) * (zc - a[1]) / (b[1] - a[1]), zc)

    p = [(float(q[0]), float(q[1])) for q in pts]
    p = clip_edge(p, lambda q: q[0] >= x0, ix(x0))
    p = clip_edge(p, lambda q: q[0] <= x1, ix(x1))
    p = clip_edge(p, lambda q: q[1] >= z0, iz(z0))
    p = clip_edge(p, lambda q: q[1] <= z1, iz(z1))
    return p


def point_in_poly(pts, x, z):
    ins = False
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        if (z0 > z) != (z1 > z):
            xi = x0 + (z - z0) * (x1 - x0) / (z1 - z0)
            if x < xi:
                ins = not ins
    return ins


def shrink_toward_centroid(pts, f):
    cx, cz = poly_centroid(pts)
    return [(cx + (p[0] - cx) * f, cz + (p[1] - cz) * f) for p in pts]


def rect_poly(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


def env_poly_clear(fa, pts, pad=0.14, out=0.34):
    n = len(pts)
    if n < 3:
        return False
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx = b[0] - a[0]
        dz = b[1] - a[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        ns = max(2, int(math.ceil(L / 0.9)))
        for k in range(ns):
            t = k / float(ns)
            x = a[0] + dx * t
            z = a[1] + dz * t
            if fa.pad(x, z, pad):
                return False
            if out > 0.0:
                if fa.has(x + nx * out, z + nz * out) or fa.has(x - nx * out, z - nz * out):
                    return False
    cx, cz = poly_centroid(pts)
    if fa.pad(cx, cz, pad):
        return False
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]
    x0, x1, z0, z1 = min(xs), max(xs), min(zs), max(zs)
    for i in range(1, 4):
        for j in range(1, 4):
            x = x0 + (x1 - x0) * i / 4.0
            z = z0 + (z1 - z0) * j / 4.0
            if point_in_poly(pts, x, z) and fa.pad(x, z, pad):
                return False
    return True


def collision_grid_clear(fa, pts, pad=0.16):
    try:
        _, meta = kbk.oriented_rect_from_poly(pts)
    except Exception:
        return False
    cx, cz = float(meta["cx"]), float(meta["cz"])
    L, W = float(meta["length"]), float(meta["width"])
    rad = float(meta.get("yaw_rad", 0.0))
    ca, sa = math.cos(rad), math.sin(rad)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = cx + su * L * ca - sv * W * sa
            wz = cz + su * L * sa + sv * W * ca
            if fa.pad(wx, wz, pad):
                return False
    return True


def resolve_footprint(fa, poly, pitched=False, min_area=15.0, max_pts=16):
    """Polygon-first footprint resolver; returns (pts, method, collider_ok) or (None, 'fail', False)."""
    try:
        pts = ensure_ccw(clean_poly(clip_rect(poly, BBOX[0], BBOX[1], BBOX[2], BBOX[3]), eps=0.28, max_pts=max_pts))
    except Exception:
        return None, "err", False
    if len(pts) < 3 or poly_area(pts) < min_area:
        return None, "tiny", False
    out = 0.52 if pitched else 0.36
    a0 = poly_area(pts)
    if len(pts) <= 4:
        p4 = pts[:4]
        if env_poly_clear(fa, p4, 0.14, out):
            return p4, "rect4", True
    try:
        obb, meta = kbk.oriented_rect_from_poly(pts)
    except Exception:
        obb, meta = None, None
    if obb is not None:
        obb = clean_poly(obb, eps=0.15, max_pts=4)
        if len(obb) == 4:
            fill = a0 / max(1e-6, float(meta["area"]))
            asp = max(float(meta["length"]), float(meta["width"])) / max(1.0, min(float(meta["length"]), float(meta["width"])))
            if fill >= 0.86 and asp <= 5.0 and env_poly_clear(fa, obb, 0.14, out):
                return obb, "obb", collision_grid_clear(fa, obb)
    if len(pts) <= 26 and env_poly_clear(fa, pts, 0.14, out):
        return pts, "poly", collision_grid_clear(fa, pts)
    if obb is not None and len(obb) == 4:
        for f in (0.97, 0.95, 0.93, 0.91, 0.89, 0.87, 0.85, 0.83):
            t = clean_poly(shrink_toward_centroid(obb, f), eps=0.15, max_pts=4)
            if len(t) == 4 and poly_area(t) >= min_area and env_poly_clear(fa, t, 0.12, min(out, 0.34)):
                return t, "obb_s%.2f" % f, True
    for f in (0.97, 0.95, 0.93, 0.91, 0.89, 0.87, 0.85):
        t = shrink_toward_centroid(pts, f)
        if poly_area(t) >= min_area and env_poly_clear(fa, t, 0.12, min(out, 0.34)):
            return t, "poly_s%.2f" % f, collision_grid_clear(fa, t)
    for f in (0.83, 0.80):
        t = shrink_toward_centroid(pts, f)
        if poly_area(t) >= min_area and env_poly_clear(fa, t, 0.10, 0.20):
            return t, "poly_lo%.2f" % f, False
    return None, "fail", False


def rect_from_bounds(x0, x1, z0, z1):
    return [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]


# ---------------------------------------------------------------------------
# Facade quads / boxes / windows
# ---------------------------------------------------------------------------

def fpt(fr, u, y, d=0.0):
    return (fr["p0"][0] + fr["ux"] * u + fr["nx"] * d, float(y), fr["p0"][1] + fr["uz"] * u + fr["nz"] * d)


def _wdir_to_local(wx, wy, wz):
    return (float(wx), -float(wz), float(wy))


def emit_poly_w(scene, wpts, mat, want_world=None, uv_rect=None, smooth=False):
    """World-space polygon (3/4 verts) with outward normal control and optional metric/atlas UVs."""
    if mat in _SIGN_UV:
        uv_rect = _SIGN_UV[mat]
        mat = "ShopSign_ATLAS"
    lp = [scene.to_local(p[0], p[1], p[2]) for p in wpts]
    n = len(lp)
    if n < 3:
        return
    # Newell normal in local coords
    nx = ny = nz = 0.0
    for i in range(n):
        a = lp[i]
        b = lp[(i + 1) % n]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    if want_world is not None:
        wl = _wdir_to_local(want_world[0], want_world[1], want_world[2])
        if nx * wl[0] + ny * wl[1] + nz * wl[2] < 0.0:
            lp = list(reversed(lp))
            wpts = list(reversed(wpts))
    if uv_rect is not None:
        uu0, vv0, uu1, vv1 = uv_rect
        # Cycle 4b: orient text left-to-right as seen from OUTSIDE the face.
        # For an outward normal n=(nx,nz) in world XZ, the viewer's right vector is r=(nz,-nx).
        # Projecting u along r keeps shop/totem lettering readable (previously mirrored on west/north faces).
        if want_world is not None and (abs(want_world[0]) + abs(want_world[2])) > 1e-6:
            nwx, nwz = float(want_world[0]), float(want_world[2])
            nl = math.hypot(nwx, nwz)
            nwx /= nl
            nwz /= nl
            rx_, rz_ = nwz, -nwx
            us = [p[0] * rx_ + p[2] * rz_ for p in wpts]
            vs = [p[1] for p in wpts]
            u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
            du = max(1e-4, u1 - u0)
            dv = max(1e-4, v1 - v0)
            uvs = [(uu0 + (c[0] - u0) / du * (uu1 - uu0), vv0 + (c[1] - v0) / dv * (vv1 - vv0)) for c in zip(us, vs)]
        else:
            # project verts onto dominant plane for UV distribution
            if abs(nz) >= abs(nx) and abs(nz) >= abs(ny):
                coords = [(p[0], p[1]) for p in lp]
            elif abs(nx) >= abs(ny):
                coords = [(p[1], p[2]) for p in lp]
            else:
                coords = [(p[0], p[2]) for p in lp]
            us = [c[0] for c in coords]
            vs = [c[1] for c in coords]
            u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
            du = max(1e-4, u1 - u0)
            dv = max(1e-4, v1 - v0)
            uvs = [(uu0 + (c[0] - u0) / du * (uu1 - uu0), vv0 + (c[1] - v0) / dv * (vv1 - vv0)) for c in coords]
    else:
        uvm = float(scene.mesh.uv_meters)
        # metric planar UVs
        a = lp[0]
        uvs = [((p[0] - a[0]) / uvm, (p[2] - a[2]) / uvm) for p in lp]
    idxs = [scene.mesh.add_vert(*p) for p in lp]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_face_quad(scene, fr, u0, u1, y0, y1, d, mat, uv_rect=None, smooth=False):
    """Guaranteed outward-facing quad in facade frame fr."""
    w = [fpt(fr, u0, y0, d), fpt(fr, u1, y0, d), fpt(fr, u1, y1, d), fpt(fr, u0, y1, d)]
    want = (fr["nx"], 0.0, fr["nz"])
    if uv_rect is None:
        uvm = float(scene.mesh.uv_meters)
        du = (u1 - u0) / uvm
        dv = (y1 - y0) / uvm
        lp = [scene.to_local(*p) for p in w]
        idxs = [scene.mesh.add_vert(*p) for p in lp]
        # verify winding
        a, b, c = lp[0], lp[1], lp[2]
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        fn = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2])
        wl = _wdir_to_local(want[0], want[1], want[2])
        if fn[0] * wl[0] + fn[1] * wl[1] < 0.0:
            scene.mesh.add_face([idxs[0], idxs[3], idxs[2], idxs[1]], mat,
                                uvs=[(0.0, 0.0), (0.0, dv), (du, dv), (du, 0.0)], smooth=smooth)
        else:
            scene.mesh.add_face(idxs, mat, uvs=[(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)], smooth=smooth)
    else:
        emit_poly_w(scene, w, mat, want_world=want, uv_rect=uv_rect, smooth=smooth)


def emit_face_box(scene, fr, u0, u1, y0, y1, d0, d1, mat):
    """Oriented box attached to facade frame (d0..d1 outward from wall plane)."""
    if u1 < u0:
        u0, u1 = u1, u0
    if y1 < y0:
        y0, y1 = y1, y0
    if d1 < d0:
        d0, d1 = d1, d0
    want_n = (fr["nx"], 0.0, fr["nz"])
    want_t = (fr["ux"], 0.0, fr["uz"])
    # front (+d1)
    emit_poly_w(scene, [fpt(fr, u0, y0, d1), fpt(fr, u1, y0, d1), fpt(fr, u1, y1, d1), fpt(fr, u0, y1, d1)], mat, want_world=want_n)
    # back (-d0)
    emit_poly_w(scene, [fpt(fr, u0, y0, d0), fpt(fr, u1, y0, d0), fpt(fr, u1, y1, d0), fpt(fr, u0, y1, d0)], mat, want_world=(-want_n[0], 0.0, -want_n[2]))
    # +u side
    emit_poly_w(scene, [fpt(fr, u1, y0, d0), fpt(fr, u1, y0, d1), fpt(fr, u1, y1, d1), fpt(fr, u1, y1, d0)], mat, want_world=want_t)
    # -u side
    emit_poly_w(scene, [fpt(fr, u0, y0, d0), fpt(fr, u0, y0, d1), fpt(fr, u0, y1, d1), fpt(fr, u0, y1, d0)], mat, want_world=(-want_t[0], 0.0, -want_t[2]))
    # top
    emit_poly_w(scene, [fpt(fr, u0, y1, d0), fpt(fr, u1, y1, d0), fpt(fr, u1, y1, d1), fpt(fr, u0, y1, d1)], mat, want_world=(0.0, 1.0, 0.0))
    # bottom
    emit_poly_w(scene, [fpt(fr, u0, y0, d0), fpt(fr, u1, y0, d0), fpt(fr, u1, y0, d1), fpt(fr, u0, y0, d1)], mat, want_world=(0.0, -1.0, 0.0))


def emit_simple_window(scene, fr, uc, wy0, ww, wh, variant=0):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    atlases = ((0.05, 0.05, 0.45, 0.95), (0.52, 0.05, 0.95, 0.95),
               (0.05, 0.52, 0.45, 0.95), (0.52, 0.52, 0.95, 0.95))
    uvq = atlases[variant % 4]
    emit_face_quad(scene, fr, u0, u1, wy0, wy0 + wh, 0.035, "THA7WindowAtlasDE", uv_rect=uvq)


def emit_lean_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple", variant=0, shutters=None):
    """Cycle 3 lean framed window: glass quad + projecting sill + head (+ jambs/mullion on rich faces).

    style: 'lean' = glass + sill + head (12 verts)
           'simple' = lean + jambs + center mullion (24 verts)
           'casement' = frame ring + center mullion + transom + sill (32 verts)
           'raffstore' = casement + roller-shutter box + blind band (40 verts)
    """
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    atlases = ((0.05, 0.05, 0.45, 0.95), (0.52, 0.05, 0.95, 0.95),
               (0.05, 0.52, 0.45, 0.95), (0.52, 0.52, 0.95, 0.95))
    uvq = atlases[variant % 4]
    if variant % 11 == 5:
        bm = ("BlindCreamDE", "BlindGreyDE", "BlindWarmDE")[(variant // 11) % 3]
        emit_face_quad(scene, fr, u0, u1, y0 + wh * 0.64, y1, 0.022, bm)
        emit_face_quad(scene, fr, u0, u1, y0, y0 + wh * 0.64, 0.030, "THA7WindowAtlasDE", uv_rect=uvq)
    else:
        emit_face_quad(scene, fr, u0, u1, y0, y1, 0.030, "THA7WindowAtlasDE", uv_rect=uvq)
    if shutters:
        sw = min(0.40, ww * 0.34)
        emit_face_quad(scene, fr, u0 - sw, u0 - 0.02, y0, y1, 0.048, shutters)
        emit_face_quad(scene, fr, u1 + 0.02, u1 + sw, y0, y1, 0.048, shutters)
    if style == "lean2":
        emit_face_quad(scene, fr, u0, u1, y1, y1 + 0.075, 0.07, frame_mat)
        return
    if style == "lean":
        emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.11, y0, 0.12, frame_mat)
        emit_face_quad(scene, fr, u0, u1, y1, y1 + 0.07, 0.07, frame_mat)
        return
    if style == "simple":
        emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.11, y0, 0.12, frame_mat)
        emit_face_quad(scene, fr, u0, u1, y1, y1 + 0.065, 0.07, frame_mat)
        emit_face_quad(scene, fr, u0 - 0.065, u0, y0, y1, 0.072, frame_mat)
        emit_face_quad(scene, fr, u1, u1 + 0.065, y0, y1, 0.072, frame_mat)
        if ww >= 0.9:
            emit_face_quad(scene, fr, uc - 0.030, uc + 0.030, y0, y1, 0.058, frame_mat)
        return
    fw, fd = 0.075, 0.07
    emit_face_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + fw, fd, frame_mat)
    emit_face_quad(scene, fr, uc - 0.028, uc + 0.028, y0 + fw, y1 - fw, 0.058, frame_mat)
    yt = y0 + wh * 0.62
    emit_face_quad(scene, fr, u0 + fw, u1 - fw, yt - 0.025, yt + 0.025, 0.056, frame_mat)
    if style == "raffstore":
        emit_face_quad(scene, fr, u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.044, "RedSteelDE")
        emit_face_quad(scene, fr, u0 - 0.04, u1 + 0.04, y1 + 0.02, y1 + 0.15, fd + 0.02, "RedSteelDE")
    emit_face_quad(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.12, y0 - 0.085, 0.14, frame_mat)


def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="simple"):
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
    fw = 0.09
    fd = 0.075
    emit_face_quad(scene, fr, u0, u0 + fw, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u1 - fw, u1, y0, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y1 - fw, y1, fd, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + fw, fd, frame_mat)
    if style != "simple":
        um = uc
        emit_face_quad(scene, fr, um - 0.035, um + 0.035, y0 + fw, y1 - fw, 0.065, frame_mat)
        if style == "raffstore":
            emit_face_quad(scene, fr, u0 + fw, u1 - fw, y1 - wh * 0.24, y1 - fw, 0.05, "RedSteelDE")
        # projecting stone sill
        emit_face_box(scene, fr, u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.045, 0.0, 0.14, frame_mat)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat)


def orb_box(scene, wx, wy, wz, yaw, hx, hz, dy, mat, y0=None, y1=None):
    """Oriented box centered (wx,wz), local x axis rotated by yaw (rad) in world XZ."""
    ca, sa = math.cos(yaw), math.sin(yaw)
    if y0 is None:
        y0 = wy - dy * 0.5
        y1 = wy + dy * 0.5
    c = []
    for lx, lz in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
        c.append((wx + lx * ca - lz * sa, wz + lx * sa + lz * ca))
    bx, bz = (ca, sa)
    nx, nz = (-sa, ca)
    p = [(c[i][0], y0, c[i][1]) for i in range(4)]
    q = [(c[i][0], y1, c[i][1]) for i in range(4)]
    emit_poly_w(scene, [p[0], p[1], p[2], p[3]], mat, want_world=(0.0, -1.0, 0.0))
    emit_poly_w(scene, [q[0], q[1], q[2], q[3]], mat, want_world=(0.0, 1.0, 0.0))
    emit_poly_w(scene, [p[1], p[2], q[2], q[1]], mat, want_world=(bx, 0.0, bz))
    emit_poly_w(scene, [p[3], p[0], q[0], q[3]], mat, want_world=(-bx, 0.0, -bz))
    emit_poly_w(scene, [p[2], p[3], q[3], q[2]], mat, want_world=(nx, 0.0, nz))
    emit_poly_w(scene, [p[0], p[1], q[1], q[0]], mat, want_world=(-nx, 0.0, -nz))


def add_oriented_bar(scene, wx, wy, wz, yaw, dx, dz, dy, mat):
    orb_box(scene, wx, wy, wz, yaw, dx * 0.5, dz * 0.5, dy, mat)


def pts_free(scene, fa, pts_xz, pad_asph=0.28, pad_box=0.20, ignore_id=None):
    for x, z in pts_xz:
        if fa.pad(x, z, pad_asph):
            return False
        for cb in getattr(scene, "collision_boxes", []) or []:
            if ignore_id is not None and cb.get("id") == ignore_id:
                continue
            aabb = cb.get("aabb")
            if not aabb or len(aabb) < 4:
                continue
            if (aabb[0] - pad_box) <= x <= (aabb[1] + pad_box) and (aabb[2] - pad_box) <= z <= (aabb[3] + pad_box):
                return False
    return True


def face_envelope_free(scene, fa, fr, u0, u1, y_lo, y_hi, d_protrude, pad_asph=0.28, pad_box=0.18, ignore_id=None):
    """Check a protruding facade element (awning/balcony/canopy) stays off asphalt & other boxes."""
    pts = []
    uc = 0.5 * (u0 + u1)
    us = [u0, 0.5 * (u0 + uc), uc, 0.5 * (uc + u1), u1]
    for u in us:
        for d in (0.15, 0.55, d_protrude):
            w = fpt(fr, u, y_lo, d)
            pts.append((w[0], w[2]))
    for u in (u0, uc, u1):
        for d in (0.15, d_protrude):
            w = fpt(fr, u, y_hi, d)
            pts.append((w[0], w[2]))
    return pts_free(scene, fa, pts, pad_asph, pad_box, ignore_id)


def add_fast_shopfront(scene, bh, fr, floors, floor_h, sign_text, bg=None, fg=None,
                       frame_mat="DarkMetalFrameDE", awning_mat=None, margin=None, glass_mullions=True):
    """Cheap detailed storefront glazing + 3D fascia sign + optional fabric awning."""
    L = fr["L"]
    if L < 3.4:
        return False
    m = margin if margin is not None else max(0.42, min(0.85, L * 0.065))
    su0, su1 = m, L - m
    w = su1 - su0
    if w < 2.1:
        return False
    y_base = bh.plinth_top_y
    gh = floor_h
    g_y0 = y_base + 0.20
    g_h = min(2.32, gh - 0.86)
    if g_h < 1.4:
        g_h = max(1.2, gh - 0.75)
    g_y1 = g_y0 + g_h
    fy0 = g_y1 + 0.07
    fy1 = min(y_base + gh - 0.05, fy0 + 0.54)
    if fy1 - fy0 < 0.26:
        fy0 = max(g_y1 - 0.1, y_base + gh - 0.52)
        fy1 = y_base + gh - 0.04
    # kickplate
    emit_face_quad(scene, fr, su0, su1, y_base + 0.015, g_y0, 0.055, "plinth_dark_de")
    # glass
    emit_face_quad(scene, fr, su0 + 0.03, su1 - 0.03, g_y0, g_y1, 0.05, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.46, 0.96))
    if glass_mullions:
        n_v = max(2, int(round(w / 2.1)))
        for k in range(1, n_v):
            um = su0 + w * k / n_v
            emit_face_quad(scene, fr, um - 0.045, um + 0.045, g_y0, g_y1, 0.075, frame_mat)
        # transom
        emit_face_quad(scene, fr, su0, su1, g_y1 - 0.14, g_y1, 0.075, frame_mat)
        emit_face_quad(scene, fr, su0, su0 + 0.07, g_y0, g_y1, 0.075, frame_mat)
        emit_face_quad(scene, fr, su1 - 0.07, su1, g_y0, g_y1, 0.075, frame_mat)
    # fascia backing box + sign
    emit_face_box(scene, fr, su0 - 0.05, su1 + 0.05, fy0 - 0.04, fy1 + 0.04, -0.02, 0.065, frame_mat)
    if sign_text:
        b = bg if bg is not None else SHOP_BG
        f = fg if fg is not None else SHOP_FG
        try:
            key = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=b, fg_rgb=f)
            emit_face_quad(scene, fr, su0, su1, fy0, fy1, 0.075, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        except Exception:
            pass
    if awning_mat:
        aw_y = fy0 - 0.02
        au0, au1 = su0 + 0.06, su1 - 0.06
        ign = bh.collision.get("id") if getattr(bh, "collision", None) else None

        def _aw_clear(a0, a1, depth):
            pts = []
            for u in (a0, 0.5 * (a0 + a1), a1):
                for dd, dy_ in ((0.5 * depth, aw_y - 0.18), (depth, aw_y - 0.40), (depth, aw_y - 0.62)):
                    w1 = fpt(fr, u, dy_, dd)
                    pts.append((w1[0], w1[2]))
            return pts_free(scene, scene._fa, pts, 0.10, 0.12, ign)

        # Cycle 5: adaptive-depth awning so narrower street setbacks still receive fabric
        # awnings while every vertex remains strictly clear of live asphalt (road_hits=0).
        placed_aw = False
        w_full = max(0.0, au1 - au0)
        for (depth, drop) in ((1.0, 0.34), (0.82, 0.28), (0.64, 0.22), (0.48, 0.16)):
            spans = [(au0, au1)]
            if w_full > 3.0:
                mid_ = 0.5 * (au0 + au1)
                spans = [(au0, au1), (au0, mid_ - 0.08), (mid_ + 0.08, au1)]
            for (a0, a1) in spans:
                if (a1 - a0) < 1.15 or not _aw_clear(a0, a1, depth):
                    continue
                want_up = (fr["nx"] * 0.3, 1.0, fr["nz"] * 0.3)
                p_tl = fpt(fr, a0, aw_y, 0.10)
                p_tr = fpt(fr, a1, aw_y, 0.10)
                p_br = fpt(fr, a1, aw_y - drop, depth)
                p_bl = fpt(fr, a0, aw_y - drop, depth)
                emit_poly_w(scene, [p_tl, p_tr, p_br, p_bl], awning_mat, want_world=want_up)
                p_br2 = fpt(fr, a1, aw_y - drop - 0.06, depth)
                p_bl2 = fpt(fr, a0, aw_y - drop - 0.06, depth)
                emit_poly_w(scene, [p_bl, p_br, p_br2, p_bl2], awning_mat, want_world=(fr["nx"], 0.0, fr["nz"]))
                emit_poly_w(scene, [p_bl2, p_br2, p_br, p_bl], awning_mat, want_world=(fr["nx"], 0.0, fr["nz"]))
                emit_poly_w(scene, [fpt(fr, a0, aw_y, 0.10), fpt(fr, a0, aw_y - drop, depth), p_bl2], awning_mat,
                            want_world=(-fr["ux"], 0.0, -fr["uz"]))
                emit_poly_w(scene, [fpt(fr, a1, aw_y, 0.10), fpt(fr, a1, aw_y - drop, depth), p_br2], awning_mat,
                            want_world=(fr["ux"], 0.0, fr["uz"]))
                placed_aw = True
                if (a1 - a0) >= w_full - 0.01:
                    break
                # halves can also emit on the same depth if clear
            if placed_aw:
                break
    return True


def pick_street_edge(bh, street_pts, prefer_long=False):
    n = bh.n_edges
    best_i, best_s = 0, 1e18
    for i in range(n):
        fr = bh.faces[str(i)]
        uc = fr["L"] * 0.5
        cx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 3.0
        cz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 3.0
        d = 1e9
        for sx, sz in street_pts:
            dd = (cx - sx) ** 2 + (cz - sz) ** 2
            if dd < d:
                d = dd
        sc = d ** 0.5
        if prefer_long:
            sc -= 0.35 * fr["L"]
        if sc < best_s:
            best_s = sc
            best_i = i
    return best_i


def add_balcony_stack(scene, bh, fr, uc, floors, floor_h, n_fl=2, rail_mat="GalvSteelDE"):
    """Cycle 5 lean balcony stack: concrete slab + 3 single-quad railing panels per floor
    (36 verts/floor vs 96). Tries shallower projection when the 1.04 m envelope nears asphalt."""
    yaw_f = math.atan2(fr["uz"], fr["ux"])
    ign = bh.collision.get("id") if getattr(bh, "collision", None) else None
    depth_ok = None
    for depth in (1.04, 0.86, 0.70):
        ok_all = True
        for k in range(n_fl):
            fl = k + 1
            if fl >= floors:
                break
            wy = bh.plinth_top_y + fl * floor_h
            if wy + 1.1 > bh.eave_y:
                break
            if not face_envelope_free(scene, scene._fa, fr, uc - 1.0, uc + 1.0,
                                      wy - 0.1, wy + 1.1, depth + 0.08, 0.12, 0.16, ign):
                ok_all = False
                break
        if ok_all:
            depth_ok = depth
            break
    if depth_ok is None:
        return False
    dep = float(depth_ok)
    nx, nz = fr["nx"], fr["nz"]
    ux, uz = fr["ux"], fr["uz"]
    for k in range(n_fl):
        fl = k + 1
        if fl >= floors:
            break
        wy = bh.plinth_top_y + fl * floor_h
        if wy + 1.1 > bh.eave_y:
            break
        cx = fr["p0"][0] + ux * uc + nx * (dep * 0.52)
        cz = fr["p0"][1] + uz * uc + nz * (dep * 0.52)
        add_oriented_bar(scene, cx, wy - 0.07, cz, yaw_f, 2.0, dep + 0.04, 0.14, "concrete_conc")
        # front railing panel (single outward-facing quad)
        fx = fr["p0"][0] + ux * uc + nx * (dep + 0.03)
        fz = fr["p0"][1] + uz * uc + nz * (dep + 0.03)
        p_bl = (fx - ux * 1.0, wy + 0.02, fz - uz * 1.0)
        p_br = (fx + ux * 1.0, wy + 0.02, fz + uz * 1.0)
        p_tr = (fx + ux * 1.0, wy + 0.98, fz + uz * 1.0)
        p_tl = (fx - ux * 1.0, wy + 0.98, fz - uz * 1.0)
        emit_poly_w(scene, [p_bl, p_br, p_tr, p_tl], rail_mat, want_world=(nx, 0.0, nz))
        # side railing panels
        for sgn in (-1.0, 1.0):
            bx_ = fr["p0"][0] + ux * (uc + sgn * 0.985) + nx * 0.06
            bz_ = fr["p0"][1] + uz * (uc + sgn * 0.985) + nz * 0.06
            ex_ = fr["p0"][0] + ux * (uc + sgn * 0.985) + nx * (dep - 0.01)
            ez_ = fr["p0"][1] + uz * (uc + sgn * 0.985) + nz * (dep - 0.01)
            q_side = [(bx_, wy + 0.02, bz_), (ex_, wy + 0.02, ez_),
                      (ex_, wy + 0.98, ez_), (bx_, wy + 0.98, bz_)]
            emit_poly_w(scene, q_side, rail_mat, want_world=(ux * sgn, 0.0, uz * sgn))
    return True


# ---------------------------------------------------------------------------
# Building creation & facade decoration
# ---------------------------------------------------------------------------

def make_bld(scene, fp, floors, floor_h, roof, roof_mat, wall_mat, name, plinth_h=0.65, collider=True):
    fp = ensure_ccw(fp)
    # Cycle 4: terrain-adaptive plinth base prevents sloped ground burying ground floors
    plinth_h = adaptive_plinth(scene, fp, base=float(plinth_h), margin=0.36, cap=3.4)
    return scene.add_building(
        footprint_xz=fp,
        floors=max(1, int(floors)),
        floor_h=round(max(2.4, float(floor_h)), 3),
        roof=roof,
        roof_mat=roof_mat,
        wall_mat=wall_mat,
        plinth_h=float(plinth_h),
        mask=False,
        collider=bool(collider),
        name=name,
    )


def decorate_windows(scene, bh, idx, detail=2, street_pts=None, skip_faces=(), shop_edge=None, main_edge=None):
    """Cycle 3 multi-facade lean framed windows on ALL faces (glass + sill + head + mullion + shutters)."""
    n = bh.n_edges
    floor_h = bh.floor_h
    floors = bh.floors
    if main_edge is None:
        main_edge = pick_street_edge(bh, street_pts) if street_pts else 0
    lens = [(i, bh.faces[str(i)]["L"]) for i in range(n)]
    lens.sort(key=lambda t: -t[1])
    rich = {main_edge}
    # Cycle 6: upgrade one secondary corner/street-facing face to framed windows (simple style)
    if street_pts and getattr(scene, "_win_enh", False):
        _mod = int(getattr(scene, "_win_enh_mod", 1))
        if _mod <= 1 or (idx % _mod) == 0:
            for ei in range(n):
                if len(rich) >= 2:
                    break
                if ei in rich:
                    continue
                fr_ = bh.faces[str(ei)]
                if fr_["L"] < 4.8:
                    continue
                mx = fr_["p0"][0] + fr_["ux"] * fr_["L"] * 0.5 + fr_["nx"] * 2.0
                mz = fr_["p0"][1] + fr_["uz"] * fr_["L"] * 0.5 + fr_["nz"] * 2.0
                if any((mx - sx) ** 2 + (mz - sz) ** 2 <= 144.0 for sx, sz in street_pts):
                    rich.add(ei)
    frame_mat = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"][idx % 3]
    shutter_mat = SHUTTER_MATS[idx % 3] if idx % 3 != 1 else None
    for ei in range(n):
        if ei in skip_faces:
            continue
        fr = bh.faces[str(ei)]
        L = fr["L"]
        if L < 3.6:
            continue
        is_rich = (ei in rich)
        is_sec = is_rich and (ei != main_edge)
        start_fl = 1 if (shop_edge is not None and ei == shop_edge) else 0
        if floors <= start_fl:
            continue
        u_off = 0.80
        usable = max(0.8, L - 2.0 * u_off)
        bay_w = 5.2 if is_rich else 5.2
        max_nb = 2 if not is_sec else 1
        nb = max(1, min(max_nb, int(round(usable / bay_w))))
        ww = min(1.28 if is_rich else 1.16, bay_w * 0.48)
        wh = min(1.44, floor_h - 1.04)
        if wh < 0.65:
            continue
        for fl in range(start_fl, floors):
            fl_y0 = bh.plinth_top_y + fl * floor_h
            wy0 = fl_y0 + 0.86
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.36, bh.eave_y - 0.22 - wh)
            for b in range(nb):
                uc = u_off + usable * (b + 0.5) / nb
                var = (ei * 7 + fl * 5 + b * 3 + idx) % 12
                if is_rich:
                    if ei == main_edge:
                        wstyle = "casement" if (idx + b + fl) % 4 == 0 else "simple"
                    else:
                        # Cycle 6 secondary corner/street face: glass + framed sill/head (lean)
                        wstyle = "lean"
                else:
                    # Cycle 4: ultra-lean non-street windows (glass + projecting head lintel = 8 verts vs 12)
                    wstyle = "lean2"
                sh = None
                emit_lean_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=wstyle, variant=var, shutters=sh)


def add_chimney(scene, bh, idx):
    """Attach a solid-brick chimney through the roof ridge/plane (overlaps roof geometry for support)."""
    if bh.n_edges != 4:
        return
    try:
        c0 = bh.footprint[0]
        c1 = bh.footprint[1]
        c2 = bh.footprint[2]
        c3 = bh.footprint[3]
    except Exception:
        return
    if bh.roof == "flat":
        return
    fr0 = bh.faces["0"]
    L0 = fr0["L"]
    fr1 = bh.faces["1"]
    L1 = fr1["L"]
    ridge_along_0 = (L0 >= L1)
    rng = random.Random(idx * 71 + 5)
    frac = 0.28 + 0.44 * rng.random()
    if ridge_along_0:
        m1 = (0.5 * (c1[0] + c2[0]), 0.5 * (c1[1] + c2[1]))
        m3 = (0.5 * (c3[0] + c0[0]), 0.5 * (c3[1] + c0[1]))
        rx = m3[0] + (m1[0] - m3[0]) * frac
        rz = m3[1] + (m1[1] - m3[1]) * frac
        hw, hd = 0.32, 0.50
    else:
        m0 = (0.5 * (c0[0] + c1[0]), 0.5 * (c0[1] + c1[1]))
        m2 = (0.5 * (c2[0] + c3[0]), 0.5 * (c2[1] + c3[1]))
        rx = m0[0] + (m2[0] - m0[0]) * frac
        rz = m0[1] + (m2[1] - m0[1]) * frac
        hw, hd = 0.50, 0.32
    rh = max(1.6, bh.roof_h)
    y0 = bh.eave_y + rh * 0.22
    y1 = bh.eave_y + rh + 0.72
    yaw = math.atan2(fr0["uz"], fr0["ux"])
    orb_box(scene, rx, 0.5 * (y0 + y1), rz, yaw + math.pi * 0.5, hw, hd, y1 - y0, "BrickChimneyDE")
    orb_box(scene, rx, y1 + 0.07, rz, yaw + math.pi * 0.5, hw + 0.09, hd + 0.09, 0.14, "plinth_dark_de")


def add_roof_dormer(scene, bh, fr, uc, half_span, idx):
    """Gabled dormer on a pitched roof slope: body box + mini pitched roof + framed glazed front."""
    roof_h = float(bh.roof_h)
    eave_y = float(bh.eave_y)
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    yaw = math.atan2(uz, ux)
    hs = max(2.4, float(half_span))
    in_front = min(0.72, max(0.28, hs * 0.15))
    dd = min(1.55, max(0.85, hs * 0.40))
    dw = 1.42
    dh = 1.12
    # Roof plane height at dormer front
    y_roof_f = eave_y - 0.08 + roof_h * min(0.92, max(0.06, (in_front + 0.32) / (hs + 0.32)))
    y_c = y_roof_f + dh * 0.44
    p0x, p0z = fr["p0"]
    in_c = in_front + dd * 0.5
    wx = p0x + ux * uc - nx * in_c
    wz = p0z + uz * uc - nz * in_c
    orb_box(scene, wx, y_c, wz, yaw, dw * 0.5, dd * 0.5, dh, bh.wall_mat)
    # mini pitched dormer roof: ridge along inward axis (from front to back)
    y_eave_d = y_c + dh * 0.5
    y_ridge_d = y_eave_d + 0.34
    d_fr = -in_front - 0.06
    d_bk = -in_front - dd + 0.06
    p_fl = fpt(fr, uc - dw * 0.5 - 0.10, y_eave_d, d_fr)
    p_bl = fpt(fr, uc - dw * 0.5 - 0.10, y_eave_d, d_bk)
    p_fr = fpt(fr, uc + dw * 0.5 + 0.10, y_eave_d, d_fr)
    p_br = fpt(fr, uc + dw * 0.5 + 0.10, y_eave_d, d_bk)
    r_f = fpt(fr, uc, y_ridge_d, d_fr)
    r_b = fpt(fr, uc, y_ridge_d, d_bk)
    # left slope (+ up)
    emit_poly_w(scene, [p_fl, p_bl, r_b, r_f], bh.roof_mat, want_world=(-nx * 0.4 - ux, 1.0, -nz * 0.4 - uz))
    emit_poly_w(scene, [p_fr, p_br, r_b, r_f], bh.roof_mat, want_world=(-nx * 0.4 + ux, 1.0, -nz * 0.4 + uz))
    # front gable triangle (wall) above window
    yg1 = y_c + 0.36
    emit_poly_w(scene, [fpt(fr, uc - dw * 0.5, yg1, d_fr + 0.02), fpt(fr, uc + dw * 0.5, yg1, d_fr + 0.02), r_f],
                bh.wall_mat, want_world=(nx, 0.0, nz))
    # framed glazed front
    fr_d = {"p0": fpt(fr, uc - dw * 0.5, y_c, d_fr + 0.035)[0::2], "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": dw}
    yg0 = y_c - 0.40
    emit_face_quad(scene, fr_d, 0.18, dw - 0.18, yg0 - 0.07, yg1 + 0.03, 0.02, "WhiteFrameDE")
    emit_face_quad(scene, fr_d, 0.25, dw - 0.25, yg0, yg1 - 0.02, 0.035, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))


def add_dormer_or_skylight(scene, bh, idx):
    """Roof dormers + skylights on gable/hip roofs (flush glass quads with variants on slopes)."""
    if bh.n_edges != 4 or bh.roof not in ("gable", "hip"):
        return
    fr0 = bh.faces["0"]
    fr1 = bh.faces["1"]
    L0, L1 = fr0["L"], fr1["L"]
    rh = bh.roof_h
    y_e = bh.eave_y - 0.08
    y_r = bh.eave_y + rh
    over = 0.32
    cs = [bh.footprint[i] for i in range(4)]
    if bh.roof == "gable":
        if L0 >= L1:
            long_e = ("0", "2")
            half_span = L1 * 0.5
            for ei in long_e:
                fr = bh.faces[ei]
                rp0 = (0.5 * (cs[3][0] + cs[0][0]), 0.5 * (cs[3][1] + cs[0][1]))
                rp1 = (0.5 * (cs[1][0] + cs[2][0]), 0.5 * (cs[1][1] + cs[2][1]))
                slope = 1 if ei == "0" else -1
                if (idx % 2 == 0 or (idx % 3 == 0 and fr["L"] >= 9.0)) and fr["L"] >= 6.5:
                    uc_d = fr["L"] * (0.32 + 0.36 * ((idx // 2) % 2))
                    add_roof_dormer(scene, bh, fr, uc_d, half_span, idx)
                for k in range(2):
                    uc = fr["L"] * (0.26 + 0.40 * k + 0.05 * ((idx + k) % 3))
                    e_w = (fr["p0"][0] + fr["ux"] * uc + fr["nx"] * over, fr["p0"][1] + fr["uz"] * uc + fr["nz"] * over)
                    if slope > 0:
                        r_w = (rp0[0] + (rp1[0] - rp0[0]) * (uc / max(1.0, L0)), rp0[1] + (rp1[1] - rp0[1]) * (uc / max(1.0, L0)))
                    else:
                        r_w = (rp1[0] + (rp0[0] - rp1[0]) * (uc / max(1.0, L0)), rp1[1] + (rp0[1] - rp1[1]) * (uc / max(1.0, L0)))
                    t0, t1 = 0.30, 0.64
                    p0 = (e_w[0] + (r_w[0] - e_w[0]) * t0, y_e + (y_r - y_e) * t0 + 0.06, e_w[1] + (r_w[1] - e_w[1]) * t0)
                    p1 = (e_w[0] + (r_w[0] - e_w[0]) * t1, y_e + (y_r - y_e) * t1 + 0.06, e_w[1] + (r_w[1] - e_w[1]) * t1)
                    ux, uz = fr["ux"], fr["uz"]
                    hw = 0.52
                    s0 = (p0[0] - ux * hw, p0[1], p0[2] - uz * hw)
                    s1 = (p0[0] + ux * hw, p0[1], p0[2] + uz * hw)
                    s2 = (p1[0] + ux * hw, p1[1], p1[2] + uz * hw)
                    s3 = (p1[0] - ux * hw, p1[1], p1[2] - uz * hw)
                    emit_poly_w(scene, [s0, s1, s2, s3], "THA7WindowAtlasDE",
                                want_world=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6), uv_rect=(0.06, 0.06, 0.44, 0.94))
        else:
            long_e = ("1", "3")
            half_span = L0 * 0.5
            for ei in long_e:
                fr = bh.faces[ei]
                if idx % 2 == 0 and fr["L"] >= 6.5:
                    uc_d = fr["L"] * (0.32 + 0.36 * ((idx // 2) % 2))
                    add_roof_dormer(scene, bh, fr, uc_d, half_span, idx)
                for k in range(2):
                    uc = fr["L"] * (0.28 + 0.38 * k + 0.05 * ((idx + k) % 3))
                    w = (fr["p0"][0] + fr["ux"] * uc + fr["nx"] * 4.0, fr["p0"][1] + fr["uz"] * uc + fr["nz"] * 4.0)
                    c1 = (w[0] - fr["nx"] * 2.6, bh.eave_y + rh * 0.42, w[1] - fr["nz"] * 2.6)
                    c2 = (w[0] - fr["nx"] * 1.0, bh.eave_y + rh * 0.82, w[1] - fr["nz"] * 1.0)
                    hw = 0.52
                    s0 = (c1[0] - fr["ux"] * hw, c1[1], c1[2] - fr["uz"] * hw)
                    s1 = (c1[0] + fr["ux"] * hw, c1[1], c1[2] + fr["uz"] * hw)
                    s2 = (c2[0] + fr["ux"] * hw, c2[1], c2[2] + fr["uz"] * hw)
                    s3 = (c2[0] - fr["ux"] * hw, c2[1], c2[2] - fr["uz"] * hw)
                    emit_poly_w(scene, [s0, s1, s2, s3], "THA7WindowAtlasDE",
                                want_world=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6), uv_rect=(0.06, 0.06, 0.44, 0.94))
    else:
        # hip roof: flush slope skylights on the two long sides
        for ei in ("0", "2", "1", "3"):
            fr = bh.faces[ei]
            L = fr["L"]
            if L < 5.0:
                continue
            uc = L * 0.5
            e_w = (fr["p0"][0] + fr["ux"] * uc + fr["nx"] * over, fr["p0"][1] + fr["uz"] * uc + fr["nz"] * over)
            t0, t1 = 0.24, 0.46
            p0 = (e_w[0] - fr["nx"] * (3.2 * (1.0 - t0) * 0.5), y_e + (y_r - y_e) * t0 + 0.06, e_w[1] - fr["nz"] * (3.2 * (1.0 - t0) * 0.5))
            p1 = (e_w[0] - fr["nx"] * (3.2 * (1.0 - t1) * 0.5), y_e + (y_r - y_e) * t1 + 0.06, e_w[1] - fr["nz"] * (3.2 * (1.0 - t1) * 0.5))
            ux, uz = fr["ux"], fr["uz"]
            hw = 0.46
            s0 = (p0[0] - ux * hw, p0[1], p0[2] - uz * hw)
            s1 = (p0[0] + ux * hw, p0[1], p0[2] + uz * hw)
            s2 = (p1[0] + ux * hw, p1[1], p1[2] + uz * hw)
            s3 = (p1[0] - ux * hw, p1[1], p1[2] - uz * hw)
            emit_poly_w(scene, [s0, s1, s2, s3], "THA7WindowAtlasDE",
                        want_world=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6), uv_rect=(0.06, 0.06, 0.44, 0.94))
            # Cycle 6: second skylight on long hip slopes (single lean quad)
            if L >= 9.0:
                uc2 = L * 0.76
                e_w2 = (fr["p0"][0] + fr["ux"] * uc2 + fr["nx"] * over, fr["p0"][1] + fr["uz"] * uc2 + fr["nz"] * over)
                p02 = (e_w2[0] - fr["nx"] * (3.2 * (1.0 - t0) * 0.5), y_e + (y_r - y_e) * t0 + 0.06,
                       e_w2[1] - fr["nz"] * (3.2 * (1.0 - t0) * 0.5))
                p12 = (e_w2[0] - fr["nx"] * (3.2 * (1.0 - t1) * 0.5), y_e + (y_r - y_e) * t1 + 0.06,
                       e_w2[1] - fr["nz"] * (3.2 * (1.0 - t1) * 0.5))
                q02 = (p02[0] - ux * hw, p02[1], p02[2] - uz * hw)
                q12 = (p02[0] + ux * hw, p02[1], p02[2] + uz * hw)
                q22 = (p12[0] + ux * hw, p12[1], p12[2] + uz * hw)
                q32 = (p12[0] - ux * hw, p12[1], p12[2] - uz * hw)
                emit_poly_w(scene, [q02, q12, q22, q32], "THA7WindowAtlasDE",
                            want_world=(fr["nx"] * 0.6, 1.0, fr["nz"] * 0.6), uv_rect=(0.52, 0.05, 0.95, 0.95))


def add_roof_clutter(scene, bh, idx, detail=2):
    cx, cz = poly_centroid(bh.footprint.tolist() if hasattr(bh.footprint, "tolist") else bh.footprint)
    if bh.roof == "flat":
        rh = bh.eave_y + 0.55
        if detail >= 1 and (bh.floors >= 2 or idx % 2 == 0):
            # HVAC unit + roof vent
            add_world_box(scene, cx - 1.3, bh.eave_y + 0.16, cz - 1.0, cx + 1.3, rh + 1.15, cz + 1.0, "plaster_grey_de")
            add_world_box(scene, cx - 0.9, rh + 1.15, cz - 0.7, cx + 0.9, rh + 1.42, cz + 0.7, "GalvSteelDE")
        if detail >= 2 and idx % 3 == 0:
            add_world_box(scene, cx + 2.2, bh.eave_y + 0.16, cz + 1.4, cx + 3.1, rh + 0.85, cz + 2.3, "GalvSteelDE")
    else:
        if idx % 2 == 0:
            add_chimney(scene, bh, idx)
        if detail >= 1 and idx % 3 != 2:
            add_dormer_or_skylight(scene, bh, idx)


def upgrade_flat_to_pitched(scene, bh, fp, hip=False):
    """Cycle 3: convert a flat-roofed rectangular BuildingHandle in-place to a pitched gable/hip roof."""
    scene = bh.scene
    fp = bh.footprint
    L0 = bh.faces["0"]["L"]
    L2 = bh.faces["2"]["L"]
    L1 = bh.faces["1"]["L"]
    L3 = bh.faces["3"]["L"]
    long_edges = ("0", "1") if max(L0, L2) >= max(L1, L3) else ("1", "0")
    short_span = min(max(L0, L2), max(L1, L3))
    hip = False
    if hip:
        pass
    overhang = 0.32
    eave_y = float(bh.eave_y)
    roof_h = min(3.7, max(1.5, short_span * 0.31))
    bh.roof = "gable"
    bh.roof_h = roof_h
    # remove hidden flat deck geometry is unnecessary (roof slopes cover deck + parapet inside)
    bh._roof_tris = []
    y_e = eave_y - 0.08
    y_r = eave_y + roof_h
    pts_w = []
    for i in range(4):
        fr = bh.faces[str(i)]
        fr_prev = bh.faces[str((i - 1) % 4)]
        px, pz = fr["p0"]
        pts_w.append((px + fr["nx"] * overhang + fr_prev["nx"] * overhang,
                      pz + fr["nz"] * overhang + fr_prev["nz"] * overhang))

    def roof_quad(wpts, wall_side=False):
        locs = [scene.to_local(px, py, pz) for px, py, pz in wpts]
        e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
        e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if ny_ < 0.0:
            locs = [locs[0], locs[3], locs[2], locs[1]]
            wpts = [wpts[0], wpts[3], wpts[2], wpts[1]]
        w_u = math.hypot(wpts[1][0] - wpts[0][0], wpts[1][1] - wpts[0][1]) / scene.mesh.uv_meters
        w_v = math.sqrt((wpts[3][0] - wpts[0][0]) ** 2 + (wpts[3][1] - wpts[0][1]) ** 2 + (wpts[3][2] - wpts[0][2]) ** 2) / scene.mesh.uv_meters
        idxs = [scene.mesh.add_vert(*p) for p in locs]
        scene.mesh.add_face(idxs, bh.roof_mat, uvs=[(0, 0), (w_u, 0), (w_u, w_v), (0, w_v)], smooth=False)
        bh._roof_tris.append(idxs)

    if max(L0, L2) >= max(L1, L3):
        fr0 = bh.faces["0"]
        m1_in = (0.5 * (fp[1][0] + fp[2][0]), 0.5 * (fp[1][1] + fp[2][1]))
        m3_in = (0.5 * (fp[3][0] + fp[0][0]), 0.5 * (fp[3][1] + fp[0][1]))
        r0 = (m3_in[0] - fr0["ux"] * 0.05, m3_in[1] - fr0["uz"] * 0.05)
        r1 = (m1_in[0] + fr0["ux"] * 0.05, m1_in[1] + fr0["uz"] * 0.05)
        roof_quad([(pts_w[0][0], y_e, pts_w[0][1]), (pts_w[1][0], y_e, pts_w[1][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
        roof_quad([(pts_w[2][0], y_e, pts_w[2][1]), (pts_w[3][0], y_e, pts_w[3][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
        gable_faces = ("1", "3")
    else:
        fr1 = bh.faces["1"]
        m0_in = (0.5 * (fp[0][0] + fp[1][0]), 0.5 * (fp[0][1] + fp[1][1]))
        m2_in = (0.5 * (fp[2][0] + fp[3][0]), 0.5 * (fp[2][1] + fp[3][1]))
        r0 = (m0_in[0] - fr1["ux"] * 0.05, m0_in[1] - fr1["uz"] * 0.05)
        r1 = (m2_in[0] + fr1["ux"] * 0.05, m2_in[1] + fr1["uz"] * 0.05)
        roof_quad([(pts_w[1][0], y_e, pts_w[1][1]), (pts_w[2][0], y_e, pts_w[2][1]), (r1[0], y_r, r1[1]), (r0[0], y_r, r0[1])])
        roof_quad([(pts_w[3][0], y_e, pts_w[3][1]), (pts_w[0][0], y_e, pts_w[0][1]), (r0[0], y_r, r0[1]), (r1[0], y_r, r1[1])])
        gable_faces = ("0", "2")
    for ei in gable_faces:
        fr = bh.faces[ei]
        pl = fpt(fr, 0.0, eave_y, 0.0)
        pr = fpt(fr, fr["L"], eave_y, 0.0)
        pm = fpt(fr, fr["L"] * 0.5, y_r - 0.02, 0.0)
        ll = scene.to_local(*pl)
        lr = scene.to_local(*pr)
        lm = scene.to_local(*pm)
        onx, ony = fr["nx"], -fr["nz"]
        e1 = (lr[0] - ll[0], lr[1] - ll[1], lr[2] - ll[2])
        e2 = (lm[0] - ll[0], lm[1] - ll[1], lm[2] - ll[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        uv_m = float(scene.mesh.uv_meters)
        u_r = fr["L"] / uv_m
        u_m = 0.5 * u_r
        v_m = (y_r - eave_y) / uv_m
        if nx_ * onx + ny_ * ony >= 0.0:
            pts = (ll, lr, lm)
            uvs = [(0.0, 0.0), (u_r, 0.0), (u_m, v_m)]
        else:
            pts = (ll, lm, lr)
            uvs = [(0.0, 0.0), (u_m, v_m), (u_r, 0.0)]
        scene.mesh.add_face([scene.mesh.add_vert(*p) for p in pts], bh.wall_mat, uvs=uvs, smooth=False)
    # eave fascia on gable-end walls
    for ei in gable_faces:
        fr = bh.faces[ei]
        emit_face_box(scene, fr, 0.0, fr["L"], y_e - 0.09, y_e + 0.05, overhang - 0.06, overhang + 0.04, "plinth_dark_de")
    return True


def add_mansard_roof(scene, bh, idx, roof_add=2.7, roof_mat="RoofSlateDarkDE"):
    """Cycle 5: true double-slope mansard roof (steep slate brisis + shallow terrasson plateau)
    with a band of lucarne dormers on the two long slopes. Requires a 4-vert footprint built
    with a flat fallback roof (parapet top at eave_y + 0.45)."""
    if bh.n_edges != 4:
        return False
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]

    def _cnorm(i, d, y):
        fr = bh.faces[str(i)]
        frp = bh.faces[str((i - 1) % 4)]
        return (fp[i][0] + (fr["nx"] + frp["nx"]) * d, y, fp[i][1] + (fr["nz"] + frp["nz"]) * d)

    L0 = bh.faces["0"]["L"]
    L1 = bh.faces["1"]["L"]
    short_span = min(L0, L1)
    long_span = max(L0, L1)
    if short_span < 5.2 or long_span < 6.5:
        return False
    eave_y = bh.eave_y
    y0 = eave_y + 0.46
    outer_d = 0.17
    rh = max(1.85, float(roof_add))
    h1 = rh * 0.74
    h2 = rh * 0.26
    y1 = y0 + h1
    y2 = y1 + h2
    half_s = 0.5 * short_span
    inset_b = min(0.95, max(0.50, half_s * 0.16))
    avail = max(0.0, half_s - inset_b)
    inset_t = inset_b + min(2.05, max(0.95, avail * 0.56))
    if half_s - inset_t < 0.45:
        inset_t = max(inset_b + 0.6, half_s - 0.55)
    b0 = [_cnorm(i, outer_d, y0) for i in range(4)]
    b1 = [_cnorm(i, -inset_b, y1) for i in range(4)]
    b2 = [_cnorm(i, -inset_t, y2) for i in range(4)]
    for i in range(4):
        fr = bh.faces[str(i)]
        j = (i + 1) % 4
        emit_poly_w(scene, [b0[i], b0[j], b1[j], b1[i]], roof_mat, want_world=(fr["nx"], 0.45, fr["nz"]))
        emit_poly_w(scene, [b1[i], b1[j], b2[j], b2[i]], roof_mat, want_world=(fr["nx"], 1.0, fr["nz"]))
    emit_poly_w(scene, [b2[0], b2[1], b2[2], b2[3]], roof_mat, want_world=(0.0, 1.0, 0.0))
    # lucarne dormer band on the two long slopes
    long_faces = ("0", "2") if L0 >= L1 else ("1", "3")
    for fi_s in long_faces:
        fr = bh.faces[fi_s]
        Lf = fr["L"]
        if Lf < 6.8:
            continue
        n_d = 2 if Lf < 12.5 else 3
        ucs = [Lf * 0.27, Lf * 0.73] if n_d == 2 else [Lf * 0.20, Lf * 0.50, Lf * 0.80]
        yaw_d = math.atan2(fr["uz"], fr["ux"])
        dh = min(1.22, max(0.85, h1 * 0.55))
        y_bot = y0 + h1 * 0.22
        y_box = y_bot + dh * 0.5
        y_top = y_bot + dh
        d_slope = outer_d + (-inset_b - outer_d) * ((y_box - y0) / max(0.2, h1))
        for uc in ucs:
            d_box = d_slope + 0.06
            wx = fr["p0"][0] + fr["ux"] * uc + fr["nx"] * d_box
            wz = fr["p0"][1] + fr["uz"] * uc + fr["nz"] * d_box
            orb_box(scene, wx, y_box, wz, yaw_d, 0.50, 0.34, dh, bh.wall_mat)
            d_front = d_box + 0.34 + 0.012
            p0f = (fr["p0"][0] + fr["ux"] * uc, fr["p0"][1] + fr["uz"] * uc)
            fr_l = {"p0": p0f, "ux": fr["ux"], "uz": fr["uz"], "nx": fr["nx"], "nz": fr["nz"], "L": fr["L"]}
            emit_face_quad(scene, fr_l, -0.42, 0.42, y_bot + 0.10, y_top - 0.10, d_front, "WhiteFrameDE")
            emit_face_quad(scene, fr_l, -0.33, 0.33, y_bot + 0.17, y_top - 0.18, d_front + 0.02,
                           "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            d_f = d_front + 0.05
            d_b = d_front - 0.62
            y_e_ = y_top + 0.02
            y_r_ = y_top + 0.30

            def _wp(u_, yy_, dd_, fr_=fr, p0f_=p0f):
                return (p0f_[0] + fr_["ux"] * u_ + fr_["nx"] * dd_, yy_, p0f_[1] + fr_["uz"] * u_ + fr_["nz"] * dd_)
            emit_poly_w(scene, [_wp(-0.55, y_e_, d_f), _wp(0.0, y_r_, d_f + 0.06), _wp(0.0, y_r_, d_b), _wp(-0.55, y_e_, d_b)],
                        roof_mat, want_world=(-fr["ux"], 1.0, -fr["uz"]))
            emit_poly_w(scene, [_wp(0.55, y_e_, d_f), _wp(0.55, y_e_, d_b), _wp(0.0, y_r_, d_b), _wp(0.0, y_r_, d_f + 0.06)],
                        roof_mat, want_world=(fr["ux"], 1.0, fr["uz"]))
            emit_poly_w(scene, [_wp(-0.50, y_top, d_front + 0.008), _wp(0.50, y_top, d_front + 0.008), _wp(0.0, y_r_ - 0.05, d_front + 0.008)],
                        bh.wall_mat, want_world=(fr["nx"], 0.0, fr["nz"]))
    return True


def add_hip_cap(scene, bh, idx, mat="RoofSlateDarkDE"):
    """Cycle 5: low-pitch hipped parapet cap over a flat-roofed commercial/office building."""
    n = bh.n_edges
    if n < 3:
        return False
    fp = [(float(p[0]), float(p[1])) for p in bh.footprint]
    y0 = bh.eave_y + 0.50
    over = 0.18
    B = []
    for i in range(n):
        fr = bh.faces[str(i)]
        frp = bh.faces[str((i - 1) % n)]
        B.append((fp[i][0] + (fr["nx"] + frp["nx"]) * over,
                  fp[i][1] + (fr["nz"] + frp["nz"]) * over))
    if n == 4:
        L0 = bh.faces["0"]["L"]
        L1 = bh.faces["1"]["L"]
        short_span = min(L0, L1)
        if short_span < 4.5:
            return False
        rise = min(1.75, max(0.95, short_span * 0.17))
        yr = y0 + rise
        if L0 >= L1:
            f_long_a, f_long_b, f_end_a, f_end_b = "0", "2", "1", "3"
            mA = (0.5 * (B[3][0] + B[0][0]), 0.5 * (B[3][1] + B[0][1]))
            mB = (0.5 * (B[1][0] + B[2][0]), 0.5 * (B[1][1] + B[2][1]))
        else:
            f_long_a, f_long_b, f_end_a, f_end_b = "1", "3", "0", "2"
            mA = (0.5 * (B[0][0] + B[1][0]), 0.5 * (B[0][1] + B[1][1]))
            mB = (0.5 * (B[2][0] + B[3][0]), 0.5 * (B[2][1] + B[3][1]))
        Lm = math.hypot(mB[0] - mA[0], mB[1] - mA[1]) or 1.0
        hs = min(Lm * 0.42, short_span * 0.5)
        rA = (mA[0] + (mB[0] - mA[0]) * (hs / Lm), yr, mA[1] + (mB[1] - mA[1]) * (hs / Lm))
        rB = (mB[0] - (mB[0] - mA[0]) * (hs / Lm), yr, mB[1] - (mB[1] - mA[1]) * (hs / Lm))
        if L0 >= L1:
            qa = [(B[0][0], y0, B[0][1]), (B[1][0], y0, B[1][1]), rB, rA]
            qb = [(B[2][0], y0, B[2][1]), (B[3][0], y0, B[3][1]), rA, rB]
            ta = [(B[1][0], y0, B[1][1]), (B[2][0], y0, B[2][1]), rB]
            tb = [(B[3][0], y0, B[3][1]), (B[0][0], y0, B[0][1]), rA]
        else:
            qa = [(B[1][0], y0, B[1][1]), (B[2][0], y0, B[2][1]), rB, rA]
            qb = [(B[3][0], y0, B[3][1]), (B[0][0], y0, B[0][1]), rA, rB]
            ta = [(B[0][0], y0, B[0][1]), (B[1][0], y0, B[1][1]), rA]
            tb = [(B[2][0], y0, B[2][1]), (B[3][0], y0, B[3][1]), rB]
        emit_poly_w(scene, qa, mat, want_world=(bh.faces[f_long_a]["nx"], 1.0, bh.faces[f_long_a]["nz"]))
        emit_poly_w(scene, qb, mat, want_world=(bh.faces[f_long_b]["nx"], 1.0, bh.faces[f_long_b]["nz"]))
        emit_poly_w(scene, ta, mat, want_world=(bh.faces[f_end_a]["nx"], 1.0, bh.faces[f_end_a]["nz"]))
        emit_poly_w(scene, tb, mat, want_world=(bh.faces[f_end_b]["nx"], 1.0, bh.faces[f_end_b]["nz"]))
    else:
        cx = sum(p[0] for p in fp) / n
        cz = sum(p[1] for p in fp) / n
        rad = sum(math.hypot(p[0] - cx, p[1] - cz) for p in fp) / n
        if rad < 3.0:
            return False
        rise = min(1.9, max(0.9, rad * 0.22))
        apex = (cx, y0 + rise, cz)
        for i in range(n):
            fr = bh.faces[str(i)]
            emit_poly_w(scene, [(B[i][0], y0, B[i][1]), (B[(i + 1) % n][0], y0, B[(i + 1) % n][1]), apex],
                        mat, want_world=(fr["nx"], 1.0, fr["nz"]))
    return True


def add_gutter_downspouts(scene, bh, idx, fa, face_idx=0):
    """Cycle 5: lean eave gutter strip + corner downspout on the main face (12 verts)."""
    if bh.n_edges != 4 or bh.roof == "flat":
        return 0
    fi = int(face_idx)
    fr = bh.faces[str(fi)]
    L = fr["L"]
    if L < 5.0:
        return 0
    eave = bh.eave_y
    plinth = bh.plinth_top_y
    d_gut = 0.255 if bh.roof == "mansard" else 0.345
    g0, g1 = 0.35, L - 0.35
    u_dp = None
    for cand_u in (0.55, L - 0.55):
        w_lo = fpt(fr, cand_u, plinth + 0.10, 0.09)
        w_hi = fpt(fr, cand_u, min(eave - 0.15, plinth + 4.9), 0.09)
        if not fa.has(w_lo[0], w_lo[2]) and not fa.has(w_hi[0], w_hi[2]) and not fa.pad(w_lo[0], w_lo[2], 0.04):
            u_dp = cand_u
            break
    emit_face_quad(scene, fr, g0, g1, eave - 0.13, eave - 0.03, d_gut, "GalvSteelDE")
    if u_dp is not None:
        emit_face_quad(scene, fr, u_dp - 0.055, u_dp + 0.055, plinth + 0.05, eave - 0.10, 0.085, "GalvSteelDE")
        p_a = fpt(fr, u_dp + 0.055, plinth + 0.05, 0.085)
        p_b = fpt(fr, u_dp + 0.055, eave - 0.10, 0.085)
        p_c = fpt(fr, u_dp + 0.055, eave - 0.10, 0.015)
        p_d = fpt(fr, u_dp + 0.055, plinth + 0.05, 0.015)
        emit_poly_w(scene, [p_d, p_c, p_b, p_a], "GalvSteelDE", want_world=(fr["ux"], 0.0, fr["uz"]))
    return 1


def emit_apron_grid(scene, fa, fsb, rects, step=3.0, mat="concrete_block_de", lift=0.022,
                    tint_mat="KS031SlabTintDE", dark_mat="KS031SlabDarkDE",
                    joints=False, joint_every=2, joint_mat="KS031SlabJointDE",
                    stains=(), stain_mat="KS031OilStainDE", pad=0.10, max_slope=0.42,
                    border_fill=True, border_pad=0.026, border_sub=2):
    """Cycle 7: terrain-conforming paver apron grid with paver tint/dark variety, expansion
    joints, oil/wear stains and boundary half-cell infill (closes grass slivers along asphalt
    edges), strictly clear of live asphalt & building footprints."""
    fps = []
    for cb in getattr(scene, "collision_boxes", []) or []:
        if cb.get("kind") != "building":
            continue
        fp = cb.get("footprint_xz")
        if fp and len(fp) >= 3:
            fps.append([(float(p[0]), float(p[1])) for p in fp])
        else:
            a = cb.get("aabb")
            if a and len(a) >= 4:
                fps.append(rect_poly(a[0], a[1], a[2], a[3]))

    def in_fp(qx, qz):
        for fp in fps:
            if point_in_poly(fp, qx, qz):
                return True
        return False

    nq = 0
    for (rx0, rx1, rz0, rz1) in rects:
        nx = max(1, int(round((rx1 - rx0) / step)))
        nz = max(1, int(round((rz1 - rz0) / step)))
        dx = (rx1 - rx0) / nx
        dz = (rz1 - rz0) / nz
        ok_grid = [[False] * nz for _ in range(nx)]
        rseed = int(abs(rx0 * 3.0 + rz0 * 7.0))
        for ix in range(nx):
            for iz in range(nz):
                xa = rx0 + ix * dx
                xb = xa + dx
                za = rz0 + iz * dz
                zb = za + dz
                xc = 0.5 * (xa + xb)
                zc = 0.5 * (za + zb)
                pts_chk = [(xa, za), (xb, za), (xb, zb), (xa, zb), (xc, zc),
                           (xc, za), (xc, zb), (xa, zc), (xb, zc)]
                bad = False
                for (qx, qz) in pts_chk:
                    if fa.pad(qx, qz, pad):
                        bad = True
                        break
                if bad:
                    continue
                for (qx, qz) in ((xa, za), (xb, za), (xb, zb), (xa, zb), (xc, zc)):
                    if in_fp(qx, qz):
                        bad = True
                        break
                if bad:
                    continue
                corners = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                wpts = []
                hs = []
                for (qx, qz) in corners:
                    yy = _rm_ground_y(fsb, qx, qz, lift)
                    hs.append(yy)
                    wpts.append((qx, yy, qz))
                if max(hs) - min(hs) > max_slope:
                    continue
                # Cycle 6: subtle slab variety (mostly PBR concrete_block_de, occasional tint/dark)
                hsel = (ix * 3 + iz * 5 + rseed) % 13
                if dark_mat and hsel == 7:
                    m_cell = dark_mat
                elif tint_mat and hsel == 2:
                    m_cell = tint_mat
                else:
                    m_cell = mat
                emit_poly_w(scene, wpts, m_cell, want_world=(0.0, 1.0, 0.0))
                ok_grid[ix][iz] = True
                nq += 1
        if border_fill:
            # half-cell infill on rejected cells bordering a valid paver cell
            bp = min(float(border_pad), float(pad))
            def _try_quad(xa, za, xb, zb, m_):
                nonlocal nq
                xc, zc = 0.5 * (xa + xb), 0.5 * (za + zb)
                for qx, qz in ((xa, za), (xb, za), (xb, zb), (xa, zb), (xc, zc),
                               (xc, za), (xc, zb), (xa, zc), (xb, zc)):
                    if fa.pad(qx, qz, bp):
                        return
                for qx, qz in ((xa, za), (xb, za), (xb, zb), (xa, zb), (xc, zc)):
                    if in_fp(qx, qz):
                        return
                hs_ = []
                pts_ = []
                for qx, qz in ((xa, za), (xb, za), (xb, zb), (xa, zb)):
                    yy_ = _rm_ground_y(fsb, qx, qz, lift)
                    hs_.append(yy_)
                    pts_.append((qx, yy_, qz))
                if max(hs_) - min(hs_) > max_slope:
                    return
                emit_poly_w(scene, pts_, m_, want_world=(0.0, 1.0, 0.0))
                nq += 1
            n_sub = 0
            for ix in range(nx):
                for iz in range(nz):
                    if ok_grid[ix][iz]:
                        continue
                    adj = any(0 <= ix + a < nx and 0 <= iz + b < nz and ok_grid[ix + a][iz + b]
                              for a in (-1, 0, 1) for b in (-1, 0, 1))
                    if not adj:
                        continue
                    xa = rx0 + ix * dx
                    za = rz0 + iz * dz
                    nsub = max(1, int(border_sub))
                    for si in range(nsub):
                        for sj in range(nsub):
                            sxa = xa + si * dx / float(nsub)
                            sza = za + sj * dz / float(nsub)
                            hsel_ = (ix * 3 + iz * 5 + si * 7 + sj * 11 + rseed) % 11
                            m_ = dark_mat if (dark_mat and hsel_ == 5) else (tint_mat if (tint_mat and hsel_ == 2) else mat)
                            _try_quad(sxa, sza, sxa + dx / float(nsub), sza + dz / float(nsub), m_)
                            n_sub += 1
        if joints:
            je = max(1, int(joint_every))
            jw = 0.035
            for ix in range(je, nx, je):
                xj = rx0 + ix * dx
                z_run = None
                for iz in range(nz + 1):
                    good = (iz < nz) and ok_grid[ix - 1][iz] and ok_grid[ix][iz]
                    if good and z_run is None:
                        z_run = rz0 + iz * dz
                    if (not good) and z_run is not None:
                        za, zb = z_run, rz0 + iz * dz
                        z_run = None
                        if zb - za < 2.2:
                            continue
                        nseg = max(1, int(math.ceil((zb - za) / 8.0)))
                        q = [] if False else None
                        for k_ in range(nseg):
                            z0_ = za + (zb - za) * k_ / nseg
                            z1_ = za + (zb - za) * (k_ + 1) / nseg
                            q = [(xj - jw, _rm_ground_y(fsb, xj - jw, z0_, lift + 0.004), z0_),
                                 (xj + jw, _rm_ground_y(fsb, xj + jw, z0_, lift + 0.004), z0_),
                                 (xj + jw, _rm_ground_y(fsb, xj + jw, z1_, lift + 0.004), z1_),
                                 (xj - jw, _rm_ground_y(fsb, xj - jw, z1_, lift + 0.004), z1_)]
                            if all(not fa.has(px_, pz_) for px_, _, pz_ in q):
                                emit_poly_w(scene, q, joint_mat, want_world=(0.0, 1.0, 0.0))
            for iz in range(je, nz, je):
                zj = rz0 + iz * dz
                x_run = None
                for ix in range(nx + 1):
                    good = (ix < nx) and ok_grid[ix][iz - 1] and ok_grid[ix][iz]
                    if good and x_run is None:
                        x_run = rx0 + ix * dx
                    if (not good) and x_run is not None:
                        xa, xb = x_run, rx0 + ix * dx
                        x_run = None
                        if xb - xa < 2.2:
                            continue
                        nseg = max(1, int(math.ceil((xb - xa) / 8.0)))
                        for k_ in range(nseg):
                            x0_ = xa + (xb - xa) * k_ / nseg
                            x1_ = xa + (xb - xa) * (k_ + 1) / nseg
                            q = [(x0_, _rm_ground_y(fsb, x0_, zj - jw, lift + 0.004), zj - jw),
                                 (x1_, _rm_ground_y(fsb, x1_, zj - jw, lift + 0.004), zj - jw),
                                 (x1_, _rm_ground_y(fsb, x1_, zj + jw, lift + 0.004), zj + jw),
                                 (x0_, _rm_ground_y(fsb, x0_, zj + jw, lift + 0.004), zj + jw)]
                            if all(not fa.has(px_, pz_) for px_, _, pz_ in q):
                                emit_poly_w(scene, q, joint_mat, want_world=(0.0, 1.0, 0.0))
    ns = 0
    for st in (stains or []):
        sx, sz, sw, sd = float(st[0]), float(st[1]), float(st[2]), float(st[3])
        yaw_s = math.radians(float(st[4])) if len(st) > 4 else 0.0
        ca_s, sa_s = math.cos(yaw_s), math.sin(yaw_s)
        cs = [(sx + lx * ca_s - lz * sa_s, sz + lx * sa_s + lz * ca_s)
              for (lx, lz) in ((-sw * 0.5, -sd * 0.5), (sw * 0.5, -sd * 0.5),
                               (sw * 0.5, sd * 0.5), (-sw * 0.5, sd * 0.5))]
        if any(fa.pad(qx, qz, 0.04) or in_fp(qx, qz) for qx, qz in cs + [(sx, sz)]):
            continue
        wpts = [(qx, _rm_ground_y(fsb, qx, qz, lift + 0.004), qz) for qx, qz in cs]
        emit_poly_w(scene, wpts, stain_mat, want_world=(0.0, 1.0, 0.0))
        ns += 1
    print(f"  [apron] emitted {nq} paver quads ({mat}) stains={ns}")
    return nq


def add_wheel_stop(scene, fa, fsb, x, z, yaw_deg=0.0, length=1.55, depth=0.18, h=0.105, mat="ConcreteLightDE"):
    """Low precast concrete wheel-stop block at a parking bay head (grounded 5-quad block)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    hx, hz = length * 0.5, depth * 0.5
    corners = [(x + lx * ca - lz * sa, z + lx * sa + lz * ca)
               for (lx, lz) in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz))]
    if any(fa.has(px_, pz_) or fa.pad(px_, pz_, 0.05) for px_, pz_ in corners + [(x, z)]):
        return False
    for cb in getattr(scene, "collision_boxes", []) or []:
        if cb.get("kind") != "building":
            continue
        a = cb.get("aabb")
        if a and len(a) >= 4:
            if any((a[0] - 0.04) <= px_ <= (a[1] + 0.04) and (a[2] - 0.04) <= pz_ <= (a[3] + 0.04)
                   for px_, pz_ in corners + [(x, z)]):
                return False
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(fsb, x, z, footprint_r=0.55))
    y0 = gy - 0.03
    y1 = gy + float(h)
    bot = [(px_, y0, pz_) for px_, pz_ in corners]
    top = [(px_, y1, pz_) for px_, pz_ in corners]
    emit_poly_w(scene, top, mat, want_world=(0.0, 1.0, 0.0))
    for i in range(4):
        j = (i + 1) % 4
        q = [bot[i], bot[j], top[j], top[i]]
        mx_ = 0.5 * (corners[i][0] + corners[j][0]) - x
        mz_ = 0.5 * (corners[i][1] + corners[j][1]) - z
        emit_poly_w(scene, q, mat, want_world=(mx_, 0.0, mz_))
    return True


def emit_lane_arrow(scene, fsb, x, z, yaw_deg=0.0, length=2.6, width=0.62, mat="RM_BayWhiteDE", lift=0.032):
    """Cycle 7: painted forecourt lane arrow (stem quad + triangular head) hugging terrain."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)

    def wp(lx, lz):
        return (x + lx * ca - lz * sa, z + lx * sa + lz * ca)
    stem = [wp(-length * 0.5, -0.10), wp(length * 0.14, -0.10), wp(length * 0.14, 0.10), wp(-length * 0.5, 0.10)]
    head = [wp(length * 0.14, -width * 0.5), wp(length * 0.5, 0.0), wp(length * 0.14, width * 0.5)]
    for poly in (stem, head):
        if any(scene._fa.has(qx, qz) for qx, qz in poly):
            continue
        pts = [(qx, _rm_ground_y(fsb, qx, qz, lift), qz) for qx, qz in poly]
        emit_poly_w(scene, pts, mat, want_world=(0.0, 1.0, 0.0))


def add_lean_tree_pit(scene, fa, fsb, x, z, y_pave, size=1.15):
    """Cycle 7 flush framed tree-pit (Baumscheibe) on an emitted paver sidewalk: granite
    frame + dark soil fill + lowered skirt seated into paver surface."""
    half = size * 0.5
    ew = 0.11
    chk = [(x + dx, z + dz) for dx in (-half - ew, 0.0, half + ew) for dz in (-half - ew, 0.0, half + ew)]
    if any(fa.has(qx, qz) or fa.pad(qx, qz, 0.06) for qx, qz in chk):
        return False
    for tx_, tz_ in getattr(scene, "_tree_pts", []):
        if math.hypot(tx_ - x, tz_ - z) < 1.4:
            return False
    yt = float(y_pave) + 0.004
    yb = float(y_pave) - 0.30
    x0, x1, z0, z1 = x - half - ew, x + half + ew, z - half - ew, z + half + ew
    i0, i1, j0, j1 = x - half, x + half, z - half, z + half
    # soil fill
    emit_poly_w(scene, [(i0, yt - 0.02, j0), (i1, yt - 0.02, j0), (i1, yt - 0.02, j1), (i0, yt - 0.02, j1)],
                "SoilBedDE", want_world=(0.0, 1.0, 0.0))
    # 4 granite frame strips (top + 4 sides, 5 quads each)
    strips = [((x0, x1, z0, j0), (0, 0, 1, 0)), ((x0, x1, j1, z1), (0, 0, 1, 0)),
              ((x0, i0, j0, j1), (1, 0, 0, 0)), ((i1, x1, j0, j1), (1, 0, 0, 0))]
    for (ax0, ax1, az0, az1), _ in strips:
        emit_poly_w(scene, [(ax0, yt, az0), (ax1, yt, az0), (ax1, yt, az1), (ax0, yt, az1)],
                    "granite_de", want_world=(0.0, 1.0, 0.0))
        for (qa, qb, n_) in ((((ax0, az0), (ax1, az0)), (0, 0, -1)), (((ax0, az1), (ax1, az1)), (0, 0, 1)),
                             (((ax0, az0), (ax0, az1)), (-1, 0, 0)), (((ax1, az0), (ax1, az1)), (1, 0, 0))):
            emit_poly_w(scene, [(qa[0], yb, qa[1]), (qb[0], yb, qb[1]), (qb[0], yt, qb[1]), (qa[0], yt, qa[1])],
                        "granite_de", want_world=n_)
    return True


def add_yard_lamp_post(scene, fa, fsb, x, z, h=5.6, mat="GalvSteelDE"):
    """Cycle 8 compact industrial yard lamp post (grounded pole + arm + LED head, ~60 verts)."""
    if not pts_free(scene, fa, [(x, z), (x + 0.3, z), (x - 0.3, z), (x, z + 0.3), (x, z - 0.3),
                                (x + 1.1, z), (x - 1.1, z)], 0.20, 0.12):
        return False
    gy = float(fsb.hgt_at(x, z))
    lp = scene.to_local(x, gy - 0.28, z)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.28 + h, 0.075, mat, segs=6, cap_top=True)
    orb_box(scene, x + 0.55, gy + h - 0.03, z, 0.0, 0.60, 0.045, 0.06, mat)
    orb_box(scene, x + 1.02, gy + h - 0.09, z, 0.0, 0.22, 0.13, 0.08, "SignalBlackDE")
    emit_poly_w(scene, [(x + 0.84, gy + h - 0.135, z - 0.10), (x + 1.20, gy + h - 0.135, z - 0.10),
                        (x + 1.20, gy + h - 0.135, z + 0.10), (x + 0.84, gy + h - 0.135, z + 0.10)],
                "BlindWarmDE", want_world=(0.0, -1.0, 0.0))
    return True


def add_courtyard_clutter(scene, fa, fsb, key, rect, seed=5001, n_clusters=2):
    """Cycle 5: grounded wheelie-bin / pallet / dumpster clusters in rear courtyards."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    added = 0
    _M_GREEN = "KS031AwnGreenDE"
    _M_BLUE = "MeterBlueDE"
    _M_DARK = "KS031ChurchDarkTrim"
    cands = []
    gx = x0 + 4.0
    while gx < x1 - 4.0:
        gz = z0 + 4.0
        while gz < z1 - 4.0:
            if not fa.pad(gx, gz, 3.8):
                ok = True
                for cb in getattr(scene, "collision_boxes", []) or []:
                    aabb = cb.get("aabb")
                    if aabb and len(aabb) >= 4 and (aabb[0] - 1.4) <= gx <= (aabb[1] + 1.4) and (aabb[2] - 1.4) <= gz <= (aabb[3] + 1.4):
                        ok = False
                        break
                if ok:
                    for (tx_, tz_) in getattr(scene, "_tree_pts", []):
                        if math.hypot(tx_ - gx, tz_ - gz) < 2.8:
                            ok = False
                            break
                if ok:
                    hs = [float(fsb.hgt_at(gx + dx_, gz + dz_)) for dx_ in (-1.0, 0.0, 1.0) for dz_ in (-0.8, 0.0, 0.8)]
                    if max(hs) - min(hs) <= 0.22:
                        cands.append((gx, gz))
            gz += 4.5
        gx += 4.5
    rng.shuffle(cands)
    for (cx, cz) in cands:
        if added >= n_clusters:
            break
        gy = float(fsb.hgt_at(cx, cz))
        chk = [(cx + dx_, cz + dz_) for dx_ in (-1.0, 0.0, 1.0) for dz_ in (-0.8, 0.0, 0.8)]
        if not pts_free(scene, fa, chk, 0.85, 0.28):
            continue
        kind = ("bins", "pallet", "dumpster")[(added + seed) % 3]
        yaw = rng.choice((0.0, 0.0, 0.35))
        ca_, sa_ = math.cos(yaw), math.sin(yaw)

        def _ywp(lx, ly):
            return (cx + lx * ca_ - ly * sa_, cz - (lx * sa_ + ly * ca_))
        if kind == "bins":
            orb_box(scene, cx, gy - 0.08, cz, yaw, 1.05, 0.62, 0.30, "concrete_conc")
            for k_, mat_ in enumerate((_M_GREEN, _M_BLUE, _M_DARK)):
                bx_, bz_ = _ywp(-0.64 + k_ * 0.64, 0.02)
                orb_box(scene, bx_, gy + 0.38, bz_, yaw, 0.28, 0.30, 1.18, mat_)
                orb_box(scene, bx_, gy + 0.99, bz_, yaw, 0.30, 0.32, 0.08, _M_DARK)
            added += 1
            try:
                scene.register_collision_box(f"{scene.name}_yard_{len(scene.collision_boxes)+1:03d}", "prop",
                                             round(cx, 2), round(cz, 2), 2.0, 1.3, math.degrees(yaw), gy - 0.25, 1.1)
            except Exception:
                pass
        elif kind == "pallet":
            orb_box(scene, cx, gy - 0.03, cz, yaw, 0.62, 0.48, 0.42, "KS031DoorWoodDE")
            orb_box(scene, cx, gy + 0.18, cz, yaw, 0.56, 0.44, 0.28, "KS031DoorWoodDE")
            c2x, c2z = _ywp(0.05, -0.04)
            orb_box(scene, c2x, gy + 0.48, c2z, yaw + 0.35, 0.34, 0.30, 0.50, "KS031DoorWoodDE")
            added += 1
        else:
            orb_box(scene, cx, gy - 0.06, cz, yaw, 1.12, 0.70, 0.32, "concrete_conc")
            orb_box(scene, cx, gy + 0.44, cz, yaw, 1.02, 0.62, 1.36, _M_BLUE)
            orb_box(scene, cx, gy + 1.16, cz, yaw, 1.06, 0.66, 0.10, _M_DARK)
            added += 1
            try:
                scene.register_collision_box(f"{scene.name}_yard_{len(scene.collision_boxes)+1:03d}", "prop",
                                             round(cx, 2), round(cz, 2), 2.2, 1.5, math.degrees(yaw), gy - 0.25, 1.25)
            except Exception:
                pass
    print(f"  [clutter] {key}: +{added} yard clusters (cands={len(cands)})")
    return added


def add_generic_building(scene, fa, bld, idx, block_id, street_pts, detail=2, global_idx=0):
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    btype = (bld.get("building_type") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    h_total = max(3.6, float(bld.get("height_m") or 10.0))
    shop_name = (bld.get("shop_name") or "").strip()
    name = (bld.get("name") or "").strip()
    rng = random.Random(idx * 137 + 11 + global_idx)

    # Decide roof first (approximate)
    commercial = btype in ("commercial", "retail", "supermarket", "school", "kindergarten", "industrial", "office")
    if btype == "garages":
        roof = "flat"
    elif commercial or "flat" in rshape or (h_total >= 16.0 and float(bld.get("area_m2") or 0) > 150.0):
        roof = "flat"
    elif "hip" in rshape and h_total < 18.0:
        roof = "hip"
    elif btype in ("apartments", "residential", "terrace") and (idx % 7 == 0):
        roof = "hip"
    else:
        roof = "gable"
    fp, meth, cok = resolve_footprint(fa, poly, pitched=(roof != "flat"), max_pts=12)
    if fp is None:
        # fallback retry with looser parameters
        fp, meth, cok = resolve_footprint(fa, poly, pitched=False, min_area=8.0, max_pts=22)
        if fp is None:
            print(f"  [DROP] {block_id} {bld.get('id')} c=({bld.get('cx')},{bld.get('cz')}) a={bld.get('area_m2')}")
            return None
        roof = "flat"
    if roof != "flat":
        if len(fp) != 4 or not env_poly_clear(fa, fp, 0.14, 0.50):
            if meth not in ("poly", "poly_lo") or len(fp) != 4:
                roof = "flat"
            elif len(fp) == 4:
                roof = "flat"
    if len(fp) != 4 and roof != "flat":
        roof = "flat"
    is_poly = len(fp) != 4
    area = poly_area(fp)
    cx, cz = poly_centroid(fp)
    n_e = len(fp)

    # wall / roof materials
    if commercial:
        wall_mat = ["plaster_grey_de", "ConcreteLightDE", "plaster_warm_de", "plaster_cream_de"][(idx + global_idx) % 4]
        roof_mat = "roof_metal_de" if rng.random() < 0.4 else "concrete_conc"
    elif roof == "hip":
        wall_mat = WALL_POOL_A[(idx * 5 + 3) % len(WALL_POOL_A)]
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or rng.random() < 0.35) else "roof_clay_de"
    else:
        wall_mat = WALL_POOL_A[(idx * 7 + global_idx) % len(WALL_POOL_A)]
        if btype in ("apartments", "residential") and (idx % 5 == 0):
            wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE"][idx % 4]
        roof_mat = "roof_clay_de" if idx % 4 != 0 else "roof_slate_de"
    if btype == "garages":
        wall_mat = "plaster_grey_de"
        roof_mat = "concrete_conc"

    # Floors / height
    if roof == "flat":
        roof_add = 0.55 + (0.45 if is_poly else 0.0)
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(10, int(round((h_total - 0.65 - 0.55) / floor_h))))
        if h_total >= 3.0 and floors > max(1, int(h_total / 3.4)) + 1:
            floors = max(1, int(h_total / 3.4))
        floor_h = max(2.7, min(4.2, (h_total - 0.65 - roof_add) / max(1, floors)))
    else:
        short_span = min(float(bh_span(fp, 0)), float(bh_span(fp, 1))) if n_e == 4 else 10.0
        roof_add = min(3.6, max(1.6, short_span * (0.28 if roof == "hip" else 0.30)))
        floor_h = 3.0 if h_total > 8 else 2.85
        floors = max(1, min(5, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.65, min(3.6, (h_total - 0.65 - roof_add) / max(1, floors)))
    if btype == "garages":
        floors = 1
        floor_h = 3.1
        if h_total > 6.0:
            # OSM height on garage rows is unreliable; keep low
            floors = 1

    bh = make_bld(scene, fp, floors, floor_h, roof, roof_mat, wall_mat, f"{block_id}_b{idx:03d}", collider=cok)
    if not cok:
        # register a guaranteed-clear collider from the footprint OBB anyway (collision grid already verified in resolver)
        try:
            obb, meta = kbk.oriented_rect_from_poly(fp)
            scene.register_collision_box(f"{block_id}_b{idx:03d}_cb", "building", meta["cx"], meta["cz"],
                                         meta["length"], meta["width"], meta["yaw"], bh.ground_y_min,
                                         bh.eave_y + bh.roof_h - bh.ground_y_min, footprint_xz=[list(p) for p in fp])
        except Exception:
            pass

    edge_lens = [(i, bh.faces[str(i)]["L"]) for i in range(n_e)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = pick_street_edge(bh, street_pts) if street_pts and n_e > 1 else edge_lens[0][0]
    if bh.faces[str(main_edge)]["L"] < 3.5:
        main_edge = edge_lens[0][0]

    has_shop = False
    shop_edge = None
    used_sign = None
    shop_ok_type = commercial or btype in ("apartments", "mixed", "residential", "yes", "terrace", "semidetached_house") or bool(shop_name)
    if detail >= 1 and shop_ok_type and floors >= 2 and bh.faces[str(main_edge)]["L"] >= 7.6 and h_total >= 7.6:
        if shop_name:
            used_sign = shop_name.upper()[:26]
        elif btype in ("commercial", "retail", "supermarket") or (btype in ("apartments", "mixed", "yes") and idx % 3 == 0):
            used_sign = SHOP_NAMES[(idx * 5 + global_idx) % len(SHOP_NAMES)]
        if used_sign:
            fr_m = bh.faces[str(main_edge)]
            awn = AWNING_MATS[(idx + global_idx) % len(AWNING_MATS)] if (idx % 2 == 0 or btype in ("commercial", "retail", "supermarket")) else None
            if add_fast_shopfront(scene, bh, fr_m, floors, floor_h, used_sign, awning_mat=awn,
                                  frame_mat="DarkMetalFrameDE" if idx % 3 else "WhiteFrameDE"):
                has_shop = True
                shop_edge = main_edge

    decorate_windows(scene, bh, idx + global_idx * 3, detail=detail, street_pts=street_pts,
                     shop_edge=shop_edge, main_edge=main_edge)

    # Entry door on another long face for non-shop residential
    if (not has_shop) and floors >= 2 and edge_lens[1][1] >= 6.5 and idx % 2 == 0:
        for i, L in edge_lens:
            if i != main_edge and L >= 6.5:
                fr_e = bh.faces[str(i)]
                uc = L * 0.5
                emit_simple_window(scene, fr_e, uc, bh.plinth_top_y + 0.10, 1.15, 2.1)
                # small door canopy slab
                try:
                    emit_face_box(scene, fr_e, uc - 0.8, uc + 0.8, bh.plinth_top_y + 2.35, bh.plinth_top_y + 2.47, 0.0, 0.75, "plinth_dark_de")
                except Exception:
                    pass
                break

    # Balconies on residential apartment buildings when detail allows and envelope clear
    balcony_ok = False
    if detail >= 1 and (not is_poly) and floors >= 3 and area >= 130 and btype in ("apartments", "residential", "mixed", "yes", "terrace") and idx % 3 != 2:
        n_stacks = 1 if detail == 1 else (2 if edge_lens[0][1] >= 13.0 else 1)
        placed = 0
        cand_faces = [main_edge] + [i for i, L in edge_lens if i != main_edge and L >= 9.0]
        for fi in cand_faces:
            if placed >= n_stacks:
                break
            fr = bh.faces[str(fi)]
            if fi == shop_edge or fr["L"] < 6.5:
                continue
            uc = fr["L"] * (0.28 if placed == 0 else 0.72)
            nfl = min(2, floors - 1)
            if add_balcony_stack(scene, bh, fr, uc, floors, floor_h, n_fl=nfl):
                placed += 1
                balcony_ok = True
        # replace one window column behind balcony? balconies stay between window bays; fine

    add_roof_clutter(scene, bh, idx + global_idx, detail=detail)
    return bh


def bh_span(fp, idx):
    """Edge length of fp[idx]."""
    a = fp[idx]
    b = fp[(idx + 1) % len(fp)]
    return math.hypot(b[0] - a[0], b[1] - a[1])


# ---------------------------------------------------------------------------
# Named landmark bespoke builders
# ---------------------------------------------------------------------------

def _landmark_base_details(scene, bh, idx, fa, detail=2, sign_edges=(), frame_mat="DarkMetalFrameDE", wall_extra=True):
    """Windows + roof clutter shared by named wings."""
    decorate_windows(scene, bh, idx, detail=detail, street_pts=None)
    add_roof_clutter(scene, bh, idx, detail=detail)


def _glass_grid(scene, fr, u0, u1, y0, y1, frame_mat, nx=None, ny=1, frame_w=0.07, glass_mat="THA7WindowAtlasDE"):
    """Curtain-wall glazing grid on facade frame: glass backing + mullions (cheap)."""
    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.05, glass_mat, uv_rect=(0.04, 0.04, 0.46, 0.96))
    if nx is None:
        nx = max(2, int(round((u1 - u0) / 2.0)))
    # perimeter frame
    emit_face_quad(scene, fr, u0, u0 + frame_w, y0, y1, 0.08, frame_mat)
    emit_face_quad(scene, fr, u1 - frame_w, u1, y0, y1, 0.08, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y0, y0 + frame_w, 0.08, frame_mat)
    emit_face_quad(scene, fr, u0, u1, y1 - frame_w, y1, 0.08, frame_mat)
    for k in range(1, nx):
        um = u0 + (u1 - u0) * k / nx
        emit_face_quad(scene, fr, um - 0.04, um + 0.04, y0 + frame_w, y1 - frame_w, 0.075, frame_mat)
    for k in range(1, ny):
        ym = y0 + (y1 - y0) * k / ny
        emit_face_quad(scene, fr, u0 + frame_w, u1 - frame_w, ym - 0.04, ym + 0.04, 0.075, frame_mat)


def _totem_sign(scene, fa, x, z, yaw, text, bg, fg, h=4.6, w=1.1, thick=0.28, flip_back=True):
    """Grounded double-sided price/name totem with fascia sign texture + steel post."""
    gy = scene.ground_y(x, z)
    # base plinth
    orb_box(scene, x, gy + 0.22, z, yaw, w * 0.5 + 0.08, thick * 0.5 + 0.08, 0.45, "plinth_dark_de")
    orb_box(scene, x, gy + h * 0.5 + 0.35, z, yaw, w * 0.5, thick * 0.5, h, "plinth_dark_de")
    try:
        key = scene.mat_bank.make_shop_sign_tex(text, bg_rgb=bg, fg_rgb=fg)
    except Exception:
        return
    ca, sa = math.cos(yaw), math.sin(yaw)
    nx, nz = -sa, ca
    for sgn in (1.0, -1.0):
        if sgn < 0 and not flip_back:
            continue
        cx = x + nx * sgn * (thick * 0.5 + 0.012)
        cz = z + nz * sgn * (thick * 0.5 + 0.012)
        tx, tz = ca * sgn, sa * sgn
        hw = w * 0.5 - 0.05
        y_top_panel = gy + h + 0.30
        # Cycle 4b: brand logo occupies upper 1.15 m band (readable aspect), price board below.
        y0 = y_top_panel - 1.15
        y1 = y_top_panel - 0.06
        p0 = (cx - tx * hw, y0, cz - tz * hw)
        p1 = (cx + tx * hw, y0, cz + tz * hw)
        p2 = (cx + tx * hw, y1, cz + tz * hw)
        p3 = (cx - tx * hw, y1, cz - tz * hw)
        emit_poly_w(scene, [p0, p1, p2, p3], key, want_world=(nx * sgn, 0.0, nz * sgn), uv_rect=(0.0, 0.0, 1.0, 1.0))
        # three price-line strips on the lower board (white/yellow)
        for kp in range(3):
            yp0 = y_top_panel - 1.52 - kp * 0.42
            yp1 = yp0 + 0.22
            pm = "WhiteFrameDE" if kp != 1 else "KS031PlayYellowDE"
            q0 = (cx - tx * (hw - 0.10), yp0, cz - tz * (hw - 0.10))
            q1 = (cx + tx * (hw - 0.10), yp0, cz + tz * (hw - 0.10))
            q2 = (cx + tx * (hw - 0.10), yp1, cz + tz * (hw - 0.10))
            q3 = (cx - tx * (hw - 0.10), yp1, cz - tz * (hw - 0.10))
            emit_poly_w(scene, [q0, q1, q2, q3], pm, want_world=(nx * sgn, 0.0, nz * sgn))


def _flagpole(scene, x, z, h=6.5, flag_mat="KS031PlayRedDE"):
    gy = scene.ground_y(x, z)
    lp = scene.to_local(x, gy - 0.3, z)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + h + 0.3, 0.055, "GalvSteelDE", segs=8, cap_top=True)
    top = gy + h
    p0 = (x, top - 0.05, z)
    p1 = (x + 1.25, top - 0.22, z + 0.25)
    p2 = (x + 1.25, top - 1.0, z + 0.25)
    p3 = (x, top - 0.92, z)
    emit_poly_w(scene, [p0, p1, p2, p3], flag_mat, want_world=(0.0, 0.3, 1.0))
    emit_poly_w(scene, [p0, p1, p2, p3], flag_mat, want_world=(0.0, 0.3, -1.0))


def build_named_landmark(scene, fa, bld, idx, block_id, street_pts, detail=2, global_idx=0):
    """Bespoke multi-wing / distinctive landmark builders. Returns True if handled."""
    bid = bld.get("id") or ""
    nm = (bld.get("name") or "").strip()
    if bid == "Building_DEHE06180000tlYE" or bid == "Building_DEHE06180000tm0P":
        return True  # church handled separately; tm0P is duplicate polygon of tm0I

    if bid == "way/205764321":  # Kita Kohlestiftchen
        poly = ensure_ccw(clean_poly(clip_rect(bld["polygon_world"], BBOX[0], BBOX[1], BBOX[2], BBOX[3]), 0.25, 12))
        if env_poly_clear(fa, poly, 0.14, 0.36):
            bh = make_bld(scene, poly, 3, 3.0, "flat", "roof_metal_de", "PlasterOchreDE", f"{block_id}_kita", collider=True)
            fr_e = bh.faces[str(pick_street_edge(bh, street_pts))]
            _glass_grid(scene, fr_e, 1.2, fr_e["L"] - 1.2, bh.plinth_top_y + 0.55, bh.plinth_top_y + 2.55, "WhiteFrameDE", nx=5, ny=1)
            fr2 = bh.faces[str((pick_street_edge(bh, street_pts) + 1) % bh.n_edges)]
            _glass_grid(scene, fr2, 1.0, fr2["L"] - 1.0, bh.plinth_top_y + 0.55, bh.plinth_top_y + 2.55, "WhiteFrameDE", nx=3, ny=1)
            # upper floors windows
            decorate_windows(scene, bh, idx, detail=1)
            # colorful facade accent panels + name sign
            emit_face_box(scene, fr_e, 0.8, 3.0, bh.eave_y - 0.85, bh.eave_y - 0.15, 0.0, 0.12, "KS031PlayRedDE")
            emit_face_box(scene, fr_e, 3.3, 5.0, bh.eave_y - 0.85, bh.eave_y - 0.15, 0.0, 0.12, "KS031PlayBlueDE")
            emit_face_box(scene, fr_e, 5.3, 7.0, bh.eave_y - 0.85, bh.eave_y - 0.15, 0.0, 0.12, "KS031PlayYellowDE")
            # entrance canopy
            try:
                emit_face_box(scene, fr_e, fr_e["L"] * 0.5 - 1.4, fr_e["L"] * 0.5 + 1.4, bh.plinth_top_y + 2.72, bh.plinth_top_y + 2.86, 0.0, 1.25, "KS031PlayBlueDE")
            except Exception:
                pass
            add_roof_clutter(scene, bh, idx, detail=1)
        return True

    if bid == "Building_DEHE06180000tlOR":  # Landkreis Kassel Aussenstelle
        wings = [
            (rect_from_bounds(3500.8, 3534.4, -6264.4, -6214.4), 5, 3.15, "ConcreteLightDE", 7.2, "LANDKREIS KASSEL"),
            (rect_from_bounds(3511.4, 3536.6, -6214.4, -6199.0), 5, 3.15, "plaster_grey_de", 5.0, None),
            (rect_from_bounds(3500.8, 3519.0, -6233.0, -6199.0), 5, 3.15, "ConcreteLightDE", 5.0, None),
        ]
        for wi, (fp, floors, fh, wm, plinth, signtxt) in enumerate(wings):
            if not env_poly_clear(fa, fp, 0.14, 0.36):
                continue
            bh = make_bld(scene, fp, floors, fh, "flat", "roof_metal_de", wm, f"{block_id}_lk{wi}", plinth_h=0.65)
            decorate_windows(scene, bh, idx + wi * 3, detail=(2 if wi == 0 else 1), street_pts=street_pts)
            if wi == 0:
                # East face (x=3534.4) faces Kohlenstr) -> glazed stair tower + big fascia sign
                ei_e = None
                best = 1e9
                for fi in range(bh.n_edges):
                    fr = bh.faces[str(fi)]
                    if abs(fr["nx"] - 1.0) < 0.35 and abs(fr["nz"]) < 0.35:
                        ei_e = fi
                fr_e = bh.faces[str(ei_e if ei_e is not None else 0)]
                # vertical glazed stair bay
                u0 = fr_e["L"] * 0.28
                _glass_grid(scene, fr_e, u0, u0 + 3.2, bh.plinth_top_y + 0.4, bh.eave_y - 0.6, "DarkMetalFrameDE", nx=2, ny=5, frame_w=0.08)
                try:
                    key = scene.mat_bank.make_shop_sign_tex("LANDKREIS KASSEL", bg_rgb=(22, 48, 92), fg_rgb=(245, 245, 240))
                    emit_face_quad(scene, fr_e, u0 + 3.8, min(fr_e["L"] - 0.8, u0 + 11.4), bh.plinth_top_y + 3.25, bh.plinth_top_y + 4.1, 0.10, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                except Exception:
                    pass
                emit_face_box(scene, fr_e, u0 + 3.7, min(fr_e["L"] - 0.7, u0 + 11.5), bh.plinth_top_y + 3.18, bh.plinth_top_y + 4.17, -0.02, 0.085, "DarkMetalFrameDE")
                # entrance canopy above door
                try:
                    emit_face_box(scene, fr_e, u0 - 0.3, u0 + 3.5, bh.plinth_top_y + 2.75, bh.plinth_top_y + 2.92, 0.0, 1.55, "DarkMetalFrameDE")
                    _glass_grid(scene, fr_e, u0, u0 + 3.2, bh.plinth_top_y + 0.15, bh.plinth_top_y + 2.6, "DarkMetalFrameDE", nx=2, ny=1, frame_w=0.08)
                except Exception:
                    pass
                add_roof_clutter(scene, bh, idx, detail=2)
            else:
                add_roof_clutter(scene, bh, idx + wi, detail=1)
            # wing floor heights already target 16.7 total: 0.65 + 5*3.15 + 0.71 = 17.1
        return True

    if bid == "way/160425031":  # Esso station (trimmed shop wing + canopy + pumps + totem)
        fp = rect_from_bounds(3625.8, 3629.3, -6157.2, -6152.4)
        if env_poly_clear(fa, fp, 0.13, 0.30):
            gy = scene.ground_y(3627.4, -6154.8)
            bh = make_bld(scene, fp, 1, 4.1, "flat", "roof_metal_de", "ConcreteLightDE", f"{block_id}_esso", plinth_h=0.35)
            fr_e = bh.faces[str(pick_street_edge(bh, street_pts))]
            _glass_grid(scene, fr_e, 0.6, fr_e["L"] - 0.6, bh.plinth_top_y + 0.4, bh.plinth_top_y + 2.35, "DarkMetalFrameDE", nx=2, ny=1)
            try:
                key = scene.mat_bank.make_shop_sign_tex("ESSO", bg_rgb=(6, 64, 148), fg_rgb=(250, 250, 250))
                emit_face_quad(scene, fr_e, 0.5, fr_e["L"] - 0.5, bh.plinth_top_y + 2.55, bh.plinth_top_y + 3.30, 0.09, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            except Exception:
                pass
            # red/white fascia stripe band
            emit_face_box(scene, fr_e, 0.0, fr_e["L"], bh.eave_y + 0.58, bh.eave_y + 0.80, 0.10, 0.16, "RedSteelDE")
            add_roof_clutter(scene, bh, idx, detail=1)
            # canopy on 2 columns on the clear west strip (x 3625.6..3628.5, z -6150..-6141)
            cols = [(3626.4, -6148.5), (3626.4, -6141.8)]
            col_ok = all(pts_free(scene, fa, [(x, z), (x + 0.5, z), (x, z + 0.5), (x - 0.5, z)], 0.22, 0.15) for x, z in cols)
            ccn = (3626.35, -6145.0)
            can_pts = []
            for ddx in (-1.25, 0.0, 1.25):
                for ddz in (-3.7, -1.8, 0.0, 1.8, 3.7):
                    can_pts.append((ccn[0] + ddx, ccn[1] + ddz))
            col_ok = col_ok and pts_free(scene, fa, can_pts, 0.12, 0.10)
            if col_ok:
                gy_c = scene.ground_y(3626.4, -6145.0)
                top_y = gy_c + 4.65
                for cx_, cz_ in cols:
                    lp = scene.to_local(cx_, gy_c - 0.3, cz_)
                    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 5.0, 0.11, "GalvSteelDE", segs=8, cap_top=True)
                # canopy slab 2.5 x 7.4 m with red fascia edge (guarded off asphalt strip)
                orb_box(scene, ccn[0], top_y + 0.16, ccn[1], 0.0, 1.25, 3.70, 0.32, "plaster_cream_de")
                orb_box(scene, ccn[0], top_y + 0.16, ccn[1], 0.0, 1.29, 3.74, 0.20, "RedSteelDE")
                # 2 fuel pump islands under canopy (off strip)
                for pz in (-6147.4, -6142.9):
                    orb_box(scene, 3626.25, gy_c + 0.55, pz, 0.0, 0.36, 0.28, 1.10, "plaster_cream_de")
                    orb_box(scene, 3626.25, gy_c + 1.18, pz, 0.0, 0.40, 0.32, 0.10, "RedSteelDE")
            # price totem at corner clear spot
            for tx, tz in ((3626.1, -6159.2), (3625.9, -6139.6), (3633.6, -6159.8)):
                if pts_free(scene, fa, [(tx, tz), (tx + 0.7, tz), (tx - 0.7, tz), (tx, tz + 0.5), (tx, tz - 0.5)], 0.3, 0.2):
                    _totem_sign(scene, fa, tx, tz, math.radians(90.0), "ESSO", (6, 64, 148), (250, 250, 250), h=4.4, w=1.2)
                    break
        return True

    if bid == "way/160425040":  # Tapetenpassage
        poly = ensure_ccw(clean_poly(clip_rect(bld["polygon_world"], BBOX[0], BBOX[1], BBOX[2], BBOX[3]), 0.25, 12))
        fp, meth, cok = resolve_footprint(fa, poly, pitched=False, max_pts=12)
        if fp is None:
            return True
        bh = make_bld(scene, fp, 1, 3.7, "flat", "roof_metal_de", "plaster_warm_de", f"{block_id}_tapete", plinth_h=0.45, collider=cok)
        # long glazing bands on the two long faces + big signs
        lens = sorted([(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)], key=lambda t: -t[1])
        for k, (fi, L) in enumerate(lens[:2]):
            fr = bh.faces[str(fi)]
            if L < 5.0:
                continue
            _glass_grid(scene, fr, 0.9, L - 0.9, bh.plinth_top_y + 0.35, bh.plinth_top_y + 2.35, "WhiteFrameDE", nx=max(2, int(L / 2.4)), ny=1)
            try:
                key = scene.mat_bank.make_shop_sign_tex("TAPETENPASSAGE", bg_rgb=(124, 32, 56), fg_rgb=(250, 242, 230))
                emit_face_quad(scene, fr, 0.8, min(L - 0.8, 11.5), bh.plinth_top_y + 2.62, bh.plinth_top_y + 3.34, 0.09, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                emit_face_box(scene, fr, 0.72, min(L - 0.72, 11.58), bh.plinth_top_y + 2.55, bh.plinth_top_y + 3.41, -0.02, 0.075, "KS031ChurchDarkTrim")
            except Exception:
                pass
            # fabric awning strip over glazing
            awn_mat = "KS031AwnRedDE" if k == 0 else "KS031AwnCreamDE"
            pts = []
            for u in (1.0, L * 0.5, L - 1.0):
                w1 = fpt(fr, u, bh.plinth_top_y + 2.45, 1.15)
                pts.append((w1[0], w1[2]))
            ign = bh.collision.get("id") if getattr(bh, "collision", None) else None
            if pts_free(scene, fa, pts, 0.26, 0.16, ign):
                emit_poly_w(scene, [fpt(fr, 1.0, bh.plinth_top_y + 2.48, 0.10), fpt(fr, L - 1.0, bh.plinth_top_y + 2.48, 0.10),
                                    fpt(fr, L - 1.0, bh.plinth_top_y + 2.12, 1.12), fpt(fr, 1.0, bh.plinth_top_y + 2.12, 1.12)],
                            awn_mat, want_world=(fr["nx"] * 0.3, 1.0, fr["nz"] * 0.3))
        # roof skylights
        cx, cz = poly_centroid(fp)
        for off in (-6.0, 0.0, 6.0):
            add_world_box(scene, cx + off - 1.6, bh.eave_y + 0.50, cz - 0.8, cx + off + 1.6, bh.eave_y + 0.72, cz + 0.8, "THA7WindowAtlasDE")
        return True

    if bid == "way/160540918":  # Autohaus Hermann
        specs = [
            (rect_from_bounds(3786.0, 3823.3, -6194.4, -6174.0), 2, 3.5, "ConcreteLightDE", ("AUTOHAUS HERMANN", (18, 28, 46), (248, 248, 244)), True),
            (rect_from_bounds(3799.6, 3813.4, -6200.6, -6195.4), 1, 4.2, "plaster_grey_de", (None, None, None), False),
            (rect_from_bounds(3778.6, 3788.6, -6228.6, -6216.0), 1, 4.3, "ConcreteLightDE", ("HERMANN SERVICE", (18, 28, 46), (248, 248, 244)), False),
        ]
        for wi, (fp, floors, fh, wm, sign, main_flag) in enumerate(specs):
            if not env_poly_clear(fa, fp, 0.14, 0.36):
                continue
            bh = make_bld(scene, fp, floors, fh, "flat", "roof_metal_de", wm, f"{block_id}_ah{wi}")
            if wi == 0:
                # Showroom curtain-wall on south face (z=-6194.4 side faces south? normal nz>0) and east face
                best_s = None
                for fi in range(bh.n_edges):
                    fr = bh.faces[str(fi)]
                    if fr["nz"] > 0.7:
                        best_s = fr
                fr0 = best_s if best_s is not None else bh.faces["0"]
                L = fr0["L"]
                _glass_grid(scene, fr0, 1.4, L - 1.4, bh.plinth_top_y + 0.5, bh.eave_y - 0.65, "GalvSteelDE", nx=max(4, int(L / 2.3)), ny=2, frame_w=0.075)
                # big sign fascia above showroom glass
                if sign[0]:
                    try:
                        key = scene.mat_bank.make_shop_sign_tex(sign[0], bg_rgb=sign[1], fg_rgb=sign[2])
                        emit_face_quad(scene, fr0, 3.0, min(L - 3.0, 15.5), bh.eave_y - 0.55, bh.eave_y + 0.22, 0.10, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                    except Exception:
                        pass
                # blue brand band along roof edge
                emit_face_box(scene, fr0, 0.0, L, bh.eave_y + 0.58, bh.eave_y + 0.76, 0.13, 0.19, "KS031PlayBlueDE")
                decorate_windows(scene, bh, idx, detail=1)
                # showroom side windows on east face
                for fi in range(bh.n_edges):
                    fr = bh.faces[str(fi)]
                    if fr["nx"] > 0.7 and fr["L"] >= 8.0:
                        _glass_grid(scene, fr, 1.2, fr["L"] - 1.2, bh.plinth_top_y + 0.6, bh.eave_y - 0.8, "GalvSteelDE", nx=4, ny=1)
            elif wi == 1:
                _glass_grid(scene, bh.faces["0"], 0.8, bh.faces["0"]["L"] - 0.8, bh.plinth_top_y + 0.4, bh.plinth_top_y + 2.9, "DarkMetalFrameDE", nx=5, ny=1)
            else:
                _glass_grid(scene, bh.faces["0"], 0.8, bh.faces["0"]["L"] - 0.8, bh.plinth_top_y + 0.4, bh.plinth_top_y + 2.7, "DarkMetalFrameDE", nx=4, ny=1)
                if sign[0]:
                    try:
                        key = scene.mat_bank.make_shop_sign_tex(sign[0], bg_rgb=sign[1], fg_rgb=sign[2])
                        fr = bh.faces["0"]
                        emit_face_quad(scene, fr, 0.6, min(fr["L"] - 0.6, 8.6), bh.plinth_top_y + 2.95, bh.plinth_top_y + 3.65, 0.09, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                    except Exception:
                        pass
            add_roof_clutter(scene, bh, idx + wi * 2, detail=(2 if wi == 0 else 1))
        # Two flagpoles along east forecourt edge & totem sign
        for fx, fz, fm in ((3827.5, -6176.5, "KS031PlayBlueDE"), (3827.5, -6182.0, "KS031PlayRedDE")):
            if pts_free(scene, fa, [(fx, fz), (fx + 0.4, fz), (fx, fz + 0.4), (fx - 0.4, fz), (fx, fz - 0.4)], 0.26, 0.2):
                _flagpole(scene, fx, fz, h=6.8, flag_mat=fm)
        for tx, tz in ((3826.8, -6191.5), (3830.5, -6192.0), (3827.0, -6171.8)):
            if pts_free(scene, fa, [(tx, tz), (tx + 0.8, tz), (tx - 0.8, tz), (tx, tz + 0.5), (tx, tz - 0.5)], 0.3, 0.2):
                _totem_sign(scene, fa, tx, tz, math.radians(90.0), "HERMANN", (18, 28, 46), (248, 248, 244), h=4.0, w=1.3)
                break
        return True

    if bid == "way/814650112":  # Starke+Reichert (Cycle 4: stepped 4-band industrial hall on 3.4m slope)
        poly = ensure_ccw(clean_poly(clip_rect(bld["polygon_world"], BBOX[0], BBOX[1], BBOX[2], BBOX[3]), 0.25, 22))
        bands = [(-6250.0, -6232.0), (-6232.0, -6210.0), (-6210.0, -6188.0), (-6188.0, -6162.0)]
        sr_built = 0
        for bi_, (bz0, bz1) in enumerate(bands):
            bp = ensure_ccw(clean_poly(clip_rect(poly, 3500.0, 4450.0, bz0, bz1), eps=0.20, max_pts=16))
            if len(bp) < 3 or poly_area(bp) < 35.0 or not env_poly_clear(fa, bp, 0.14, 0.36):
                continue
            # heights: 3 floors (3.05m) -> 10.65m total industrial hall
            bh = make_bld(scene, bp, 3, 3.05, "flat", "roof_metal_de", "ConcreteLightDE", f"{block_id}_sr{bi_}", plinth_h=0.65)
            sr_built += 1
            # glazed band + signage on west facade of each segment
            fr_w = None
            for fi in range(bh.n_edges):
                fr = bh.faces[str(fi)]
                if fr["nx"] < -0.7 and fr["L"] > 7.5:
                    fr_w = fr
                    break
            if fr_w is not None:
                Lw = fr_w["L"]
                has_west = (fr_w["nx"] < -0.7)
                if has_west:
                    gl_u0 = 0.7 if Lw < 12.0 else 1.4
                    gl_u1 = max(gl_u0 + 2.0, min(Lw - 0.7, 7.8 if Lw >= 12.0 else Lw - 0.7))
                    _glass_grid(scene, fr_w, gl_u0, gl_u1, bh.plinth_top_y + 0.6, bh.eave_y - 0.9, "DarkMetalFrameDE",
                                nx=max(1, min(3, int((gl_u1 - gl_u0) / 2.2))), ny=2, frame_w=0.08)
                if bi_ <= 1 and Lw >= 14.0:
                    try:
                        key = scene.mat_bank.make_shop_sign_tex("STARKE+REICHERT", bg_rgb=(16, 52, 110), fg_rgb=(248, 248, 246))
                        u0s = max(0.8, Lw - 18.5) if bi_ == 1 else max(0.8, Lw - 9.0)
                        if Lw - 0.8 - u0s >= 2.0:
                            emit_face_quad(scene, fr_w, u0s, Lw - 0.8, bh.eave_y - 1.05, bh.eave_y - 0.25, 0.10, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                            emit_face_box(scene, fr_w, u0s - 0.05, Lw - 0.75, bh.eave_y - 1.12, bh.eave_y - 0.18, -0.02, 0.08, "DarkMetalFrameDE")
                    except Exception:
                        pass
                # loading dock doors with horizontal slat relief, red/white safety stripes, overhead lintel & canopy trim
                # Cycle 4b: pick the primary west face: for band0 (8-edge) prefer face 7 (full 8.7m ground-level bay),
                # for band1 face 0 (22.2m full-length west face).
                if bi_ in (0, 1):
                    fr_dock = None
                    if bi_ == 0:
                        for fi_ in range(bh.n_edges):
                            fr_ = bh.faces[str(fi_)]
                            if fr_["nx"] < -0.9 and fr_["nz"] > 0.05 and fr_["L"] >= 7.5:
                                fr_dock = fr_
                                break
                    else:
                        for fi_ in range(bh.n_edges):
                            fr_ = bh.faces[str(fi_)]
                            if fr_["nx"] < -0.9 and fr_["L"] >= 14.0:
                                fr_dock = fr_
                                break
                    if fr_dock is not None and fr_dock["nx"] < -0.7:
                        fr_w = fr_dock
                        Lw = fr_w["L"]
                        if bi_ == 0:
                            du_list = (Lw * 0.5 - 1.5,)
                        else:
                            du_list = (1.8, min(6.2, Lw - 4.2)) if Lw >= 10.5 else (Lw * 0.5 - 1.5,)
                        for du in du_list:
                            if not (0.8 < du < Lw - 3.8):
                                continue
                            d_y0 = bh.plinth_top_y + 0.02
                            d_y1 = bh.plinth_top_y + 2.85
                            # steel sectional door (GarageDoorSteelDE non-emissive)
                            emit_face_quad(scene, fr_w, du + 0.06, du + 2.94, d_y0 + 0.08, d_y1 - 0.06, 0.045, "GarageDoorSteelDE")
                            # horizontal slat relief ribs (6 thin proud ribs across door)
                            for krib in range(6):
                                yr = d_y0 + 0.28 + krib * 0.44
                                emit_face_box(scene, fr_w, du + 0.08, du + 2.92, yr - 0.035, yr + 0.035, 0.045, 0.085, "DarkMetalFrameDE")
                            # yellow/black hazard chevron stripe segments at bottom + side guides
                            emit_face_box(scene, fr_w, du + 0.06, du + 2.94, d_y0 + 0.02, d_y0 + 0.11, 0.05, 0.10, "DockYellowDE")
                            # Cycle 12: alternating black/yellow hazard chevron blocks across bottom
                            for kc_ in range(6):
                                if kc_ % 2 == 1:
                                    uc_ = du + 0.14 + kc_ * 0.48
                                    emit_face_quad(scene, fr_w, uc_, uc_ + 0.24, d_y0 + 0.03, d_y0 + 0.10, 0.106, "SignalBlackDE")
                            for sgn in (-1.0, 1.0):
                                ux_ = du + 1.5 + sgn * 1.50
                                emit_face_box(scene, fr_w, ux_ - 0.07, ux_ + 0.07, d_y0, d_y1, 0.04, 0.11, "GalvSteelDE")
                            # overhead door frame + roller-box canopy trim
                            emit_face_box(scene, fr_w, du - 0.10, du + 3.10, d_y1 - 0.02, d_y1 + 0.10, 0.0, 0.15, "DarkMetalFrameDE")
                            emit_face_box(scene, fr_w, du - 0.22, du + 3.22, d_y1 + 0.12, d_y1 + 0.22, 0.0, 1.35, "GalvSteelDE")
                            emit_face_box(scene, fr_w, du - 0.22, du + 3.22, d_y1 + 0.22, d_y1 + 0.30, 0.0, 1.38, "RedSteelDE")
                            # dock door number sign (yellow plate) & safety bollards at jambs
                            emit_face_box(scene, fr_w, du + 0.90, du + 2.10, d_y1 + 0.36, d_y1 + 0.72, 0.02, 0.09, "DockYellowDE")
                            emit_face_box(scene, fr_w, du + 1.10, du + 1.90, d_y1 + 0.44, d_y1 + 0.64, 0.09, 0.105, "SignalBlackDE")
                            # Cycle 6: overhead logistics placard (blue/white/red bands) + loading-bay lamp arm
                            u_plc = du + 1.5
                            p_y0, p_y1 = d_y1 + 0.62, d_y1 + 1.15
                            emit_face_box(scene, fr_w, u_plc - 1.02, u_plc + 1.02, p_y0, p_y1, 0.02, 0.11, "WallSignBlueDE")
                            # Cycle 7: actual text glyph strip from the shared ShopSign_ATLAS
                            try:
                                k_plc = scene.mat_bank.make_shop_sign_tex("WARENEINGANG", bg_rgb=(16, 52, 110), fg_rgb=(248, 248, 246))
                                emit_face_quad(scene, fr_w, u_plc - 0.86, u_plc + 0.86, p_y0 + 0.15, p_y0 + 0.42, 0.125, k_plc,
                                               uv_rect=_SIGN_UV.get(k_plc))
                            except Exception:
                                emit_face_quad(scene, fr_w, u_plc - 0.86, u_plc + 0.36, p_y0 + 0.12, p_y0 + 0.21, 0.125, "WallSignWhiteDE")
                            emit_face_quad(scene, fr_w, u_plc - 0.86, u_plc - 0.18, p_y0 + 0.28, p_y0 + 0.37, 0.125, "WallSignRedDE")
                            # Cycle 7: door status light pod above jamb + bottom rubber seal strip
                            emit_face_box(scene, fr_w, u_plc + 1.10, u_plc + 1.34, d_y1 + 0.40, d_y1 + 0.54, 0.03, 0.10, "SignalBlackDE")
                            emit_face_quad(scene, fr_w, u_plc + 1.14, u_plc + 1.30, d_y1 + 0.44, d_y1 + 0.50, 0.108, "SignalGreenDE")
                            emit_face_quad(scene, fr_w, du - 0.05, du + 3.05, d_y0 - 0.02, d_y0 + 0.07, 0.075, "DockRubberDE")
                            emit_face_box(scene, fr_w, u_plc - 0.035, u_plc + 0.035, p_y1 + 0.02, p_y1 + 0.09, 0.0, 0.66, "GalvSteelDE")
                            emit_face_box(scene, fr_w, u_plc - 0.20, u_plc + 0.20, p_y1 - 0.03, p_y1 + 0.10, 0.42, 0.74, "SignalBlackDE")
                            emit_face_quad(scene, fr_w, u_plc - 0.15, u_plc + 0.15, p_y1 - 0.05, p_y1 - 0.015, 0.58, "BlindWarmDE")
                            ign_d = bh.collision.get("id") if getattr(bh, "collision", None) else None
                            for sgn in (-1.0, 1.0):
                                ux_ = du + 1.5 + sgn * 1.82
                                if pts_free(scene, fa, [(fpt(fr_w, ux_, bh.plinth_top_y - 0.3, dd)[0], fpt(fr_w, ux_, bh.plinth_top_y - 0.3, dd)[2]) for dd in (0.18, 0.42)], 0.16, 0.12, ign_d):
                                    emit_face_box(scene, fr_w, ux_ - 0.19, ux_ + 0.19, bh.plinth_top_y - 0.55, bh.plinth_top_y + 0.55, 0.0, 0.24, "DockRubberDE")
                                    emit_face_box(scene, fr_w, ux_ - 0.21, ux_ + 0.21, bh.plinth_top_y - 0.10, bh.plinth_top_y + 0.06, 0.04, 0.30, "DockYellowDE")
                            dpts = []
                            for uu in (du + 0.3, du + 1.5, du + 2.7):
                                for dd in (0.40, 0.85, 1.30):
                                    w_ = fpt(fr_w, uu, bh.plinth_top_y - 0.6, dd)
                                    dpts.append((w_[0], w_[2]))
                            if pts_free(scene, fa, dpts, 0.18, 0.12, ign_d):
                                add_dock_leveler(scene, fr_w, du + 1.5, bh.plinth_top_y, width=2.6, depth=2.2)
            decorate_windows(scene, bh, idx + bi_ * 3, detail=1)
            add_roof_clutter(scene, bh, idx + bi_, detail=1 if bi_ != 1 else 2)
            # rooftop skylight strips (NS-oriented) on each segment
            cx, cz = poly_centroid(bp)
            add_world_box(scene, cx - 1.1, bh.eave_y + 0.55, cz - 2.6, cx + 1.1, bh.eave_y + 0.85, cz + 2.6, "THA7WindowAtlasDE")
        # redundant fallback if bands all failed
        if sr_built == 0:
            if not env_poly_clear(fa, poly, 0.14, 0.36):
                return False
            bh = make_bld(scene, poly, 3, 3.05, "flat", "roof_metal_de", "ConcreteLightDE", f"{block_id}_sr", plinth_h=0.65)
            decorate_windows(scene, bh, idx, detail=1)
            add_roof_clutter(scene, bh, idx, detail=2)
        return True

    if bid == "way/703476092":  # Aral (Cycle 4: rotated OSM-aligned shop wings ~0.11 rad)
        specs = [
            ([(4191.8, -6330.6), (4213.5, -6331.3), (4214.5, -6322.0), (4192.3, -6321.9)],
             1, 4.3, "plaster_cream_de", "ARAL SHOP", True),
            ([(4195.2, -6314.8), (4212.0, -6316.0), (4213.0, -6301.5), (4196.8, -6300.3)],
             1, 4.1, "ConcreteLightDE", "ARAL", False),
        ]
        for wi, (fp, floors, fh, wm, txt, big) in enumerate(specs):
            fp = ensure_ccw(clean_poly(fp, eps=0.12, max_pts=6))
            if len(fp) != 4 or not env_poly_clear(fa, fp, 0.14, 0.30):
                continue
            bh = make_bld(scene, fp, floors, fh, "flat", "roof_metal_de", wm, f"{block_id}_aral{wi}", plinth_h=0.35)
            # road-facing face (north face of S wing / south face of N wing)

    # glazing on forecourt-facing face (maximize outward normal dot toward forecourt centre)
            fr_pick = None
            _fr_score = -9.0
            for fi in range(bh.n_edges):
                fr = bh.faces[str(fi)]
                if fr["L"] < 7.0:
                    continue
                mx_ = fr["p0"][0] + fr["ux"] * fr["L"] * 0.5
                mz_ = fr["p0"][1] + fr["uz"] * fr["L"] * 0.5
                dx_ = 4187.6 - mx_
                dz_ = -6308.6 - mz_
                dl_ = math.hypot(dx_, dz_) or 1.0
                sc_ = (fr["nx"] * dx_ + fr["nz"] * dz_) / dl_
                # prefer long faces and faces that look toward the pump canopy
                sc_ = sc_ + min(0.35, fr["L"] / 45.0)
                if sc_ > _fr_score:
                    _fr_score = sc_
                    fr_pick = fr
            if fr_pick is None:
                fr_pick = bh.faces["0"]
            L = fr_pick["L"]
            _glass_grid(scene, fr_pick, 0.9, L - 0.9, bh.plinth_top_y + 0.4, bh.plinth_top_y + 2.35, "DarkMetalFrameDE", nx=max(3, int(L / 2.1)), ny=1)
            try:
                key = scene.mat_bank.make_shop_sign_tex(txt, bg_rgb=(0, 72, 152), fg_rgb=(250, 250, 252))
                z0, z1 = (0.9, min(L - 0.9, 9.5)) if big else (0.9, L - 0.9)
                emit_face_quad(scene, fr_pick, z0, z1, bh.plinth_top_y + 2.55, bh.plinth_top_y + 3.30, 0.09, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            except Exception:
                pass
            # blue roof fascia trim all around
            for fi in range(bh.n_edges):
                frf = bh.faces[str(fi)]
                emit_face_box(scene, frf, 0.0, frf["L"], bh.eave_y + 0.57, bh.eave_y + 0.80, 0.10, 0.17, "KS031PlayBlueDE")
            add_roof_clutter(scene, bh, idx + wi, detail=1)
            # cantilevered white/blue canopy above shop entrance on road-facing side
            if wi == 0:
                ign = bh.collision.get("id") if getattr(bh, "collision", None) else None
                u0, u1 = L * 0.35, L * 0.65
                if face_envelope_free(scene, fa, fr_pick, u0, u1, bh.plinth_top_y + 2.80, bh.plinth_top_y + 3.05, 1.35, 0.22, 0.16, ign):
                    emit_face_box(scene, fr_pick, u0, u1, bh.plinth_top_y + 2.80, bh.plinth_top_y + 2.96, 0.0, 1.35, "plaster_cream_de")
                    emit_face_box(scene, fr_pick, u0, u1, bh.plinth_top_y + 2.96, bh.plinth_top_y + 3.06, 1.25, 1.35, "KS031PlayBlueDE")
        # price totem
        for tx, tz in ((4191.8, -6328.2), (4191.9, -6314.0), (4214.9, -6321.0), (4215.6, -6318.0), (4191.4, -6319.5)):
            if pts_free(scene, fa, [(tx, tz), (tx + 0.8, tz), (tx - 0.8, tz), (tx, tz + 0.5), (tx, tz - 0.5)], 0.3, 0.2):
                _totem_sign(scene, fa, tx, tz, math.radians(90.0), "ARAL", (0, 72, 152), (250, 250, 252), h=5.0, w=1.35)
                break
        return True

    if bid == "way/152027524":  # Jung Spedition
        fp = rect_from_bounds(3871.7, 3880.7, -6259.6, -6235.3)
        if env_poly_clear(fa, fp, 0.14, 0.36):
            bh = make_bld(scene, fp, 2, 3.55, "flat", "roof_metal_de", "plaster_grey_de", f"{block_id}_jung", plinth_h=0.65)
            fr_l = bh.faces[str(pick_street_edge(bh, street_pts))]
            _glass_grid(scene, fr_l, 0.8, fr_l["L"] - 0.8, bh.plinth_top_y + 1.5, bh.plinth_top_y + 3.3, "DarkMetalFrameDE", nx=3, ny=1)
            # roller loading doors ground level
            for du in (1.2, 4.8):
                if du + 2.8 < fr_l["L"] - 0.8:
                    emit_face_quad(scene, fr_l, du, du + 2.8, bh.plinth_top_y + 0.02, bh.plinth_top_y + 2.85, 0.06, "KS031SpireCopper")
            try:
                key = scene.mat_bank.make_shop_sign_tex("JUNG SPEDITION", bg_rgb=(40, 48, 58), fg_rgb=(246, 244, 236))
                emit_face_quad(scene, fr_l, 0.8, fr_l["L"] - 0.8, bh.eave_y - 0.75, bh.eave_y - 0.10, 0.09, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            except Exception:
                pass
            add_roof_clutter(scene, bh, idx, detail=2)
        return True

    if bid == "way/163994567":  # Betz Grabmale
        fp = rect_from_bounds(4071.0, 4078.7, -6065.8, -6052.8)
        if env_poly_clear(fa, fp, 0.14, 0.36):
            bh = make_bld(scene, fp, 1, 3.5, "flat", "roof_slate_de", "SandstoneBuffDE", f"{block_id}_betz", plinth_h=0.45)
            fr_f = bh.faces[str(pick_street_edge(bh, street_pts))]
            _glass_grid(scene, fr_f, 0.8, fr_f["L"] - 0.8, bh.plinth_top_y + 0.45, bh.plinth_top_y + 2.4, "DarkMetalFrameDE", nx=3, ny=1)
            try:
                key = scene.mat_bank.make_shop_sign_tex("BETZ GRABMALE", bg_rgb=(52, 52, 50), fg_rgb=(236, 226, 198))
                emit_face_quad(scene, fr_f, 0.6, fr_f["L"] - 0.6, bh.plinth_top_y + 2.55, bh.plinth_top_y + 3.25, 0.09, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            except Exception:
                pass
            # stone display slabs in front yard (grounded, off asphalt)
            gy = bh.ground_y_min
            for dx, dz, hm, mat in [(2.0, -6200.0, 1.6, "SandstoneBuffDE"), (3.4, -6200.4, 1.1, "KS031ChurchStone"), (4.8, -6200.0, 1.8, "granite_de")]:
                pass
            for sx, sz, hm in ((4072.0, -6068.0, 1.6), (4075.0, -6068.3, 1.1), (4078.0, -6068.0, 1.8)):
                if pts_free(scene, fa, [(sx, sz), (sx + 0.5, sz), (sx - 0.5, sz), (sx, sz + 0.4), (sx, sz - 0.4)], 0.2, 0.1, bh.collision.get("id")):
                    gy_s = scene.ground_y(sx, sz)
                    add_world_box(scene, sx - 0.38, gy_s - 0.25, sz - 0.16, sx + 0.38, gy_s + hm, sz + 0.16, "SandstoneBuffDE")
        return True

    if bid == "Building_DEHE06180000tmzq":  # Friedhofsverwaltung
        fp = rect_from_bounds(4331.8, 4339.2, -6141.3, -6128.0)
        if env_poly_clear(fa, fp, 0.14, 0.42):
            bh = make_bld(scene, fp, 2, 3.15, "hip", "roof_clay_de", "plaster_cream_de", f"{block_id}_friedh", plinth_h=0.65)
            fr_f = bh.faces[str(pick_street_edge(bh, street_pts))]
            add_fast_shopfront(scene, bh, fr_f, 2, 3.15, "FRIEDHOFSVERWALTUNG", bg=(30, 58, 44), fg=(246, 244, 232),
                               frame_mat="DarkMetalFrameDE", awning_mat=None, margin=0.55)
            decorate_windows(scene, bh, idx, detail=2, street_pts=street_pts, skip_faces=(pick_street_edge(bh, street_pts),))
            # small entrance porch roof
            try:
                emit_face_box(scene, fr_f, fr_f["L"] * 0.5 - 0.9, fr_f["L"] * 0.5 + 0.9, bh.plinth_top_y + 2.6, bh.plinth_top_y + 2.74, 0.0, 0.9, "roof_clay_de")
            except Exception:
                pass
            add_chimney(scene, bh, idx)
        return True

    if bid in ("way/182560933", "way/163994386"):  # Froebelseminar schools
        if bid == "way/182560933":
            wis = [
                (rect_from_bounds(4241.2, 4264.2, -6022.4, -6001.4), 3, 3.1, "plaster_cream_de", True),
                (rect_from_bounds(4238.4, 4253.2, -6001.2, -5956.2), 3, 3.1, "ConcreteLightDE", False),
                (rect_from_bounds(4256.0, 4290.8, -5996.8, -5981.4), 3, 3.1, "plaster_cream_de", False),
                (rect_from_bounds(4253.0, 4257.5, -5977.0, -5968.5), 2, 3.1, "ConcreteLightDE", False),
            ]
        else:
            wis = [
                (rect_from_bounds(4273.8, 4288.4, -5958.4, -5948.4), 3, 3.1, "plaster_warm_de", False),
                (rect_from_bounds(4293.8, 4305.4, -5993.4, -5947.4), 3, 3.1, "ConcreteLightDE", True),
            ]
        first = True
        for wi, (fp, floors, fh, wm, big) in enumerate(wis):
            if not env_poly_clear(fa, fp, 0.14, 0.36):
                continue
            bh = make_bld(scene, fp, floors, fh, "flat", "roof_metal_de", wm, f"{block_id}_frob{bid[-4:]}_{wi}")
            # ribbon classroom windows on every long face
            for fi in range(bh.n_edges):
                fr = bh.faces[str(fi)]
                if fr["L"] < 7.0:
                    continue
                for fl in range(floors):
                    y0 = bh.plinth_top_y + fl * fh + 0.95
                    y1 = min(y0 + 1.42, bh.eave_y - 0.25)
                    if y1 - y0 < 0.7:
                        continue
                    u0, u1 = 1.0, fr["L"] - 1.0
                    emit_face_quad(scene, fr, u0, u1, y0, y1, 0.035, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.46, 0.96))
                    n_m = max(2, int(round((u1 - u0) / 2.2)))
                    for k in range(n_m + 1):
                        um = u0 + (u1 - u0) * k / n_m
                        emit_face_quad(scene, fr, um - 0.05, um + 0.05, y0, y1, 0.065, "WhiteFrameDE")
                    emit_face_quad(scene, fr, u0, u1, y0, y0 + 0.08, 0.065, "WhiteFrameDE")
                    emit_face_quad(scene, fr, u0, u1, y1 - 0.08, y1, 0.065, "WhiteFrameDE")
            if big and first:
                # main sign on prominent face
                fr_s = bh.faces[str(pick_street_edge(bh, street_pts))]
                try:
                    key = scene.mat_bank.make_shop_sign_tex("FROEBELSEMINAR", bg_rgb=(38, 66, 54), fg_rgb=(246, 244, 232))
                    emit_face_quad(scene, fr_s, max(1.0, fr_s["L"] * 0.5 - 5.5), min(fr_s["L"] - 1.0, fr_s["L"] * 0.5 + 5.5),
                                   bh.plinth_top_y + 3.15, bh.plinth_top_y + 3.95, 0.10, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                    emit_face_box(scene, fr_s, max(0.92, fr_s["L"] * 0.5 - 5.6), min(fr_s["L"] - 0.92, fr_s["L"] * 0.5 + 5.6),
                                  bh.plinth_top_y + 3.08, bh.plinth_top_y + 4.02, -0.02, 0.085, "DarkMetalFrameDE")
                except Exception:
                    pass
                first = False
            add_roof_clutter(scene, bh, idx + wi, detail=1)
        return True

    if bid == "way/243512331":  # Lidl supermarket (Cycle 4: true 8-vert OSM step-in footprint, PV banks, rooflights)
        fp = ensure_ccw(clean_poly([(3931.2, -6265.0), (3931.2, -6262.0), (3930.5, -6241.9), (3925.5, -6242.1),
                                    (3924.0, -6197.1), (3889.4, -6198.2), (3891.6, -6266.3), (3926.2, -6265.2)], eps=0.12, max_pts=12))
        if len(fp) < 4 or not env_poly_clear(fa, fp, 0.14, 0.34):
            fp = rect_from_bounds(3890.2, 3930.8, -6265.8, -6197.6)
            if not env_poly_clear(fa, fp, 0.14, 0.34):
                return False
        bh = make_bld(scene, fp, 1, 2.9, "flat", "roof_metal_de", "ConcreteLightDE", f"{block_id}_lidl", plinth_h=0.45)
        fr_s = None
        for fi in range(bh.n_edges):
            fr = bh.faces[str(fi)]
            if fr["nz"] > 0.7 and fr["L"] > 20.0:
                fr_s = fr
                break
        if fr_s is None:
            fr_s = bh.faces[str(pick_street_edge(bh, street_pts))]
        L = fr_s["L"]
        # South storefront glazing + entrance doors
        _glass_grid(scene, fr_s, L * 0.14, L * 0.50, bh.plinth_top_y + 0.14, bh.plinth_top_y + 2.45, "DarkMetalFrameDE", nx=6, ny=1)
        _glass_grid(scene, fr_s, L * 0.58, L * 0.84, bh.plinth_top_y + 0.14, bh.plinth_top_y + 2.45, "DarkMetalFrameDE", nx=4, ny=1)
        _glass_grid(scene, fr_s, L * 0.30, L * 0.42, bh.plinth_top_y + 0.02, bh.plinth_top_y + 2.30, "GalvSteelDE", nx=2, ny=1)
        # LIDL brand banding along south + west + east parapets
        for fi in range(bh.n_edges):
            fr = bh.faces[str(fi)]
            if fr["L"] < 8.0:
                continue
            Lf = fr["L"]
            emit_face_box(scene, fr, 0.0, Lf, bh.eave_y + 0.36, bh.eave_y + 0.56, 0.10, 0.19, "KS031PlayBlueDE")
            emit_face_box(scene, fr, 0.0, Lf, bh.eave_y + 0.20, bh.eave_y + 0.36, 0.10, 0.19, "KS031PlayYellowDE")
            emit_face_box(scene, fr, 0.0, Lf, bh.eave_y + 0.10, bh.eave_y + 0.20, 0.10, 0.19, "RedSteelDE")
        try:
            key = scene.mat_bank.make_shop_sign_tex("LIDL", bg_rgb=(250, 225, 10), fg_rgb=(18, 66, 158))
            emit_face_quad(scene, fr_s, L * 0.56, L * 0.78, bh.plinth_top_y + 2.52, bh.plinth_top_y + 3.30, 0.10, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
            emit_face_box(scene, fr_s, L * 0.555, L * 0.785, bh.plinth_top_y + 2.44, bh.plinth_top_y + 3.38, -0.02, 0.085, "DarkMetalFrameDE")
            # West + north LIDL signs
            for fi in range(bh.n_edges):
                fr = bh.faces[str(fi)]
                if (fr["nx"] < -0.7 and fr["L"] > 40.0) or (fr["nz"] < -0.7 and fr["L"] > 22.0):
                    emit_face_quad(scene, fr, fr["L"] * 0.36, fr["L"] * 0.62, bh.plinth_top_y + 2.35, bh.plinth_top_y + 3.15, 0.10, key, uv_rect=(0.0, 0.0, 1.0, 1.0))
                    emit_face_box(scene, fr, fr["L"] * 0.353, fr["L"] * 0.627, bh.plinth_top_y + 2.27, bh.plinth_top_y + 3.23, -0.02, 0.085, "DarkMetalFrameDE")
                    emit_face_quad(scene, fr, fr["L"] * 0.08, fr["L"] * 0.30, bh.plinth_top_y + 0.14, bh.plinth_top_y + 2.42, 0.05, "THA7WindowAtlasDE", uv_rect=(0.04, 0.04, 0.46, 0.96))
                elif fr["nx"] > 0.7 and fr["L"] > 15.0:
                    # Cycle 14: framed high strip window (aluminium head/sill + vertical mullions)
                    # instead of a bare dark glazing band that read as a black slab in close views.
                    sw_u0, sw_u1 = 2.0, fr["L"] - 2.0
                    sy0, sy1 = bh.plinth_top_y + 2.12, bh.plinth_top_y + 2.60
                    emit_face_quad(scene, fr, sw_u0, sw_u1, sy0, sy1, 0.07, "THA7WindowAtlasDE",
                                   uv_rect=(0.52, 0.05, 0.95, 0.95))
                    emit_face_box(scene, fr, sw_u0, sw_u1, sy1 - 0.01, sy1 + 0.07, 0.04, 0.13, "WhiteFrameDE")
                    emit_face_quad(scene, fr, sw_u0, sw_u1, sy0 - 0.07, sy0 + 0.01, 0.12, "WhiteFrameDE")
                    n_mul = max(2, int((sw_u1 - sw_u0) / 6.2))
                    for km in range(n_mul + 1):
                        um = sw_u0 + (sw_u1 - sw_u0) * km / float(n_mul)
                        emit_face_box(scene, fr, um - 0.05, um + 0.05, sy0, sy1, 0.055, 0.115, "WhiteFrameDE")
                    # east-wall LIDL fascia wordmark near north corner above the glazing strip
                    k_e = scene.mat_bank.make_shop_sign_tex("LIDL", bg_rgb=(250, 225, 10), fg_rgb=(18, 66, 158))
                    emit_face_quad(scene, fr, fr["L"] - 8.6, fr["L"] - 3.0, bh.plinth_top_y + 2.74, bh.plinth_top_y + 3.30, 0.085, k_e,
                                   uv_rect=(0.0, 0.0, 1.0, 1.0))
        except Exception:
            pass
        # Entrance canopy on south face (white/blue)
        try:
            u0c, u1c = L * 0.29, L * 0.44
            emit_face_box(scene, fr_s, u0c, u1c, bh.plinth_top_y + 2.36, bh.plinth_top_y + 2.52, 0.0, 1.35, "WhiteFrameDE")
            emit_face_box(scene, fr_s, u0c, u1c, bh.plinth_top_y + 2.52, bh.plinth_top_y + 2.62, 1.25, 1.35, "KS031PlayBlueDE")
        except Exception:
            pass
        # East loading-dock doors with sectional steel slats + bumpers + levelers
        for fi in range(bh.n_edges):
            fr = bh.faces[str(fi)]
            if fr["L"] < 14.0:
                continue
            if fr["nx"] > 0.7:
                Ld = fr["L"]
                du_list = (Ld * 0.16, Ld * 0.38, Ld * 0.62) if Ld > 35.0 else (Ld * 0.28, Ld * 0.62)
                for du in du_list:
                    if not (1.0 < du < Ld - 4.0):
                        continue
                    d_y0 = bh.plinth_top_y + 0.02
                    d_y1 = bh.plinth_top_y + 2.68
                    emit_face_quad(scene, fr, du + 0.05, du + 2.95, d_y0 + 0.08, d_y1 - 0.05, 0.045, "GarageDoorSteelDE")
                    for krib in range(5):
                        yr = d_y0 + 0.30 + krib * 0.46
                        emit_face_box(scene, fr, du + 0.08, du + 2.92, yr - 0.032, yr + 0.032, 0.045, 0.08, "DarkMetalFrameDE")
                    emit_face_box(scene, fr, du - 0.08, du + 3.08, d_y1 - 0.02, d_y1 + 0.10, 0.0, 0.15, "DarkMetalFrameDE")
                    emit_face_box(scene, fr, du - 0.18, du + 3.18, d_y1 + 0.12, d_y1 + 0.22, 0.0, 0.95, "GalvSteelDE")
                    # Cycle 6: yellow hazard strip + galvanised side guides + overhead placard + lamp arm
                    emit_face_box(scene, fr, du + 0.05, du + 2.95, d_y0 + 0.02, d_y0 + 0.11, 0.05, 0.10, "DockYellowDE")
                    for sgn in (-1.0, 1.0):
                        ux_g = du + 1.5 + sgn * 1.55
                        emit_face_quad(scene, fr, ux_g - 0.06, ux_g + 0.06, d_y0, d_y1, 0.10, "GalvSteelDE")
                    u_plc = du + 1.5
                    p_y0, p_y1 = d_y1 + 0.38, d_y1 + 0.88
                    emit_face_box(scene, fr, u_plc - 0.96, u_plc + 0.96, p_y0, p_y1, 0.02, 0.11, "KS031PlayBlueDE")
                    try:
                        k_plc2 = scene.mat_bank.make_shop_sign_tex("ANLIEFERUNG", bg_rgb=(250, 225, 10), fg_rgb=(18, 66, 158))
                        emit_face_quad(scene, fr, u_plc - 0.82, u_plc + 0.82, p_y0 + 0.16, p_y0 + 0.42, 0.125, k_plc2,
                                       uv_rect=_SIGN_UV.get(k_plc2))
                    except Exception:
                        emit_face_quad(scene, fr, u_plc - 0.82, u_plc + 0.28, p_y0 + 0.27, p_y0 + 0.36, 0.125, "WallSignWhiteDE")
                    emit_face_quad(scene, fr, u_plc - 0.82, u_plc + 0.82, p_y0 + 0.11, p_y0 + 0.19, 0.125, "KS031PlayYellowDE")
                    # Cycle 7: door status light pod + bottom rubber weather-seal strip
                    emit_face_box(scene, fr, u_plc + 1.16, u_plc + 1.40, d_y1 + 0.38, d_y1 + 0.52, 0.03, 0.10, "SignalBlackDE")
                    emit_face_quad(scene, fr, u_plc + 1.20, u_plc + 1.36, d_y1 + 0.42, d_y1 + 0.48, 0.108, "SignalGreenDE")
                    emit_face_quad(scene, fr, du + 0.02, du + 2.98, d_y0 - 0.02, d_y0 + 0.07, 0.075, "DockRubberDE")
                    # Cycle 8: alternating yellow/black hazard chevron segments across door bottom
                    for kc_ in range(6):
                        if kc_ % 2 == 0:
                            uc_ = du + 0.14 + kc_ * 0.48
                            emit_face_quad(scene, fr, uc_, uc_ + 0.24, d_y0 + 0.11, d_y0 + 0.26, 0.052, "DockYellowDE")
                    emit_face_box(scene, fr, u_plc - 0.035, u_plc + 0.035, p_y1 + 0.02, p_y1 + 0.09, 0.0, 0.62, "GalvSteelDE")
                    emit_face_box(scene, fr, u_plc - 0.20, u_plc + 0.20, p_y1 - 0.03, p_y1 + 0.10, 0.38, 0.70, "SignalBlackDE")
                    emit_face_quad(scene, fr, u_plc - 0.15, u_plc + 0.15, p_y1 - 0.05, p_y1 - 0.015, 0.54, "BlindWarmDE")
                    ign_d = bh.collision.get("id") if getattr(bh, "collision", None) else None
                    for sgn in (-1.0, 1.0):
                        ux = du + 1.5 + sgn * 1.62
                        if pts_free(scene, fa, [(fpt(fr, ux, bh.plinth_top_y - 0.3, dd)[0], fpt(fr, ux, bh.plinth_top_y - 0.3, dd)[2]) for dd in (0.2, 0.36)], 0.18, 0.12, ign_d):
                            emit_face_box(scene, fr, ux - 0.16, ux + 0.16, bh.plinth_top_y - 0.75, bh.plinth_top_y + 0.15, 0.02, 0.28, "DockRubberDE")
                            emit_face_box(scene, fr, ux - 0.18, ux + 0.18, bh.plinth_top_y - 0.36, bh.plinth_top_y - 0.18, 0.06, 0.34, "DockYellowDE")
                    dpts = []
                    for uu in (du + 0.2, du + 1.5, du + 2.8):
                        for dd in (0.30, 0.65, 1.0):
                            w_ = fpt(fr, uu, bh.plinth_top_y - 0.6, dd)
                            dpts.append((w_[0], w_[2]))
                    if pts_free(scene, fa, dpts, 0.16, 0.12, ign_d):
                        add_dock_leveler(scene, fr, du + 1.5, bh.plinth_top_y, width=2.6, depth=1.8)
        # Roof deck detail: white EPDM bay on NE wing, solar PV banks, rooflights, HVAC, parapet tubes
        cx_, cz_ = poly_centroid(fp)
        dy = bh.eave_y + 0.165
        ez = bh.eave_y + 0.55
        # white roof membrane strip over NE bay (visible as pale strip in DOP20)
        add_world_box(scene, 3924.0, dy - 0.005, -6264.4, 3930.7, dy + 0.012, -6242.5, "WhiteFrameDE")
        # PV arrays: 4 banks of 4 column strips (rack height 0.18-0.36) matching DOP layout
        pv_banks = [
            (-6261.8, -6245.2, 3894.0, 3921.8, 4),
            (-6242.0, -6234.4, 3896.0, 3923.2, 4),
            (-6232.4, -6226.2, 3894.4, 3920.4, 4),
            (-6218.2, -6212.4, 3894.6, 3910.2, 3),
        ]
        for z_a, z_b, x_a, x_b, ncols in pv_banks:
            # longitudinal rack rails
            for xr in (x_a + 0.4, 0.5 * (x_a + x_b), x_b - 0.4):
                add_world_box(scene, xr - 0.05, dy, z_a + 0.2, xr + 0.05, dy + 0.16, z_b - 0.2, "GalvSteelDE")
            cw_ = (x_b - x_a - (ncols - 1) * 0.35) / ncols
            for c_ in range(ncols):
                xa_ = x_a + c_ * (cw_ + 0.35)
                # each column split into 2 panel runs with small central gap
                zm_ = 0.5 * (z_a + z_b)
                for (za_, zb_) in ((z_a, zm_ - 0.15), (zm_ + 0.15, z_b)):
                    add_world_box(scene, xa_, dy + 0.15, za_, xa_ + cw_, dy + 0.34, zb_, "SolarPVDE")
                    add_world_box(scene, xa_, dy + 0.34, za_, xa_ + cw_, dy + 0.365, zb_, "RoofSlateBlueDE")
        # skylights (bright strips) + rooftop plant boxes
        for (sx0, sx1, sz0, sz1) in ((3898.4, 3901.2, -6243.8, -6239.8), (3909.8, 3912.6, -6243.8, -6239.8),
                                      (3898.0, 3900.8, -6230.4, -6226.4), (3909.6, 3912.4, -6230.4, -6226.4),
                                      (3893.8, 3896.6, -6205.0, -6200.0), (3899.4, 3902.2, -6205.0, -6200.0),
                                      (3905.0, 3907.8, -6205.0, -6200.0)):
            add_world_box(scene, sx0, dy, sz0, sx1, dy + 0.24, sz1, "THA7WindowAtlasDE")
            add_world_box(scene, sx0 - 0.1, dy, sz0 - 0.1, sx1 + 0.1, dy + 0.09, sz1 + 0.1, "GalvSteelDE")
        for (hx, hz, hsx, hsz) in ((-6.0, -20.0, 2.8, 2.2), (3.2, -9.5, 2.4, 2.0), (9.2, -4.0, 2.2, 2.0),
                                    (-8.0, 14.0, 2.8, 2.4), (-1.0, 24.0, 2.4, 2.0), (10.5, -33.0, 2.2, 1.8)):
            bx0_, bx1_ = cx_ + hx - hsx * 0.5, cx_ + hx + hsx * 0.5
            bz0_, bz1_ = cz_ + hz - hsz * 0.5, cz_ + hz + hsz * 0.5
            # Cycle 4: keep rooftop plant strictly over the real stepped footprint (never overhanging air)
            if not all(point_in_poly(fp, px_, pz_) for px_, pz_ in ((bx0_, bz0_), (bx1_, bz0_), (bx1_, bz1_), (bx0_, bz1_), (cx_ + hx, cz_ + hz))):
                continue
            add_world_box(scene, bx0_, dy, bz0_, bx1_, dy + 1.05, bz1_, "plaster_grey_de")
            add_world_box(scene, cx_ + hx - hsx * 0.36, dy + 1.05, cz_ + hz - hsz * 0.36,
                          cx_ + hx + hsx * 0.36, dy + 1.25, cz_ + hz + hsz * 0.36, "GalvSteelDE")
        # parapet edge vents / roof access hatch (supported only if fully over the footprint)
        hx0_, hx1_, hz0_, hz1_ = cx_ - 2.0, cx_ + 1.0, cz_ - 30.5, cz_ - 28.0
        if all(point_in_poly(fp, px_, pz_) for px_, pz_ in ((hx0_, hz0_), (hx1_, hz0_), (hx1_, hz1_), (hx0_, hz1_))):
            add_world_box(scene, hx0_, dy, hz0_, hx1_, dy + 0.85, hz1_, "ConcreteLightDE")
        # South-east rooftop LIDL billboard visible from Pettenkoferstrasse
        try:
            k_ = scene.mat_bank.make_shop_sign_tex("LIDL", bg_rgb=(250, 225, 10), fg_rgb=(18, 66, 158))
            bz_ = -6202.5
            emit_poly_w(scene, [(3910.5, ez + 0.55, bz_), (3921.5, ez + 0.55, bz_),
                                (3921.5, ez + 2.25, bz_), (3910.5, ez + 2.25, bz_)],
                        k_, want_world=(0.0, 0.0, 1.0), uv_rect=(0.0, 0.0, 1.0, 1.0))
            emit_poly_w(scene, [(3910.5, ez + 0.55, bz_ + 0.12), (3921.5, ez + 0.55, bz_ + 0.12),
                                (3921.5, ez + 2.25, bz_ + 0.12), (3910.5, ez + 2.25, bz_ + 0.12)],
                        "DarkMetalFrameDE", want_world=(0.0, 0.0, -1.0))
            for sx_ in (3911.6, 3920.4):
                add_world_box(scene, sx_ - 0.07, dy, bz_ + 0.02, sx_ + 0.07, ez + 0.60, bz_ + 0.14, "GalvSteelDE")
        except Exception:
            pass
        return True

    if bid == "way/182709398":  # low garage row with kept polygon
        poly = ensure_ccw(clean_poly(clip_rect(bld["polygon_world"], BBOX[0], BBOX[1], BBOX[2], BBOX[3]), 0.25, 14))
        if env_poly_clear(fa, poly, 0.12, 0.14):
            bh = make_bld(scene, poly, 1, 2.75, "flat", "concrete_conc", "plaster_grey_de", f"{block_id}_garages", plinth_h=0.35, collider=False)
            # custom collision box shrunk until verify 3x3 grid clear of asphalt
            try:
                _, meta = kbk.oriented_rect_from_poly(poly)
                rad = float(meta.get("yaw_rad", 0.0))
                ca_, sa_ = math.cos(rad), math.sin(rad)
                for sc_c in (0.95, 0.85, 0.75, 0.65, 0.55):
                    L_, W_ = float(meta["length"]) * sc_c, float(meta["width"]) * sc_c
                    okc = True
                    for su in (-0.42, 0.0, 0.42):
                        for sv in (-0.42, 0.0, 0.42):
                            wx_ = float(meta["cx"]) + su * L_ * ca_ - sv * W_ * sa_
                            wz_ = float(meta["cz"]) + su * L_ * sa_ + sv * W_ * ca_
                            if fa.pad(wx_, wz_, 0.08):
                                okc = False
                                break
                        if not okc:
                            break
                    if okc:
                        scene.register_collision_box(f"{block_id}_garages_cb", "building", meta["cx"], meta["cz"],
                                                     L_, W_, math.degrees(rad), bh.ground_y_min,
                                                     bh.eave_y + bh.roof_h - bh.ground_y_min, footprint_xz=[list(q) for q in poly])
                        break
            except Exception:
                pass
            for fi in range(bh.n_edges):
                fr = bh.faces[str(fi)]
                if fr["L"] >= 6.0:
                    n_doors = max(1, int(fr["L"] / 3.6))
                    for k in range(n_doors):
                        um = fr["L"] * (k + 0.5) / n_doors
                        emit_face_quad(scene, fr, um - 1.25, um + 1.25, bh.plinth_top_y + 0.02, bh.plinth_top_y + 2.35, 0.055, "KS031SpireCopper")
                        emit_face_quad(scene, fr, um - 1.33, um + 1.33, bh.plinth_top_y + 0.02, bh.plinth_top_y + 0.1, 0.07, "DarkMetalFrameDE")
            return True

    return False


# ---------------------------------------------------------------------------
# Wehlheider Kirche hero (Cycle 2: full 3D Gothic Revival relief)
# ---------------------------------------------------------------------------

def build_wehlheider_kirche(scene, fa):
    cx, cz = 3526.0, -6369.5
    yaw = math.radians(10.0)
    ca, sa = math.cos(yaw), math.sin(yaw)
    U = (ca, 0.0, sa)
    N = (-sa, 0.0, ca)
    UP = (0.0, 1.0, 0.0)

    def W(u, v, y):
        return (cx + u * ca - v * sa, float(y), cz + u * sa + v * ca)

    gy = scene.ground_y(cx, cz)
    y_base = gy - 1.5
    eave_h = gy + 9.6
    ridge_h = gy + 16.2
    hw, hd = 13.0, 7.75
    stone = "KS031ChurchStone"
    stone_d = "KS031ChurchStoneDark"
    trim = "KS031ChurchDarkTrim"
    copper = "KS031SpireCopper"
    gold = "KS031GoldAccent"

    def nv(side):
        return (N[0] * side, 0.0, N[2] * side)

    def nu(side):
        return (U[0] * side, 0.0, U[2] * side)

    def cbox(uc, vc, y0, y1, hu, hv, mat):
        wx, wz = cx + uc * ca - vc * sa, cz + uc * sa + vc * ca
        orb_box(scene, wx, 0.5 * (y0 + y1), wz, yaw, hu, hv, y1 - y0, mat)

    def ubar(center, hu, hy, thick, mat):
        """Bar in the vertical (U, Up) plane with thickness along N."""
        p = []
        for du, dy, dn in ((-hu, -hy, -thick), (hu, -hy, -thick), (hu, hy, -thick), (-hu, hy, -thick),
                           (-hu, -hy, thick), (hu, -hy, thick), (hu, hy, thick), (-hu, hy, thick)):
            p.append((center[0] + U[0] * du + UP[0] * dy + N[0] * dn,
                      center[1] + U[1] * du + UP[1] * dy + N[1] * dn,
                      center[2] + U[2] * du + UP[2] * dy + N[2] * dn))
        # 6 faces
        emit_poly_w(scene, [p[0], p[1], p[5], p[4]], mat, want_world=(-UP[0], -1.0, -UP[2]))
        emit_poly_w(scene, [p[3], p[2], p[6], p[7]], mat, want_world=(UP[0], 1.0, UP[2]))
        emit_poly_w(scene, [p[0], p[4], p[7], p[3]], mat, want_world=(-U[0], -U[1], -U[2]))
        emit_poly_w(scene, [p[1], p[2], p[6], p[5]], mat, want_world=U)
        emit_poly_w(scene, [p[0], p[3], p[2], p[1]], mat, want_world=(-N[0], -N[1], -N[2]))
        emit_poly_w(scene, [p[4], p[5], p[6], p[7]], mat, want_world=N)

    # --- Nave shell ---
    emit_poly_w(scene, [W(-hw, hd, y_base), W(hw, hd, y_base), W(hw, hd, eave_h), W(-hw, hd, eave_h)], "plaster_warm_de", want_world=nv(1))
    emit_poly_w(scene, [W(hw, -hd, y_base), W(-hw, -hd, y_base), W(-hw, -hd, eave_h), W(hw, -hd, eave_h)], "plaster_warm_de", want_world=nv(-1))
    # Gable end walls
    emit_poly_w(scene, [W(-hw, -hd, y_base), W(-hw, hd, y_base), W(-hw, hd, eave_h), W(-hw, -hd, eave_h)], stone, want_world=nu(-1))
    emit_poly_w(scene, [W(-hw, -hd, eave_h), W(-hw, hd, eave_h), W(-hw, 0.0, ridge_h)], stone, want_world=nu(-1))
    emit_poly_w(scene, [W(hw, hd, y_base), W(hw, -hd, y_base), W(hw, -hd, eave_h), W(hw, hd, eave_h)], stone, want_world=nu(1))
    emit_poly_w(scene, [W(hw, -hd, eave_h), W(hw, hd, eave_h), W(hw, 0.0, ridge_h)], stone, want_world=nu(1))

    # Stone plinth course along all sides (protruding 0.12)
    cbox(0.0, hd + 0.02, y_base, gy + 2.25, hw + 0.03, 0.11, stone_d)
    cbox(0.0, -(hd + 0.02), y_base, gy + 2.25, hw + 0.03, 0.11, stone_d)
    cbox(hw + 0.02, 0.0, y_base, gy + 2.25, 0.11, hd + 0.02, stone_d)
    cbox(-(hw + 0.02), 0.0, y_base, gy + 2.25, 0.11, hd + 0.02, stone_d)

    # Horizontal string courses & eave cornices
    for side in (1, -1):
        cbox(0.0, side * (hd + 0.05), gy + 2.30, gy + 2.52, hw + 0.05, 0.15, stone)
        cbox(0.0, side * (hd + 0.03), gy + 7.02, gy + 7.20, hw, 0.10, stone_d)
        cbox(0.0, side * (hd + 0.07), eave_h - 0.44, eave_h - 0.08, hw + 0.12, 0.17, stone)
        # eave gutter + fascia
        cbox(0.0, side * (hd + 0.55 + 0.02), eave_h - 0.24, eave_h - 0.06, hw + 0.60, 0.08, "GalvSteelDE")
    # Gable cornice at west/east
    cbox(-(hw + 0.07), 0.0, eave_h - 0.40, eave_h - 0.06, 0.16, hd + 0.12, stone)

    # Slate gable roof
    over = 0.55
    emit_poly_w(scene, [W(-hw - over, hd + over, eave_h - 0.12), W(hw + over, hd + over, eave_h - 0.12),
                        W(hw + over, 0.0, ridge_h), W(-hw - over, 0.0, ridge_h)], "roof_slate_de", want_world=(0.0, 1.0, 0.0))
    emit_poly_w(scene, [W(hw + over, -hd - over, eave_h - 0.12), W(-hw - over, -hd - over, eave_h - 0.12),
                        W(-hw - over, 0.0, ridge_h), W(hw + over, 0.0, ridge_h)], "roof_slate_de", want_world=(0.0, 1.0, 0.0))
    # ridge cresting bar
    cbox(0.0, 0.0, ridge_h - 0.04, ridge_h + 0.20, hw + over + 0.05, 0.10, copper)

    # Downspouts at nave corners
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            p = W(su * (hw - 0.35), sv * (hd + 0.20), gy - 0.15)
            lp = scene.to_local(*p)
            scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + (eave_h - gy + 0.25), 0.065, "GalvSteelDE", segs=6, cap_top=True)

    # --- 3D Arched Gothic windows on both nave sides ---
    def arched_window(side, u_pos):
        v_face = side * hd
        out = nv(side)
        r = 0.72
        ro = 0.99
        ys = gy + 2.68
        ysp = gy + 5.52
        rise = 1.26
        rise_o = rise + 0.27

        def P(du, dv_out, y):
            return W(u_pos + du, v_face + side * dv_out, y)

        # Glass (rect + arch) as ngon at d=0.02
        gpts = [P(-r, 0.02, ys), P(r, 0.02, ys), P(r, 0.02, ysp)]
        for j in range(1, 8):
            a = j * math.pi / 8.0
            gpts.append(P(r * math.cos(a), 0.02, ysp + rise * math.sin(a)))
        gpts.append(P(-r, 0.02, ysp))
        emit_poly_w(scene, gpts, "THA7WindowAtlasDE", want_world=out, uv_rect=(0.05, 0.05, 0.45, 0.95))

        # Stone arch ring (front at d=0.22) + outer rim to wall
        for j in range(8):
            a0 = j * math.pi / 8.0
            a1 = (j + 1) * math.pi / 8.0
            i0 = P(r * math.cos(a0), 0.22, ysp + rise * math.sin(a0))
            i1 = P(r * math.cos(a1), 0.22, ysp + rise * math.sin(a1))
            o0 = P(ro * math.cos(a0), 0.22, ysp + rise_o * math.sin(a0))
            o1 = P(ro * math.cos(a1), 0.22, ysp + rise_o * math.sin(a1))
            emit_poly_w(scene, [i0, i1, o1, o0], stone, want_world=out)
            o0w = P(ro * math.cos(a0), 0.0, ysp + rise_o * math.sin(a0))
            o1w = P(ro * math.cos(a1), 0.0, ysp + rise_o * math.sin(a1))
            am = 0.5 * (a0 + a1)
            rdir = (out[0] * math.sin(am) + U[0] * math.cos(am), 0.0, out[2] * math.sin(am) + U[2] * math.cos(am))
            emit_poly_w(scene, [o0, o1, o1w, o0w], stone_d, want_world=rdir)

        # Jambs (front + outer rim)
        for sgn in (-1.0, 1.0):
            ua, ub = sgn * r, sgn * ro
            emit_poly_w(scene, [P(ua, 0.22, ys), P(ub, 0.22, ys), P(ub, 0.22, ysp), P(ua, 0.22, ysp)], stone, want_world=out)
            emit_poly_w(scene, [P(ub, 0.22, ys), P(ub, 0.0, ys), P(ub, 0.0, ysp), P(ub, 0.22, ysp)], stone_d, want_world=(U[0] * sgn, 0.0, U[2] * sgn))
            # inner reveal toward glass
            emit_poly_w(scene, [P(ua, 0.22, ys), P(ua, 0.02, ys), P(ua, 0.02, ysp), P(ua, 0.22, ysp)], stone_d, want_world=(-U[0] * sgn, 0.0, -U[2] * sgn))
        # Sill
        cbox(u_pos, v_face + side * 0.12, ys - 0.22, ys - 0.02, ro + 0.10, 0.18, stone)
        # Stone mullion + transom (at d=0.11)
        cbox(u_pos, v_face + side * 0.11, ys + 0.02, ysp + 0.55, 0.045, 0.035, trim)
        cbox(u_pos, v_face + side * 0.11, ysp - 0.03, ysp + 0.06, r - 0.02, 0.045, trim)
        # Leaded colored header accents (small red/gold bars)
        cbox(u_pos, v_face + side * 0.10, ysp + rise * 0.55, ysp + rise * 0.65, r * 0.55, 0.03, gold)

    for side in (1, -1):
        for u_pos in (-9.6, -6.2, -2.8, 0.6, 4.0, 7.4):
            arched_window(side, u_pos)

    # --- Stepped stone buttresses ---
    def wedge_cap(uc, side, v_out, v_in, y_out, y_in, hu, mat):
        ao = side * v_out
        ai = side * v_in
        A0 = W(uc - hu, ao, y_out)
        A1 = W(uc + hu, ao, y_out)
        B0 = W(uc - hu, ai, y_out)
        B1 = W(uc + hu, ai, y_out)
        C0 = W(uc - hu, ai, y_in)
        C1 = W(uc + hu, ai, y_in)
        emit_poly_w(scene, [A0, A1, C1, C0], mat, want_world=(nv(side)[0] * 0.5 + U[0] * 0.0, 1.0, nv(side)[2] * 0.5))
        emit_poly_w(scene, [A0, A1, B1, B0], mat, want_world=(0.0, -1.0, 0.0))
        emit_poly_w(scene, [B0, B1, C1, C0], mat, want_world=nv(-side))
        emit_poly_w(scene, [A0, B0, C0], mat, want_world=(-U[0], 0.0, -U[2]))
        emit_poly_w(scene, [A1, B1, C1], mat, want_world=U)

    for side in (1, -1):
        for u_pos in (-11.3, -7.9, -4.5, -1.1, 2.3, 5.7, 9.1, 11.3):
            # lower step
            cbox(u_pos, side * (hd + 0.47), gy - 1.2, gy + 4.30, 0.42, 0.54, stone)
            wedge_cap(u_pos, side, hd + 1.01, hd + 0.22, gy + 4.30, gy + 5.25, 0.42, stone)
            # upper step
            cbox(u_pos, side * (hd + 0.25), gy + 4.55, gy + 7.55, 0.28, 0.31, stone)
            wedge_cap(u_pos, side, hd + 0.56, hd + 0.02, gy + 7.55, gy + 8.36, 0.28, stone)

    # --- Nave roof dormers & skylights ---
    def slope_y(v_off):
        return (eave_h - 0.12) + (ridge_h - (eave_h - 0.12)) * max(0.0, min(1.0, 1.0 - v_off / (hd + over)))

    for side in (1, -1):
        for u_pos in (-8.6, -1.9, 4.9):
            # gable dormer body set into slate slope
            v_front = side * (hd - 0.55)
            yb = slope_y(abs(v_front)) - 0.15
            uc = u_pos
            cbox(uc, v_front, yb, yb + 1.45, 0.72, 0.72, "plaster_warm_de")
            # dormer front window
            outd = nv(side)
            p0 = W(uc - 0.48, v_front + side * 0.73, yb + 0.22)
            p1 = W(uc + 0.48, v_front + side * 0.73, yb + 0.22)
            p2 = W(uc + 0.48, v_front + side * 0.73, yb + 1.20)
            p3 = W(uc - 0.48, v_front + side * 0.73, yb + 1.20)
            emit_poly_w(scene, [p0, p1, p2, p3], "THA7WindowAtlasDE", want_world=outd, uv_rect=(0.05, 0.05, 0.45, 0.95))
            # dormer gable roof (slate)
            y_top = yb + 1.85
            v_back = v_front - side * 0.78
            fL = W(uc - 0.80, v_front + side * 0.80, yb + 1.42)
            fR = W(uc + 0.80, v_front + side * 0.80, yb + 1.42)
            fG = W(uc, v_front + side * 0.80, y_top)
            bL = W(uc - 0.80, v_back, yb + 1.42)
            bR = W(uc + 0.80, v_back, yb + 1.42)
            bG = W(uc, v_back, y_top)
            emit_poly_w(scene, [fL, fG, bG, bL], "roof_slate_de", want_world=(nv(side)[0] * 0.5 + U[0], 1.0, nv(side)[2] * 0.5))
            emit_poly_w(scene, [fR, fG, bG, bR], "roof_slate_de", want_world=(nv(side)[0] * 0.5 - U[0], 1.0, nv(side)[2] * 0.5))
            emit_poly_w(scene, [fL, fR, fG], "plaster_warm_de", want_world=nv(side))
        # flush skylights between dormers
        for u_pos in (-5.2, 1.4, 7.9):
            v_c = side * (hd * 0.52)
            y_c = slope_y(abs(v_c)) + 0.06
            p0 = W(u_pos - 0.58, v_c + side * 0.55, y_c + 0.30)
            p1 = W(u_pos + 0.58, v_c + side * 0.55, y_c + 0.30)
            p2 = W(u_pos + 0.58, v_c - side * 0.55, y_c - 0.30)
            p3 = W(u_pos - 0.58, v_c - side * 0.55, y_c - 0.30)
            emit_poly_w(scene, [p0, p1, p2, p3], "THA7WindowAtlasDE", want_world=(nv(side)[0] * 0.5, 1.0, nv(side)[2] * 0.5), uv_rect=(0.05, 0.05, 0.45, 0.95))

    # --- West portal (u = -hw) ---
    # Frame facing -u: s along +v, d outward (-u)
    def Pport(s, d, y):
        return W(-hw - d, s, y)

    out_w = nu(-1)
    # Two stone archivolt steps
    for r_in, r_out, d_f, rise_in, rise_out in ((1.35, 1.72, 0.16, 1.15, 1.42), (1.72, 2.12, 0.32, 1.42, 1.72)):
        ysp_p = gy + 3.55
        for j in range(8):
            a0 = j * math.pi / 8.0
            a1 = (j + 1) * math.pi / 8.0
            i0 = Pport(r_in * math.cos(a0), d_f, ysp_p + rise_in * math.sin(a0))
            i1 = Pport(r_in * math.cos(a1), d_f, ysp_p + rise_in * math.sin(a1))
            o0 = Pport(r_out * math.cos(a0), d_f, ysp_p + rise_out * math.sin(a0))
            o1 = Pport(r_out * math.cos(a1), d_f, ysp_p + rise_out * math.sin(a1))
            emit_poly_w(scene, [i0, i1, o1, o0], stone if d_f < 0.2 else stone_d, want_world=out_w)
        for sgn in (-1.0, 1.0):
            sa_, sb_ = sgn * r_in, sgn * r_out
            emit_poly_w(scene, [Pport(sa_, d_f, gy - 0.2), Pport(sb_, d_f, gy - 0.2), Pport(sb_, d_f, ysp_p), Pport(sa_, d_f, ysp_p)],
                        stone if d_f < 0.2 else stone_d, want_world=out_w)
            emit_poly_w(scene, [Pport(sb_, d_f, gy - 0.2), Pport(sb_, 0.0, gy - 0.2), Pport(sb_, 0.0, ysp_p), Pport(sb_, d_f, ysp_p)],
                        stone_d, want_world=(N[0] * (-1.0) * sgn, 0.0, N[2] * (-1.0) * sgn))
    # outer rim ring of outer archivolt
    for j in range(8):
        a0 = j * math.pi / 8.0
        a1 = (j + 1) * math.pi / 8.0
        o0 = Pport(2.12 * math.cos(a0), 0.32, gy + 3.55 + 1.72 * math.sin(a0))
        o1 = Pport(2.12 * math.cos(a1), 0.32, gy + 3.55 + 1.72 * math.sin(a1))
        o0w = Pport(2.12 * math.cos(a0), 0.0, gy + 3.55 + 1.72 * math.sin(a0))
        o1w = Pport(2.12 * math.cos(a1), 0.0, gy + 3.55 + 1.72 * math.sin(a1))
        am = 0.5 * (a0 + a1)
        rdir = (out_w[0] * math.sin(am) + N[0] * math.cos(am), 0.0, out_w[2] * math.sin(am) + N[2] * math.cos(am))
        emit_poly_w(scene, [o0, o1, o1w, o0w], stone_d, want_world=rdir)

    # Wooden arched double door at d=0.04
    rp = 1.35
    ysp_p = gy + 3.55
    dpts = [Pport(-rp, 0.04, gy - 0.02), Pport(rp, 0.04, gy - 0.02), Pport(rp, 0.04, ysp_p)]
    for j in range(1, 8):
        a = j * math.pi / 8.0
        dpts.append(Pport(rp * math.cos(a), 0.04, ysp_p + 1.15 * math.sin(a)))
    dpts.append(Pport(-rp, 0.04, ysp_p))
    emit_poly_w(scene, dpts, "KS031DoorWoodDE", want_world=out_w)
    # door center seam, iron hinges, handles, tympanum gold roundel
    cbox(-hw - 0.10, 0.0, gy - 0.02, ysp_p + 1.12, 0.04, 0.055, trim)
    for hyt in (gy + 0.9, gy + 2.0, gy + 3.15):
        for sgn in (-1.0, 1.0):
            cbox(-hw - 0.10, sgn * 0.70, hyt - 0.055, hyt + 0.055, 0.035, 0.62, "GalvSteelDE")
    cbox(-hw - 0.11, 0.14, gy + 1.42, gy + 1.62, 0.045, 0.10, gold)
    # tympanum roundel (gold ring + dark center)
    ty_c = (W(-hw - 0.09, 0.0, gy + 4.28))
    ring = []
    for j in range(12):
        a = j * math.tau / 12.0
        ring.append(W(-hw - 0.09, 0.30 * math.cos(a), gy + 4.28 + 0.30 * math.sin(a)))
    emit_poly_w(scene, ring, gold, want_world=out_w)
    ring2 = []
    for j in range(10):
        a = j * math.tau / 10.0
        ring2.append(W(-hw - 0.10, 0.17 * math.cos(a), gy + 4.28 + 0.17 * math.sin(a)))
    emit_poly_w(scene, ring2, trim, want_world=out_w)

    # Portal gable pediment + cornice
    cbox(-(hw + 0.16), 0.0, gy + 5.48, gy + 5.74, 0.17, 2.55, stone)
    ped = [W(-hw - 0.10, -2.35, gy + 5.74), W(-hw - 0.10, 2.35, gy + 5.74), W(-hw - 0.10, 0.0, gy + 7.25)]
    emit_poly_w(scene, ped, stone, want_world=nu(-1))
    emit_poly_w(scene, [W(-hw - 0.10, -2.55, gy + 5.74), W(-hw - 0.42, 0.0, gy + 7.38), W(-hw - 0.10, 0.0, gy + 7.25)], "roof_slate_de", want_world=(-N[0] - 0.3, 1.0, -N[2]))
    emit_poly_w(scene, [W(-hw - 0.10, 2.55, gy + 5.74), W(-hw - 0.42, 0.0, gy + 7.38), W(-hw - 0.10, 0.0, gy + 7.25)], "roof_slate_de", want_world=(N[0] - 0.3, 1.0, N[2]))
    # Portal steps (2 stone slabs reaching down to churchyard)
    cbox(-hw - 0.80, 0.0, gy - 0.9, gy + 0.20, 0.62, 2.45, stone)
    cbox(-hw - 1.48, 0.0, gy - 0.9, gy + 0.04, 0.42, 2.85, stone_d)

    # Rose window above portal
    ry = gy + 7.95
    r_out_r = 1.42
    r_in = 1.05
    rr = []
    for j in range(12):
        a = j * math.tau / 12.0
        rr.append(W(-hw - 0.04, r_in * math.cos(a), ry + r_in * math.sin(a)))
    emit_poly_w(scene, rr, "THA7WindowAtlasDE", want_world=nu(-1), uv_rect=(0.05, 0.05, 0.45, 0.95))
    for j in range(12):
        a0 = j * math.tau / 12.0
        a1 = (j + 1) * math.tau / 12.0
        i0 = W(-hw - 0.18, r_in * math.cos(a0), ry + r_in * math.sin(a0))
        i1 = W(-hw - 0.18, r_in * math.cos(a1), ry + r_in * math.sin(a1))
        o0 = W(-hw - 0.18, r_out_r * math.cos(a0), ry + r_out_r * math.sin(a0))
        o1 = W(-hw - 0.18, r_out_r * math.cos(a1), ry + r_out_r * math.sin(a1))
        emit_poly_w(scene, [i0, i1, o1, o0], stone, want_world=nu(-1))
        o0w = W(-hw, r_out_r * math.cos(a0), ry + r_out_r * math.sin(a0))
        o1w = W(-hw, r_out_r * math.cos(a1), ry + r_out_r * math.sin(a1))
        am = 0.5 * (a0 + a1)
        rdir = (N[0] * (-1.0) * math.cos(am) + U[0] * math.sin(am), 0.0, N[2] * (-1.0) * math.cos(am) + U[2] * math.sin(am))
        emit_poly_w(scene, [o0, o1, o1w, o0w], stone_d, want_world=rdir)
    # rose spokes + gold hub
    for j in range(8):
        a = j * math.tau / 8.0
        ca_, sa_ = math.cos(a), math.sin(a)
        p0 = W(-hw - 0.14, 0.28 * ca_ - 0.055 * sa_, ry + 0.28 * sa_ + 0.055 * ca_)
        p1 = W(-hw - 0.14, 0.28 * ca_ + 0.055 * sa_, ry + 0.28 * sa_ - 0.055 * ca_)
        p2 = W(-hw - 0.14, 0.98 * ca_ + 0.055 * sa_, ry + 0.98 * sa_ - 0.055 * ca_)
        p3 = W(-hw - 0.14, 0.98 * ca_ - 0.055 * sa_, ry + 0.98 * sa_ + 0.055 * ca_)
        emit_poly_w(scene, [p0, p1, p2, p3], stone, want_world=nu(-1))
    hub = [W(-hw - 0.12, 0.20 * math.cos(j * math.tau / 8.0), ry + 0.20 * math.sin(j * math.tau / 8.0)) for j in range(8)]
    emit_poly_w(scene, hub, gold, want_world=nu(-1))

    # --- Bell Tower ---
    tu, tv = 10.8, 0.0
    thw = 2.75
    tower_top = gy + 27.0
    spire_top = gy + 38.6

    def tower_frame(fi):
        if fi == 0:
            p0 = W(tu - thw, thw, 0.0)
            return {"p0": (p0[0], p0[2]), "ux": ca, "uz": sa, "nx": -sa, "nz": ca, "L": 2.0 * thw}
        if fi == 1:
            p0 = W(tu + thw, -thw, 0.0)
            return {"p0": (p0[0], p0[2]), "ux": -ca, "uz": -sa, "nx": sa, "nz": -ca, "L": 2.0 * thw}
        if fi == 2:
            p0 = W(tu + thw, tv + thw, 0.0)
            return {"p0": (p0[0], p0[2]), "ux": sa, "uz": -ca, "nx": ca, "nz": sa, "L": 2.0 * thw}
        p0 = W(tu - thw, tv - thw, 0.0)
        return {"p0": (p0[0], p0[2]), "ux": -sa, "uz": ca, "nx": -ca, "nz": -sa, "L": 2.0 * thw}

    tframes = [tower_frame(i) for i in range(4)]
    for fr in tframes:
        emit_face_quad(scene, fr, 0.0, 5.5, y_base, tower_top, 0.0, stone)
    # tower plinth, string courses, cornice
    cbox(tu, tv, y_base, gy + 2.3, thw + 0.06, thw + 0.06, stone_d)
    for sy in (gy + 8.9, gy + 15.5, gy + 19.9, gy + 24.35):
        cbox(tu, tv, sy, sy + 0.24, thw + 0.11, thw + 0.11, stone_d)
    cbox(tu, tv, tower_top - 0.46, tower_top - 0.24, thw + 0.24, thw + 0.24, trim)
    cbox(tu, tv, tower_top - 0.26, tower_top + 0.22, thw + 0.38, thw + 0.38, stone_d)
    # corner pilasters
    for su in (-1.0, 1.0):
        for sv in (-1.0, 1.0):
            cbox(tu + su * (thw - 0.10), tv + sv * (thw - 0.10), gy + 2.3, tower_top - 0.45, 0.30, 0.30, stone)

    # Tower face details
    for fi, fr in enumerate(tframes):
        nxw, nzw = fr["nx"], fr["nz"]
        outw = (nxw, 0.0, nzw)
        # lower paired lancet windows (gy+11.3..14.0)
        for sgn in (-1.0, 1.0):
            u_c = thw + sgn * 0.58
            emit_face_quad(scene, fr, u_c - 0.24, u_c + 0.24, gy + 11.35, gy + 13.95, 0.05, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            emit_face_box(scene, fr, u_c - 0.38, u_c - 0.24, gy + 11.2, gy + 14.05, 0.0, 0.14, stone)
            emit_face_box(scene, fr, u_c + 0.24, u_c + 0.38, gy + 11.2, gy + 14.05, 0.0, 0.14, stone)
            emit_face_box(scene, fr, u_c - 0.40, u_c + 0.40, gy + 14.0, gy + 14.22, 0.0, 0.17, stone)
            emit_face_box(scene, fr, u_c - 0.40, u_c + 0.40, gy + 11.02, gy + 11.2, 0.0, 0.17, stone)
        # clock dial
        cy = gy + 17.5
        disc = [(fr["p0"][0] + fr["ux"] * (thw + 0.84 * math.cos(a)) + nxw * 0.10,
                 cy + 0.84 * math.sin(a),
                 fr["p0"][1] + fr["uz"] * (thw + 0.84 * math.cos(a)) + nzw * 0.10) for a in [j * math.tau / 14.0 for j in range(14)]]
        emit_poly_w(scene, disc, "KS031ClockFaceDE", want_world=outw)
        for j in range(14):
            a0 = j * math.tau / 14.0
            a1 = (j + 1) * math.tau / 14.0
            def cp(a, r, d):
                return (fr["p0"][0] + fr["ux"] * (thw + r * math.cos(a)) + nxw * d,
                        cy + r * math.sin(a),
                        fr["p0"][1] + fr["uz"] * (thw + r * math.cos(a)) + nzw * d)
            emit_poly_w(scene, [cp(a0, 0.84, 0.13), cp(a1, 0.84, 0.13), cp(a1, 1.10, 0.13), cp(a0, 1.10, 0.13)], gold, want_world=outw)
        # hour & minute hands (in face plane at d=0.16)
        for ang, ln, wd in ((-0.9, 0.46, 0.095), (0.55, 0.72, 0.07)):
            dxh, dyh = math.cos(ang), math.sin(ang)
            pxh, pyh = -dyh, dxh

            def hp(t, w):
                return (fr["p0"][0] + fr["ux"] * (thw + (t * dxh + w * pxh)) + nxw * 0.16,
                        cy + (t * dyh + w * pyh),
                        fr["p0"][1] + fr["uz"] * (thw + (t * dxh + w * pxh)) + nzw * 0.16)
            emit_poly_w(scene, [hp(-0.10, -wd), hp(ln, -wd * 0.55), hp(ln, wd * 0.55), hp(-0.10, wd)], trim, want_world=outw)
        # 4 gold tick marks at cardinal points
        for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
            tx, ty = math.cos(ang), math.sin(ang)
            px_, py_ = -ty, tx

            def tk(r0, r1, w):
                def pp(r, ww):
                    return (fr["p0"][0] + fr["ux"] * (thw + r * tx + ww * px_) + nxw * 0.15,
                            cy + (r * ty + ww * py_),
                            fr["p0"][1] + fr["uz"] * (thw + r * tx + ww * px_) + nzw * 0.15)
                return [pp(r0, -w), pp(r1, -w), pp(r1, w), pp(r0, w)]
            emit_poly_w(scene, tk(0.68, 0.82, 0.045), gold, want_world=outw)
        # belfry opening (dark) + stone surround + louver slats
        emit_face_quad(scene, fr, thw - 1.02, thw + 1.02, gy + 20.65, gy + 23.72, 0.05, trim)
        emit_face_box(scene, fr, thw - 1.30, thw - 1.02, gy + 20.42, gy + 23.92, 0.0, 0.16, stone)
        emit_face_box(scene, fr, thw + 1.02, thw + 1.30, gy + 20.42, gy + 23.92, 0.0, 0.16, stone)
        emit_face_box(scene, fr, thw - 1.34, thw + 1.34, gy + 23.72, gy + 24.02, 0.0, 0.20, stone)
        emit_face_box(scene, fr, thw - 1.34, thw + 1.34, gy + 20.36, gy + 20.64, 0.0, 0.18, stone)
        # louver slats (thin quads at d=0.13)
        for k in range(6):
            yk = gy + 21.05 + k * 0.46
            emit_face_quad(scene, fr, thw - 1.0, thw + 1.0, yk, yk + 0.15, 0.13, "GalvSteelDE")
        emit_face_quad(scene, fr, thw - 0.055, thw + 0.055, gy + 20.64, gy + 23.72, 0.14, "GalvSteelDE")
        # spire-base lucarne with tiny copper gable
        emit_face_box(scene, fr, thw - 0.58, thw + 0.58, tower_top + 0.28, tower_top + 2.0, 0.10, 0.55, "plaster_warm_de")
        emit_face_quad(scene, fr, thw - 0.34, thw + 0.34, tower_top + 0.52, tower_top + 1.62, 0.57, "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        emit_face_box(scene, fr, thw - 0.64, thw + 0.64, tower_top + 2.0, tower_top + 2.20, 0.05, 0.62, copper)
        # lucarne gable triangle (copper)
        g0 = fpt(fr, thw - 0.62, tower_top + 2.20, 0.56)
        g1 = fpt(fr, thw + 0.62, tower_top + 2.20, 0.56)
        g2 = fpt(fr, thw, tower_top + 2.95, 0.10)
        emit_poly_w(scene, [g0, g1, g2], copper, want_world=outw)

    # Octagonal slate spire
    apex = W(tu, tv, spire_top)
    oct_r = thw * 1.03
    base_pts = []
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        base_pts.append(W(tu + oct_r * math.cos(ang), tv + oct_r * math.sin(ang), tower_top + 0.22))
    for k in range(8):
        emit_poly_w(scene, [base_pts[k], base_pts[(k + 1) % 8], apex], "roof_slate_de", want_world=(0.0, 1.0, 0.0))
    # copper eave band on spire base
    cbox(tu, tv, tower_top + 0.12, tower_top + 0.34, oct_r * 0.92, oct_r * 0.92, copper)

    # Copper finial, ball & gold cross
    tcx, tcz = W(tu, tv, 0.0)[0], W(tu, tv, 0.0)[2]
    def cyl_w(x, z, y0, y1, r, mat, segs=8):
        lp = scene.to_local(x, y0, z)
        scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + (y1 - y0), r, mat, segs=segs, cap_top=True)
    cyl_w(tcx, tcz, spire_top - 0.35, spire_top + 0.25, 0.30, copper, 8)
    cyl_w(tcx, tcz, spire_top + 0.25, spire_top + 0.95, 0.19, copper, 8)
    cyl_w(tcx, tcz, spire_top + 0.95, spire_top + 1.65, 0.115, copper, 8)
    # copper ball (octahedron)
    bc_y = spire_top + 1.88
    br = 0.27
    ringp = []
    for k in range(6):
        a = k * math.tau / 6.0
        ringp.append((tcx + U[0] * br * math.cos(a), bc_y, tcz + U[2] * br * math.cos(a)))
        ringp[-1] = (tcx + U[0] * br * math.cos(a) + N[0] * br * math.sin(a) * 0.0, bc_y, tcz + U[2] * br * math.cos(a))
    # simple 2-cone ball using 6-seg ring in U direction + N offset alternating
    ring_pts = []
    for k in range(6):
        a = k * math.tau / 6.0
        rr = br * (1.0 if k % 2 == 0 else 0.98)
        ring_pts.append((tcx + U[0] * br * math.cos(a), bc_y, tcz + U[2] * br * math.cos(a)))
    top_c = (tcx, bc_y + br, tcz)
    bot_c = (tcx, bc_y - br, tcz)
    for k in range(6):
        a = ring_pts[k]
        b = ring_pts[(k + 1) % 6]
        emit_poly_w(scene, [a, b, top_c], gold, want_world=(0.0, 1.0, 0.0))
        emit_poly_w(scene, [a, b, bot_c], gold, want_world=(0.0, -1.0, 0.0))
    # gold cross
    cross_c = (tcx, spire_top + 3.55, tcz)
    ubar(cross_c, 0.055, 1.05, 0.055, gold)
    ubar((tcx, spire_top + 4.02, tcz), 0.58, 0.048, 0.05, gold)
    for sx in (-1.0, 1.0):
        ubar((tcx + U[0] * sx * 0.58, spire_top + 4.02, tcz + U[2] * sx * 0.58), 0.085, 0.085, 0.06, gold)
        # diagonal rays
        ubar((tcx + (U[0] * 1.0 * 0.707 + UP[0]) * 0.0, 0.0, 0.0), 0.0, 0.0, 0.0, gold) if False else None
    # diagonal rays in U-Up plane: rotated bars via custom 8-corner helper
    def diag_bar(sgn, mat):
        ang = math.radians(45.0) * sgn
        dx_, dy_ = math.cos(ang), math.sin(ang)
        cx0, cy0, cz0 = tcx, spire_top + 4.02, tcz
        hl, hw, ht = 0.40, 0.042, 0.042

        def pnt(t, w, th):
            du = t * dx_ - w * dy_
            dv = t * dy_ + w * dx_
            return (cx0 + U[0] * du + N[0] * th, cy0 + dv, cz0 + U[2] * du + N[2] * th)
        p = [pnt(-hl, -hw, -ht), pnt(hl, -hw, -ht), pnt(hl, hw, -ht), pnt(-hl, hw, -ht),
             pnt(-hl, -hw, ht), pnt(hl, -hw, ht), pnt(hl, hw, ht), pnt(-hl, hw, ht)]
        emit_poly_w(scene, [p[4], p[5], p[6], p[7]], mat, want_world=N)
        emit_poly_w(scene, [p[0], p[1], p[2], p[3]], mat, want_world=(-N[0], 0.0, -N[2]))
        emit_poly_w(scene, [p[0], p[1], p[5], p[4]], mat, want_world=(U[0] * dy_ - UP[0] * dx_, -dx_, U[2] * dy_))
        emit_poly_w(scene, [p[3], p[2], p[6], p[7]], mat, want_world=(U[0] * dy_ + UP[0] * dx_, dx_, U[2] * dy_))
        emit_poly_w(scene, [p[0], p[3], p[7], p[4]], mat, want_world=(-U[0] * dx_, -dy_, -U[2] * dx_))
        emit_poly_w(scene, [p[1], p[2], p[6], p[5]], mat, want_world=(U[0] * dx_, dy_, U[2] * dx_))
    diag_bar(1, gold)
    diag_bar(-1, gold)

    # --- Collision boxes for church (gameplay + keeps props/trees clear) ---
    nwx, nwz = W(0.0, 0.0, 0.0)[0], W(0.0, 0.0, 0.0)[2]
    scene.register_collision_box("ks031_church_nave", "building", nwx, nwz, 2.0 * hw + 0.6, 2.0 * hd + 0.6, 10.0,
                                 y_base, ridge_h - y_base, footprint_xz=[[W(-hw, -hd, 0)[0], W(-hw, -hd, 0)[2]],
                                                                          [W(hw, -hd, 0)[0], W(hw, -hd, 0)[2]],
                                                                          [W(hw, hd, 0)[0], W(hw, hd, 0)[2]],
                                                                          [W(-hw, hd, 0)[0], W(-hw, hd, 0)[2]]])
    twx, twz = W(tu, tv, 0.0)[0], W(tu, tv, 0.0)[2]
    scene.register_collision_box("ks031_church_tower", "building", twx, twz, 2.0 * thw + 0.7, 2.0 * thw + 0.7, 10.0,
                                 y_base, spire_top + 4.0 - y_base)

    # --- Churchyard plaza (cobble apron + gate piers + stone wall) ---
    for (x0, x1, z0, z1) in ((3506.6, 3521.6, -6358.8, -6347.2), (3521.6, 3533.5, -6352.4, -6347.2),
                             (3506.6, 3512.2, -6347.2, -6340.0)):
        ok = True
        for xx in (x0, 0.5 * (x0 + x1), x1):
            for zz in (z0, 0.5 * (z0 + z1), z1):
                if fa.pad(xx, zz, 0.22):
                    ok = False
        if ok:
            gxs = [scene.ground_y(xx, zz) for xx in (x0, 0.5 * (x0 + x1), x1) for zz in (z0, 0.5 * (z0 + z1), z1)]
            gmin_a = min(gxs)
            add_world_box(scene, x0, gmin_a - 1.2, z0, x1, gmin_a + 0.055, z1, "cobble_cool_de")
    # gate piers + low wall along plaza west edge
    for px, pz in ((3506.9, -6358.5), (3506.9, -6347.5), (3506.9, -6340.3)):
        if not fa.pad(px, pz, 0.35):
            gpy = scene.ground_y(px, pz)
            add_world_box(scene, px - 0.26, gpy - 0.5, pz - 0.26, px + 0.26, gpy + 1.35, pz + 0.26, stone)
            add_world_box(scene, px - 0.32, gpy + 1.35, pz - 0.32, px + 0.32, gpy + 1.50, pz + 0.32, gold)
    # plaza furniture: bench + 2 bollards + 2 planters
    for (fx, fz, fyaw, fn) in (
        (3514.5, -6349.0, 1.15, "bench"),
        (3516.2, -6348.6, 0.0, "bollard"),
        (3511.0, -6353.4, 0.0, "bollard"),
        (3518.8, -6350.6, 0.3, "planter"),
    ):
        if pts_free(scene, fa, [(fx, fz), (fx + 0.7, fz), (fx - 0.7, fz), (fx, fz + 0.7), (fx, fz - 0.7)], 0.25, 0.1):
            try:
                if fn == "bench":
                    furniture_de.add_german_park_bench(scene, (fx, fz), yaw=fyaw, length=1.8)
                elif fn == "bollard":
                    furniture_de.add_stvo_bollard(scene, (fx, fz), yaw=0.0)
                elif fn == "planter":
                    furniture_de.add_hex_concrete_planter(scene, (fx, fz), yaw=fyaw, with_shrub=True)
            except Exception as e:
                print("church prop warn:", e)


# ---------------------------------------------------------------------------
# Sidewalk / curb ribbon planning (precomputed sector-wide)
# ---------------------------------------------------------------------------

def _resample_uniform(pts, spacing=1.0):
    if len(pts) < 2:
        return pts
    s = [0.0]
    for i in range(1, len(pts)):
        s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    L = s[-1]
    if L < 1e-3:
        return pts[:1]
    ns = max(2, int(math.floor(L / spacing)) + 1)
    step = L / float(ns - 1)
    ss = [k * step for k in range(ns)]
    out = []
    j = 0
    for sv in ss:
        while j < len(s) - 2 and s[j + 1] < sv:
            j += 1
        seg = max(1e-9, s[j + 1] - s[j])
        t = max(0.0, min(1.0, (sv - s[j]) / seg))
        out.append((pts[j][0] + (pts[j + 1][0] - pts[j][0]) * t, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * t))
    return out


def validate_sidewalk_run(fsb, edge_pts, max_step=0.0392, max_curv=0.078):
    """Validate a 1.25m-spaced edge polyline against mapkit smooth profile + audit curb bins.
    Returns (ok, reason)."""
    pts = edge_pts
    n = len(pts)
    if n < 10:
        return False, "short"
    L = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(n - 1))
    if L < 12.0:
        return False, "short"
    try:
        prof = smooth_road_edge_y(fsb, pts, sigma_m=3.5, max_curv=0.015, curb_h=0.12)
    except Exception:
        return False, "prof_err"
    if float(prof["max_curv"]) > float(prof["max_curv_allowed"]) + 4e-4:
        return False, "curv"
    yt = prof["y_top"]
    xz = _np_preload.asarray(pts, dtype=float)
    xzc = xz - xz.mean(axis=0)
    cov = xzc.T @ xzc
    try:
        ev, evec = _np_preload.linalg.eigh(cov)
        axis = evec[:, -1]
    except Exception:
        return False, "eig"
    u_all = xzc @ axis
    cents = []
    ys = []
    bin_of = []
    for i in range(len(pts) - 1):
        um = 0.5 * (u_all[i] + u_all[i + 1])
        du = (u_all[i + 1] - u_all[i]) / 6.0
        ym = 0.5 * (float(yt[i]) + float(yt[i + 1]))
        cents.append(um - du)
        cents.append(um + du)
        ys.append(ym)
        ys.append(ym)
    u0 = float(min(cents))
    bins = {}
    for u, y in zip(cents, ys):
        b = int(math.floor((u - u0) / 1.0))
        bins.setdefault(b, []).append(float(y))
    nb = int(math.floor((float(max(cents)) - u0) / 1.0)) + 1
    occupied = [0] * nb
    for b in bins.keys():
        if 0 <= b < nb:
            occupied[b] = 1
    run_len = 0
    best_run = 0
    for o in occupied:
        if o:
            run_len += 1
            if run_len > best_run:
                best_run = run_len
        else:
            run_len = 0
    if best_run < 7:
        return False, "short_bins"
    # exact audit emulation: consecutive non-empty 1m bins
    by = [float(_np_preload.median(bins[b])) for b in sorted(bins.keys())]
    worst_step = 0.0
    worst_curv = 0.0
    for k in range(len(by) - 1):
        worst_step = max(worst_step, abs(by[k + 1] - by[k]))
    for k in range(1, len(by) - 1):
        worst_curv = max(worst_curv, abs(by[k + 1] - 2.0 * by[k] + by[k - 1]))
    if worst_step > max_step or worst_curv > max_curv:
        return False, "wavy %.3f/%.3f" % (worst_step, worst_curv)
    return True, "ok"


def build_sidewalk_plan(streets, fa, fsb, width=2.2):
    """Find FSB-safe sidewalk edge runs along named OSM streets. Returns list of runs."""
    prio_names = [
        "Kohlenstra", "Pettenkoferstra", "Virchowstra", "Wittrockstra", "Kleiner Holzweg",
        "Sternbergstra", "Pfeifferstra", "Christian-Reul-Stra", "Am Heimbach", "Franz-Vetter-Stra",
        "Heinrich-Bertelmann-Stra", "Gruener Waldweg", "Anna-Seghers-Stra", "Robert-Laugs-Stra",
        "Hufelandweg", "Friedenstra", "Strindbergstra", "Marienburger Stra", "Stallupoener Stra",
        "Heilsberger Stra", "Allensteiner Stra", "Ortelsburger Stra", "Neidenburger Stra",
        "Otto-Braun-Stra", "Koenigsberger Stra",
    ]
    # normalise umlauts for matching
    def norm(s):
        return (s or "").replace("\u00e4", "ae").replace("\u00f6", "oe").replace("\u00fc", "ue").replace("\u00df", "ss")

    runs = []
    seen = set()
    for s in streets:
        nm_raw = s.get("name") or ""
        hw = s.get("highway") or ""
        if hw in ("path", "footway", "steps", "cycleway", "pedestrian") or not nm_raw:
            continue
        nm = norm(nm_raw)
        if not any(nm.startswith(p) for p in prio_names):
            continue
        g = [(float(p[0]), float(p[1])) for p in (s.get("geometry_world") or [])]
        if len(g) < 2:
            continue
        if max(p[0] for p in g) < 3490 or min(p[0] for p in g) > 4460 or max(p[1] for p in g) < -6410 or min(p[1] for p in g) > -5840:
            continue
        key = (nm, round(g[0][0], 1), round(g[0][1], 1), round(g[-1][0], 1), round(g[-1][1], 1))
        if key in seen:
            continue
        seen.add(key)
        for side in (1, -1):
            # densify centerline at ~2m
            dense = []
            for i in range(len(g) - 1):
                ax, az = g[i]
                bx, bz = g[i + 1]
                L = math.hypot(bx - ax, bz - az)
                nn = max(1, int(math.ceil(L / 2.0)))
                for k in range(nn):
                    dense.append((ax + (bx - ax) * k / nn, az + (bz - az) * k / nn))
            dense.append(g[-1])
            nd = len(dense)
            cand = []
            for i, (x, z) in enumerate(dense):
                i0 = max(0, i - 2)
                i1 = min(nd - 1, i + 2)
                tx = dense[i1][0] - dense[i0][0]
                tz = dense[i1][1] - dense[i0][1]
                tl = math.hypot(tx, tz)
                if tl < 1e-6:
                    cand.append(None)
                    continue
                ux, uz = tx / tl, tz / tl
                nx, nz = -uz * side, ux * side
                d = 0.0
                dmax = 0.0
                while d <= 18.0:
                    if fa.has(x + nx * d, z + nz * d):
                        dmax = d
                    d += 0.4
                if dmax < 1.5:
                    cand.append(None)
                    continue
                pick = None
                for extra in (0.45, 0.65, 0.85):
                    de = dmax + extra
                    if de + width > 18.5:
                        break
                    good = True
                    for k in (0.0, 0.2, 0.5, 1.0, 1.6, 2.1, 2.25, 2.34):
                        if fa.has(x + nx * (de + k), z + nz * (de + k)):
                            good = False
                            break
                    if good and not fa.pad(x + nx * de, z + nz * de, 0.06):
                        pick = (x + nx * de, z + nz * de, nx, nz)
                        break
                cand.append(pick)
            # split into runs
            cur = []
            for c in cand:
                if c is not None:
                    cur.append(c)
                else:
                    if len(cur) >= 6:
                        runs.append((nm, side, cur))
                    cur = []
            if len(cur) >= 6:
                runs.append((nm, side, cur))

    out = []
    for nm, side, run in runs:
        # reject runs with large jumps between consecutive edge points
        bad = False
        for i in range(1, len(run)):
            if math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1]) > 5.5:
                bad = True
                break
        if bad:
            continue
        # simplify: every 2nd (4m spacing), keep outward vector
        simp = run[::2]
        if len(simp) < 4:
            continue
        pts4 = [(p[0], p[1]) for p in simp]
        edge = _resample_uniform(pts4, spacing=1.0)
        if len(edge) < 14:
            continue
        # outward normal at midpoint: use average of station normals
        mx, mz = edge[len(edge) // 2]
        j = min(len(simp) - 1, len(simp) // 2)
        ox, oz = simp[j][2], simp[j][3]
        # determine side sign from left normal of edge tangent
        i0 = max(0, len(edge) // 2 - 1)
        i1 = min(len(edge) - 1, len(edge) // 2 + 1)
        tx = edge[i1][0] - edge[i0][0]
        tz = edge[i1][1] - edge[i0][1]
        tl = math.hypot(tx, tz) or 1.0
        lx, lz = -tz / tl, tx / tl
        s_side = 1 if (ox * lx + oz * lz) >= 0 else -1
        out.append({
            "name": nm, "side": s_side, "pts": edge,
            "out": (ox, oz), "width": width,
            "length": len(edge) - 1.0,
        })
    print(f"  [sidewalk plan] candidate runs: {len(out)} total_len={sum(r['length'] for r in out):.0f}m")
    return out


# ---------------------------------------------------------------------------
# Streetscape: sidewalks, trees, cars, signs, props
# ---------------------------------------------------------------------------

def _rect_contains(rect, x, z, margin=0.0):
    return rect[0] + margin <= x <= rect[1] - margin and rect[2] + margin <= z <= rect[3] - margin


def _clip_polyline_to_rect(pts, rect, margin=0.35):
    """Return list of sub-polylines inside rect (with linear interpolation on boundaries)."""
    x0, x1, z0, z1 = rect[0] + margin, rect[1] - margin, rect[2] + margin, rect[3] - margin
    segs = []
    cur = []
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        ina = (x0 <= a[0] <= x1 and z0 <= a[1] <= z1)
        inb = (x0 <= b[0] <= x1 and z0 <= b[1] <= z1)
        if ina and inb:
            if not cur:
                cur.append(a)
            cur.append(b)
        elif ina and not inb:
            cur.append(_seg_box_exit(a, b, x0, x1, z0, z1))
            if len(cur) >= 2:
                segs.append(cur)
            cur = []
        elif (not ina) and inb:
            cur = [_seg_box_exit(b, a, x0, x1, z0, z1), b]
        else:
            # could pass through corner; test midpoint
            m = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
            if x0 <= m[0] <= x1 and z0 <= m[1] <= z1:
                ea = _seg_box_exit(m, a, x0, x1, z0, z1)
                eb = _seg_box_exit(m, b, x0, x1, z0, z1)
                segs.append([ea, eb])
    if len(cur) >= 2:
        segs.append(cur)
    return [s for s in segs if len(s) >= 2]


def _seg_box_exit(a, b, x0, x1, z0, z1):
    """Point on segment a->b where it leaves the box [x0,x1]x[z0,z1] (a inside, b outside)."""
    tmin = 1.0
    dx, dz = b[0] - a[0], b[1] - a[1]
    if b[0] < x0 and dx < -1e-9:
        tmin = min(tmin, (x0 - a[0]) / dx)
    if b[0] > x1 and dx > 1e-9:
        tmin = min(tmin, (x1 - a[0]) / dx)
    if b[1] < z0 and dz < -1e-9:
        tmin = min(tmin, (z0 - a[1]) / dz)
    if b[1] > z1 and dz > 1e-9:
        tmin = min(tmin, (z1 - a[1]) / dz)
    tmin = max(0.0, min(1.0, tmin))
    return (a[0] + dx * tmin, a[1] + dz * tmin)


def check_curb_profile_exact(pts_xz, y_top, side=1.0):
    """Cycle 5: exact emulation of audit Gate 6d on the emitted curb top strip
    (actual triangle centroids of the (a0,a1,b1,b0) quads + centroid PCA binning),
    with a small safety margin vs audit thresholds (0.0392 step / 0.078 curv)."""
    try:
        pts = [(float(p[0]), float(p[1])) for p in pts_xz]
        yt = [float(v) for v in y_top]
        n = len(pts)
        if n < 4:
            return False, "len"
        try:
            normals = _polyline_normals(pts)
        except Exception:
            normals = [(0.0, 0.0)] * n
        sgn = 1.0 if float(side) >= 0.0 else -1.0
        bev = 0.03
        curb_w = 0.16
        cents = []
        for i in range(n - 1):
            n0x, n0z = normals[i][0] * sgn, normals[i][1] * sgn
            n1x, n1z = normals[i + 1][0] * sgn, normals[i + 1][1] * sgn
            x0, z0 = pts[i]
            x1, z1 = pts[i + 1]
            ax0, az0 = x0 + n0x * bev, z0 + n0z * bev
            bx0, bz0 = x0 + n0x * curb_w, z0 + n0z * curb_w
            ax1, az1 = x1 + n1x * bev, z1 + n1z * bev
            bx1, bz1 = x1 + n1x * curb_w, z1 + n1z * curb_w
            y0_, y1_ = yt[i], yt[i + 1]
            # Cycle 6: mirror mapkit _emit_oriented_curb_strip winding exactly in local
            # coords (x=wx-ax, y=-(wz-az), z=wy-ay): nz = e1x*e2y - e1y*e2x decides diagonal.
            e1x, e1y = (ax1 - ax0), -(az1 - az0)
            e2x, e2y = (bx0 - ax0), -(bz0 - az0)
            nz_ = e1x * e2y - e1y * e2x
            if nz_ >= 0.0:
                # quad (a0, a1, b1, b0): tris (a0,a1,b1) and (a0,b1,b0)
                cents.append(((ax0 + ax1 + bx1) / 3.0, (az0 + az1 + bz1) / 3.0, (y0_ + y1_ + y1_) / 3.0))
                cents.append(((ax0 + bx1 + bx0) / 3.0, (az0 + bz1 + bz0) / 3.0, (y0_ + y1_ + y0_) / 3.0))
            else:
                # quad (a0, b0, b1, a1): tris (a0,b0,b1) and (a0,b1,a1)
                cents.append(((ax0 + bx0 + bx1) / 3.0, (az0 + bz0 + bz1) / 3.0, (y0_ + y0_ + y1_) / 3.0))
                cents.append(((ax0 + bx1 + ax1) / 3.0, (az0 + bz1 + az1) / 3.0, (y0_ + y1_ + y1_) / 3.0))
        arr = _np_preload.asarray(cents, dtype=float)
        xz = arr[:, :2]
        y = arr[:, 2]
        xzc = xz - xz.mean(axis=0)
        cov = xzc.T @ xzc
        ev, evec = _np_preload.linalg.eigh(cov)
        axis = evec[:, -1]
        u = xzc @ axis
        span_u = float(u.max() - u.min())
        if span_u < 3.0:
            return False, "short_span"
        u0 = float(u.min())
        bins = {}
        for k in range(len(u)):
            b = int(math.floor((float(u[k]) - u0) / 1.0))
            bins.setdefault(b, []).append(float(y[k]))
        by = [float(_np_preload.median(bins[b])) for b in sorted(bins.keys())]
        if len(by) < 2:
            return False, "short"
        ws = max(abs(by[k + 1] - by[k]) for k in range(len(by) - 1))
        wc = 0.0
        for k in range(1, len(by) - 1):
            wc = max(wc, abs(by[k + 1] - 2.0 * by[k] + by[k - 1]))
        if ws > 0.036 or wc > 0.068:
            return False, "wavy %.3f/%.3f" % (ws, wc)
        return True, "ok"
    except Exception as e:
        return False, "err %r" % (e,)


def emit_block_sidewalks(scene, fa, plan, block_rect, max_len_m=130.0, tree_target=6, pits_max=4, lamps_max=4):
    """Clip validated plan runs to block, filter around buildings, split WAVY runs into
    grade-hugging 12-20 m pieces, emit sidewalks + street trees + pits + lamps (Cycle 3)."""
    boxes = getattr(scene, "collision_boxes", []) or []
    baabbs = []
    for cb in boxes:
        if cb.get("kind") in ("building", "structure", "wall", None):
            aabb = cb.get("aabb")
            if aabb and len(aabb) >= 4:
                baabbs.append(aabb)

    def box_hit(x, z, pad=0.06):
        for aabb in baabbs:
            if (aabb[0] - pad) <= x <= (aabb[1] + pad) and (aabb[2] - pad) <= z <= (aabb[3] + pad):
                return True
        return False

    def split_wavy(rr):
        ok, _why = validate_sidewalk_run(scene.fsb, rr)
        if ok:
            return [rr]
        out = []
        n = len(rr) - 1
        i = 0
        while n - i >= 8:
            found = False
            for L in (20, 18, 16, 14, 12, 10, 9, 8):
                j = min(n, i + L)
                if j - i < 8:
                    continue
                piece = rr[i:j + 1]
                okp, _ = validate_sidewalk_run(scene.fsb, piece)
                if okp:
                    out.append(piece)
                    i = j + 1
                    found = True
                    break
            if not found:
                i += 1
        return out

    cands = []
    for r in plan:
        pts = r["pts"]
        xs = [p[0] for p in pts]
        zs = [p[1] for p in pts]
        if max(xs) < block_rect[0] - 0.2 or min(xs) > block_rect[1] + 0.2 or max(zs) < block_rect[2] - 0.2 or min(zs) > block_rect[3] + 0.2:
            continue
        for sub in _clip_polyline_to_rect(pts, block_rect, margin=0.40):
            if len(sub) < 8:
                continue
            L = sum(math.hypot(sub[i + 1][0] - sub[i][0], sub[i + 1][1] - sub[i][1]) for i in range(len(sub) - 1))
            if L < 14.0:
                continue
            keep = []
            cur = []
            oxb, ozb = r["out"][0] * r["side"], r["out"][1] * r["side"]
            prev_ok = None
            for (x, z) in sub:
                blocked = fa.has(x, z) or fa.pad(x, z, 0.05) or box_hit(x, z, 0.06)
                if not blocked:
                    for off in (0.35, 0.8, 1.3, 1.8, 2.10, 2.22):
                        px, pz = x + oxb * off, z + ozb * off
                        if fa.has(px, pz) or box_hit(px, pz, 0.04):
                            blocked = True
                            break
                if (not blocked) and prev_ok is not None:
                    if math.hypot(x - prev_ok[0], z - prev_ok[1]) > 3.2 or \
                       abs((x - prev_ok[0]) * r["out"][0] + (z - prev_ok[1]) * r["out"][1]) > 0.95:
                        blocked = True
                        prev_ok = None
                if not blocked:
                    cur.append((x, z))
                    prev_ok = (x, z)
                else:
                    if len(cur) >= 12:
                        keep.append(cur)
                    cur = []
                    prev_ok = None
            if len(cur) >= 12:
                keep.append(cur)
            for run in keep:
                rr = _resample_uniform(run, spacing=1.25)
                if len(rr) < 11:
                    continue
                for piece in split_wavy(rr):
                    Lp = sum(math.hypot(piece[i + 1][0] - piece[i][0], piece[i + 1][1] - piece[i][1]) for i in range(len(piece) - 1))
                    cands.append({"name": r["name"], "side": r["side"], "out": r["out"], "pts": piece,
                                  "length": float(Lp)})
    # Prefer longer pieces first, then keep a minimum 1.1 m gap between emitted runs along same street side
    cands.sort(key=lambda c: -c["length"])
    total = 0.0
    emitted = []
    trees_placed = 0
    pits_left = pits_max
    lamps_left = lamps_max
    tree_species = ["linden", "linden", "oak", "linden", "birch", "linden", "oak", "conifer", "linden", "lime"]

    def try_emit(pe):
        nonlocal _last_reprof, _last_cp
        _last_reprof = False
        _last_cp = None
        snap = (len(mv.verts), len(mv.faces), len(mv.face_mats), len(mv.face_uvs), len(mv.face_smooth), len(scene.curb_profiles))
        try:
            scene.add_sidewalk(pe, side=c["side"], width=2.2, curb_h=0.12,
                               paver="concrete_block_de", sett_gutter=0.20, curb_style="granite_de", guard_asphalt=True)
            cp = scene.curb_profiles[-1]
            ok_c, why_c = check_curb_profile_exact(cp["pts_xz"], cp["y_top"], side=float(c["side"]))
            if not ok_c and len(pe) >= 6:
                # Cycle 4: re-profile the emitted sidewalk (and rebuild its mesh faces) with a
                # slope-limited y_top that strictly clears ground+0.036m (eliminates steep-step WAVY rejects).
                ys0 = _np_preload.asarray(cp["y_top"], dtype=float).copy()
                pxz = _np_preload.asarray(cp["pts_xz"], dtype=float)
                yr = _np_preload.asarray(cp["y_road"], dtype=float).copy()
                n_ = len(pxz)
                normals = _polyline_normals(pxz.tolist())
                sgn_ = 1.0 if float(c["side"]) >= 0.0 else -1.0
                need = _np_preload.zeros(n_)
                for i in range(n_):
                    wx_, wz_ = float(pxz[i, 0]), float(pxz[i, 1])
                    nx_, nz_ = normals[i]
                    nx_ *= sgn_
                    nz_ *= sgn_
                    vals_ = []
                    for dd in (0.0, 0.08, 0.16, 0.30):
                        try:
                            vals_.append(float(scene.fsb.surface_y(wx_ + nx_ * dd, wz_ + nz_ * dd, mode="max_ground")))
                        except Exception:
                            vals_.append(float(scene.fsb.hgt_at(wx_ + nx_ * dd, wz_ + nz_ * dd)))
                    need[i] = max(vals_) + 0.036
                s_ = _np_preload.concatenate([[0.0], _np_preload.cumsum(_np_preload.hypot(_np_preload.diff(pxz[:, 0]), _np_preload.diff(pxz[:, 1])))])
                # Cycle 4: exact Lipschitz majorant (upper cone envelope) over the required
                # ground-clearing profile. Guarantees y_top >= need AND |dy/ds| <= bmax everywhere
                # (no post-smoothing that could re-introduce spikes), so audit 1m-bin steps/curvature pass.
                dist_m = _np_preload.abs(s_[:, None] - s_[None, :])
                y_ = need.copy()
                for bmax_ in (0.036, 0.034, 0.032, 0.030, 0.026, 0.022, 0.018, 0.014, 0.010):
                    y_ = _np_preload.max(need[:, None] - bmax_ * dist_m, axis=0).astype(float)
                    y_ = _np_preload.maximum(y_, need)
                    ok_try, _why_try = check_curb_profile_exact(cp["pts_xz"], y_, side=float(c["side"]))
                    if ok_try:
                        break
                raise_m = float((y_ - need).max())
                cp["y_top"] = y_
                ok_c, why_c = check_curb_profile_exact(cp["pts_xz"], cp["y_top"], side=float(c["side"]))
                # Cycle 4: never let the reprofiled sidewalk float > 0.30 m above the FSB ground
                # (levitation gate: skirt reaches y_road - 0.25). Reject such steep pieces cleanly.
                if ok_c and raise_m > 0.36:
                    ok_c, why_c = False, "reprof_float %.2f" % raise_m
                if ok_c:
                    _REPROF_STAT.append((float(total), float(bmax_), raise_m))
                    # rebuild sidewalk mesh slice in place with corrected y_top
                    c0_ = snap[0]
                    mv.verts[c0_:] = []
                    mv.faces[snap[1]:] = []
                    mv.face_mats[snap[2]:] = []
                    mv.face_uvs[snap[3]:] = []
                    mv.face_smooth[snap[4]:] = []

                    def _reemit():
                        n_l_ = len(pxz)
                        nlo_ = [(normals[i][0] * sgn_, normals[i][1] * sgn_) for i in range(n_l_)]
                        nro_ = [(-normals[i][0] * sgn_, -normals[i][1] * sgn_) for i in range(n_l_)]

                        def emit_strip(pts_a, pts_b, mat_n, out_ref, uv_s=1.0, v_z=True):
                            sa_ = [0.0]
                            for i_ in range(1, n_l_):
                                sa_.append(sa_[-1] + math.hypot(pts_a[i_][0] - pts_a[i_ - 1][0], pts_a[i_][2] - pts_a[i_ - 1][2]))
                            for i_ in range(n_l_ - 1):
                                a0_ = scene.to_local(*pts_a[i_]); a1_ = scene.to_local(*pts_a[i_ + 1])
                                b0_ = scene.to_local(*pts_b[i_]); b1_ = scene.to_local(*pts_b[i_ + 1])
                                u0_, u1_ = sa_[i_] / uv_s, sa_[i_ + 1] / uv_s
                                e1_ = (a1_[0] - a0_[0], a1_[1] - a0_[1], a1_[2] - a0_[2])
                                e2_ = (b0_[0] - a0_[0], b0_[1] - a0_[1], b0_[2] - a0_[2])
                                nx_ = e1_[1] * e2_[2] - e1_[2] * e2_[1]
                                ny_ = e1_[2] * e2_[0] - e1_[0] * e2_[2]
                                nz_ = e1_[0] * e2_[1] - e1_[1] * e2_[0]
                                ox_, oz_ = out_ref[i_]
                                oy_ = -oz_
                                if v_z:
                                    va0_, va1_ = a0_[2] / uv_s, a1_[2] / uv_s
                                    vb0_, vb1_ = b0_[2] / uv_s, b1_[2] / uv_s
                                    if nx_ * ox_ + ny_ * oy_ >= 0.0:
                                        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (a0_, a1_, b1_, b0_)], mat_n,
                                                            uvs=[(u0_, va0_), (u1_, va1_), (u1_, vb1_), (u0_, vb0_)], smooth=False)
                                    else:
                                        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (a0_, b0_, b1_, a1_)], mat_n,
                                                            uvs=[(u0_, va0_), (u0_, vb0_), (u1_, vb1_), (u1_, va1_)], smooth=False)
                                else:
                                    vb0_, vb1_ = math.hypot(pts_b[i_][0] - pts_a[i_][0], pts_b[i_][2] - pts_a[i_][2]) / uv_s, math.hypot(pts_b[i_ + 1][0] - pts_a[i_ + 1][0], pts_b[i_ + 1][2] - pts_a[i_ + 1][2]) / uv_s
                                    # horizontal top: normal up in local Z
                                    if nz_ >= 0.0:
                                        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (a0_, a1_, b1_, b0_)], mat_n,
                                                            uvs=[(u0_, 0.0), (u1_, 0.0), (u1_, vb1_), (u0_, vb0_)], smooth=False)
                                    else:
                                        scene.mesh.add_face([scene.mesh.add_vert(*p_) for p_ in (a0_, b0_, b1_, a1_)], mat_n,
                                                            uvs=[(u0_, 0.0), (u0_, vb0_), (u1_, vb1_), (u1_, 0.0)], smooth=False)

                        curb_w_ = 0.16
                        bev_ = min(0.03, curb_w_ * 0.25, 0.12 * 0.35)
                        skirt_ = 0.25
                        crb_ = [(float(pxz[i][0]), float(yr[i]) - skirt_, float(pxz[i][1])) for i in range(n_l_)]
                        crt_ = [(float(pxz[i][0]), float(y_[i]) - bev_, float(pxz[i][1])) for i in range(n_l_)]
                        cbt_ = [(float(pxz[i][0] + normals[i][0] * sgn_ * bev_), float(y_[i]), float(pxz[i][1] + normals[i][1] * sgn_ * bev_)) for i in range(n_l_)]
                        cto_ = [(float(pxz[i][0] + normals[i][0] * sgn_ * curb_w_), float(y_[i]), float(pxz[i][1] + normals[i][1] * sgn_ * curb_w_)) for i in range(n_l_)]
                        emit_strip(crb_, crt_, "BordsteinGranitDE", nro_, 1.0, True)
                        emit_strip(crt_, cbt_, "BordsteinGranitDE", nro_, 1.0, True)
                        emit_strip(cbt_, cto_, "BordsteinGranitDE", nro_, 1.0, False)
                        co_ = curb_w_
                        if 0.20 > 1e-3:
                            gi_ = [(float(pxz[i][0] + nlo_[i][0] * co_), float(y_[i]) - 0.002, float(pxz[i][1] + nlo_[i][1] * co_)) for i in range(n_l_)]
                            go_ = [(float(pxz[i][0] + nlo_[i][0] * (co_ + 0.20)), float(y_[i]) - 0.004, float(pxz[i][1] + nlo_[i][1] * (co_ + 0.20))) for i in range(n_l_)]
                            emit_strip(gi_, go_, "cobble_cool_de", nlo_, 2.0, False)
                            co_ += 0.20
                        sbi_ = [(float(pxz[i][0] + nlo_[i][0] * co_), float(y_[i]), float(pxz[i][1] + nlo_[i][1] * co_)) for i in range(n_l_)]
                        sbo_ = [(float(pxz[i][0] + nlo_[i][0] * 2.2), float(y_[i]) + 0.008, float(pxz[i][1] + nlo_[i][1] * 2.2)) for i in range(n_l_)]
                        emit_strip(sbi_, sbo_, "concrete_block_de", nlo_, float(scene.mesh.uv_meters), False)
                        sbob_ = [(float(sbo_[i][0]), float(yr[i]) - skirt_, float(sbo_[i][2])) for i in range(n_l_)]
                        emit_strip(sbob_, sbo_, "concrete_block_de", nlo_, 1.0, True)
                    _reemit()
                    cp["_reprofiled"] = True
                    _last_reprof = True
            if not ok_c:
                del mv.verts[snap[0]:]
                del mv.faces[snap[1]:]
                del mv.face_mats[snap[2]:]
                del mv.face_uvs[snap[3]:]
                del mv.face_smooth[snap[4]:]
                del scene.curb_profiles[snap[5]:]
                return False, why_c
        except Exception as e:
            try:
                del mv.verts[snap[0]:]; del mv.faces[snap[1]:]; del mv.face_mats[snap[2]:]
                del mv.face_uvs[snap[3]:]; del mv.face_smooth[snap[4]:]; del scene.curb_profiles[snap[5]:]
            except Exception:
                pass
            return False, repr(e)
        _last_cp = cp
        return True, "ok"

    def try_emit_piece(pts_piece):
        for sp_try in (1.25, 1.42, 1.58, 2.0):
            pe = _resample_uniform(pts_piece, spacing=sp_try)
            if len(pe) < 4 or len(pe) - 1 < 3.0:
                continue
            ok_e, why_e = try_emit(pe)
            if ok_e:
                return True, pe, sp_try
            dbg["fail_sp"][str(sp_try)] = dbg["fail_sp"].get(str(sp_try), 0) + 1
        return False, None, 0.0

    mv = scene.mesh
    _last_reprof = False
    _last_cp = None
    dbg = {"cands": len(cands), "cand_len": sum(c["length"] for c in cands), "dup": 0, "fail": 0, "fail_sp": {}}
    for c in cands:
        if total + c["length"] > max_len_m and total >= 40.0:
            continue
        # avoid overlapping/near-duplicate pieces (keep >= 1 m gap so curbs are separate comps)
        p0 = c["pts"][0]
        p1 = c["pts"][-1]
        dup = False
        for e in emitted:
            for qx, qz in (e["pts"][0], e["pts"][-1], e["pts"][len(e["pts"]) // 2]):
                if math.hypot(qx - p0[0], qz - p0[1]) < 1.2 or math.hypot(qx - p1[0], qz - p1[1]) < 1.2:
                    dup = True
                    break
            if dup:
                break
        if dup:
            dbg["dup"] += 1
            continue
        # try emission at decreasing sample density; exact post-emit curb check guards wavy
        emitted_ok, pe_emit, sp_used = try_emit_piece(c["pts"])
        if not emitted_ok:
            # fallback: slide shorter 12-16 m windows inside the rejected piece
            cpts = c["pts"]
            nc = len(cpts) - 1
            for off in (1, 3, 5, 2, 4, 6, 7):
                for Lsub in (14, 12, 10, 8):
                    if off + Lsub > nc:
                        continue
                    subp = cpts[off:off + Lsub + 1]
                    ok_sub, pe_emit, sp_used = try_emit_piece(subp)
                    if ok_sub:
                        Lsp = sum(math.hypot(subp[i + 1][0] - subp[i][0], subp[i + 1][1] - subp[i][1]) for i in range(len(subp) - 1))
                        c = {"name": c["name"], "side": c["side"], "out": c["out"], "pts": subp,
                             "length": float(Lsp)}
                        emitted_ok = True
                        break
                if emitted_ok:
                    break
        if not emitted_ok:
            dbg["fail"] += 1
            continue
        total += c["length"]
        emitted.append(c)
        pts = c["pts"]
        station = 3
        ti = 0
        while station < len(pts) - 3:
            if trees_placed < tree_target and station % 7 == 3:
                bx, bz = pts[station]
                p0_ = pts[max(0, station - 1)]
                p1_ = pts[min(len(pts) - 1, station + 1)]
                tx, tz = p1_[0] - p0_[0], p1_[1] - p0_[1]
                tl = math.hypot(tx, tz) or 1.0
                lx, lz = -tz / tl * c["side"], tx / tl * c["side"]
                tx2, tz2 = bx + lx * 3.35, bz + lz * 3.35
                if add_tree_safe(scene, fa, tx2, tz2, tree_species[ti % len(tree_species)], scale=0.82 + 0.04 * (ti % 4)):
                    trees_placed += 1
                    # Cycle 8: fix pit gating (check CP line distance only, flat height tolerance 0.12);
                    # allow pits even when run was slightly reprofiled if local ground is flat.
                    pit_ok = False
                    pit_why = "nocp"
                    if _last_cp is not None:
                        try:
                            hs_p = [float(scene.fsb.hgt_at(tx2 + dx_, tz2 + dz_)) for dx_ in (-0.7, 0.0, 0.7) for dz_ in (-0.7, 0.0, 0.7)]
                            pit_ok = (max(hs_p) - min(hs_p)) <= 0.32
                            pit_why = "flat %.2f" % (max(hs_p) - min(hs_p))
                            if pit_ok:
                                cp_pts = _last_cp.get("pts_xz")
                                if cp_pts is None:
                                    cp_pts = ()
                                for (qx_, qz_) in cp_pts:
                                    if math.hypot(float(qx_) - tx2, float(qz_) - tz2) < 1.10:
                                        pit_ok = False
                                        pit_why = "cpnear"
                                        break
                        except Exception as e:
                            pit_ok = False
                            pit_why = "exc " + repr(e)
                    if pits_left > 0 and not fa.pad(tx2, tz2, 0.55) and not box_hit(tx2, tz2, 0.12) and pit_ok:
                        try:
                            scene.add_tree_pit_baumscheibe(tx2, tz2, size=1.25, depth=0.04, edge_w=0.10)
                            pits_left -= 1
                            scene._n_tree_pits = getattr(scene, "_n_tree_pits", 0) + 1
                        except Exception as e:
                            print("    [pit warn]", e)
                    else:
                        _PIT_DBG[pit_why] = _PIT_DBG.get(pit_why, 0) + 1
                ti += 1
            station += 7
        st = 11
        while st < len(pts) - 2 and lamps_left > 0:
            bx, bz = pts[st]
            p0_ = pts[max(0, st - 1)]
            p1_ = pts[min(len(pts) - 1, st + 1)]
            tx, tz = p1_[0] - p0_[0], p1_[1] - p0_[1]
            tl = math.hypot(tx, tz) or 1.0
            lx, lz = -tz / tl * c["side"], tx / tl * c["side"]
            lx_, lz_ = bx + lx * 0.55, bz + lz * 0.55
            if not fa.pad(lx_, lz_, 0.55) and not box_hit(lx_, lz_, 0.5):
                try:
                    scene.add_lamp_row([(lx_, lz_)], spacing=26.0, style="de_galv_led", height=8.0)
                    lamps_left -= 1
                except Exception as e:
                    print("    [lamp warn]", e)
            st += 21
    print(f"  [sidewalks] emitted {len(emitted)} runs total={total:.0f}m trees={trees_placed} pits_left={pits_left} lamps_left={lamps_left} dbg={dbg} reprof={len(_REPROF_STAT)} max_raise={max([r[2] for r in _REPROF_STAT], default=0.0):.2f} pitdbg={_PIT_DBG}")
    if _PIT_DBG:
        _PIT_DBG.clear()
    _REPROF_STAT.clear()
    scene._sw_runs = emitted
    return emitted


def add_lean_bench(scene, fa, x, z, yaw_deg=0.0, length=1.8):
    """Cycle 6 lean street bench (slab seat + 2 leg boxes, ~48 verts vs ~2000 for full prop)."""
    rad = math.radians(float(yaw_deg))
    ca, sa = math.cos(rad), math.sin(rad)
    chk = [(x + lx * ca - lz * sa, z + lx * sa + lz * ca) for lx, lz in ((-0.9, -0.25), (0.9, -0.25), (0.9, 0.25), (-0.9, 0.25), (0.0, 0.0))]
    if not pts_free(scene, fa, chk, 0.22, 0.16):
        return False
    for tx_, tz_ in getattr(scene, "_tree_pts", []):
        if math.hypot(tx_ - x, tz_ - z) < 1.8:
            return False
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.9))
    orb_box(scene, x, gy + 0.45, z, rad, length * 0.5, 0.24, 0.07, "KS031DoorWoodDE")
    for sgn in (-1.0, 1.0):
        px = x + (sgn * 0.62) * ca
        pz = z + (sgn * 0.62) * sa
        orb_box(scene, px, gy + 0.22, pz, rad, 0.06, 0.21, 0.44, "GalvSteelDE")
    return True


def add_lean_planter(scene, fa, x, z, radius=0.55, height=0.58):
    """Cycle 6 lean hexagonal concrete planter with soil + crossed leaf cards (~32 verts)."""
    if not pts_free(scene, fa, [(x, z), (x + radius, z), (x - radius, z), (x, z + radius), (x, z - radius)], 0.20, 0.16):
        return False
    for tx_, tz_ in getattr(scene, "_tree_pts", []):
        if math.hypot(tx_ - x, tz_ - z) < 1.8:
            return False
    gy = scene.ground_y(x, z)
    lp = scene.to_local(x, gy - 0.08, z)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.08 + height, radius, "ConcreteLightDE", segs=6, cap_top=False)
    # soil cap + 2 crossed leaf cards
    top = [(x + math.cos(math.tau * k / 6.0) * (radius - 0.06), gy + height - 0.02, z + math.sin(math.tau * k / 6.0) * (radius - 0.06)) for k in range(6)]
    for k in range(6):
        emit_poly_w(scene, [top[0], top[k], top[(k + 1) % 6]] if k > 0 else [top[0], top[0], top[1]], "SoilBedDE", want_world=(0.0, 1.0, 0.0)) if k > 0 else None
    for ang in (0.4, 1.6):
        ux, uz = math.cos(ang) * 0.52, math.sin(ang) * 0.52
        p0 = (x - ux, gy + height + 0.05, z - uz)
        p1 = (x + ux, gy + height + 0.05, z + uz)
        p2 = (x + ux, gy + height + 0.95, z + uz)
        p3 = (x - ux, gy + height + 0.95, z - uz)
        emit_poly_w(scene, [p0, p1, p2, p3], "BotanicalLeafMaskDE", want_world=(uz, 0.0, -ux))
        emit_poly_w(scene, [p0, p1, p2, p3], "BotanicalLeafMaskDE", want_world=(-uz, 0.0, ux))
    return True


def place_sidewalk_amenities(scene, fa, fsb, key, rect, max_items=7):
    """Cycle 8: lean benches / planters / bollards seated on emitted sidewalk paver bands."""
    runs = getattr(scene, "_sw_runs", []) or []
    placed = 0
    bollards = 0
    bi_ = 0
    for r in runs:
        pts = r.get("pts") or []
        if len(pts) < 10:
            continue
        side = float(r.get("side", 1.0))
        for st in range(6, len(pts) - 4, 14):
            if placed >= max_items:
                break
            bx, bz = pts[st]
            p0_ = pts[max(0, st - 1)]
            p1_ = pts[min(len(pts) - 1, st + 1)]
            tx, tz = p1_[0] - p0_[0], p1_[1] - p0_[1]
            tl = math.hypot(tx, tz) or 1.0
            lx, lz = -tz / tl * side, tx / tl * side
            # centre of paver band (curb 0.16 + gutter 0.20 + 1.12/2 ~= 1.30 m from edge)
            px, pz = bx + lx * 1.30, bz + lz * 1.30
            if not _rect_contains(rect, px, pz, 0.5):
                continue
            yaw = math.degrees(math.atan2(tz, tx))
            if bi_ % 4 == 0:
                ok = add_lean_bench(scene, fa, px, pz, yaw_deg=yaw)
            elif bi_ % 4 == 1:
                ok = add_bollard_compact(scene, fa, fsb, px, pz, h=0.90, mat="GalvSteelDE") if hasattr(scene, "_sw_bollard_ok") else False
                if ok:
                    bollards += 1
            elif bi_ % 4 == 2:
                ok = add_lean_planter(scene, fa, px, pz)
            else:
                # cycle 8: compact bike rack on wider paver runs
                ok = False
                if hasattr(scene, "_sw_bike_ok") and st + 4 < len(pts):
                    bx_, bz_ = pts[st + 3]
                    if math.hypot(bx_ - bx, bz_ - bz) >= 3.0:
                        px2, pz2 = bx_ + lx * 1.30, bz_ + lz * 1.30
                        if _rect_contains(rect, px2, pz2, 0.5):
                            ok = add_bike_rack(scene, fa, px2, pz2, math.atan2(lz, lx), n_hoops=2)
            if ok:
                placed += 1
                bi_ += 1
    return placed


def add_tree_safe(scene, fa, x, z, species="linden", scale=0.88, min_sep=6.6, extra_ok=False):
    if not (BBOX[0] + 1.0 <= x <= BBOX[1] - 1.0 and BBOX[2] + 1.0 <= z <= BBOX[3] - 1.0):
        return False
    if fa.pad(x, z, 1.15):
        return False
    for cb in getattr(scene, "collision_boxes", []) or []:
        aabb = cb.get("aabb")
        if not aabb or len(aabb) < 4:
            continue
        if (aabb[0] - 1.15) <= x <= (aabb[1] + 1.15) and (aabb[2] - 1.15) <= z <= (aabb[3] + 1.15):
            return False
    tpts = getattr(scene, "_tree_pts", None)
    if tpts is None:
        tpts = []
        scene._tree_pts = tpts
    for tx, tz in tpts:
        if math.hypot(tx - x, tz - z) < min_sep:
            return False
    if extra_ok:
        _load_other_tree_pts()
        for tx, tz in GLOBAL_TREE_PTS:
            if math.hypot(tx - x, tz - z) < 6.80:
                return False
    for tx, tz in ALL_NEW_TREE_PTS:
        if math.hypot(tx - x, tz - z) < 6.80:
            return False
    if species not in ("linden", "oak", "birch", "conifer"):
        species = "linden"
    try:
        ent = scene.add_tree((x, z), species=species, scale=scale, yaw_deg=(x * 7.3 + z * 3.1) % 360.0)
        # Cycle 4: kassel_builder_kit reads t["species"]; mapkit register_tree omits it (defaults linden).
        # Annotate the entry so registered landmarks keep mixed linden/oak/birch/conifer species.
        try:
            if isinstance(ent, dict):
                ent["species"] = species
        except Exception:
            pass
        tpts.append((x, z))
        ALL_NEW_TREE_PTS.append((x, z))
        return True
    except Exception as e:
        print("tree warn:", e)
        return False


def add_extra_native_trees(scene, fa, fsb, key, rect, target, excl, seed=9173):
    """Cycle 4: restore native tree canopy density with street/courtyard-preferring
    candidates (0 baked tris, min_sep 6.8m, >=6.35m from other sectors' trees, off asphalt/colliders)."""
    x0, x1, z0, z1 = rect
    rng = random.Random(seed)
    species_pool = ["linden", "linden", "oak", "linden", "birch", "linden", "oak", "conifer", "linden"]


    def count_trees():
        return len(getattr(scene, "_tree_pts", []))

    def bbox_hit(x, z, pad=1.15):
        for cb in getattr(scene, "collision_boxes", []) or []:
            aabb = cb.get("aabb")
            if not aabb or len(aabb) < 4:
                continue
            if (aabb[0] - pad) <= x <= (aabb[1] + pad) and (aabb[2] - pad) <= z <= (aabb[3] + pad):
                return True
        return False

    # rank candidate points by distance to nearest asphalt (1.2..5.5m -> street-side tree row preference)
    cands = []
    grid_n = 0
    for gi in range(int((x1 - x0) / 3.4)):
        for gj in range(int((z1 - z0) / 3.4)):
            grid_n += 1
            x = x0 + 1.8 + gi * 3.4 + rng.uniform(-0.4, 0.4)
            z = z0 + 1.8 + gj * 3.4 + rng.uniform(-0.4, 0.4)
            if any(ex[0] <= x <= ex[1] and ex[2] <= z <= ex[3] for ex in excl):
                continue
            if bbox_hit(x, z, 1.15):
                continue
            if fa.pad(x, z, 1.15):
                continue
            # street proximity: any asphalt within 2..7m (cheap 8-ray probe)
            near = False
            for k in range(8):
                ang = k * math.pi / 4.0
                if fa.has(x + math.cos(ang) * 2.4, z + math.sin(ang) * 2.4) or fa.has(x + math.cos(ang) * 4.6, z + math.sin(ang) * 4.6):
                    near = True
                    break
            d_pen = rng.random() * 0.9 + (0.0 if near else 1.7)
            cands.append((d_pen, x, z))
    cands.sort(key=lambda t: t[0])
    added = 0
    ai = 0
    for _pen, x, z in cands:
        if count_trees() >= target or added >= 26:
            break
        sp = species_pool[(ai + seed) % len(species_pool)]
        if add_tree_safe(scene, fa, x, z, species=sp, scale=0.80 + 0.05 * (ai % 5), min_sep=8.4, extra_ok=True):
            added += 1
            ai += 1
    print(f"  [extra trees] +{added} -> total {count_trees()} (cands={len(cands)})")
    return added


def add_car_safe(scene, fa, x, z, yaw_deg, style="sedan", color=(192, 195, 198)):
    from mapkit.terrain_math import footprint_min_ground_y
    dims = {"sedan": (4.46, 1.78), "wagon": (4.62, 1.80), "van": (4.95, 1.92)}
    L, W = dims.get(style, (4.46, 1.78))
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def w(lx, ly):
        return (x + lx * ca - ly * sa, z - (lx * sa + ly * ca))

    if not (BBOX[0] + 2.6 <= x <= BBOX[1] - 2.6 and BBOX[2] + 2.6 <= z <= BBOX[3] - 2.6):
        return False
    # body envelope exact-asphalt check (0.28 m margin)
    hx, hy = L * 0.5 + 0.28, W * 0.5 + 0.28
    for lx in (-hx, -hx * 0.5, 0.0, hx * 0.5, hx):
        for ly in (-hy, 0.0, hy):
            if fa.has(*w(lx, ly)):
                return False
    for lx in (-L * 0.4, 0.0, L * 0.4):
        for ly in (-hy, hy):
            if fa.has(*w(lx, ly)):
                return False
    for ly in (-W * 0.35, W * 0.35):
        for lx in (-hx, hx):
            if fa.has(*w(lx, ly)):
                return False
    # collision box registered by props at yaw+90 (verify_scene 3x3 grid)
    rad2 = math.radians(yaw_deg + 90.0)
    cb, sb = math.cos(rad2), math.sin(rad2)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            wx = x + su * L * cb - sv * W * sb
            wz = z + su * L * sb + sv * W * cb
            if fa.has(wx, wz):
                return False
    # avoid buildings / existing props / other cars
    for cbx in getattr(scene, "collision_boxes", []) or []:
        aabb = cbx.get("aabb")
        if not aabb or len(aabb) < 4:
            continue
        for lx in (-hx, 0.0, hx):
            for ly in (-hy, 0.0, hy):
                wx, wz = w(lx, ly)
                if (aabb[0] - 0.12) <= wx <= (aabb[1] + 0.12) and (aabb[2] - 0.12) <= wz <= (aabb[3] + 0.12):
                    return False
    # ground fit: embed slightly to lowest ground over wide circle so zero levitation & zero sink
    g_wide = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=2.05))
    base = g_wide
    # reject if ground too high above base on the high side (would look buried)
    highs = []
    for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy), (0.0, 0.0)):
        wx, wz = w(lx, ly)
        try:
            highs.append(float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
        except Exception:
            highs.append(base)
    if max(highs) - base > 0.085:
        return False
    try:
        scene.add_parked_car((x, z), yaw_deg, style=style, color=color, base_y_override=base)
        return True
    except Exception as e:
        print("car warn:", e)
        return False


def place_car_near(scene, fa, x, z, yaw_deg, style="sedan", color=(192, 195, 198), radius=3.2):
    offs = [(0.0, 0.0)]
    for r in (1.6, 3.2):
        if r > radius + 1e-6:
            break
        for k in range(8):
            a = k * math.tau / 8.0
            offs.append((math.cos(a) * r, math.sin(a) * r))
    for dx, dz in offs:
        if add_car_safe(scene, fa, x + dx, z + dz, yaw_deg, style, color):
            return True
    return False


def add_sign_safe(scene, fa, x, z, yaw_deg, code="Z205", height=2.2):
    """Custom grounded StVO sign: galv post + atlas plate + back + rim + two clamps (zero levitation)."""
    from mapkit.props import STVO_ATLAS_UV
    from mapkit.terrain_math import footprint_min_ground_y, ground_prop_safely
    uv_rect = STVO_ATLAS_UV.get(code)
    if uv_rect is None:
        return False
    if fa.pad(x, z, 0.24):
        return False
    for cb in getattr(scene, "collision_boxes", []) or []:
        aabb = cb.get("aabb")
        if not aabb or len(aabb) < 4:
            continue
        if (aabb[0] - 0.14) <= x <= (aabb[1] + 0.14) and (aabb[2] - 0.14) <= z <= (aabb[3] + 0.14):
            return False
    try:
        gmin = float(footprint_min_ground_y(scene.fsb, x, z, footprint_r=0.45))
        anchor_y = float(ground_prop_safely(scene.fsb, x, z, footprint_r=0.45, embed_m=0.24))
        lx, ly, lz = scene.to_local(x, anchor_y, z)
        z_bot = lz
        z_g = gmin - scene.anchor_y
        pole_top = height + 0.08
        scene.mesh.add_cylinder_world(lx, ly, z_bot, z_g + pole_top, 0.032, "GalvSteelDE", segs=8, cap_top=True)
        if code in ("Z205", "Z101"):
            pw, ph = 0.76, 0.68
        elif code == "Z350":
            pw, ph = 0.62, 0.62
        else:
            pw, ph = 0.66, 0.66
        plate_cy = height - 0.40
        plate_cz = z_g + plate_cy
        rad = math.radians(float(yaw_deg))
        fx, fy = math.cos(rad), math.sin(rad)
        rx, ry = fy, -fx
        front_d, back_d = 0.05, 0.026
        hw_f, hh_f = pw * 0.5, ph * 0.5
        u0, v0, u1, v1 = uv_rect
        p_f = [
            (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz - hh_f),
            (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz - hh_f),
            (lx + fx * front_d + rx * hw_f, ly + fy * front_d + ry * hw_f, plate_cz + hh_f),
            (lx + fx * front_d - rx * hw_f, ly + fy * front_d - ry * hw_f, plate_cz + hh_f),
        ]
        f_idxs = [scene.mesh.add_vert(*q) for q in (p_f[0], p_f[3], p_f[2], p_f[1])]
        scene.mesh.add_face(f_idxs, "StvoSignsAtlasDE", uvs=[(u0, v0), (u0, v1), (u1, v1), (u1, v0)], smooth=False)
        p_b = [
            (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz - hh_f),
            (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz - hh_f),
            (lx + fx * back_d + rx * hw_f, ly + fy * back_d + ry * hw_f, plate_cz + hh_f),
            (lx + fx * back_d - rx * hw_f, ly + fy * back_d - ry * hw_f, plate_cz + hh_f),
        ]
        scene.mesh.add_face([scene.mesh.add_vert(*q) for q in p_b], "SignBackDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        for a_f, b_f, a_b, b_b in (
            (p_f[0], p_f[1], p_b[0], p_b[1]),
            (p_f[1], p_f[2], p_b[1], p_b[2]),
            (p_f[2], p_f[3], p_b[2], p_b[3]),
            (p_f[3], p_f[0], p_b[3], p_b[0]),
        ):
            scene.mesh.add_face([scene.mesh.add_vert(*q) for q in (a_b, b_b, b_f, a_f)], "SignBackDE", smooth=False)
        # two mounting clamps touching pole & plate back at correct height
        for dz in (-0.16, 0.16):
            zc = plate_cz + dz
            scene.mesh.add_box_world((lx - 0.045, ly - 0.045, zc - 0.028), (lx + 0.045, ly + 0.045, zc + 0.028), "GalvSteelDE")
        scene.prop_anchors.append({
            "kind": f"stvo_{code}",
            "pos_xz": (round(x, 2), round(z, 2)),
            "min_ground_y": round(gmin, 3),
            "anchor_y": round(anchor_y, 3),
            "bottom_y": round(anchor_y, 3),
            "embed_m": 0.24,
        })
        return True
    except Exception as e:
        print("sign warn:", e)
        return False


def add_bike_rack(scene, fa, x, z, yaw_rad, n_hoops=3):
    """Custom inverted-U galvanized bike hoops (cheap)."""
    ca, sa = math.cos(yaw_rad), math.sin(yaw_rad)
    pts_chk = [(x, z)]
    for k in range(n_hoops):
        off = (k - (n_hoops - 1) * 0.5) * 0.75
        px = x - sa * off
        pz = z + ca * off
        pts_chk += [(px, pz), (px + 0.35, pz), (px - 0.35, pz)]
    if not pts_free(scene, fa, pts_chk, 0.30, 0.18):
        return False
    gy = scene.ground_y(x, z)
    for k in range(n_hoops):
        off = (k - (n_hoops - 1) * 0.5) * 0.75
        px = x - sa * off
        pz = z + ca * off
        for sgn in (-1.0, 1.0):
            lx = px + ca * sgn * 0.30
            lz = pz + sa * sgn * 0.30
            lp = scene.to_local(lx, gy - 0.15, lz)
            scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 1.05, 0.032, "GalvSteelDE", segs=6, cap_top=True)
        orb_box(scene, px, gy + 0.90, pz, yaw_rad, 0.32, 0.035, 0.07, "GalvSteelDE")
    return True


def add_hedge_safe(scene, fa, pts_xz, height=1.12, width=0.80, seed=42, min_len=3.2):
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if len(pts) < 2:
        return
    step = 0.7
    dense = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        nn = max(1, int(math.ceil(L / step)))
        for k in range(nn + (1 if i == len(pts) - 2 else 0)):
            t = k / float(nn)
            dense.append((ax + (bx - ax) * t, az + (bz - az) * t))
    runs = []
    cur = []
    for x, z in dense:
        ok = not fa.pad(x, z, 1.12)
        if ok:
            for cb in getattr(scene, "collision_boxes", []) or []:
                aabb = cb.get("aabb")
                if aabb and len(aabb) >= 4 and (aabb[0] - 0.9) <= x <= (aabb[1] + 0.9) and (aabb[2] - 0.9) <= z <= (aabb[3] + 0.9):
                    ok = False
                    break
        if ok:
            cur.append((x, z))
        else:
            if len(cur) >= 4:
                runs.append(cur)
            cur = []
    if len(cur) >= 4:
        runs.append(cur)
    placed = 0
    for ri, run in enumerate(runs):
        length = sum(math.hypot(run[i + 1][0] - run[i][0], run[i + 1][1] - run[i][1]) for i in range(len(run) - 1))
        if length < min_len or length > 9.0:
            if length > 9.0:
                run = run[:int(len(run) * 8.0 / length) + 1]
            else:
                continue
        simp = [run[0]]
        if len(run) > 4:
            simp.append(run[len(run) // 2])
        simp.append(run[-1])
        try:
            scene.add_hedge(simp, height=height, width=width, style="privet_trimmed", seed=int(seed) + ri * 17)
            placed += 1
            if placed >= 2:
                break
        except Exception as e:
            print("hedge warn:", e)


# ---------------------------------------------------------------------------
# Cycle 3 helpers: ground decals, compact cars, forecourts, churchyard, signals
# ---------------------------------------------------------------------------

def _max_ground(fsb, x, z):
    try:
        return float(fsb.surface_y(x, z, mode="max_ground"))
    except Exception:
        return float(fsb.hgt_at(x, z))


def _rm_ground_y(fsb, x, z, lift=0.020):
    if fsb.has_asphalt(x, z):
        try:
            return float(fsb.surface_y(x, z, mode="road")) + lift
        except Exception:
            return float(fsb.hgt_at(x, z)) + lift
    h = float(fsb.hgt_at(x, z))
    mg = _max_ground(fsb, x, z)
    if mg > h and (mg - h) <= 0.07:
        return mg + lift
    return h + lift


def emit_ground_strip(scene, fsb, xa, za, xb, zb, width=0.12, mat="RM_BayWhiteDE", lift=0.030, step=1.8):
    """Emit a thin ground-hugging strip (painted RM bay line / yellow kerb mark)."""
    L = math.hypot(xb - xa, zb - za)
    if L < 0.2:
        return
    ux, uz = (xb - xa) / L, (zb - za) / L
    px, pz = -uz * width * 0.5, ux * width * 0.5
    n = max(1, int(math.ceil(L / step)))
    for k in range(n):
        t0, t1 = k / float(n), (k + 1) / float(n)
        c0x, c0z = xa + (xb - xa) * t0, za + (zb - za) * t0
        c1x, c1z = xa + (xb - xa) * t1, za + (zb - za) * t1
        corners = [
            (c0x - px, c0z - pz), (c1x - px, c1z - pz),
            (c1x + px, c1z + pz), (c0x + px, c0z + pz),
        ]
        wpts = [(qx, _rm_ground_y(fsb, qx, qz, lift), qz) for qx, qz in corners]
        emit_poly_w(scene, wpts, mat, want_world=(0.0, 1.0, 0.0))


def add_parking_bay_row(scene, fsb, x0, z0, n_bays, bay_w, depth, along_x=True, mat="RM_BayWhiteDE",
                        front_line=True, spine_line=True):
    """Painted parking bay row: dividers + front & spine lines at live ground +0.020 m."""
    if along_x:
        for k in range(n_bays + 1):
            x = x0 + k * bay_w
            emit_ground_strip(scene, fsb, x, z0, x, z0 + depth, 0.12, mat)
        if spine_line:
            emit_ground_strip(scene, fsb, x0, z0 + depth, x0 + n_bays * bay_w, z0 + depth, 0.12, mat)
        if front_line:
            emit_ground_strip(scene, fsb, x0, z0, x0 + n_bays * bay_w, z0, 0.12, mat)
    else:
        for k in range(n_bays + 1):
            z = z0 + k * bay_w
            emit_ground_strip(scene, fsb, x0, z, x0 + depth, z, 0.12, mat)
        if spine_line:
            emit_ground_strip(scene, fsb, x0 + depth, z0, x0 + depth, z0 + n_bays * bay_w, 0.12, mat)
        if front_line:
            emit_ground_strip(scene, fsb, x0, z0, x0, z0 + n_bays * bay_w, 0.12, mat)


def _car_xform(x, z, yaw_deg, lx, ly):
    rad = math.radians(float(yaw_deg))
    c, s = math.cos(rad), math.sin(rad)
    return (x + lx * c - ly * s, z - (lx * s + ly * c))


def _car_env_ok(scene, fa, x, z, yaw_deg, L=4.46, W=1.78, pad_env=0.26, ignore_ids=()):
    """Body asphalt-free + collision-grid clear (matches mapkit add_parked_car convention)."""
    hx, hy = L * 0.5 + pad_env, W * 0.5 + pad_env
    for lx in (-hx, -hx * 0.5, 0.0, hx * 0.5, hx):
        for ly in (-hy, 0.0, hy):
            qx, qz = _car_xform(x, z, yaw_deg, lx, ly)
            if fa.pad(qx, qz, 0.0):
                return False
    for lx in (-L * 0.4, 0.0, L * 0.4):
        for ly in (-hy, hy):
            qx, qz = _car_xform(x, z, yaw_deg, lx, ly)
            if fa.has(qx, qz):
                return False
    # verify collision-grid orientation (yaw + 90)
    rad2 = math.radians(float(yaw_deg) + 90.0)
    cb, sb = math.cos(rad2), math.sin(rad2)
    for su in (-0.42, 0.0, 0.42):
        for sv in (-0.42, 0.0, 0.42):
            qx = x + su * L * cb - sv * W * sb
            qz = z + su * L * sb + sv * W * cb
            if fa.has(qx, qz):
                return False
    # avoid buildings and other collision boxes
    for cbx in getattr(scene, "collision_boxes", []) or []:
        if ignore_ids and cbx.get("id") in ignore_ids:
            continue
        aabb = cbx.get("aabb")
        if not aabb or len(aabb) < 4:
            continue
        for lx in (-hx, 0.0, hx):
            for ly in (-hy, 0.0, hy):
                qx, qz = _car_xform(x, z, yaw_deg, lx, ly)
                if (aabb[0] - 0.10) <= qx <= (aabb[1] + 0.10) and (aabb[2] - 0.10) <= qz <= (aabb[3] + 0.10):
                    return False
    return True


def add_compact_car(scene, fsb, x, z, yaw_deg=0.0, style="sedan", color=(160, 164, 170), register_collider=True):
    """Cycle 4 sculpted ~280-vert parked car: 7-point sloped-hood/trunk side profile
    extruded across 3 width stations (crowned roof, tapered glass, sloped hood/windshield),
    4 wheel-arch eyebrows + 4 wheel cylinders with hubcap discs, side mirrors, head/tail lights.
    """
    from mapkit.terrain_math import footprint_min_ground_y
    style = str(style).lower()
    if style == "van":
        L, W, hb, hc, cab_len, cab_off = 4.90, 1.92, 0.92, 0.74, 4.90 * 0.68, -0.16
    elif style == "wagon":
        L, W, hb, hc, cab_len, cab_off = 4.62, 1.80, 0.70, 0.58, 4.62 * 0.55, -0.24
    else:
        L, W, hb, hc, cab_len, cab_off = 4.46, 1.78, 0.68, 0.56, 4.46 * 0.46, -0.10
    gmin = float(footprint_min_ground_y(fsb, x, z, footprint_r=2.05))
    wg = []
    for wa, sb in ((-L * 0.30, -1.0), (-L * 0.30, 1.0), (L * 0.30, -1.0), (L * 0.30, 1.0)):
        qx, qz = _car_xform(x, z, yaw_deg, wa, sb * (W * 0.5 - 0.10))
        wg.append(_max_ground(fsb, qx, qz))
    y_avg = sum(wg) / 4.0
    y0 = y_avg + 0.004
    paint = scene.mat_bank.register_car_paint(tuple(float(c) / 255.0 for c in color[:3]))
    mb = scene.mat_bank
    mb.register_solid_mat("CarGlassTintDE", (0.045, 0.060, 0.078), 0.20, 0.15, 0.56)
    mb.register_solid_mat("CarLightWhiteDE", (0.86, 0.87, 0.82), 0.30, 0.05, 0.50)
    mb.register_solid_mat("CarLightRedDE", (0.62, 0.06, 0.05), 0.36, 0.05, 0.42)
    mb.register_solid_mat("CarDarkTrimDE", (0.035, 0.037, 0.040), 0.70, 0.10, 0.22)

    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def wpt(lx, yh, ly):
        qx, qz = _car_xform(x, z, yaw_deg, lx, ly)
        return (qx, y0 + yh, qz)

    def quad_auto(mat, w_pts, smooth=False):
        """Emit world quad auto-oriented outward by centroid-minus-axis heuristic; caller passes
        explicit outward direction via want_world."""
        pass

    # Side profile points (lx, z_height) ordered along car length from rear to front
    z_bot = 0.24
    z_belt = z_bot + hb
    z_roof = z_belt + hc
    if style == "van":
        prof = [(-L * 0.50, 0.52), (-L * 0.47, 0.98), (-L * 0.46, z_belt + hc * 0.92), (-L * 0.20, z_roof),
                (L * 0.20, z_roof), (L * 0.29, z_roof - 0.10), (L * 0.40, z_belt + 0.04), (L * 0.49, 0.84), (L * 0.50, 0.54)]
    elif style == "wagon":
        prof = [(-L * 0.50, 0.58), (-L * 0.44, z_belt - 0.10), (-L * 0.34, z_belt + 0.02), (-L * 0.20, z_roof - 0.04),
                (L * 0.05, z_roof), (L * 0.22, z_roof - 0.08), (L * 0.37, z_belt + 0.02), (L * 0.48, z_belt - 0.20), (L * 0.50, 0.50)]
    else:
        prof = [(-L * 0.50, 0.56), (-L * 0.43, z_belt - 0.08), (-L * 0.31, z_belt + 0.02), (-L * 0.15, z_roof - 0.02),
                (L * 0.03, z_roof), (L * 0.21, z_belt + 0.02), (L * 0.37, z_belt - 0.14), (L * 0.47, z_belt - 0.30), (L * 0.50, 0.48)]
    n_p = len(prof)
    # Width stations: (-1 left body side, +1 right) and narrow roof crown center offset
    # Build closed loft: 3 longitudinal strips across width: left side bottom -> left shoulder -> roof center -> right shoulder -> right side bottom
    # Simpler robust topology: 3 width columns at y = [-W/2, 0, +W/2], top profile changes: sides sit at z_belt for cabin, roof center at z_roof.
    # Create ring at each longitudinal station with 6 points: (botL, beltL, roofL, roofR, beltR, botR)
    rings = []
    sta_geo = []
    for (lx, zp) in prof:
        is_cabin_end = zp > z_belt - 0.02
        if is_cabin_end:
            z_side = z_belt
            z_top = zp
            hw_bot = W * 0.46
            hw_belt = W * 0.50
            hw_roof = W * 0.37
        else:
            # hood / trunk / bumper: shoulder height == top height, no separate glass band
            z_side = zp - 0.008
            z_top = zp
            hw_bot = W * 0.44
            hw_belt = W * 0.48
            hw_roof = W * 0.46
        sta_geo.append((float(lx), float(z_bot), float(z_side), float(z_top), float(hw_bot), float(hw_belt), float(hw_roof), bool(is_cabin_end)))
        pts_l = [
            (lx, z_bot, -hw_bot), (lx, z_side, -hw_belt), (lx, z_top, -hw_roof),
            (lx, z_top, hw_roof), (lx, z_side, hw_belt), (lx, z_bot, hw_bot),
        ]
        # convert to local verts (consistent per-vertex UVs let glTF export share verts along the loft)
        ring = []
        vs = []
        u_l = 0.06 + 0.88 * (lx / L + 0.5)
        for k_k, (q_lx, q_z, q_ly) in enumerate(pts_l):
            wp = wpt(q_lx, q_z, q_ly)
            lp = scene.to_local(*wp)
            uv_k = (u_l, 0.04 + 0.92 * (k_k / 5.0))
            vs.append((scene.mesh.add_vert(*lp), lp, uv_k))
        rings.append((vs, (lx, z_belt, 0.0), is_cabin_end))
    # side/top faces: connect 6-point rings around perimeter (closed loop omits bottom face? include bottom as well)
    for i in range(len(rings) - 1):
        ra, _ca, cab_a = rings[i]
        rb, _cb, cab_b = rings[i + 1]
        mid_w = 0.5 * (prof[i][0] + prof[i + 1][0])
        # perimeter order around cross-section (clockwise looking from +X):
        # 0 botL -> 1 beltL -> 2 roofL -> 3 roofR -> 4 beltR -> 5 botR -> close to 0
        edges = [(0, 1, "left"), (1, 2, "left_top"), (2, 3, "top"), (3, 4, "right_top"), (4, 5, "right"), (5, 0, "bottom")]
        for (ia, ib, kind) in edges:
            pa, pb = ra[ia][1], ra[ib][1]
            pc, pd = rb[ib][1], rb[ia][1]
            uva, uvb, uvc, uvd = ra[ia][2], ra[ib][2], rb[ib][2], rb[ia][2]
            if kind == "left":
                want = (sa, 0.0, ca)
            elif kind == "right":
                want = (-sa, 0.0, -ca)
            elif kind == "top":
                want = (0.0, 1.0, 0.0)
            elif kind == "bottom":
                want = (0.0, -1.0, 0.0)
            else:
                # left_top / right_top: sloped glasshouse strip (upper side)
                if kind == "left_top":
                    want = (sa * 0.55, 0.55, ca * 0.55)
                else:
                    want = (-sa * 0.55, 0.55, -ca * 0.55)
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            wl = _wdir_to_local(want[0], want[1], want[2])
            if kind in ("left_top", "right_top") and cab_a and cab_b:
                mat_k = "CarGlassTintDE"
            else:
                mat_k = paint
            if (nx_ * wl[0] + ny_ * wl[1] + nz_ * wl[2]) >= 0:
                idxs = (ra[ia][0], ra[ib][0], rb[ib][0], rb[ia][0])
                uvs_k = [uva, uvb, uvc, uvd]
            else:
                idxs = (ra[ib][0], ra[ia][0], rb[ia][0], rb[ib][0])
                uvs_k = [uvb, uva, uvd, uvc]
            scene.mesh.add_face(idxs, mat_k, uvs=uvs_k, smooth=True)
        # windshield / rear window glass over top strip when profile slopes steeply
        dz_slope = abs(prof[i + 1][1] - prof[i][1])
        dx_slope = abs(prof[i + 1][0] - prof[i][0])
        if dx_slope > 0.2 and dz_slope > 0.22 and mid_w > cab_off - 1.0:
            ia, ib = 2, 3
            pa, pb = ra[ia][1], ra[ib][1]
            pc, pd = rb[ib][1], rb[ia][1]
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            wl = _wdir_to_local(0.0, 1.0, 0.0)
            # emit glass slightly above surface (offset +0.012 up) replacing roof strip only for slope segments
            gpa = (pa[0], pa[1] + 0.012, pa[2])
            gpb = (pb[0], pb[1] + 0.012, pb[2])
            gpc = (pc[0], pc[1] + 0.012, pc[2])
            gpd = (pd[0], pd[1] + 0.012, pd[2])
            vs2 = [scene.mesh.add_vert(*q) for q in (gpa, gpb, gpc, gpd)]
            idxs = (vs2[0], vs2[1], vs2[2], vs2[3]) if (nx_ * wl[0] + ny_ * wl[1] + nz_ * wl[2]) >= 0 else (vs2[1], vs2[0], vs2[3], vs2[2])
            scene.mesh.add_face(idxs, "CarGlassTintDE", uvs=[(0.1, 0.2), (0.9, 0.2), (0.9, 0.8), (0.1, 0.8)], smooth=True)

    # End caps (rear at ring[0], front at ring[-1]): 6-vertex polygon split into 2 quads
    # Cycle 6: omit bottom cap strip (hidden by ground shadow, saves 1 quad/car)
    for ri_end, sign_x in ((0, -1.0), (len(rings) - 1, 1.0)):
        vs, _, _ = rings[ri_end]
        want = (ca * sign_x, 0.0, -sa * sign_x)
        wl = _wdir_to_local(want[0], want[1], want[2])
        for fidx in ((1, 2, 3, 4),):
            pa, pb, pc, pd = [vs[k][1] for k in fidx]
            e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
            nx_ = e1[1] * e2[2] - e1[2] * e2[1]
            ny_ = e1[2] * e2[0] - e1[0] * e2[2]
            nz_ = e1[0] * e2[1] - e1[1] * e2[0]
            idxs = [vs[k][0] for k in fidx] if (nx_ * wl[0] + ny_ * wl[1] + nz_ * wl[2]) >= 0 else [vs[k][0] for k in reversed(fidx)]
            uvs_cap = [vs[k][2] for k in fidx] if (nx_ * wl[0] + ny_ * wl[1] + nz_ * wl[2]) >= 0 else [vs[k][2] for k in reversed(fidx)]
            # rear window/tailgate glass on upper face for wagon/van/hb
            mat_e = paint
            if fidx == (1, 2, 3, 4) and ri_end == 0 and style in ("wagon", "van"):
                mat_e = "CarGlassTintDE"
            scene.mesh.add_face(idxs, mat_e, uvs=uvs_cap, smooth=True)

    def shared_box(cxw, cyw, czw, yawr, hx, hz, y0b, y1b, mat):
        ca_, sa_ = math.cos(yawr), math.sin(yawr)
        corners = []
        for (lx, lz) in ((-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)):
            corners.append((cxw + lx * ca_ - lz * sa_, czw + lx * sa_ + lz * ca_))
        vb = [scene.mesh.add_vert(*scene.to_local(px_, y0b, pz_)) for px_, pz_ in corners]
        vt = [scene.mesh.add_vert(*scene.to_local(px_, y1b, pz_)) for px_, pz_ in corners]
        def fq(ids, mat_, uv=None):
            scene.mesh.add_face(ids, mat_, uvs=uv or [(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
        fq([vb[0], vb[3], vb[2], vb[1]], mat)
        fq([vt[0], vt[1], vt[2], vt[3]], mat)
        fq([vb[0], vb[1], vt[1], vt[0]], mat)
        fq([vb[1], vb[2], vt[2], vt[1]], mat)
        fq([vb[2], vb[3], vt[3], vt[2]], mat)
        fq([vb[3], vb[0], vt[0], vt[3]], mat)

    # 4 wheels: compact 6-sided drum (shared ring verts) + hubcap fan + dark wheel-arch eyebrow
    wr = 0.31 if style != "van" else 0.34
    for wa in (-L * 0.30, L * 0.30):
        for sb in (-1.0, 1.0):
            wl_y = sb * (W * 0.5 - 0.105)
            cxw, czw = _car_xform(x, z, yaw_deg, wa, wl_y)
            outer = []; inner = []
            for k in range(6):
                ang = math.tau * k / 6.0
                lx_ = wa + math.cos(ang) * wr
                lz_ = y0 + wr + math.sin(ang) * wr
                po = _car_xform(x, z, yaw_deg, lx_, wl_y + sb * 0.10)
                pi = _car_xform(x, z, yaw_deg, lx_, wl_y - sb * 0.10)
                outer.append(scene.mesh.add_vert(*scene.to_local(po[0], lz_, po[1])))
                inner.append(scene.mesh.add_vert(*scene.to_local(pi[0], lz_, pi[1])))
            co = scene.mesh.add_vert(*scene.to_local(cxw, y0 + wr, czw))
            # tread + outer disc (inner disc omitted: hidden inside the body, saves ~72 exported verts/car)
            for k in range(6):
                kn = (k + 1) % 6
                scene.mesh.add_face((outer[k], outer[kn], inner[kn], inner[k]), "CarTireDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=True)
                if sb > 0:
                    scene.mesh.add_face((co, outer[k], outer[kn]), "CarTireDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
                else:
                    scene.mesh.add_face((co, outer[kn], outer[k]), "CarTireDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
            # hubcap disc on outboard side (6 shared verts + center, slightly proud)
            hc_ids = []
            for k in range(6):
                ang = math.tau * k / 6.0
                lx_ = wa + math.cos(ang) * 0.165
                lz_ = y0 + wr + math.sin(ang) * 0.165
                po = _car_xform(x, z, yaw_deg, lx_, wl_y + sb * 0.108)
                hc_ids.append(scene.mesh.add_vert(*scene.to_local(po[0], lz_, po[1])))
            c2 = _car_xform(x, z, yaw_deg, wa, wl_y + sb * 0.112)
            hc_c = scene.mesh.add_vert(*scene.to_local(c2[0], y0 + wr, c2[1]))
            for k in range(6):
                kn = (k + 1) % 6
                if sb > 0:
                    scene.mesh.add_face((hc_c, hc_ids[kn], hc_ids[k]), "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
                else:
                    scene.mesh.add_face((hc_c, hc_ids[k], hc_ids[kn]), "CarRimDE", uvs=[(0.5, 0.5), (0, 0), (1, 0)], smooth=False)
            # wheel-arch eyebrow: single 4-vert dark trim quad proud of the body side (24 -> 4 verts)
            yc_w = y0 + wr + wr * 0.84
            ey_lo, ey_hi = yc_w - 0.042, yc_w + 0.042
            ex0, ex1 = wa - wr * 0.86, wa + wr * 0.86
            ely = sb * (W * 0.5 + 0.012)
            n_out = (-sa * sb, 0.0, -ca * sb)
            q_ey = [
                wpt(ex0, ey_lo - y0, ely), wpt(ex1, ey_lo - y0, ely),
                wpt(ex1, ey_hi - y0, ely), wpt(ex0, ey_hi - y0, ely),
            ]
            emit_poly_w(scene, q_ey, "CarDarkTrimDE", want_world=n_out)

    # Side mirror pods: two 4-vert quads (outer + inner face) instead of 24-vert boxes
    mx = L * 0.17 if style != "van" else L * 0.33
    for sb in (-1.0, 1.0):
        ly_o = sb * (W * 0.5 + 0.105)
        ly_i = sb * (W * 0.5 + 0.030)
        ym0, ym1 = y0 + z_belt + 0.03, y0 + z_belt + 0.135
        exm = [mx - 0.085, mx + 0.085]
        n_out = (-sa * sb, 0.0, -ca * sb)
        qo = [(wpt(exm[0], ym0 - y0, ly_o)[0], ym0, wpt(exm[0], ym0 - y0, ly_o)[2]),
              (wpt(exm[1], ym0 - y0, ly_o)[0], ym0, wpt(exm[1], ym0 - y0, ly_o)[2]),
              (wpt(exm[1], ym1 - y0, ly_o)[0], ym1, wpt(exm[1], ym1 - y0, ly_o)[2]),
              (wpt(exm[0], ym1 - y0, ly_o)[0], ym1, wpt(exm[0], ym1 - y0, ly_o)[2])]
        emit_poly_w(scene, qo, paint, want_world=n_out)
        qi = [(wpt(exm[0], ym0 - y0, ly_i)[0], ym0, wpt(exm[0], ym0 - y0, ly_i)[2]),
              (wpt(exm[1], ym0 - y0, ly_i)[0], ym0, wpt(exm[1], ym0 - y0, ly_i)[2]),
              (wpt(exm[1], ym1 - y0, ly_i)[0], ym1, wpt(exm[1], ym1 - y0, ly_i)[2]),
              (wpt(exm[0], ym1 - y0, ly_i)[0], ym1, wpt(exm[0], ym1 - y0, ly_i)[2])]
        emit_poly_w(scene, qi, "CarDarkTrimDE", want_world=(-n_out[0], 0.0, -n_out[2]))

    # ---------------- Cycle 5 close-range car polish ----------------
    # 1) Painted A/B/C pillars over the side glasshouse strips
    cab_segs = [i for i in range(len(prof) - 1) if sta_geo[i][7] and sta_geo[i + 1][7]]
    if cab_segs:
        specs = [(cab_segs[0], 0.10, 0.24)]
        if len(cab_segs) >= 3:
            specs.append((cab_segs[len(cab_segs) // 2], 0.44, 0.58))
        else:
            specs.append((cab_segs[0], 0.58, 0.70))
        specs.append((cab_segs[-1], 0.74, 0.90))
        for sb in (-1.0, 1.0):
            y_belt_p = sb * (W * 0.50 + 0.014)
            y_roof_p = sb * (W * 0.37 + 0.014)
            n_want = (-sa * sb, 0.35, -ca * sb)
            for (si, t0, t1) in specs:
                lx0, zp0 = prof[si]
                lx1, zp1 = prof[si + 1]
                la = lx0 + (lx1 - lx0) * t0
                lb = lx0 + (lx1 - lx0) * t1
                za = zp0 + (zp1 - zp0) * t0
                zb_ = zp0 + (zp1 - zp0) * t1
                pts_p = [wpt(la, z_belt, y_belt_p), wpt(lb, z_belt, y_belt_p),
                         wpt(lb, zb_, y_roof_p), wpt(la, za, y_roof_p)]
                emit_poly_w(scene, pts_p, paint, want_world=n_want)

    # 2) Inset grille / bumper valance / license plates / lamps on bow & stern
    def _cap_quad(end, z0_, z1_, hw_, mat_, off_=0.014, lat_c=0.0):
        xc = end * (L * 0.50 + off_)
        pts_c = [wpt(xc, z0_, lat_c - hw_), wpt(xc, z0_, lat_c + hw_),
                 wpt(xc, z1_, lat_c + hw_), wpt(xc, z1_, lat_c - hw_)]
        emit_poly_w(scene, pts_c, mat_, want_world=(ca * end, 0.0, -sa * end))

    def _fascia_decal(seg_i, t0_, t1_, u0_, u1_, mat_, off_=0.016, want=(ca, 0.25, -sa)):
        lx0_, zp0_ = prof[seg_i]
        lx1_, zp1_ = prof[seg_i + 1]
        dx_ = lx1_ - lx0_
        dz_ = zp1_ - zp0_
        Ln_ = math.hypot(dx_, dz_) or 1.0
        nlx_ = -(dz_ / Ln_) * off_
        nz_ = (dx_ / Ln_) * off_

        def fpt_(t_, u_):
            return wpt(lx0_ + dx_ * t_ + nlx_, zp0_ + dz_ * t_ + nz_, u_ * (W * 0.46))
        pts_f = [fpt_(t0_, u0_), fpt_(t1_, u0_), fpt_(t1_, u1_), fpt_(t0_, u1_)]
        emit_poly_w(scene, pts_f, mat_, want_world=want)

    zb_ = float(z_bot)
    cap_f = float(prof[-1][1])
    cap_r = float(prof[0][1])
    # front: dark bumper valance, white plate, dark grille, headlights on sloped fascia
    _cap_quad(1.0, zb_ + 0.005, zb_ + 0.055, W * 0.41, "CarDarkTrimDE", 0.012)
    z1pf = min(cap_f - 0.080, zb_ + 0.060 + 0.105)
    _cap_quad(1.0, zb_ + 0.060, z1pf, 0.25, "CarPlateDE", 0.020)
    _cap_quad(1.0, z1pf + 0.006, cap_f - 0.008, W * 0.31, "CarDarkTrimDE", 0.012)
    fi_seg = len(prof) - 2
    for sb in (-1.0, 1.0):
        u0_, u1_ = (0.34, 0.64) if sb > 0 else (-0.64, -0.34)
        _fascia_decal(fi_seg, 0.18, 0.58, u0_, u1_, "CarLightWhiteDE", 0.017, (ca, 0.25, -sa))
    # rear: dark bumper valance, white plate, red tail lamps
    _cap_quad(-1.0, zb_ + 0.005, zb_ + 0.055, W * 0.41, "CarDarkTrimDE", 0.012)
    z1pr = min(cap_r - 0.120, zb_ + 0.060 + 0.105)
    _cap_quad(-1.0, zb_ + 0.060, z1pr, 0.25, "CarPlateDE", 0.020)
    for sb in (-1.0, 1.0):
        _cap_quad(-1.0, cap_r - 0.115, cap_r - 0.020, W * 0.145, "CarLightRedDE", 0.016, lat_c=sb * W * 0.31)
    if register_collider:
        scene.register_collision_box(
            f"{scene.name}_ccar_{len(scene.collision_boxes) + 1:03d}", "vehicle",
            round(x, 2), round(z, 2), L, W, float(yaw_deg) + 90.0, y0, 1.45)
    return True


def add_compact_car_safe(scene, fa, fsb, x, z, yaw_deg, style="sedan", color=(160, 164, 170), min_tree_sep=1.8):
    if not _car_env_ok(scene, fa, x, z, yaw_deg, L=4.46 if style != "van" else 4.9, W=1.78 if style != "van" else 1.92):
        return False
    for tx, tz in getattr(scene, "_tree_pts", []):
        if math.hypot(tx - x, tz - z) < min_tree_sep:
            return False
    try:
        add_compact_car(scene, fsb, x, z, yaw_deg, style=style, color=color)
        return True
    except Exception as e:
        print("  [compact car warn]", e)
        return False


def add_ev_charger(scene, fa, fsb, x, z, yaw_deg=0.0):
    """Compact DC/AC EV charging pedestal with screen, cable & concrete plinth (grounded)."""
    pts_chk = [(x, z)]
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for lx, ly in ((0.35, 0.0), (-0.35, 0.0), (0.0, 0.35), (0.0, -0.35)):
        pts_chk.append((x + lx * ca - ly * sa, z - (lx * sa + ly * ca)))
    if not pts_free(scene, fa, pts_chk, 0.34, 0.22):
        return False
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(fsb, x, z, footprint_r=0.40))
    # plinth + pedestal
    orb_box(scene, x, gy + 0.02, z, rad, 0.26, 0.20, 0.34, "concrete_conc")
    orb_box(scene, x, gy + 0.85, z, rad, 0.21, 0.16, 1.50, "WhiteFrameDE")
    orb_box(scene, x, gy + 0.92, z, rad, 0.225, 0.175, 0.86, "KS031PlayBlueDE")
    orb_box(scene, x, gy + 1.63, z, rad, 0.235, 0.185, 0.09, "KS031ChurchDarkTrim")
    # screen + connector socket on both sides (supported by pedestal)
    fr_f = {"p0": (x + (-sa) * 0.0 + ca * 0.0, z), "ux": ca, "uz": -sa, "nx": -sa, "nz": -ca, "L": 0.4}
    for sgn in (1.0, -1.0):
        nxw, nzw = -sa * sgn, -ca * sgn
        cxp, czp = x + nxw * 0.232, z + nzw * 0.232
        ux, uz = ca, -sa
        q = [
            (cxp - ux * 0.13, gy + 1.08, czp - uz * 0.13),
            (cxp + ux * 0.13, gy + 1.08, czp + uz * 0.13),
            (cxp + ux * 0.13, gy + 1.32, czp + uz * 0.13),
            (cxp - ux * 0.13, gy + 1.32, czp - uz * 0.13),
        ]
        emit_poly_w(scene, q, "MeterScreenDE", want_world=(nxw, 0.0, nzw))
        q2 = [
            (cxp - ux * 0.05, gy + 0.52, czp - uz * 0.05),
            (cxp + ux * 0.05, gy + 0.52, czp + uz * 0.05),
            (cxp + ux * 0.05, gy + 0.70, czp + uz * 0.05),
            (cxp - ux * 0.05, gy + 0.70, czp - uz * 0.05),
        ]
        emit_poly_w(scene, q2, "KS031ChurchDarkTrim", want_world=(nxw, 0.0, nzw))
    if not fa.has(x, z):
        scene.register_collision_box(f"{scene.name}_ev_{len(scene.collision_boxes) + 1:03d}", "sign",
                                     round(x, 2), round(z, 2), 0.50, 0.40, yaw_deg, gy - 0.3, 1.8)
    return True


def add_cart_corral(scene, fa, fsb, x, z, yaw_deg=0.0, sign_text="LIDL", sign_bg=(250, 225, 10), sign_fg=(18, 66, 158), length=2.3, width=0.95):
    """Steel shopping-cart corral: concrete sill, 4 galvanized posts, 2 rail rings, header sign."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def wp(lx, ly):
        return (x + lx * ca - ly * sa, z - (lx * sa + ly * ca))

    pts_chk = [wp(lx, ly) for lx in (-length * 0.5, 0, length * 0.5) for ly in (-width * 0.5, 0, width * 0.5)]
    if not pts_free(scene, fa, pts_chk, 0.32, 0.24):
        return False
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(fsb, x, z, footprint_r=1.1))
    orb_box(scene, x, gy + 0.03, z, rad, length * 0.5, width * 0.5, 0.14, "concrete_conc")
    for sx in (-length * 0.5 + 0.06, length * 0.5 - 0.06):
        for sy in (-width * 0.5 + 0.05, width * 0.5 - 0.05):
            cxp, czp = wp(sx, sy)
            lp = scene.to_local(cxp, gy - 0.20, czp)
            # cylinder axis local Z: add_cylinder_world(cx,cy,z0,z1,...) uses local x,y, z0/z1
            scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.20 + 1.05, 0.028, "GalvSteelDE", segs=5, cap_top=True)
    for yr in (gy + 1.02, gy + 0.56):
        for sy in (-width * 0.5 + 0.03, width * 0.5 - 0.03):
            cxp, czp = wp(0.0, sy)
            orb_box(scene, cxp, yr, czp, rad, length * 0.5, 0.035, 0.055, "GalvSteelDE")
        for sx in (-length * 0.5 + 0.03, length * 0.5 - 0.03):
            cxp, czp = wp(sx, 0.0)
            orb_box(scene, cxp, yr, czp, rad, 0.035, width * 0.5, 0.055, "GalvSteelDE")
    # header panel + sign texture on both long sides
    try:
        key = scene.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=sign_bg, fg_rgb=sign_fg)
        for sgn in (1.0, -1.0):
            nxw, nzw = -sa * sgn, -ca * sgn
            cxp, czp = x + nxw * (width * 0.5 + 0.02), z + nzw * (width * 0.5 + 0.02)
            ux, uz = ca, -sa
            hw = length * 0.30
            y0h, y1h = gy + 0.86, gy + 1.18
            q = [(cxp - ux * hw, y0h, czp - uz * hw), (cxp + ux * hw, y0h, czp + uz * hw),
                 (cxp + ux * hw, y1h, czp + uz * hw), (cxp - ux * hw, y1h, czp - uz * hw)]
            emit_poly_w(scene, q, key, want_world=(nxw, 0.0, nzw), uv_rect=(0.0, 0.0, 1.0, 1.0))
    except Exception:
        pass
    if not fa.pad(x, z, 0.45):
        scene.register_collision_box(f"{scene.name}_corral_{len(scene.collision_boxes) + 1:03d}", "fence",
                                     round(x, 2), round(z, 2), length, width, yaw_deg, gy - 0.2, 1.25)
    return True


def add_steel_railing(scene, fa, fsb, pts_xz, height=1.02, spacing=1.9, mat="GalvSteelDE"):
    """Grounded steel post-and-rail fence along polyline; skips points near asphalt/buildings."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    placed = 0
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 0.8:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nseg = max(1, int(math.ceil(L / spacing)))
        # check whole segment off-road & clear before placing each sub span
        ok_all = True
        for k in range(nseg + 1):
            px, pz = ax + (bx - ax) * k / nseg, az + (bz - az) * k / nseg
            if not pts_free(scene, fa, [(px, pz), (px + 0.25, pz), (px - 0.25, pz), (px, pz + 0.25), (px, pz - 0.25)], 0.30, 0.20):
                ok_all = False
                break
        if not ok_all:
            continue
        yaw = math.atan2(-uz, ux)
        for k in range(nseg + 1):
            px, pz = ax + (bx - ax) * k / nseg, az + (bz - az) * k / nseg
            gy = scene.ground_y(px, pz)
            lp = scene.to_local(px, gy - 0.24, pz)
            scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.24 + height, 0.030, mat, segs=5, cap_top=True)
        for yr in (height - 0.05, height * 0.52):
            mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
            gy = scene.ground_y(mx, mz)
            rad = math.atan2(-uz, ux)
            orb_box(scene, mx, gy + yr, mz, rad, L * 0.5, 0.028, 0.055, mat)
        placed += 1
    return placed


def add_dock_leveler(scene, fr, du, wall_plinth_y, width=2.6, depth=2.2, gy_apron=None):
    """Loading-dock leveler deck + steel lip + yellow safety edges attached to facade frame."""
    # leveler deck as face box at threshold, slight downward slope via thin box stack
    y0 = wall_plinth_y + 0.02
    emit_face_box(scene, fr, du - width * 0.5, du + width * 0.5, y0 - 0.12, y0 + 0.0, 0.05, 0.30, "GalvSteelDE")
    # hinged steel lip plate extending onto apron
    lip_w = width * 0.84
    emit_face_box(scene, fr, du - lip_w * 0.5, du + lip_w * 0.5, y0 - 0.07, y0 - 0.015, 0.30, min(depth, 1.15), "GalvSteelDE")
    # yellow safety edge strips on lip sides + rubber dock bumpers at jambs
    for sgn in (-1.0, 1.0):
        emit_face_box(scene, fr, du + sgn * (lip_w * 0.5 - 0.10) - 0.06, du + sgn * (lip_w * 0.5 - 0.10) + 0.06,
                      y0 - 0.035, y0 + 0.005, 0.30, min(depth, 1.15) - 0.04, "DockYellowDE")
        emit_face_box(scene, fr, du + sgn * (width * 0.5 + 0.16) - 0.15, du + sgn * (width * 0.5 + 0.16) + 0.15,
                      y0 - 1.05, y0 - 0.15, 0.02, 0.30, "DockRubberDE")
        emit_face_box(scene, fr, du + sgn * (width * 0.5 + 0.16) - 0.17, du + sgn * (width * 0.5 + 0.16) + 0.17,
                      y0 - 0.38, y0 - 0.20, 0.06, 0.36, "DockYellowDE")
    # twin steel guide tracks on apron
    for sgn in (-1.0, 1.0):
        emit_face_box(scene, fr, du + sgn * (lip_w * 0.5 - 0.34) - 0.05, du + sgn * (lip_w * 0.5 - 0.34) + 0.05,
                      y0 - 0.24, y0 - 0.02, 0.35, min(depth, 1.05), "DarkMetalFrameDE")


def add_bollard_compact(scene, fa, fsb, x, z, h=0.92, mat="KS031ChurchDarkTrim", radius=0.065, collider=False):
    if not pts_free(scene, fa, [(x, z), (x + 0.22, z), (x - 0.22, z), (x, z + 0.22), (x, z - 0.22)], 0.24, 0.12):
        return False
    gy = scene.ground_y(x, z)
    lp = scene.to_local(x, gy - 0.22, z)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.22 + h, radius, mat, segs=6, cap_top=True)
    # reflective white band near top (supported by post)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2] + 0.22 + h - 0.20, lp[2] + 0.22 + h - 0.10, radius + 0.008, "WhiteFrameDE", segs=6, cap_top=False)
    if collider and not fa.pad(x, z, 0.25):
        scene.register_collision_box(f"{scene.name}_bol_{len(scene.collision_boxes) + 1:03d}", "sign",
                                     round(x, 2), round(z, 2), 0.28, 0.28, 0.0, gy - 0.15, h + 0.2)
    return True


def add_parking_meter(scene, fa, fsb, x, z, yaw_deg=0.0):
    """Compact German Parkscheinautomat: dark post, blue cabinet, screen, solar cap, white P."""
    if not pts_free(scene, fa, [(x, z), (x + 0.26, z), (x - 0.26, z), (x, z + 0.26), (x, z - 0.26)], 0.30, 0.18):
        return False
    for tx, tz in getattr(scene, "_tree_pts", []):
        if math.hypot(tx - x, tz - z) < 1.5:
            return False
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(fsb, x, z, footprint_r=0.40))
    rad = math.radians(yaw_deg)
    # buried post + base collar
    lp = scene.to_local(x, gy - 0.28, z)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.28 + 1.06, 0.052, "GalvSteelDE", segs=6, cap_top=True)
    # cabinet, cap
    orb_box(scene, x, gy + 1.26, z, rad, 0.16, 0.115, 0.46, "MeterBlueDE")
    orb_box(scene, x, gy + 1.52, z, rad, 0.185, 0.14, 0.055, "SolarPVDE")
    ca, sa = math.cos(rad), math.sin(rad)
    nxw, nzw = -sa, -ca
    ux, uz = ca, -sa
    # front face screen + coin panel + white P glyph
    fx, fz = x + nxw * 0.122, z + nzw * 0.122
    q = [(fx - ux * 0.095, gy + 1.29, fz - uz * 0.095), (fx + ux * 0.095, gy + 1.29, fz + uz * 0.095),
         (fx + ux * 0.095, gy + 1.41, fz + uz * 0.095), (fx - ux * 0.095, gy + 1.41, fz - uz * 0.095)]
    emit_poly_w(scene, q, "MeterScreenDE", want_world=(nxw, 0.0, nzw))
    # white P badge near top of cabinet
    bx, bz = fx + nxw * 0.006, fz + nzw * 0.006
    y_p = gy + 1.20
    emit_poly_w(scene, [(bx - ux * 0.07, y_p - 0.09, bz - uz * 0.07), (bx + ux * 0.07, y_p - 0.09, bz + uz * 0.07),
                        (bx + ux * 0.07, y_p + 0.09, bz + uz * 0.07), (bx - ux * 0.07, y_p + 0.09, bz - uz * 0.07)],
                "WhiteFrameDE", want_world=(nxw, 0.0, nzw))
    emit_poly_w(scene, [(bx - ux * 0.028 - nxw * 0.004, y_p - 0.065, bz - uz * 0.028 - nzw * 0.004),
                        (bx + ux * 0.010 - nxw * 0.004, y_p - 0.065, bz + uz * 0.010 - nzw * 0.004),
                        (bx + ux * 0.010 - nxw * 0.004, y_p + 0.065, bz + uz * 0.010 - nzw * 0.004),
                        (bx - ux * 0.028 - nxw * 0.004, y_p + 0.065, bz - uz * 0.028 - nzw * 0.004)],
                "MeterBlueDE", want_world=(nxw, 0.0, nzw))
    if not fa.pad(x, z, 0.22):
        scene.register_collision_box(f"{scene.name}_pm_{len(scene.collision_boxes) + 1:03d}", "sign",
                                     round(x, 2), round(z, 2), 0.34, 0.28, yaw_deg, gy - 0.25, 1.65)
    return True


def add_traffic_signal(scene, fa, fsb, x, z, yaw_deg=0.0, ped_only=False, cantilever_dir=None, cantilever_len=5.0):
    """Grounded German traffic signal mast: concrete collar, galvanized pole, 3-lens head or ped head,
    optional cantilever arm + overhead head (all >5.35 m above any overhanging asphalt)."""
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(fsb, x, z, footprint_r=0.45))
    # pole base must be strictly off asphalt (with small margin)
    if fa.pad(x, z, 0.26):
        return False
    for cb in getattr(scene, "collision_boxes", []) or []:
        aabb = cb.get("aabb")
        if aabb and len(aabb) >= 4 and (aabb[0] - 0.24) <= x <= (aabb[1] + 0.24) and (aabb[2] - 0.24) <= z <= (aabb[3] + 0.24):
            return False
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    def wp(lx, ly):
        return (x + lx * ca - ly * sa, z - (lx * sa + ly * ca))
    # pole top
    pole_top = gy + (3.0 if ped_only else 4.1)
    arm_y = None
    arm_unit = None
    if cantilever_dir is not None and not ped_only:
        dl = math.hypot(cantilever_dir[0], cantilever_dir[1]) or 1.0
        arm_unit = (cantilever_dir[0] / dl, cantilever_dir[1] / dl)
        tipx, tipz = x + arm_unit[0] * cantilever_len, z + arm_unit[1] * cantilever_len
        if fa.has(tipx, tipz) or fa.pad(tipx, tipz, 2.0):
            road_y_tip = float(fsb.surface_y(tipx, tipz, mode="road")) if fsb.has_asphalt(tipx, tipz) else _max_ground(fsb, tipx, tipz)
            arm_y = max(pole_top + 0.2, road_y_tip + 6.35)
            pole_top = arm_y + 0.12
    lp = scene.to_local(x, gy, z)
    # concrete collar + pole (buried 0.45 m)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2] - 0.45, lp[2] + 0.12, 0.16, "concrete_conc", segs=6, cap_top=True)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2] + 0.08, lp[2] + (pole_top - gy), 0.062, "GalvSteelDE", segs=6, cap_top=True)
    # signal heads placed in front of pole along yaw
    def box_at(lx, yc, ly, hx, hy, dz, mat):
        px, pz = wp(lx, ly)
        orb_box(scene, px, yc, pz, rad, hx, hy, dz, mat)
    if ped_only:
        box_at(0.15, gy + 2.42, 0.0, 0.10, 0.16, 0.68, "SignalBlackDE")
        box_at(0.08, gy + 1.15, 0.0, 0.07, 0.09, 0.30, "DockYellowDE")
        fx, fz = wp(0.25, 0.0)
        for mat, yy in (("SignalRedDE", gy + 2.56), ("SignalGreenDE", gy + 2.28)):
            ux, uz = ca, -sa  # local +ly screen horizontal
            q = [(fx - ux * 0.085, yy - 0.095, fz - uz * 0.085), (fx + ux * 0.085, yy - 0.095, fz + uz * 0.085),
                 (fx + ux * 0.085, yy + 0.095, fz + uz * 0.085), (fx - ux * 0.085, yy + 0.095, fz - uz * 0.085)]
            emit_poly_w(scene, q, mat, want_world=(ca, 0.0, -sa))
        return True
    # 3-lens main head
    box_at(0.16, gy + 3.30, 0.0, 0.105, 0.17, 0.92, "SignalBlackDE")
    box_at(0.22, gy + 3.84, 0.0, 0.14, 0.18, 0.06, "SignalBlackDE")  # visor cap
    fx, fz = wp(0.272, 0.0)
    for mat, yy in (("SignalRedDE", gy + 3.58), ("SignalAmberDE", gy + 3.30), ("SignalGreenDE", gy + 3.02)):
        ux, uz = ca, -sa
        q = [(fx - ux * 0.095, yy - 0.10, fz - uz * 0.095), (fx + ux * 0.095, yy - 0.10, fz + uz * 0.095),
             (fx + ux * 0.095, yy + 0.10, fz + uz * 0.095), (fx - ux * 0.095, yy + 0.10, fz - uz * 0.095)]
        emit_poly_w(scene, q, mat, want_world=(ca, 0.0, -sa))
    # pedestrian signal box + push button
    box_at(0.15, gy + 2.24, 0.0, 0.095, 0.15, 0.56, "SignalBlackDE")
    fx2, fz2 = wp(0.255, 0.0)
    ux, uz = ca, -sa
    emit_poly_w(scene, [(fx2 - ux * 0.075, gy + 2.30, fz2 - uz * 0.075), (fx2 + ux * 0.075, gy + 2.30, fz2 + uz * 0.075),
                        (fx2 + ux * 0.075, gy + 2.46, fz2 + uz * 0.075), (fx2 - ux * 0.075, gy + 2.46, fz2 - uz * 0.075)],
                "SignalRedDE", want_world=(ca, 0.0, -sa))
    emit_poly_w(scene, [(fx2 - ux * 0.075, gy + 2.06, fz2 - uz * 0.075), (fx2 + ux * 0.075, gy + 2.06, fz2 + uz * 0.075),
                        (fx2 + ux * 0.075, gy + 2.22, fz2 + uz * 0.075), (fx2 - ux * 0.075, gy + 2.22, fz2 - uz * 0.075)],
                "SignalGreenDE", want_world=(ca, 0.0, -sa))
    box_at(0.09, gy + 1.12, 0.0, 0.06, 0.09, 0.26, "DockYellowDE")
    # cantilever arm + overhead head over carriageway (clearance > 5.35 m above asphalt)
    if arm_y is not None and arm_unit is not None:
        arm_yaw = math.atan2(-arm_unit[1], arm_unit[0])
        mx = x + arm_unit[0] * cantilever_len * 0.5
        mz = z + arm_unit[1] * cantilever_len * 0.5
        orb_box(scene, mx, arm_y, mz, arm_yaw, cantilever_len * 0.5, 0.055, 0.10, "GalvSteelDE")
        hx, hz = x + arm_unit[0] * (cantilever_len - 0.35), z + arm_unit[1] * (cantilever_len - 0.35)
        # overhead head oriented facing back toward pole traffic
        yaw_h = math.degrees(math.atan2(arm_unit[1], arm_unit[0])) + 180.0
        orb_box(scene, hx, arm_y - 0.58, hz, math.radians(yaw_h), 0.105, 0.17, 0.90, "SignalBlackDE")
        for mat, dy in (("SignalRedDE", 0.28), ("SignalAmberDE", 0.0), ("SignalGreenDE", -0.28)):
            c_hx, c_hz = _car_xform(hx, hz, yaw_h, 0.115, 0.0)
            rh = math.radians(yaw_h)
            cn, sn = math.cos(rh), math.sin(rh)
            nxw, nzw = cn, -sn
            txw, tzw = -sn, -cn
            yc = arm_y - 0.58 + dy
            q = [(c_hx - txw * 0.09, yc - 0.095, c_hz - tzw * 0.09), (c_hx + txw * 0.09, yc - 0.095, c_hz + tzw * 0.09),
                 (c_hx + txw * 0.09, yc + 0.095, c_hz + tzw * 0.09), (c_hx - txw * 0.09, yc + 0.095, c_hz - tzw * 0.09)]
            emit_poly_w(scene, q, mat, want_world=(nxw, 0.0, nzw))
    # small pole collision box (3x3 grid off-asphalt guaranteed by fa.pad 0.26)
    if not fa.pad(x, z, 0.22):
        scene.register_collision_box(f"{scene.name}_sig_{len(scene.collision_boxes) + 1:03d}", "sign",
                                     round(x, 2), round(z, 2), 0.32, 0.32, 0.0, gy - 0.3, 4.0)
    return True


def add_flowerbed(scene, fa, fsb, cx, cz, w, d, yaw_deg=0.0, shrub_h=0.55):
    """Stone-edged low planting bed with soil, clipped shrub cubes and flower cards."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def wp(lx, ly):
        return (cx + lx * ca - ly * sa, cz - (lx * sa + ly * ca))

    pts_chk = [wp(lx, ly) for lx in (-w * 0.5, 0, w * 0.5) for ly in (-d * 0.5, 0, d * 0.5)]
    if not pts_free(scene, fa, pts_chk, 0.35, 0.22):
        return False
    gy = scene.ground_y(cx, cz)
    # stone curb rim (4 bars) + soil fill
    rim_h = 0.22
    for ly in (-d * 0.5 + 0.07, d * 0.5 - 0.07):
        px, pz = wp(0.0, ly)
        orb_box(scene, px, gy + rim_h * 0.5 - 0.05, pz, rad, w * 0.5, 0.07, rim_h + 0.10, "KS031ChurchStone")
    for lx in (-w * 0.5 + 0.07, w * 0.5 - 0.07):
        px, pz = wp(lx, 0.0)
        orb_box(scene, px, gy + rim_h * 0.5 - 0.05, pz, rad, 0.07, d * 0.5, rim_h + 0.10, "KS031ChurchStone")
    orb_box(scene, cx, gy + 0.19, cz, rad, w * 0.5 - 0.12, d * 0.5 - 0.12, 0.16, "SoilBedDE")
    # shrub clusters (boxes) + flower dots (small quads on top)
    n_s = max(2, int(w * d / 2.6))
    rng = random.Random(int(cx * 13 + cz * 7))
    for k in range(n_s):
        lx = rng.uniform(-w * 0.5 + 0.35, w * 0.5 - 0.35)
        ly = rng.uniform(-d * 0.5 + 0.30, d * 0.5 - 0.30)
        px, pz = wp(lx, ly)
        hh = shrub_h * rng.uniform(0.65, 1.0)
        mat = "ShrubDarkDE" if k % 2 == 0 else "ShrubMidDE"
        orb_box(scene, px, gy + 0.25 + hh * 0.5, pz, rad + rng.uniform(-0.3, 0.3), 0.34, 0.30, hh, mat)
        # flower cluster cap
        fmat = ("FlowerRedDE", "FlowerYellowDE", "FlowerWhiteDE")[k % 3]
        orb_box(scene, px, gy + 0.25 + hh + 0.03, pz, rad, 0.22, 0.20, 0.09, fmat)
    return True


def add_heritage_lamp(scene, fa, fsb, x, z, h=4.15):
    """Churchyard heritage lantern: stone base, dark fluted post, 4-sided glass lantern, pyramid cap."""
    if not pts_free(scene, fa, [(x, z), (x + 0.3, z), (x - 0.3, z), (x, z + 0.3), (x, z - 0.3)], 0.30, 0.20):
        return False
    try:
        if hasattr(scene, "register_lamp") and not scene.register_lamp(x, z, min_dedup_m=11.0):
            return False
    except Exception:
        pass
    from mapkit.terrain_math import footprint_min_ground_y
    gy = float(footprint_min_ground_y(fsb, x, z, footprint_r=0.45))
    orb_box(scene, x, gy + 0.06, z, 0.0, 0.26, 0.26, 0.44, "KS031ChurchStoneDark")
    orb_box(scene, x, gy + 0.34, z, 0.0, 0.30, 0.30, 0.12, "KS031ChurchStone")
    lp = scene.to_local(x, gy, z)
    scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2] - 0.25, lp[2] + h - 0.55, 0.058, "KS031ChurchDarkTrim", segs=6, cap_top=False)
    # collar + lantern cage
    y_head = gy + h - 0.55
    orb_box(scene, x, y_head - 0.06, z, 0.0, 0.22, 0.22, 0.10, "KS031ChurchDarkTrim")
    orb_box(scene, x, y_head + 0.24, z, 0.0, 0.13, 0.13, 0.46, "KS031ClockFaceDE")
    for sx in (-0.145, 0.145):
        for sz in (-0.145, 0.145):
            orb_box(scene, x + sx, y_head + 0.24, z + sz, 0.0, 0.025, 0.025, 0.50, "KS031ChurchDarkTrim")
    # roof cap pyramid via cylinder segs=4 + finial
    lp2 = scene.to_local(x, y_head + 0.48, z)
    scene.mesh.add_cylinder_world(lp2[0], lp2[1], lp2[2], lp2[2] + 0.24, 0.24, "KS031ChurchDarkTrim", segs=4, cap_top=True)
    orb_box(scene, x, y_head + 0.78, z, 0.0, 0.045, 0.045, 0.12, "KS031ChurchDarkTrim")
    return True


def decorate_churchyard(scene, fa, fsb):
    """Cycle 3: continuous low sandstone wall + wrought-iron railings around the Wehlheider Kirche
    churchyard, heritage lanterns, flowerbeds, info stele and a couple of churchyard trees."""
    stone = "KS031ChurchStone"
    stone_d = "KS031ChurchStoneDark"
    trim = "KS031ChurchDarkTrim"

    def wall_ok_segment(ax, az, bx, bz, pad_a=0.95):
        L = math.hypot(bx - ax, bz - az)
        n = max(2, int(math.ceil(L / 1.0)))
        for k in range(n + 1):
            t = k / float(n)
            px, pz = ax + (bx - ax) * t, az + (bz - az) * t
            if not pts_free(scene, fa, [(px, pz), (px + 0.25, pz), (px - 0.25, pz), (px, pz + 0.25), (px, pz - 0.25)], pad_a, 0.22):
                return False
        return True

    def build_wall_run(ax, az, bx, bz, pier_start=True, pier_end=True, height=0.86, railing=True):
        L = math.hypot(bx - ax, bz - az)
        if L < 1.2:
            return
        ux, uz = (bx - ax) / L, (bz - az) / L
        yaw = math.atan2(-uz, ux)
        n = max(1, int(round(L / 5.0)))
        mgx, mgz = 0.5 * (ax + bx), 0.5 * (az + bz)
        mgy = scene.ground_y(mgx, mgz)
        for k in range(n):
            t0, t1 = k / float(n), (k + 1) / float(n)
            x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
            x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            seg_len = L / n
            gy = scene.ground_y(mx, mz)
            orb_box(scene, mx, gy + height * 0.5 - 0.35, mz, yaw, seg_len * 0.5 + 0.01, 0.21, height + 0.70, stone)
            orb_box(scene, mx, gy + height + 0.05, mz, yaw, seg_len * 0.5 + 0.03, 0.25, 0.11, stone_d)
        if railing:
            # two horizontal flat rails as single long bars per run
            for yr in (height + 0.18, height + 0.90):
                orb_box(scene, mgx, mgy + yr, mgz, yaw, L * 0.5, 0.022, 0.032, trim)
            npk = max(1, int(round(L / 0.55)))
            for pk in range(1, npk):
                tp = pk / float(npk)
                px, pz = ax + (bx - ax) * tp, az + (bz - az) * tp
                gy = scene.ground_y(px, pz)
                pa = (px - ux * 0.022, gy + height + 0.10, pz - uz * 0.022)
                pb = (px + ux * 0.022, gy + height + 0.10, pz + uz * 0.022)
                pc = (px + ux * 0.022, gy + height + 1.02, pz + uz * 0.022)
                pd = (px - ux * 0.022, gy + height + 1.02, pz - uz * 0.022)
                emit_poly_w(scene, [pa, pb, pc, pd], trim, want_world=(ux, 0.0, uz))
                emit_poly_w(scene, [pa, pb, pc, pd], trim, want_world=(-ux, 0.0, -uz))
        # piers at ends
        for (px, pz), want_p in (((ax, az), pier_start), ((bx, bz), pier_end)):
            if not want_p:
                continue
            gy = scene.ground_y(px, pz)
            orb_box(scene, px, gy + 0.72, pz, yaw, 0.24, 0.24, 1.9, stone)
            orb_box(scene, px, gy + 1.70, pz, yaw, 0.30, 0.30, 0.12, stone_d)
            orb_box(scene, px, gy + 1.80, pz, yaw, 0.22, 0.22, 0.10, "KS031GoldAccent")
            if not fa.pad(px, pz, 0.22):
                try:
                    scene.register_collision_box(f"{scene.name}_cw_{len(scene.collision_boxes) + 1:03d}", "wall",
                                                 round(px, 2), round(pz, 2), 0.50, 0.50, 0.0, gy - 0.4, 1.85)
                except Exception:
                    pass

    # ---- Perimeter segments (gaps at gates) ----
    # West lawn wall (x=3502.0, z -6382.0..-6360.0), gate gap -6374.2..-6370.2
    for (z0, z1, ps, pe) in ((-6382.0, -6374.2, True, False), (-6370.2, -6360.0, False, True)):
        if wall_ok_segment(3502.0, z0, 3502.0, z1, 1.25):
            build_wall_run(3502.0, z0, 3502.0, z1, ps, pe)
    # North boundary (z=-6339.0, x 3502.0..3521.5), gate gap x 3506.4..3509.6
    for (x0, x1, ps, pe) in ((3502.0, 3506.4, True, False), (3509.6, 3521.5, False, True)):
        if wall_ok_segment(x0, -6339.0, x1, -6339.0, 1.35):
            build_wall_run(x0, -6339.0, x1, -6339.0, ps, pe)
    # East boundary (x=3542.8, z -6358.8..-6340.5), gate gap z -6352.6..-6349.6
    for (z0, z1, ps, pe) in ((-6358.8, -6352.6, True, False), (-6349.6, -6340.5, False, True)):
        if wall_ok_segment(3542.8, z0, 3542.8, z1, 1.55):
            build_wall_run(3542.8, z0, 3542.8, z1, ps, pe)
    # South lawn low wall pieces flanking path to west portal (z=-6380.6), keep gaps clear
    for (x0, x1, ps, pe) in ((3503.0, 3509.5, True, True), (3517.5, 3530.5, True, False)):
        if wall_ok_segment(x0, -6380.4, x1, -6380.4, 1.15):
            build_wall_run(x0, -6380.4, x1, -6380.4, ps, pe)

    # ---- Heritage lanterns ----
    for (lx, lz) in ((3510.9, -6344.2), (3519.6, -6356.2), (3504.4, -6366.0), (3507.6, -6387.8)):
        try:
            add_heritage_lamp(scene, fa, fsb, lx, lz)
        except Exception as e:
            print("  [lamp warn]", e)

    # ---- Flowerbeds ----
    for (bx, bz, bw, bd) in ((3504.9, -6376.8, 1.5, 4.2), (3517.4, -6342.2, 5.4, 1.9),
                             (3541.2, -6342.6, 1.8, 3.0), (3541.2, -6356.9, 1.8, 2.4),
                             (3507.5, -6384.8, 5.2, 1.7)):
        try:
            add_flowerbed(scene, fa, fsb, bx, bz, bw, bd)
        except Exception as e:
            print("  [flowerbed warn]", e)

    # ---- Churchyard trees (native, registered) ----
    for (tx, tz, sp, sc) in ((3505.6, -6378.5, "linden", 0.95), (3512.4, -6388.6, "linden", 0.88),
                             (3542.2, -6347.4, "birch", 0.82)):
        try:
            add_tree_safe(scene, fa, tx, tz, species=sp, scale=sc, min_sep=4.2)
        except Exception:
            pass

    # ---- Info stele near west plaza gate ----
    ix, iz = 3505.6, -6349.8
    if pts_free(scene, fa, [(ix, iz), (ix + 0.4, iz), (ix - 0.4, iz), (ix, iz + 0.4), (ix, iz - 0.4)], 0.32, 0.22):
        gy = scene.ground_y(ix, iz)
        orb_box(scene, ix, gy + 0.45, iz, 0.0, 0.34, 0.09, 1.50, trim)
        orb_box(scene, ix, gy + 1.02, iz, 0.0, 0.27, 0.11, 0.70, "KS031ClockFaceDE")
        orb_box(scene, ix, gy + 1.24, iz - 0.001, 0.0, 0.30, 0.12, 0.12, stone_d)

    # ---- Simple stone benches on south lawn & west lawn ----
    for (sx, sz, syaw) in ((3519.5, -6384.8, 0.0), (3504.0, -6356.4, 1.5708)):
        if pts_free(scene, fa, [(sx, sz), (sx + 0.8, sz), (sx - 0.8, sz), (sx, sz + 0.35)], 0.3, 0.2):
            gy = scene.ground_y(sx, sz)
            orb_box(scene, sx, gy + 0.43, sz, syaw, 0.85, 0.24, 0.10, stone_d)
            for ox in (-0.62, 0.62):
                ca, sa = math.cos(syaw), math.sin(syaw)
                px, pz = sx + ox * ca, sz - ox * sa
                orb_box(scene, px, gy + 0.18, pz, syaw, 0.10, 0.20, 0.40, stone)
    return True


def dress_forecourts(scene, fa, fsb, key, rect):
    """Cycle 3 commercial forecourt dressing per sub-block."""
    x0, x1, z0, z1 = rect
    rng = random.Random(731 + int(x0) * 3 + int(z1))
    cols = [(192, 195, 198), (60, 70, 92), (168, 42, 36), (222, 224, 224), (44, 48, 54),
            (146, 40, 36), (186, 188, 192), (36, 68, 122), (212, 208, 196), (72, 82, 60), (156, 110, 38)]
    compact_placed = []

    def try_compact(cx, cz, yaw, style="sedan", col=None, min_pair=2.75):
        if any(math.hypot(cx - q[0], cz - q[1]) < min_pair for q in compact_placed):
            return False
        col_ = col if col is not None else cols[(len(compact_placed) + int(cx)) % len(cols)]
        if add_compact_car_safe(scene, fa, fsb, cx, cz, yaw, style=style, color=col_):
            compact_placed.append((cx, cz))
            return True
        return False

    # ---------------- Lidl ----------------
    if key == "lidl_south":
        # South apron customer parking row (adjacent to Lidl south face z=-6265.8)
        bx0, bz0, nb, bw, dp = 3895.4, -6274.6, 8, 2.82, 8.2
        # only emit lines on ground clear of asphalt & buildings
        line_ok = True
        for k in range(nb + 1):
            xx = bx0 + k * bw
            for zz in (bz0, bz0 + dp * 0.5, bz0 + dp):
                if fa.has(xx, zz) or not pts_free(scene, fa, [(xx, zz)], 0.12, 0.08):
                    line_ok = False
        if line_ok:
            add_parking_bay_row(scene, fsb, bx0, bz0, nb, bw, dp, mat="RM_BayWhiteDE")
        # 6 compact cars in the bays (leave 2 open near corral)
        plan = [1, 1, 0, 1, 1, 1, 0, 1]
        for k in range(nb):
            if not plan[k]:
                continue
            cx = bx0 + (k + 0.5) * bw
            cz = -6271.3
            sty = ("sedan", "wagon", "sedan", "van", "sedan", "wagon")[k % 6]
            try_compact(cx, cz, 90.0, style=sty)
        # Cart corral near east end of apron + second on north entrance side
        add_cart_corral(scene, fa, fsb, 3921.2, -6268.8, yaw_deg=90.0, sign_text="LIDL")
        # EV chargers (OSM node/10814160896 at 3926,-6231.3 east side -> place off-wall on apron)
        add_ev_charger(scene, fa, fsb, 3927.8, -6268.2, yaw_deg=180.0)
        add_ev_charger(scene, fa, fsb, 3926.6, -6195.2, yaw_deg=180.0)
        # perimeter bollards along east apron edge (off road strip at x3932+)
        for zz in (-6272.0, -6268.0, -6264.0, -6238.0, -6230.0, -6222.0):
            add_bollard_compact(scene, fa, fsb, 3931.6, zz, h=0.92, mat="GalvSteelDE")
        # North apron (cart return shelter / bike hoops near north entrance)
        add_cart_corral(scene, fa, fsb, 3925.2, -6194.4, yaw_deg=0.0, sign_text="LIDL")
        # Painted small north-apron bay lines (x3921..3929, z-6195.6..-6190.6 with cross slope)
        emit_ground_strip(scene, fsb, 3920.6, -6195.4, 3929.2, -6195.4, 0.12, "RM_BayWhiteDE")
        emit_ground_strip(scene, fsb, 3920.6, -6190.6, 3929.2, -6190.6, 0.12, "RM_BayWhiteDE")
        for k in range(4):
            xx = 3920.6 + k * 2.85
            emit_ground_strip(scene, fsb, xx, -6195.4, xx, -6190.6, 0.12, "RM_BayWhiteDE")
        emit_ground_strip(scene, fsb, 3929.2, -6195.4, 3929.2, -6190.6, 0.12, "RM_BayWhiteDE")
        # Cycle 4: east customer parking lot (between live asphalt aisles) with painted rows + sculpted cars
        # Cycle 6: all east rows are perpendicular bays (dividers along Z at x = xf + k*xstep) -> cars yaw 90.
        emit_apron_grid(scene, fa, fsb, [
            (3934.0, 3968.0, -6278.0, -6190.0),
            (3892.0, 3929.0, -6276.0, -6264.5),
            (3918.0, 3931.0, -6197.0, -6189.5),
        ], step=2.35, mat="concrete_block_de", lift=0.022, joints=True, joint_every=3,
            pad=0.055, max_slope=0.36, border_fill=True, border_pad=0.028, border_sub=1,
            stains=[(3950.0, -6252.2, 2.4, 1.1, 15.0), (3955.0, -6233.0, 2.0, 1.0, 80.0),
                    (3945.5, -6207.5, 2.6, 1.2, 0.0), (3944.0, -6270.0, 2.2, 1.0, 45.0)])
        # Cycle 7: painted lane arrows + driveway thresholds at east lot entrances
        for (ax_, az_, ay_) in ((3955.4, -6267.4, 270.0), (3956.2, -6239.2, 270.0), (3955.0, -6200.5, 90.0)):
            emit_lane_arrow(scene, fsb, ax_, az_, yaw_deg=ay_, length=2.6, width=0.62)
        emit_ground_strip(scene, fsb, 3941.0, -6279.6, 3952.0, -6279.6, 0.16, "RM_BayWhiteDE")
        for zz_thr in (-6262.2, -6244.3, -6222.0):
            for xx_thr in (3941.0, 3946.0, 3951.0, 3956.0, 3961.0):
                emit_ground_strip(scene, fsb, xx_thr, zz_thr - 0.24, xx_thr, zz_thr + 0.24, 0.16, "RM_BayYellowDE", lift=0.032)
        east_rows = [
            # (z_center, x_first, x_step, n_bays)
            (-6251.8, 3941.0, 2.72, 7),
            (-6233.2, 3944.0, 2.72, 6),
            (-6208.0, 3941.0, 2.72, 7),
            (-6270.0, 3949.0, 2.72, 4),
            (-6214.5, 3947.5, 2.72, 4),
        ]
        placed_east = 0
        for (zc, xf, xstep, nb) in east_rows:
            ok_row = True
            for k in (0, nb):
                xx = xf + k * xstep
                if fa.has(xx, zc) or fa.pad(xx, zc, 0.05):
                    ok_row = False
            if ok_row and 20 <= nb * xstep:
                for k in range(nb + 1):
                    xx = xf + k * xstep
                    emit_ground_strip(scene, fsb, xx, zc - 2.35, xx, zc + 2.35, 0.11, "RM_BayWhiteDE")
                emit_ground_strip(scene, fsb, xf, zc - 2.35, xf + nb * xstep, zc - 2.35, 0.11, "RM_BayWhiteDE")
                emit_ground_strip(scene, fsb, xf, zc + 2.35, xf + nb * xstep, zc + 2.35, 0.11, "RM_BayWhiteDE")
            for k in range(nb):
                if placed_east >= 10:
                    break
                cx = xf + (k + 0.5) * xstep
                # skip a few slots so lot looks naturally occupied, not 100% full
                if (k + nb) % 4 == 2:
                    continue
                sty = ("sedan", "wagon", "sedan", "van", "sedan")[(k + placed_east) % 5]
                if try_compact(cx, zc, 90.0, style=sty):
                    add_wheel_stop(scene, fa, fsb, cx, zc - 2.45, yaw_deg=0.0, length=1.45)
                    placed_east += 1
        # EV chargers at OSM charging site (3926.0,-6231.3 on east apron edge)
        add_ev_charger(scene, fa, fsb, 3931.0, -6239.0, yaw_deg=270.0)
        add_ev_charger(scene, fa, fsb, 3931.0, -6225.0, yaw_deg=270.0)

    # ---------------- Autohaus Hermann ----------------
    if key == "autohaus":
        # Cycle 6: paved Autohaus forecourt aprons (display court + service yard + south apron)
        emit_apron_grid(scene, fa, fsb, [
            (3794.0, 3829.0, -6231.0, -6212.0),
            (3790.0, 3829.0, -6211.0, -6168.0),
        ], step=2.3, mat="concrete_block_de", lift=0.022, joints=True, joint_every=3, pad=0.06, max_slope=0.42,
            border_fill=True, border_pad=0.028,
            stains=[(3808.0, -6222.4, 2.2, 1.0, 0.0), (3825.0, -6180.0, 2.0, 1.0, 30.0),
                    (3802.0, -6204.0, 2.4, 1.2, 60.0)])
        emit_lane_arrow(scene, fsb, 3807.5, -6216.5, yaw_deg=180.0, length=2.4, width=0.58)
        emit_lane_arrow(scene, fsb, 3818.0, -6197.0, yaw_deg=90.0, length=2.4, width=0.58)
        # Display/trade apron south-east of service wing: 5-bay row along z -6225..-6219
        add_parking_bay_row(scene, fsb, 3802.2, -6225.6, 5, 2.82, 5.6, mat="RM_BayWhiteDE")
        for k in range(5):
            cx = 3802.2 + (k + 0.5) * 2.82
            cz = -6222.8
            sty = ("sedan", "wagon", "sedan", "van", "sedan")[k % 5]
            if try_compact(cx, cz, 0.0, style=sty, col=cols[(k * 3 + 1) % len(cols)]):
                add_wheel_stop(scene, fa, fsb, cx + 2.45, cz, yaw_deg=90.0, length=1.45)
        # EV chargers on display court near showroom west end (x3790..3795, z-6208..-6202)
        add_ev_charger(scene, fa, fsb, 3793.6, -6208.0, yaw_deg=90.0)
        add_ev_charger(scene, fa, fsb, 3793.6, -6205.8, yaw_deg=90.0)
        # Perimeter bollards & railings along yard road edge (west strip x3790..3792)
        for zz in (-6230.0, -6226.5, -6214.0, -6210.5, -6207.0):
            add_bollard_compact(scene, fa, fsb, 3790.4, zz, h=0.95, mat="GalvSteelDE")
        add_steel_railing(scene, fa, fsb, [(3830.6, -6219.0), (3830.6, -6203.0)], height=1.02)
        # Row of 2 customer bays + cars on east forecourt strip (x3825..3826, z -6194..-6175)
        add_parking_bay_row(scene, fsb, 3826.3, -6193.2, 3, 2.7, 5.3, mat="RM_BayWhiteDE", along_x=False)
        for k in range(3):
            cz = -6193.2 + (k + 0.5) * 2.7
            if try_compact(3825.3, cz, 90.0, style=("wagon", "sedan", "sedan")[k]):
                add_wheel_stop(scene, fa, fsb, 3825.3, cz - 2.45, yaw_deg=0.0, length=1.45)
        # Low display plinths with flags/promotional sign near showroom corner
        add_bollard_compact(scene, fa, fsb, 3824.2, -6195.2, h=0.9, mat="KS031PlayBlueDE")
        add_bollard_compact(scene, fa, fsb, 3824.2, -6173.4, h=0.9, mat="KS031PlayBlueDE")
        # Cycle 4: additional display cars on north-west service court (verified clear pockets)
        for (cx, cz, cyaw, csty) in ((3790.5, -6224.0, 90.0, "sedan"), (3801.0, -6224.0, 90.0, "wagon"),
                                     (3790.5, -6219.0, 90.0, "sedan"), (3811.5, -6219.0, 0.0, "van")):
            try_compact(cx, cz, cyaw, style=csty)

    # ---------------- Aral + Starke+Reichert ----------------
    if key == "aral_starke":
        # Cycle 5/6: paved ARAL forecourt apron with paver tint variety, expansion joints and oil stains
        emit_apron_grid(scene, fa, fsb, [
            (4175.5, 4217.5, -6336.5, -6295.5),
            (4194.5, 4212.5, -6350.5, -6335.0),
        ], step=3.0, mat="concrete_block_de", lift=0.022, joints=True, joint_every=2,
            border_fill=True, border_pad=0.028,
            stains=[(4186.3, -6311.6, 2.2, 1.2, 10.0), (4186.2, -6305.9, 2.2, 1.2, 10.0),
                    (4182.5, -6327.0, 2.6, 1.3, 40.0), (4202.0, -6339.0, 2.4, 1.2, 0.0),
                    (4210.5, -6306.5, 2.2, 1.1, 75.0)])
        emit_lane_arrow(scene, fsb, 4199.5, -6322.0, yaw_deg=270.0, length=2.6, width=0.62)
        emit_lane_arrow(scene, fsb, 4200.0, -6301.5, yaw_deg=90.0, length=2.6, width=0.62)
        # Fuel canopy on flat west strip x4182..4192, z -6319..-6298
        can_x, can_z = 4187.6, -6308.6
        cols_ar = [(4185.2, -6312.8), (4185.2, -6304.4), (4190.2, -6312.8), (4190.2, -6304.4)]
        col_ok = all(pts_free(scene, fa, [(px, pz), (px + 0.35, pz), (px - 0.35, pz), (px, pz + 0.35), (px, pz - 0.35)], 0.28, 0.16) for px, pz in cols_ar)
        can_pts = [(can_x + dx, can_z + dz) for dx in (-3.1, 0.0, 3.1) for dz in (-5.2, 0.0, 5.2)]
        can_ok = col_ok and pts_free(scene, fa, can_pts, 0.16, 0.10)
        if can_ok:
            gyc = scene.ground_y(can_x, can_z)
            top_y = gyc + 4.55
            for px, pz in cols_ar:
                gy_p = scene.ground_y(px, pz)
                lp = scene.to_local(px, gy_p - 0.35, pz)
                scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.35 + (top_y - gy_p) + 0.25, 0.12, "ConcreteLightDE", segs=8, cap_top=True)
            # slab + white/blue fascia band + Aral blue deck trim
            orb_box(scene, can_x, top_y + 0.18, can_z, 0.0, 3.25, 5.85, 0.34, "ConcreteLightDE")
            orb_box(scene, can_x, top_y + 0.15, can_z, 0.0, 3.32, 5.92, 0.16, "KS031PlayBlueDE")
            orb_box(scene, can_x, top_y + 0.42, can_z, 0.0, 3.30, 5.90, 0.10, "WhiteFrameDE")
            # 2 pump islands with dispensers
            for pz in (-6311.4, -6305.8):
                orb_box(scene, can_x, gyc + 0.09, pz, 0.0, 2.55, 0.42, 0.20, "concrete_conc")
                # Cycle 5 pump-island detail: yellow end kerb guards + bin / squeegee stand
                for sx_ in (-2.44, 2.44):
                    orb_box(scene, can_x + sx_, gyc + 0.15, pz, 0.0, 0.16, 0.50, 0.28, "DockYellowDE")
                orb_box(scene, can_x + 1.82, gyc + 0.48, pz, 0.0, 0.21, 0.21, 0.62, "MeterBlueDE")
                orb_box(scene, can_x - 1.82, gyc + 0.40, pz, 0.0, 0.19, 0.19, 0.46, "KS031ChurchDarkTrim")
                for dx in (-0.85, 0.85):
                    orb_box(scene, can_x + dx, gyc + 0.92, pz, 0.0, 0.34, 0.26, 1.55, "WhiteFrameDE")
                    orb_box(scene, can_x + dx, gyc + 1.74, pz, 0.0, 0.37, 0.29, 0.16, "KS031PlayBlueDE")
                    orb_box(scene, can_x + dx, gyc + 1.95, pz, 0.0, 0.38, 0.27, 0.26, "SignalBlackDE")
                    orb_box(scene, can_x + dx, gyc + 1.44, pz, 0.0, 0.28, 0.29, 0.36, "MeterScreenDE")
                    orb_box(scene, can_x + dx, gyc + 1.02, pz, 0.0, 0.36, 0.30, 0.10, "SignalRedDE")
                    # white price-strip panels on both faces of the pump header
                    for sgn in (-1.0, 1.0):
                        xq = can_x + dx + sgn * 0.39
                        q_p = [(xq, gyc + 1.87, pz - 0.14), (xq, gyc + 1.87, pz + 0.14),
                               (xq, gyc + 2.03, pz + 0.14), (xq, gyc + 2.03, pz - 0.14)]
                        emit_poly_w(scene, q_p, "CarPlateDE", want_world=(sgn, 0.0, 0.0))
            # bollards protecting canopy corner columns
            for px, pz in ((4183.2, -6314.4), (4183.2, -6302.8), (4191.8, -6314.4), (4191.8, -6302.8)):
                add_bollard_compact(scene, fa, fsb, px, pz, h=0.88, mat="DockYellowDE")
        # South apron painted bays (no cars due to steep embankment, plus 2 compact cars on flatter north strip)
        add_parking_bay_row(scene, fsb, 4197.0, -6347.0, 4, 3.1, 5.4, mat="RM_BayWhiteDE")
        # 2 compact cars on flatter south strip near shop
        try_compact(4202.6, -6345.4, 0.0, style="sedan")
        try_compact(4209.0, -6344.2, 0.0, style="wagon")
        # Cycle 4: forecourt cars around rotated shop wings & pump canopy islands (off live asphalt)
        aral_car_slots = [
            (4185.4, -6324.0, 0.0, "sedan"), (4190.6, -6328.0, 90.0, "wagon"),
            (4182.0, -6319.5, 0.0, "sedan"), (4186.5, -6300.5, 0.0, "wagon"),
            (4219.0, -6312.0, 90.0, "sedan"), (4217.0, -6301.0, 90.0, "van"),
            (4189.5, -6296.5, 0.0, "sedan"),
        ]
        for (cx, cz, cyaw, csty) in aral_car_slots:
            try_compact(cx, cz, cyaw, style=csty)
        # Refill Aral forecourt pumps with taller red/blue price-canopy fascia & yellow kerb marks
        try:
            gt_y = scene.ground_y(4187.6, -6308.6)
            orb_box(scene, 4187.6, gt_y + 4.98, -6308.6, 0.0, 3.35, 5.95, 0.22, "KS031PlayBlueDE")
        except Exception:
            pass
        # EV charger east of shop wing (x4216.4, z-6304)
        add_ev_charger(scene, fa, fsb, 4216.2, -6304.2, yaw_deg=270.0)
        # Yellow bay marks on west strip north end (air/water + vacuum station)
        emit_ground_strip(scene, fsb, 4182.6, -6299.8, 4192.2, -6299.8, 0.14, "RM_BayYellowDE")
        add_bollard_compact(scene, fa, fsb, 4192.8, -6298.6, h=0.9, mat="DockYellowDE")
        # Cycle 5: painted forecourt lane guides around the canopy pump lanes (RM_* at lift 0.034)
        for xx_ in (4181.2, 4194.2):
            emit_ground_strip(scene, fsb, xx_, -6317.0, xx_, -6300.2, 0.12, "RM_BayWhiteDE", lift=0.034, step=1.8)
        for zz_ in (-6317.0, -6300.2):
            emit_ground_strip(scene, fsb, 4181.2, zz_, 4194.2, zz_, 0.12, "RM_BayWhiteDE", lift=0.034, step=1.8)
        for zz_ in (-6314.7, -6302.5):
            emit_ground_strip(scene, fsb, 4183.8, zz_, 4191.4, zz_, 0.10, "RM_BayYellowDE", lift=0.034, step=1.8)

    # ---------------- Esso ----------------
    if key == "west_north":
        # Cycle 6: paved Esso forecourt apron under canopy, shop front and customer bays
        emit_apron_grid(scene, fa, fsb, [
            (3622.0, 3638.0, -6172.0, -6134.0),
        ], step=2.6, mat="concrete_block_de", lift=0.022, joints=True, joint_every=2,
            border_fill=True, border_pad=0.028,
            stains=[(3626.2, -6145.2, 2.0, 1.1, 0.0), (3633.0, -6153.0, 2.0, 1.0, 25.0),
                    (3634.0, -6164.0, 2.2, 1.0, 0.0)])
        emit_lane_arrow(scene, fsb, 3634.4, -6150.4, yaw_deg=90.0, length=2.2, width=0.55)
        # North apron customer bays east of shop (x3629.8..3638.8, z -6166.4..-6159.4)
        add_parking_bay_row(scene, fsb, 3630.4, -6166.4, 3, 2.8, 5.6, mat="RM_BayWhiteDE", along_x=False)
        if try_compact(3633.2, -6162.2, 0.0, style="sedan"):
            add_wheel_stop(scene, fa, fsb, 3633.2 + 2.45, -6162.2, yaw_deg=90.0, length=1.45)
        if try_compact(3636.6, -6162.0, 0.0, style="wagon"):
            add_wheel_stop(scene, fa, fsb, 3636.6 + 2.45, -6162.0, yaw_deg=90.0, length=1.45)
        # EV charger on east apron edge + air/water post near canopy
        add_ev_charger(scene, fa, fsb, 3638.8, -6155.0, yaw_deg=270.0)
        if pts_free(scene, fa, [(3628.2, -6144.2), (3628.8, -6144.2), (3628.2, -6143.6)], 0.28, 0.20):
            gy_aw = scene.ground_y(3628.2, -6144.2)
            orb_box(scene, 3628.2, gy_aw + 0.55, -6144.2, 0.0, 0.16, 0.16, 1.10, "KS031PlayBlueDE")
            orb_box(scene, 3628.2, gy_aw + 1.16, -6144.2, 0.0, 0.19, 0.19, 0.14, "KS031ChurchDarkTrim")
        # bollards along shop front / east forecourt edge
        for zz in (-6158.4, -6153.6, -6150.2, -6140.0, -6136.4):
            add_bollard_compact(scene, fa, fsb, 3638.9, zz, h=0.9, mat="GalvSteelDE")
        for (px, pz) in ((3624.0, -6159.6), (3624.0, -6151.2)):
            add_bollard_compact(scene, fa, fsb, px, pz, h=0.9, mat="DockYellowDE")

    # ---------------- Starke+Reichert yard (in aral_starke block) ----------------
    if key == "aral_starke":
        # Cycle 6: concrete-paver industrial yard apron (grass -> slab yard between live asphalt)
        emit_apron_grid(scene, fa, fsb, [
            (4138.0, 4184.0, -6249.0, -6220.0),
        ], step=4.6, mat="concrete_conc", lift=0.022, joints=False, border_fill=True, border_pad=0.028,
            stains=[(4160.0, -6236.0, 2.6, 1.3, 0.0), (4148.0, -6245.0, 2.2, 1.1, 30.0),
                    (4172.0, -6226.0, 2.4, 1.2, 60.0)])
        # Cycle 7: painted yard lane guide lines + turning bay boxes for delivery vans
        emit_ground_strip(scene, fsb, 4164.0, -6241.5, 4164.0, -6227.5, 0.14, "RM_BayYellowDE", lift=0.032)
        emit_ground_strip(scene, fsb, 4156.0, -6240.8, 4156.0, -6233.5, 0.14, "RM_BayYellowDE", lift=0.032)
        emit_ground_strip(scene, fsb, 4151.0, -6240.4, 4151.0, -6233.0, 0.14, "RM_BayYellowDE", lift=0.032)
        emit_ground_strip(scene, fsb, 4151.0, -6233.2, 4164.0, -6227.2, 0.10, "RM_BayWhiteDE", lift=0.032)
        emit_lane_arrow(scene, fsb, 4160.0, -6234.6, yaw_deg=250.0, length=2.4, width=0.58)
        # Perimeter steel post-and-rail fence enclosing the loading/staff yard (lean 2-sided rails)
        add_lean_fence(scene, fa, fsb, [(4136.6, -6241.4), (4159.2, -6244.6)], height=1.15)
        add_lean_fence(scene, fa, fsb, [(4159.2, -6244.6), (4183.6, -6220.6)], height=1.15)
        add_lean_fence(scene, fa, fsb, [(4136.6, -6241.4), (4141.0, -6220.4)], height=1.15)
        # East yard perpendicular parking rows facing the west facade
        # Row A (north): z -6244.6..-6239.4, 7 bays x 2.5 m from x4160.4
        ax0, az0, anb, abw, adp = 4160.4, -6244.8, 7, 2.5, 5.4
        rowA_ok = all(not fa.pad(ax0 + k * abw, zz, 0.10) and pts_free(scene, fa, [(ax0 + k * abw, zz)], 0.08, 0.06)
                      for k in range(anb + 1) for zz in (az0, az0 + adp * 0.5, az0 + adp))
        if rowA_ok:
            add_parking_bay_row(scene, fsb, ax0, az0, anb, abw, adp, mat="RM_BayWhiteDE")
        # skip slot 4 near existing detailed car (4169,-6242.8)
        for k in range(anb):
            if k == 4:
                continue
            cx = ax0 + (k + 0.5) * abw
            cz = -6242.1
            if abs(cx - 4169.0) < 2.6:
                continue
            try_compact(cx, cz, 90.0, style=("sedan", "wagon", "van", "sedan", "sedan", "wagon")[k % 6])
        # Row B (middle): z -6230.8..-6225.6, 7 bays x 2.5 m (leave access middle)
        bx0b, bz0b = 4160.4, -6230.8
        rowB_ok = all(not fa.pad(bx0b + k * abw, zz, 0.10) and pts_free(scene, fa, [(bx0b + k * abw, zz)], 0.08, 0.06)
                      for k in range(7 + 1) for zz in (bz0b, bz0b + 2.7, bz0b + 5.4))
        if rowB_ok:
            add_parking_bay_row(scene, fsb, bx0b, bz0b, 7, 2.5, 5.4, mat="RM_BayWhiteDE")
        for k in (0, 1, 3, 5, 6):
            cx = bx0b + (k + 0.5) * 2.5
            try_compact(cx, -6228.1, 90.0, style=("sedan", "wagon", "sedan", "van", "sedan")[k % 5])
        # South staff yard bays along x 4138.6.., z -6240.4..-6235.2 (5 bays 2.5 m, cars yaw 90)
        sx0, sz0 = 4138.6, -6240.4
        add_parking_bay_row(scene, fsb, sx0, sz0, 5, 2.5, 5.2, mat="RM_BayWhiteDE")
        for k in range(5):
            if k == 4:
                continue
            try_compact(sx0 + (k + 0.5) * 2.5, -6237.7, 90.0, style=("wagon", "sedan", "sedan", "wagon")[k % 4])
        # Perimeter steel railing near south yard boundary + bollards at loading yard corners
        add_steel_railing(scene, fa, fsb, [(4133.0, -6242.2), (4137.4, -6242.2)], height=1.0)
        add_steel_railing(scene, fa, fsb, [(4159.6, -6244.4), (4159.6, -6231.4)], height=1.0)
        for (px, pz) in ((4159.0, -6206.0), (4159.0, -6212.0), (4179.6, -6221.0), (4179.6, -6233.0)):
            add_bollard_compact(scene, fa, fsb, px, pz, h=0.95, mat="DockYellowDE")
        # Cycle 8: two compact yard lamp posts over the loading/staff yard
        for (lx_, lz_) in ((4141.8, -6226.0), (4161.5, -6222.8)):
            try:
                add_yard_lamp_post(scene, fa, fsb, lx_, lz_, h=5.6)
            except Exception as e:
                print("  [yard lamp warn]", e)

    return compact_placed


def add_lean_fence(scene, fa, fsb, pts_xz, height=1.15, spacing=6.0, mat="GalvSteelDE"):
    """Cycle 6 lean industrial yard fence: 4-sided posts every ~6 m + 2 double-sided rail strips
    (cheap ~4 verts/m, skips spans touching live asphalt)."""
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    placed = 0
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az)
        if L < 1.5:
            continue
        ux, uz = (bx - ax) / L, (bz - az) / L
        nx_, nz_ = -uz, ux
        nseg = max(1, int(math.ceil(L / spacing)))
        for k in range(nseg):
            t0, t1 = k / float(nseg), (k + 1) / float(nseg)
            x0_, z0_ = ax + (bx - ax) * t0, az + (bz - az) * t0
            x1_, z1_ = ax + (bx - ax) * t1, az + (bz - az) * t1
            mx_, mz_ = 0.5 * (x0_ + x1_), 0.5 * (z0_ + z1_)
            if fa.has(x0_, z0_) or fa.has(x1_, z1_) or fa.has(mx_, mz_) or fa.pad(mx_, mz_, 0.06):
                continue
            g0 = float(fsb.hgt_at(x0_, z0_))
            g1 = float(fsb.hgt_at(x1_, z1_))
            if abs(g0 - g1) > 0.45:
                continue
            gm = 0.5 * (g0 + g1)
            for yr in (0.36, height):
                for sgn in (1.0, -1.0):
                    yaw_y = yr - 0.025
                    q = [(x0_, g0 + yaw_y, z0_), (x1_, g1 + yaw_y, z1_),
                         (x1_, g1 + yaw_y + 0.05, z1_), (x0_, g0 + yaw_y + 0.05, z0_)]
                    emit_poly_w(scene, q, mat, want_world=(nx_ * sgn, 0.0, nz_ * sgn))
            # post at segment start (buried 0.25 m)
            lp = scene.to_local(x0_, g0 - 0.25, z0_)
            scene.mesh.add_cylinder_world(lp[0], lp[1], lp[2], lp[2] + 0.25 + height + 0.06, 0.035, mat, segs=4, cap_top=True)
            placed += 1
    return placed


def place_traffic_signals(scene, fa, fsb, rect):
    """Place OSM-grounded German traffic signal masts inside this sub-block."""
    specs = [
        # (x, z, yaw_deg, ped_only, cantilever_dir or None, cantilever_len)
        (3536.0, -6167.0, 180.0, False, None, 0.0),
        (3635.2, -6192.1, 0.0, True, None, 0.0),
        (3625.8, -6189.0, 180.0, True, None, 0.0),
        (4087.9, -6276.0, 0.0, False, (0.0, -1.0), 6.0),
        (4095.3, -6291.4, 180.0, False, None, 0.0),
        (4085.1, -6291.7, 180.0, False, None, 0.0),
        (4259.8, -6309.2, 0.0, False, (0.2, -1.0), 5.2),
        (4275.5, -6310.4, 180.0, True, None, 0.0),
        (4300.5, -6286.5, 0.0, False, None, 0.0),
        (4242.7, -6282.2, 180.0, True, None, 0.0),
        (4237.2, -6297.3, 180.0, False, None, 0.0),
        (4450.6, -6302.4, 0.0, True, None, 0.0),
    ]
    n_ok = 0
    for (sx, sz, syaw, spo, sdir, slen) in specs:
        if not _rect_contains(rect, sx, sz, 0.5):
            continue
        try:
            if add_traffic_signal(scene, fa, fsb, sx, sz, yaw_deg=syaw, ped_only=spo, cantilever_dir=sdir, cantilever_len=slen):
                n_ok += 1
        except Exception as e:
            print("  [signal warn]", e)
    return n_ok


def place_parking_meters(scene, fa, fsb, rect, block_key, bi):
    """Place 1-2 compact parking meters along shopping curbs using verified search anchors."""
    anchors = [
        (3886.0, -6281.5), (3922.0, -6276.0), (4030.0, -6268.0), (4086.0, -6286.5),
        (4094.0, -6297.0), (4192.0, -6325.0), (4332.0, -6145.0), (4356.0, -6160.5),
        (4278.0, -6305.0), (4260.0, -6358.0), (3520.0, -6196.5), (3508.0, -6168.5),
        (3610.0, -6172.5), (3642.0, -6096.5), (3960.0, -5920.5), (4200.0, -5940.5),
        (4078.0, -6069.0), (3722.0, -6198.5), (3694.0, -6182.5), (3868.0, -5942.5),
    ]
    done = 0
    for (ax, az) in anchors:
        if not _rect_contains(rect, ax, az, 1.0):
            continue
        # search small spiral around anchor for a clear off-road, off-box point
        pick = None
        for r in (0.0, 1.0, 1.8, 2.6, 3.4):
            cand = [(0.0, 0.0)] if r == 0.0 else [(math.cos(k * math.tau / 8.0) * r, math.sin(k * math.tau / 8.0) * r) for k in range(8)]
            for dx, dz in cand:
                px, pz = ax + dx, az + dz
                if not _rect_contains(rect, px, pz, 0.8):
                    continue
                if pts_free(scene, fa, [(px, pz), (px + 0.3, pz), (px - 0.3, pz), (px, pz + 0.3), (px, pz - 0.3)], 0.32, 0.22):
                    pick = (px, pz)
                    break
            if pick is not None:
                break
        if pick is None:
            continue
        # orient toward nearest asphalt (so screen faces street)
        px, pz = pick
        best_a, best_d = 0.0, 1e9
        for k in range(16):
            ang = k * math.tau / 16.0
            for rr in (1.5, 2.5, 3.5):
                if fa.has(px + math.cos(ang) * rr, pz + math.sin(ang) * rr):
                    if rr < best_d:
                        best_d, best_a = rr, ang
                    break
        # yaw such that front normal (-sin,-cos) points toward (cos best_a, sin best_a)
        yaw = math.degrees(math.atan2(-math.cos(best_a), -math.sin(best_a)))
        try:
            if add_parking_meter(scene, fa, fsb, px, pz, yaw_deg=yaw):
                done += 1
                if done >= 2:
                    break
        except Exception as e:
            print("  [meter warn]", e)
    return done




# ---------------------------------------------------------------------------
# Global curated prop lists (assigned to blocks by coordinates)
# ---------------------------------------------------------------------------

SHELTERS = [
    (3893.0, -6276.5, 0.35, "pylon", 3890.0, -6273.5, 0.35),
    (3711.0, -6191.5, 1.75, "pylon", 3705.5, -6193.0, 1.75),
    (3874.5, -5938.0, 0.20, "pylon", 3872.5, -5931.5, 0.20),
    (4099.0, -5881.5, 0.15, "pylon", 4093.0, -5882.0, 0.15),
    (4285.0, -6312.0, 1.57, "pylon", 4280.0, -6308.5, 1.57),
]
ZEBRAS = [
    ((3890.0, -6284.6), (3890.0, -6279.4), 3.0),
    ((3703.16, -6179.72), (3700.84, -6172.28), 3.0),
    ((4090.0, -6289.55), (4090.0, -6277.95), 3.2),
    ((4106.0, -6361.8), (4106.0, -6359.3), 2.6),
    ((4360.0, -6167.1), (4360.0, -6162.4), 3.0),
    ((4262.9, -6316.0), (4274.6, -6316.0), 3.2),
]
BENCHES = [
    (3514.5, -6349.0, 1.15),  # church plaza handled in church
    (3880.0, -6100.0, 0.0),
    (3926.0, -6272.0, 0.0),
    (4302.0, -6168.0, 1.57), (4309.5, -6168.0, 1.57),
    (4296.0, -6322.0, 0.0), (4304.0, -6322.0, 0.0),
    (4330.0, -6124.0, 1.57),
    (3672.0, -6238.5, 0.0),
    (4262.0, -6005.0, 1.57),
    (3526.0, -6182.0, 1.57),
]
PLANTERS = [
    (3575.0, -6142.0, 0.0), (3560.0, -6106.0, 0.4),
    (3968.0, -6192.0, 0.0), (3985.0, -6192.0, 0.3),
    (4318.0, -6170.0, 0.0),
    (4292.0, -6326.0, 0.0), (4308.0, -6326.0, 0.4),
    (3668.0, -6250.0, 0.2),
    (4256.0, -6010.0, 0.0),
    (3860.0, -6288.0, 0.0),
]
BOLLARDS = [
    (3930.0, -6272.0, 0.0), (3934.0, -6272.0, 0.0),
    (4282.0, -6166.0, 0.0), (4286.0, -6166.0, 0.0),
    (4284.0, -6307.0, 0.0), (4287.0, -6307.0, 0.0),
    (3516.2, -6348.6, 0.0), (3511.0, -6353.4, 0.0),
    (3716.0, -6188.0, 0.0), (3719.0, -6191.0, 0.0),
]
POST_BOXES = [(3655.0, -6218.5, 0.5)]
RECYCLING = [(3653.5, -6181.0, 0.2)]
HEDGES = [
    [(3560, -6320), (3568, -6321.2), (3576, -6322.4)],
    [(3780, -6350), (3790, -6351.2), (3798, -6352.2)],
    [(3548, -6100), (3558, -6099), (3568, -6098)],
    [(3775, -6245), (3785, -6243.5), (3794, -6242)],
    [(4120, -6168), (4132, -6167), (4142, -6166)],
    [(4110, -6075), (4120, -6073.5), (4130, -6072)],
    [(4248, -6105), (4260, -6103.5), (4270, -6102.5)],
    [(4380, -6010), (4392, -6009), (4402, -6008)],
    [(4340, -6375), (4350, -6373.5), (4358, -6372)],
    [(3620, -6175), (3630, -6174), (3640, -6173)],
]
LAMP_ROWS = [
    [(3885, -6250), (3882, -6305), (3879, -6360)],
    [(3715, -6220), (3712, -6140), (3709, -6060), (3706, -5980)],
    [(4104, -6310), (4106, -6260), (4108, -6210), (4109, -6160)],
    [(4085, -6050), (4086, -6000), (4087, -5950)],
    [(4350, -6165), (4395, -6165), (4438, -6165)],
    [(4300, -5995), (4300, -6045), (4300, -6095)],
    [(4310.0, -6336.0), (4310.0, -6320.0), (4310.0, -6308.0)],
    [(4320, -6345), (4320, -6392)],
    [(3560, -6285), (3560, -6340), (3560, -6395)],
    [(3960, -5980), (3960, -5920)],
]
CAR_SPOTS = [
    # (x, z, yaw, style, color)
    # sw_lidl (Lidl forecourt + surrounding)
    (3910.0, -6271.0, 90, "sedan", (192, 195, 198)),
    (3900.0, -6274.0, 90, "wagon", (60, 70, 92)),
    (3918.0, -6272.0, 90, "sedan", (168, 42, 36)),
    (3926.0, -6269.0, 0, "van", (222, 224, 224)),
    (3896.0, -6272.0, 90, "sedan", (44, 48, 54)),
    (3860.0, -6244.0, 90, "wagon", (96, 104, 112)),
    # west_autohaus (Autohaus forecourt)
    (3827.0, -6186.0, 90, "sedan", (32, 36, 44)),
    (3828.0, -6192.0, 90, "wagon", (196, 200, 204)),
    (3826.0, -6180.0, 90, "sedan", (150, 36, 32)),
    # center_se (Aral forecourt)
    (4200.0, -6333.0, 0, "sedan", (200, 202, 205)),
    (4195.0, -6333.0, 0, "wagon", (48, 56, 74)),
    (4189.0, -6308.0, 90, "sedan", (166, 42, 38)),
    (4204.0, -6340.0, 0, "sedan", (36, 40, 46)),
    # center_mid (Friedhof)
    (4328.0, -6135.0, 90, "wagon", (70, 78, 86)),
    (4325.0, -6148.0, 0, "sedan", (188, 190, 194)),
    (4230.0, -6200.0, 0, "van", (224, 224, 222)),
    # west_landkreis
    (3524.0, -6188.0, 90, "sedan", (54, 62, 82)),
    (3508.0, -6160.0, 0, "wagon", (160, 44, 38)),
    (3610.0, -6182.0, 0, "sedan", (186, 188, 192)),
    (3640.0, -6108.0, 90, "van", (218, 220, 218)),
    # kirche_sw
    (3672.0, -6252.0, 90, "sedan", (92, 100, 112)),
    (3516.0, -6330.0, 0, "wagon", (146, 40, 36)),
    (3600.0, -6330.0, 0, "sedan", (178, 182, 186)),
    # west_nw / west_ne / mid blocks
    (3740.0, -6020.0, 0, "sedan", (48, 54, 64)),
    (3660.0, -6040.0, 90, "wagon", (198, 200, 202)),
    (3580.0, -5940.0, 0, "sedan", (152, 38, 34)),
    (3760.0, -5990.0, 0, "sedan", (64, 72, 90)),
    (3830.0, -5990.0, 0, "van", (222, 224, 226)),
    (3690.0, -5920.0, 90, "sedan", (184, 186, 190)),
    (3955.0, -6315.0, 0, "sedan", (66, 74, 92)),
    (4155.0, -6308.0, 90, "wagon", (190, 192, 196)),
    (4005.0, -6245.0, 90, "sedan", (154, 40, 36)),
    (4090.0, -6240.0, 0, "van", (220, 222, 220)),
    (3988.0, -6060.0, 0, "sedan", (44, 50, 62)),
    (4100.0, -6062.0, 90, "wagon", (176, 180, 184)),
    (4045.0, -6120.0, 0, "sedan", (196, 198, 200)),
    (3985.0, -5980.0, 90, "sedan", (142, 38, 34)),
    (3990.0, -5900.0, 0, "wagon", (88, 96, 104)),
    (4105.0, -5970.0, 0, "sedan", (52, 58, 74)),
    (4125.0, -5890.0, 90, "van", (224, 226, 224)),
    (4235.0, -5960.0, 0, "sedan", (186, 188, 192)),
]
CAR_SPOTS_BY_KEY = {}

STVO_SPOTS = [
    # (x, z, yaw_deg, code)
    (3886.0, -6280.0, 0, "Z205"), (3884.0, -6291.0, 0, "Z274-30"),
    (3694.0, -6182.0, 90, "Z205"), (3712.0, -6174.0, 90, "Z101"),
    (3870.0, -6286.0, 0, "Z215"), (3722.0, -6198.0, 0, "Z286"),
    (4086.0, -6285.0, 0, "Z205"), (4094.0, -6296.0, 0, "Z274-30"),
    (4100.0, -6355.0, 0, "Z205"), (3962.0, -6358.0, 0, "Z101"),
    (4356.0, -6160.0, 0, "Z205"), (4364.0, -6160.0, 0, "Z286"),
    (4258.0, -6360.0, 0, "Z205"), (4276.0, -6360.0, 0, "Z274-30"),
    (3520.0, -6196.0, 90, "Z286"), (3508.0, -6168.0, 90, "Z205"),
    (3868.0, -5942.0, 0, "H"), (4094.0, -5878.0, 0, "H"),
    (4278.0, -6305.0, 90, "H"), (3680.0, -6256.0, 0, "Z101"),
    (3924.0, -6274.0, 0, "Z274-30"), (3822.0, -6198.0, 90, "Z101"),
    (4194.0, -6324.0, 0, "Z205"), (4332.0, -6144.0, 0, "Z286"),
    (3610.0, -6172.0, 0, "Z215"), (3642.0, -6096.0, 0, "Z274-30"),
    (3792.0, -6248.0, 0, "Z205"), (3960.0, -5920.0, 0, "Z205"),
    (4200.0, -5940.0, 0, "Z101"), (4300.0, -6020.0, 0, "Z286"),
]
BIKE_RACKS = [
    (3928.0, -6270.0, 0.0), (3908.0, -6268.0, 0.0),
    (3820.0, -6196.0, 1.57),
    (3674.0, -6246.0, 0.0),
    (3516.0, -6192.0, 1.57),
    (4256.0, -6004.0, 0.0),
    (4308.0, -6172.0, 1.57),
    (4300.0, -6324.0, 0.0),
    (4078.0, -6070.0, 0.0),
    (3972.0, -6196.0, 0.0),
]


# ---------------------------------------------------------------------------
# Per-block build
# ---------------------------------------------------------------------------

def build_block(gt, gfsb, fa_global, plan, resolved, sb, bi, tiles):
    key, sid, name, rect = sb
    x0, x1, z0, z1 = rect
    anc_x = round((x0 + x1) * 0.5, 2)
    anc_z = round((z0 + z1) * 0.5, 2)
    # Cycle 3: full-sector load radius so oblique overview never culls distant blocks (rScale 1.15 -> 1322 m)
    radius = 1150.0

    scene = MapScene(name=sid, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
    register_mats(scene)
    setup_sign_atlas(scene)
    scene._fa = fa_global
    scene._tree_pts = []
    scene._excl_boxes = []
    # Cycle 6/7: framed secondary street/corner faces on all blocks (aral_starke every 2nd bldg)
    scene._win_enh = True
    scene._win_enh_mod = 2 if key == "aral_starke" else 1
    scene._n_tree_pits = 0
    scene._sw_bollard_ok = True
    scene._sw_bike_ok = key not in ("aral_starke", "lidl_south")
    # Cycle 9: extra roof/gutter detail + 2 more amenities only on blocks with size headroom
    scene._roof_enh = key in ("center_north", "west_north", "autohaus", "west_ne", "center_south", "mid_center")

    # candidate buildings assigned by centroid (matched to precomputed partition)
    blds = []
    for b in gt["buildings"]:
        a = float(b.get("area_m2") or 0.0)
        bt = (b.get("building_type") or "").lower()
        if a < 45.0:
            continue
        if bt in ("garages", "garage") and a < 110.0:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if x0 <= cx < x1 and z0 < cz <= z1:
            blds.append(b)
    blds.sort(key=lambda b: (0 if (b.get("name") or b.get("shop_name")) else 1, -(b.get("height_m") or 0) * (b.get("area_m2") or 0)))
    blds = [b for b in blds if not (key == "west_south" and b.get("id") == CHURCH_ID)]

    # street sample points for "main facade" picker
    street_pts = []
    for s in gt["osm"]["streets"]:
        hw = s.get("highway") or ""
        if hw in ("path", "footway", "steps", "cycleway", "pedestrian"):
            continue
        g = s.get("geometry_world") or []
        step = max(1, len(g) // 6)
        for k in range(0, len(g), step):
            px, pz = float(g[k][0]), float(g[k][1])
            if x0 - 25 <= px <= x1 + 25 and z0 - 25 <= pz <= z1 + 25:
                street_pts.append((px, pz))
    if not street_pts:
        street_pts = [(anc_x, anc_z)]

    if key == "west_south":
        build_wehlheider_kirche(scene, fa_global)

    # detail level: Cycle 3 keeps detail 2 for all blocks (lean framed windows make it affordable)
    detail = 2
    shop_pool = SHOP_NAMES[(bi * 3) % len(SHOP_NAMES): (bi * 3) % len(SHOP_NAMES) + 3]
    if len(shop_pool) < 3:
        shop_pool = SHOP_NAMES[:3]

    # 1. Buildings (named first)
    added = 0
    named_done = {}
    generic_list = []
    for idx, b in enumerate(blds):
        bid = b.get("id") or ""
        nm = (b.get("name") or "").strip()
        if nm and bid not in named_done:
            try:
                handled = build_named_landmark(scene, fa_global, b, idx, sid, street_pts, detail=2, global_idx=bi * 100 + idx)
            except Exception as e:
                print(f"  [named warn] {sid} {nm}: {e!r}")
                handled = False
            if handled:
                named_done[bid] = True
                if bid != "Building_DEHE06180000tm0P":
                    added += 1
                continue
        generic_list.append((idx, b))

    SPECIAL_GENERIC = {"way/160425031", "way/160425040", "way/160540918", "way/814650112", "way/703476092",
                       "way/152027524", "way/163994567", "Building_DEHE06180000tmzq", "way/182560933",
                       "way/163994386", "way/205764321", "way/182709398", "Building_DEHE06180000tlOR",
                       "way/243512331"}
    for idx, b in generic_list:
        bid = b.get("id") or ""
        if bid in SPECIAL_GENERIC:
            try:
                handled = build_named_landmark(scene, fa_global, b, idx, sid, street_pts, detail=2, global_idx=bi * 100 + idx)
            except Exception as e:
                print(f"  [special warn] {sid} {bid}: {e!r}")
                handled = False
            if handled:
                added += 1
                continue
        bh = add_generic_building_v2(scene, fa_global, b, idx, sid, street_pts, detail=detail,
                                     global_idx=bi * 100 + idx, resolved=resolved, shop_pool=shop_pool)
        if bh is not None:
            added += 1

    print(f"[{sid}] buildings added {added}/{len(blds)} (named={len(named_done)}) tris={scene.mesh.triangle_count()}")

    # 1b. Cycle 3 churchyard enclosure + furniture (after all buildings so collision boxes are known)
    if key == "west_south":
        try:
            decorate_churchyard(scene, fa_global, gfsb)
        except Exception as e:
            print("  [churchyard warn]", e)

    # 1c. Cycle 3 commercial forecourts (bays, compact cars, corrals, EV chargers, railings, dock levelers)
    try:
        fc_cars = dress_forecourts(scene, fa_global, gfsb, key, rect)
    except Exception as e:
        print("  [forecourt warn]", e)
        fc_cars = []

    # 1d. Cycle 3 traffic signals + parking meters
    try:
        nsig = place_traffic_signals(scene, fa_global, gfsb, rect)
    except Exception as e:
        print("  [signals warn]", e)
        nsig = 0
    try:
        nmeter = place_parking_meters(scene, fa_global, gfsb, rect, key, bi)
    except Exception as e:
        print("  [meters warn]", e)
        nmeter = 0

    # 2. Sidewalks + street trees + pits + lamps (Cycle 3 expanded split runs: target ~2.8-3.2 km)
    n_blds = len(blds)
    SW_BUDGET = {"west_south": 292.0, "west_north": 115.0, "autohaus": 305.0, "west_ne": 435.0,
                 "lidl_south": 312.0, "mid_center": 418.0, "aral_starke": 300.0, "mid_north": 272.0,
                 "center_south": 262.0, "center_north": 410.0}
    max_sw = SW_BUDGET.get(key, 280.0)
    tree_target = 10 if n_blds <= 45 else 8
    emit_block_sidewalks(scene, fa_global, plan, rect, max_len_m=max_sw, tree_target=tree_target,
                         pits_max=(15 if key in _ROOFY_BLOCKS else 9), lamps_max=(4 if n_blds <= 45 else 3))

    # 3. Parked cars: curated + cached flat spots spread across block (Cycle 3: 4-6 per block)
    cars_added = 0
    cars_cap = 5 if key in ("aral_starke", "west_north", "center_south", "lidl_south") else 4
    # Cycle 5: every parked car uses the polished lofted compact model (painted A/B/C pillars,
    # inset grille/bumper trim, front/rear plates) instead of the heavy mapkit showcase car.
    detail_cap = 0
    n_detailed = 0
    car_colors = [(192, 195, 198), (60, 70, 92), (168, 42, 36), (222, 224, 224), (44, 48, 54), (146, 40, 36), (186, 188, 192)]
    car_styles = ["sedan", "sedan", "wagon", "sedan", "van"]
    detailed_used = set()
    for ci_, (sx, sz, syaw, gspread) in enumerate(CAR_SPOTS_BY_KEY.get(key, [])):
        if n_detailed >= detail_cap:
            break
        if not _rect_contains(rect, sx, sz, 1.0):
            continue
        col_ = car_colors[(bi + ci_) % len(car_colors)]
        sty_ = car_styles[(bi + ci_) % len(car_styles)] if gspread < 0.026 else "sedan"
        if add_car_safe(scene, fa_global, sx, sz, syaw, sty_, col_):
            cars_added += 1
            n_detailed += 1
            detailed_used.add((round(sx, 1), round(sz, 1)))
    for ci_, (mx, mz, myaw, msty, mcol) in enumerate(CAR_SPOTS):
        if n_detailed >= detail_cap:
            break
        if not _rect_contains(rect, mx, mz, 1.0):
            continue
        if add_car_safe(scene, fa_global, mx, mz, myaw, msty, mcol):
            cars_added += 1
            n_detailed += 1
            detailed_used.add((round(mx, 1), round(mz, 1)))
    # compact cars on verified cached flat spots + curated spots (rich count, low vertex cost)
    for src_list in (CAR_SPOTS_BY_KEY.get(key, []), [(c[0], c[1], c[2], 0.01) for c in CAR_SPOTS if _rect_contains(rect, c[0], c[1], 1.0)]):
        for ci_, (sx, sz, syaw, gspread) in enumerate(src_list):
            if cars_added >= cars_cap + 2:
                break
            if not _rect_contains(rect, sx, sz, 1.0):
                continue
            if (round(sx, 1), round(sz, 1)) in detailed_used:
                continue
            if add_compact_car_safe(scene, fa_global, gfsb, sx, sz, syaw, style=car_styles[(bi + ci_) % len(car_styles)],
                                    color=car_colors[(bi + ci_ + 2) % len(car_colors)]):
                cars_added += 1
    cars_added += len(fc_cars)
    print(f"[{sid}] cars={cars_added} (forecourt={len(fc_cars)}) signals={nsig} meters={nmeter} roofs: mansard={getattr(scene,'_n_mansard',0)} hipcap={getattr(scene,'_n_hipcap',0)}")

    # 4. Scatter yard / courtyard / park trees (skip forecourt & churchyard furnished zones)
    rng = random.Random(9173 + bi * 733)
    target_trees = 14 if key == "west_south" else (13 if n_blds <= 42 else 11)
    have_trees = len(getattr(scene, "_tree_pts", []))
    attempts = 0
    species_pool = ["linden", "linden", "oak", "linden", "birch", "linden", "oak", "conifer", "linden"]
    # keep scatter trees out of dressed forecourt rectangles
    excl = list(getattr(scene, "_excl_boxes", []))
    if key == "lidl_south":
        excl.append((3880.0, 3933.0, -6277.5, -6264.5))
        excl.append((3880.0, 3933.0, -6198.0, -6186.0))
        excl.append((3880.0, 3891.0, -6266.0, -6197.0))
    elif key == "autohaus":
        excl.append((3798.0, 3832.0, -6228.0, -6216.0))
        excl.append((3820.0, 3848.0, -6195.0, -6167.0))
    elif key == "aral_starke":
        excl.append((4158.0, 4200.0, -6246.0, -6218.0))
        excl.append((4134.0, 4160.0, -6243.0, -6230.0))
        excl.append((4180.0, 4222.0, -6350.0, -6295.0))
    elif key == "west_north":
        excl.append((3622.0, 3641.0, -6168.0, -6134.0))
    while have_trees < target_trees and attempts < 360:
        attempts += 1
        tx = rng.uniform(x0 + 2.0, x1 - 2.0)
        tz = rng.uniform(z0 + 2.0, z1 - 2.0)
        if any(ex[0] <= tx <= ex[1] and ex[2] <= tz <= ex[3] for ex in excl):
            continue
        sp = species_pool[(attempts + bi) % len(species_pool)]
        if add_tree_safe(scene, fa_global, tx, tz, species=sp, scale=0.80 + 0.05 * (attempts % 5), min_sep=6.8, extra_ok=True):
            have_trees += 1
    # Cycle 4: restore canopy density to 220+ native trees (budget freed via sign atlas + lean windows + compact textures)
    TREE_TARGET_BY_KEY = {
        "west_south": 29, "west_north": 36, "autohaus": 38, "west_ne": 38, "lidl_south": 27,
        "mid_center": 31, "aral_starke": 25, "mid_north": 33, "center_south": 35, "center_north": 46,
    }
    add_extra_native_trees(scene, fa_global, gfsb, key, rect, TREE_TARGET_BY_KEY.get(key, 22),
                           excl, seed=9173 + bi * 733)
    print(f"[{sid}] trees_total={len(getattr(scene, '_tree_pts', []))}")

    # 4b. Cycle 6/9/10: lean street amenities (benches / planters / bollards / bike racks)
    try:
        n_amen = place_sidewalk_amenities(
            scene, fa_global, gfsb, key, rect,
            max_items=(14 if key in _BIG_ROOMY_BLOCKS else (9 if key in _ROOFY_BLOCKS else 7)))
        print(f"  [amenities] {key}: +{n_amen} benches/planters")
    except Exception as e:
        print("  [amenities warn]", e)

    # 5. Global curated props inside this block
    for (sx, sz, syaw, _pk, px, pz, pyaw) in SHELTERS:
        if _rect_contains(rect, sx, sz, 0.3):
            try:
                scene.add_bus_shelter((sx, sz), yaw=syaw, bays=2, style="de_glass_dark")
            except Exception as e:
                print("  [shelter warn]", e)
            try:
                furniture_de.add_nvv_stop_pylon(scene, (px, pz), yaw=pyaw)
            except Exception as e:
                print("  [pylon warn]", e)
    for (p0, p1, wd) in ZEBRAS:
        mx, mz = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
        if _rect_contains(rect, mx, mz, 0.0):
            try:
                add_rm_zebra(scene, p0, p1, width=wd)
            except Exception as e:
                print("  [zebra warn]", e)
    for (bx, bz, byaw) in BENCHES:
        if key == "west_south" and abs(bx - 3514.5) < 0.5:
            continue
        if _rect_contains(rect, bx, bz, 0.0):
            if pts_free(scene, fa_global, [(bx, bz), (bx + 0.8, bz), (bx - 0.8, bz), (bx, bz + 0.5), (bx, bz - 0.5)], 0.26, 0.15):
                try:
                    furniture_de.add_german_park_bench(scene, (bx, bz), yaw=byaw, length=1.8)
                except Exception as e:
                    print("  [bench warn]", e)
    for (px, pz, pyaw) in PLANTERS:
        if _rect_contains(rect, px, pz, 0.0):
            if pts_free(scene, fa_global, [(px, pz), (px + 0.55, pz), (px - 0.55, pz), (px, pz + 0.55), (px, pz - 0.55)], 0.28, 0.15):
                try:
                    furniture_de.add_hex_concrete_planter(scene, (px, pz), yaw=pyaw, with_shrub=True)
                except Exception as e:
                    print("  [planter warn]", e)
    for (px, pz, pyaw) in BOLLARDS:
        if _rect_contains(rect, px, pz, 0.0):
            if pts_free(scene, fa_global, [(px, pz)], 0.28, 0.12):
                try:
                    furniture_de.add_stvo_bollard(scene, (px, pz), yaw=pyaw)
                except Exception as e:
                    print("  [bollard warn]", e)
    for (px, pz, pyaw) in POST_BOXES:
        if _rect_contains(rect, px, pz, 0.0):
            if pts_free(scene, fa_global, [(px, pz), (px + 0.4, pz), (px, pz + 0.4)], 0.3, 0.15):
                try:
                    furniture_de.add_deutsche_post_box(scene, (px, pz), yaw=pyaw)
                except Exception as e:
                    print("  [postbox warn]", e)
    for (px, pz, pyaw) in RECYCLING:
        if _rect_contains(rect, px, pz, 0.0):
            if pts_free(scene, fa_global, [(px, pz), (px + 1.8, pz), (px - 1.8, pz), (px, pz + 0.8)], 0.3, 0.2):
                try:
                    furniture_de.add_glass_recycling_bank(scene, (px, pz), yaw=pyaw)
                except Exception as e:
                    print("  [recycling warn]", e)
    hedges_done = 0
    for hi_, hp in enumerate(HEDGES):
        if hedges_done >= 2:
            break
        mx, mz = hp[len(hp) // 2]
        if _rect_contains(rect, mx, mz, 0.0):
            add_hedge_safe(scene, fa_global, hp, height=1.12, width=0.8, seed=31 + bi * 7 + hi_)
            hedges_done += 1
    lamps_done = 0
    for row in LAMP_ROWS:
        if lamps_done >= 2:
            break
        mx, mz = row[len(row) // 2]
        if _rect_contains(rect, mx, mz, 0.0):
            add_lamp_row_safe(scene, fa_global, row, spacing=25.0, style="de_galv_led", height=8.0)
            lamps_done += 1
    for (sx, sz, syaw, code) in STVO_SPOTS:
        if _rect_contains(rect, sx, sz, 0.0):
            add_sign_safe(scene, fa_global, sx, sz, syaw, code=code)
    for (rx_, rz_, ryaw) in BIKE_RACKS:
        if _rect_contains(rect, rx_, rz_, 0.0):
            try:
                add_bike_rack(scene, fa_global, rx_, rz_, ryaw)
            except Exception as e:
                print("  [bike rack warn]", e)

    # 5b. Cycle 5: grounded courtyard clutter (wheelie bins / pallets / dumpster clusters)
    try:
        add_courtyard_clutter(scene, fa_global, gfsb, key, rect, seed=5001 + bi * 97,
                              n_clusters=(3 if getattr(scene, "_roof_enh", False) else 2))
    except Exception as e:
        print("  [yard clutter warn]", e)

    # 6. Export GLB
    finalize_scene_assets(scene)
    glb_path = os.path.join(OUT_DIR, f"{sid}.glb")
    manifest_path = os.path.join(SDIR, "build", f"{sid}_manifest.json")
    ok, report = scene.build_and_verify(glb_path, max_mib=2.20, out_manifest_json=manifest_path, raise_on_fail=False)
    print(f"[{sid}] ok={ok} blds={added}/{len(blds)} tris={report.get('tris')} verts={report.get('verts')} "
          f"size={report.get('size_mib')} road_hits={report.get('road_hits')} lev={report.get('max_levitation_m')} "
          f"wheel={report.get('wheel_sink_m')} wavy={report.get('wavy_curb_ok')} masks={report.get('mask_overlaps')} "
          f"imgs={report.get('image_count')} trees={len(scene.tree_instances)}")
    if not ok:
        errs = report.get("errors") or []
        print("  ERRORS:", errs[:6])
        for k in ("road_hit_details", "levitation", "levitations", "wheel_sink", "curb_wavy"):
            v = report.get(k)
            if v:
                print(f"  {k}:", str(v)[:900])
    spec = {
        "scene": scene,
        "id": sid,
        "name": name,
        "glb": glb_path,
        "report": report,
        "extra_masks": [{"minX": x0, "maxX": x1, "minZ": z0, "maxZ": z1}],
    }
    return spec, ok


def add_generic_building_v2(scene, fa, bld, idx, block_id, street_pts, detail=2, global_idx=0, resolved=None, shop_pool=None):
    """Generic building using pre-resolved footprint (cuts global FSB probing cost)."""
    poly = bld.get("polygon_world") or bld.get("hull_world") or []
    btype = (bld.get("building_type") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    h_total = max(3.6, float(bld.get("height_m") or 10.0))
    shop_name = (bld.get("shop_name") or "").strip()
    rng = random.Random(idx * 137 + 11 + global_idx)
    bid = bld.get("id") or ""

    ent = resolved.get(bid) if resolved is not None else None
    if ent is not None:
        if len(ent) >= 5:
            fp, meth, cok, pitched_ok, roof_fix, wall_fix = ent[:6]
        else:
            fp, meth, cok, pitched_ok = ent
            roof_fix, wall_fix = None, None
    else:
        fp = None
        roof_fix, wall_fix = None, None
    if fp is None:
        fp, meth, cok = resolve_footprint(fa, poly, pitched=False, min_area=8.0, max_pts=20)
        pitched_ok = False
        if fp is None:
            print(f"  [DROP] {block_id} {bid} c=({bld.get('cx')},{bld.get('cz')}) a={bld.get('area_m2')}")
            return None

    commercial = btype in ("commercial", "retail", "supermarket", "school", "kindergarten", "industrial", "office")
    is_poly = (len(fp) != 4)
    area = poly_area(fp)

    if btype == "garages":
        roof = "flat"
    elif roof_fix in ("gable", "hip"):
        roof = roof_fix
    elif commercial or "flat" in rshape or (h_total >= 16.0 and float(bld.get("area_m2") or 0) > 150.0):
        roof = "flat"
    elif is_poly or not pitched_ok:
        roof = "flat"
    elif "hip" in rshape and h_total < 18.0:
        roof = "hip"
    elif btype in ("apartments", "residential", "terrace") and (idx % 4 == 0 or idx % 7 == 0):
        roof = "hip"
    elif btype in ("house", "detached", "semidetached_house", "yes") and idx % 5 == 0:
        roof = "hip"
    else:
        roof = "gable"

    # Cycle 5 roof upgrades: 3-4 storey residential 4-vert blocks -> true mansard double-slope
    # roof + lucarne dormer band; flat commercial/office roofs -> low-pitch hipped parapet cap.
    _span0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
    _span1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
    _short_span = min(_span0, _span1)
    _hsh = len(bld.get("id") or "")
    _bi = global_idx // 100
    _mcap = 6 if block_id in ("ks031_west_north", "ks031_center_north") else (
        5 if block_id in ("ks031_autohaus", "ks031_west_ne", "ks031_center_south") else (
            4 if block_id == "ks031_mid_center" else (
                3 if block_id == "ks031_mid_north" else 2)))
    use_mansard = False
    if (roof in ("gable", "hip") and not is_poly and pitched_ok
            and 9.8 <= h_total <= 16.5 and area >= 85.0 and _short_span >= 6.4
            and btype in ("apartments", "residential", "terrace", "yes", "mixed", "semidetached_house", "house", "detached")
            and ((idx * 5 + _bi * 3 + _hsh) % 3 == 0)
            and getattr(scene, "_n_mansard", 0) < _mcap):
        use_mansard = True
        roof = "mansard"
    use_hip_cap = False
    if (roof == "flat" and not (btype in ("garages", "garage")) and area >= 72.0 and h_total <= 26.0
            and (commercial or btype in ("apartments", "residential", "yes", "mixed", "terrace", "office",
                                         "house", "detached", "semidetached_house", "dormitory"))
            and ((idx + _bi * 2 + _hsh) % 5 != 0)):
        use_hip_cap = True

    # wall / roof materials (Cycle 3: solid-color palette for variety + zero texture bytes,
    # mixed with capped PBR plaster/clay/slate accents)
    wall_pool = [
        "plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "WallCreamDE",
        "WallSandDE", "WallSageDE", "WallRoseDE", "WallSlateBlueDE", "WallTerracottaDE",
        "PlasterOchreDE", "SandstoneBuffDE", "WallBrickRedDE",
    ]
    roof_pbr = ["roof_clay_de", "roof_clay_de", "roof_slate_de", "RoofClayDarkDE", "RoofClayLightDE",
                "RoofSlateDarkDE", "RoofSlateBlueDE"]
    if commercial:
        wall_mat = ["ConcreteLightDE", "plaster_grey_de", "plaster_warm_de", "WallSandDE"][(idx + global_idx) % 4]
        roof_mat = "roof_metal_de" if rng.random() < 0.4 else "concrete_conc"
    elif roof == "hip":
        wall_mat = wall_pool[(idx * 5 + 1 + global_idx) % len(wall_pool)]
        if "slate" in rcol or "grey" in rcol:
            roof_mat = ("roof_slate_de", "RoofSlateDarkDE", "RoofSlateBlueDE")[(idx + global_idx) % 3]
        else:
            roof_mat = ("roof_clay_de", "RoofClayDarkDE", "RoofClayLightDE")[(idx + global_idx) % 3]
    else:
        wall_mat = wall_pool[(idx * 7 + global_idx) % len(wall_pool)]
        if btype in ("apartments", "residential") and (idx % 5 == 0):
            wall_mat = ["plaster_cream_de", "plaster_warm_de", "PlasterOchreDE", "PlasterRoseDE"][idx % 4]
        roof_mat = roof_pbr[(idx + global_idx) % len(roof_pbr)]
    if btype == "garages":
        wall_mat = "plaster_grey_de"
        roof_mat = "concrete_conc"
    if roof_fix in ("gable", "hip"):
        # Cycle 4: DOP20-informed roof tone for newly pitched conversions (warm terracotta vs slate/grey).
        r_, g_, b_ = dop_rgb(float(bld.get("cx") or poly_centroid(fp)[0]), float(bld.get("cz") or poly_centroid(fp)[1]))
        if r_ > g_ + 16 and g_ > b_ + 8 and r_ > 145:
            roof_mat = ("roof_clay_de", "RoofClayDarkDE", "RoofClayLightDE")[(idx + global_idx) % 3]
        else:
            roof_mat = ("roof_slate_de", "RoofSlateDarkDE", "RoofSlateBlueDE", "RoofClayDarkDE")[(idx + global_idx) % 4]
        if wall_fix:
            wall_mat = wall_fix
    if use_mansard:
        roof_mat = ("RoofSlateDarkDE", "RoofSlateBlueDE", "roof_slate_de", "RoofClayDarkDE")[(idx + global_idx) % 4]
    if use_hip_cap:
        roof_mat = ("RoofSlateDarkDE", "RoofSlateBlueDE", "roof_slate_de", "roof_metal_de")[(idx + global_idx) % 4]

    # floors / floor_h
    if roof == "flat":
        roof_add = 0.55 + (0.45 if is_poly else 0.0) + (1.15 if use_hip_cap else 0.0)
        floor_h = 3.25 if h_total > 15 else 3.0
        floors = max(1, min(10, int(round((h_total - 0.65 - roof_add) / floor_h))))
        if h_total >= 3.0 and floors > max(1, int(h_total / 3.4)) + 1:
            floors = max(1, int(h_total / 3.4))
        floor_h = max(2.7, min(4.2, (h_total - 0.65 - roof_add) / max(1, floors)))
        h_total_eff = 0.65 + floors * floor_h + roof_add
    else:
        span0 = math.hypot(fp[1][0] - fp[0][0], fp[1][1] - fp[0][1])
        span1 = math.hypot(fp[2][0] - fp[1][0], fp[2][1] - fp[1][1])
        short_span = min(span0, span1)
        floor_h = 3.0 if h_total > 8 else 2.85
        if roof == "mansard":
            roof_add = min(3.30, max(2.25, short_span * 0.30))
            floors = 3 if h_total < 13.0 else 4
        else:
            roof_add = min(3.7, max(1.55, short_span * (0.29 if roof == "hip" else 0.31)))
            floors = max(1, min(5, int(round((h_total - 0.65 - roof_add) / floor_h))))
        floor_h = max(2.65, min(3.6, (h_total - 0.65 - roof_add) / max(1, floors)))
        h_total_eff = 0.65 + floors * floor_h + roof_add
    if btype == "garages":
        floors = 1
        floor_h = 3.1
        h_total_eff = 0.65 + 3.1 + 0.55
        use_mansard = False
        use_hip_cap = False

    bh = make_bld(scene, fp, floors, floor_h, roof, roof_mat, wall_mat, f"{block_id}_b{idx:03d}", collider=bool(cok))
    if use_mansard:
        rh_m = max(1.85, roof_add - 0.34)
        if add_mansard_roof(scene, bh, idx + global_idx, roof_add=rh_m, roof_mat=roof_mat):
            bh.roof_h = 0.46 + rh_m
            scene._n_mansard = getattr(scene, "_n_mansard", 0) + 1
        else:
            use_mansard = False
    elif use_hip_cap:
        if add_hip_cap(scene, bh, idx + global_idx, mat=roof_mat):
            bh._hip_cap = True
            bh.roof_h = 1.70
            scene._n_hipcap = getattr(scene, "_n_hipcap", 0) + 1
        else:
            use_hip_cap = False
    if not cok:
        try:
            obb_, meta = kbk.oriented_rect_from_poly(fp)
            scene.register_collision_box(f"{block_id}_b{idx:03d}_cb", "building", meta["cx"], meta["cz"],
                                         meta["length"], meta["width"], meta["yaw"], bh.ground_y_min,
                                         bh.eave_y + bh.roof_h - bh.ground_y_min, footprint_xz=[list(p) for p in fp])
        except Exception:
            pass

    edge_lens = [(i, bh.faces[str(i)]["L"]) for i in range(bh.n_edges)]
    edge_lens.sort(key=lambda t: -t[1])
    main_edge = pick_street_edge(bh, street_pts) if (street_pts and bh.n_edges > 1) else edge_lens[0][0]
    if bh.faces[str(main_edge)]["L"] < 3.5:
        main_edge = edge_lens[0][0]

    has_shop = False
    shop_edge = None
    _shop_street = block_id in ("ks031_mid_north", "ks031_mid_center", "ks031_center_south")
    shop_ok_type = commercial or btype in ("apartments", "mixed", "residential", "yes", "terrace", "semidetached_house") or bool(shop_name)
    if shop_ok_type and bh.floors >= 2 and bh.faces[str(main_edge)]["L"] >= 7.6 and h_total_eff >= 7.4:
        used_sign = None
        if shop_name:
            used_sign = shop_name.upper()[:26]
        elif btype in ("commercial", "retail", "supermarket"):
            used_sign = (shop_pool or ["BACKEREI"])[(idx + global_idx) % len(shop_pool or ["BACKEREI"])]
        elif btype in ("apartments", "mixed", "yes") and (idx % 3 == 0 or (_shop_street and idx % 2 == 0)):
            used_sign = (shop_pool or SHOP_NAMES)[(idx + global_idx) % len(shop_pool or SHOP_NAMES)]
        if used_sign:
            fr_m = bh.faces[str(main_edge)]
            awn = AWNING_MATS[(idx + global_idx) % len(AWNING_MATS)] if (idx % 2 == 0 or btype in ("commercial", "retail", "supermarket") or _shop_street) else None
            try:
                if add_fast_shopfront(scene, bh, fr_m, bh.floors, bh.floor_h, used_sign, awning_mat=awn,
                                      frame_mat="DarkMetalFrameDE" if idx % 3 else "WhiteFrameDE"):
                    has_shop = True
                    shop_edge = main_edge
            except Exception as e:
                print("  [shop warn]", e)
            # Cycle 6: projecting blade/plaque wall sign on shop & commercial streets
            if has_shop and (idx % 2 == 0 or _shop_street):
                try:
                    Lm_ = fr_m["L"]
                    u0_b = 1.05 if idx % 2 == 0 else max(1.05, Lm_ - 1.67)
                    yb_ = bh.plinth_top_y + (bh.floor_h + 1.15 if _shop_street and bh.floors >= 2 else 2.52)
                    yb_ = min(yb_, bh.eave_y - 0.90)
                    ign_m = bh.collision.get("id") if getattr(bh, "collision", None) else None
                    if face_envelope_free(scene, fa, fr_m, u0_b, u0_b + 0.62, yb_, yb_ + 0.72, 0.78, 0.32, 0.12, ign_m):
                        emit_face_box(scene, fr_m, u0_b, u0_b + 0.62, yb_, yb_ + 0.72, 0.06, 0.78,
                                      "WallSignRedDE" if (idx + global_idx) % 3 == 0 else "WallSignBlueDE")
                        emit_face_quad(scene, fr_m, u0_b + 0.08, u0_b + 0.54, yb_ + 0.12, yb_ + 0.34, 0.789, "WallSignWhiteDE")
                        emit_face_quad(scene, fr_m, u0_b + 0.08, u0_b + 0.36, yb_ + 0.44, yb_ + 0.58, 0.789,
                                       "KS031PlayYellowDE" if (idx + global_idx) % 3 == 0 else "WallSignWhiteDE")
                        # Cycle 7: side-projected blade face with glyph text from ShopSign_ATLAS
                        try:
                            k_wb = scene.mat_bank.make_shop_sign_tex(used_sign[:12], bg_rgb=(16, 52, 110), fg_rgb=(248, 248, 246))
                            p_f0 = fpt(fr_m, u0_b + 0.08, yb_ + 0.12, 0.79)
                            p_f1 = fpt(fr_m, u0_b + 0.54, yb_ + 0.12, 0.79)
                            p_f2 = fpt(fr_m, u0_b + 0.54, yb_ + 0.60, 0.79)
                            p_f3 = fpt(fr_m, u0_b + 0.08, yb_ + 0.60, 0.79)
                            for sgn_b in (1.0, -1.0):
                                ww_ = (fr_m["nx"] * sgn_b, 0.0, fr_m["nz"] * sgn_b)
                                emit_poly_w(scene, [p_f0, p_f1, p_f2, p_f3], k_wb, want_world=ww_, uv_rect=_SIGN_UV.get(k_wb))
                        except Exception:
                            pass
                except Exception as e:
                    print("  [wallsign warn]", e)
            # Cycle 7: corner-building second shopfront on shop streets (no awning, short bays)
            if has_shop and _shop_street and idx % 3 == 0:
                for fi2 in range(bh.n_edges):
                    if fi2 == main_edge or bh.faces[str(fi2)]["L"] < 8.0:
                        continue
                    fr_c = bh.faces[str(fi2)]
                    mx2 = fr_c["p0"][0] + fr_c["ux"] * fr_c["L"] * 0.5 + fr_c["nx"] * 2.0
                    mz2 = fr_c["p0"][1] + fr_c["uz"] * fr_c["L"] * 0.5 + fr_c["nz"] * 2.0
                    if not any((mx2 - sx) ** 2 + (mz2 - sz) ** 2 <= 100.0 for sx, sz in street_pts):
                        continue
                    try:
                        s2_ = (shop_pool or SHOP_NAMES)[(idx + global_idx + 3) % len(shop_pool or SHOP_NAMES)]
                        if add_fast_shopfront(scene, bh, fr_c, bh.floors, bh.floor_h, s2_, awning_mat=None, glass_mullions=False):
                            break
                    except Exception:
                        break

    decorate_windows(scene, bh, idx + global_idx * 3, detail=detail, street_pts=street_pts,
                     shop_edge=shop_edge, main_edge=main_edge)

    # Entry door + tiny canopy on another face for non-shop residential buildings
    if (not has_shop) and bh.floors >= 2 and edge_lens[1][1] >= 6.5 and idx % 2 == 0:
        for i, L in edge_lens:
            if i != main_edge and L >= 6.5:
                fr_e = bh.faces[str(i)]
                uc = L * 0.5
                emit_simple_window(scene, fr_e, uc, bh.plinth_top_y + 0.10, 1.15, 2.10)
                try:
                    ign = bh.collision.get("id") if getattr(bh, "collision", None) else None
                    if face_envelope_free(scene, fa, fr_e, uc - 0.75, uc + 0.75, bh.plinth_top_y + 2.30, bh.plinth_top_y + 2.50, 0.80, 0.03, 0.04, ign):
                        emit_face_box(scene, fr_e, uc - 0.75, uc + 0.75, bh.plinth_top_y + 2.34, bh.plinth_top_y + 2.46, 0.0, 0.72, "plinth_dark_de")
                except Exception:
                    pass
                break

    # Balconies on multi-storey residential (Cycle 5: lean stacks, restored above shop streets)
    _bal_ok = (not is_poly) and btype in ("apartments", "residential", "mixed", "yes", "terrace")
    if _shop_street:
        _bal_ok = _bal_ok and bh.floors >= 2 and area >= 105 and (idx % 2 == 0 or idx % 3 == 0)
    else:
        _bal_ok = _bal_ok and bh.floors >= 3 and area >= 130 and idx % 3 != 2
    if _bal_ok:
        n_stacks = 2 if (detail >= 2 and edge_lens[0][1] >= (10.5 if getattr(scene, "_roof_enh", False) else 12.0)) else 1
        placed = 0
        cand_faces = [main_edge] + [i for i, L in edge_lens if i != main_edge and L >= 8.5]
        for fi in cand_faces:
            if placed >= n_stacks:
                break
            fr = bh.faces[str(fi)]
            if (fi == shop_edge and not _shop_street) or fr["L"] < 6.5:
                continue
            uc = fr["L"] * (0.24 if placed == 0 else 0.74)
            nfl = min(2, bh.floors - 1)
            try:
                if add_balcony_stack(scene, bh, fr, uc, bh.floors, bh.floor_h, n_fl=nfl):
                    placed += 1
            except Exception as e:
                print("  [balc warn]", e)

    # Cycle 9: second gutter+downspout on a non-main face for roomy blocks, plus ridge vents
    try:
        if getattr(scene, "_roof_enh", False) and bh.n_edges == 4 and bh.roof != "flat":
            alt_face = None
            for fi in range(bh.n_edges):
                if fi != main_edge and bh.faces[str(fi)]["L"] >= 5.0:
                    alt_face = fi
            if alt_face is not None and (idx % 2 == 0 or getattr(scene, "_roof_enh", False)):
                add_gutter_downspouts(scene, bh, idx + global_idx, fa, face_idx=alt_face)
            if (idx % 3 == 0 or (getattr(scene, "_roof_enh", False) and idx % 2 == 0)) and bh.faces["0"]["L"] >= 8.0:
                rng_v = random.Random(idx * 37 + 11)
                cx_v, cz_v = poly_centroid(bh.footprint.tolist() if hasattr(bh.footprint, "tolist") else bh.footprint)
                # lean galvanised roof vent pipe cluster near ridge
                vx = cx_v + (rng_v.random() - 0.5) * 1.6
                vz = cz_v + (rng_v.random() - 0.5) * 1.6
                vy0 = bh.eave_y + max(0.8, bh.roof_h * 0.72)
                vy1 = vy0 + 0.62
                orb_box(scene, vx, 0.5 * (vy0 + vy1), vz, 0.0, 0.13, 0.13, vy1 - vy0, "GalvSteelDE")
                orb_box(scene, vx, vy1 + 0.06, vz, 0.0, 0.20, 0.20, 0.10, "SignalBlackDE")
                orb_box(scene, vx + 0.52, 0.5 * (vy0 + vy1 - 0.1), vz + 0.30, 0.0, 0.075, 0.075, vy1 - vy0 - 0.1, "GalvSteelDE")
    except Exception as e:
        print("  [roof enh warn]", e)

    # Cycle 5: lean eave gutter strip + corner downspout on ~half of pitched/mansard buildings
    try:
        if bh.n_edges == 4 and bh.roof != "flat" and ((idx + global_idx) % 2 == 0 or use_mansard):
            add_gutter_downspouts(scene, bh, idx + global_idx, fa, face_idx=main_edge)
    except Exception as e:
        print("  [drain warn]", e)

    # Roof clutter (Cycle 3: chimneys + dormers/skylights on most pitched roofs)
    try:
        if bh.roof != "flat" and len(fp) == 4:
            if idx % 2 == 0 or detail >= 2:
                add_chimney(scene, bh, idx + global_idx)
            if idx % 3 != 2 or detail >= 2:
                add_dormer_or_skylight(scene, bh, idx + global_idx)
        elif bh.roof == "flat" and not getattr(bh, "_hip_cap", False):
            cx, cz = poly_centroid(fp)
            rh = bh.eave_y + 0.55
            if idx % 2 == 0 or bh.floors >= 2:
                add_world_box(scene, cx - 1.25, bh.eave_y + 0.16, cz - 0.95, cx + 1.25, rh + 1.05, cz + 0.95, "plaster_grey_de")
            if idx % 3 == 0:
                add_world_box(scene, cx + 1.8, bh.eave_y + 0.16, cz + 1.2, cx + 2.6, rh + 0.75, cz + 2.0, "GalvSteelDE")
            if idx % 4 == 1:
                # stair bulkhead / roof access hatch
                add_world_box(scene, cx - 2.3, bh.eave_y + 0.16, cz + 1.3, cx - 1.2, rh + 1.35, cz + 2.4, "ConcreteLightDE")
    except Exception as e:
        print("  [clutter warn]", e)

    # For 4-vert flat roofs, optionally add a visible sloped/metal edge trim band
    return bh


def scan_car_spots(fsb, fa, rect, tol=0.034):
    """Scan block rect for flat, off-road, collision-grid-clear car positions."""
    from mapkit.terrain_math import footprint_min_ground_y
    L, W = 4.46, 1.78
    out = []
    bx0, bx1, bz0, bz1 = rect
    x = bx0 + 3.6
    while x < bx1 - 3.6:
        z = bz0 + 3.6
        while z < bz1 - 3.6:
            for yaw in (0, 90):
                rad = math.radians(yaw)
                ca, sa = math.cos(rad), math.sin(rad)

                def w(lx, ly):
                    return (x + lx * ca - ly * sa, z - (lx * sa + ly * ca))
                hx, hy = L * 0.5 + 0.30, W * 0.5 + 0.30
                ok = True
                for lx in (-hx, 0.0, hx):
                    for ly in (-hy, 0.0, hy):
                        if fa.has(*w(lx, ly)):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                for lx in (-L * 0.4, 0.0, L * 0.4):
                    for ly in (-hy, hy):
                        if fa.has(*w(lx, ly)):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                rad2 = math.radians(yaw + 90.0)
                cb, sb_ = math.cos(rad2), math.sin(rad2)
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        if fa.has(x + su * L * cb - sv * W * sb_, z + su * L * sb_ + sv * W * cb):
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    continue
                g0 = float(footprint_min_ground_y(fsb, x, z, footprint_r=2.05))
                prev = fa.pad(x, z, 0.0)
                highs = []
                for lx, ly in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy), (0.0, 0.0), (-1.3, 0.0), (1.3, 0.0)):
                    px, pz = w(lx, ly)
                    try:
                        highs.append(float(fsb.surface_y(px, pz, mode="max_ground")))
                    except Exception:
                        highs.append(g0)
                spread = max(highs) - g0
                if spread <= 0.078:
                    if all(math.hypot(x - p[0], z - p[1]) > 6.8 for p in out):
                        out.append((round(x, 1), round(z, 1), yaw, round(spread, 3)))
                        break
            z += 2.4
        x += 2.4
    return out


def add_rm_zebra(scene, p0, p1, width=3.0):
    """Flush RM_ZebraStripeDE German zebra crossing (+0.018 m over live asphalt, FM-exempt)."""
    fsb = scene.fsb
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.2:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w = 0.50
    margin = 0.30
    usable = L - 2.0 * margin
    n_bars = max(3, int(round(usable / 1.0)))
    pitch = usable / n_bars
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = uc - bar_w * 0.5, uc + bar_w * 0.5
        va, vb = -W * 0.5, W * 0.5
        w_pts = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        if not all(fsb.has_asphalt(x, z) for x, z in w_pts):
            continue
        rys = [fsb.surface_y(x, z, mode="road") for x, z in w_pts]
        if max(rys) - min(rys) > 0.09:
            continue
        l_pts = [scene.to_local(x, ry + 0.018, z) for (x, z), ry in zip(w_pts, rys)]
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_lamp_row_safe(scene, fa, pts_xz, spacing=24.0, style="de_galv_led", height=8.2):
    pts = [(float(p[0]), float(p[1])) for p in pts_xz]
    if not pts:
        return
    spacing = max(4.0, float(spacing))
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1]
    if total < 1e-3:
        stations = [pts[0]]
    else:
        n_l = max(1, int(math.floor(total / spacing)))
        stations = []
        for k in range(n_l + 1):
            s_t = k * (total / max(1, n_l))
            for i in range(len(pts) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(pts) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = max(0.0, min(1.0, (s_t - cum[i]) / seg))
                    stations.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t,
                                     pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
                    break

    def spot_ok(x, z):
        if fa.pad(x, z, 0.85):
            return False
        for cb in getattr(scene, "collision_boxes", []) or []:
            aabb = cb.get("aabb")
            if not aabb or len(aabb) < 4:
                continue
            if (aabb[0] - 0.85) <= x <= (aabb[1] + 0.85) and (aabb[2] - 0.85) <= z <= (aabb[3] + 0.85):
                return False
        return True

    for sx, sz in stations:
        pick = None
        if spot_ok(sx, sz):
            pick = (sx, sz)
        else:
            for ri in range(1, 13):
                rr = ri * 0.5
                for k in range(16):
                    ang = math.tau * k / 16.0
                    nx = sx + math.cos(ang) * rr
                    nz = sz + math.sin(ang) * rr
                    if spot_ok(nx, nz):
                        pick = (nx, nz)
                        break
                if pick is not None:
                    break
        if pick is None:
            continue
        try:
            scene.add_lamp_row([(pick[0], pick[1])], spacing=spacing, style=style, height=height)
        except Exception as e:
            print("  [lamp warn]", e)


SUBBLOCKS = [
    ("west_south", "ks031_west_south", "KS-031 Wehlheider Kirche, Kita & Kohlenstrasse South", (3500.0, 3680.0, -6400.0, -6160.0)),
    ("west_north", "ks031_west_north", "KS-031 Esso, Tapetenpassage & Virchowstrasse West", (3500.0, 3680.0, -6160.0, -5850.0)),
    ("autohaus", "ks031_autohaus", "KS-031 Autohaus Hermann & Am Heimbach", (3680.0, 3860.0, -6400.0, -6160.0)),
    ("west_ne", "ks031_west_ne", "KS-031 Kleiner Holzweg & Northwest", (3680.0, 3860.0, -6160.0, -5850.0)),
    ("lidl_south", "ks031_lidl_south", "KS-031 Lidl, Jung Spedition & Pettenkoferstrasse", (3860.0, 4070.0, -6400.0, -6160.0)),
    ("mid_center", "ks031_mid_center", "KS-031 Schoenfelder Strasse Center & Betz", (3860.0, 4070.0, -6160.0, -5850.0)),
    ("aral_starke", "ks031_aral_starke", "KS-031 Aral, Starke+Reichert & Center Highrise South", (4070.0, 4305.0, -6400.0, -6160.0)),
    ("mid_north", "ks031_mid_north", "KS-031 Schoenfelder Strasse North", (4070.0, 4305.0, -6160.0, -5850.0)),
    ("center_south", "ks031_center_south", "KS-031 Center South & Kohlenstrasse East", (4305.0, 4450.0, -6400.0, -6160.0)),
    ("center_north", "ks031_center_north", "KS-031 Friedhofsverwaltung & Froebelseminar North", (4305.0, 4450.0, -6160.0, -5850.0)),
]

SPECIAL_IDS = {
    "Building_DEHE06180000tlYE", "Building_DEHE06180000tm0P", "Building_DEHE06180000tm0I",
    "way/205764321", "Building_DEHE06180000tlOR", "way/160425031", "way/160425040",
    "way/160540918", "way/814650112", "way/703476092", "way/152027524", "way/163994567",
    "Building_DEHE06180000tmzq", "way/182560933", "way/163994386", "way/182709398",
    "way/243512331",
}


def main():
    import time
    t0 = time.time()
    gt = kbk.load_sector_gt(SECTOR_ID)
    tiles = [[407, 387], [407, 388], [408, 387], [408, 388]]
    try:
        from baunatal_core_fsb_utils import FSBSurfaceSampler
        gfsb = FSBSurfaceSampler(tiles, anchor_x=3975.0, anchor_z=-6125.0, roi=None, cell_size=8.0)
    except Exception as e:
        print("FSB global load warn:", e)
        gfsb = None
    if gfsb is not None:
        fa_global = FastAsphalt(gfsb)
    else:
        fa_global = None

    # Resolve generic footprints once globally
    resolved = {}
    if fa_global is not None:
        for b in gt["buildings"]:
            a = float(b.get("area_m2") or 0.0)
            bt = (b.get("building_type") or "").lower()
            if a < 45.0:
                continue
            if bt in ("garages", "garage") and a < 110.0:
                continue
            bid = b.get("id") or ""
            if bid in SPECIAL_IDS:
                continue
            poly = b.get("polygon_world") or b.get("hull_world") or []
            if not poly:
                continue
            fp = None
            pitched_ok = False
            roof_fix = None
            wall_fix = None
            try:
                pts = ensure_ccw(clean_poly(clip_rect(poly, BBOX[0], BBOX[1], BBOX[2], BBOX[3]), eps=0.28, max_pts=14))
                if len(pts) <= 4 and len(pts) >= 3 and env_poly_clear(fa_global, pts, 0.14, 0.50):
                    fp, pitched_ok = pts, True
            except Exception:
                pass
            if fp is None:
                fp, meth, cok = resolve_footprint(fa_global, poly, pitched=False, max_pts=14)
                pitched_ok = False
                if fp is None:
                    resolved[bid] = (None, "fail", False, False, None, None)
                    continue
                if len(fp) == 4 and env_poly_clear(fa_global, fp, 0.14, 0.50):
                    pitched_ok = True
            else:
                meth, cok = "pitched", collision_grid_clear(fa_global, fp)
            # Cycle 4: pitch eligible flat-roof non-commercial buildings (4-vert eave test or shrunk-OBB).
            rs_low = (b.get("roof_shape") or "").lower()
            bt_low = (b.get("building_type") or "").lower()
            h_low = max(3.6, float(b.get("height_m") or 10.0))
            a_low = float(b.get("area_m2") or 0.0)
            comm_low = bt_low in ("commercial", "retail", "supermarket", "school", "kindergarten", "industrial", "office")
            would_flat = (bt_low == "garages") or comm_low or ("flat" in rs_low) or (h_low >= 16.0 and a_low > 150.0) or (len(fp) != 4 or not pitched_ok)
            if would_flat and not (bt_low in ("garages", "garage") or comm_low or "flat" in rs_low or h_low < 5.2 or a_low > 680.0):
                new_fp, fix_meth = try_pitched_footprint(fa_global, poly, fp if len(fp) == 4 else None)
                if new_fp is not None:
                    orig_fp = fp
                    fp = new_fp
                    cok = collision_grid_clear(fa_global, fp, 0.14)
                    pitched_ok = True
                    meth = fix_meth
                    if "hip" in rs_low or bt_low in ("apartments", "residential"):
                        roof_fix = "hip" if ("hip" in rs_low or bt_low in ("apartments", "residential")) else "gable"
                    else:
                        roof_fix = "gable"
                    wall_fix = ["plaster_cream_de", "plaster_warm_de", "WallCreamDE", "WallSandDE",
                                "WallRoseDE", "PlasterOchreDE", "WallTerracottaDE", "plaster_grey_de"][(int(float(b.get("cx") or 0) + float(b.get("cz") or 0)) & 0xFFFF) % 8]
                    if "garage" in bt_low:
                        roof_fix, wall_fix = None, None
                        fp = orig_fp
            resolved[bid] = (fp, meth, cok, pitched_ok, roof_fix, wall_fix)
        print(f"Resolved {len(resolved)} generic footprints in {time.time() - t0:.1f}s; fails={sum(1 for v in resolved.values() if v[0] is None)} pitched_fixes={sum(1 for v in resolved.values() if len(v)>=5 and v[4])}")

    car_spots_map = {}
    cache_p = os.path.join(SDIR, "build", "car_spots_cache.json")
    if os.path.exists(cache_p):
        try:
            car_spots_map = {k: [tuple(v) for v in lst] for k, lst in json.load(open(cache_p)).items()}
            print("Loaded car spot cache:", {k: len(v) for k, v in car_spots_map.items()})
        except Exception as e:
            print("car cache warn:", e)
            car_spots_map = {}
    if not car_spots_map and fa_global is not None and gfsb is not None:
        tc0 = time.time()
        for key, _sid, _nm, rect in SUBBLOCKS:
            lst = scan_car_spots(gfsb, fa_global, rect)
            # sort preferring spots with small gspread and keep at most 9 per block, spread out
            lst.sort(key=lambda p: p[3])
            pick = []
            for p in lst:
                if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 7.5 for q in pick):
                    pick.append(p)
                if len(pick) >= 16:
                    break
            car_spots_map[key] = pick
            print(f"  [car scan] {key}: {len(lst)} flat -> {len(pick)} picked")
        print(f"Car spot scan in {time.time() - tc0:.1f}s")
        try:
            json.dump({k: [list(p) for p in v] for k, v in car_spots_map.items()}, open(cache_p, "w"))
        except Exception as e:
            print("car cache write warn:", e)
    # remap cached spots from Cycle 2 block keys to Cycle 3 10-block rects by coordinates
    remapped = {k: [] for k, _sid, _nm, _r in SUBBLOCKS}
    for key, lst in car_spots_map.items():
        for sp in lst:
            sx, sz = float(sp[0]), float(sp[1])
            for nk, _nsid, _nnm, nr in SUBBLOCKS:
                if nr[0] <= sx < nr[1] and nr[2] < sz <= nr[3]:
                    remapped[nk].append(sp)
                    break
    for nk in remapped:
        seenp = []
        for sp in sorted(remapped[nk], key=lambda q: q[3]):
            if all(math.hypot(sp[0] - q[0], sp[1] - q[1]) > 6.8 for q in seenp):
                seenp.append(sp)
            if len(seenp) >= 18:
                break
        remapped[nk] = seenp
    CAR_SPOTS_BY_KEY.update(remapped)

    # Sidewalk plan (sector-wide candidates)
    t1 = time.time()
    plan = []
    swp_cache = os.path.join(SDIR, "build", "sw_plan_cache.json")
    if os.path.exists(swp_cache):
        try:
            plan = json.load(open(swp_cache))
            print(f"Loaded sidewalk plan cache: {len(plan)} runs")
        except Exception as e:
            print("sw plan cache warn:", e)
            plan = []
    if not plan and fa_global is not None and gfsb is not None:
        try:
            plan = build_sidewalk_plan(gt["osm"]["streets"], fa_global, gfsb)
            try:
                json.dump(plan, open(swp_cache, "w"))
            except Exception:
                pass
        except Exception as e:
            print("sidewalk plan warn:", e)
    print(f"Sidewalk plan in {time.time() - t1:.1f}s")

    # remove stale Cycle 1/2 GLBs that are no longer used
    for old in ("ks031_west_kohlenstrasse", "ks031_mid_autohaus_lidl", "ks031_center_east", "ks031_center_highrise_se",
                "ks031_kirche_sw", "ks031_west_landkreis", "ks031_west_nw", "ks031_sw_lidl",
                "ks031_west_autohaus", "ks031_mid_south", "ks031_mid_north_w", "ks031_mid_north_e",
                "ks031_center_se", "ks031_center_mid", "ks031_center_n"):
        p = os.path.join(OUT_DIR, old + ".glb")
        if os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass

    only_keys = [k.strip() for k in (os.environ.get("KS031_ONLY") or "").split(",") if k.strip()]
    registered_specs = []
    all_ok = True
    for bi, sb in enumerate(SUBBLOCKS):
        if only_keys and sb[0] not in only_keys:
            continue
        spec, ok = build_block(gt, gfsb, fa_global, plan, resolved, sb, bi, tiles)
        registered_specs.append(spec)
        all_ok = all_ok and bool(ok)

    if os.environ.get("KS031_SKIP_REG") == "1":
        print(f"TOTAL build time {time.time() - t0:.1f}s all_ok={all_ok} (registration skipped for test run)")
        return
    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=gt["sector"].get("existing_landmark_ids", []))
    if isinstance(res, dict):
        print("Registered KS-031:", {k: res[k] for k in ("count", "glbs", "trees", "mask_overlaps") if k in res})
    print(f"TOTAL build time {time.time() - t0:.1f}s all_ok={all_ok}")


if __name__ == "__main__":
    main()
