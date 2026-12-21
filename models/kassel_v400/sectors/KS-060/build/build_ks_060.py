#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""KS-060 -- Fasanenhof / Erloeserkirche (Tier 2, Fasanenhof) Cycle 2 Builder.

Splits KS-060 ([7500, 8350] x [-9350, -8600]) into 8 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  1. ks060_nw_w_erloeserkirche   -- x [7500,7745], z [-9000,-8600]: Erloeserkirche hero, west garden city
  2. ks060_nw_e_muehlhausen      -- x [7745,7900], z [-9000,-8600]: Muehlhaeuser Platz, Simmershaeuser Str, Eisenschmiede corridor
  3. ks060_sw_w_gartenstadt      -- x [7500,7745], z [-9350,-9000]: SW garden city west
  4. ks060_sw_e_fasanenhof_center-- x [7745,7900], z [-9350,-9000]: Fasanenhof Center / Baeckerei Amthor, Koboldstr corridor
  5. ks060_ne_w_gartenstadt      -- x [7900,8125], z [-9100,-8600]: NE Zeilenbau garden-city west
  6. ks060_ne_e_klinikum         -- x [8125,8350], z [-9100,-8600]: Klinikum complex, tall NE slabs, Bossental edge
  7. ks060_se_w_hummelweg        -- x [7900,8125], z [-9350,-9100]: Hummelweg residential rows
  8. ks060_se_e_versoehnungskirche-- x [8125,8350], z [-9350,-9100]: Versoehnungskirche hero + Glockentraeger, Bossental

ASCII / English only. Lightweight landmark kit.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import hashlib

# Blender-native numpy & PIL must be imported before tool paths are prepended
try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    from PIL import ImageDraw as _PIL_ImageDraw  # noqa: F401
    from PIL import ImageFont as _PIL_ImageFont  # noqa: F401
except Exception as _e:
    print("Preload warn:", _e)

from PIL import Image as PILImage
from PIL import ImageDraw as PILImageDraw
from PIL import ImageFont as PILImageFont

for _p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import kassel_sector_helpers as ksh
from mapkit import MapScene, furniture_de
from mapkit.core import _save_baseline_jpeg as _mk_save_baseline_jpeg
from mapkit.architecture import _emit_face_box as _mk_emit_face_box, _emit_face_quad as _mk_emit_face_quad
from mapkit.props import STVO_ATLAS_UV
from mapkit.streets import add_tree_pit_baumscheibe as _add_tree_pit
import kassel_builder_kit as kbk

# ---------------------------------------------------------------------------
# Cycle 4: Local optimized texture cache (frees ~0.12-0.48 MiB per GLB),
# crisp TrueType sign font, and baseline-only custom sign/awning/retail textures.
# ---------------------------------------------------------------------------
SECTOR_ID = "KS-060"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-060"
OUT_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/docs/game_assets/landmarks"
SUPERSEDES = ["kassel_fasanenhof_erloeserkirche"]
os.makedirs(OUT_DIR, exist_ok=True)

TEX_OPT_DIR = os.path.join(SDIR, "build", "tex_cache_opt")
_BASE_TEX_CACHE = "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/_tex_cache"
_CUSTOM_TEX_DIR = os.path.join(SDIR, "build", "tex_custom")
_TEX_OPT_READY = False
_CRISP_FONT_PATH = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"


def _crisp_font(size):
    for _fp in (_CRISP_FONT_PATH, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(_fp):
            try:
                return PILImageFont.truetype(_fp, int(size))
            except Exception:
                pass
    return PILImageFont.load_default()


def _save_png_opt(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


def _save_baseline_jpg_opt(im, path, quality=80, subsampling=2):
    """Save compact baseline SOF0 JPEG directly (no SOF2)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.convert("RGB").save(path, format="JPEG", quality=int(quality), optimize=True,
                           progressive=False, subsampling=int(subsampling))
    return path


# Exact texture stems consumed by the KS-060 palette (taken from the 8 block builds).
# Only these are materialised into the KS-060-local cache, keeping the global cache untouched.
_OPT_NEEDED_STEMS = {
    "mk_clay_roof_tiles_02_diff_512_t86_70_62",
    "mk_clay_roof_tiles_02_nor_512",
    "mk_clay_roof_tiles_02_rough_512",
    "mk_roof_slates_02_diff_512_t82_84_88",
    "mk_roof_slates_02_nor_512",
    "mk_concrete_wall_006_diff_512_t92_92_93",
    "mk_concrete_wall_006_nor_512",
    "mk_concrete_wall_006_rough_512",
    "mk_concrete_layers_02_diff_256_t57_59_61",
    "mk_concrete_layers_02_nor_256",
    "mk_concrete_layers_02_rough_256",
    "mk_granite_tile_02_diff_512",
    "mk_granite_tile_02_nor_512",
    "mk_granite_tile_02_rough_512",
    "mk_precast_stone_paving_diff_512_t94_90_84",
    "mk_precast_stone_paving_nor_512",
    "mk_rectangular_paving_diff_512",
    "mk_rectangular_paving_nor_512",
    "mk_rectangular_paving_rough_512",
    "mk_cobblestone_03_diff_512",
    "mk_cobblestone_03_nor_512",
    "mk_cobblestone_03_rough_512",
    "mk_painted_plaster_wall_diff_512_t112_98_86",
    "mk_painted_plaster_wall_diff_512_t122_114_99",
    "mk_painted_plaster_wall_diff_512_t84_86_88",
    "mk_painted_plaster_wall_nor_512",
    "mk_painted_plaster_wall_rough_512",
    "mk_bordstein_granit_de_diff",
    "mk_bordstein_granit_de_nor",
    "mk_bordstein_granit_de_rough",
    "mk_galv_steel_de",
    "mk_red_steel_de",
    "mk_sign_back_de",
    "mk_tha7_windows_dark_de",
    "mk_spandrel_panel_de",
    "mk_garage_door_steel_de",
    "mk_white_stripe_de",
    "mk_cycle_crossing_red_de",
    "mk_asphalt_cross_de",
    "mk_corrugated_iron_diff_512",
    "mk_corrugated_iron_nor_512",
    "mk_corrugated_iron_rough_512",
    "mk_stvo_signs_atlas",
    "mk_botanical_privet_leaf_mask",
    "furnde_v2_planter_shrub_card",
    "furnde_v2_glass_manifest",
}


def _needed_opt_file(fn):
    stem, _ext = os.path.splitext(fn)
    if stem in _OPT_NEEDED_STEMS:
        return True
    if fn.startswith("furnde_"):
        return True
    return False


def _opt_mask_png(src_p, dst_p, side=192, n_colors=32):
    """Compact binary-alpha botanical card: RGBA 192px, thresholded alpha, 32-colour RGB."""
    im = PILImage.open(src_p).convert("RGBA")
    im = im.resize((side, side), PILImage.Resampling.LANCZOS)
    r, g, b, a = im.split()
    a = a.point([255 if i > 110 else 0 for i in range(256)])
    rgb = PILImage.merge("RGB", (r, g, b))
    try:
        rgb_q = rgb.quantize(colors=int(n_colors), method=PILImage.Quantize.FASTOCTREE,
                             dither=PILImage.Dither.NONE).convert("RGB")
    except Exception:
        rgb_q = rgb
    out = PILImage.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(rgb_q, (0, 0), a)
    out.save(dst_p, format="PNG", optimize=True, compress_level=9)
    return dst_p


def _prepare_opt_tex_cache():
    """KS-060-local 224px diffuse / 128px normal-rough / compact 192px alpha / 512x256 StVO cache.
    Global _tex_cache is never modified. Runs once per build (marker-versioned)."""
    global _TEX_OPT_READY
    import shutil
    import mapkit.core as _mk_core
    import mapkit.furniture_de as _mk_furn
    if not _TEX_OPT_READY:
        os.makedirs(TEX_OPT_DIR, exist_ok=True)
        ver_p = os.path.join(TEX_OPT_DIR, ".optver")
        want_ver = "v5-opt192-n112-a160"
        have_ver = ""
        try:
            have_ver = open(ver_p, "r", encoding="utf-8").read().strip()
        except Exception:
            have_ver = ""
        if have_ver != want_ver:
            for _f in os.listdir(TEX_OPT_DIR):
                try:
                    _p = os.path.join(TEX_OPT_DIR, _f)
                    if os.path.isfile(_p):
                        os.remove(_p)
                except Exception:
                    pass
        _alpha_mask_names = ("mk_botanical_privet_leaf_mask.png", "furnde_v2_planter_shrub_card.png")
        _alpha_keep = {"mk_stvo_signs_atlas.png": ((512, 256), "nearest"),
                       "furnde_v2_glass_manifest.png": (None, "copy")}
        n_copied = 0
        n_opt = 0
        for fn in sorted(os.listdir(_BASE_TEX_CACHE)) if os.path.isdir(_BASE_TEX_CACHE) else []:
            if not _needed_opt_file(fn):
                continue
            src_p = os.path.join(_BASE_TEX_CACHE, fn)
            dst_p = os.path.join(TEX_OPT_DIR, fn)
            if have_ver == want_ver and os.path.exists(dst_p):
                continue
            low = fn.lower()
            try:
                if fn in _alpha_mask_names:
                    _opt_mask_png(src_p, dst_p, side=160, n_colors=32)
                    n_opt += 1
                elif fn in _alpha_keep:
                    spec, how = _alpha_keep[fn]
                    if how == "copy":
                        shutil.copyfile(src_p, dst_p)
                        n_copied += 1
                    else:
                        im = PILImage.open(src_p).convert("RGBA")
                        if im.size != spec:
                            im = im.resize(spec, PILImage.Resampling.NEAREST)
                        im.save(dst_p, format="PNG", optimize=True)
                        n_opt += 1
                elif low.endswith((".jpg", ".jpeg")):
                    sz_src = os.path.getsize(src_p)
                    stem = os.path.splitext(fn)[0]
                    is_nr = ("_nor_" in stem or "_rough_" in stem)
                    max_side = 112 if is_nr else 192
                    im = PILImage.open(src_p)
                    if max(im.size) > max_side or (not is_nr and sz_src > 12000):
                        sc = float(max_side) / float(max(im.size))
                        if sc < 1.0:
                            im = im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))),
                                           PILImage.Resampling.LANCZOS)
                        _save_baseline_jpg_opt(im, dst_p, quality=78 if is_nr else 80, subsampling=2)
                        n_opt += 1
                    else:
                        shutil.copyfile(src_p, dst_p)
                        n_copied += 1
                else:
                    # opaque PNG (furniture signs): copy tiny files, shrink larger ones
                    if os.path.getsize(src_p) <= 12000:
                        shutil.copyfile(src_p, dst_p)
                        n_copied += 1
                    else:
                        im = PILImage.open(src_p).convert("RGB")
                        if max(im.size) > 224:
                            sc = 224.0 / float(max(im.size))
                            im = im.resize((max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))),
                                           PILImage.Resampling.LANCZOS)
                        im.save(dst_p, format="PNG", optimize=True, compress_level=9)
                        n_opt += 1
            except Exception as _exc:
                print("[warn] opt tex:", fn, _exc)
        try:
            with open(ver_p, "w", encoding="utf-8") as _vf:
                _vf.write(want_ver)
        except Exception:
            pass
        print(f"[tex_opt] prepared {TEX_OPT_DIR}: optimized={n_opt} copied={n_copied}")
        _TEX_OPT_READY = True
    if getattr(_mk_core, "TEX_CACHE_DIR", None) != TEX_OPT_DIR:
        _mk_core.TEX_CACHE_DIR = TEX_OPT_DIR
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != TEX_OPT_DIR:
        _mk_furn.TEX_CACHE_DIR = TEX_OPT_DIR
    # furniture_de caches TEX_CACHE_DIR by value at import; force texture defs to rebuild from opt dir
    try:
        if hasattr(_mk_furn, "_TEX_MAT_DEFS"):
            _mk_furn._TEX_MAT_DEFS.clear()
    except Exception:
        pass
    return TEX_OPT_DIR


def _make_crisp_sign_mat(scene, text, bg_rgb, fg_rgb=(248, 246, 238), border_rgb=None):
    """Crisp baseline JPEG fascia sign texture using DejaVuSans-Bold (supports German umlauts).
    Key intentionally begins with ShopSign_ so MaterialBank._build_proc_mat resolves it."""
    key = "ShopSign_ks060_" + hashlib.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        # 448x52 aspect matches 0.86 m tall fascia on 10-32 m shop faces; ~7 KB baseline JPEG
        W, H = 448, 52
        im = PILImage.new("RGB", (W, H), tuple(bg_rgb))
        dr = PILImageDraw.Draw(im)
        brd = tuple(border_rgb) if border_rgb else tuple(min(255, int(c * 1.35 + 22)) for c in bg_rgb)
        dr.rectangle([1, 1, W - 2, H - 2], outline=brd, width=2)
        size = 38
        while size > 14:
            fnt = _crisp_font(size)
            bb = dr.textbbox((0, 0), text, font=fnt)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            if tw <= W - 26 and th <= H - 10:
                break
            size -= 2
        fnt = _crisp_font(size)
        bb = dr.textbbox((0, 0), text, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        dr.text(((W - tw) // 2 + 1, (H - th) // 2 - bb[1] + 1), text, font=fnt, fill=(10, 12, 16))
        dr.text(((W - tw) // 2, (H - th) // 2 - bb[1]), text, font=fnt, fill=tuple(fg_rgb))
        _save_baseline_jpg_opt(im, path, quality=82, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _make_chalk_menu_mat(scene, title="CAFE AMTHOR", sub="KAFFEE  -  KUCHEN  -  EIS"):
    """Cycle 5: crisp slate-black chalkboard menu easel texture with cream hand-lettered style text."""
    key = "ShopSign_ks060Menu" + hashlib.md5(f"{title}|{sub}|v2".encode("utf-8")).hexdigest()[:6]
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 160, 224
        im = PILImage.new("RGB", (W, H), (24, 30, 28))
        dr = PILImageDraw.Draw(im)
        # chalk-dust board shading + timber frame
        for yy in range(8, H - 8, 3):
            dr.line([(8, yy), (W - 8, yy)], fill=(28 + (yy % 7), 34 + (yy % 5), 32), width=1)
        dr.rectangle([0, 0, W - 1, H - 1], outline=(120, 86, 52), width=7)
        dr.rectangle([7, 7, W - 8, H - 8], outline=(168, 130, 86), width=1)
        # header + rule (auto-fit font size inside board margins)
        size1 = 24
        while size1 > 10:
            f1 = _crisp_font(size1)
            bb = dr.textbbox((0, 0), title, font=f1)
            if bb[2] - bb[0] <= W - 30:
                break
            size1 -= 1
        f1 = _crisp_font(size1)
        bb = dr.textbbox((0, 0), title, font=f1)
        tw = bb[2] - bb[0]
        dr.text(((W - tw) // 2, 20), title, font=f1, fill=(246, 239, 220))
        dr.line([(18, 52), (W - 18, 52)], fill=(198, 190, 168), width=2)
        # sketch lines of chalk menu entries
        rng = random.Random(6061)
        yy = 62
        for k in range(6):
            lw = rng.randint(54, 88)
            dr.line([(20, yy), (20 + lw, yy)], fill=(222, 216, 198), width=3)
            dr.line([(W - 44, yy), (W - 20, yy)], fill=(228, 190, 96), width=3)
            yy += 17
        dr.line([(18, yy), (W - 18, yy)], fill=(198, 190, 168), width=2)
        size2 = 11
        while size2 > 7:
            f2 = _crisp_font(size2)
            bb2 = dr.textbbox((0, 0), sub, font=f2)
            if bb2[2] - bb2[0] <= W - 28:
                break
            size2 -= 1
        f2 = _crisp_font(size2)
        bb2 = dr.textbbox((0, 0), sub, font=f2)
        dr.text(((W - (bb2[2] - bb2[0])) // 2, H - 34), sub, font=f2, fill=(238, 208, 128))
        _save_baseline_jpg_opt(im, path, quality=86, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _make_stained_glass_mat(scene):
    """Cycle 7: crisp leaded-pane stained-glass atlas (96x192 baseline JPEG ~3 KB): diamond/rect
    panes in blue, amber, ruby, green and pale glass separated by dark lead caming lines."""
    key = "ShopSign_ks060StainedGlass"
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 96, 192
        im = PILImage.new("RGB", (W, H), (26, 24, 22))
        dr = PILImageDraw.Draw(im)
        rng = random.Random(6067)
        cols = [(44, 84, 168), (168, 58, 66), (208, 158, 52), (46, 122, 74), (120, 168, 214), (232, 206, 120)]
        bw, bh = 24, 32
        for r_ in range(H // bh):
            for c_ in range(W // bw + 1):
                x0 = c_ * bw - (bw // 2 if r_ % 2 else 0)
                y0 = r_ * bh
                col = rng.choice(cols)
                dr.rectangle([x0 + 2, y0 + 2, x0 + bw - 3, y0 + bh - 3], fill=col)
                dr.line([(x0 + 2, y0 + 2), (x0 + bw - 3, y0 + 2)], fill=tuple(min(255, q + 34) for q in col), width=1)
                dr.rectangle([x0, y0, x0 + bw - 1, y0 + bh - 1], outline=(28, 26, 24), width=2)
        # lead diagonal cross-caming
        for k in range(-H, W + H, 32):
            dr.line([(k, 0), (k + H // 2, H)], fill=(30, 28, 26), width=2)
            dr.line([(k, 0), (k - H // 2, H)], fill=(30, 28, 26), width=2)
        dr.rectangle([0, 0, W - 1, H - 1], outline=(24, 22, 20), width=3)
        _save_baseline_jpg_opt(im, path, quality=86, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _make_symbol_plaque_mat(scene):
    """Cycle 16: Versoehnungskirche Quarzit-Symbolstein bronze relief plaque (200x180 baseline JPEG
    ~4 KB): patinated bronze field with raised gold-cream Cross, Heart and Anchor emblem
    (1 Cor 13:13 Glaube, Liebe, Hoffnung) and arched header 'KREUZ - HERZ - ANKER'."""
    key = "ShopSign_ks060SymbolStone"
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 200, 180
        bg = (38, 54, 42)
        fg = (234, 214, 156)
        sh = (24, 34, 26)
        im = PILImage.new("RGB", (W, H), bg)
        dr = PILImageDraw.Draw(im)
        dr.rectangle([3, 3, W - 4, H - 4], outline=fg, width=3)
        dr.rectangle([8, 8, W - 9, H - 9], outline=(86, 104, 80), width=1)
        # header text
        f = _crisp_font(17)
        txt = "KREUZ - HERZ - ANKER"
        bb = dr.textbbox((0, 0), txt, font=f)
        tw = bb[2] - bb[0]
        dr.text(((W - tw) // 2, 13), txt, font=f, fill=fg)
        dr.line([(16, 38), (W - 16, 38)], fill=fg, width=2)
        # --- Cross (left) ---
        cx0 = 46
        dr.rectangle([cx0 - 4, 50, cx0 + 5, 140], fill=fg)
        dr.rectangle([cx0 - 17, 70, cx0 + 18, 80], fill=fg)
        dr.rectangle([cx0 - 2, 53, cx0 + 1, 137], fill=bg)
        # --- Heart (centre) ---
        hx, hy = 100, 88
        dr.ellipse([hx - 21, hy - 16, hx + 1, hy + 6], fill=fg)
        dr.ellipse([hx - 1, hy - 16, hx + 21, hy + 6], fill=fg)
        dr.polygon([(hx - 19, hy + 1), (hx + 19, hy + 1), (hx, hy + 28)], fill=fg)
        dr.ellipse([hx - 12, hy - 9, hx - 3, hy + 1], fill=bg)
        dr.line([(hx, hy - 4), (hx, hy + 22)], fill=bg, width=3)
        dr.line([(hx - 10, hy + 2), (hx + 10, hy + 2)], fill=bg, width=3)
        # --- Anchor (right) ---
        ax = 156
        dr.rectangle([ax - 4, 50, ax + 5, 132], fill=fg)
        dr.ellipse([ax - 7, 44, ax + 8, 58], outline=fg, width=3)
        dr.rectangle([ax - 16, 62, ax + 17, 71], fill=fg)
        dr.arc([ax - 26, 92, ax + 27, 142], start=10, end=170, fill=fg, width=6)
        dr.polygon([(ax - 27, 116), (ax - 12, 112), (ax - 20, 130)], fill=fg)
        dr.polygon([(ax + 27, 116), (ax + 12, 112), (ax + 20, 130)], fill=fg)
        # footer text
        f2 = _crisp_font(13)
        txt2 = "GLAUBE  LIEBE  HOFFNUNG"
        bb2 = dr.textbbox((0, 0), txt2, font=f2)
        dr.text(((W - (bb2[2] - bb2[0])) // 2, 151), txt2, font=f2, fill=fg)
        # subtle patina speckles
        rng = random.Random(6069)
        for _ in range(90):
            px_ = rng.randint(10, W - 11); py_ = rng.randint(10, H - 11)
            try:
                if abs(im.getpixel((px_, py_))[0] - bg[0]) < 12:
                    im.putpixel((px_, py_), sh if rng.random() < 0.5 else (48, 66, 50))
            except Exception:
                pass
        _save_baseline_jpg_opt(im, path, quality=86, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _add_paver_rect(scene, x0, x1, z0, z1, nx, nz, skip_fn=None, lift=0.042, alt_dark=False):
    """Cycle 16: terrain-conforming grey concrete-block paver rectangle (shared nodes + fan cells)
    for church forecourts / Kirchplaetze. Skips cells overlapping GM_ASPHALT and optional skip_fn(cx,cz)."""
    try:
        pg = _make_klin_paver_mat(scene, dark=False)
        pd = _make_klin_paver_mat(scene, dark=True)
    except Exception:
        pg, pd = "ConcreteLightDE", "ConcreteMidDE"
    dx, dz = (x1 - x0) / float(nx), (z1 - z0) / float(nz)
    nodes = {}
    inv = 1.0 / 2.4

    def nid(i, j):
        k = (i, j)
        if k in nodes:
            return nodes[k]
        wx_ = x0 + i * dx
        wz_ = z0 + j * dz
        gy_ = _ground_max(scene.fsb, wx_, wz_, 0.5 * min(dx, dz)) + lift
        nodes[k] = scene.mesh.add_vert(*scene.to_local(wx_, gy_, wz_))
        return nodes[k]

    added = 0
    for i in range(nx):
        for j in range(nz):
            xa, za = x0 + i * dx, z0 + j * dz
            xb, zb = xa + dx, za + dz
            cx, cz = 0.5 * (xa + xb), 0.5 * (za + zb)
            if scene.fsb.has_asphalt_pad(cx, cz, pad=0.18):
                continue
            if any(scene.fsb.has_asphalt_pad(px_, pz_, pad=0.12) for px_, pz_ in
                   ((xa, za), (xb, za), (xb, zb), (xa, zb))):
                continue
            if skip_fn is not None and skip_fn(cx, cz):
                continue
            i00, i10, i11, i01 = nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)
            l00, l10, l01 = scene.mesh.verts[i00], scene.mesh.verts[i10], scene.mesh.verts[i01]
            e1 = (l10[0] - l00[0], l10[1] - l00[1])
            e2 = (l01[0] - l00[0], l01[1] - l00[1])
            uvs = [(xa * inv, za * inv), (xb * inv, za * inv), (xb * inv, zb * inv), (xa * inv, zb * inv)]
            mat = pd if (alt_dark and ((i + j) % 6 == 0)) else pg
            _emit_fan_cell(scene, scene.fsb, [i00, i10, i11, i01], uvs, cx, cz, mat, inv, lift,
                           flip=(e1[0] * e2[1] - e1[1] * e2[0] >= 0.0), r_dil=0.62)
            added += 1
    return added


def _make_klin_paver_mat(scene, dark=False):
    """Cycle 5: crisp GREY concrete-block paver texture (128x64 baseline JPEG ~2 KB), running-bond
    blocks with darker mortar joints; `dark=True` gives charcoal-grey setts for the drop-off loop."""
    key = "ShopSign_ks060PaverDark" if dark else "ShopSign_ks060PaverGrey"
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 128, 64
        base = (104, 106, 108) if dark else (166, 168, 169)
        joint = (66, 68, 70) if dark else (112, 114, 116)
        im = PILImage.new("RGB", (W, H), joint)
        dr = PILImageDraw.Draw(im)
        rng = random.Random(6063 if dark else 6064)
        bw, bh = 32, 16
        for row in range(H // bh):
            off = (bw // 2) if (row % 2) else 0
            for col in range(-1, W // bw + 1):
                x0 = col * bw + off
                v = rng.randint(-9, 9)
                colr = tuple(max(0, min(255, c + v)) for c in base)
                dr.rectangle([x0 + 1, row * bh + 1, x0 + bw - 2, (row + 1) * bh - 2], fill=colr)
                hi = tuple(min(255, c + 14) for c in colr)
                dr.line([(x0 + 2, row * bh + 2), (x0 + bw - 3, row * bh + 2)], fill=hi, width=1)
        _save_baseline_jpg_opt(im, path, quality=84, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _make_klin_ribbon_mat(scene):
    """Cycle 5: crisp horizontal Klinikum ribbon-glazing strip texture (512x32 baseline JPEG ~4 KB):
    32 panes with alternating sky reflection / warm lit interior / cool lit panes, subtle highlight
    bands and pale mullions. Mapped per ribbon span (4 verts instead of per-pane geometry)."""
    key = "ShopSign_ks060KlinRibbon"
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 512, 32
        im = PILImage.new("RGB", (W, H), (150, 186, 208))
        dr = PILImageDraw.Draw(im)
        rng = random.Random(6062)
        sky = [(146, 182, 206), (128, 164, 190), (164, 196, 214), (108, 146, 172), (156, 188, 210)]
        lit = [(243, 232, 186), (238, 225, 172), (246, 236, 196)]
        cool = [(214, 234, 243), (200, 226, 238)]
        for p in range(32):
            x0 = p * 16
            rr = rng.random()
            if rr < 0.24:
                col = rng.choice(lit)
            elif rr < 0.42:
                col = rng.choice(cool)
            else:
                col = rng.choice(sky)
            dr.rectangle([x0, 0, x0 + 15, H - 1], fill=col)
            dr.rectangle([x0 + 1, 2, x0 + 14, 8], fill=tuple(min(255, c + 15) for c in col))
            dr.rectangle([x0 + 1, H - 9, x0 + 14, H - 3], fill=tuple(max(0, c - 18) for c in col))
            dr.rectangle([x0, 0, x0 + 1, H - 1], fill=(228, 231, 229))
        dr.rectangle([0, 0, W - 1, 1], fill=(228, 231, 229))
        dr.rectangle([0, H - 2, W - 1, H - 1], fill=(228, 231, 229))
        _save_baseline_jpg_opt(im, path, quality=85, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _make_striped_awning_mat(scene, rgb_a, rgb_b, key_suffix=""):
    """Compact striped canvas awning texture (192x32 baseline JPEG ~1 KB); ShopSign_ prefix key."""
    key = "ShopSign_ks060Awn_" + hashlib.md5(f"{rgb_a}|{rgb_b}".encode("utf-8")).hexdigest()[:8]
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 192, 32
        im = PILImage.new("RGB", (W, H), tuple(rgb_a))
        dr = PILImageDraw.Draw(im)
        n_st = 16
        sw = W / float(n_st)
        for k in range(n_st):
            if k % 2 == 1:
                dr.rectangle([int(round(k * sw)), 0, int(round((k + 1) * sw)), H], fill=tuple(rgb_b))
        for k in range(n_st + 1):
            x = int(round(k * sw))
            dr.line([(x, 0), (x, H)], fill=(max(0, rgb_a[0] - 25), max(0, rgb_a[1] - 25), max(0, rgb_a[2] - 25)), width=1)
        dr.rectangle([0, H - 4, W, H - 1], fill=tuple(max(0, c - 30) for c in rgb_a))
        _save_baseline_jpg_opt(im, path, quality=80, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


def _make_retail_display_mat(scene):
    """Crisp shop-window display goods texture (produce crates / bakery shelves / books)."""
    key = "ShopSign_ks060RetailShelf"
    os.makedirs(_CUSTOM_TEX_DIR, exist_ok=True)
    path = os.path.join(_CUSTOM_TEX_DIR, key + ".jpg")
    if not os.path.exists(path):
        W, H = 192, 96
        im = PILImage.new("RGB", (W, H), (40, 32, 24))
        dr = PILImageDraw.Draw(im, "RGBA")
        rng = random.Random(6060)
        for row in range(3):
            y0 = 3 + row * 31
            dr.rectangle([0, y0 + 22, W, y0 + 27], fill=(118, 88, 52))
            x = 3
            while x < W - 5:
                w_ = rng.randint(9, 18)
                if row == 0:
                    col = rng.choice([(196, 44, 32), (224, 164, 34), (76, 142, 48), (198, 96, 38), (154, 62, 92)])
                elif row == 1:
                    col = rng.choice([(204, 162, 102), (168, 116, 62), (232, 204, 156), (146, 88, 46)])
                else:
                    col = rng.choice([(44, 92, 146), (182, 42, 42), (44, 128, 90), (232, 198, 58), (120, 72, 144)])
                dr.rounded_rectangle([x, y0 + 3 + rng.randint(0, 3), x + w_, y0 + 22], radius=2,
                                     fill=col, outline=(20, 16, 12))
                dr.rectangle([x + 2, y0 + 5, x + w_ - 2, y0 + 9], fill=(min(255, col[0] + 45), min(255, col[1] + 45), min(255, col[2] + 45)))
                x += w_ + 2
        _save_baseline_jpg_opt(im, path, quality=80, subsampling=2)
    scene.mat_bank._proc_files[key] = path
    return key


_prepare_opt_tex_cache()

BBOX = [7500.0, 8350.0, -9350.0, -8600.0]
SECT_BOUNDS = (7504.0, 8346.0, -9346.0, -8604.0)
VBUDGET = 43600  # vertex budget per sub-block GLB (geometry + reserved flushed facade verts)
VBUDGET_BY_KEY = {"sw_e": 49200, "ne_e": 52500, "nw_e": 45200, "se_e": 40500, "nw_w": 47500}  # Cycle 16: restore full 4-sided windows on sw_e, nw_w & ne_e

FRAME_MATS = ["WhiteFrameDE", "DarkMetalFrameDE", "WhiteFrameDE"]
WIN_COST = {"simple": 4, "casement": 12, "framed": 20}

# Cycle 16: plaster colour overrides matching real street photos (commons_02/04/06/07 - light cream/ochre/white rows)
WALL_OVERRIDE = {
    # Fasanenhof Center / Koboldstrasse east row (sv_commons_04, ground truth: cream/white plaster)
    "way/145436325": "plaster_cream_de", "way/145436286": "plaster_cream_de",
    "way/145436294": "plaster_warm_de", "way/145436301": "plaster_warm_de",
    "way/145436308": "plaster_cream_de", "way/145436300": "PlasterOchreDE",
    "way/145436244": "plaster_cream_de", "way/272416629": "plaster_warm_de",
    "way/145436232": "plaster_cream_de", "way/145436252": "plaster_warm_de",
    # Eisenschmiede east row (sv_commons_01/02/03/06): light cream / warm ochre historic plaster rows
    "way/272383448": "plaster_cream_de", "way/272383450": "plaster_warm_de",
    "way/145029914": "plaster_cream_de", "way/145029909": "plaster_warm_de",
    "way/145029907": "plaster_cream_de", "way/145029930": "PlasterOchreDE",
    "way/272383452": "plaster_cream_de", "way/145029933": "plaster_warm_de",
    "way/274596974": "plaster_cream_de", "way/272378380": "plaster_warm_de",
    "way/272378376": "plaster_cream_de", "way/272378346": "plaster_cream_de",
    # Fasanenhof Center shop row west (commons_04/07)
    "way/272416660": "plaster_cream_de", "way/272416661": "plaster_warm_de",
    "way/272416658": "plaster_cream_de", "way/272416656": "plaster_warm_de",
    "way/272416654": "plaster_cream_de", "way/272383457": "plaster_cream_de",
    # Ihringshaeuser Str west row at Eisenschmiede tram stop (sv_commons_01/02/06)
    "way/272383432": "plaster_cream_de", "way/272383435": "plaster_warm_de",
    "way/272383434": "plaster_cream_de", "way/272383433": "plaster_warm_de",
    "way/272383441": "plaster_cream_de", "way/272383440": "plaster_warm_de",
    "way/272383438": "plaster_cream_de", "way/272383437": "PlasterRoseDE",
    "way/272383431": "plaster_cream_de", "way/272383443": "plaster_warm_de",
}

# Cycle 4: Klinikum way/88119253 31-pt polygon decomposed into 16 articulated flat-roof wings
# + 1 glazed atrium entrance bay (u along NE = (0.7071,-0.7071), v along SE = (0.7071,0.7071), origin (8182,-8715)).
KLIN_PARTS = [
    ([4.0, 34.0, 13.0, 84.0], 11.2),    # kept legacy fallback dimensions (not used when KLIN_WINGS active)
]

KLIN_WINGS = [
    # (u0, u1, v0, v1, height_m, wall_mat, roof_style, seed)
    (-22.0, -2.0, 25.0, 34.0, 8.6, "concrete_conc", "intake", 41),
    (-2.0, 16.0, 29.0, 36.0, 9.2, "plaster_grey_de", "louver", 42),
    (2.0, 16.0, 36.0, 45.0, 9.8, "ConcreteMidDE", "intake_twin", 43),
    (16.0, 38.5, 39.5, 45.2, 9.8, "ConcreteLightDE", "louver", 44),
    (16.0, 27.0, 36.0, 39.5, 8.4, "plaster_warm_de", "mech_box", 45),
    (27.0, 38.8, 45.2, 49.8, 8.4, "concrete_conc", "mech_box", 46),
    (1.2, 12.5, 45.0, 78.2, 11.2, "ConcreteMidDE", "intake_twin", 47),
    (-1.0, 34.4, 78.2, 84.2, 10.0, "ConcreteLightDE", "intake", 48),
    (-1.0, 7.2, 84.2, 99.0, 9.2, "plaster_grey_de", "louver", 49),
    (25.0, 34.0, 84.2, 99.2, 12.4, "ConcreteLightDE", "intake_twin", 50),
    (-1.8, 7.2, 99.0, 104.5, 10.6, "ConcreteMidDE", "intake", 51),
    (-3.2, 14.5, 104.5, 110.5, 10.6, "ConcreteLightDE", "intake", 52),
    (-0.2, 21.0, 110.5, 113.2, 10.0, "concrete_conc", "louver", 53),
    (3.8, 20.2, 113.2, 116.5, 9.4, "plaster_warm_de", "mech_box", 54),
    (7.2, 18.2, 116.5, 119.6, 8.6, "ConcreteMidDE", "louver", 55),
    (9.0, 17.0, 119.6, 121.4, 8.0, "ConcreteLightDE", "mech_box", 56),
]
# Glazed atrium bay bridging wing6 spine to campus plaza (u 12.55..17.2, v 55..66)
KLIN_ATRIUM = (12.55, 17.2, 55.0, 66.0, 11.0)
KLIN_OX, KLIN_OZ = 8182.0, -8715.0
KLIN_S = 0.70710678


def _klin_uv_rect_to_world(u0, u1, v0, v1):
    """Convert axis-aligned (u,v) rect on Klinikum NE/SW axes into 4 world XZ corners."""
    ox, oz = 8182.0, -8715.0
    ux, uz = 0.70710678, -0.70710678
    vx, vz = 0.70710678, 0.70710678
    return [
        (ox + u0 * ux + v0 * vx, oz + u0 * uz + v0 * vz),
        (ox + u1 * ux + v0 * vx, oz + u1 * uz + v0 * vz),
        (ox + u1 * ux + v1 * vx, oz + u1 * uz + v1 * vz),
        (ox + u0 * ux + v1 * vx, oz + u0 * uz + v1 * vz),
    ]


# 8 strictly disjoint sub-block rects (shared edges exact)
SUB_BLOCKS = [
    {
        "key": "nw_w",
        "id": "ks060_nw_w_erloeserkirche",
        "name": "KS-060 NW-W Erloeserkirche & Gartenstadt",
        "rect": (7500.0, 7745.0, -9000.0, -8600.0),
        "anchor": (7630.0, -8820.0),
        "prop_budget": 9800,
    },
    {
        "key": "nw_e",
        "id": "ks060_nw_e_muehlhausen",
        "name": "KS-060 NW-E Muehlhaeuser Platz & Eisenschmiede",
        "rect": (7745.0, 7900.0, -9000.0, -8600.0),
        "anchor": (7815.0, -8820.0),
        "prop_budget": 16800,
    },
    {
        "key": "sw_w",
        "id": "ks060_sw_w_gartenstadt",
        "name": "KS-060 SW-W Gartenstadt West",
        "rect": (7500.0, 7745.0, -9350.0, -9000.0),
        "anchor": (7620.0, -9170.0),
        "prop_budget": 7000,
    },
    {
        "key": "sw_e",
        "id": "ks060_sw_e_fasanenhof_center",
        "name": "KS-060 SW-E Fasanenhof Center & Koboldstrasse",
        "rect": (7745.0, 7900.0, -9350.0, -9000.0),
        "anchor": (7820.0, -9180.0),
        "prop_budget": 16800,
    },
    {
        "key": "ne_w",
        "id": "ks060_ne_w_gartenstadt",
        "name": "KS-060 NE-W Gartenstadt Zeilenbau",
        "rect": (7900.0, 8125.0, -9100.0, -8600.0),
        "anchor": (8010.0, -8850.0),
        "prop_budget": 10400,
    },
    {
        "key": "ne_e",
        "id": "ks060_ne_e_klinikum",
        "name": "KS-060 NE-E Klinikum & Bossental",
        "rect": (8125.0, 8350.0, -9100.0, -8600.0),
        "anchor": (8235.0, -8850.0),
        "prop_budget": 9600,
    },
    {
        "key": "se_w",
        "id": "ks060_se_w_hummelweg",
        "name": "KS-060 SE-W Hummelweg Wohnbebauung",
        "rect": (7900.0, 8125.0, -9350.0, -9100.0),
        "anchor": (8010.0, -9225.0),
        "prop_budget": 10000,
    },
    {
        "key": "se_e",
        "id": "ks060_se_e_versoehnungskirche",
        "name": "KS-060 SE-E Versoehnungskirche & Bossental",
        "rect": (8125.0, 8350.0, -9350.0, -9100.0),
        "anchor": (8235.0, -9225.0),
        "prop_budget": 8800,
    },
]


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def register_mats(scene):
    mb = scene.mat_bank
    for name, rgb, rough, metal, spec in [
        ("PlasterOchreDE", (0.80, 0.67, 0.42), 0.82, 0.0, 0.22),
        ("PlasterSageDE", (0.66, 0.70, 0.63), 0.82, 0.0, 0.22),
        ("PlasterRoseDE", (0.76, 0.63, 0.58), 0.82, 0.0, 0.22),
        ("ConcreteLightDE", (0.68, 0.68, 0.66), 0.86, 0.0, 0.22),
        ("ConcreteMidDE", (0.46, 0.47, 0.49), 0.88, 0.0, 0.20),
        ("ConcreteWarmDE", (0.66, 0.61, 0.54), 0.86, 0.0, 0.22),
        ("LouverSlateDE", (0.24, 0.27, 0.30), 0.52, 0.38, 0.34),
        ("AtriumGlassDE", (0.30, 0.44, 0.54), 0.14, 0.28, 0.50),
        ("KlinGlassSkyDE", (0.27, 0.43, 0.56), 0.14, 0.30, 0.52),
        ("KlinGlassLitDE", (0.86, 0.80, 0.58), 0.36, 0.04, 0.28),
        ("KlinGlassCoolDE", (0.72, 0.83, 0.88), 0.22, 0.08, 0.42),
        ("KlinMullionPaleDE", (0.85, 0.87, 0.86), 0.42, 0.55, 0.42),
        ("KlinLoggiaRecessDE", (0.075, 0.09, 0.11), 0.92, 0.0, 0.16),
        ("HelipadDeckDE", (0.16, 0.21, 0.19), 0.86, 0.02, 0.20),
        ("PitGrassDE", (0.27, 0.42, 0.15), 0.90, 0.0, 0.16),
        ("TreeGuardIronDE", (0.085, 0.11, 0.10), 0.50, 0.62, 0.38),
        ("TreeGuardGalvDE", (0.40, 0.47, 0.43), 0.42, 0.78, 0.46),
        ("StainedGlassBlueDE", (0.16, 0.30, 0.58), 0.25, 0.05, 0.50),
        ("StainedGlassRubyDE", (0.56, 0.13, 0.16), 0.25, 0.05, 0.50),
        ("StainedGlassAmberDE", (0.72, 0.52, 0.15), 0.28, 0.05, 0.48),
        ("StainedGlassGreenDE", (0.16, 0.44, 0.26), 0.25, 0.05, 0.50),
        ("BronzePlaqueDE", (0.44, 0.34, 0.16), 0.42, 0.72, 0.44),
        ("HedgeTrimGreenDE", (0.20, 0.36, 0.15), 0.88, 0.0, 0.18),
        ("TreeGuardslimDE", (0.11, 0.14, 0.12), 0.50, 0.60, 0.38),
        ("ParasolCreamDE", (0.88, 0.83, 0.70), 0.80, 0.0, 0.20),
        ("ParasolRedDE", (0.64, 0.15, 0.13), 0.80, 0.0, 0.20),
        ("SandstoneBuffDE", (0.72, 0.64, 0.50), 0.82, 0.0, 0.24),
        ("CorniceStoneDE", (0.82, 0.79, 0.70), 0.78, 0.0, 0.24),
        ("BrickRedSolidDE", (0.54, 0.23, 0.18), 0.86, 0.0, 0.20),
        ("BrickSandSolidDE", (0.66, 0.54, 0.40), 0.86, 0.0, 0.20),
        ("BrickChimneyDE", (0.50, 0.26, 0.20), 0.86, 0.0, 0.20),
        ("RoofWhiteDE", (0.80, 0.82, 0.80), 0.62, 0.02, 0.28),
        ("RoofDarkDE", (0.20, 0.22, 0.24), 0.60, 0.05, 0.30),
        ("ClockFaceDE", (0.92, 0.90, 0.84), 0.55, 0.0, 0.25),
        ("GoldCrossDE", (0.85, 0.68, 0.22), 0.35, 0.85, 0.45),
        ("BronzeBellDE", (0.42, 0.32, 0.16), 0.45, 0.70, 0.40),
        ("GalvSteelDE", (0.58, 0.60, 0.62), 0.40, 0.80, 0.45),
        ("RedSteelDE", (0.52, 0.16, 0.14), 0.52, 0.25, 0.35),
        ("RM_ZebraStripeDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.22),
        ("RM_TramRailSteel", (0.66, 0.68, 0.71), 0.21, 0.92, 0.56),
        ("FS_DRIVABLE_TramCobbleBed", (0.20, 0.21, 0.23), 0.86, 0.0, 0.18),
        ("CatenaryWireDE", (0.13, 0.14, 0.15), 0.50, 0.60, 0.32),
        ("CatenaryMastDE", (0.48, 0.50, 0.52), 0.42, 0.78, 0.42),
        ("PVPanelDE", (0.05, 0.08, 0.16), 0.22, 0.45, 0.40),
        ("PlatformPavingDE", (0.62, 0.61, 0.58), 0.84, 0.0, 0.20),
        ("PlatformTactileDE", (0.78, 0.66, 0.20), 0.78, 0.0, 0.20),
        ("SignBackDE", (0.34, 0.36, 0.38), 0.48, 0.65, 0.36),
        ("CurbGranitDE", (0.56, 0.55, 0.52), 0.84, 0.0, 0.22),
        ("PlatformCurbDE", (0.56, 0.55, 0.52), 0.84, 0.0, 0.22),
        ("SkylightGlassDE", (0.16, 0.22, 0.28), 0.18, 0.25, 0.44),
        ("RoofVentDE", (0.52, 0.54, 0.56), 0.45, 0.72, 0.38),
        ("ChalkboardSlateDE", (0.10, 0.14, 0.12), 0.86, 0.02, 0.18),
        ("ShopDisplayGoodsDE", (0.42, 0.50, 0.24), 0.82, 0.0, 0.20),
        ("PlatformSafetyWhiteDE", (0.90, 0.90, 0.87), 0.78, 0.0, 0.22),
        ("ShopWoodDeepDE", (0.36, 0.24, 0.14), 0.80, 0.0, 0.20),
        ("QuartziteRockDE", (0.56, 0.54, 0.50), 0.92, 0.0, 0.16),
        ("BronzeReliefDE", (0.26, 0.34, 0.24), 0.48, 0.65, 0.42),
        ("PortalTimberDE", (0.27, 0.17, 0.10), 0.72, 0.0, 0.22),
        ("CopingLightDE", (0.78, 0.78, 0.76), 0.76, 0.0, 0.22),
    ]:
        try:
            mb.register_solid_mat(name, rgb, rough, metal, spec)
        except Exception:
            pass
    # ensure furniture_de procedural materials (FurnDE_Timber, FurnDE_AnthraciteSteel, ...) are
    # bound for shop window boxes / café chairs even before the first furniture prop call
    try:
        furniture_de._bind_furniture_materials(scene)
    except Exception as _eb:
        print("furn bind warn:", _eb)


# ---------------------------------------------------------------------------
# Polygon / world geometry helpers
# ---------------------------------------------------------------------------

def poly_signed_area(pts):
    s = 0.0
    for i in range(len(pts)):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % len(pts)]
        s += x0 * z1 - x1 * z0
    return 0.5 * s


def poly_centroid(pts):
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def add_world_box(scene, x0, y0, z0, x1, y1, z1, mat, skip_bottom=False):
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    z0, z1 = min(z0, z1), max(z0, z1)
    ax, ay, az = scene.anchor_x, scene.anchor_y, scene.anchor_z
    lmin = (x0 - ax, -(z1 - az), y0 - ay)
    lmax = (x1 - ax, -(z0 - az), y1 - ay)
    scene.mesh.add_box_world(lmin, lmax, mat, skip_bottom=skip_bottom)


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=8, cap_top=True, cap_bottom=False):
    lx = wx - scene.anchor_x
    ly = -(wz - scene.anchor_z)
    scene.mesh.add_cylinder_world(lx, ly, y0 - scene.anchor_y, y1 - scene.anchor_y, r, mat,
                                  segs=segs, cap_top=cap_top, cap_bottom=cap_bottom)


def _w2l_dir(v):
    return (v[0], -v[2], v[1])


def emit_world_poly(scene, pts_w, mat, out_w=None, force_up=False, uv_scale=None):
    pts = [tuple(map(float, p)) for p in pts_w]
    if len(pts) < 3:
        return
    locs = [scene.to_local(*p) for p in pts]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[2][0] - locs[0][0], locs[2][1] - locs[0][1], locs[2][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = False
    if out_w is not None:
        ox, oy, oz = _w2l_dir(out_w)
        if nx * ox + ny * oy + nz * oz < 0.0:
            flip = True
    if force_up and nz < 0.0:
        flip = True
    uvm = float(scene.mesh.uv_meters) if uv_scale is None else float(uv_scale)
    if len(pts) == 4:
        du = math.dist(pts[0], pts[1]) / uvm
        dv = math.dist(pts[0], pts[3]) / uvm
        if flip:
            pts = [pts[0], pts[3], pts[2], pts[1]]
            uvs = [(0.0, 0.0), (0.0, dv), (du, dv), (du, 0.0)]
        else:
            uvs = [(0.0, 0.0), (du, 0.0), (du, dv), (0.0, dv)]
    else:
        du = math.dist(pts[0], pts[1]) / uvm
        hgt = max(abs(p[1] - pts[0][1]) for p in pts) / uvm
        hgt = max(hgt, 0.6)
        uvs = [(0.0, 0.0), (du, 0.0), (du * 0.5, hgt)]
    idxs = [scene.mesh.add_vert(*scene.to_local(*p)) for p in pts]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_quad_world(scene, p0, p1, p2, p3, mat, uv_scale=2.0, expected_n=None, smooth=False):
    pts = [tuple(map(float, p)) for p in (p0, p1, p2, p3)]
    locs = [scene.to_local(*p) for p in pts]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flipped = False
    if expected_n is not None:
        en = _w2l_dir(expected_n)
        if nx * en[0] + ny * en[1] + nz * en[2] < 0.0:
            pts = [pts[0], pts[3], pts[2], pts[1]]
            locs = [locs[0], locs[3], locs[2], locs[1]]
            flipped = True
    inv = 1.0 / max(0.1, float(uv_scale))
    w = math.dist(pts[0], pts[1]) * inv
    h = math.dist(pts[0], pts[3]) * inv
    uvs = [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]
    if flipped:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_gable_roof_x(scene, x0, x1, z0, z1, eave_y, rise, mat, overhang=0.40, gable_mat=None):
    """Gable roof with ridge parallel to X over rectangle x0..x1, z0..z1."""
    xa, xb = x0 - overhang, x1 + overhang
    za, zb = z0 - overhang, z1 + overhang
    rz = 0.5 * (za + zb)
    ry = eave_y + rise
    ye = eave_y - 0.08
    emit_world_poly(scene, [(xa, ye, zb), (xb, ye, zb), (xb, ry, rz), (xa, ry, rz)], mat, out_w=(0.0, 1.0, 0.35))
    emit_world_poly(scene, [(xa, ye, za), (xb, ye, za), (xb, ry, rz), (xa, ry, rz)], mat, out_w=(0.0, 1.0, -0.35))
    if gable_mat:
        emit_world_poly(scene, [(x0, eave_y - 0.02, z0), (x0, eave_y - 0.02, z1), (x0, ry - 0.05, 0.5 * (z0 + z1))],
                        gable_mat, out_w=(-1.0, 0.15, 0.0))
        emit_world_poly(scene, [(x1, eave_y - 0.02, z0), (x1, eave_y - 0.02, z1), (x1, ry - 0.05, 0.5 * (z0 + z1))],
                        gable_mat, out_w=(1.0, 0.15, 0.0))
    return ry


def add_gable_roof_z(scene, x0, x1, z0, z1, eave_y, rise, mat, overhang=0.35, gable_mat=None):
    """Gable roof with ridge parallel to Z over rectangle x0..x1, z0..z1."""
    xa, xb = x0 - overhang, x1 + overhang
    za, zb = z0 - overhang, z1 + overhang
    rx = 0.5 * (xa + xb)
    ry = eave_y + rise
    ye = eave_y - 0.08
    emit_world_poly(scene, [(xa, ye, za), (xa, ye, zb), (rx, ry, zb), (rx, ry, za)], mat, out_w=(-0.35, 1.0, 0.0))
    emit_world_poly(scene, [(xb, ye, za), (xb, ye, zb), (rx, ry, zb), (rx, ry, za)], mat, out_w=(0.35, 1.0, 0.0))
    if gable_mat:
        emit_world_poly(scene, [(x0, eave_y - 0.02, z0), (x1, eave_y - 0.02, z0), (0.5 * (x0 + x1), ry - 0.05, z0)],
                        gable_mat, out_w=(0.0, 0.15, -1.0))
        emit_world_poly(scene, [(x0, eave_y - 0.02, z1), (x1, eave_y - 0.02, z1), (0.5 * (x0 + x1), ry - 0.05, z1)],
                        gable_mat, out_w=(0.0, 0.15, 1.0))
    return ry


def add_pyramid_spire(scene, x0, x1, z0, z1, y_base, y_apex, mat):
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    corners = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    for i in range(4):
        ax, az = corners[i]
        bx, bz = corners[(i + 1) % 4]
        mx, mz = 0.5 * (ax + bx) - cx, 0.5 * (az + bz) - cz
        emit_world_poly(scene, [(ax, y_base, az), (bx, y_base, bz), (cx, y_apex, cz)], mat,
                        out_w=(mx, 1.2, mz))


def add_hip_roof_rect(scene, x0, x1, z0, z1, eave_y, rise, mat, overhang=0.35):
    """Hip roof over rectangle with ridge along longer axis."""
    xa, xb = x0 - overhang, x1 + overhang
    za, zb = z0 - overhang, z1 + overhang
    ry = eave_y + rise
    ye = eave_y - 0.06
    if (xb - xa) >= (zb - za):
        r = min(0.5 * (xb - xa) - 0.6, 0.38 * (xb - xa))
        ra = (xa + r, ry, 0.5 * (za + zb))
        rb = (xb - r, ry, 0.5 * (za + zb))
        emit_world_poly(scene, [(xa, ye, zb), (xb, ye, zb), rb, ra], mat, out_w=(0.0, 1.0, 0.6))
        emit_world_poly(scene, [(xa, ye, za), (xb, ye, za), rb, ra], mat, out_w=(0.0, 1.0, -0.6))
        emit_world_poly(scene, [(xa, ye, za), (xa, ye, zb), ra], mat, out_w=(-1.0, 0.6, 0.0))
        emit_world_poly(scene, [(xb, ye, za), (xb, ye, zb), rb], mat, out_w=(1.0, 0.6, 0.0))
    else:
        r = min(0.5 * (zb - za) - 0.6, 0.38 * (zb - za))
        ra = (0.5 * (xa + xb), ry, za + r)
        rb = (0.5 * (xa + xb), ry, zb - r)
        emit_world_poly(scene, [(xa, ye, za), (xa, ye, zb), ra, rb], mat, out_w=(-0.6, 1.0, 0.0))
        emit_world_poly(scene, [(xb, ye, za), (xb, ye, zb), ra, rb], mat, out_w=(0.6, 1.0, 0.0))
        emit_world_poly(scene, [(xa, ye, za), (xb, ye, za), ra], mat, out_w=(0.0, 0.6, -1.0))
        emit_world_poly(scene, [(xa, ye, zb), (xb, ye, zb), rb], mat, out_w=(0.0, 0.6, 1.0))


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------

def emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="framed"):
    """Proud-framed German window: simple=4v glass, casement=12v, framed=20v."""
    u0, u1 = uc - ww * 0.5, uc + ww * 0.5
    y0, y1 = wy0, wy0 + wh
    ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
    p0x, p0z = fr["p0"]

    def pt(u, y, d):
        return (p0x + ux * u + nx * d, y, p0z + uz * u + nz * d)

    def quad(ua, ub, ya, yb, d, mat, uv=(0.05, 0.05, 0.45, 0.95)):
        la = scene.to_local(*pt(ua, ya, d))
        lb = scene.to_local(*pt(ub, ya, d))
        lc = scene.to_local(*pt(ub, yb, d))
        ld = scene.to_local(*pt(ua, yb, d))
        e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
        e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
        cnx = e1[1] * e2[2] - e1[2] * e2[1]
        cny = e1[2] * e2[0] - e1[0] * e2[2]
        if cnx * nx + cny * (-nz) >= 0.0:
            pts = (la, lb, lc, ld)
        else:
            pts = (lb, la, ld, lc)
        idxs = [scene.mesh.add_vert(*p) for p in pts]
        scene.mesh.add_face(idxs, mat, uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])

    quad(u0, u1, y0, y1, 0.03, "THA7WindowAtlasDE")
    if style == "casement":
        quad(uc - 0.035, uc + 0.035, y0, y1, 0.065, frame_mat, uv=(0, 0, 1, 1))
        quad(u0 - 0.07, u1 + 0.07, y0 - 0.10, y0 - 0.055, 0.13, frame_mat, uv=(0, 0, 1, 1))
    elif style == "framed":
        fw = 0.085
        fd = 0.075
        quad(u0, u0 + fw, y0, y1, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u1 - fw, u1, y0, y1, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u0, u1, y1 - fw, y1, fd, frame_mat, uv=(0, 0, 1, 1))
        quad(u0, u1, y0, y0 + fw, fd, frame_mat, uv=(0, 0, 1, 1))


def emit_plane_window(scene, plane_pt, nx, nz, wx_c, wz_c, wy0, ww, wh, frame_mat, style="framed"):
    ux, uz = nz, -nx
    L = 90.0
    fr = {"p0": (plane_pt[0] - ux * L * 0.5, plane_pt[1] - uz * L * 0.5),
          "ux": ux, "uz": uz, "nx": nx, "nz": nz, "L": L}
    uc = L * 0.5 + (wx_c - plane_pt[0]) * ux + (wz_c - plane_pt[1]) * uz
    emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=style)


def emit_plane_quad(scene, plane_pt, nx, nz, wx_c, wz_c, wy0, ww, wh, d, mat, uv=(0.0, 0.0, 1.0, 1.0)):
    ux, uz = nz, -nx
    u0, u1 = -ww * 0.5, ww * 0.5
    y0, y1 = wy0, wy0 + wh
    p0x = wx_c + nx * d
    p0z = wz_c + nz * d

    def pt(u, y):
        return (p0x + ux * u, y, p0z + uz * u)

    la = scene.to_local(*pt(u0, y0))
    lb = scene.to_local(*pt(u1, y0))
    lc = scene.to_local(*pt(u1, y1))
    ld = scene.to_local(*pt(u0, y1))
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


def add_stvo_sign_custom(scene, wx, wz, yaw_deg=0.0, code="Z205", height=2.25):
    """Self-contained StVO sign builder (pole + atlas plate + back), zero floating parts."""
    gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    add_cyl_world(scene, wx, wz, gy - 0.45, gy + height + 0.08, 0.032, "GalvSteelDE", segs=8, cap_top=True)
    uv_rect = STVO_ATLAS_UV.get(code, STVO_ATLAS_UV["Z205"])
    if code in ("Z205", "Z101"):
        pw, ph = 0.76, 0.68
    elif code == "Z350":
        pw, ph = 0.62, 0.62
    else:
        pw, ph = 0.66, 0.66
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    rx, rz = math.sin(rad), math.cos(rad)
    cy = gy + height - 0.40
    fdist = 0.06
    cx = wx + fx * fdist
    cz = wz + fz * fdist
    hw, hh = pw * 0.5, ph * 0.5

    def pt(dr, dy, dn):
        return (cx + rx * dr + fx * dn, cy + dy, cz + rz * dr + fz * dn)

    u0, v0, u1, v1 = uv_rect
    loc = [scene.to_local(*p) for p in (pt(-hw, -hh, 0.0), pt(hw, -hh, 0.0), pt(hw, hh, 0.0), pt(-hw, hh, 0.0))]
    enl = (fx, -fz, 0.0)
    e1 = (loc[1][0] - loc[0][0], loc[1][1] - loc[0][1], loc[1][2] - loc[0][2])
    e2 = (loc[3][0] - loc[0][0], loc[3][1] - loc[0][1], loc[3][2] - loc[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if nx * enl[0] + ny * enl[1] + nz * enl[2] < 0.0:
        idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    scene.mesh.add_face(idxs, "StvoSignsAtlasDE", uvs=uvs, smooth=False)
    add_quad_world(scene, pt(-hw, -hh, -0.012), pt(-hw, hh, -0.012), pt(hw, hh, -0.012), pt(hw, -hh, -0.012),
                   "SignBackDE", 1.5, expected_n=(-fx, 0.0, -fz))
    add_world_box(scene, min(wx, cx) - 0.02, cy - 0.03, min(wz, cz) - 0.02,
                  max(wx, cx) + 0.02, cy + 0.03, max(wz, cz) + 0.02, "GalvSteelDE", skip_bottom=True)


# ---------------------------------------------------------------------------
# Generic buildings
# ---------------------------------------------------------------------------

def pick_material(bld, idx, h_total, area, n_edges=4):
    bmat = (bld.get("building_material") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    rshape = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    btype = (bld.get("building_type") or "").lower()

    if "gabled" in rshape or "gable" in rshape:
        roof = "gable"
    elif "hipped" in rshape or "hip" in rshape:
        roof = "hip"
    elif "flat" in rshape:
        roof = "flat"
    elif btype in ("commercial", "retail", "office", "hospital", "school", "kindergarten"):
        roof = "flat"
    elif h_total >= 17.5:
        roof = "flat"
    elif h_total >= 15.0:
        roof = "hip"
    else:
        roof = "hip" if idx % 7 == 0 else "gable"

    if roof == "flat":
        roof_mat = "roof_metal_de"
    elif roof == "hip":
        roof_mat = "roof_slate_de" if ("slate" in rcol or "grey" in rcol or "gray" in rcol or "black" in rcol or idx % 2 == 0) else "roof_clay_de"
    else:
        if "slate" in rcol or "black" in rcol or "grey" in rcol or "gray" in rcol or "anthracite" in rcol:
            roof_mat = "roof_slate_de"
        else:
            roof_mat = "roof_clay_de" if idx % 3 != 0 else "roof_slate_de"

    if "brick" in bmat or "red" in bcol:
        wall_mat = "BrickRedSolidDE" if idx % 2 == 0 else "BrickSandSolidDE"
    elif "grey" in bcol or "gray" in bcol or "concrete" in bmat:
        wall_mat = "plaster_grey_de" if idx % 2 == 0 else "ConcreteLightDE"
    elif "yellow" in bcol or "beige" in bcol or "ochre" in bcol:
        wall_mat = "PlasterOchreDE" if idx % 2 == 0 else "plaster_warm_de"
    else:
        wall_mat = ["plaster_cream_de", "plaster_warm_de", "plaster_cream_de", "plaster_grey_de",
                    "PlasterRoseDE", "PlasterOchreDE", "plaster_warm_de", "PlasterSageDE"][idx % 8]
    return wall_mat, roof, roof_mat


def calibrate_floors(roof, h_total, area):
    if roof == "flat":
        roof_add = 0.55
        fh0 = 3.25 if h_total > 15 else 3.0
        fl = max(1, min(11, int(round((h_total - 0.65 - roof_add) / fh0))))
        fh = max(2.7, (h_total - 0.65 - roof_add) / fl)
    else:
        roof_add = min(3.2, max(1.5, min(16.0, area / 16.0) * 0.30))
        fh0 = 3.0 if h_total > 8 else 2.85
        fl = max(1, min(8, int(round((h_total - 0.65 - roof_add) / fh0))))
        fh = max(2.6, (h_total - 0.65 - roof_add) / fl)
    return fl, round(fh, 3), roof_add


def create_shell(scene, bld, idx, block_id, bbox, recs):
    """Create one BuildingHandle shell from GT polygon + material palette. Returns record or None."""
    bid = str(bld.get("id") or "")
    if bld.get("_fp"):
        fp = kbk.shrink_rect_clear_of_asphalt(scene, bld["_fp"], bbox, margin_m=0.8)
    else:
        poly = bld.get("polygon_world") or bld.get("hull_world") or []
        if len(poly) < 3:
            return None
        try:
            corners_raw, _ = kbk.oriented_rect_from_poly(poly)
        except Exception:
            return None
        fp = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
    if fp is None:
        return None
    if len(fp) > 8:
        fp = fp[:8]
    is_klin = bool(bld.get("_klin"))
    if abs(poly_signed_area(fp)) < (8.0 if is_klin else 14.0):
        return None
    cx, cz = poly_centroid(fp)
    area = abs(poly_signed_area(fp))
    h_total = max(3.6, float(bld.get("height_m") or 9.0))
    wall_mat, roof, roof_mat = pick_material(bld, idx, h_total, area, len(fp))
    _ov_w = WALL_OVERRIDE.get(str(bld.get("id") or ""))
    if _ov_w:
        wall_mat = _ov_w
    if is_klin:
        wall_mat = str(bld.get("_wall_mat") or ("ConcreteLightDE" if idx % 2 == 0 else "ConcreteMidDE"))
        roof = "flat"
        roof_mat = "roof_metal_de"
        h_total = float(bld.get("_klin_h") or 10.0)
    floors, floor_h, roof_add = calibrate_floors(roof, h_total, area)
    bname = f"{block_id}_b{idx:03d}"
    try:
        bh = scene.add_building(
            footprint_xz=fp, floors=floors, floor_h=floor_h, roof=roof, roof_mat=roof_mat,
            wall_mat=wall_mat, plinth_h=0.65, mask=False, collider=True, name=bname,
        )
    except Exception as e:
        print(f"[warn] shell {bid} failed: {e}")
        return None
    rec = {
        "bh": bh, "bld": bld, "idx": idx, "area": area, "floors": floors, "floor_h": floor_h,
        "roof": roof, "roof_add": roof_add, "height_m": h_total, "cx": cx, "cz": cz,
        "shop_edge": None, "is_klin": is_klin, "id": bid, "block_id": block_id,
        "klin_roof": bld.get("_klin_roof"), "klin_seed": bld.get("_klin_seed", idx),
        "klin_atrium": bool(bld.get("_klin_atrium")),
    }
    recs.append(rec)
    return rec


def find_east_face(bh):
    best = None
    for k, fr in bh.faces.items():
        if not str(k).isdigit():
            continue
        if fr["nx"] < 0.55:
            continue
        if best is None or fr["L"] > bh.faces[best]["L"]:
            best = str(k)
    return best


def find_west_face(bh):
    best = None
    for k, fr in bh.faces.items():
        if not str(k).isdigit():
            continue
        if fr["nx"] > -0.55:
            continue
        if best is None or fr["L"] > bh.faces[best]["L"]:
            best = str(k)
    return best


def apply_shopfront(scene, rec, text, awning_rgb, side="east"):
    """Cycle 4: deep recessed shopfront + crisp bold fascia sign + striped awning + display niche."""
    bh = rec["bh"]
    try:
        ei = find_east_face(bh) if side == "east" else find_west_face(bh)
        if ei is None:
            lens = [(str(k), fr["L"]) for k, fr in bh.faces.items() if str(k).isdigit()]
            lens.sort(key=lambda t: -t[1])
            if not lens or lens[0][1] < 6.5:
                return False
            ei = lens[0][0]
        fr = bh.faces[ei]
        L = fr["L"]
        if L < 6.2:
            return False
        gh = min(3.25, max(2.45, rec["floor_h"] * 1.10))
        # Base shopfront registered without stock sign/awning: we replace below with deeper custom build
        bh.add_shopfront(str(ei), ground_h=gh, sign_text=None, awning_color=None,
                         frame_mat="DarkMetalFrameDE", margin_ratio=0.055)
        rec["shop_edge"] = int(ei)
        rec["shop_info"] = {"face": str(ei), "L": L, "gh": gh, "text": text, "rgb": awning_rgb, "side": side}
        # Sign key resolved from precomputed table (filled by main) so deterministic
        rec["shop_sign_key"] = None
        rec["shop_awning_key"] = None
        return True
    except Exception as e:
        print("shopfront warn:", e)
        return False


def _decorate_shopfront(scene, rec, sign_key, awning_bg, awning_stripe, frame_mat="DarkMetalFrameDE", aw_d=1.30):
    """Cycle 4 custom retail facade articulation on a shop face (~330 verts/shop):
       - crisp bold DejaVuSans-Bold fascia sign (0.86 m tall) in dark aluminum backing + projecting cornice
       - striped fabric awning (aw_d projection, scalloped valance, slim end brackets)
       - pilaster piers framing recessed display bays + timber display boxes with lit retail shelves
       - wall lanterns flanking the shopfront."""
    bh = rec["bh"]
    info = rec.get("shop_info")
    if not info:
        return 0
    fr = bh.faces[info["face"]]
    L = info["L"]
    gh = info["gh"]
    y0 = bh.plinth_top_y
    sh = gh - 0.60
    y_shop_top = y0 + 0.05 + sh
    m_u = L * 0.055
    su0 = max(0.28, m_u)
    su1 = min(L - 0.28, L - m_u)
    w = su1 - su0
    aw_d = max(0.45, float(aw_d))

    # --- Bolder fascia sign: dark backing quad + crisp textured face + projecting cornice box ---
    fh = 0.86
    fy0 = y_shop_top + 0.06
    fy1 = fy0 + fh
    _mk_emit_face_quad(scene, fr, su0 - 0.10, su1 + 0.10, fy0 - 0.07, fy1 + 0.07, 0.10, frame_mat)
    _mk_emit_face_quad(scene, fr, su0, su1, fy0, fy1, 0.135, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
    _mk_emit_face_box(scene, fr, su0 - 0.16, su1 + 0.16, fy1 + 0.05, fy1 + 0.16, 0.0, 0.29, frame_mat)
    for du in (0.22, 0.50, 0.78):
        uu = su0 + w * du
        _mk_emit_face_quad(scene, fr, uu - 0.14, uu + 0.14, fy0 - 0.11, fy0 - 0.05, 0.165, "WhiteFrameDE")

    # --- Striped fabric awning (aw_d projection, scalloped valance) ---
    aw_h = 0.36
    aw_y = fy0 - 0.06
    a_u0, a_u1 = su0 + 0.05, su1 - 0.05
    p0 = scene.to_local(*_mk_face_pt_shop(fr, a_u0, aw_y, 0.10))
    p1 = scene.to_local(*_mk_face_pt_shop(fr, a_u1, aw_y, 0.10))
    p2 = scene.to_local(*_mk_face_pt_shop(fr, a_u1, aw_y - aw_h, 0.10 + aw_d))
    p3 = scene.to_local(*_mk_face_pt_shop(fr, a_u0, aw_y - aw_h, 0.10 + aw_d))
    aw_key = _make_striped_awning_mat(scene, awning_bg, awning_stripe)
    for pts in ((p0, p1, p2, p3), (p3, p2, p1, p0)):
        idxs = [scene.mesh.add_vert(*q) for q in pts]
        scene.mesh.add_face(idxs, aw_key, uvs=[(0.0, 0.0), (2.4, 0.0), (2.4, 0.38), (0.0, 0.38)], smooth=False)
    # scalloped front valance (single double-sided strip = 8 verts per scallop)
    n_val = max(3, int(round(w / 2.2)))
    for k in range(n_val):
        ua = a_u0 + (a_u1 - a_u0) * k / float(n_val)
        ub = a_u0 + (a_u1 - a_u0) * (k + 1) / float(n_val)
        drop = 0.22 if k % 2 == 0 else 0.15
        va = scene.to_local(*_mk_face_pt_shop(fr, ua, aw_y - aw_h, 0.10 + aw_d))
        vb = scene.to_local(*_mk_face_pt_shop(fr, ub, aw_y - aw_h, 0.10 + aw_d))
        vc = scene.to_local(*_mk_face_pt_shop(fr, ub, aw_y - aw_h - drop, 0.10 + aw_d))
        vd = scene.to_local(*_mk_face_pt_shop(fr, ua, aw_y - aw_h - drop, 0.10 + aw_d))
        for pts in ((va, vb, vc, vd), (vd, vc, vb, va)):
            idxs = [scene.mesh.add_vert(*q) for q in pts]
            scene.mesh.add_face(idxs, aw_key, uvs=[(0.0, 0.0), (0.8, 0.0), (0.8, 0.25), (0.0, 0.25)], smooth=False)
    # two slim steel end brackets from wall to awning edge
    nx, nz, ux, uz = fr["nx"], fr["nz"], fr["ux"], fr["uz"]
    p0x, p0z = fr["p0"]
    for uu in (a_u0 + 0.09, a_u1 - 0.09):
        ax0 = p0x + ux * uu + nx * 0.12
        az0 = p0z + uz * uu + nz * 0.12
        ax1 = p0x + ux * uu + nx * (0.08 + aw_d)
        az1 = p0z + uz * uu + nz * (0.08 + aw_d)
        add_world_box(scene, min(ax0, ax1) - 0.025, aw_y - aw_h - 0.02, min(az0, az1) - 0.025,
                      max(ax0, ax1) + 0.025, aw_y - aw_h + 0.03, max(az0, az1) + 0.025, frame_mat, skip_bottom=True)
    # Cycle 5: diagonal support arms (2-3 per awning) from wall bracket to awning front bar
    n_arm = max(2, int(round(w / 3.6)))
    for ai in range(n_arm):
        uu = a_u0 + 0.30 + (a_u1 - a_u0 - 0.60) * ai / float(max(1, n_arm - 1))
        wx0 = p0x + ux * uu + nx * 0.10
        wz0 = p0z + uz * uu + nz * 0.10
        wx1 = p0x + ux * uu + nx * (0.08 + aw_d * 0.88)
        wz1 = p0z + uz * uu + nz * (0.08 + aw_d * 0.88)
        add_world_box(scene, min(wx0, wx1) - 0.022, aw_y - 0.52, min(wz0, wz1) - 0.022,
                      max(wx0, wx1) + 0.022, aw_y - 0.46, max(wz0, wz1) + 0.022, frame_mat, skip_bottom=True)
        add_world_box(scene, wx1 - 0.02, aw_y - aw_h, wz1 - 0.02,
                      wx1 + 0.02, aw_y - 0.44, wz1 + 0.02, frame_mat, skip_bottom=True)

    # --- Recessed display arcade: relief pilaster piers + timber display boxes with lit shelf goods ---
    shelf_key = _make_retail_display_mat(scene)
    n_bays = max(2, int(round(w / 2.6)))
    bw = w / float(n_bays)
    for b in range(n_bays + 1):
        pu = su0 + b * bw
        if b == 0:
            pu0, pu1 = max(0.08, su0 - 0.22), su0 - 0.02
        elif b == n_bays:
            pu0, pu1 = su1 + 0.02, min(L - 0.08, su1 + 0.22)
        else:
            pu0, pu1 = pu - 0.09, pu + 0.09
        # 3D pilaster pier at ends, slim relief pier between bays
        if b in (0, n_bays):
            _mk_emit_face_box(scene, fr, pu0, pu1, y0 + 0.02, y_shop_top + 0.02, 0.0, 0.32, "ConcreteMidDE")
        else:
            _mk_emit_face_quad(scene, fr, pu0, pu1, y0 + 0.02, y_shop_top + 0.02, 0.26, "ConcreteMidDE")
            _mk_emit_face_quad(scene, fr, pu0 + 0.02, pu1 - 0.02, y0 + 0.02, y_shop_top - 0.02, 0.265, "ConcreteLightDE")
    # continuous lintel band above glazing behind fascia
    _mk_emit_face_quad(scene, fr, su0 - 0.05, su1 + 0.05, y_shop_top - 0.10, y_shop_top + 0.05, 0.24, "ConcreteMidDE")
    for b in range(n_bays):
        bu0 = su0 + b * bw + 0.16
        bu1 = su0 + (b + 1) * bw - 0.16
        if bu1 - bu0 < 0.70:
            continue
        # timber display box + retail shelf backplate + warm strip light
        _mk_emit_face_box(scene, fr, bu0, bu1, y0 + 0.05, y0 + 0.70, 0.03, 0.19, "FurnDE_Timber")
        _mk_emit_face_quad(scene, fr, bu0 + 0.03, bu1 - 0.03, y0 + 0.09, y0 + 0.68, 0.205, shelf_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _mk_emit_face_quad(scene, fr, bu0 + 0.02, bu1 - 0.02, y_shop_top - 0.20, y_shop_top - 0.12, 0.19, "WhiteFrameDE")

    # --- Wall lanterns flanking the shopfront (thin relief + warm lamp face) ---
    for side_u in (su0 + 0.05, su1 - 0.05):
        gy_l = y0 + 2.16
        _mk_emit_face_quad(scene, fr, side_u - 0.09, side_u + 0.09, gy_l - 0.13, gy_l + 0.13, 0.20, "DarkMetalFrameDE")
        _mk_emit_face_quad(scene, fr, side_u - 0.06, side_u + 0.06, gy_l - 0.09, gy_l + 0.09, 0.22, "WhiteFrameDE")
    return 330


def _decorate_shop_side(scene, rec, side="north", sign_key=None):
    """Cycle 5: articulate an exposed side/gable face of a corner shop (extend the retail band around
    the corner): pilaster frame, recessed dark display bay with lit retail shelf, striped awning,
    fascia signboard with corner lettering, wall lantern. ~190 verts per side. Returns verts used."""
    bh = rec["bh"]
    info = rec.get("shop_info")
    if not info:
        return 0
    try:
        faces = [(int(k), fr) for k, fr in bh.faces.items() if str(k).isdigit()]
        # pick face whose outward normal best matches side direction
        want = {"north": (0.0, -1.0), "south": (0.0, 1.0), "west": (-1.0, 0.0), "east": (1.0, 0.0)}.get(side)
        if want is None:
            return 0
        best = None
        for fi, fr in faces:
            dot = fr["nx"] * want[0] + fr["nz"] * want[1]
            if dot > 0.72 and (best is None or fr["L"] > best[1]["L"]):
                best = (fi, fr)
        if best is None or best[1]["L"] < 6.0:
            return 0
        fi, fr = best
        L = fr["L"]
        gh = info["gh"]
        y0 = bh.plinth_top_y
        sh = min(gh - 0.60, 2.35)
        y_shop_top = y0 + 0.05 + sh
        m_u = L * 0.075
        su0, su1 = max(0.30, m_u), min(L - 0.30, L - m_u)
        w = su1 - su0
        v0 = 0
        # corner pilasters framing the side display band
        _mk_emit_face_box(scene, fr, su0 - 0.20, su0 - 0.02, y0 + 0.02, y_shop_top + 0.02, 0.0, 0.24, "ConcreteMidDE")
        _mk_emit_face_box(scene, fr, su1 + 0.02, su1 + 0.20, y0 + 0.02, y_shop_top + 0.02, 0.0, 0.24, "ConcreteMidDE")
        # recessed dark glazing behind display
        _mk_emit_face_quad(scene, fr, su0, su1, y0 + 0.05, y_shop_top - 0.06, 0.035, "DarkMetalFrameDE")
        # two display bays with timber base + lit shelf goods + slim mid mullion
        n_bays = 2 if w >= 5.0 else 1
        bw = w / float(n_bays)
        shelf_key = _make_retail_display_mat(scene)
        _mk_emit_face_quad(scene, fr, su0 + bw * 0.5 - 0.043, su0 + bw * 0.5 + 0.043, y0 + 0.05, y_shop_top - 0.06, 0.07, "WhiteFrameDE") if n_bays == 2 else None
        for b in range(n_bays):
            bu0 = su0 + b * bw + 0.14
            bu1 = su0 + (b + 1) * bw - 0.14
            if bu1 - bu0 < 0.80:
                continue
            _mk_emit_face_box(scene, fr, bu0, bu1, y0 + 0.05, y0 + 0.70, 0.03, 0.19, "FurnDE_Timber")
            _mk_emit_face_quad(scene, fr, bu0 + 0.03, bu1 - 0.03, y0 + 0.09, y0 + 0.68, 0.205, shelf_key,
                               uv_rect=(0.0, 0.0, 1.0, 1.0))
        # continuous lintel band
        _mk_emit_face_quad(scene, fr, su0 - 0.05, su1 + 0.05, y_shop_top - 0.10, y_shop_top + 0.05, 0.20, "ConcreteMidDE")
        # fascia signboard + cornice box
        fh = 0.72
        fy0 = y_shop_top + 0.05
        fy1 = fy0 + fh
        _mk_emit_face_quad(scene, fr, su0 - 0.02, su1 + 0.02, fy0 - 0.06, fy1 + 0.06, 0.10, "DarkMetalFrameDE")
        if sign_key is not None:
            _mk_emit_face_quad(scene, fr, su0 + 0.06, su1 - 0.06, fy0, fy1, 0.135, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _mk_emit_face_box(scene, fr, su0 - 0.06, su1 + 0.06, fy1 + 0.04, fy1 + 0.13, 0.0, 0.26, "DarkMetalFrameDE")
        # striped awning: narrower depth on narrow gables, full depth on wide side faces
        aw_d = 1.22 if L >= 8.0 else 0.95
        aw_h = 0.34
        aw_y = fy0 - 0.06
        aw_key = _make_striped_awning_mat(scene, tuple(info["rgb"]), (240, 234, 218))
        a_u0, a_u1 = su0 + 0.05, su1 - 0.05
        p0 = scene.to_local(*_mk_face_pt_shop(fr, a_u0, aw_y, 0.10))
        p1 = scene.to_local(*_mk_face_pt_shop(fr, a_u1, aw_y, 0.10))
        p2 = scene.to_local(*_mk_face_pt_shop(fr, a_u1, aw_y - aw_h, 0.10 + aw_d))
        p3 = scene.to_local(*_mk_face_pt_shop(fr, a_u0, aw_y - aw_h, 0.10 + aw_d))
        for pts in ((p0, p1, p2, p3), (p3, p2, p1, p0)):
            idxs = [scene.mesh.add_vert(*q) for q in pts]
            scene.mesh.add_face(idxs, aw_key, uvs=[(0.0, 0.0), (2.4, 0.0), (2.4, 0.38), (0.0, 0.38)], smooth=False)
        n_val = max(3, int(round(w / 2.2)))
        for k in range(n_val):
            ua = a_u0 + (a_u1 - a_u0) * k / float(n_val)
            ub = a_u0 + (a_u1 - a_u0) * (k + 1) / float(n_val)
            drop = 0.19 if k % 2 == 0 else 0.13
            va = scene.to_local(*_mk_face_pt_shop(fr, ua, aw_y - aw_h, 0.10 + aw_d))
            vb = scene.to_local(*_mk_face_pt_shop(fr, ub, aw_y - aw_h, 0.10 + aw_d))
            vc = scene.to_local(*_mk_face_pt_shop(fr, ub, aw_y - aw_h - drop, 0.10 + aw_d))
            vd = scene.to_local(*_mk_face_pt_shop(fr, ua, aw_y - aw_h - drop, 0.10 + aw_d))
            for pts in ((va, vb, vc, vd), (vd, vc, vb, va)):
                idxs = [scene.mesh.add_vert(*q) for q in pts]
                scene.mesh.add_face(idxs, aw_key, uvs=[(0.0, 0.0), (0.8, 0.0), (0.8, 0.25), (0.0, 0.25)], smooth=False)
        # slim steel end brackets + 2 support arms
        nx, nz, ux, uz = fr["nx"], fr["nz"], fr["ux"], fr["uz"]
        p0x, p0z = fr["p0"]
        for uu in (a_u0 + 0.09, a_u1 - 0.09):
            ax0 = p0x + ux * uu + nx * 0.12
            az0 = p0z + uz * uu + nz * 0.12
            ax1 = p0x + ux * uu + nx * (0.08 + aw_d)
            az1 = p0z + uz * uu + nz * (0.08 + aw_d)
            add_world_box(scene, min(ax0, ax1) - 0.025, aw_y - aw_h - 0.02, min(az0, az1) - 0.025,
                          max(ax0, ax1) + 0.025, aw_y - aw_h + 0.03, max(az0, az1) + 0.025, "DarkMetalFrameDE", skip_bottom=True)
        # wall lantern near the corner
        gy_l = y0 + 2.16
        _mk_emit_face_quad(scene, fr, su1 - 0.10, su1 + 0.08, gy_l - 0.13, gy_l + 0.13, 0.20, "DarkMetalFrameDE")
        _mk_emit_face_quad(scene, fr, su1 - 0.07, su1 + 0.05, gy_l - 0.09, gy_l + 0.09, 0.22, "WhiteFrameDE")
        return 1
    except Exception as e:
        print("shop side warn:", rec.get("id"), e)
        return 0


def _add_shop_upper_windows(scene, rec, existing_wins=None, frame_mat="WhiteFrameDE"):
    """Cycle 5: guarantee residential upper-floor windows above every decorated shopfront.
    Shop buildings were budget-starved in the global window pass; this adds crisp casement
    windows (12 verts each) on the shop face for floors 1..min(floors,3) where missing. Returns count added."""
    info = rec.get("shop_info")
    if not info:
        return 0
    bh = rec["bh"]
    fr = bh.faces.get(info["face"])
    if fr is None:
        return 0
    L = fr["L"]
    floors = rec["floors"]
    fh = rec["floor_h"]
    if floors < 2 or L < 5.0:
        return 0
    have = []
    if existing_wins:
        have = [(uc, wy0) for (wfr, uc, wy0, ww, wh, st) in existing_wins if wfr is fr]
    bays = 3 if L >= 11.5 else (2 if L >= 7.2 else 1)
    u_off = 1.05
    usable = max(1.0, L - 2.1)
    bay_w = usable / float(bays)
    ww = min(1.26, bay_w * 0.46)
    wh = min(1.38, max(0.86, fh - 1.18))
    added = 0
    for fl in range(1, min(floors, 3)):
        fl_y0 = bh.plinth_top_y + fl * fh
        wy0 = fl_y0 + 0.92
        if wy0 + wh > bh.eave_y - 0.22:
            wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.22 - wh)
        if wy0 + 0.3 < bh.plinth_top_y + 2.0:
            continue
        for b in range(bays):
            uc = u_off + bay_w * (b + 0.5)
            if any(abs(uc - hu) < 1.25 and abs(wy0 - hy) < 0.9 for hu, hy in have):
                continue
            emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style="casement")
            added += 1
    return added


def _mk_face_pt_shop(fr, u, y, out_d):
    """Local helper: world point on face frame (mirrors mapkit _face_pt)."""
    px, pz = fr["p0"]
    return (px + fr["ux"] * u + fr["nx"] * out_d, y, pz + fr["uz"] * u + fr["nz"] * out_d)


def _emit_uv_quad_world(scene, pts, mat, out_w, uv_rect=(0.0, 0.0, 1.0, 1.0), uvs=None):
    """Emit a world-space quad with explicit per-corner uvs (default: BL,BR,TR,TL -> uv_rect),
    orienting the face so its normal agrees with out_w WITHOUT permuting the per-corner uvs."""
    pts = [tuple(map(float, p)) for p in pts]
    locs = [scene.to_local(*p) for p in pts]
    e1 = (locs[1][0] - locs[0][0], locs[1][1] - locs[0][1], locs[1][2] - locs[0][2])
    e2 = (locs[3][0] - locs[0][0], locs[3][1] - locs[0][1], locs[3][2] - locs[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    ox, oy, oz = _w2l_dir(out_w)
    if uvs is None:
        u0, v0, u1, v1 = uv_rect
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if nx * ox + ny * oy + nz * oz < 0.0:
        # reverse winding while keeping each corner's own uv
        idxs_r = [0, 3, 2, 1]
        pts = [pts[i] for i in idxs_r]
        uvs = [uvs[i] for i in idxs_r]
        locs = [locs[i] for i in idxs_r]
    idxs = [scene.mesh.add_vert(*l) for l in locs]
    scene.mesh.add_face(idxs, mat, uvs=list(uvs), smooth=False)


def _add_cafe_parasol(scene, px, pz, gy, r=1.55, h=2.42, alt=0):
    """Striped cafe parasol: weighted concrete base, galvanized pole, 8-gore scalloped cloth canopy
    alternating ParasolRedDE / ParasolCreamDE (double-sided), finial spike. ~150 verts."""
    add_cyl_world(scene, px, pz, gy - 0.12, gy + 0.10, 0.26, "ConcreteMidDE", segs=8, cap_top=True)
    add_cyl_world(scene, px, pz, gy + 0.10, gy + h + 0.20, 0.032, "GalvSteelDE", segs=5, cap_top=True)
    n = 8
    apex = (px, gy + h + 0.18, pz)
    rim_y = gy + h - 0.40
    a0 = 0.3927 + alt * 0.3927
    rim = [(px + r * math.cos(a0 + i * math.tau / n), rim_y - 0.10 * (i % 2), pz + r * math.sin(a0 + i * math.tau / n)) for i in range(n)]
    for i in range(n):
        pa = rim[i]
        pb = rim[(i + 1) % n]
        mid = (0.5 * (pa[0] + pb[0]), rim_y - 0.21, 0.5 * (pa[2] + pb[2]))
        mat = "ParasolRedDE" if ((i + alt) % 2 == 0) else "ParasolCreamDE"
        for tri in ((apex, pa, mid), (apex, mid, pb)):
            emit_world_poly(scene, [tri[0], tri[1], tri[2]], mat, out_w=(0.0, 1.0, 0.0))
            emit_world_poly(scene, [tri[0], tri[2], tri[1]], mat, out_w=(0.0, -1.0, 0.0))
    # small hanging valance tabs + finial
    add_cyl_world(scene, px, pz, gy + h + 0.18, gy + h + 0.40, 0.038, "DarkMetalFrameDE", segs=5, cap_top=True)


def _add_cafe_menu_easel(scene, wx, wz, yaw_deg=72.0):
    """Branded CAFE AMTHOR chalkboard A-frame menu easel grounded on the terrace (wheel_sink=0, road_hits=0).
    ~118 verts: two timber frame legs, front/back slate panels, top hinge bar, shelf bar, chalk menu face."""
    if scene.is_asphalt(wx, wz):
        return False
    gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), math.sin(rad)
    rx, rz = fz, -fx  # right-hand along-face axis: +rx gives screen-right when viewing the front face
    hw = 0.40
    key = _make_chalk_menu_mat(scene)
    # front A-board face (leans back 0.15 m from bottom at gy+0.24 to top at gy+1.46)
    p_bl = (wx - rx * hw, gy + 0.24, wz - rz * hw)
    p_br = (wx + rx * hw, gy + 0.24, wz + rz * hw)
    p_tr = (wx + rx * hw - fx * 0.15, gy + 1.46, wz + rz * hw - fz * 0.15)
    p_tl = (wx - rx * hw - fx * 0.15, gy + 1.46, wz - rz * hw - fz * 0.15)
    # timber frame backing (slightly larger, recessed 0.02 m behind the chalk face so no z-fight)
    e = 0.055
    bkx, bkz = -fx * 0.02, -fz * 0.02
    q_bl = (wx - rx * (hw + e) + bkx, gy + 0.18, wz - rz * (hw + e) + bkz)
    q_br = (wx + rx * (hw + e) + bkx, gy + 0.18, wz + rz * (hw + e) + bkz)
    q_tr = (wx + rx * (hw + e) - fx * 0.15 + bkx, gy + 1.52, wz + rz * (hw + e) - fz * 0.15 + bkz)
    q_tl = (wx - rx * (hw + e) - fx * 0.15 + bkx, gy + 1.52, wz - rz * (hw + e) - fz * 0.15 + bkz)
    _emit_uv_quad_world(scene, [q_bl, q_br, q_tr, q_tl], "FurnDE_Timber", (fx, 0.0, fz), (0, 0, 1, 1))
    _emit_uv_quad_world(scene, [p_bl, p_br, p_tr, p_tl], key, (fx, 0.0, fz),
                        uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
    # back A-board + slim hinge bar along the apex
    b_bl = (wx - rx * hw - fx * 0.34, gy + 0.02, wz - rz * hw - fz * 0.34)
    b_br = (wx + rx * hw - fx * 0.34, gy + 0.02, wz + rz * hw - fz * 0.34)
    b_tr = (wx + rx * hw - fx * 0.17, gy + 1.40, wz + rz * hw - fz * 0.17)
    b_tl = (wx - rx * hw - fx * 0.17, gy + 1.40, wz - rz * hw - fz * 0.17)
    _emit_uv_quad_world(scene, [b_br, b_bl, b_tl, b_tr], "DarkMetalFrameDE", (-fx, 0.0, -fz), (0, 0, 1, 1))
    # slim timber legs at sides (grounded, extend 0.10 below surface)
    for sgn in (-1.0, 1.0):
        lx = wx + rx * hw * sgn
        lz = wz + rz * hw * sgn
        add_world_box(scene, lx - 0.03, gy - 0.10, lz - 0.03, lx + 0.03, gy + 0.30, lz + 0.03, "FurnDE_Timber")
    # slim top hinge bar (narrow strip along the board width, not a slab)
    cxm, czm = wx - fx * 0.15, wz - fz * 0.15
    _oriented_box(scene, cxm, czm, rx, rz, 0.44, 0.035, gy + 1.44, gy + 1.50, "DarkMetalFrameDE")
    # small A-frame footprint: 2 flat foot pads under legs
    return True


def add_cafe_terrace(scene, cx, cz, n_tables=3):
    """Cycle 5: CAFE AMTHOR terrace: paved concrete-block apron + bistro tables + chairs + low timber
    planter rail + striped cafe parasols over tables + branded CAFE AMTHOR chalkboard menu easel.
    Strictly grounded to fsb (off-asphalt). Returns count placed."""
    fsb = scene.fsb
    # --- 1) paved concrete-block paver apron under the terrace ---
    ax0, ax1, az0, az1 = cx - 2.15, cx + 1.95, cz - 6.95, cz + 3.65
    step = 1.62
    nx = int(math.ceil((ax1 - ax0) / step))
    nz = int(math.ceil((az1 - az0) / step))
    node = {}

    def nidx(i, j):
        key_ = (i, j)
        if key_ in node:
            return node[key_]
        wx = min(ax1, ax0 + i * step)
        wz = min(az1, az0 + j * step)
        gy = _ground_max(fsb, wx, wz, 0.55) + 0.040
        idx = scene.mesh.add_vert(*scene.to_local(wx, gy, wz))
        node[key_] = idx
        return idx

    inv = 1.0 / 2.2
    apron = 0
    for i in range(nx):
        for j in range(nz):
            xa, xb = ax0 + i * step, min(ax1, ax0 + (i + 1) * step)
            za, zb = az0 + j * step, min(az1, az0 + (j + 1) * step)
            # skip cells touching GM_ASPHALT (pad 0.25 m) or the shop wall side (x < ax0 ok)
            if fsb.has_asphalt_pad(0.5 * (xa + xb), 0.5 * (za + zb), pad=0.30):
                continue
            if any(fsb.has_asphalt_pad(px, pz, pad=0.22) for px, pz in ((xa, za), (xb, za), (xb, zb), (xa, zb))):
                continue
            i00, i10, i11, i01 = nidx(i, j), nidx(i + 1, j), nidx(i + 1, j + 1), nidx(i, j + 1)
            l00, l10, l01 = scene.mesh.verts[i00], scene.mesh.verts[i10], scene.mesh.verts[i01]
            e1 = (l10[0] - l00[0], l10[1] - l00[1])
            e2 = (l01[0] - l00[0], l01[1] - l00[1])
            idxs = [i00, i10, i11, i01]
            uvs = [(xa * inv, za * inv), (xb * inv, za * inv), (xb * inv, zb * inv), (xa * inv, zb * inv)]
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                idxs = [i00, i01, i11, i10]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            _emit_fan_cell(scene, fsb, [i00, i10, i11, i01], uvs, 0.5 * (xa + xb), 0.5 * (za + zb),
                           _make_klin_paver_mat(scene, dark=False), inv, 0.038,
                           flip=(e1[0] * e2[1] - e1[1] * e2[0] >= 0.0))
            apron += 1
    # --- 2) bistro tables + chairs ---
    placed = 0
    offsets = [(0.0, 0.0), (0.0, -4.2), (-1.2, -2.2), (0.2, -5.5)]
    for ti in range(min(n_tables, len(offsets))):
        tx = cx + offsets[ti][0]
        tz = cz + offsets[ti][1]
        bad = False
        for k in range(12):
            a = k * math.pi / 6.0
            if scene.is_asphalt(tx + 0.62 * math.cos(a), tz + 0.62 * math.sin(a)):
                bad = True
                break
        if bad or scene.is_asphalt(tx, tz):
            continue
        gy = float(fsb.surface_y(tx, tz, mode="max_ground"))
        # pedestal bistro table: slender column + octagonal timber top
        add_cyl_world(scene, tx, tz, gy - 0.12, gy + 0.70, 0.045, "DarkMetalFrameDE", segs=5, cap_top=False)
        add_cyl_world(scene, tx, tz, gy + 0.68, gy + 0.725, 0.36, "FurnDE_Timber", segs=8, cap_top=True)
        for sgn in (-1.0, 1.0):
            chx = tx + 0.66 * sgn
            chz = tz + 0.10 * sgn
            # chair seat + backrest + 2 side U-legs (skip_bottom saves verts)
            add_world_box(scene, chx - 0.21, gy + 0.43, chz - 0.21, chx + 0.21, gy + 0.475, chz + 0.21, "FurnDE_Timber")
            add_world_box(scene, chx - 0.21, gy - 0.12, chz - 0.19, chx - 0.165, gy + 0.43, chz + 0.19, "DarkMetalFrameDE", skip_bottom=True)
            add_world_box(scene, chx + 0.165, gy - 0.12, chz - 0.19, chx + 0.21, gy + 0.43, chz + 0.19, "DarkMetalFrameDE", skip_bottom=True)
            bx = chx + 0.20 * sgn
            add_world_box(scene, bx - 0.025, gy + 0.475, chz - 0.20, bx + 0.025, gy + 0.91, chz + 0.20, "DarkMetalFrameDE")
            _ = bx
        placed += 1
    # --- 3) striped parasols over the first two tables ---
    for pi, off in enumerate(((0.0, 0.0), (0.0, -4.2))):
        px, pz = cx + off[0], cz + off[1]
        if scene.is_asphalt(px, pz):
            continue
        try:
            gy_p = float(fsb.surface_y(px, pz, mode="max_ground"))
            _add_cafe_parasol(scene, px, pz, gy_p, r=1.55, h=2.42, alt=pi)
        except Exception as _ep:
            print("parasol warn:", _ep)
    # --- 4) branded CAFE AMTHOR chalkboard menu easel near the street edge ---
    try:
        _add_cafe_menu_easel(scene, cx + 1.42, cz + 1.75, yaw_deg=68.0)
    except Exception as _em:
        print("easel warn:", _em)
    # --- 5) low timber planter edge along outer terrace + sage shrub caps ---
    for ux2, uz2 in ((0.95, 0.4), (0.95, -1.2), (0.95, -2.8), (0.95, -4.4), (0.95, -5.8)):
        px, pz = cx + ux2, cz + uz2
        if scene.is_asphalt(px, pz):
            continue
        bad = False
        for sx in (-0.24, 0.24):
            for sz in (-0.22, 0.22):
                if scene.is_asphalt(px + sx, pz + sz):
                    bad = True
        gy = float(fsb.surface_y(px, pz, mode="max_ground"))
        add_world_box(scene, px - 0.22, gy - 0.18, pz - 0.20, px + 0.22, gy + 0.46, pz + 0.20, "FurnDE_Timber", skip_bottom=False)
        add_cyl_world(scene, px, pz, gy + 0.46, gy + 0.68, 0.16, "PlasterSageDE", segs=6, cap_top=True)
    if apron:
        print(f"  [cafe terrace] paver apron quads={apron}")
    return placed


def add_shop_display_stand(scene, wx, wz, yaw_deg=0.0, style="produce", accent=(196, 154, 46)):
    """Cycle 4 sidewalk shop display: taller 2-tier timber table with colored crates/goods,
    chalkboard slate, or bakery rack with parasol + hanging pretzel sign; ~90 verts each.
    Strictly off-asphalt. Returns True if placed."""
    if scene.is_asphalt(wx, wz):
        return False
    for k in range(8):
        ang = k * math.pi / 4.0
        if scene.is_asphalt(wx + 0.60 * math.cos(ang), wz + 0.60 * math.sin(ang)):
            return False
    gy = min(float(scene.fsb.surface_y(wx + 0.45 * math.cos(k * math.pi / 3.0), wz + 0.45 * math.sin(k * math.pi / 3.0), mode="max_ground"))
             for k in range(6)) - 0.03
    rad = math.radians(yaw_deg)
    fx, fz = math.cos(rad), -math.sin(rad)
    rx, rz = math.sin(rad), math.cos(rad)

    def qbox(cx_, cy_, cz_, hx, hy, hz, mat):
        cs = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    cs.append((cx_ + rx * sx * hx + fx * sy * hy, cy_ + sz * hz, cz_ + rz * sx * hx + fz * sy * hy))
        def V(sx, sy, sz):
            return cs[((sx + 1) // 2) * 4 + ((sy + 1) // 2) * 2 + ((sz + 1) // 2)]
        for n, quad in (
            ((fx, 0, fz), (V(-1, 1, -1), V(1, 1, -1), V(1, 1, 1), V(-1, 1, 1))),
            ((-fx, 0, -fz), (V(-1, -1, -1), V(1, -1, -1), V(1, -1, 1), V(-1, -1, 1))),
            ((rx, 0, rz), (V(1, -1, -1), V(1, 1, -1), V(1, 1, 1), V(1, -1, 1))),
            ((-rx, 0, -rz), (V(-1, -1, -1), V(-1, 1, -1), V(-1, 1, 1), V(-1, -1, 1))),
            ((0, 1, 0), (V(-1, -1, 1), V(1, -1, 1), V(1, 1, 1), V(-1, 1, 1))),
            ((0, -1, 0), (V(-1, -1, -1), V(1, -1, -1), V(1, 1, -1), V(-1, 1, -1))),
        ):
            emit_world_poly(scene, list(quad), mat, out_w=n)

    if style == "produce":
        # slanted 2-tier produce display cart with stacked crates & bold red/white umbrella
        qbox(wx, gy + 0.30, wz, 0.80, 0.40, 0.34, "FurnDE_Timber")
        qbox(wx, gy + 0.64, wz, 0.86, 0.48, 0.06, "FurnDE_Timber")
        # crate boxes with colored produce tops
        for i, c_off in enumerate((-0.48, 0.0, 0.48)):
            cxp = wx + rx * c_off
            czp = wz + rz * c_off
            qbox(cxp, gy + 0.78, czp, 0.20, 0.20, 0.14, "BrickSandSolidDE")
            gmat = ("ShopDisplayGoodsDE", "BrickRedSolidDE", "ShopDisplayGoodsDE")[i % 3]
            qbox(cxp, gy + 0.94, czp, 0.18, 0.18, 0.10, gmat)
        # second upper tilted shelf with melons/crates
        qbox(wx, gy + 1.14, wz, 0.72, 0.28, 0.06, "FurnDE_Timber")
        for c_off in (-0.34, 0.20):
            qbox(wx + rx * c_off, gy + 1.30, wz + rz * c_off, 0.20, 0.18, 0.14,
                 "ShopDisplayGoodsDE" if c_off < 0 else "RedSteelDE")
        # umbrella canopy (octagonal approximated square) + pole
        qbox(wx, gy + 2.34, wz, 1.10, 0.64, 0.045, "RedSteelDE")
        qbox(wx, gy + 2.28, wz, 1.06, 0.60, 0.035, "WhiteFrameDE")
        add_cyl_world(scene, wx, wz, gy - 0.25, gy + 2.32, 0.035, "GalvSteelDE", segs=6, cap_top=True)
    elif style == "chalkboard":
        # A-frame menu board + flower bucket + newspaper stack
        qbox(wx, gy + 0.62, wz, 0.48, 0.10, 0.66, "FurnDE_Timber")
        qbox(wx + fx * 0.03, gy + 1.08, wz + fz * 0.03, 0.40, 0.03, 0.25, "ChalkboardSlateDE")
        qbox(wx + rx * 0.68, gy + 0.26, wz + rz * 0.68, 0.22, 0.22, 0.26, "FurnDE_AnthraciteSteel")
        qbox(wx + rx * 0.68, gy + 0.64, wz + rz * 0.68, 0.28, 0.28, 0.14, "ShopDisplayGoodsDE")
        qbox(wx - rx * 0.66, gy + 0.22, wz - rz * 0.66, 0.25, 0.18, 0.28, "WhiteFrameDE")
    else:
        # bakery crate rack + bread boxes + striped parasol + hanging sign pole
        qbox(wx, gy + 0.32, wz, 0.62, 0.42, 0.36, "FurnDE_Timber")
        qbox(wx, gy + 0.72, wz, 0.56, 0.34, 0.10, "BrickSandSolidDE")
        qbox(wx, gy + 0.96, wz, 0.48, 0.26, 0.10, "FurnDE_Timber")
        # stacked pretzel/bread crates
        for c_off in (-0.34, 0.30):
            qbox(wx + rx * c_off, gy + 0.80, wz + rz * c_off, 0.22, 0.20, 0.18, "BrickSandSolidDE")
        qbox(wx, gy + 2.02, wz, 0.98, 0.56, 0.05, "BrickRedSolidDE")
        qbox(wx, gy + 1.96, wz, 0.94, 0.52, 0.035, "WhiteFrameDE")
        add_cyl_world(scene, wx, wz, gy - 0.25, gy + 2.00, 0.035, "GalvSteelDE", segs=6, cap_top=True)
        # hanging little sign board
        qbox(wx + fx * 0.42, gy + 1.55, wz + fz * 0.42, 0.03, 0.03, 0.28, "GalvSteelDE")
        qbox(wx + fx * 0.42, gy + 1.86, wz + fz * 0.42, 0.32, 0.04, 0.17, "DarkMetalFrameDE")
    return True


def build_window_list(rec, level):
    """Return list of (fr, uc, wy0, ww, wh, style) plus (door_face_or_None, chimney_bool)."""
    bh = rec["bh"]
    area = rec["area"]
    floors = rec["floors"]
    fh = rec["floor_h"]
    idx = rec["idx"]
    shop_edge = rec["shop_edge"]
    wins = []
    if floors < 1:
        return wins, None, False
    fl_top = bh.eave_y - bh.plinth_top_y
    if fl_top < 2.1:
        return wins, None, False
    edges = [(int(k), fr) for k, fr in bh.faces.items() if str(k).isdigit()]
    edges.sort(key=lambda t: -t[1]["L"])
    if not edges:
        return wins, None, False
    main_i, main_fr = edges[0]
    sec_i, sec_fr = (edges[1] if len(edges) > 1 else (None, None))
    Lm = main_fr["L"]
    if Lm < 4.5:
        return wins, None, False

    def add_face_windows(fr, face_i, bays, fl_count, style):
        L = fr["L"]
        if L < 4.5 or fl_count < 1:
            return
        u_off = 1.05
        usable = max(1.0, L - 2.1)
        bays = max(1, min(bays, int(usable / 1.8)))
        bay_w = usable / bays
        ww = min(1.38, bay_w * 0.46)
        wh = min(1.38, max(0.82, fh - 1.18))
        start_fl = 1 if (face_i == shop_edge) else 0
        if fl_count <= start_fl:
            return
        for fl in range(start_fl, fl_count):
            fl_y0 = bh.plinth_top_y + fl * fh
            wy0 = fl_y0 + 0.92
            if wy0 + wh > bh.eave_y - 0.22:
                wy0 = max(fl_y0 + 0.35, bh.eave_y - 0.22 - wh)
            for b in range(bays):
                uc = u_off + bay_w * (b + 0.5)
                wins.append((fr, uc, wy0, ww, wh, style))

    # Cycle 2: every face with enough length gets windows (4-sided!), main + secondary full height
    styles = ("framed", "casement", "framed") if idx % 2 == 0 else ("casement", "casement", "simple")
    if level >= 3:  # rich: full 4-sided white-framed windows on all 4 walls
        bays_m = 3 if (Lm >= 12.5 and area >= 150.0) else (2 if Lm >= 8.0 else 1)
        add_face_windows(main_fr, main_i, bays_m, min(floors, 5), "framed")
        for ei, efr in edges[1:]:
            if efr["L"] >= 4.5:
                bays = 2 if (efr["L"] >= 9.5 and area >= 140.0) else 1
                add_face_windows(efr, ei, bays, min(floors, 4), styles[1])
        door = sec_fr if (sec_fr is not None and sec_i != shop_edge and sec_fr["L"] >= 4.5) else None
        chimney = rec["roof"] in ("gable", "hip") and area < 900.0
    elif level >= 2:
        bays_m = 2 if (Lm >= 9.5 and area >= 110.0) else 1
        add_face_windows(main_fr, main_i, bays_m, min(floors, 4), styles[0])
        # secondary + remaining faces at least 2 floors
        for ei, efr in edges[1:]:
            if efr["L"] >= 4.8:
                bays = 2 if (efr["L"] >= 10.0 and area >= 150.0) else 1
                add_face_windows(efr, ei, bays, min(floors, 3 if area >= 160.0 else 2), styles[1])
        door = sec_fr if (sec_fr is not None and sec_i != shop_edge and sec_fr["L"] >= 4.5) else None
        chimney = rec["roof"] in ("gable", "hip") and area < 900.0
    elif level >= 1:
        bays_m = 2 if (Lm >= 11.0 and area >= 160.0) else 1
        add_face_windows(main_fr, main_i, bays_m, min(floors, 3), styles[1])
        for ei, efr in edges[1:]:
            if efr["L"] >= 6.5:
                add_face_windows(efr, ei, 1, min(floors, 2), "simple")
        door = sec_fr if (sec_fr is not None and sec_i != shop_edge and sec_fr["L"] >= 5.0) else None
        chimney = rec["roof"] in ("gable", "hip") and area < 650.0
    else:
        bays_m = 2 if (Lm >= 12.0 and area >= 140.0) else 1
        add_face_windows(main_fr, main_i, bays_m, min(floors, 2), "simple")
        for ei, efr in edges[1:]:
            if efr["L"] >= 7.0:
                add_face_windows(efr, ei, 1, 1, "simple")
        door = None
        chimney = rec["roof"] in ("gable", "hip") and area < 500.0
    return wins, door, chimney


def plan_cost(wins, door, chimney, extras=None):
    c = sum(WIN_COST[w[5]] for w in wins)
    if door is not None:
        c += 8
    if chimney:
        c += 16
    if extras:
        c += extras
    return c


def apply_windows(scene, rec, wins, door, chimney, frame_mat):
    bh = rec["bh"]
    for (fr, uc, wy0, ww, wh, style) in wins:
        try:
            emit_fast_window(scene, fr, uc, wy0, ww, wh, frame_mat, style=style)
        except Exception:
            pass
    if door is not None:
        try:
            fr = door
            uc = max(0.9, fr["L"] * 0.24)
            ww, wh = 1.14, 2.22
            y0 = bh.plinth_top_y + 0.02
            u0, u1 = uc - ww * 0.5, uc + ww * 0.5
            ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
            p0x, p0z = fr["p0"]

            def dq(ua, ub, ya, yb, d, mat):
                pa = scene.to_local(p0x + ux * ua + nx * d, ya, p0z + uz * ua + nz * d)
                pb = scene.to_local(p0x + ux * ub + nx * d, ya, p0z + uz * ub + nz * d)
                pc = scene.to_local(p0x + ux * ub + nx * d, yb, p0z + uz * ub + nz * d)
                pd = scene.to_local(p0x + ux * ua + nx * d, yb, p0z + uz * ua + nz * d)
                e1 = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
                e2 = (pd[0] - pa[0], pd[1] - pa[1], pd[2] - pa[2])
                cnx = e1[1] * e2[2] - e1[2] * e2[1]
                cny = e1[2] * e2[0] - e1[0] * e2[2]
                pts = (pa, pb, pc, pd) if (cnx * nx + cny * (-nz) >= 0.0) else (pb, pa, pd, pc)
                idxs = [scene.mesh.add_vert(*p) for p in pts]
                scene.mesh.add_face(idxs, mat, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            dq(u0 - 0.07, u1 + 0.07, y0, y0 + wh + 0.09, 0.035, "WhiteFrameDE")
            dq(u0, u1, y0, y0 + wh, 0.055, "DarkMetalFrameDE")
        except Exception:
            pass
    if chimney:
        try:
            cx, cz = rec["cx"], rec["cz"]
            ry = bh.eave_y + bh.roof_h
            hs = 0.30
            # offset chimney from ridge for realism
            ox = (0.28 if rec["idx"] % 2 == 0 else -0.30) * min(3.0, bh.faces["0"]["L"] * 0.18)
            oz = (0.10 if rec["idx"] % 3 == 0 else -0.10) * min(2.0, bh.faces["1"]["L"] * 0.12)
            add_world_box(scene, cx + ox - hs, bh.eave_y + bh.roof_h * 0.22, cz + oz - hs,
                          cx + ox + hs, ry + 0.58, cz + oz + hs, "BrickChimneyDE")
            # cap
            add_world_box(scene, cx + ox - hs - 0.06, ry + 0.58, cz + oz - hs - 0.06,
                          cx + ox + hs + 0.06, ry + 0.70, cz + oz + hs + 0.06, "ConcreteLightDE")
        except Exception:
            pass


def add_roof_dormer(scene, rec, face_i, u_frac=0.5):
    """Pitched-gable dormer (triangle gable front + two sloping roof planes + window + cheeks)
    on the main roof slope of a gable/hipped house. Cycle 3 upgrade from shed slab."""
    try:
        bh = rec["bh"]
        if rec["roof"] not in ("gable", "hip") or rec["area"] > 360.0 or rec["floors"] < 2:
            return False
        fr = bh.faces["0"]
        L = fr["L"]
        if L < 7.5 or bh.roof_h < 1.9:
            return False
        u = L * u_frac
        px, pz = fr["p0"]
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        d_in = -0.95
        cx = px + ux * u + nx * d_in
        cz = pz + uz * u + nz * d_in
        y_eave = bh.eave_y
        y_roof = y_eave + bh.roof_h * 0.48
        hw, hd = 0.80, 0.86
        y_bot = y_eave + 0.14
        eave_h = 1.05          # side wall height to dormer eaves
        gable_h = 0.72         # ridge rise above dormer eaves
        y_ev = y_bot + eave_h
        y_rd = y_ev + gable_h
        # Front facade rectangle coords at outer face (cx + nx*hd)
        fx = cx + nx * hd
        fz = cz + nz * hd
        p_bl = (fx - ux * hw, y_bot, fz - uz * hw)
        p_br = (fx + ux * hw, y_bot, fz + uz * hw)
        p_er = (fx + ux * hw, y_ev, fz + uz * hw)
        p_el = (fx - ux * hw, y_ev, fz - uz * hw)
        p_ap = (fx, y_rd, fz)
        # Front wall + triangular gable
        emit_world_poly(scene, [p_bl, p_br, p_er, p_el], bh.wall_mat, out_w=(nx, 0.0, nz))
        emit_world_poly(scene, [p_el, p_er, p_ap], bh.wall_mat, out_w=(nx, 0.0, nz))
        # Small centered window (dark glass + white trim)
        emit_world_poly(scene, [
            (fx - ux * 0.42 + nx * 0.025, y_bot + 0.22, fz - uz * 0.42 + nz * 0.025),
            (fx + ux * 0.42 + nx * 0.025, y_bot + 0.22, fz + uz * 0.42 + nz * 0.025),
            (fx + ux * 0.42 + nx * 0.025, y_bot + 0.88, fz + uz * 0.42 + nz * 0.025),
            (fx - ux * 0.42 + nx * 0.025, y_bot + 0.88, fz - uz * 0.42 + nz * 0.025),
        ], "THA7WindowAtlasDE", out_w=(nx, 0.0, nz))
        emit_world_poly(scene, [
            (fx - ux * 0.05 + nx * 0.032, y_bot + 0.22, fz - uz * 0.05 + nz * 0.032),
            (fx + ux * 0.05 + nx * 0.032, y_bot + 0.22, fz + uz * 0.05 + nz * 0.032),
            (fx + ux * 0.05 + nx * 0.032, y_bot + 0.88, fz + uz * 0.05 + nz * 0.032),
            (fx - ux * 0.05 + nx * 0.032, y_bot + 0.88, fz - uz * 0.05 + nz * 0.032),
        ], "WhiteFrameDE", out_w=(nx, 0.0, nz))
        # Two sloping dormer roof planes (eaves at p_el / p_er, ridge at front apex to back)
        p_bl_b = (cx - ux * hw - nx * 1.15, y_bot, cz - uz * hw - nz * 1.15)
        p_br_b = (cx + ux * hw - nx * 1.15, y_bot, cz + uz * hw - nz * 1.15)
        p_rd_b = (cx - nx * 1.15, min(y_rd, y_roof + 0.25), cz - nz * 1.15)
        # left slope (outward toward -u)
        emit_world_poly(scene, [p_el, p_ap, p_rd_b, (p_bl_b[0], y_ev, p_bl_b[2])], bh.roof_mat,
                        out_w=(-ux * 0.7, 1.0, -uz * 0.7))
        # right slope (outward toward +u)
        emit_world_poly(scene, [p_er, p_ap, p_rd_b, (p_br_b[0], y_ev, p_br_b[2])], bh.roof_mat,
                        out_w=(ux * 0.7, 1.0, uz * 0.7))
        # Side cheek walls from barge eaves down to roof
        emit_world_poly(scene, [p_bl, p_el, (p_bl_b[0], y_ev, p_bl_b[2]), p_bl_b], bh.wall_mat, out_w=(-ux, 0.0, -uz))
        emit_world_poly(scene, [p_br, p_er, (p_br_b[0], y_ev, p_br_b[2]), p_br_b], bh.wall_mat, out_w=(ux, 0.0, uz))
        # Barge trim on front gable + tiny finial
        emit_world_poly(scene, [p_el, p_er, p_ap], "WhiteFrameDE", out_w=(nx, 0.1, nz))
        return True
    except Exception:
        return False


def add_balcony_custom(scene, rec, face_i="0", bay_u=0.5, floors=None):
    """Lightweight metal-railing balcony stack (slab + underside + 3-rail front + corner posts).
    Cycle 3: also used on mid-rise 10.7 m apartment rows."""
    try:
        bh = rec["bh"]
        fr = bh.faces[str(face_i)]
        L = fr["L"]
        if L < 4.0:
            return False
        fh = rec["floor_h"]
        if floors is None:
            floors = list(range(1, min(rec["floors"], 5)))
            if rec["floors"] >= 4:
                floors = list(range(1, rec["floors"] - 1))
        u = L * bay_u
        bw = min(2.3, max(1.6, L * 0.28))
        depth = 1.02
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        px, pz = fr["p0"]
        for fl in floors:
            if fl >= rec["floors"] or fl < 1:
                continue
            yb = bh.plinth_top_y + fl * fh + 0.10
            c0 = (px + ux * (u - bw * 0.5), yb, pz + uz * (u - bw * 0.5))
            c1 = (px + ux * (u + bw * 0.5), yb, pz + uz * (u + bw * 0.5))
            c2 = (px + ux * (u + bw * 0.5) + nx * depth, yb, pz + uz * (u + bw * 0.5) + nz * depth)
            c3 = (px + ux * (u - bw * 0.5) + nx * depth, yb, pz + uz * (u - bw * 0.5) + nz * depth)
            emit_world_poly(scene, [c0, c1, c2, c3], "ConcreteLightDE", force_up=True)
            emit_world_poly(scene, [c0, c3, c2, c1], "ConcreteLightDE", out_w=(0.0, -1.0, 0.0))
            rh = 1.0
            # Solid lower parapet band + top steel rail
            emit_world_poly(scene, [(c3[0], yb + 0.10, c3[2]), (c2[0], yb + 0.10, c2[2]),
                                    (c2[0], yb + 0.34, c2[2]), (c3[0], yb + 0.34, c3[2])],
                            "ConcreteLightDE", out_w=(nx, 0.0, nz))
            for ry in (yb + 0.62, yb + rh):
                emit_world_poly(scene, [(c3[0], ry, c3[2]), (c2[0], ry, c2[2]),
                                        (c2[0], ry + 0.06, c2[2]), (c3[0], ry + 0.06, c3[2])],
                                "DarkMetalFrameDE", out_w=(nx, 0.0, nz))
            # side rails + corner posts
            for (ca, cb, sdx, sdz) in ((c0, c3, -ux, -uz), (c1, c2, ux, uz)):
                tc_a = (ca[0], yb + rh, ca[2])
                tc_b = (cb[0], yb + rh, cb[2])
                emit_world_poly(scene, [ca, tc_a, tc_b, cb], "DarkMetalFrameDE", out_w=(sdx, 0.0, sdz))
            for cc in (c3, c2):
                add_cyl_world(scene, cc[0], cc[2], yb, yb + rh, 0.035, "DarkMetalFrameDE", segs=4, cap_top=True, cap_bottom=False)
        return True
    except Exception:
        return False


def _oriented_box(scene, wx, wz, ax, az, hx, hz, y0, y1, mat, skip_bottom=False, uv_scale=2.0):
    """World-space oriented box centered at (wx, wz) with local axes (ax,az) and perpendicular."""
    px, pz = -az, ax   # perpendicular (right-hand in XZ)

    def P(sx, sz, y):
        return (wx + ax * sx * hx + px * sz * hz, y, wz + az * sx * hx + pz * sz * hz)

    # top / bottom
    emit_world_poly(scene, [P(-1, -1, y1), P(1, -1, y1), P(1, 1, y1), P(-1, 1, y1)], mat, force_up=True, uv_scale=uv_scale)
    if not skip_bottom:
        emit_world_poly(scene, [P(-1, -1, y0), P(1, -1, y0), P(1, 1, y0), P(-1, 1, y0)], mat, out_w=(0.0, -1.0, 0.0), uv_scale=uv_scale)
    # +-u sides
    emit_world_poly(scene, [P(1, -1, y0), P(1, 1, y0), P(1, 1, y1), P(1, -1, y1)], mat, out_w=(ax, 0.0, az), uv_scale=uv_scale)
    emit_world_poly(scene, [P(-1, -1, y0), P(-1, 1, y0), P(-1, 1, y1), P(-1, -1, y1)], mat, out_w=(-ax, 0.0, -az), uv_scale=uv_scale)
    # +-v sides
    emit_world_poly(scene, [P(-1, 1, y0), P(1, 1, y0), P(1, 1, y1), P(-1, 1, y1)], mat, out_w=(px, 0.0, pz), uv_scale=uv_scale)
    emit_world_poly(scene, [P(-1, -1, y0), P(1, -1, y0), P(1, -1, y1), P(-1, -1, y1)], mat, out_w=(-px, 0.0, -pz), uv_scale=uv_scale)


def _fbox_out(side_scene, fr, u0, u1, y0, y1, d0, d1, mat, face_out=True):
    """Compact 5-face facade box (skip back face at d0): 20 verts instead of 24/28."""
    _mk_emit_face_box(side_scene, fr, u0, u1, y0, y1, d0, d1, mat)


def _add_klin_roof_clutter(scene, rec):
    """Cycle 4 varied Klinikum roof plant: intake towers, louvered mechanical screens, HVAC boxes.
    Compact oriented-box towers + cap + louver strip quads (~75-115 verts/wing)."""
    try:
        bh = rec["bh"]
        cx, cz = rec["cx"], rec["cz"]
        top_y = bh.eave_y + bh.roof_h          # parapet top
        deck_y = bh.eave_y + 0.16
        style = str(rec.get("klin_roof") or "mech_box")
        f0, f1 = bh.faces["0"], bh.faces["1"]
        if f0["L"] >= f1["L"]:
            ax, az, L = f0["ux"], f0["uz"], f0["L"]
        else:
            ax, az, L = f1["ux"], f1["uz"], f1["L"]
        px, pz = -az, ax

        def louver_box(wx, wz, hx, hz, h, mat="RoofVentDE", cap="GalvSteelDE", louver=True):
            _oriented_box(scene, wx, wz, ax, az, hx, hz, deck_y - 0.10, top_y - 0.30 + h, mat)
            y_cap = top_y - 0.30 + h
            if cap:
                _oriented_box(scene, wx, wz, ax, az, hx + 0.10, hz + 0.10, y_cap, y_cap + 0.10, cap, skip_bottom=True)
            if louver:
                # one dark louver band quad on each of the two long sides
                for sgn in (1.0, -1.0):
                    nx2, nz2 = ax * sgn, az * sgn
                    c2x = wx + nx2 * (hx + 0.012)
                    c2z = wz + nz2 * (hx + 0.012)
                    yl = deck_y + 0.28
                    yh_ = min(y_cap - 0.08, yl + max(0.42, h * 0.52))
                    if yh_ - yl < 0.18:
                        continue
                    emit_world_poly(scene, [
                        (c2x - px * hz * 0.82, yl, c2z - pz * hz * 0.82),
                        (c2x + px * hz * 0.82, yl, c2z + pz * hz * 0.82),
                        (c2x + px * hz * 0.82, yh_, c2z + pz * hz * 0.82),
                        (c2x - px * hz * 0.82, yh_, c2z - pz * hz * 0.82),
                    ], "LouverSlateDE", out_w=(nx2, 0.0, nz2))

        if style == "intake":
            louver_box(cx, cz, 1.30, 1.10, 1.55)
            if L >= 12.0:
                sx_ = cx - ax * min(3.0, L * 0.22)
                sz_ = cz - az * min(3.0, L * 0.22)
                add_cyl_world(scene, sx_, sz_, deck_y - 0.12, top_y + 0.85, 0.36, "GalvSteelDE", segs=6, cap_top=True)
        elif style == "intake_twin":
            off = min(L * 0.24, 4.6)
            louver_box(cx - ax * off, cz - az * off, 1.18, 1.02, 1.45)
            if L >= 14.0:
                louver_box(cx + ax * off, cz + az * off, 1.00, 1.02, 1.72, mat="ConcreteLightDE", louver=False)
            else:
                _oriented_box(scene, cx + ax * off, cz + az * off, ax, az, 1.00, 1.02,
                              deck_y - 0.10, top_y - 0.30 + 1.72, "ConcreteLightDE")
        elif style == "louver":
            louver_box(cx, cz, min(L * 0.22, 4.2), 1.12, 1.20, mat="ConcreteLightDE")
            if L >= 12.0:
                louver_box(cx + ax * min(L * 0.28, 4.8) + px * 1.5, cz + az * min(L * 0.28, 4.8) + pz * 1.5,
                           0.92, 0.72, 1.50, louver=False)
        else:
            louver_box(cx - ax * min(L * 0.16, 2.2), cz - az * min(L * 0.16, 2.2), 1.10, 0.92, 1.02)
            if L >= 9.0:
                _oriented_box(scene, cx + ax * min(L * 0.18, 2.4) + px * 1.6, cz + az * min(L * 0.18, 2.4) + pz * 1.6,
                              ax, az, 0.95, 0.76, deck_y - 0.10, top_y - 0.30 + 1.38, "ConcreteLightDE")
        # compact roof stair bulkhead on the longest wings
        if L >= 20.0 and style in ("intake_twin", "louver"):
            ox2 = -min(L * 0.30, 6.0)
            _oriented_box(scene, cx + ax * ox2, cz + az * ox2, ax, az, 1.45, 1.05,
                          deck_y - 0.12, top_y + 0.55, "ConcreteLightDE")
        # --- Cycle 5: bold roof identity: helipad disc with white H on wing06 (seed 47) ---
        if int(rec.get("klin_seed") or -1) == 47:
            hp_x = cx - ax * 1.8
            hp_z = cz - az * 1.8
            hp_y = deck_y + 0.03
            add_cyl_world(scene, hp_x, hp_z, deck_y - 0.06, hp_y, 4.55, "HelipadDeckDE", segs=24, cap_top=True)
            add_cyl_world(scene, hp_x, hp_z, hp_y - 0.004, hp_y + 0.024, 4.25, "WhiteFrameDE", segs=24, cap_top=True)
            add_cyl_world(scene, hp_x, hp_z, hp_y, hp_y + 0.040, 3.92, "HelipadDeckDE", segs=24, cap_top=True)
            hy0, hy1 = hp_y + 0.040, hp_y + 0.076
            for sgn in (-1.0, 1.0):
                _oriented_box(scene, hp_x + ax * sgn * 1.02, hp_z + az * sgn * 1.02, ax, az,
                              0.27, 1.68, hy0, hy1, "WhiteFrameDE", skip_bottom=True)
            _oriented_box(scene, hp_x, hp_z, ax, az, 0.95, 0.27, hy0, hy1, "WhiteFrameDE", skip_bottom=True)
        # --- Cycle 6: second roof sign on wing10 (seed 50) facing the main campus road (+u) ---
        if int(rec.get("klin_seed") or -1) == 50:
            # wing10: u 25..34, v 84.2..99.2. Place sign centred v=91.7 on +u edge u=34.0
            v_mid = 91.7
            sx2 = 8182.0 + KLIN_S * (34.0 + v_mid)
            sz2 = -8715.0 + KLIN_S * (v_mid - 34.0)
            ux2, uz2 = KLIN_S, -KLIN_S       # +u direction
            vx2, vz2 = KLIN_S, KLIN_S        # +v along the parapet
            bcx2 = sx2 + ux2 * 0.26
            bcz2 = sz2 + uz2 * 0.26
            _oriented_box(scene, bcx2, bcz2, vx2, vz2, 4.45, 0.20, top_y + 0.16, top_y + 1.62, "DarkMetalFrameDE")
            sign2 = _make_crisp_sign_mat(scene, "NOTAUFNAHME", (170, 26, 24), (248, 246, 240))
            yb2, yt2 = top_y + 0.26, top_y + 1.52
            dd2 = 0.225
            # from viewer looking at +u face (facing NE), viewer-left is +v
            p0 = (sx2 + vx2 * 4.25 + ux2 * (0.26 + dd2), yb2, sz2 + vz2 * 4.25 + uz2 * (0.26 + dd2))
            p1 = (sx2 - vx2 * 4.25 + ux2 * (0.26 + dd2), yb2, sz2 - vz2 * 4.25 + uz2 * (0.26 + dd2))
            p2 = (sx2 - vx2 * 4.25 + ux2 * (0.26 + dd2), yt2, sz2 - vz2 * 4.25 + uz2 * (0.26 + dd2))
            p3 = (sx2 + vx2 * 4.25 + ux2 * (0.26 + dd2), yt2, sz2 + vz2 * 4.25 + uz2 * (0.26 + dd2))
            _emit_uv_quad_world(scene, [p0, p1, p2, p3], sign2, (ux2, 0.0, uz2))
            for upost in (-3.6, 0.0, 3.6):
                pxp = sx2 + vx2 * upost + ux2 * 0.20
                pzp = sz2 + vz2 * upost + uz2 * 0.20
                _oriented_box(scene, pxp, pzp, vx2, vz2, 0.09, 0.09, top_y - 0.05, top_y + 0.22, "GalvSteelDE")

        # --- Cycle 5: crisp parapet roof letters KLINIKUM KASSEL on wing07 (seed 48), facing courtyard -v ---
        if int(rec.get("klin_seed") or -1) == 48:
            u_mid = 18.5
            sx_ = 8182.0 + KLIN_S * (u_mid + 78.2)
            sz_ = -8715.0 + KLIN_S * (78.2 - u_mid)
            ux_, uz_ = KLIN_S, -KLIN_S
            vx_, vz_ = KLIN_S, KLIN_S
            bcx = sx_ - vx_ * 0.30
            bcz = sz_ - vz_ * 0.30
            _oriented_box(scene, bcx, bcz, ux_, uz_, 6.40, 0.22, top_y + 0.18, top_y + 1.86, "DarkMetalFrameDE")
            sign_key = _make_crisp_sign_mat(scene, "KLINIKUM KASSEL", (24, 64, 112), (245, 247, 250))
            yb, yt = top_y + 0.28, top_y + 1.76
            dd = 0.245
            # u=0 at viewer left (+u side when viewed from courtyard)
            p0 = (sx_ + ux_ * 6.15 - vx_ * (0.30 + dd), yb, sz_ + uz_ * 6.15 - vz_ * (0.30 + dd))
            p1 = (sx_ - ux_ * 6.15 - vx_ * (0.30 + dd), yb, sz_ - uz_ * 6.15 - vz_ * (0.30 + dd))
            p2 = (sx_ - ux_ * 6.15 - vx_ * (0.30 + dd), yt, sz_ - uz_ * 6.15 - vz_ * (0.30 + dd))
            p3 = (sx_ + ux_ * 6.15 - vx_ * (0.30 + dd), yt, sz_ + uz_ * 6.15 - vz_ * (0.30 + dd))
            _emit_uv_quad_world(scene, [p0, p1, p2, p3], sign_key, (-vx_, 0.0, -vz_))
            for upost in (-5.4, 0.0, 5.4):
                pxp = sx_ + ux_ * upost - vx_ * 0.22
                pzp = sz_ + uz_ * upost - vz_ * 0.22
                _oriented_box(scene, pxp, pzp, ux_, uz_, 0.10, 0.10, top_y - 0.05, top_y + 0.24, "GalvSteelDE")
    except Exception as _ex:
        print("klin roof warn:", _ex)


def add_klin_windows(scene, rec):
    """Cycle 4 articulated Klinikum facade (vertex-lean, ~550-750 verts/wing):
       horizontal concrete string course + roof cornice (flat relief quads), vertical duct/stair
       piers with dark recess slit, ribbon glazing with slim dark mullions + pale sills,
       dark spandrel bands, ground entry + red medical cross, varied roof plant. All 4 faces detailed."""
    bh = rec["bh"]
    if rec.get("klin_atrium"):
        add_klin_atrium_facade(scene, rec)
        return
    ribbon_key = _make_klin_ribbon_mat(scene)
    y_bot = bh.plinth_top_y
    fh = rec["floor_h"]
    nfl = rec["floors"]
    seed = int(rec.get("klin_seed") or rec.get("idx", 0))
    faces = [(int(k), fr) for k, fr in bh.faces.items() if str(k).isdigit()]
    for fi, fr in faces:
        L = fr["L"]
        if L < 4.0:
            continue
        # 1) horizontal concrete string courses: flat relief band quads at floor-slab lines
        for fl in range(1, nfl):
            ys = y_bot + fl * fh
            if ys > bh.eave_y - 0.30:
                continue
            _mk_emit_face_quad(scene, fr, 0.02, L - 0.02, ys - 0.11, ys + 0.11, 0.14, "ConcreteMidDE")
        # roof cornice band under parapet
        _mk_emit_face_quad(scene, fr, 0.0, L, bh.eave_y - 0.22, bh.eave_y + 0.04, 0.19, "ConcreteLightDE")
        _mk_emit_face_quad(scene, fr, 0.0, L, bh.eave_y - 0.30, bh.eave_y - 0.22, 0.15, "ConcreteMidDE")
        # dark base shadow line above plinth
        _mk_emit_face_quad(scene, fr, 0.0, L, y_bot + 0.0, y_bot + 0.30, 0.05, "ConcreteMidDE")
        # 2) vertical stair/duct piers (3D box on long face, flat relief strip on short)
        if L < 12.0:
            piers = [L * 0.5]
            pw = 0.56
        elif L < 24.0:
            piers = [L * 0.34, L * 0.66]
            pw = 0.64
        else:
            piers = [L * 0.28, L * 0.68]
            pw = 0.70
        for pu in piers:
            if L >= 12.0:
                _mk_emit_face_box(scene, fr, pu - pw * 0.5, pu + pw * 0.5, y_bot - 0.04, bh.eave_y + 0.0, 0.0, 0.25, "ConcreteMidDE")
                _mk_emit_face_quad(scene, fr, pu - 0.085, pu + 0.085, y_bot + 0.70, bh.eave_y - 0.46, 0.255,
                                   "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
            else:
                _mk_emit_face_quad(scene, fr, pu - pw * 0.5, pu + pw * 0.5, y_bot, bh.eave_y, 0.10, "ConcreteMidDE")
                _mk_emit_face_quad(scene, fr, pu - 0.08, pu + 0.08, y_bot + 0.70, bh.eave_y - 0.46, 0.105,
                                   "THA7WindowAtlasDE", uv_rect=(0.05, 0.05, 0.45, 0.95))
        # 3) Cycle 5 glazing: ground floor = recessed loggia arcade (dark reveal + lit panes +
        #    pale mullions + projecting slab), upper floors = lighter ribbon glazing with
        #    alternating sky / lit interior panes, crisper pale mullions + transom + pale sill.
        for fl in range(nfl):
            wy0 = y_bot + (0.95 if fl == 0 else fl * fh + 0.68)
            wh = min(1.30, fh - 1.18)
            if wy0 + wh > bh.eave_y - 0.34:
                continue
            u_edges = [0.46]
            for p in piers:
                u_edges.extend((p - pw * 0.5 - 0.20, p + pw * 0.5 + 0.20))
            u_edges.append(L - 0.46)
            spans = []
            for ei in range(0, len(u_edges) - 1, 2):
                sa, sb = u_edges[ei], u_edges[ei + 1]
                if sb - sa > 1.05:
                    spans.append((sa, sb))
            if fl == 0 and L >= 8.5:
                ly0 = y_bot + 0.34
                ly1 = min(y_bot + 2.44, bh.eave_y - 0.62, y_bot + fh - 0.24)
                if ly1 - ly0 >= 1.30:
                    for (sa, sb) in spans:
                        if sb - sa < 1.6:
                            continue
                        la, lb = sa + 0.14, sb - 0.14
                        # recessed loggia bay: dark reveal + lit glazing strip (texture panes)
                        _mk_emit_face_quad(scene, fr, la, lb, ly0, ly1, 0.075, "KlinLoggiaRecessDE")
                        _mk_emit_face_quad(scene, fr, la + 0.16, lb - 0.16, ly0 + 0.16, ly1 - 0.18, 0.09, ribbon_key,
                                           uv_rect=(0.0, 0.0, min(1.0, (lb - la - 0.32) / 49.6), 1.0))
                    # continuous projecting loggia slab (box) + pale lintel band (quad)
                    _mk_emit_face_box(scene, fr, spans[0][0] - 0.08, spans[-1][1] + 0.08, ly0 - 0.15, ly0, 0.0, 0.38, "ConcreteLightDE")
                    _mk_emit_face_quad(scene, fr, spans[0][0] - 0.08, spans[-1][1] + 0.08, ly1 - 0.02, ly1 + 0.12, 0.30, "ConcreteLightDE")
                continue
            # single ribbon strip per face/floor (texture carries pane divisions + lit panes + mullions;
            # 3D piers occlude it so ribbons appear to stop at every pier)
            sa_all, sb_all = spans[0][0], spans[-1][1]
            npn = max(2, int(round((sb_all - sa_all) / 1.55)))
            uow = min(1.0, npn / 32.0)
            uo = ((seed * 3 + fi * 5 + fl * 7) % 29) / 32.0
            uo = min(uo, 1.0 - uow)
            _mk_emit_face_quad(scene, fr, sa_all, sb_all, wy0, wy0 + wh, 0.05, ribbon_key,
                               uv_rect=(uo, 0.0, uo + uow, 1.0))
            # continuous pale sill strip + light header band
            _mk_emit_face_quad(scene, fr, sa_all, sb_all, wy0 - 0.085, wy0 - 0.01, 0.095, "KlinMullionPaleDE")
            _mk_emit_face_quad(scene, fr, sa_all, sb_all, wy0 + wh, wy0 + wh + 0.07, 0.075, "ConcreteLightDE")
            if fl >= 1:
                _mk_emit_face_quad(scene, fr, 0.55, L - 0.55, wy0 - 0.56, wy0 - 0.14, 0.04, "SpandrelPanelDE")
    # ground-floor entry door + red medical cross on longest face
    faces_sorted = sorted(faces, key=lambda t: -t[1]["L"])
    if faces_sorted:
        fi, fr = faces_sorted[0]
        L = fr["L"]
        if L > 8.0:
            uc = L * 0.5 if L < 15.0 else (L * 0.30 if seed % 2 == 0 else L * 0.70)
            dy0 = y_bot + 0.04
            dh = 2.22
            _mk_emit_face_quad(scene, fr, uc - 0.90, uc + 0.90, dy0, dy0 + dh, 0.11, "KlinGlassSkyDE")
            _mk_emit_face_quad(scene, fr, uc - 1.04, uc - 0.92, dy0, dy0 + dh + 0.08, 0.125, "KlinMullionPaleDE")
            _mk_emit_face_quad(scene, fr, uc + 0.92, uc + 1.04, dy0, dy0 + dh + 0.08, 0.125, "KlinMullionPaleDE")
            _mk_emit_face_quad(scene, fr, uc - 0.045, uc + 0.045, dy0, dy0 + dh, 0.12, "KlinMullionPaleDE")
            _mk_emit_face_box(scene, fr, uc - 1.16, uc + 1.16, dy0 + dh + 0.08, dy0 + dh + 0.21, 0.0, 0.70, "ConcreteLightDE")
            pu = uc + 1.66
            if pu + 0.26 < L - 0.5:
                cy = dy0 + dh + 0.50
                _mk_emit_face_quad(scene, fr, pu - 0.26, pu + 0.26, cy - 0.44, cy + 0.44, 0.10, "WhiteFrameDE")
                _mk_emit_face_quad(scene, fr, pu - 0.055, pu + 0.055, cy - 0.32, cy + 0.32, 0.105, "RedSteelDE")
                _mk_emit_face_quad(scene, fr, pu - 0.26, pu + 0.26, cy - 0.055, cy + 0.055, 0.105, "RedSteelDE")
    _add_klin_roof_clutter(scene, rec)


# ---------------------------------------------------------------------------
# Cycle 4 Klinikum glazed atrium bay (main entrance + campus focal point)
# ---------------------------------------------------------------------------

def add_klin_atrium_facade(scene, rec):
    """Glazed 2-storey glass atrium bay bridging wing6 to the campus courtyard.
    Compact curtain-wall grid + east entrance portal with projecting canopy/sign/steps (~900 verts)."""
    bh = rec["bh"]
    y_bot = bh.plinth_top_y
    y_top = bh.eave_y
    top_y = bh.eave_y + bh.roof_h
    ux, uz = KLIN_S, -KLIN_S     # +u axis (towards courtyard east)
    vx, vz = KLIN_S, KLIN_S      # +v axis (towards south-east)
    faces = [(int(k), fr) for k, fr in bh.faces.items() if str(k).isdigit()]
    east_face = None
    for fi, fr in faces:
        L = fr["L"]
        ndu = fr["nx"] * ux + fr["nz"] * uz
        if ndu < -0.6:
            continue
        # concrete upstand + head band
        _mk_emit_face_quad(scene, fr, 0.0, L, y_bot, y_bot + 0.52, 0.08, "ConcreteMidDE")
        _mk_emit_face_quad(scene, fr, 0.0, L, y_top - 0.32, y_top + 0.02, 0.10, "ConcreteLightDE")
        # glazing bands: ground storefront + mezzanine + clerestory; Cycle 5: per-bay panes with
        # lit interior / cool / sky reflections so the atrium curtain wall reads brightly
        bands = [(y_bot + 0.56, y_bot + 3.30), (y_bot + 3.56, y_bot + 6.28), (y_bot + 6.54, y_top - 0.40)]
        n_vb = max(2, int(round(L / 1.55)))
        for bi_, (yb0, yb1) in enumerate(bands):
            if yb1 > y_top - 0.35:
                continue
            for mi in range(n_vb):
                ua_ = 0.10 + (L - 0.20) * mi / float(n_vb)
                ub_ = 0.10 + (L - 0.20) * (mi + 1) / float(n_vb)
                hsh_ = (fi * 3 + mi * 5 + bi_ * 7) % 11
                if hsh_ in (2, 6, 9):
                    gm_ = "KlinGlassLitDE"
                elif hsh_ in (4, 10):
                    gm_ = "KlinGlassCoolDE"
                elif hsh_ in (0, 5):
                    gm_ = "KlinGlassSkyDE"
                else:
                    gm_ = "AtriumGlassDE"
                _mk_emit_face_quad(scene, fr, ua_ + 0.02, ub_ - 0.02, yb0 + 0.015, yb1 - 0.015, 0.05, gm_)
        # vertical white mullions every ~1.6 m (face-box every 2nd bay for 3D depth, quads between)
        n_v = max(2, int(round(L / 1.55)))
        for mi in range(n_v + 1):
            um = 0.08 + (L - 0.16) * mi / float(n_v)
            if mi % 2 == 0:
                _mk_emit_face_box(scene, fr, um - 0.055, um + 0.055, y_bot + 0.52, y_top - 0.32, 0.05, 0.13, "WhiteFrameDE")
            else:
                _mk_emit_face_quad(scene, fr, um - 0.055, um + 0.055, y_bot + 0.52, y_top - 0.32, 0.11, "WhiteFrameDE")
        # horizontal transoms at band edges (relief quads)
        for yb in (y_bot + 0.54, y_bot + 3.34, y_bot + 3.58, y_bot + 6.30, y_bot + 6.56, y_top - 0.36):
            _mk_emit_face_quad(scene, fr, 0.02, L - 0.02, yb - 0.065, yb + 0.065, 0.085, "WhiteFrameDE")
        if ndu > 0.6:
            east_face = (fi, fr)
    # --- Main entrance portal on +u east face ---
    if east_face is not None:
        fi, fr = east_face
        L = fr["L"]
        uc = L * 0.5
        door_w = min(L - 3.2, 5.2)
        su0, su1 = uc - door_w * 0.5, uc + door_w * 0.5
        dy0 = y_bot + 0.04
        dh = 2.98
        _mk_emit_face_quad(scene, fr, su0, su1, dy0, dy0 + dh, 0.055, "DarkMetalFrameDE")
        n_leaves = 6
        leaf_w = (su1 - su0) / float(n_leaves)
        for k in range(n_leaves):
            va = su0 + k * leaf_w + 0.045
            vb = su0 + (k + 1) * leaf_w - 0.045
            _mk_emit_face_quad(scene, fr, va, vb, dy0 + 0.05, dy0 + dh - 0.38, 0.085, "THA7WindowAtlasDE",
                               uv_rect=(0.05, 0.05, 0.45, 0.95))
            _mk_emit_face_quad(scene, fr, va - 0.032, va + 0.032, dy0, dy0 + dh - 0.30, 0.095, "WhiteFrameDE")
        _mk_emit_face_quad(scene, fr, su0 + 0.05, su1 - 0.05, dy0 + dh - 0.36, dy0 + dh - 0.04, 0.085, "THA7WindowAtlasDE",
                           uv_rect=(0.05, 0.05, 0.45, 0.95))
        _mk_emit_face_box(scene, fr, su0 - 0.12, su1 + 0.12, dy0 + dh - 0.04, dy0 + dh + 0.16, 0.0, 0.26, "ConcreteLightDE")
        # projecting entrance canopy (4.9 m deep)
        cy = dy0 + dh + 0.48
        p0x, p0z = fr["p0"]
        nx, nz = fr["nx"], fr["nz"]
        for ucol in (su0 + 0.35, su1 - 0.35):
            colx = p0x + fr["ux"] * ucol + nx * 4.45
            colz = p0z + fr["uz"] * ucol + nz * 4.45
            add_cyl_world(scene, colx, colz, y_bot - 0.8, cy, 0.13, "GalvSteelDE", segs=6, cap_top=True)
        _mk_emit_face_box(scene, fr, su0 - 0.40, su1 + 0.40, cy - 0.22, cy + 0.02, 0.0, 4.75, "ConcreteLightDE")
        _mk_emit_face_quad(scene, fr, su0 - 0.40, su1 + 0.40, cy + 0.02, cy + 0.09, 4.75, "GalvSteelDE")
        _mk_emit_face_box(scene, fr, su0 + 0.60, su1 - 0.60, cy + 0.09, cy + 0.16, 1.2, 3.95, "AtriumGlassDE")
        sign_key = _make_crisp_sign_mat(scene, "KLINIKUM KASSEL", (24, 64, 112), (245, 247, 250))
        _mk_emit_face_quad(scene, fr, su0 - 0.28, su1 + 0.28, cy - 0.64, cy + 0.03, 4.765, sign_key, uv_rect=(0.0, 0.0, 1.0, 1.0))
        _mk_emit_face_quad(scene, fr, su0 - 0.36, su1 + 0.36, cy - 0.70, cy - 0.64, 4.69, "DarkMetalFrameDE")
        _mk_emit_face_quad(scene, fr, uc - 0.48, uc + 0.48, cy + 0.13, cy + 0.78, 4.68, "WhiteFrameDE")
        _mk_emit_face_quad(scene, fr, uc - 0.11, uc + 0.11, cy + 0.25, cy + 0.66, 4.71, "RedSteelDE")
        _mk_emit_face_quad(scene, fr, uc - 0.38, uc + 0.38, cy + 0.39, cy + 0.52, 4.71, "RedSteelDE")
        # grounded 3-step entrance terrace projecting into courtyard
        for d0, d1, ytop in ((0.0, 1.65, y_bot + 0.19), (1.65, 3.45, y_bot + 0.07), (3.45, 5.30, y_bot - 0.08)):
            _mk_emit_face_box(scene, fr, su0 - 1.25, su1 + 1.25, y_bot - 2.2, ytop, d0, d1, "ConcreteLightDE")
            _mk_emit_face_quad(scene, fr, su0 - 1.25, su1 + 1.25, ytop - 0.04, ytop + 0.012, d1 + 0.015, "granite_de")
    # --- Roof glass skylight monitor + louver plant ---
    cx, cz = rec["cx"], rec["cz"]
    deck_y = bh.eave_y + 0.16
    _oriented_box(scene, cx, cz, vx, vz, 3.2, 0.85, top_y - 0.12, top_y + 0.42, "GalvSteelDE")
    _oriented_box(scene, cx, cz, vx, vz, 2.95, 0.64, top_y + 0.42, top_y + 0.48, "AtriumGlassDE", skip_bottom=True)
    px_, pz_ = -vz, vx
    _oriented_box(scene, cx + vx * 3.9 + px_ * 0.5, cz + vz * 3.9 + pz_ * 0.5, vx, vz, 0.78, 0.66,
                  deck_y - 0.1, top_y + 0.55, "RoofVentDE")
    _oriented_box(scene, cx + vx * 3.9 + px_ * 0.5, cz + vz * 3.9 + pz_ * 0.5, vx, vz, 0.88, 0.76,
                  top_y + 0.55, top_y + 0.66, "GalvSteelDE", skip_bottom=True)


# ---------------------------------------------------------------------------
# Cycle 5: Klinikum forecourt plaza + circulation paths, Hummelweg pit dressing,
# compact bench / bollard builders (sw_e pixel-budget relief)
# ---------------------------------------------------------------------------

def _ground_max(fsb, x, z, r):
    """Cycle 5: max FSB ground over a point + 8-point ring of radius r (terrain dilation).
    Guarantees paving surfaces stay above narrow raised kerbs/ledges so grass never pokes through."""
    g = float(fsb.surface_y(x, z, mode="max_ground"))
    rr = max(0.2, r)
    for k in range(8):
        a = k * (math.pi / 4.0)
        g2 = float(fsb.surface_y(x + rr * math.cos(a), z + rr * math.sin(a), mode="max_ground"))
        if g2 > g:
            g = g2
    return g


def _emit_fan_cell(scene, fsb, corners_idx, corners_uv, cu, cz, mat, inv, lift, flip, r_dil=0.55):
    """Cycle 5: emit a terrain-conforming 4-triangle fan over a grid cell using a lifted,
    dilated centre vertex (max of centre + ring ground + lift), so FSB kerbs/ledges never
    poke through paving."""
    gy_c = _ground_max(fsb, cu, cz, r_dil)
    ic = scene.mesh.add_vert(*scene.to_local(cu, gy_c + lift, cz))
    uvc = (cu * inv, cz * inv)
    if flip:
        ring = [corners_idx[0], corners_idx[1], corners_idx[2], corners_idx[3]]
        ruv = [corners_uv[0], corners_uv[1], corners_uv[2], corners_uv[3]]
    else:
        ring = [corners_idx[0], corners_idx[3], corners_idx[2], corners_idx[1]]
        ruv = [corners_uv[0], corners_uv[3], corners_uv[2], corners_uv[1]]
    for k_ in range(4):
        a_ = ring[k_]
        b_ = ring[(k_ + 1) % 4]
        scene.mesh.add_face([a_, b_, ic], mat, uvs=[ruv[k_], ruv[(k_ + 1) % 4], uvc], smooth=False)


def add_shop_sidewalk_sw_e(scene):
    """Cycle 5: paved concrete-block sidewalk apron along the Fasanenhof Center / Amthor shop row
    (east frontage, sw_e) replacing bare lawn under the awnings and display stands.
    Conformal shared-node grid; cells verified off GM_ASPHALT; granite kerb-edge trim row."""
    fsb = scene.fsb
    SHOPS = [(7752.5, -9029.5, -9017.4), (7751.4, -9017.6, -9007.5), (7751.1, -9007.6, -8997.5),
             (7756.8, -9050.4, -9039.4), (7757.6, -9076.5, -9066.1), (7753.0, -9096.4, -9085.9),
             (7753.6, -9126.6, -9114.4), (7754.4, -9164.0, -9153.2), (7754.9, -9174.4, -9163.6),
             (7756.3, -9256.6, -9244.2)]
    x0, x1, z0, z1 = 7749.4, 7764.4, -9258.6, -8996.4
    step = 1.85
    nx = int(math.ceil((x1 - x0) / step))
    nz = int(math.ceil((z1 - z0) / step))
    nodes = {}

    def nid(i, j):
        k = (i, j)
        if k in nodes:
            return nodes[k]
        wx = min(x1, x0 + i * step)
        wz = min(z1, z0 + j * step)
        gy = _ground_max(fsb, wx, wz, 0.65) + 0.042
        idx = scene.mesh.add_vert(*scene.to_local(wx, gy, wz))
        nodes[k] = idx
        return idx

    def shop_front(cx, cz):
        best = None
        for xf, sz0, sz1 in SHOPS:
            if sz0 - 1.0 <= cz <= sz1 + 1.0:
                if best is None or xf > best:
                    best = xf
        return best

    inv = 1.0 / 2.0
    added = 0
    for i in range(nx):
        for j in range(nz):
            xa, xb = x0 + i * step, min(x1, x0 + (i + 1) * step)
            za, zb = z0 + j * step, min(z1, z0 + (j + 1) * step)
            cx, cz = 0.5 * (xa + xb), 0.5 * (za + zb)
            xf = shop_front(cx, cz)
            if xf is None:
                continue
            if cx < xf - 0.05 or cx > xf + 6.6:
                continue
            if any(fsb.has_asphalt_pad(px, pz, pad=0.20) for px, pz in ((cx, cz), (xa, za), (xb, za), (xb, zb), (xa, zb))):
                continue
            # only cells whose far corner stays off the carriageway
            if fsb.has_asphalt_pad(xb, cz, pad=0.20):
                continue
            i00, i10, i11, i01 = nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)
            l00, l10, l01 = scene.mesh.verts[i00], scene.mesh.verts[i10], scene.mesh.verts[i01]
            e1 = (l10[0] - l00[0], l10[1] - l00[1])
            e2 = (l01[0] - l00[0], l01[1] - l00[1])
            idxs = [i00, i10, i11, i01]
            uvs = [(xa * inv, za * inv), (xb * inv, za * inv), (xb * inv, zb * inv), (xa * inv, zb * inv)]
            if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                idxs = [i00, i01, i11, i10]
                uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
            mat = "ConcreteMidDE" if cx > xf + 4.1 else _make_klin_paver_mat(scene, dark=False)
            _emit_fan_cell(scene, fsb, [i00, i10, i11, i01], uvs, cx, cz, mat, inv, 0.042,
                           flip=(e1[0] * e2[1] - e1[1] * e2[0] >= 0.0))
            added += 1
    if added:
        print(f"  [sw_e] shop-row sidewalk paver cells={added}")
    return added


def add_klin_forecourt(scene):
    """Cycle 5: replace bare lawn around the Klinikum atrium with a paved grey concrete-block
    forecourt plaza (u 18.4..31.0, v 48.8..70.6 on the Klinikum NE/SE axes), a grey cobble
    drop-off loop along its outer edge (outer u 31.4..40.2, v 50.6..73.0; island u 34.2..37.4,
    v 53.4..70.2) and pedestrian paths linking the atrium, wing doors and campus road.
    Conformal shared-node grid; every cell verified off GM_ASPHALT. Returns stats dict."""
    fsb = scene.fsb
    OX, OZ = 8182.0, -8715.0
    S2 = 0.70710678
    PAV = _make_klin_paver_mat(scene, dark=False)
    COB = _make_klin_paver_mat(scene, dark=True)
    BRD = "ConcreteMidDE"
    stats = {"plaza": 0, "loop": 0, "paths": 0}

    def uv2w(u, v):
        return (OX + S2 * (u + v), OZ + S2 * (v - u))

    def add_grid(u0, u1, v0, v1, nu, nv, mat, key, skip_fn=None, checker=None, lift=0.040):
        du = (u1 - u0) / float(nu)
        dv = (v1 - v0) / float(nv)
        nodes = {}

        def nid(i, j):
            k = (i, j)
            if k in nodes:
                return nodes[k]
            uu = u0 + i * du
            vv = v0 + j * dv
            x, z = uv2w(uu, vv)
            gy = _ground_max(fsb, x, z, 0.5 * min(du, dv)) + lift + 0.004
            idx = scene.mesh.add_vert(*scene.to_local(x, gy, z))
            nodes[k] = idx
            return idx

        inv = 1.0 / 2.4
        for i in range(nu):
            for j in range(nv):
                ua, ub = u0 + i * du, u0 + (i + 1) * du
                va, vb = v0 + j * dv, v0 + (j + 1) * dv
                cu, cv = 0.5 * (ua + ub), 0.5 * (va + vb)
                if skip_fn is not None and skip_fn(cu, cv, i, j):
                    continue
                ok = True
                for (su, sv) in ((0.0, 0.0), (-du * 0.40, -dv * 0.40), (du * 0.40, -dv * 0.40),
                                 (du * 0.40, dv * 0.40), (-du * 0.40, dv * 0.40)):
                    x, z = uv2w(cu + su, cv + sv)
                    if fsb.has_asphalt_pad(x, z, pad=0.18):
                        ok = False
                        break
                if not ok:
                    continue
                i00, i10, i11, i01 = nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)
                l00, l10, l01 = scene.mesh.verts[i00], scene.mesh.verts[i10], scene.mesh.verts[i01]
                e1 = (l10[0] - l00[0], l10[1] - l00[1])
                e2 = (l01[0] - l00[0], l01[1] - l00[1])
                idxs = [i00, i10, i11, i01]
                uvs = [(ua * inv, va * inv), (ub * inv, va * inv), (ub * inv, vb * inv), (ua * inv, vb * inv)]
                if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
                    idxs = [i00, i01, i11, i10]
                    uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
                m_use = checker(cu, cv, i, j) if checker is not None else mat
                # centre vertex conforming to terrain: catches 0.3 m ledges/kerbs so grass never
                # pokes through the paving (2 tris/cell instead of 1 quad; +1 vert/cell)
                xc_, zc_ = uv2w(cu, cv)
                gyc = _ground_max(fsb, xc_, zc_, 0.5 * min(du, dv)) + lift + 0.004
                ic_ = scene.mesh.add_vert(*scene.to_local(xc_, gyc, zc_))
                uvc_ = (cu * inv, cv * inv)
                # pick the 4-corner order whose normal points up, then fan around centre
                if e1[0] * e2[1] - e1[1] * e2[0] >= 0.0:
                    ring = [(i00, uvs[0]), (i10, uvs[1]), (i11, uvs[2]), (i01, uvs[3])]
                else:
                    ring = [(i00, uvs[0]), (i01, uvs[3]), (i11, uvs[2]), (i10, uvs[1])]
                for k_ in range(4):
                    a_, uva = ring[k_]
                    b_, uvb = ring[(k_ + 1) % 4]
                    scene.mesh.add_face([a_, b_, ic_], m_use, uvs=[uva, uvb, uvc_], smooth=False)
                stats[key] += 1
        return len(nodes)

    # 1) atrium forecourt plaza: grey concrete-block pavers, granite border ring, notched around
    #    the atrium entrance steps (u<22.9, v 56.0..65.0) and wing05 corner (u>26.2, v<50.4)
    nu_p, nv_p = 8, 13

    def plaza_skip(cu, cv, i, j):
        # only skip the wing05 corner overlap; entrance steps sit 0.5 m above ground so paving
        # runs continuously underneath them (no grass slivers beside the steps)
        if cu > 26.2 and cv < 50.4:
            return True
        return False

    def plaza_mat(cu, cv, i, j):
        if i == 0 or i == nu_p - 1 or j == 0 or j == nv_p - 1:
            return BRD
        return PAV

    add_grid(18.4, 31.4, 48.8, 70.6, nu_p, nv_p, PAV, "plaza", skip_fn=plaza_skip, checker=plaza_mat)
    # 2) drop-off loop (grey cobble ring, 3 m wide around a lawn island)

    def loop_skip(cu, cv, i, j):
        if (34.5 <= cu <= 37.1) and (53.8 <= cv <= 69.8):
            return True
        # Cycle 7: skip cells inside wing05 footprint (paving hidden under the building)
        if (26.8 <= cu <= 38.9) and (cv <= 49.80):
            return True
        return False

    add_grid(31.4, 42.4, 48.8, 73.0, 7, 15, COB, "loop", skip_fn=loop_skip, lift=0.036)
    # 3) pedestrian circulation paths (same grey concrete-block pavers, 1.4-1.6 m wide)
    add_grid(12.9, 18.6, 52.4, 53.8, 4, 1, PAV, "paths")           # wing06 door -> plaza
    add_grid(18.0, 22.6, 70.6, 72.0, 3, 1, PAV, "paths")           # plaza north edge
    add_grid(21.2, 22.6, 72.0, 77.6, 1, 4, PAV, "paths")           # -> wing07 entrance
    add_grid(22.6, 39.6, 73.0, 74.4, 11, 1, PAV, "paths")          # north cross path -> loop top
    add_grid(31.2, 32.6, 74.4, 77.6, 1, 2, PAV, "paths")           # -> wing07 door B
    add_grid(40.2, 42.2, 64.8, 67.2, 2, 2, COB, "paths")           # loop -> campus road walk
    add_grid(26.0, 27.0, 45.6, 48.8, 1, 2, PAV, "paths")           # -> wing05 west door
    # --- Cycle 7: finish courtyard perimeter path around wing05 SW corner (plaza path -> loop) ---
    add_grid(26.0, 31.4, 49.9, 51.3, 3, 1, PAV, "paths", lift=0.044)
    # --- Cycle 6: crossing path across the lawn island (east-west link from plaza to loop) ---
    add_grid(34.5, 37.1, 61.2, 62.6, 8, 4, PAV, "paths", lift=0.044)   # island crossing path
    add_grid(31.4, 34.5, 61.2, 62.6, 3, 4, PAV, "paths", lift=0.044)   # loop -> island crossing
    # --- Cycle 6: low trimmed hedge bed around the island perimeter (compact MASK-card hedges) ---
    try:
        # Cycle 7: varied-height hedge segments (breaks/gaps for a less uniform look)
        hedges = [((34.7, 55.0), (34.7, 57.9), 0.90), ((34.7, 58.15), (34.7, 60.55), 0.78),
                  ((34.7, 63.25), (34.7, 66.3), 0.95), ((34.7, 66.6), (34.7, 69.4), 0.82),
                  ((34.7, 69.4), (36.0, 69.4), 0.76), ((36.15, 69.4), (36.9, 69.4), 0.88),
                  ((36.9, 69.4), (36.9, 66.7), 0.84), ((36.9, 66.4), (36.9, 63.2), 0.94),
                  ((36.9, 60.55), (36.9, 57.8), 0.80), ((36.9, 57.5), (36.9, 55.0), 0.92),
                  ((36.9, 55.0), (35.85, 55.0), 0.78), ((35.6, 55.0), (34.7, 55.0), 0.86)]
        for hi_, seg_uv in enumerate(hedges):
            wa = uv2w(*seg_uv[0]); wb = uv2w(*seg_uv[1])
            add_safe_hedge(scene, (wa, wb), height=seg_uv[2], width=0.56 + 0.06 * (hi_ % 3),
                           seed=6100 + hi_ * 17, compact=True)
        # Cycle 8: low ground-cover foliage cards filling the hedge gaps + 2 extra island planters
        try:
            _gc_rng = random.Random(6088)
            _gaps = [((34.66, 57.98), (34.66, 58.14)), ((34.66, 66.36), (34.66, 66.56)),
                     ((36.04, 69.36), (36.12, 69.36)), ((36.94, 66.5), (36.94, 66.66)),
                     ((36.94, 57.72), (36.94, 57.84)), ((35.7, 54.96), (35.86, 54.96))]
            for (ga, gb) in _gaps:
                wa_ = uv2w(*ga); wb_ = uv2w(*gb)
                mx_, mz_ = 0.5 * (wa_[0] + wb_[0]), 0.5 * (wa_[1] + wb_[1])
                gy_ = float(scene.fsb.surface_y(mx_, mz_, mode="max_ground")) + 0.05
                for k_ in range(3):
                    ang_ = _gc_rng.uniform(0.0, math.tau)
                    c_loc = scene.to_local(mx_ + 0.14 * math.cos(ang_), gy_ + 0.22 + 0.05 * k_, mz_ + 0.14 * math.sin(ang_))
                    u_vec = (math.cos(ang_ + 0.6), -math.sin(ang_ + 0.6), 0.30)
                    v_vec = (-math.sin(ang_ + 0.6) * 0.35, -math.cos(ang_ + 0.6) * 0.35, 0.85)
                    scene.add_foliage_card(c_loc, u_vec, v_vec, 0.26, 0.22,
                                           mat_name="BotanicalLeafDarkDE" if k_ % 2 == 0 else "BotanicalLeafMaskDE")
            for (pu_, pv_) in ((35.8, 56.6), (35.8, 67.4)):
                px_, pz_ = uv2w(pu_, pv_)
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px_, pz_), clear_r=0.92, yaw=0.0,
                                     radius=0.60, height=0.52, with_shrub=True, seed=91 + int(pv_))
        except Exception as _egc:
            print("island groundcover warn:", _egc)
        # two island benches + litter bin at the crossing
        ibx, ibz = uv2w(35.8, 64.6)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (ibx, ibz), clear_r=1.05, yaw=45.0, length=1.8)
        ibx2, ibz2 = uv2w(35.8, 59.2)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (ibx2, ibz2), clear_r=1.05, yaw=225.0, length=1.8)
        # Cycle 9: low shrub foliage cards beside both island benches
        try:
            _srng = random.Random(6091)
            for (bu, bv) in ((35.8, 64.6), (35.8, 59.2)):
                for (du_, dv_) in ((-0.9, -0.6), (0.9, 0.6), (-0.9, 0.6), (0.9, -0.6), (0.0, 1.05), (0.0, -1.05)):
                    px_, pz_ = uv2w(bu + du_, bv + dv_)
                    if scene.fsb.has_asphalt(px_, pz_):
                        continue
                    gy_ = float(scene.fsb.surface_y(px_, pz_, mode="max_ground")) + 0.05
                    for k_ in range(4):
                        ang_ = _srng.uniform(0.0, math.tau)
                        tilt_ = _srng.uniform(0.22, 0.52)
                        sz_ = _srng.uniform(0.30, 0.42)
                        c_loc = scene.to_local(px_ + 0.13 * (k_ - 1.5), gy_ + 0.18 + 0.075 * k_, pz_ + 0.08 * k_)
                        u_vec = (math.cos(ang_ + 0.5) * math.cos(tilt_), -math.sin(ang_ + 0.5) * math.cos(tilt_), math.sin(tilt_))
                        v_vec = (-math.sin(ang_ + 0.5) * 0.42, -math.cos(ang_ + 0.5) * 0.42, 0.86)
                        scene.add_foliage_card(c_loc, u_vec, v_vec, sz_, sz_ * 0.82,
                                               mat_name="BotanicalLeafMaskDE" if (k_ + int(abs(px_))) % 2 == 0 else "BotanicalLeafDarkDE")
        except Exception as _esr:
            print("bench shrub warn:", _esr)
    except Exception as _eh:
        print("island hedge warn:", _eh)
    # 4) plaza furniture: 2 benches, 2 hex planters with shrubs, 2 slim lamps
    try:
        bx1, bz1 = uv2w(21.4, 51.6)
        bx2, bz2 = uv2w(28.2, 68.4)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (bx1, bz1), clear_r=1.05, yaw=45.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (bx2, bz2), clear_r=1.05, yaw=45.0, length=1.8)
        px1, pz1 = uv2w(19.8, 67.6)
        px2, pz2 = uv2w(29.8, 52.8)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px1, pz1), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=61)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px2, pz2), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=62)
        lx1, lz1 = uv2w(23.4, 69.4)
        lx2, lz2 = uv2w(30.2, 60.6)
        add_safe_lamp_row(scene, [(lx1, lz1), (lx2, lz2)], spacing=1.0, min_dedup_m=12.0, height=6.4)
        # Cycle 10: drop-post bollards at the loop's outer edge guarding the forecourt/road margin
        for (bu_, bv_) in ((41.6, 54.0), (41.6, 58.0), (41.6, 62.0), (41.6, 66.0), (32.0, 72.2), (36.0, 72.4)):
            bx_, bz_ = uv2w(bu_, bv_)
            add_compact_bollard(scene, bx_, bz_, h=0.94)
    except Exception as _ef:
        print("klin forecourt furn warn:", _ef)
    print(f"  [ne_e] Klinikum forecourt cells: plaza={stats['plaza']} loop={stats['loop']} paths={stats['paths']}")
    return stats


def _add_pit_grass_tufts(scene, tx, tz):
    """Cycle 6: low green turf mound + 6 denser angled botanical leaf cards inside a Hummelweg Baumscheibe."""
    try:
        gy = float(scene.fsb.surface_y(tx, tz, mode="max_ground")) + 0.036
        add_cyl_world(scene, tx, tz, gy - 0.02, gy + 0.10, 0.48, "PitGrassDE", segs=6, cap_top=True)
        # Cycle 7: 8 cards per pit (4 outer + 2 inner + 2 dark accent cards)
        for ring, n_c, rr, sz in ((0, 4, 0.24, 0.24), (1, 2, 0.11, 0.21), (2, 2, 0.18, 0.22)):
            for k in range(n_c):
                ang = k * (math.tau / n_c) + (0.55 if ring == 0 else (1.25 if ring == 1 else 2.4))
                cx_ = tx + rr * math.cos(ang)
                cz_ = tz + rr * math.sin(ang)
                c_loc = scene.to_local(cx_, gy + 0.15 + ring * 0.05, cz_)
                u_vec = (math.cos(ang + 0.5), -math.sin(ang + 0.5), 0.22)
                v_vec = (-math.sin(ang + 0.5) * 0.30, -math.cos(ang + 0.5) * 0.30, 0.88)
                scene.add_foliage_card(c_loc, u_vec, v_vec, sz, sz * 0.86,
                                       mat_name="BotanicalLeafDarkDE" if (ring == 2 or (k + ring) % 2 == 1) else "BotanicalLeafMaskDE")
    except Exception as e:
        print("pit tuft warn:", e)


def _add_slim_tree_guard(scene, tx, tz, r=0.60, h=1.44):
    # Cycle 7: gentle per-pit height/radius variation so the row is not uniform
    _v = int(abs(tx * 13 + tz * 7)) % 5
    r = r + 0.03 * (_v - 2)
    h = h + 0.06 * ((_v + 1) % 3 - 1)
    """Cycle 6: brighter galvanized Hummelweg tree guard: 3 thicker posts + 2 heavy ring hoops."""
    try:
        gy = float(scene.fsb.surface_y(tx, tz, mode="max_ground"))
        for k in range(3):
            ang = k * (math.tau / 3.0) + 0.4
            gx = tx + r * math.cos(ang)
            gz = tz + r * math.sin(ang)
            add_cyl_world(scene, gx, gz, gy - 0.08, gy + h, 0.032, "TreeGuardGalvDE", segs=5, cap_top=True)
        for hy in (gy + 0.44, gy + h - 0.09):
            add_cyl_world(scene, tx, tz, hy, hy + 0.075, r, "TreeGuardGalvDE", segs=10, cap_top=False, cap_bottom=False)
    except Exception as e:
        print("tree guard warn:", e)


def add_compact_bollard(scene, wx, wz, h=0.92):
    """Vertex-lean German drop-post bollard (~50 verts vs 456): anthracite foot, white post, red band."""
    if scene.is_asphalt(wx, wz):
        return False
    gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    add_cyl_world(scene, wx, wz, gy - 0.08, gy + 0.12, 0.085, "FurnDE_AnthraciteSteel", segs=6, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + 0.12, gy + h, 0.060, "WhiteFrameDE", segs=6, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + h - 0.30, gy + h - 0.15, 0.068, "RedSteelDE", segs=6, cap_top=False)
    return True


def add_compact_bench(scene, wx, wz, yaw_deg=0.0, length=1.80):
    """Compact park bench (~140 verts vs 900): 3 timber seat slats + 2 back slats + 2 anthracite end frames."""
    if scene.is_asphalt(wx, wz):
        return False
    gy = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    rad = math.radians(yaw_deg)
    ax, az = math.cos(rad), math.sin(rad)
    px_, pz_ = -az, ax

    def at(perp, along=0.0):
        return (wx + px_ * perp + ax * along, wz + pz_ * perp + az * along)

    hl = length * 0.5
    for sgn in (-1.0, 1.0):
        cx_, cz_ = at(-0.02, sgn * (hl - 0.10))
        _oriented_box(scene, cx_, cz_, ax, az, 0.04, 0.26, gy - 0.08, gy + 0.84, "FurnDE_AnthraciteSteel", skip_bottom=True)
    for po in (-0.16, 0.0, 0.16):
        cx_, cz_ = at(po)
        _oriented_box(scene, cx_, cz_, ax, az, hl, 0.062, gy + 0.42, gy + 0.47, "FurnDE_Timber", skip_bottom=True)
    for yy in (gy + 0.58, gy + 0.72):
        cx_, cz_ = at(-0.255)
        _oriented_box(scene, cx_, cz_, ax, az, hl, 0.028, yy, yy + 0.085, "FurnDE_Timber", skip_bottom=True)
    return True


# ---------------------------------------------------------------------------
# Roof clutter (PV panels, roof vents, gutters/downspouts on generic pitched houses)
# ---------------------------------------------------------------------------

def add_roof_clutter(scene, rec, mode="pv"):
    """Add compact roof detail on generic pitched-roof houses: PV array, roof vent stack or gutter+drainpipe."""
    try:
        bh = rec["bh"]
        if rec["roof"] not in ("gable", "hip"):
            return False
        if bh.roof_h < 1.7:
            return False
        fr = bh.faces["0"]
        L = fr["L"]
        if L < 6.0:
            return False
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        px, pz = fr["p0"]
        if mode == "pv":
            # 2-bank pitched-mounted PV array on front roof slope
            if bh.roof_h < 2.0 or L < 7.5:
                return False
            # slope runs inward from eave (d=0.35) to ~44% of roof depth
            d0, d1 = -0.35, -max(1.4, bh.roof_h * 0.95)
            t0, t1 = 0.18, 0.72
            n_banks = 2 if L >= 10.5 else 1
            bank_len = min(2.8, (L - 2.2) / n_banks - 0.35)
            for k in range(n_banks):
                ua = 1.0 + k * (bank_len + 0.45)
                ub = ua + bank_len
                d_a = d0 + (d1 - d0) * t0
                d_b = d0 + (d1 - d0) * t1
                y_a = bh.eave_y - 0.08 + bh.roof_h * t0 + 0.14
                y_b = bh.eave_y - 0.08 + bh.roof_h * t1 + 0.14
                # quad corners: outer NW/SE aligned along u, tilted up along roof slope
                c0 = (px + ux * ua + nx * d_a, y_a, pz + uz * ua + nz * d_a)
                c1 = (px + ux * ub + nx * d_a, y_a, pz + uz * ub + nz * d_a)
                c2 = (px + ux * ub + nx * d_b, y_b, pz + uz * ub + nz * d_b)
                c3 = (px + ux * ua + nx * d_b, y_b, pz + uz * ua + nz * d_b)
                # 2 panel sub-quads with thin dark frame divider
                um = 0.5 * (ua + ub)
                cm0 = (px + ux * um + nx * d_a, y_a, pz + uz * um + nz * d_a)
                cm1 = (px + ux * um + nx * d_b, y_b, pz + uz * um + nz * d_b)
                emit_world_poly(scene, [c0, cm0, cm1, c3], "PVPanelDE", out_w=(nx * 0.4, 1.0, nz * 0.4))
                emit_world_poly(scene, [cm0, c1, c2, cm1], "PVPanelDE", out_w=(nx * 0.4, 1.0, nz * 0.4))
            return True
        elif mode == "vent":
            # Twin roof ridge vents + small capped chimney box near apex
            cx, cz = rec["cx"], rec["cz"]
            ry = bh.eave_y + bh.roof_h
            for off in (-0.9, 0.9):
                vx_, vz_ = cx + ux * off, cz + uz * off
                add_world_box(scene, vx_ - 0.16, ry - 0.25, vz_ - 0.16, vx_ + 0.16, ry + 0.36, vz_ + 0.16, "RoofVentDE")
                add_world_box(scene, vx_ - 0.22, ry + 0.36, vz_ - 0.22, vx_ + 0.22, ry + 0.44, vz_ + 0.22, "DarkMetalFrameDE", skip_bottom=True)
            return True
        else:
            # Half-round gutter along front eave (outward d=0.30 beyond overhang) + downspout at corner
            yg = bh.eave_y - 0.04
            ga = (px - ux * 0.38 + nx * 0.36, yg + 0.06, pz - uz * 0.38 + nz * 0.36)
            gb = (px + ux * (L + 0.38) + nx * 0.36, yg + 0.06, pz + uz * (L + 0.38) + nz * 0.36)
            gc = (px + ux * (L + 0.38) + nx * 0.22, yg - 0.05, pz + uz * (L + 0.38) + nz * 0.22)
            gd = (px - ux * 0.38 + nx * 0.22, yg - 0.05, pz - uz * 0.38 + nz * 0.22)
            emit_world_poly(scene, [gd, gc, gb, ga], "GalvSteelDE", out_w=(nx * 0.3, 1.0, nz * 0.3))
            # downspout at one end down to plinth
            dxp = px + ux * 0.45 + nx * 0.09
            dzp = pz + uz * 0.45 + nz * 0.09
            add_world_box(scene, dxp - 0.055, bh.plinth_top_y - 0.05, dzp - 0.055,
                          dxp + 0.055, yg + 0.06, dzp + 0.055, "GalvSteelDE", skip_bottom=True)
            return True
    except Exception:
        return False


def add_roof_clutter_stacked(scene, rec, want_pv=True):
    """Cycle 4: stack ALL roof detail on eligible pitched houses (no if/elif exclusivity):
       eave gutter strip + vertical downspout + PV array + ridge vent cowls + Velux skylight(s).
       Vertex-lean: ~4 verts roof plane quads only (valleys/caps implied via material contrast)."""
    try:
        bh = rec["bh"]
        if rec["roof"] not in ("gable", "hip"):
            return 0
        if bh.roof_h < 1.7:
            return 0
        fr = bh.faces["0"]
        L = fr["L"]
        if L < 5.5:
            return 0
        ux, uz, nx, nz = fr["ux"], fr["uz"], fr["nx"], fr["nz"]
        px, pz = fr["p0"]
        n_add = 0
        # --- 1) front eave gutter strip (double-sided 2 quads = 8 verts) + downspout strip ---
        yg = bh.eave_y - 0.03
        ga = (px - ux * 0.34 + nx * 0.37, yg + 0.07, pz - uz * 0.34 + nz * 0.37)
        gb = (px + ux * (L + 0.34) + nx * 0.37, yg + 0.07, pz + uz * (L + 0.34) + nz * 0.37)
        gc = (px + ux * (L + 0.34) + nx * 0.24, yg - 0.05, pz + uz * (L + 0.34) + nz * 0.24)
        gd = (px - ux * 0.34 + nx * 0.24, yg - 0.05, pz - uz * 0.34 + nz * 0.24)
        emit_world_poly(scene, [gd, gc, gb, ga], "GalvSteelDE", out_w=(nx * 0.3, 1.0, nz * 0.3))
        emit_world_poly(scene, [ga, gb, gc, gd], "GalvSteelDE", out_w=(-nx * 0.2, -1.0, -nz * 0.2))
        n_add += 8
        # narrow outer downspout strip on front-left corner reaching into plinth
        u_d = 0.40
        dsp_a = (px + ux * u_d + nx * 0.10, bh.plinth_top_y - 0.08, pz + uz * u_d + nz * 0.10)
        dsp_b = (px + ux * (u_d + 0.12) + nx * 0.10, bh.plinth_top_y - 0.08, pz + uz * (u_d + 0.12) + nz * 0.10)
        dsp_c = (px + ux * (u_d + 0.12) + nx * 0.10, yg + 0.05, pz + uz * (u_d + 0.12) + nz * 0.10)
        dsp_d = (px + ux * u_d + nx * 0.10, yg + 0.05, pz + uz * u_d + nz * 0.10)
        emit_world_poly(scene, [dsp_a, dsp_b, dsp_c, dsp_d], "GalvSteelDE", out_w=(nx, 0.0, nz))
        n_add += 4

        # --- 2) pitched PV bank(s) on front roof slope (single quad per bank) ---
        if want_pv and bh.roof_h >= 1.95 and L >= 7.6:
            d0 = -0.32
            d1 = -max(1.35, bh.roof_h * 0.86)
            t0, t1 = 0.16, 0.76
            d_a = d0 + (d1 - d0) * t0
            d_b = d0 + (d1 - d0) * t1
            y_a = bh.eave_y - 0.08 + bh.roof_h * t0 + 0.13
            y_b = bh.eave_y - 0.08 + bh.roof_h * t1 + 0.13
            n_banks = 2 if L >= 11.5 else 1
            bank_len = min(3.2, (L - 2.0) / n_banks - 0.35)
            for k in range(n_banks):
                ua = 0.95 + k * (bank_len + 0.45)
                ub = ua + bank_len
                c0 = (px + ux * ua + nx * d_a, y_a, pz + uz * ua + nz * d_a)
                c1 = (px + ux * ub + nx * d_a, y_a, pz + uz * ub + nz * d_a)
                c2 = (px + ux * ub + nx * d_b, y_b, pz + uz * ub + nz * d_b)
                c3 = (px + ux * ua + nx * d_b, y_b, pz + uz * ua + nz * d_b)
                emit_world_poly(scene, [c0, c1, c2, c3], "PVPanelDE", out_w=(nx * 0.4, 1.0, nz * 0.4))
                n_add += 4

        # --- 3) ridge vent cowls: slim dark capped stacks straddling ridge (1 box + cap = 13 verts) ---
        cx, cz = rec["cx"], rec["cz"]
        ry = bh.eave_y + bh.roof_h
        # ridge axis = longer of the two face directions (same convention as roof builder)
        L0, L1 = bh.faces["0"]["L"], bh.faces["1"]["L"]
        if L0 >= L1:
            rux, ruz = bh.faces["0"]["ux"], bh.faces["0"]["uz"]
        else:
            rux, ruz = bh.faces["1"]["ux"], bh.faces["1"]["uz"]
        # vent cowl 1: near one ridge end (small oriented box + dark cap)
        for off in (-min(L0, L1) * 0.0 - 0.85, 0.85) if L >= 8.0 else (-0.85,):
            vx_ = cx + rux * off
            vz_ = cz + ruz * off
            # box aligned with ridge axis; half-length along ridge 0.42, half-width 0.12
            emit_world_poly(scene, [
                (vx_ - rux * 0.42, ry - 0.18, vz_ - ruz * 0.42),
                (vx_ + rux * 0.42, ry - 0.18, vz_ + ruz * 0.42),
                (vx_ + rux * 0.42, ry + 0.30, vz_ + ruz * 0.42),
                (vx_ - rux * 0.42, ry + 0.30, vz_ - ruz * 0.42),
            ], "RoofVentDE", out_w=(-ruz, 0.3, rux))
            emit_world_poly(scene, [
                (vx_ - rux * 0.42, ry - 0.18, vz_ - ruz * 0.42),
                (vx_ + rux * 0.42, ry - 0.18, vz_ + ruz * 0.42),
                (vx_ + rux * 0.42, ry + 0.30, vz_ + ruz * 0.42),
                (vx_ - rux * 0.42, ry + 0.30, vz_ - ruz * 0.42),
            ], "RoofVentDE", out_w=(ruz, 0.3, -rux))
            n_add += 8

        # --- 4) Velux skylights on sunlit roof slope (dark frame quad + glass quad = 8 verts) ---
        slope_fr = bh.faces["2"]
        sL = slope_fr["L"]
        if sL >= 5.0 and bh.roof_h >= 1.8:
            sux, suz, snx, snz = slope_fr["ux"], slope_fr["uz"], slope_fr["nx"], slope_fr["nz"]
            spx, spz = slope_fr["p0"]
            d_a = -0.42
            d_b = -max(1.05, bh.roof_h * 0.62)
            y_a = bh.eave_y - 0.08 + bh.roof_h * 0.40 + 0.10
            y_b = bh.eave_y - 0.08 + bh.roof_h * 0.72 + 0.10
            for sk_u in ((sL * 0.30, sL * 0.72) if sL >= 9.5 else (sL * 0.5,)):
                ua, ub = sk_u - 0.44, sk_u + 0.44
                fr_a = (spx + sux * (ua - 0.07) + snx * d_a, y_a - 0.015, spz + suz * (ua - 0.07) + snz * d_a)
                fr_b = (spx + sux * (ub + 0.07) + snx * d_a, y_a - 0.015, spz + suz * (ub + 0.07) + snz * d_a)
                fr_c = (spx + sux * (ub + 0.07) + snx * d_b, y_b - 0.015, spz + suz * (ub + 0.07) + snz * d_b)
                fr_d = (spx + sux * (ua - 0.07) + snx * d_b, y_b - 0.015, spz + suz * (ua - 0.07) + snz * d_b)
                emit_world_poly(scene, [fr_a, fr_b, fr_c, fr_d], "DarkMetalFrameDE", out_w=(snx * 0.4, 1.0, snz * 0.4))
                gl_a = (spx + sux * ua + snx * d_a, y_a + 0.012, spz + suz * ua + snz * d_a)
                gl_b = (spx + sux * ub + snx * d_a, y_a + 0.012, spz + suz * ub + snz * d_a)
                gl_c = (spx + sux * ub + snx * d_b, y_b + 0.012, spz + suz * ub + snz * d_b)
                gl_d = (spx + sux * ua + snx * d_b, y_b + 0.012, spz + suz * ua + snz * d_b)
                emit_world_poly(scene, [gl_a, gl_b, gl_c, gl_d], "SkylightGlassDE", out_w=(snx * 0.4, 1.0, snz * 0.4))
                n_add += 8
        return n_add
    except Exception:
        return 0


def add_klin_entrance(scene):
    """Klinikum main entrance: glazed portal + projecting glass/steel canopy + KLINIKUM KASSEL fascia
    + grounded entrance stairs on wing0 NE facade (u=34, v 18.5..28.5). All geometry oriented via (u,v)."""
    ox, oz = 8182.0, -8715.0
    ux, uz = 0.70710678, -0.70710678
    vx, vz = 0.70710678, 0.70710678

    def w(u, y, v):
        return (ox + u * ux + v * vx, y, oz + u * uz + v * vz)

    v0, v1 = 18.4, 27.6
    g_wall = 162.02
    out_u = (ux, 0.0, uz)
    # Dark recessed portal backing behind glazed doors (u=34.04)
    emit_world_poly(scene, [w(34.04, g_wall + 0.10, v0), w(34.04, g_wall + 0.10, v1),
                            w(34.04, g_wall + 2.72, v1), w(34.04, g_wall + 2.72, v0)],
                    "DarkMetalFrameDE", out_w=out_u)
    # 6 glazed door leaves with white mullions (u=34.08)
    n_leaves = 6
    leaf_w = (v1 - v0 - 0.36) / n_leaves
    for idx_d in range(n_leaves):
        vc = v0 + 0.18 + leaf_w * (idx_d + 0.5)
        emit_world_poly(scene, [w(34.08, g_wall + 0.18, vc - leaf_w * 0.5 + 0.04), w(34.08, g_wall + 0.18, vc + leaf_w * 0.5 - 0.04),
                                w(34.08, g_wall + 2.46, vc + leaf_w * 0.5 - 0.04), w(34.08, g_wall + 2.46, vc - leaf_w * 0.5 + 0.04)],
                        "THA7WindowAtlasDE", out_w=out_u)
        # center + side white mullions
        for vv in (vc - leaf_w * 0.5 + 0.05, vc, vc + leaf_w * 0.5 - 0.05):
            emit_world_poly(scene, [w(34.10, g_wall + 0.16, vv - 0.04), w(34.10, g_wall + 0.16, vv + 0.04),
                                    w(34.10, g_wall + 2.48, vv + 0.04), w(34.10, g_wall + 2.48, vv - 0.04)],
                            "WhiteFrameDE", out_w=out_u)
        emit_world_poly(scene, [w(34.10, g_wall + 1.06, vc - leaf_w * 0.5 + 0.05), w(34.10, g_wall + 1.06, vc + leaf_w * 0.5 - 0.05),
                                w(34.10, g_wall + 1.12, vc + leaf_w * 0.5 - 0.05), w(34.10, g_wall + 1.12, vc - leaf_w * 0.5 + 0.05)],
                        "WhiteFrameDE", out_w=out_u)
    # Lintel header strip
    emit_world_poly(scene, [w(34.10, g_wall + 2.60, v0), w(34.10, g_wall + 2.60, v1),
                            w(34.10, g_wall + 3.00, v1), w(34.10, g_wall + 3.00, v0)],
                    "ConcreteLightDE", out_w=out_u)

    # Grounded entrance stairs / terrace: 3 oriented slabs stepping down from u=34 to 40.8
    for step_i, (u0_, u1_, ytop) in enumerate(((34.0, 36.3, g_wall + 0.18), (36.3, 38.5, g_wall + 0.05), (38.5, 40.8, g_wall - 0.12))):
        ybot = g_wall - 1.8
        emit_world_poly(scene, [w(u0_, ytop, v0 - 0.7), w(u1_, ytop, v0 - 0.7), w(u1_, ytop, v1 + 0.7), w(u0_, ytop, v1 + 0.7)],
                        "ConcreteLightDE", force_up=True)
        # outer front riser (at u1_)
        emit_world_poly(scene, [w(u1_, ybot, v0 - 0.7), w(u1_, ybot, v1 + 0.7), w(u1_, ytop, v1 + 0.7), w(u1_, ytop, v0 - 0.7)],
                        "ConcreteLightDE", out_w=out_u)
        # side risers at v0-0.7 and v1+0.7
        emit_world_poly(scene, [w(u0_, ybot, v0 - 0.7), w(u1_, ybot, v0 - 0.7), w(u1_, ytop, v0 - 0.7), w(u0_, ytop, v0 - 0.7)],
                        "ConcreteLightDE", out_w=(0.0, 0.0, -vz))
        emit_world_poly(scene, [w(u0_, ybot, v1 + 0.7), w(u1_, ybot, v1 + 0.7), w(u1_, ytop, v1 + 0.7), w(u0_, ytop, v1 + 0.7)],
                        "ConcreteLightDE", out_w=(0.0, 0.0, vz))

    # Projecting entrance canopy slab (u 34..40.6, v 18.2..28.8, thickness 0.24 m) at cy
    cy = g_wall + 3.66
    cv0, cv1, cu1 = 18.2, 28.8, 40.6
    emit_world_poly(scene, [w(34.0, cy + 0.24, cv0), w(cu1, cy + 0.24, cv0),
                            w(cu1, cy + 0.24, cv1), w(34.0, cy + 0.24, cv1)],
                    "GalvSteelDE", force_up=True)
    emit_world_poly(scene, [w(34.0, cy, cv0), w(cu1, cy, cv0),
                            w(cu1, cy, cv1), w(34.0, cy, cv1)],
                    "ConcreteLightDE", out_w=(0.0, -1.0, 0.0))
    # Canopy front edge fascia (thickness band along +u edge)
    emit_world_poly(scene, [w(cu1, cy - 0.26, cv0), w(cu1, cy - 0.26, cv1),
                            w(cu1, cy + 0.24, cv1), w(cu1, cy + 0.24, cv0)],
                    "ConcreteLightDE", out_w=out_u)
    # Side edges of canopy
    emit_world_poly(scene, [w(34.0, cy - 0.06, cv0), w(cu1, cy - 0.06, cv0),
                            w(cu1, cy + 0.24, cv0), w(34.0, cy + 0.24, cv0)],
                    "ConcreteLightDE", out_w=(0.0, 0.0, -vz))
    emit_world_poly(scene, [w(34.0, cy - 0.06, cv1), w(cu1, cy - 0.06, cv1),
                            w(cu1, cy + 0.24, cv1), w(34.0, cy + 0.24, cv1)],
                    "ConcreteLightDE", out_w=(0.0, 0.0, vz))
    # Two galvanized canopy columns resting on the terrace
    for v_col in (18.7, 27.3):
        col_x, _, col_z = w(40.1, 0, v_col)
        add_cyl_world(scene, col_x, col_z, g_wall - 0.5, cy, 0.13, "GalvSteelDE", segs=8, cap_top=True)

    # "KLINIKUM KASSEL" blue sign box mounted on front canopy fascia
    sign_key = scene.mat_bank.make_shop_sign_tex("KLINIKUM KASSEL", bg_rgb=(24, 64, 112), fg_rgb=(245, 247, 250))
    ps0 = w(cu1 + 0.08, cy + 0.02, cv0 + 0.6); ps1 = w(cu1 + 0.08, cy + 0.02, cv1 - 0.6)
    ps2 = w(cu1 + 0.08, cy + 0.90, cv1 - 0.6); ps3 = w(cu1 + 0.08, cy + 0.90, cv0 + 0.6)
    la, lb, lc, ld = [scene.to_local(*p) for p in (ps0, ps1, ps2, ps3)]
    en = _w2l_dir(out_u)
    e1 = (lb[0] - la[0], lb[1] - la[1], lb[2] - la[2])
    e2 = (ld[0] - la[0], ld[1] - la[1], ld[2] - la[2])
    nx_ = e1[1] * e2[2] - e1[2] * e2[1]; ny_ = e1[2] * e2[0] - e1[0] * e2[2]; nz_ = e1[0] * e2[1] - e1[1] * e2[0]
    idxs = [scene.mesh.add_vert(*p) for p in (la, lb, lc, ld)]
    if nx_ * en[0] + ny_ * en[1] + nz_ * en[2] < 0.0:
        idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
    scene.mesh.add_face(idxs, sign_key, uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)
    # sign box backing depth top/bottom rims
    emit_world_poly(scene, [w(cu1 + 0.08, cy + 0.90, cv0 + 0.6), w(cu1 + 0.08, cy + 0.90, cv1 - 0.6),
                            w(cu1 + 0.02, cy + 0.94, cv1 - 0.6), w(cu1 + 0.02, cy + 0.94, cv0 + 0.6)],
                    "plinth_dark_de", out_w=(0.0, 1.0, 0.0))


# ---------------------------------------------------------------------------
# HERO 1: Erloeserkirche (NW-W)
# ---------------------------------------------------------------------------

def add_erloeserkirche(scene):
    """1936 sachlich hall church + tall west bell tower with corner pinnacles, tracery windows, PV array."""
    x0, x1 = 7607.9, 7639.0
    z0, z1 = -8829.4, -8813.1
    ax0, ax1 = 7638.9, 7641.0
    az0, az1 = -8825.8, -8816.7
    tx0, tx1 = 7606.6, 7613.6
    tz0, tz1 = -8825.7, -8818.7
    tcx, tcz = 0.5 * (tx0 + tx1), 0.5 * (tz0 + tz1)
    ncx, ncz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

    ys = []
    for i in range(5):
        for j in range(5):
            wx = x0 + (ax1 - x0) * i / 4.0
            wz = z0 + (z1 - z0) * j / 4.0
            ys.append(float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
    gmin = min(ys)
    base_y = gmin - 1.5

    WALL = "plaster_cream_de"
    TOWER = "SandstoneBuffDE"
    TRIM = "CorniceStoneDE"
    SLATE = "roof_slate_de"
    DARK = "DarkMetalFrameDE"

    # --- Nave body ---
    eave = gmin + 8.9
    add_world_box(scene, x0, base_y, z0, x1, eave, z1, WALL)
    # plinth + string course
    add_world_box(scene, x0 - 0.08, base_y, z0 - 0.08, x1 + 0.08, gmin + 0.75, z1 + 0.08, TOWER)
    add_world_box(scene, x0 - 0.05, eave - 0.55, z0 - 0.05, x1 + 0.05, eave - 0.22, z1 + 0.05, TRIM)
    # gable roof (ridge E-W)
    rise = 5.3
    ridge_y = add_gable_roof_x(scene, x0, x1, z0, z1, eave, rise, SLATE, overhang=0.42, gable_mat=WALL)
    rz = ncz
    # ridge cap + east gable cross
    add_world_box(scene, x0 - 0.48, ridge_y - 0.10, rz - 0.14, x1 + 0.48, ridge_y + 0.10, rz + 0.14, SLATE)
    add_world_box(scene, x1 + 0.05, ridge_y - 0.15, rz - 0.04, x1 + 0.13, ridge_y + 1.15, rz + 0.04, "GoldCrossDE")
    add_world_box(scene, x1 + 0.05, ridge_y + 0.55, rz - 0.38, x1 + 0.13, ridge_y + 0.67, rz + 0.38, "GoldCrossDE")
    # eave gutters & downspouts
    add_world_box(scene, x0 - 0.42, eave - 0.42, z1 + 0.30, x1 + 0.42, eave - 0.30, z1 + 0.44, "GalvSteelDE")
    add_world_box(scene, x0 - 0.42, eave - 0.42, z0 - 0.44, x1 + 0.42, eave - 0.30, z0 - 0.30, "GalvSteelDE")
    for (dx, dz) in ((x1 - 0.2, z1 + 0.2), (x1 - 0.2, z0 - 0.2)):
        add_world_box(scene, dx, gmin - 0.2, dz - 0.06, dx + 0.10, eave - 0.35, dz + 0.06, "GalvSteelDE")

    # --- PV array on south nave roof slope (visible in aerial) ---
    # south slope runs from z1 (eave) at eave to ncz (ridge) at ridge_y
    for k in range(3):
        u_a = x0 + 3.6 + k * 6.4
        u_b = u_a + 5.4
        z_e, z_r = z1 + 0.16, ncz + 0.05
        t0, t1 = 0.20, 0.72
        za = z_e + (z_r - z_e) * t0
        zb = z_e + (z_r - z_e) * t1
        ya = (eave - 0.08) + (ridge_y - (eave - 0.08)) * t0 + 0.08
        yb = (eave - 0.08) + (ridge_y - (eave - 0.08)) * t1 + 0.08
        emit_world_poly(scene, [(u_a, ya, za), (u_b, ya, za), (u_b, yb, zb), (u_a, yb, zb)], "PVPanelDE",
                        out_w=(0.0, 1.0, 0.8))

    # --- East choir annex ---
    eave_a = gmin + 7.3
    add_world_box(scene, ax0, base_y, az0, ax1, eave_a, az1, WALL)
    add_gable_roof_z(scene, ax0, ax1, az0, az1, eave_a, 1.9, SLATE, overhang=0.28, gable_mat=WALL)

    # --- West square bell tower ---
    shaft_top = gmin + 21.6
    belfry_top = gmin + 24.9
    add_world_box(scene, tx0, base_y, tz0, tx1, shaft_top, tz1, TOWER)
    # plinth + string courses
    add_world_box(scene, tx0 - 0.10, base_y, tz0 - 0.10, tx1 + 0.10, gmin + 0.95, tz1 + 0.10, TRIM)
    add_world_box(scene, tx0 - 0.14, gmin + 14.7, tz0 - 0.14, tx1 + 0.14, gmin + 15.15, tz1 + 0.14, TRIM)
    add_world_box(scene, tx0 - 0.16, shaft_top - 0.38, tz0 - 0.16, tx1 + 0.16, shaft_top + 0.06, tz1 + 0.16, TRIM)
    # corner pilasters
    for sx in (tx0, tx1):
        for sz in (tz0, tz1):
            add_world_box(scene, sx - 0.22, base_y, sz - 0.22, sx + 0.22, shaft_top, sz + 0.22, TOWER)
    # belfry block
    add_world_box(scene, tx0 - 0.06, shaft_top, tz0 - 0.06, tx1 + 0.06, belfry_top, tz1 + 0.06, TOWER)
    add_world_box(scene, tx0 - 0.20, belfry_top - 0.30, tz0 - 0.20, tx1 + 0.20, belfry_top + 0.08, tz1 + 0.20, TRIM)

    # louver belfry panels + tall louver slats + clock faces on 4 sides
    for (nx, nz, px, pz) in ((0.0, 1.0, tcx, tz1 + 0.06), (0.0, -1.0, tcx, tz0 - 0.06),
                             (-1.0, 0.0, tx0 - 0.06, tcz), (1.0, 0.0, tx1 + 0.06, tcz)):
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.04, pz + nz * 0.04,
                        shaft_top + 0.95, 2.30, 2.35, 0.0, DARK)
        # horizontal louver slats
        for k in range(5):
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.05, pz + nz * 0.05,
                            shaft_top + 1.15 + k * 0.42, 2.26, 0.07, 0.0, "GalvSteelDE")
        # clock surround + face
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.08, pz + nz * 0.08,
                        gmin + 17.15, 1.85, 1.85, 0.0, DARK)
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.12, pz + nz * 0.12,
                        gmin + 17.32, 1.50, 1.50, 0.0, "ClockFaceDE")
        # two clock hands (narrow dark quads)
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.15, pz + nz * 0.15,
                        gmin + 17.32, 0.09, 0.62, 0.0, DARK)
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.15, pz + nz * 0.15,
                        gmin + 17.48, 0.48, 0.09, 0.0, DARK)

    # spire pyramid + corner pinnacles (4) + finial + gold cross
    apex_y = gmin + 31.6
    sp0x, sp1x = tx0 - 0.12, tx1 + 0.12
    sp0z, sp1z = tz0 - 0.12, tz1 + 0.12
    add_pyramid_spire(scene, sp0x, sp1x, sp0z, sp1z, belfry_top + 0.05, apex_y, SLATE)
    # corner pinnacles at belfry corners
    for sx in (sp0x + 0.22, sp1x - 0.22):
        for sz in (sp0z + 0.22, sp1z - 0.22):
            add_world_box(scene, sx - 0.28, belfry_top, sz - 0.28, sx + 0.28, belfry_top + 1.30, sz + 0.28, TOWER)
            add_pyramid_spire(scene, sx - 0.30, sx + 0.30, sz - 0.30, sz + 0.30, belfry_top + 1.30, belfry_top + 2.65, SLATE)
            add_world_box(scene, sx - 0.035, belfry_top + 2.65, sz - 0.035, sx + 0.035, belfry_top + 3.15, sz + 0.035, "GoldCrossDE")
    # gable-lucarne on each spire face with small dormer window
    for (nx, nz) in ((0.0, 1.0), (0.0, -1.0), (-1.0, 0.0), (1.0, 0.0)):
        tmid = 0.34
        px = tcx + nx * ((tx1 - tx0) * 0.5 + 0.06) * (1.0 - tmid)
        pz = tcz + nz * ((tz1 - tz0) * 0.5 + 0.06) * (1.0 - tmid)
        py = belfry_top + (apex_y - belfry_top) * tmid
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.04, pz + nz * 0.04,
                        py, 1.05, 1.15, 0.0, SLATE)
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.07, pz + nz * 0.07,
                        py + 0.12, 0.62, 0.72, 0.0, "THA7WindowAtlasDE", uv=(0.05, 0.1, 0.45, 0.9))
    add_world_box(scene, tcx - 0.055, apex_y - 0.4, tcz - 0.055, tcx + 0.055, apex_y + 0.95, tcz + 0.055, "GoldCrossDE")
    add_world_box(scene, tcx - 0.060, apex_y + 0.40, tcz - 0.060, tcx + 0.060, apex_y + 1.95, tcz + 0.060, "GoldCrossDE")
    add_world_box(scene, tcx - 0.44, apex_y + 1.30, tcz - 0.060, tcx + 0.44, apex_y + 1.42, tcz + 0.060, "GoldCrossDE")

    # --- Buttresses on nave north & south walls ---
    # --- Cycle 16: buttress stone offsets / weathered caps + base water-table ---
    for bx in (7616.2, 7623.0, 7629.8):
        add_world_box(scene, bx - 0.32, base_y, z1 - 0.02, bx + 0.32, gmin + 1.0, z1 + 0.60, TOWER)
        add_world_box(scene, bx - 0.32, base_y, z0 - 0.60, bx + 0.32, gmin + 1.0, z0 + 0.02, TOWER)
        # sloped stone weather cap on every buttress
        emit_world_poly(scene, [(bx - 0.34, eave - 1.50, z1 + 0.02), (bx + 0.34, eave - 1.50, z1 + 0.02),
                                (bx + 0.34, eave - 1.95, z1 + 0.68), (bx - 0.34, eave - 1.95, z1 + 0.68)],
                        TRIM, out_w=(0.0, 1.0, 0.6))
        emit_world_poly(scene, [(bx - 0.34, eave - 1.50, z0 - 0.02), (bx + 0.34, eave - 1.50, z0 - 0.02),
                                (bx + 0.34, eave - 1.95, z0 - 0.68), (bx - 0.34, eave - 1.95, z0 - 0.68)],
                        TRIM, out_w=(0.0, 1.0, -0.6))
    for bz in (-8823.2, -8819.4):
        add_world_box(scene, ax1 - 0.02, base_y, bz - 0.28, ax1 + 0.52, gmin + 0.95, bz + 0.28, TOWER)
        emit_world_poly(scene, [(ax1 - 0.02, eave_a - 1.20, bz - 0.26), (ax1 - 0.02, eave_a - 1.20, bz + 0.26),
                                (ax1 + 0.58, eave_a - 1.56, bz + 0.26), (ax1 + 0.58, eave_a - 1.56, bz - 0.26)],
                        TRIM, out_w=(0.6, 1.0, 0.0))

    # --- Cycle 16: planted rockery / trimmed border hedge along nave south flank (as in real DOP20) ---
    try:
        for hseg, hsd in (((7609.6, -8805.2), (7615.0, -8805.2)), ((7617.2, -8805.2), (7622.6, -8805.2)),
                          ((7624.8, -8805.2), (7630.2, -8805.2)), ((7632.4, -8805.2), (7637.8, -8805.2))):
            add_compact_hedge(scene, [hseg[0], hseg[1]], height=0.78, width=0.62, seed=hsd)
        # north flank low border hedge (east of the kindergarten footprint x<=7620.8)
        for hseg, hsd in (((7622.4, -8835.6), (7627.8, -8835.6)), ((7629.8, -8835.6), (7635.2, -8835.6))):
            add_compact_hedge(scene, [hseg[0], hseg[1]], height=0.72, width=0.58, seed=hsd)
    except Exception as _eh16:
        print("erl hedge warn:", _eh16)

    # --- Cycle 16: Kirchplatz / west plaza paved forecourt (Muehlhaeuser Platz church apron) ---
    try:
        def _erl_skip(cx_, cz_):
            # keep paving clear of portal steps, portal columns & notice-board footing
            if 7602.4 < cx_ < 7607.2 and -8825.2 < cz_ < -8819.2:
                return True
            return False
        n_erl = _add_paver_rect(scene, 7594.0, 7607.2, -8832.6, -8808.8, 7, 13, skip_fn=_erl_skip, lift=0.042, alt_dark=True)
        # flat granite edging strips on the 3 outer edges (no raised curb ribbon on sloping ground -> 0 curb_wavy)
        add_world_box(scene, 7593.5, 178.2, -8832.8, 7593.72, 179.22, -8808.6, "BordsteinGranitDE", skip_bottom=True)
        add_world_box(scene, 7593.6, 178.2, -8808.8, 7607.2, 178.78, -8808.58, "BordsteinGranitDE", skip_bottom=True)
        add_world_box(scene, 7593.6, 178.2, -8832.82, 7607.2, 179.96, -8832.6, "BordsteinGranitDE", skip_bottom=True)
        # plaza bollards along south-east corners + 2 planters & a lamp at the square edge
        for (bx_, bz_) in ((7595.6, -8808.0), (7599.2, -8808.0), (7595.6, -8833.4), (7599.2, -8833.4)):
            add_compact_bollard(scene, bx_, bz_)
        for (px_, pz_, sd_) in ((7596.2, -8816.4, 161), (7596.2, -8827.2, 162)):
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (px_, pz_), clear_r=0.95, yaw=0.0,
                                 radius=0.68, height=0.54, with_shrub=True, seed=sd_)
        add_safe_lamp_row(scene, [(7597.6, -8806.6)], spacing=1.0, min_dedup_m=20.0, height=6.8)
        print(f"  [erl] Kirchplatz paver cells={n_erl}")
    except Exception as _ekp16:
        print("erl kirchplatz warn:", _ekp16)

    # --- Tall arched nave windows with tracery mullions (south & north) ---
    wy0 = gmin + 3.3
    wh = 4.1
    ww = 1.30
    # station centers between buttresses (7616.2, 7623.0, 7629.8) and 7608..7639
    win_xs = (7611.0, 7619.6, 7626.4, 7633.2, 7636.8)
    for wx_c in win_xs:
        for (zz, nz) in ((z1, 1.0), (z0, -1.0)):
            # dark glass body
            emit_plane_quad(scene, (wx_c, zz), 0.0, nz, wx_c, zz + nz * 0.03, wy0, ww, wh, 0.0,
                            "THA7WindowAtlasDE", uv=(0.05, 0.08, 0.45, 0.92))
            # Cycle 7: leaded-pane stained-glass atlas quad (single 4-vert face per window, behind stone tracery)
            _emit_uv_quad_world(scene, [
                (wx_c - ww * 0.5 + 0.08, wy0 + 0.10, zz + nz * 0.04),
                (wx_c + ww * 0.5 - 0.08, wy0 + 0.10, zz + nz * 0.04),
                (wx_c + ww * 0.5 - 0.08, wy0 + wh - 0.08, zz + nz * 0.04),
                (wx_c - ww * 0.5 + 0.08, wy0 + wh - 0.08, zz + nz * 0.04)],
                _make_stained_glass_mat(scene), (0.0, 0.0, nz), (0.0, 0.0, 1.0, 0.95))
            # Cycle 9: dark lead border frame around each stained-glass panel (4 slim strips)
            add_world_box(scene, wx_c - ww * 0.5 + 0.03, wy0 + 0.05, zz + nz * 0.03 - 0.03,
                          wx_c + ww * 0.5 - 0.03, wy0 + 0.13, zz + nz * 0.03 + 0.08, DARK)
            add_world_box(scene, wx_c - ww * 0.5 + 0.03, wy0 + wh - 0.11, zz + nz * 0.03 - 0.03,
                          wx_c + ww * 0.5 - 0.03, wy0 + wh - 0.03, zz + nz * 0.03 + 0.08, DARK)
            for _sx in (-1.0, 1.0):
                _xb = wx_c + _sx * (ww * 0.5 - 0.06)
                add_world_box(scene, _xb - 0.05, wy0 + 0.10, zz + nz * 0.03 - 0.03,
                              _xb + 0.05, wy0 + wh - 0.08, zz + nz * 0.03 + 0.08, DARK)
            # central stone tracery mullion + transoms over the stained glass
            add_world_box(scene, wx_c - 0.045, wy0 + 0.10, zz + nz * 0.02 - 0.05,
                          wx_c + 0.045, wy0 + wh - 0.05, zz + nz * 0.02 + 0.11, TRIM)
            for tyy in (wy0 + wh * 0.36, wy0 + wh * 0.68):
                add_world_box(scene, wx_c - ww * 0.5 + 0.06, tyy - 0.035, zz + nz * 0.02 - 0.05,
                              wx_c + ww * 0.5 - 0.06, tyy + 0.035, zz + nz * 0.02 + 0.10, TRIM)
            # pointed arch header (triangular pediment-like gable)
            y_arch = wy0 + wh
            # Cycle 8: stained-glass quads in the pointed arch head (left + right halves, stone mullion between)
            _sga = _make_stained_glass_mat(scene)
            _emit_uv_quad_world(scene, [
                (wx_c - ww * 0.46, y_arch + 0.02, zz + nz * 0.045),
                (wx_c - 0.02, y_arch + 0.02, zz + nz * 0.045),
                (wx_c - 0.02, y_arch + 0.74, zz + nz * 0.045),
                (wx_c - ww * 0.46, y_arch + 0.04, zz + nz * 0.045)],
                _sga, (0.0, 0.0, nz), (0.0, 0.0, 1.0, 0.42))
            _emit_uv_quad_world(scene, [
                (wx_c + 0.02, y_arch + 0.02, zz + nz * 0.045),
                (wx_c + ww * 0.46, y_arch + 0.02, zz + nz * 0.045),
                (wx_c + ww * 0.46, y_arch + 0.04, zz + nz * 0.045),
                (wx_c + 0.02, y_arch + 0.74, zz + nz * 0.045)],
                _sga, (0.0, 0.0, nz), (0.0, 0.0, 1.0, 0.42))
            # arch stone surround (left + right raking cornices + stone apex)
            add_world_box(scene, wx_c - ww * 0.5 - 0.10, y_arch - 0.06, zz + nz * 0.02 - 0.06,
                          wx_c - ww * 0.5 + 0.02, y_arch + 0.08, zz + nz * 0.02 + 0.14, TRIM)
            add_world_box(scene, wx_c + ww * 0.5 - 0.02, y_arch - 0.06, zz + nz * 0.02 - 0.06,
                          wx_c + ww * 0.5 + 0.10, y_arch + 0.08, zz + nz * 0.02 + 0.14, TRIM)
            add_world_box(scene, wx_c - 0.05, y_arch - 0.02, zz + nz * 0.02 - 0.05,
                          wx_c + 0.05, y_arch + 0.86, zz + nz * 0.02 + 0.12, TRIM)
            # stone tracery: 3 vertical mullions + 3 horizontal transoms + stone surround
            for du in (-0.34, 0.0, 0.34):
                add_world_box(scene, wx_c + du - 0.035, wy0, zz + nz * 0.02 - 0.05,
                              wx_c + du + 0.035, wy0 + wh, zz + nz * 0.02 + 0.05, "CorniceStoneDE")
            for k in range(1, 4):
                ty = wy0 + wh * k / 4.0
                emit_plane_quad(scene, (wx_c, zz), 0.0, nz, wx_c, zz + nz * 0.055,
                                ty, ww, 0.09, 0.0, "CorniceStoneDE")
            # stone sill + frame side posts
            add_world_box(scene, wx_c - ww * 0.5 - 0.10, wy0 - 0.16, zz + nz * 0.02 - 0.06,
                          wx_c + ww * 0.5 + 0.10, wy0, zz + nz * 0.02 + 0.16, TRIM)
            for s in (-1.0, 1.0):
                add_world_box(scene, wx_c + s * (ww * 0.5 + 0.05) - 0.06, wy0, zz + nz * 0.02 - 0.05,
                              wx_c + s * (ww * 0.5 + 0.05) + 0.06, wy0 + wh, zz + nz * 0.02 + 0.05, TRIM)
            # gable pediment fill over arch
            emit_world_poly(scene, [(wx_c - ww * 0.5 - 0.1, y_arch, zz + nz * 0.03),
                                    (wx_c + ww * 0.5 + 0.1, y_arch, zz + nz * 0.03),
                                    (wx_c, y_arch + 1.25, zz + nz * 0.03)], TRIM, out_w=(0.0, 0.2, nz))
            emit_world_poly(scene, [(wx_c - ww * 0.5 + 0.05, y_arch + 0.05, zz + nz * 0.05),
                                    (wx_c + ww * 0.5 - 0.05, y_arch + 0.05, zz + nz * 0.05),
                                    (wx_c, y_arch + 0.95, zz + nz * 0.05)], DARK, out_w=(0.0, 0.2, nz))

    # tower west lancet + upper paired louver + annex east window
    emit_plane_window(scene, (tx0, tcz), -1.0, 0.0, tx0, tcz, gmin + 8.4, 1.55, 2.9, "DarkMetalFrameDE", style="framed")
    emit_plane_window(scene, (tx1, tcz), 1.0, 0.0, tx1, tcz, gmin + 8.4, 1.3, 2.9, "DarkMetalFrameDE", style="framed")
    emit_plane_window(scene, (tcx, tz1), 0.0, 1.0, tcx, tz1, gmin + 11.0, 1.15, 2.2, "DarkMetalFrameDE", style="framed")
    emit_plane_window(scene, (tcx, tz0), 0.0, -1.0, tcx, tz0, gmin + 11.0, 1.15, 2.2, "DarkMetalFrameDE", style="framed")
    emit_plane_window(scene, (ax1, -8821.2), 1.0, 0.0, ax1, -8821.2, gmin + 2.9, 1.15, 2.7, DARK, style="framed")

    # --- Stepped west portal with stone surround, canopy, portal columns, plaque and steps ---
    portal_z = tcz
    emit_plane_quad(scene, (tx0, portal_z), -1.0, 0.0, tx0 - 0.05, portal_z, gmin + 0.35, 3.05, 3.55, 0.0, TRIM)
    emit_plane_quad(scene, (tx0, portal_z), -1.0, 0.0, tx0 - 0.09, portal_z, gmin + 0.65, 1.95, 2.55, 0.0, DARK)
    emit_plane_quad(scene, (tx0, portal_z), -1.0, 0.0, tx0 - 0.12, portal_z, gmin + 0.72, 0.06, 2.40, 0.0, "GalvSteelDE")
    # flanking columns
    for dz in (-1.15, 1.15):
        add_world_box(scene, tx0 - 0.42, gmin - 0.3, portal_z + dz - 0.20, tx0 - 0.05, gmin + 3.2, portal_z + dz + 0.20, TOWER)
    # projecting canopy slab
    add_world_box(scene, tx0 - 1.75, gmin + 3.85, portal_z - 1.95, tx0 + 0.02, gmin + 4.12, portal_z + 1.95, SLATE)
    # three wide stone steps descending west
    add_world_box(scene, tx0 - 1.55, base_y, portal_z - 1.65, tx0, gmin + 0.22, portal_z + 1.65, TRIM)
    add_world_box(scene, tx0 - 2.25, base_y, portal_z - 1.80, tx0 - 1.55, gmin + 0.10, portal_z + 1.80, TRIM)
    add_world_box(scene, tx0 - 2.95, base_y, portal_z - 1.95, tx0 - 2.25, gmin - 0.02, portal_z + 1.95, TRIM)
    # freestanding stone church notice board / sign
    add_world_box(scene, tx0 - 2.85, gmin - 0.3, portal_z + 3.15, tx0 - 2.65, gmin + 1.75, portal_z + 3.20, "DarkMetalFrameDE")
    add_world_box(scene, tx0 - 2.92, gmin - 0.3, portal_z + 2.75, tx0 - 2.86, gmin + 1.95, portal_z + 3.60, "plaster_cream_de")
    # --- Cycle 6: entrance signage: bronze plaque above portal + stone lintel inscription + open-hours board ---
    try:
        plq_key = _make_crisp_sign_mat(scene, "ERLOESERKIRCHE", (34, 58, 46), (232, 214, 150))
        _emit_uv_quad_world(scene, [
            (tx0 - 2.60, gmin + 1.30, portal_z - 0.80),
            (tx0 - 2.60, gmin + 1.30, portal_z + 0.80),
            (tx0 - 2.60, gmin + 1.78, portal_z + 0.80),
            (tx0 - 2.60, gmin + 1.78, portal_z - 0.80)], plq_key, (-1.0, 0.0, 0.0))
        add_world_box(scene, tx0 - 2.64, gmin + 1.24, portal_z - 0.88, tx0 - 2.58, gmin + 1.84, portal_z + 0.88, "BronzePlaqueDE")
        hrs_key = _make_crisp_sign_mat(scene, "GOTTESDIENST SO 10:00", (236, 232, 220), (30, 42, 34))
        _emit_uv_quad_world(scene, [
            (tx0 - 2.95, gmin + 0.95, portal_z + 2.80),
            (tx0 - 2.95, gmin + 0.95, portal_z + 3.56),
            (tx0 - 2.95, gmin + 1.62, portal_z + 3.56),
            (tx0 - 2.95, gmin + 1.62, portal_z + 2.80)], hrs_key, (-1.0, 0.0, 0.0))
    except Exception as _esg:
        print("erl sign warn:", _esg)
    # --- Cycle 6: enhanced tower clock: gold bezel ring + hour ticks + red minute hand per face ---
    try:
        for (nx, nz, px, pz) in ((0.0, 1.0, tcx, tz1 + 0.06), (0.0, -1.0, tcx, tz0 - 0.06),
                                 (-1.0, 0.0, tx0 - 0.06, tcz), (1.0, 0.0, tx1 + 0.06, tcz)):
            cy_ = gmin + 18.07
            # hour ticks (12) around the face; the face quad spans [cy_-0.75 .. cy_+0.75]
            for ti_ in range(12):
                ang_ = ti_ * math.tau / 12.0
                yy_ = cy_ + math.cos(ang_) * 0.62
                if abs(nx) > 0.5:
                    # face normal +-x: horizontal axis is world z
                    off_ = math.sin(ang_) * 0.62
                    emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.155, pz + nz * 0.155, yy_ - 0.05, 0.055, 0.10, 0.0, DARK)
                else:
                    emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.155, pz + nz * 0.155, yy_ - 0.05, 0.09, 0.10, 0.0, DARK)
            # Cycle 11: gold hour hand (horizontal, 0.42 long) + Cycle 10 red minute hand (vertical)
            if abs(nx) > 0.5:
                emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.158, pz + nz * 0.158, cy_ - 0.04, 0.46, 0.09, 0.0, "GoldCrossDE")
                emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.165, pz + nz * 0.165, cy_ + 0.10, 0.10, 0.56, 0.0, "RedSteelDE")
            else:
                emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.158, pz + nz * 0.158, cy_ - 0.04, 0.09, 0.46, 0.0, "GoldCrossDE")
                emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.165, pz + nz * 0.165, cy_ + 0.10, 0.56, 0.10, 0.0, "RedSteelDE")
            # Cycle 12: gold centre hub detail
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.175, pz + nz * 0.175, cy_ + 0.015, 0.18, 0.18, 0.0, "GoldCrossDE")
            # gold bezel top/bottom/left/right strips
            if abs(nx) > 0.5:
                for sy_ in (-0.80, 0.78):
                    emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.145, pz + nz * 0.145, cy_ + sy_, 0.12, 1.72, 0.0, "GoldCrossDE")
            else:
                for sy_ in (-0.80, 0.78):
                    emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.145, pz + nz * 0.145, cy_ + sy_, 1.72, 0.12, 0.0, "GoldCrossDE")
    except Exception as _ec:
        print("erl clock warn:", _ec)

    # --- Cycle 16: enhance tower belfry + portal + PV array legibility (real DRL aerial & street views) ---
    try:
        # tower shaft paired round-arched recessed panels below belfry (all 4 faces)
        for (nx_, nz_, px_, pz_) in ((0.0, 1.0, tcx, tz1 + 0.06), (0.0, -1.0, tcx, tz0 - 0.06),
                                     (-1.0, 0.0, tx0 - 0.06, tcz), (1.0, 0.0, tx1 + 0.06, tcz)):
            emit_plane_quad(scene, (px_, pz_), nx_, nz_, px_ + nx_ * 0.07, pz_ + nz_ * 0.07,
                            gmin + 15.7, 1.22, 2.25, 0.0, "ConcreteWarmDE")
            emit_plane_quad(scene, (px_, pz_), nx_, nz_, px_ + nx_ * 0.10, pz_ + nz_ * 0.10,
                            gmin + 15.95, 0.92, 1.80, 0.0, "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.95, 0.95))
            # slender stone arch mullion
            emit_plane_quad(scene, (px_, pz_), nx_, nz_, px_ + nx_ * 0.12, pz_ + nz_ * 0.12,
                            gmin + 15.95, 0.07, 1.80, 0.0, TRIM)
        # bolder spire corner pinnacles with stone collars
        for sx_ in (sp0x + 0.22, sp1x - 0.22):
            for sz_ in (sp0z + 0.22, sp1z - 0.22):
                add_world_box(scene, sx_ - 0.34, belfry_top + 0.90, sz_ - 0.34, sx_ + 0.34, belfry_top + 1.16, sz_ + 0.34, TRIM)
        # warm timber-framed west portal doors (replaces flat dark quad with panelled oak leaves + arch transom)
        pz0_, pz1_ = portal_z - 0.96, portal_z + 0.96
        add_world_box(scene, tx0 - 0.16, gmin + 0.35, pz0_, tx0 - 0.09, gmin + 2.62, portal_z - 0.03, "PortalTimberDE")
        add_world_box(scene, tx0 - 0.16, gmin + 0.35, portal_z + 0.03, tx0 - 0.09, gmin + 2.62, pz1_, "PortalTimberDE")
        # iron strap hinges + door handles
        for hy_ in (gmin + 0.85, gmin + 1.75):
            add_world_box(scene, tx0 - 0.19, hy_, pz0_ + 0.10, tx0 - 0.15, hy_ + 0.07, portal_z - 0.12, DARK)
            add_world_box(scene, tx0 - 0.19, hy_, portal_z + 0.12, tx0 - 0.15, hy_ + 0.07, pz1_ - 0.10, DARK)
        add_world_box(scene, tx0 - 0.21, gmin + 1.10, portal_z - 0.20, tx0 - 0.17, gmin + 1.38, portal_z - 0.12, "GoldCrossDE")
        add_world_box(scene, tx0 - 0.21, gmin + 1.10, portal_z + 0.12, tx0 - 0.17, gmin + 1.38, portal_z + 0.20, "GoldCrossDE")
        # stained-glass semicircular tympanum above doors
        _emit_uv_quad_world(scene, [
            (tx0 - 0.14, gmin + 2.68, portal_z - 0.80),
            (tx0 - 0.14, gmin + 2.68, portal_z + 0.80),
            (tx0 - 0.14, gmin + 3.30, portal_z + 0.80),
            (tx0 - 0.14, gmin + 3.30, portal_z - 0.80)],
            _make_stained_glass_mat(scene), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.52))
    except Exception as _e16:
        print("erl c16 detail warn:", _e16)

    # --- Cycle 16: site and tower collision boxes ---
    try:
        scene.register_collision_box(f"{scene.name}_nave", "building", ncx, ncz, 33.4, 16.6, 0.0, gmin, 14.8)
        scene.register_collision_box(f"{scene.name}_tower", "building", tcx, tcz, 7.2, 7.2, 0.0, gmin, 32.0)
    except Exception as e:
        print("collision warn:", e)
    return {"gmin": gmin, "apex": apex_y}


# ---------------------------------------------------------------------------
# HERO 2: Versoehnungskirche + Glockentraeger (SE-E)
# ---------------------------------------------------------------------------

def add_versoehnungskirche(scene):
    """1965-67 flat-roof community hall complex + 1993 free-standing concrete bell carrier."""
    x0, x1 = 8215.0, 8236.4
    z0, z1 = -9338.8, -9316.8
    hcx, hcz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)

    ys = []
    for i in range(5):
        for j in range(5):
            wx = x0 + (x1 - x0) * i / 4.0
            wz = z0 + (z1 - z0) * j / 4.0
            ys.append(float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
    gmin = min(ys)
    base_y = gmin - 1.5

    WALL = "plaster_cream_de"
    CONC = "ConcreteLightDE"
    ROOF = "RoofWhiteDE"
    DARK = "DarkMetalFrameDE"
    TRIM = "CorniceStoneDE"

    eave = gmin + 9.15
    add_world_box(scene, x0, base_y, z0, x1, eave, z1, WALL)
    # stone plinth band
    add_world_box(scene, x0 - 0.06, base_y, z0 - 0.06, x1 + 0.06, gmin + 0.65, z1 + 0.06, CONC)
    # deep fascia band under roof
    add_world_box(scene, x0 - 0.30, eave - 0.48, z0 - 0.30, x1 + 0.30, eave, z1 + 0.30, "plaster_grey_de")
    # Cycle 6: stone string courses (mid-wall + sill line) and sill-ledger bands tying windows
    add_world_box(scene, x0 - 0.07, gmin + 3.95, z0 - 0.07, x1 + 0.07, gmin + 4.12, z1 + 0.07, TRIM)
    add_world_box(scene, x0 - 0.07, gmin + 6.30, z0 - 0.07, x1 + 0.07, gmin + 6.46, z1 + 0.07, TRIM)
    for bx_ in (x0 + 1.2, hcx - 3.5, hcx + 3.5, x1 - 1.2):
        add_world_box(scene, bx_ - 0.22, base_y, z0 - 0.30, bx_ + 0.22, eave - 0.55, z0 + 0.04, TRIM)
        add_world_box(scene, bx_ - 0.22, base_y, z1 - 0.04, bx_ + 0.22, eave - 0.55, z1 + 0.30, TRIM)
    # bright flat roof slab (slightly darker edge trim)
    add_world_box(scene, x0 - 0.38, eave, z0 - 0.38, x1 + 0.38, eave + 0.24, z1 + 0.38, ROOF)
    add_world_box(scene, x0 - 0.42, eave + 0.24, z0 - 0.42, x1 + 0.42, eave + 0.32, z1 + 0.42, "plaster_grey_de")
    # raised central roof monitor / lantern
    add_world_box(scene, 8220.6, eave + 0.32, -9334.2, 8231.2, eave + 1.18, -9321.4, WALL)
    add_world_box(scene, 8220.3, eave + 1.18, -9334.5, 8231.5, eave + 1.34, -9321.1, ROOF)
    # clerestory strip on monitor south & north & west faces
    for (nx, nz, px, pz) in ((0.0, 1.0, 8225.9, -9321.4), (0.0, -1.0, 8225.9, -9334.2),
                             (-1.0, 0.0, 8220.6, -9327.8), (1.0, 0.0, 8231.2, -9327.8)):
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.04, pz + nz * 0.04,
                        eave + 0.50, 7.6 if abs(nz) > 0.5 else 9.5, 0.48, 0.0, "THA7WindowAtlasDE",
                        uv=(0.02, 0.2, 0.48, 0.8))
        # monitor mullions
        n_m = 6 if abs(nz) > 0.5 else 4
        ww = 7.6 if abs(nz) > 0.5 else 9.5
        for k in range(n_m + 1):
            if abs(nz) > 0.5:
                mx = 8220.6 + ww * k / n_m
                add_world_box(scene, mx - 0.04, eave + 0.48, pz + nz * 0.03 - 0.03,
                              mx + 0.04, eave + 1.02, pz + nz * 0.03 + 0.03, WALL)
            else:
                mz = -9334.2 + ww * k / n_m
                add_world_box(scene, px + nx * 0.03 - 0.03, eave + 0.48, mz - 0.04,
                              px + nx * 0.03 + 0.03, eave + 1.02, mz + 0.04, WALL)

    # --- South & North ribbon window bands with deep stone frames, mullions and reveals ---
    for (zz, nz) in ((z1, 1.0), (z0, -1.0)):
        for wy0, wh, ww in ((gmin + 4.30, 1.45, 15.6), (gmin + 6.55, 1.52, 15.6)):
            # projecting stone sill & lintel
            add_world_box(scene, x0 + 0.8, wy0 - 0.14, zz + nz * 0.02 - 0.08,
                          x1 - 0.8, wy0, zz + nz * 0.02 + 0.16, TRIM)
            add_world_box(scene, x0 + 0.8, wy0 + wh, zz + nz * 0.02 - 0.08,
                          x1 - 0.8, wy0 + wh + 0.16, zz + nz * 0.02 + 0.16, TRIM)
            # glass band
            emit_plane_quad(scene, (hcx, zz), 0.0, nz, hcx, zz + nz * 0.05, wy0, ww, wh, 0.0,
                            "THA7WindowAtlasDE", uv=(0.02, 0.12, 0.48, 0.88))
            # white/dark vertical mullions
            for k in range(6):
                mx = x0 + 2.0 + (x1 - x0 - 4.0) * k / 5.0
                add_world_box(scene, mx - 0.065, wy0, zz + nz * 0.05 - 0.035,
                              mx + 0.065, wy0 + wh, zz + nz * 0.05 + 0.035, "WhiteFrameDE")
            # horizontal transom
            emit_plane_quad(scene, (hcx, zz), 0.0, nz, hcx, zz + nz * 0.075,
                            wy0 + wh * 0.55, ww, 0.08, 0.0, "WhiteFrameDE")

    # --- East tall slit windows with deep white frames (visible from Hummelweg) ---
    for wz_c in (-9322.8, -9326.6, -9330.4, -9334.2):
        # stone surround
        add_world_box(scene, x1 + 0.02, gmin + 3.6, wz_c - 0.78, x1 + 0.14, gmin + 8.2, wz_c - 0.52, TRIM)
        add_world_box(scene, x1 + 0.02, gmin + 3.6, wz_c + 0.52, x1 + 0.14, gmin + 8.2, wz_c + 0.78, TRIM)
        add_world_box(scene, x1 + 0.02, gmin + 3.45, wz_c - 0.78, x1 + 0.18, gmin + 3.65, wz_c + 0.78, TRIM)
        # Cycle 7: leaded-pane stained-glass atlas quad
        _emit_uv_quad_world(scene, [
            (x1 + 0.05, gmin + 3.72, wz_c - 0.44),
            (x1 + 0.05, gmin + 3.72, wz_c + 0.44),
            (x1 + 0.05, gmin + 8.12, wz_c + 0.44),
            (x1 + 0.05, gmin + 8.12, wz_c - 0.44)],
            _make_stained_glass_mat(scene), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 1.0))
        # central vertical frame mullion
        add_world_box(scene, x1 + 0.04, gmin + 3.65, wz_c - 0.04, x1 + 0.11, gmin + 8.2, wz_c + 0.04, TRIM)
        for k in range(1, 4):
            ty = gmin + 3.65 + 4.55 * k / 4.0
            add_world_box(scene, x1 + 0.04, ty - 0.035, wz_c - 0.46, x1 + 0.11, ty + 0.035, wz_c + 0.46, "WhiteFrameDE")

    # --- Cycle 7: west-wall stained-glass slit windows flanking the entrance (stone surrounds) ---
    for wz_w in (-9334.6, -9333.4, -9326.6, -9325.4):
        if not (z0 + 0.8 < wz_w < z1 - 0.8):
            continue
        add_world_box(scene, x0 - 0.14, gmin + 3.5, wz_w - 0.44, x0 - 0.02, gmin + 8.0, wz_w - 0.30, TRIM)
        add_world_box(scene, x0 - 0.14, gmin + 3.5, wz_w + 0.30, x0 - 0.02, gmin + 8.0, wz_w + 0.44, TRIM)
        add_world_box(scene, x0 - 0.16, gmin + 3.34, wz_w - 0.50, x0 - 0.02, gmin + 3.52, wz_w + 0.50, TRIM)
        _emit_uv_quad_world(scene, [
            (x0 - 0.05, gmin + 3.56, wz_w + 0.30),
            (x0 - 0.05, gmin + 3.56, wz_w - 0.30),
            (x0 - 0.05, gmin + 7.96, wz_w - 0.30),
            (x0 - 0.05, gmin + 7.96, wz_w + 0.30)],
            _make_stained_glass_mat(scene), (-1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 1.0))

    # --- East auxiliary glass door + canopy + name plaque ---
    add_world_box(scene, x1 - 0.02, gmin + 2.2, -9328.2, x1 + 0.16, gmin + 5.4, -9327.7, TRIM)
    add_world_box(scene, x1 - 0.02, gmin + 2.2, -9324.1, x1 + 0.16, gmin + 5.4, -9323.6, TRIM)
    add_world_box(scene, x1 - 0.02, gmin + 5.35, -9328.2, x1 + 0.16, gmin + 5.65, -9323.6, TRIM)
    emit_plane_quad(scene, (x1, -9325.9), 1.0, 0.0, x1 + 0.05, -9325.9, gmin + 2.25, 3.9, 3.05, 0.0, DARK)
    for dz2 in (-9327.0, -9325.9, -9324.8):
        emit_plane_quad(scene, (x1, dz2), 1.0, 0.0, x1 + 0.07, dz2, gmin + 2.35, 0.80, 2.85, 0.0,
                        "THA7WindowAtlasDE", uv=(0.05, 0.05, 0.45, 0.95))
    add_world_box(scene, x1, gmin + 5.75, -9328.8, x1 + 1.35, gmin + 5.95, -9323.0, CONC)

    # --- West entrance (slope side) with door, glass sidelights, canopy, steps ---
    ent_z = -9330.0
    ent_y = gmin + 2.0
    emit_plane_quad(scene, (x0, ent_z), -1.0, 0.0, x0 - 0.04, ent_z, ent_y, 3.4, 2.55, 0.0, DARK)
    emit_plane_quad(scene, (x0, ent_z), -1.0, 0.0, x0 - 0.08, ent_z, ent_y + 0.08, 1.35, 2.32, 0.0, "THA7WindowAtlasDE",
                    uv=(0.05, 0.05, 0.45, 0.95))
    emit_plane_quad(scene, (x0, ent_z), -1.0, 0.0, x0 - 0.08, ent_z - 1.05, ent_y + 0.08, 0.85, 2.32, 0.0, "THA7WindowAtlasDE",
                    uv=(0.05, 0.05, 0.45, 0.95))
    emit_plane_quad(scene, (x0, ent_z), -1.0, 0.0, x0 - 0.08, ent_z + 1.05, ent_y + 0.08, 0.85, 2.32, 0.0, "THA7WindowAtlasDE",
                    uv=(0.05, 0.05, 0.45, 0.95))
    # door frame mullions
    for dz2 in (-1.18, -0.58, 0.0, 0.58, 1.18):
        add_world_box(scene, x0 - 0.11, ent_y, ent_z + dz2 - 0.04, x0 - 0.04, ent_y + 2.42, ent_z + dz2 + 0.04, "WhiteFrameDE")
    add_world_box(scene, x0 - 0.11, ent_y + 2.40, ent_z - 1.2, x0 - 0.04, ent_y + 2.52, ent_z + 1.2, "WhiteFrameDE")
    # flat cantilevered entrance canopy
    add_world_box(scene, x0 - 1.55, ent_y + 2.75, ent_z - 2.6, x0 + 0.05, ent_y + 2.98, ent_z + 2.6, CONC)
    # broad entrance steps buried to terrain
    add_world_box(scene, x0 - 2.35, base_y, ent_z - 2.4, x0, ent_y + 0.02, ent_z + 2.4, CONC)
    add_world_box(scene, x0 - 1.75, base_y, ent_z - 2.2, x0, ent_y + 0.22, ent_z + 2.2, CONC)
    for pz in (ent_z - 2.9, ent_z + 2.9):
        add_world_box(scene, x0 - 2.4, base_y, pz - 0.22, x0 - 1.95, ent_y + 1.1, pz + 0.22, CONC)

    # Cycle 6: entrance signage (name fascia on canopy + open-hours board by the west steps)
    try:
        vkey = _make_crisp_sign_mat(scene, "VERSOEHNUNGSKIRCHE", (36, 70, 58), (240, 232, 206))
        _emit_uv_quad_world(scene, [
            (x0 - 1.56, ent_y + 2.30, ent_z - 1.55),
            (x0 - 1.56, ent_y + 2.30, ent_z + 1.55),
            (x0 - 1.56, ent_y + 2.74, ent_z + 1.55),
            (x0 - 1.56, ent_y + 2.74, ent_z - 1.55)], vkey, (-1.0, 0.0, 0.0))
        hkey = _make_crisp_sign_mat(scene, "OFFEN DI-SA 10-18 UHR", (234, 230, 220), (34, 42, 38))
        g_b = float(scene.fsb.surface_y(x0 - 3.1, ent_z + 3.6, mode="max_ground"))
        add_world_box(scene, x0 - 3.16, g_b - 0.35, ent_z + 3.10, x0 - 3.06, g_b + 1.45, ent_z + 4.10, "DarkMetalFrameDE")
        _emit_uv_quad_world(scene, [
            (x0 - 3.18, g_b + 0.95, ent_z + 3.16),
            (x0 - 3.18, g_b + 0.95, ent_z + 4.04),
            (x0 - 3.18, g_b + 1.40, ent_z + 4.04),
            (x0 - 3.18, g_b + 1.40, ent_z + 3.16)], hkey, (-1.0, 0.0, 0.0))
    except Exception as _evs:
        print("vers sign warn:", _evs)

    # north wall windows (back side facing Glockentraeger)
    for wx_c in (8218.4, 8222.4, 8226.4, 8233.2):
        emit_plane_window(scene, (wx_c, z0), 0.0, -1.0, wx_c, z0, gmin + 4.9, 1.55, 1.95, DARK, style="framed")

    # --- Free-standing Glockentraeger (bell tower) ---
    tcx, tcz = 8229.1, -9313.4
    th = 1.8
    t_base = gmin - 1.2
    t_mid1 = gmin + 7.6
    t_mid2 = gmin + 10.5
    t_top = gmin + 13.6
    # Cycle 16: round concrete piers (real bell carrier has 4 circular/octagonal concrete shafts, not square boxes)
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            px, pz = tcx + sx * (th - 0.30), tcz + sz * (th - 0.30)
            add_cyl_world(scene, px, pz, t_base, t_top, 0.31, CONC, segs=10, cap_top=True)
            # subtly chamfered base plinth collar
            add_world_box(scene, px - 0.37, t_base, pz - 0.37, px + 0.37, gmin + 0.55, pz + 0.37, CONC)
    add_world_box(scene, tcx - th - 0.08, t_mid1 - 0.24, tcz - th - 0.08, tcx + th + 0.08, t_mid1 + 0.14, tcz + th + 0.08, CONC)
    add_world_box(scene, tcx - th - 0.08, t_mid2 - 0.22, tcz - th - 0.08, tcx + th + 0.08, t_mid2 + 0.14, tcz + th + 0.08, CONC)
    add_world_box(scene, tcx - th - 0.16, t_top - 0.28, tcz - th - 0.16, tcx + th + 0.16, t_top + 0.12, tcz + th + 0.16, CONC)
    for (nx, nz, px, pz) in ((0.0, 1.0, tcx, tcz + th - 0.30), (0.0, -1.0, tcx, tcz - th + 0.30),
                             (-1.0, 0.0, tcx - th + 0.30, tcz), (1.0, 0.0, tcx + th - 0.30, tcz)):
        emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.05, pz + nz * 0.05,
                        t_mid2 + 0.35, 1.95, 2.15, 0.0, DARK)
        for k in range(4):
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.06, pz + nz * 0.06,
                            t_mid2 + 0.55 + k * 0.48, 1.90, 0.07, 0.0, "GalvSteelDE")
    # Cycle 16: horizontal steel tie rods connecting piers (real 1993 timber/steel & concrete bell carrier)
    for ty in (gmin + 2.7, gmin + 5.2, gmin + 8.6):
        add_world_box(scene, tcx - th + 0.20, ty - 0.05, tcz + th - 0.38, tcx + th - 0.20, ty + 0.05, tcz + th - 0.22, "CatenaryMastDE", skip_bottom=True)
        add_world_box(scene, tcx - th + 0.20, ty - 0.05, tcz - th + 0.22, tcx + th - 0.20, ty + 0.05, tcz - th + 0.38, "CatenaryMastDE", skip_bottom=True)
        add_world_box(scene, tcx - th + 0.22, ty - 0.05, tcz - th + 0.20, tcx - th + 0.38, ty + 0.05, tcz + th - 0.20, "CatenaryMastDE", skip_bottom=True)
        add_world_box(scene, tcx + th - 0.38, ty - 0.05, tcz - th + 0.20, tcx + th - 0.22, ty + 0.05, tcz + th - 0.20, "CatenaryMastDE", skip_bottom=True)
    # Cycle 6: Glockentraeger clock faces (gold bezel, ivory face, dark hands) on all 4 sides
    try:
        for (nx, nz, px, pz) in ((0.0, 1.0, tcx, tcz + th - 0.30), (0.0, -1.0, tcx, tcz - th + 0.30),
                                 (-1.0, 0.0, tcx - th + 0.30, tcz), (1.0, 0.0, tcx + th - 0.30, tcz)):
            cky0 = t_mid2 - 3.9
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.08, pz + nz * 0.08, cky0 - 0.12, 1.54, 1.54, 0.0, "GoldCrossDE")
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.10, pz + nz * 0.10, cky0, 1.30, 1.30, 0.0, "ClockFaceDE")
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.12, pz + nz * 0.12, cky0 + 0.55, 0.08, 0.58, 0.0, DARK)
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.12, pz + nz * 0.12, cky0 + 0.60, 0.42, 0.08, 0.0, DARK)
            # Cycle 11: gold hour hand (shorter, below centre) behind the red minute hand
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.126, pz + nz * 0.126, cky0 + 0.04, 0.085, 0.38, 0.0, "GoldCrossDE")
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.13, pz + nz * 0.13, cky0 + 0.08, 0.07, 0.50, 0.0, "RedSteelDE")
            # Cycle 12: gold centre hub detail on Glockenträger clock faces
            emit_plane_quad(scene, (px, pz), nx, nz, px + nx * 0.138, pz + nz * 0.138, cky0 + 0.575, 0.16, 0.16, 0.0, "GoldCrossDE")
    except Exception as _evc:
        print("vers clock warn:", _evc)

    # Cycle 8: bronze dedication plaque on south pier + fine bell-louver slats in the upper opening
    try:
        _pkey = _make_crisp_sign_mat(scene, "GLOCKENTRAEGER 1993", (40, 52, 42), (226, 204, 146))
        # Cycle 9: larger plaque (1.0 m wide, placed on the south pier face)
        add_world_box(scene, tcx - 0.50, t_mid2 - 3.05, tcz + th - 0.36, tcx + 0.50, t_mid2 - 2.40, tcz + th - 0.26, "BronzePlaqueDE")
        _emit_uv_quad_world(scene, [
            (tcx + 0.46, t_mid2 - 3.0, tcz + th - 0.25),
            (tcx - 0.46, t_mid2 - 3.0, tcz + th - 0.25),
            (tcx - 0.46, t_mid2 - 2.45, tcz + th - 0.25),
            (tcx + 0.46, t_mid2 - 2.45, tcz + th - 0.25)],
            _pkey, (0.0, 0.0, 1.0))
        for k_ in range(5):
            add_world_box(scene, tcx - 0.90, t_mid2 + 0.62 + k_ * 0.30, tcz - th + 0.10,
                          tcx + 0.90, t_mid2 + 0.68 + k_ * 0.30, tcz - th + 0.20, "LouverSlateDE", skip_bottom=True)
    except Exception as _epl:
        print("glockentraeger plaque warn:", _epl)

    # bronze bell + clapper + yoke
    # Cycle 9: raise bell 0.30 m so it reads clearly from below
    add_world_box(scene, tcx - 0.48, t_mid2 + 0.45, tcz - 0.48, tcx + 0.48, t_mid2 + 1.65, tcz + 0.48, "BronzeBellDE")
    add_world_box(scene, tcx - 0.58, t_mid2 + 1.65, tcz - 0.10, tcx + 0.58, t_mid2 + 1.78, tcz + 0.10, "DarkMetalFrameDE")
    add_world_box(scene, tcx - 0.10, t_mid2 + 1.55, tcz - 0.10, tcx + 0.10, t_mid2 + 1.68, tcz + 0.10, "GoldCrossDE")
    add_world_box(scene, tcx - 0.06, t_top + 0.20, tcz - 0.06, tcx + 0.06, t_top + 1.95, tcz + 0.06, "GoldCrossDE")
    add_world_box(scene, tcx - 0.42, t_top + 1.28, tcz - 0.06, tcx + 0.42, t_top + 1.40, tcz + 0.06, "GoldCrossDE")
    # Cycle 10: gold finial orb + spike on the bell carrier apex
    add_cyl_world(scene, tcx, tcz, t_top + 1.46, t_top + 1.66, 0.14, "GoldCrossDE", segs=8, cap_top=True)
    add_cyl_world(scene, tcx, tcz, t_top + 1.66, t_top + 2.05, 0.035, "GoldCrossDE", segs=5, cap_top=True)

    # --- Cycle 16: planted Kirchwiese (church lawn) ---
    # Quarzit-Symbolstein (per real DOP20 + Wikipedia: large quartzite boulder on the west church lawn
    # with a bronze Cross-Heart-Anchor relief plaque — Glaube, Liebe, Hoffnung)
    sx_c, sz_c = 8209.8, -9326.2
    g_s = float(scene.fsb.surface_y(sx_c, sz_c, mode="max_ground"))
    # faceted rough-hewn quartzite monolith (tapered irregular prism, ~2.0 m tall x 1.7 m wide)
    rock_levels = [
        (g_s - 0.45, 0.98, 0.64, 0.00),
        (g_s + 0.38, 0.94, 0.60, 0.04),
        (g_s + 1.18, 0.78, 0.48, -0.07),
        (g_s + 1.62, 0.56, 0.34, 0.05),
        (g_s + 1.94, 0.24, 0.15, -0.03),
    ]
    rock_rings = []
    for (ry_, rx_, rz_, skew_) in rock_levels:
        ring_ = []
        for k_ in range(8):
            ang_ = k_ * math.tau / 8.0 + 0.39
            jx = 1.0 + 0.13 * math.sin(k_ * 2.7 + ry_ * 1.9)
            jz = 1.0 + 0.13 * math.cos(k_ * 2.1 + ry_ * 2.3)
            ring_.append((sx_c + skew_ + rx_ * math.cos(ang_) * jx, ry_, sz_c + rz_ * math.sin(ang_) * jz * 1.22))
        rock_rings.append(ring_)
    for lv in range(len(rock_rings) - 1):
        r0, r1 = rock_rings[lv], rock_rings[lv + 1]
        for k_ in range(8):
            kn = (k_ + 1) % 8
            px_m = 0.5 * (r0[k_][0] + r0[kn][0]) + 0.5 * (r1[k_][0] + r1[kn][0])
            pz_m = 0.5 * (r0[k_][2] + r0[kn][2]) + 0.5 * (r1[k_][2] + r1[kn][2])
            emit_world_poly(scene, [r0[k_], r0[kn], r1[kn], r1[k_]], "QuartziteRockDE",
                            out_w=(px_m - sx_c, 0.4, pz_m - sz_c))
    # cap the rock top with an 8-triangle fan to a raised centre vertex (emit_world_poly supports 3/4 verts only)
    top_ring = rock_rings[-1]
    cap_c = (sx_c, g_s + 2.04, sz_c)
    for k_ in range(8):
        kn = (k_ + 1) % 8
        emit_world_poly(scene, [top_ring[k_], top_ring[kn], cap_c], "QuartziteRockDE", out_w=(0.0, 1.0, 0.0))
    # bronze Cross-Heart-Anchor relief plaque mounted on the west-facing face (facing the church approach)
    add_world_box(scene, sx_c - 0.96, g_s + 0.52, sz_c - 0.48, sx_c - 0.86, g_s + 1.36, sz_c + 0.48, "BronzeReliefDE")
    try:
        sym_key = _make_symbol_plaque_mat(scene)
        _emit_uv_quad_world(scene, [
            (sx_c - 0.975, g_s + 0.56, sz_c + 0.44),
            (sx_c - 0.975, g_s + 0.56, sz_c - 0.44),
            (sx_c - 0.975, g_s + 1.32, sz_c - 0.44),
            (sx_c - 0.975, g_s + 1.32, sz_c + 0.44)], sym_key, (-1.0, 0.0, 0.0))
        # south-facing copy too (visible from Hummelweg / Glockentraeger)
        _emit_uv_quad_world(scene, [
            (sx_c - 0.42, g_s + 0.56, sz_c + 0.76),
            (sx_c + 0.42, g_s + 0.56, sz_c + 0.76),
            (sx_c + 0.42, g_s + 1.32, sz_c + 0.76),
            (sx_c - 0.42, g_s + 1.32, sz_c + 0.76)], sym_key, (0.0, 0.0, 1.0))
        add_world_box(scene, sx_c - 0.46, g_s + 0.52, sz_c + 0.68, sx_c + 0.46, g_s + 1.36, sz_c + 0.75, "BronzeReliefDE")
    except Exception as _esym:
        print("symbol plaque warn:", _esym)
    # low quartzite boulder border around the west lawn + trimmed hedge segments (real DOP20 green border)
    try:
        for seg_ in (((8204.2, -9337.8), (8208.4, -9337.8)), ((8204.2, -9318.4), (8208.4, -9318.4)),
                     ((8208.6, -9340.2), (8214.0, -9340.2))):
            add_compact_hedge(scene, [seg_[0], seg_[1]], height=0.72, width=0.58, seed=6190 + int(abs(seg_[0][1])))
        # 2 benches + 2 small boulders on the church lawn (facing east toward the church & Symbolstein)
        for (bx_, bz_, byaw_) in ((8205.4, -9323.0, 270.0), (8205.4, -9330.2, 270.0)):
            if not scene.is_asphalt(bx_, bz_):
                add_compact_bench(scene, bx_, bz_, yaw_deg=byaw_, length=1.6)
    except Exception as _elw:
        print("vers lawn warn:", _elw)

    # --- Cycle 16: Kirchplatz paved forecourt (south-west of hall leading to entrance steps & Glockentraeger) ---
    try:
        def _vers_skip(cx_, cz_):
            # keep main apron clear of Glockentraeger piers footprint (tcx=8229.1, tcz=-9313.4, th=1.8)
            if 8226.2 < cx_ < 8232.2 and cz_ < -9311.1:
                return True
            return False
        # main Kirchplatz apron south of hall (between hall south wall & Glockentraeger, approaching Hummelweg)
        n_a = _add_paver_rect(scene, 8212.8, 8234.8, -9316.2, -9308.6, 13, 5, skip_fn=_vers_skip, lift=0.042, alt_dark=True)
        # west link from entrance steps to the Kirchwiese / Symbolstein terrace
        n_b = _add_paver_rect(scene, 8208.4, 8215.0, -9334.0, -9304.4, 4, 16, lift=0.042, alt_dark=True)
        # east link from hall auxiliary door to Hummelweg pavement (outside east wall x>=8236.6)
        n_c = _add_paver_rect(scene, 8236.6, 8247.0, -9331.2, -9327.2, 6, 2, lift=0.042, alt_dark=True)
        # south-west walkway connecting west link to main apron around the hall SW corner
        n_d = _add_paver_rect(scene, 8212.8, 8215.0, -9316.2, -9304.4, 2, 7, lift=0.042, alt_dark=True)
        print(f"  [vers] Kirchplatz paver cells: apr={n_a} west={n_b} east={n_c} sw={n_d}")
    except Exception as _ekp:
        print("vers kirchplatz warn:", _ekp)

    try:
        scene.register_collision_box(f"{scene.name}_hall", "building", hcx, hcz, 21.8, 22.4, 0.0, gmin, 10.4)
        scene.register_collision_box(f"{scene.name}_tower", "building", tcx, tcz, 3.9, 3.9, 0.0, gmin, 14.6)
    except Exception as e:
        print("collision warn:", e)
    return {"gmin": gmin}


# ---------------------------------------------------------------------------
# Tram corridor: rails, catenary masts/wires, raised platforms
# ---------------------------------------------------------------------------

def _clip_seg_to_rect(x0, z0, x1, z1, bx0, bx1, bz0, bz1):
    """Liang-Barsky clip of segment to [bx0,bx1]x[bz0,bz1]; returns (xa,za,xb,zb) or None."""
    dx, dz = x1 - x0, z1 - z0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - bx0), (dx, bx1 - x0), (-dz, z0 - bz0), (dz, bz1 - z0)):
        if abs(p) < 1e-9:
            if q < 0.0:
                return None
        else:
            rr = q / p
            if p < 0:
                if rr > t1:
                    return None
                if rr > t0:
                    t0 = rr
            else:
                if rr < t0:
                    return None
                if rr < t1:
                    t1 = rr
    if t1 - t0 < 0.02:
        return None
    return (x0 + dx * t0, z0 + dz * t0, x0 + dx * t1, z0 + dz * t1)


def add_tram_corridor(scene, fsb_data, rect):
    """Embedded tram tracks (FS_DRIVABLE cobble bed + RM_TramRailSteel rails on FSB trackbed),
    catenary masts with concrete collars and galvanised arms, contact/messenger wires + droppers.

    FSB tram track centerlines mostly run along the non-asphalt median strip / dedicated
    trackbed between the carriageways, so rails follow `surface_y(mode="road")` (which equals
    the trackbed elevation) and the bed sits +0.011 m (flush) with rails +0.020 m above that.
    """
    fsb = scene.fsb
    rx0, rx1, rz0, rz1 = rect
    bx0, bx1, bz0, bz1 = rx0 + 0.8, rx1 - 0.8, rz0 + 0.8, rz1 - 0.8
    rails = fsb_data.get("tram_rails") or []
    seen = set()
    rail_count = 0
    bed_segs = 0
    kept_polys = []
    for r in rails:
        pts = r.get("pts") or []
        if len(pts) < 2:
            continue
        key = (round(pts[0][0], 1), round(pts[0][2], 1), round(pts[-1][0], 1), round(pts[-1][2], 1))
        key2 = (key[2], key[3], key[0], key[1])
        if key in seen or key2 in seen:
            continue
        seen.add(key)
        clipped_poly = []
        for i in range(len(pts) - 1):
            x0, _, z0 = pts[i]
            x1, _, z1 = pts[i + 1]
            seg = _clip_seg_to_rect(x0, z0, x1, z1, bx0, bx1, bz0, bz1)
            if seg is None:
                continue
            xa, za, xb, zb = seg
            L = math.hypot(xb - xa, zb - za)
            if L < 0.35:
                continue
            nsub = max(1, int(math.ceil(L / 3.6)))
            sub_segs = [(xa + (xb - xa) * k / nsub, za + (zb - za) * k / nsub,
                         xa + (xb - xa) * (k + 1) / nsub, za + (zb - za) * (k + 1) / nsub) for k in range(nsub)]
            for (sxa, sza, sxb, szb) in sub_segs:
                sL = math.hypot(sxb - sxa, szb - sza)
                if sL < 0.15:
                    continue
                sux, suz = (sxb - sxa) / sL, (szb - sza) / sL
                svx, svz = -suz, sux

                def gy_at(px, pz, lift):
                    if fsb.has_asphalt(px, pz):
                        return float(fsb.surface_y(px, pz, mode="road")) + lift
                    return float(fsb.surface_y(px, pz, mode="max_ground")) + lift

                # cobble/concrete trackbed ribbon (2.56 m wide) conformal per-vertex
                bw = 1.28
                bl_a = (sxa - svx * bw, sza - svz * bw)
                br_a = (sxa + svx * bw, sza + svz * bw)
                br_b = (sxb + svx * bw, szb + svz * bw)
                bl_b = (sxb - svx * bw, szb - svz * bw)
                add_quad_world(scene,
                               (bl_a[0], gy_at(bl_a[0], bl_a[1], 0.016), bl_a[1]),
                               (br_a[0], gy_at(br_a[0], br_a[1], 0.016), br_a[1]),
                               (br_b[0], gy_at(br_b[0], br_b[1], 0.016), br_b[1]),
                               (bl_b[0], gy_at(bl_b[0], bl_b[1], 0.016), bl_b[1]),
                               "FS_DRIVABLE_TramCobbleBed", 2.0, expected_n=(0.0, 1.0, 0.0))
                # twin steel rails (gauge 1.435 m -> +-0.7175 m from centerline), conformal per-vertex
                # Cycle 3: ~2.2x wider (0.095 m half-width) polished steel strips for crisp street readability
                for off in (-0.7175, 0.7175):
                    cx_a, cz_a = sxa + svx * off, sza + svz * off
                    cx_b, cz_b = sxb + svx * off, szb + svz * off
                    rw = 0.095
                    q0 = (cx_a - svx * rw, cz_a - svz * rw)
                    q1 = (cx_a + svx * rw, cz_a + svz * rw)
                    q2 = (cx_b + svx * rw, cz_b + svz * rw)
                    q3 = (cx_b - svx * rw, cz_b - svz * rw)
                    add_quad_world(scene,
                                   (q0[0], gy_at(q0[0], q0[1], 0.026), q0[1]),
                                   (q1[0], gy_at(q1[0], q1[1], 0.026), q1[1]),
                                   (q2[0], gy_at(q2[0], q2[1], 0.026), q2[1]),
                                   (q3[0], gy_at(q3[0], q3[1], 0.026), q3[1]),
                                   "RM_TramRailSteel", 1.0, expected_n=(0.0, 1.0, 0.0))
                    rail_count += 1
                bed_segs += 1
            if clipped_poly and math.hypot(clipped_poly[-1][0] - xa, clipped_poly[-1][1] - za) < 0.5:
                clipped_poly.append((xb, zb))
            elif not clipped_poly or math.hypot(clipped_poly[-1][0] - xa, clipped_poly[-1][1] - za) > 0.5:
                clipped_poly.append((xa, za))
                clipped_poly.append((xb, zb))
        if len(clipped_poly) >= 2:
            kept_polys.append(clipped_poly)
    print(f"  [tram {scene.name}] bed_segs={bed_segs} rail_strips={rail_count} track_polylines={len(kept_polys)}")

    # --- Catenary masts & wires along the clipped track centerlines ---
    mast_pts = []
    wire_segs = 0
    for pi, poly in enumerate(kept_polys):
        # polyline arclength
        cum = [0.0]
        for i in range(len(poly) - 1):
            cum.append(cum[-1] + math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]))
        total = cum[-1]
        if total < 14.0:
            continue

        def at_s(s_t):
            s_t = max(0.0, min(total, s_t))
            for i in range(len(poly) - 1):
                if cum[i] <= s_t <= cum[i + 1] or i == len(poly) - 2:
                    seg = max(1e-6, cum[i + 1] - cum[i])
                    t = (s_t - cum[i]) / seg
                    return (poly[i][0] + (poly[i + 1][0] - poly[i][0]) * t,
                            poly[i][1] + (poly[i + 1][1] - poly[i][1]) * t)
            return poly[-1]

        n_st = max(2, int(total / 22.0) + 1)
        stations = [at_s(total * k / float(n_st - 1)) for k in range(n_st)]
        wy_c = []
        wy_m = []
        for (wx, wz) in stations:
            gy = float(fsb.surface_y(wx, wz, mode="road"))
            wy_c.append((wx, gy + 5.70, wz))
            wy_m.append((wx, gy + 6.38, wz))
        for k in range(len(stations) - 1):
            a_c, b_c = wy_c[k], wy_c[k + 1]
            a_m, b_m = wy_m[k], wy_m[k + 1]
            dx = b_c[0] - a_c[0]
            dz = b_c[2] - a_c[2]
            L = math.hypot(dx, dz)
            if L < 0.5:
                continue
            vx, vz = -dz / L * 0.032, dx / L * 0.032
            add_quad_world(scene, (a_c[0] + vx, a_c[1], a_c[2] + vz), (a_c[0] - vx, a_c[1], a_c[2] - vz),
                           (b_c[0] - vx, b_c[1], b_c[2] - vz), (b_c[0] + vx, b_c[1], b_c[2] + vz),
                           "CatenaryWireDE", 1.0, expected_n=(0.0, 1.0, 0.0))
            add_quad_world(scene, (a_m[0] + vx, a_m[1], a_m[2] + vz), (a_m[0] - vx, a_m[1], a_m[2] - vz),
                           (b_m[0] - vx, b_m[1], b_m[2] - vz), (b_m[0] + vx, b_m[1], b_m[2] + vz),
                           "CatenaryWireDE", 1.0, expected_n=(0.0, 1.0, 0.0))
            # dropper
            mx = 0.5 * (a_c[0] + b_c[0])
            mz = 0.5 * (a_c[2] + b_c[2])
            ylo = 0.5 * (a_c[1] + b_c[1])
            yhi = 0.5 * (a_m[1] + b_m[1])
            add_cyl_world(scene, mx, mz, ylo, yhi, 0.014, "CatenaryWireDE", segs=4, cap_top=False)
            wire_segs += 1
        # masts every ~44 m alternating sides; must be off asphalt & clear of rails
        for k in range(1, len(stations) - 1, 2):
            wx, wz = stations[k]
            k2 = min(k + 1, len(stations) - 1)
            k0 = max(k - 1, 0)
            tx = stations[k2][0] - stations[k0][0]
            tz = stations[k2][1] - stations[k0][1]
            TL = math.hypot(tx, tz) or 1.0
            tx /= TL
            tz /= TL
            side = 1.0 if ((k // 2 + pi) % 2 == 0) else -1.0
            found = None
            for off in (4.2, 5.0, 5.8, 6.6, 7.5, 8.5, 9.6):
                for sd in (side, -side):
                    mx = wx + (-tz) * off * sd
                    mz = wz + (tx) * off * sd
                    if not (bx0 + 0.8 <= mx <= bx1 - 0.8 and bz0 + 0.8 <= mz <= bz1 - 0.8):
                        continue
                    if any(fsb.has_asphalt(mx + ddx, mz + ddz) for ddx in (-0.65, 0.0, 0.65) for ddz in (-0.65, 0.0, 0.65)):
                        continue
                    if any(math.hypot(mx - px, mz - pz) < 4.0 for px, pz in mast_pts):
                        continue
                    found = (mx, mz)
                    break
                if found:
                    break
            if not found:
                continue
            mx, mz = found
            gy = float(fsb.surface_y(mx, mz, mode="max_ground"))
            # concrete foundation collar + galvanized steel mast
            add_cyl_world(scene, mx, mz, gy - 0.55, gy + 0.42, 0.19, "ConcreteLightDE", segs=8, cap_top=True)
            add_cyl_world(scene, mx, mz, gy + 0.42, gy + 8.55, 0.095, "CatenaryMastDE", segs=8, cap_top=True)
            y_arm = gy + 7.68
            # horizontal cantilever arm toward track point (wx, wz) via oriented segment box approximations
            dx_a, dz_a = wx - mx, wz - mz
            add_cyl_world(scene, mx, mz, y_arm, y_arm + 0.10, 0.065, "CatenaryMastDE", segs=6, cap_top=True)
            for frac in (0.5, 1.0):
                ax_, az_ = mx + dx_a * frac, mz + dz_a * frac
                add_world_box(scene, ax_ - 0.05, y_arm + 0.01, az_ - 0.05, ax_ + 0.05, y_arm + 0.12, az_ + 0.05, "CatenaryMastDE", skip_bottom=True)
            # straight arm box between mast and track using AABB thin strip
            add_world_box(scene, min(mx, wx) - 0.045, y_arm + 0.02, min(mz, wz) - 0.045,
                          max(mx, wx) + 0.045, y_arm + 0.11, max(mz, wz) + 0.045, "CatenaryMastDE", skip_bottom=True)
            # stay rod
            add_world_box(scene, min(mx, wx) - 0.025, y_arm + 0.66, min(mz, wz) - 0.025,
                          max(mx, wx) + 0.025, y_arm + 0.72, max(mz, wz) + 0.025, "CatenaryMastDE", skip_bottom=True)
            # vertical dropper to contact wire
            gy_t = float(fsb.surface_y(wx, wz, mode="road"))
            add_cyl_world(scene, wx, wz, gy_t + 5.73, y_arm + 0.05, 0.028, "CatenaryWireDE", segs=5, cap_top=False)
            # --- Cycle 4: registration arm + catenary steady bracket (compact ~44 verts/mast) ---
            wy_mast = gy + 6.72
            add_world_box(scene, mx - 0.17, wy_mast - 0.21, mz - 0.17, mx + 0.17, wy_mast + 0.21, mz + 0.17,
                          "CatenaryWireDE", skip_bottom=True)
            # diagonal registration arm strip between mast and contact wire height
            reg_y = y_arm + 0.36
            add_world_box(scene, min(mx, wx) - 0.035, reg_y, min(mz, wz) - 0.035,
                          max(mx, wx) + 0.035, reg_y + 0.075, max(mz, wz) + 0.035, "CatenaryMastDE", skip_bottom=True)
            # compact tension weight block (2 stacked galvanized boxes) hanging on mast side
            for wi in (0, 1):
                add_world_box(scene, mx + 0.13, wy_mast - 0.46 - wi * 0.17, mz + 0.13,
                              mx + 0.27, wy_mast - 0.33 - wi * 0.17, mz + 0.27, "CatenaryMastDE")
            mast_pts.append((mx, mz))
    print(f"  [tram {scene.name}] masts={len(mast_pts)} wire_spans={wire_segs}")
    return kept_polys


def add_ne_catenary_spans(scene):
    """Cycle 6: fill the NE tram catenary gap (z -8627..-8682): 2 extra masts on the clear
    verges at (7752.5,-8647) and (7780.0,-8647), registration arms + steady brackets toward
    the tracks at x 7764.5/7767.2, plus contact & messenger wire spans tying into the
    existing masts at z -8627 and -8682. All off GM_ASPHALT."""
    fsb = scene.fsb
    masts = [("W", 7752.5, -8647.0, 7764.6), ("E", 7780.0, -8647.0, 7767.1),
             ("W3", 7766.0, -8710.0, 7763.8)]  # Cycle 11: arm ends exactly on the west rail at z -8710
    for tag, mx, mz, tx in masts:
        if fsb.has_asphalt(mx, mz) or any(fsb.has_asphalt(mx + d, mz + e) for d in (-0.65, 0, 0.65) for e in (-0.65, 0, 0.65)):
            continue
        gy = float(fsb.surface_y(mx, mz, mode="max_ground"))
        add_cyl_world(scene, mx, mz, gy - 0.55, gy + 0.42, 0.19, "ConcreteLightDE", segs=8, cap_top=True)
        add_cyl_world(scene, mx, mz, gy + 0.42, gy + 8.55, 0.095, "CatenaryMastDE", segs=8, cap_top=True)
        y_arm = gy + 7.65
        # registration arm box toward track (thin oriented strip along x)
        ax0, ax1 = min(mx, tx) - 0.045, max(mx, tx) + 0.045
        add_world_box(scene, ax0, y_arm + 0.02, mz - 0.045, ax1, y_arm + 0.11, mz + 0.045, "CatenaryMastDE", skip_bottom=True)
        add_world_box(scene, ax0, y_arm + 0.64, mz - 0.025, ax1, y_arm + 0.70, mz + 0.025, "CatenaryMastDE", skip_bottom=True)
        # steady bracket + insulator sleeve near track
        add_cyl_world(scene, tx, mz, y_arm + 0.10, y_arm + 0.26, 0.04, "CatenaryMastDE", segs=5, cap_top=True)
        # dropper from arm down to contact wire
        gy_t = float(fsb.surface_y(tx, mz, mode="road"))
        add_cyl_world(scene, tx, mz, gy_t + 5.73, y_arm + 0.05, 0.028, "CatenaryWireDE", segs=5, cap_top=False)
    # contact + messenger wire spans along the track (x 7764.5 / 7767.1) from z -8627 to -8682
    for tx in (7764.5, 7767.1):
        pts_c, pts_m = [], []
        for t in range(15):
            u_ = t / 14.0
            zz = -8627.0 + (-8738.0 + 8627.0) * u_
            gy = float(fsb.surface_y(tx, zz, mode="road"))
            sag = 0.32 * (1.0 - (2.0 * u_ - 1.0) ** 2)   # Cycle 11: gentler parabolic sag matching adjacent spans
            pts_c.append((tx, gy + 5.70, zz))
            pts_m.append((tx, gy + 6.38 - sag, zz))
        for k in range(len(pts_c) - 1):
            a, b = pts_c[k], pts_c[k + 1]
            dx, dz = b[0] - a[0], b[2] - a[2]
            L = math.hypot(dx, dz)
            if L < 0.3:
                continue
            vx, vz = -dz / L * 0.03, dx / L * 0.03
            emit_world_poly(scene, [(a[0] - vx, a[1], a[2] - vz), (a[0] + vx, a[1], a[2] + vz),
                                    (b[0] + vx, b[1], b[2] + vz), (b[0] - vx, b[1], b[2] - vz)],
                            "CatenaryWireDE", out_w=(0.0, -1.0, 0.0))
            am, bm = pts_m[k], pts_m[k + 1]
            emit_world_poly(scene, [(am[0] - vx, am[1], am[2] - vz), (am[0] + vx, am[1], am[2] + vz),
                                    (bm[0] + vx, bm[1], bm[2] + vz), (bm[0] - vx, bm[1], bm[2] - vz)],
                            "CatenaryWireDE", out_w=(0.0, 1.0, 0.0))
            # droppers every ~9 m between messenger and contact wire
            if k % 2 == 0:
                add_cyl_world(scene, a[0], a[2], a[1], am[1], 0.014, "CatenaryWireDE", segs=4, cap_top=False)
        # wire hangers at interval
    # Cycle 7: tension weight stacks on the W and E masts (hanging galvanized drums)
    for (mx_w, mz_w) in ((7752.5, -8647.0), (7780.0, -8647.0), (7766.0, -8710.0)):
        if fsb.has_asphalt(mx_w, mz_w):
            continue
        gy_w = float(fsb.surface_y(mx_w, mz_w, mode="max_ground"))
        add_cyl_world(scene, mx_w + 0.26, mz_w + 0.18, gy_w + 5.05, gy_w + 5.75, 0.115, "GalvSteelDE", segs=7, cap_top=True)
        add_cyl_world(scene, mx_w + 0.26, mz_w + 0.18, gy_w + 5.75, gy_w + 7.55, 0.018, "CatenaryWireDE", segs=4, cap_top=False)
    print(f"  [tram {scene.name}] NE catenary extension masts=3 spans=28 sag=0.32 weights=3")


def add_platform_auto(scene, plat_pts, name="plat", half_w=1.50, rail_pts=None):
    """Cycle 3: continuity-aware raised 0.26 m tram platform strip along FSB platform polyline.
    Uses DP lateral-nudge / width adaptation (|doff|<=0.30 m/seg) so nearly all segments fit
    while staying strictly clear of GM_ASPHALT (cs4+cs8) and twin steel rails."""
    import math as _m
    pts = [(float(p[0]), float(p[1])) for p in plat_pts]
    if len(pts) < 2:
        return 0
    # longest pair
    best = (0.0, pts[0], pts[0])
    for a in pts:
        for b in pts:
            d = _m.hypot(a[0] - b[0], a[1] - b[1])
            if d > best[0]:
                best = (d, a, b)
    if best[0] < 6.0:
        return 0
    a, b = best[1], best[2]
    dx, dz = b[0] - a[0], b[1] - a[1]
    L = _m.hypot(dx, dz)
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    nseg = max(2, int(round(L / 4.5)))
    h = 0.26
    rail_pts = rail_pts or []

    def _dist_rails(px, pz):
        bd = 1e9
        for rx, rz in rail_pts:
            d = (px - rx) ** 2 + (pz - rz) ** 2
            if d < bd:
                bd = d
        return _m.sqrt(bd)

    D_RAIL_MIN = 0.7175 + 0.090 + 0.065  # centerline to platform edge clearance (rails now 0.095 half-w)

    def seg_fit(k, off, hw):
        s0, s1 = L * k / nseg, L * (k + 1) / nseg
        xa, za = a[0] + ux * s0, a[1] + uz * s0
        xb, zb = a[0] + ux * s1, a[1] + uz * s1
        for uf in (0.0, 0.5, 1.0):
            bx_, bz_ = xa + (xb - xa) * uf, za + (zb - za) * uf
            for vv in (-hw - 0.09, -hw, 0.0, hw, hw + 0.09):
                if scene.is_asphalt(bx_ + vx * (off + vv), bz_ + vz * (off + vv)):
                    return None
            for vv in (-hw, 0.0, hw):
                px, pz = bx_ + vx * (off + vv), bz_ + vz * (off + vv)
                if rail_pts and _dist_rails(px, pz) < D_RAIL_MIN:
                    return None
        # terrain slope gate on 6 boundary points
        gys = [float(scene.fsb.surface_y(xa + (xb - xa) * uf + vx * (off + vf * hw),
                                         za + (zb - za) * uf + vz * (off + vf * hw), mode="max_ground"))
               for uf in (0.0, 0.5, 1.0) for vf in (-1.0, 1.0)]
        if max(gys) - min(gys) > 0.95:
            return None
        return (gys, xa, za, xb, zb, off, hw)

    offs_all = [x * 0.15 for x in range(-10, 11)]   # +-1.5 m lateral adaptation
    hws = (half_w, 1.35, 1.20, 1.05, 0.90, 0.76, 0.64, 0.52, 0.42, 0.34, 0.28)
    feasible = []
    for k in range(nseg):
        cmap = {}
        for off in offs_all:
            for hw in hws:
                if hw > half_w + 1e-6:
                    continue
                r = seg_fit(k, round(off, 2), hw)
                if r is not None:
                    cmap[round(off, 2)] = (hw, r)
                    break
        feasible.append(cmap)

    # DP over states (off, hw): maximize placed segments with smooth lateral continuity
    states = []
    for k in range(nseg):
        cur = {}
        for off, (hw, rdata) in feasible[k].items():
            bsc = None
            if k == 0:
                bsc = (1.0 - 0.8 * abs(off) + 0.5 * hw, 1, None)
            else:
                for pst, pval in states[k - 1].items():
                    poff, phw = pst
                    if poff is None:
                        sc = pval[0] + 1.0 - 0.8 * abs(off) + 0.5 * hw
                        cnt2 = pval[1] + 1
                    else:
                        doff = abs(off - poff)
                        if doff > 0.31:
                            continue
                        dhw = abs(hw - phw)
                        if dhw > 0.45:
                            continue
                        sc = pval[0] + 1.0 - 1.5 * doff - 0.5 * dhw + 0.5 * hw
                        cnt2 = pval[1] + 1
                    if bsc is None or sc > bsc[0]:
                        bsc = (sc, cnt2, pst)
            if bsc is not None:
                cur[(off, hw)] = bsc
        best_none = (0.0, 0, None)
        if k > 0:
            for pst, pval in states[k - 1].items():
                sc = pval[0] - 0.3
                if sc > best_none[0]:
                    best_none = (sc, pval[1], pst)
        cur[(None, None)] = best_none
        states.append(cur)

    st = max(states[-1], key=lambda s: states[-1][s][0])
    chosen = [None] * nseg
    for k in range(nseg - 1, -1, -1):
        chosen[k] = st
        st = states[k][st][2]
        if st is None:
            st = (None, None)

    placed = 0
    for k in range(nseg):
        off, hw = chosen[k]
        if off is None:
            continue
        hw, rdata = feasible[k][off]
        gys, xa, za, xb, zb, off, hw = rdata
        gmin, gmax = min(gys), max(gys)
        top_y = gmax + h
        bot_y = gmin - 0.9
        s0, s1 = L * k / nseg, L * (k + 1) / nseg
        p_left_a = (xa + vx * (off - hw), za + vz * (off - hw))
        p_right_a = (xa + vx * (off + hw), za + vz * (off + hw))
        p_right_b = (xb + vx * (off + hw), zb + vz * (off + hw))
        p_left_b = (xb + vx * (off - hw), zb + vz * (off - hw))
        # slab top
        emit_world_poly(scene, [(p_left_a[0], top_y, p_left_a[1]), (p_left_b[0], top_y, p_left_b[1]),
                                (p_right_b[0], top_y, p_right_b[1]), (p_right_a[0], top_y, p_right_a[1])],
                        "PlatformPavingDE", force_up=True, uv_scale=1.6)
        # side skirts (concrete curb edge)
        add_quad_world(scene, (p_left_a[0], bot_y, p_left_a[1]), (p_left_a[0], top_y, p_left_a[1]),
                       (p_left_b[0], top_y, p_left_b[1]), (p_left_b[0], bot_y, p_left_b[1]),
                       "PlatformCurbDE", 1.5, expected_n=(-vx, 0.0, -vz))
        add_quad_world(scene, (p_right_a[0], bot_y, p_right_a[1]), (p_right_a[0], top_y, p_right_a[1]),
                       (p_right_b[0], top_y, p_right_b[1]), (p_right_b[0], bot_y, p_right_b[1]),
                       "PlatformCurbDE", 1.5, expected_n=(vx, 0.0, vz))
        # end caps
        add_quad_world(scene, (p_left_a[0], bot_y, p_left_a[1]), (p_left_a[0], top_y, p_left_a[1]),
                       (p_right_a[0], top_y, p_right_a[1]), (p_right_a[0], bot_y, p_right_a[1]),
                       "PlatformCurbDE", 1.5, expected_n=(-ux, 0.0, -uz))
        add_quad_world(scene, (p_left_b[0], bot_y, p_left_b[1]), (p_left_b[0], top_y, p_left_b[1]),
                       (p_right_b[0], top_y, p_right_b[1]), (p_right_b[0], bot_y, p_right_b[1]),
                       "PlatformCurbDE", 1.5, expected_n=(ux, 0.0, uz))
        # yellow tactile safety strip along track-facing edge
        if rail_pts and hw >= 0.40:
            mc_x, mc_z = 0.5 * (xa + xb) + vx * off, 0.5 * (za + zb) + vz * off
            best_d, best_sgn = 1e9, -1.0
            for rx, rz in rail_pts:
                d2 = (rx - mc_x) ** 2 + (rz - mc_z) ** 2
                if d2 < best_d:
                    best_d = d2
                    lat = (rx - mc_x) * vx + (rz - mc_z) * vz
                    best_sgn = 1.0 if lat >= 0.0 else -1.0
            strip_w = min(0.28, max(0.14, hw * 0.5))
            c_off = off + best_sgn * (hw - strip_w * 0.5 - 0.05)
            e_a = (xa + vx * (c_off - strip_w * 0.5), top_y + 0.008, za + vz * (c_off - strip_w * 0.5))
            e_b = (xb + vx * (c_off - strip_w * 0.5), top_y + 0.008, zb + vz * (c_off - strip_w * 0.5))
            e_c = (xb + vx * (c_off + strip_w * 0.5), top_y + 0.008, zb + vz * (c_off + strip_w * 0.5))
            e_d = (xa + vx * (c_off + strip_w * 0.5), top_y + 0.008, za + vz * (c_off + strip_w * 0.5))
            emit_world_poly(scene, [e_a, e_b, e_c, e_d], "PlatformTactileDE", force_up=True)
            # Cycle 4: crisp white platform safety line along outer (non-track) edge
            if hw >= 0.34:
                c2 = off - best_sgn * (hw - 0.075)
                sw2 = 0.065
                w_a = (xa + vx * (c2 - sw2), top_y + 0.010, za + vz * (c2 - sw2))
                w_b = (xb + vx * (c2 - sw2), top_y + 0.010, zb + vz * (c2 - sw2))
                w_c = (xb + vx * (c2 + sw2), top_y + 0.010, zb + vz * (c2 + sw2))
                w_d = (xa + vx * (c2 + sw2), top_y + 0.010, za + vz * (c2 + sw2))
                emit_world_poly(scene, [w_a, w_b, w_c, w_d], "PlatformSafetyWhiteDE", force_up=True)
        placed += 1
    return placed


# ---------------------------------------------------------------------------
# Street-layer helpers
# ---------------------------------------------------------------------------

def _in_bounds(px, pz):
    b = SECT_BOUNDS
    return b[0] <= px <= b[1] and b[2] <= pz <= b[3]


def _in_rect(px, pz, rect, m=1.0):
    return rect[0] + m <= px <= rect[1] - m and rect[2] + m <= pz <= rect[3] - m


def _clear_spot(scene, wx, wz, clear_r=1.6):
    if not _in_bounds(wx, wz):
        return False
    if scene.is_asphalt(wx, wz):
        return False
    for k in range(8):
        ang = k * math.pi / 4.0
        if scene.is_asphalt(wx + clear_r * math.cos(ang), wz + clear_r * math.sin(ang)):
            return False
        if clear_r > 1.0 and scene.is_asphalt(wx + 0.5 * clear_r * math.cos(ang), wz + 0.5 * clear_r * math.sin(ang)):
            return False
    return True


def add_tree_safe(scene, xz, species="linden", scale=0.86, yaw=25.0):
    try:
        if not _in_bounds(xz[0], xz[1]):
            return
        if scene.is_asphalt(xz[0], xz[1]):
            return
        if species not in ("linden", "oak", "birch", "conifer"):
            species = "linden"
        e = scene.add_tree(xz, species=species, scale=scale, yaw_deg=yaw)
        if isinstance(e, dict):
            e["species"] = species
            e["yaw_deg"] = float(yaw)
    except Exception as ex:
        print("tree warn:", ex)


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        print("prop warn:", e)
        return None


def prop_base_y(scene, pos, rad=0.6):
    wx, wz = float(pos[0]), float(pos[1])
    ys = [float(scene.fsb.surface_y(wx, wz, mode="max_ground"))]
    for rr in (rad * 0.5, rad):
        for k in range(8):
            ang = k * math.pi / 4.0
            ys.append(float(scene.fsb.surface_y(wx + rr * math.cos(ang), wz + rr * math.sin(ang), mode="max_ground")))
    return min(ys) - 0.04


def add_prop_off_asphalt(scene, fn, pos_xz, clear_r=0.0, **kwargs):
    wx, wz = float(pos_xz[0]), float(pos_xz[1])

    def _ok(px, pz):
        if not _in_bounds(px, pz):
            return False
        if scene.is_asphalt(px, pz):
            return False
        if clear_r > 0.05:
            for rr in (clear_r, clear_r * 0.6):
                for k in range(8):
                    ang = k * math.pi / 4.0
                    if scene.is_asphalt(px + rr * math.cos(ang), pz + rr * math.sin(ang)):
                        return False
        return True
    if not _ok(wx, wz):
        found = None
        for r in (0.5, 1.0, 1.6, 2.3, 3.2):
            for k in range(12):
                ang = k * math.pi / 6.0
                nx, nz = wx + r * math.cos(ang), wz + r * math.sin(ang)
                if _ok(nx, nz):
                    found = (nx, nz)
                    break
            if found:
                break
        if not found:
            return None
        pos_xz = found
    mod_name = getattr(fn, "__module__", "") or ""
    if "furniture_de" in mod_name and "base_y" not in kwargs:
        kwargs["base_y"] = prop_base_y(scene, pos_xz, rad=max(0.4, float(clear_r)))
    return add_prop_safe(fn, scene, pos_xz, **kwargs)


def add_safe_stvo_sign(scene, pos_xz, yaw=0.0, code="Z205", height=2.25):
    """Place a custom StVO sign nudged off asphalt, strictly inside bounds."""
    wx, wz = float(pos_xz[0]), float(pos_xz[1])

    def _ok(px, pz):
        if not _in_bounds(px, pz):
            return False
        if scene.is_asphalt(px, pz):
            return False
        for k in range(6):
            ang = k * math.pi / 3.0
            if scene.is_asphalt(px + 0.45 * math.cos(ang), pz + 0.45 * math.sin(ang)):
                return False
        return True
    if not _ok(wx, wz):
        found = None
        for r in (0.6, 1.2, 1.8, 2.6, 3.5):
            for k in range(12):
                ang = k * math.pi / 6.0
                nx, nz = wx + r * math.cos(ang), wz + r * math.sin(ang)
                if _ok(nx, nz):
                    found = (nx, nz)
                    break
            if found:
                break
        if not found:
            return False
        wx, wz = found
    try:
        add_stvo_sign_custom(scene, wx, wz, yaw_deg=yaw, code=code, height=height)
        return True
    except Exception as e:
        print("stvo warn:", e)
        return False


def add_safe_hedge(scene, seg, height=1.08, width=0.76, seed=42, compact=False):
    (x0, z0), (x1, z1) = seg
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz) or 1.0
    nx, nz = -dz / L, dx / L
    for off in (0.0, 1.0, -1.0, 1.8, -1.8):
        ok = True
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            mx = x0 + dx * t + nx * off
            mz = z0 + dz * t + nz * off
            for s in (-0.65, 0.0, 0.65):
                px, pz = mx + nx * s, mz + nz * s
                if not _in_bounds(px, pz):
                    ok = False
                    break
                if scene.is_asphalt(px, pz):
                    ok = False
                    break
            if not ok:
                break
        if ok:
            if not compact:
                add_prop_safe(scene.add_hedge, [(x0 + nx * off, z0 + nz * off), (x1 + nx * off, z1 + nz * off)],
                              height=height, width=width, style="privet_trimmed", seed=seed)
            else:
                add_compact_hedge(scene, [(x0 + nx * off, z0 + nz * off), (x1 + nx * off, z1 + nz * off)],
                                  height=height, width=width, seed=seed)
            return True
    return False


def add_compact_hedge(scene, pts_xz, height=1.08, width=0.76, seed=42):
    """Cycle 3 vertex-efficient organic privet hedge: dark planted core prism + angled MASK
    BotanicalLeaf botanical cards at ~1.3 m spacing (~130 verts/5m vs ~800 for stock builder)."""
    rng = random.Random(int(seed))
    (x0, z0), (x1, z1) = pts_xz[0], pts_xz[-1]
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.5:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    n_st = max(2, int(round(L / 1.30)) + 1)
    ys = [float(scene.fsb.surface_y(x0 + dx * t / (n_st - 1), z0 + dz * t / (n_st - 1), mode="max_ground"))
          for t in range(n_st)]
    # 1) dark inner core prism (side walls + top cap)
    hw_bot = width * 0.42
    hw_top = width * 0.32
    y_top_off = height * 0.86
    rings = []
    for i in range(n_st):
        t = i / (n_st - 1)
        cx_, cz_ = x0 + dx * t, z0 + dz * t
        gy = ys[i]
        yb = gy - 0.32
        yt = gy + y_top_off
        rings.append([
            (cx_ - vx * hw_bot, yb, cz_ - vz * hw_bot),
            (cx_ + vx * hw_bot, yb, cz_ + vz * hw_bot),
            (cx_ + vx * hw_top, yt, cz_ + vz * hw_top),
            (cx_ - vx * hw_top, yt, cz_ - vz * hw_top),
        ])
    for i in range(n_st - 1):
        r0, r1 = rings[i], rings[i + 1]
        # left side (-v)
        emit_world_poly(scene, [r0[0], r0[3], r1[3], r1[0]], "BotanicalLeafDarkDE", out_w=(-vx, 0.2, -vz))
        # right side (+v)
        emit_world_poly(scene, [r0[1], r0[2], r1[2], r1[1]], "BotanicalLeafDarkDE", out_w=(vx, 0.2, vz))
        # top crown
        emit_world_poly(scene, [r0[3], r0[2], r1[2], r1[3]], "BotanicalLeafDarkDE", out_w=(0.0, 1.0, 0.0))
    # end caps
    emit_world_poly(scene, [rings[0][0], rings[0][1], rings[0][2], rings[0][3]], "BotanicalLeafDarkDE", out_w=(-ux, 0.0, -uz))
    emit_world_poly(scene, [rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]], "BotanicalLeafDarkDE", out_w=(ux, 0.0, uz))
    # 2) angled MASK botanical leaf cards wrapping sides & crown
    card_sz = min(0.62, 0.34 + 0.26 * width)
    for i in range(n_st):
        t = i / (n_st - 1)
        cx_, cz_ = x0 + dx * t, z0 + dz * t
        gy = ys[i]
        h_cur = height * (0.94 + 0.06 * math.sin(i * 0.9 + seed))
        for side in (-1.0, 1.0):
            for tier in (0.36, 0.82):
                lat = side * (0.40 * width) * (1.05 - 0.10 * tier)
                px = cx_ + vx * lat + ux * rng.uniform(-0.18, 0.18)
                pz = cz_ + vz * lat + uz * rng.uniform(-0.18, 0.18)
                py = gy + h_cur * tier + rng.uniform(-0.04, 0.05)
                yaw = math.atan2(-vz * side, vx * side) + rng.uniform(-0.55, 0.55)
                tilt = rng.uniform(-0.32, 0.32)
                cy_, sy_ = math.cos(yaw), math.sin(yaw)
                ct, st = math.cos(tilt), math.sin(tilt)
                u_vec = (cy_ * ct, sy_ * ct, st)
                v_vec = (-sy_, cy_ * 0.92, 0.92)
                c_loc = scene.to_local(px, py, pz)
                scene.add_foliage_card(c_loc, u_vec, v_vec, card_sz * 0.56, card_sz * 0.54, mat_name="BotanicalLeafMaskDE")
        # crown cards
        for k_t in (-1, 1):
            px = cx_ + vx * (0.22 * width * k_t) + ux * rng.uniform(-0.16, 0.16)
            pz = cz_ + vz * (0.22 * width * k_t) + uz * rng.uniform(-0.16, 0.16)
            py = gy + h_cur + rng.uniform(-0.03, 0.05)
            yaw = rng.uniform(0, math.tau)
            cy_, sy_ = math.cos(yaw), math.sin(yaw)
            u_vec = (cy_, sy_, 0.25)
            v_vec = (-sy_, cy_, -0.45)
            c_loc = scene.to_local(px, py, pz)
            scene.add_foliage_card(c_loc, u_vec, v_vec, card_sz * 0.55, card_sz * 0.55, mat_name="BotanicalLeafMaskDE")


def add_safe_curb_ribbon(scene, pts_xz, **kwargs):
    raw = [tuple(map(float, pt[:2])) for pt in pts_xz]
    if len(raw) < 2:
        return None
    pts = [raw[0]]
    for i in range(len(raw) - 1):
        ax, az = raw[i]
        bx, bz = raw[i + 1]
        L = math.hypot(bx - ax, bz - az)
        nseg = max(1, int(math.ceil(L / 1.5)))
        for k in range(1, nseg + 1):
            pts.append((ax + (bx - ax) * k / nseg, az + (bz - az) * k / nseg))
    samples = []
    for i in range(len(pts) - 1):
        ax, az = pts[i]
        bx, bz = pts[i + 1]
        L = math.hypot(bx - ax, bz - az) or 1.0
        nx, nz = -(bz - az) / L, (bx - ax) / L
        nseg = max(2, int(math.ceil(L / 1.5)))
        for k in range(nseg + 1):
            t = k / float(nseg)
            samples.append((ax + (bx - ax) * t, az + (bz - az) * t, nx, nz))
    for mx, mz, nx, nz in samples:
        if not _in_bounds(mx, mz):
            return None
        for s in (-0.70, -0.30, 0.0, 0.30, 0.70):
            px, pz = mx + nx * s, mz + nz * s
            if not _in_bounds(px, pz) or scene.is_asphalt(px, pz):
                return None
    return add_prop_safe(scene.add_curb_ribbon, pts, **kwargs)


def add_rm_zebra(scene, p0, p1, width=3.0):
    """Flush RM_ZebraStripeDE crosswalk draped per-vertex +0.018 m over road; skips non-asphalt bars."""
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 3.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    bar_w, gap = 0.50, 0.50
    margin = max(0.25, (L - 5.0) * 0.18)
    usable = L - 2.0 * margin
    n_bars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / n_bars
    for b in range(n_bars):
        uc = margin + (b + 0.5) * pitch
        ua, ub = max(0.02, uc - bar_w * 0.5), min(L - 0.02, uc + bar_w * 0.5)
        va, vb = -W * 0.5, W * 0.5
        w_pts = [
            (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
            (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
            (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
            (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
        ]
        if not all(scene.is_asphalt(wx, wz) for wx, wz in w_pts):
            continue
        road_ys = [float(scene.fsb.surface_y(wx, wz, mode="road")) for wx, wz in w_pts]
        bxs = [p[0] for p in w_pts]
        bzs = [p[1] for p in w_pts]
        bx0, bx1, bz0, bz1 = min(bxs), max(bxs), min(bzs), max(bzs)
        corner_gs = []
        for cx_, cz_ in ((bx0, bz0), (bx0, bz1), (bx1, bz0), (bx1, bz1), (0.5 * (bx0 + bx1), 0.5 * (bz0 + bz1))):
            corner_gs.append(float(scene.fsb.surface_y(cx_, cz_, mode="max_ground")))
        if (min(road_ys) + 0.018 - min(corner_gs)) > 0.045:
            continue
        l_pts = []
        for (wx, wz), ry in zip(w_pts, road_ys):
            l_pts.append(scene.to_local(wx, ry + 0.018, wz))
        e1 = (l_pts[1][0] - l_pts[0][0], l_pts[1][1] - l_pts[0][1])
        e2 = (l_pts[3][0] - l_pts[0][0], l_pts[3][1] - l_pts[0][1])
        if e1[0] * e2[1] - e1[1] * e2[0] < 0.0:
            l_pts = [l_pts[0], l_pts[3], l_pts[2], l_pts[1]]
        idxs = [scene.mesh.add_vert(*p) for p in l_pts]
        scene.mesh.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def add_safe_lamp_row(scene, pts_xz, spacing=30.0, style="de_galv_led", min_dedup_m=14.0, height=8.2):
    safe_pts = []
    for wx, wz in pts_xz:
        best = None
        cands = [(wx, wz)]
        for r in (1.5, 2.5, 3.5, 4.8, 6.2, 8.0):
            for k in range(12):
                ang = k * (math.pi / 6.0)
                cands.append((wx + r * math.cos(ang), wz + r * math.sin(ang)))
        for cx, cz in cands:
            if not _clear_spot(scene, cx, cz, 2.2):
                continue
            try:
                ys = [scene.fsb.hgt_at(cx + dx, cz + dz)
                      for dx, dz in ((0, 0), (2.0, 0), (-2.0, 0), (0, 2.0), (0, -2.0))]
                if max(ys) - min(ys) > 1.25:
                    continue
            except Exception:
                continue
            best = (cx, cz)
            break
        if best is not None:
            if not any(math.hypot(best[0] - sx, best[1] - sz) < 12.0 for sx, sz in safe_pts):
                safe_pts.append(best)
    placed = 0
    for px, pz in safe_pts:
        r = add_prop_safe(scene.add_lamp_row, [(px, pz), (px + 0.02, pz + 0.02)],
                          spacing=1.0, style=style, min_dedup_m=min_dedup_m, height=height)
        if r:
            placed += int(r)
    return placed


def add_nvv_shelter(scene, pos, yaw_deg, bays=2):
    wx, wz = float(pos[0]), float(pos[1])
    base_y = float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
    for rr in (1.2, 2.6):
        for k in range(12):
            ang = k * math.pi / 6.0
            gy = float(scene.fsb.surface_y(wx + rr * math.cos(ang), wz + rr * math.sin(ang), mode="max_ground"))
            if gy < base_y:
                base_y = gy
    for dx in (-2.45, 0.0, 2.45):
        for dz in (-1.0, 0.0, 1.0):
            gy = float(scene.fsb.surface_y(wx + dx, wz + dz, mode="max_ground"))
            if gy < base_y:
                base_y = gy
    base_y -= 0.05
    return add_prop_safe(furniture_de.add_baunatal_bus_shelter, scene, (wx, wz), yaw=yaw_deg,
                         base_y=base_y, bays=bays, with_vitrine=True, with_bin=True)


# ---------------------------------------------------------------------------
# Per-block street layouts (curbs, hedges)
# ---------------------------------------------------------------------------

NW_W_CURBS = [
    [(7550.0, -8868.6), (7557.3, -8868.6), (7564.5, -8868.6), (7572.0, -8868.6)],
    [(7534.5, -8825.6), (7541.8, -8825.6), (7549.0, -8825.6), (7556.5, -8825.6)],
]
NW_E_CURBS = [
    [(7675.1, -8660.2), (7678.8, -8664.0), (7682.6, -8667.7), (7686.4, -8671.5)],
    [(7779.6, -8914.0), (7779.6, -8908.8), (7779.6, -8903.5), (7779.6, -8898.0)],
    [(7668.0, -8809.9), (7668.0, -8798.7), (7668.0, -8787.5), (7668.0, -8775.9)],
]
SW_W_CURBS = [
    [(7613.0, -9321.2), (7620.0, -9318.4), (7627.0, -9315.6)],
    [(7620.0, -9140.0), (7626.0, -9140.0), (7632.0, -9140.0), (7638.0, -9140.0)],
    [(7570.0, -9210.0), (7576.0, -9210.0), (7582.0, -9210.0), (7588.0, -9210.0)],
]
SW_E_CURBS = [
    [(7788.5, -9250.3), (7793.8, -9250.3), (7799.1, -9250.3), (7804.5, -9250.3)],
    [(7736.4, -9148.1), (7741.7, -9148.1), (7747.0, -9148.1), (7752.4, -9148.1)],
    [(7814.4, -9051.9), (7821.6, -9051.9), (7828.9, -9051.9), (7836.4, -9051.9)],
]
NE_W_CURBS = [
    [(7985.0, -8952.0), (7985.0, -8945.0), (7985.0, -8938.0), (7985.0, -8931.0)],
    [(8060.0, -9068.0), (8067.0, -9068.0), (8074.0, -9068.0), (8081.0, -9068.0)],
]
NE_E_CURBS = [
    [(8169.2, -8891.0), (8175.9, -8888.2), (8182.6, -8885.4), (8189.5, -8882.4)],
    [(8251.5, -9006.2), (8258.8, -9006.2), (8266.0, -9006.2), (8273.5, -9006.2)],
]
SE_W_CURBS = [
    [(8031.9, -9200.4), (8037.2, -9200.4), (8042.5, -9200.4), (8047.9, -9200.4)],
    [(7980.0, -9145.0), (7987.0, -9145.0), (7994.0, -9145.0), (8001.0, -9145.0)],
]
SE_E_CURBS = [
    [(8230.9, -9313.6), (8228.5, -9306.8), (8226.2, -9299.9), (8223.8, -9292.8)],
    [(8186.4, -9307.6), (8182.2, -9304.5), (8178.0, -9301.3), (8173.6, -9298.1)],
    [(8134.6, -9145.1), (8139.9, -9145.1), (8145.1, -9145.1), (8150.6, -9145.1)],
]

CURBS_BY_KEY = {
    "nw_w": NW_W_CURBS, "nw_e": NW_E_CURBS,
    "sw_w": SW_W_CURBS, "sw_e": SW_E_CURBS,
    "ne_w": NE_W_CURBS, "ne_e": NE_E_CURBS,
    "se_w": SE_W_CURBS, "se_e": SE_E_CURBS,
}

HEDGE_SEEDS = {
    "nw_w": [([(7591.3, -8935.6), (7584.1, -8934.9)], 1.08, 0.76, 61),
             ([(7665.4, -8905.7), (7660.1, -8901.1)], 1.06, 0.74, 62),
             ([(7510.7, -8929.0), (7515.0, -8924.0)], 1.08, 0.76, 64),
             ([(7560.0, -8762.0), (7560.6, -8768.5)], 1.05, 0.74, 65)],
    "nw_e": [([(7845.5, -8984.5), (7842.0, -8977.0)], 1.10, 0.78, 63),
             ([(7810.0, -8712.0), (7810.2, -8719.0)], 1.08, 0.76, 66),
             ([(7845.8, -8640.2), (7851.2, -8641.8)], 1.08, 0.76, 391),
             ([(7800.8, -8919.8), (7806.2, -8918.2)], 1.06, 0.74, 392)],
    "sw_w": [([(7614.3, -9321.2), (7622.3, -9318.2)], 1.08, 0.76, 71),
             ([(7646.4, -9171.9), (7653.4, -9170.4)], 1.06, 0.74, 74),
             ([(7570.0, -9120.0), (7577.0, -9121.5)], 1.05, 0.74, 75)],
    "sw_e": [([(7823.9, -9201.7), (7827.0, -9193.9)], 1.08, 0.76, 72),
             ([(7840.4, -9282.2), (7843.2, -9272.8)], 1.06, 0.74, 73),
             ([(7830.8, -9149.8), (7836.2, -9148.2)], 1.06, 0.74, 381),
             ([(7836.2, -8984.7), (7840.8, -8983.3)], 1.08, 0.76, 382)],
    "ne_w": [([(7910.6, -9074.4), (7915.6, -9069.2)], 1.08, 0.76, 81),
             ([(8005.0, -8720.0), (8012.0, -8721.0)], 1.06, 0.74, 83),
             ([(7971.2, -9020.3), (7975.8, -9021.7)], 1.08, 0.76, 321),
             ([(7986.2, -8710.3), (7990.8, -8711.7)], 1.08, 0.76, 361),
             ([(7946.2, -9049.7), (7950.8, -9048.3)], 1.08, 0.76, 363)],
    "ne_e": [([(8088.2, -8740.7), (8099.0, -8740.0)], 1.10, 0.78, 82),
             ([(8182.0, -8872.0), (8185.0, -8864.0)], 1.08, 0.76, 84),
             ([(8256.2, -8920.3), (8260.8, -8921.7)], 1.08, 0.76, 301),
             ([(8286.2, -8914.5), (8290.8, -8912.5)], 1.05, 0.74, 302),
             ([(8311.4, -8844.7), (8316.6, -8843.3)], 1.08, 0.76, 303),
             ([(8296.2, -9024.7), (8300.8, -9023.3)], 1.08, 0.76, 344),
             ([(8301.2, -8931.7), (8305.8, -8930.3)], 1.06, 0.74, 345),
             ([(8291.2, -8765.5), (8295.8, -8767.5)], 1.06, 0.74, 304),
             ([(8196.2, -8744.7), (8200.8, -8743.3)], 1.08, 0.76, 307)],
    "se_w": [([(8038.6, -9251.7), (8038.5, -9243.7)], 1.08, 0.76, 91),
             ([(7917.4, -9169.1), (7912.6, -9162.6)], 1.06, 0.74, 92),
             ([(8005.0, -9160.0), (8012.0, -9160.4)], 1.05, 0.74, 95),
             ([(7976.2, -9255.3), (7980.8, -9256.7)], 1.08, 0.76, 331),
             ([(8091.2, -9229.7), (8095.8, -9228.3)], 1.08, 0.76, 371)],
    "se_e": [([(8265.5, -9240.3), (8263.9, -9230.3)], 1.10, 0.78, 93),
             ([(8188.4, -9240.7), (8192.1, -9234.7)], 1.06, 0.74, 94),
             ([(8283.4, -9179.7), (8288.6, -9178.3)], 1.08, 0.76, 311),
             ([(8141.2, -9179.7), (8145.8, -9178.3)], 1.08, 0.76, 351),
             ([(8146.2, -9299.7), (8150.8, -9298.3)], 1.06, 0.74, 352),
             ([(8196.2, -9239.7), (8200.8, -9238.3)], 1.08, 0.76, 353),
             ([(8223.2, -9244.7), (8227.8, -9243.3)], 1.06, 0.74, 354),
             ([(8319.2, -9251.7), (8323.8, -9250.3)], 1.06, 0.74, 356),
             ([(8186.2, -9134.7), (8190.8, -9133.3)], 1.06, 0.74, 358),
             ([(8136.2, -9204.7), (8140.8, -9203.3)], 1.08, 0.76, 359),
             ([(8151.2, -9249.7), (8155.8, -9248.3)], 1.08, 0.76, 315)],
}

# Hand-placed anchor trees per block (all >= 8 m from any other; reserved against scatter)
ANCHOR_TREES = {
    "nw_w": [
        (7639.2, -8773.6, "conifer"), (7721.1, -8859.4, "linden"), (7550.5, -8880.1, "oak"),
        (7670.3, -8699.4, "birch"), (7661.3, -8889.9, "linden"), (7526.7, -8830.5, "oak"),
        (7524.2, -8696.8, "birch"), (7711.3, -8904.9, "linden"), (7652.7, -8866.5, "conifer"),
        (7554.6, -8730.1, "linden"), (7600.4, -8858.9, "oak"), (7542.1, -8826.9, "birch"),
        (7699.2, -8863.1, "linden"), (7630.3, -8915.0, "oak"), (7654.6, -8799.9, "birch"),
        (7601.6, -8709.9, "conifer"), (7574.3, -8659.2, "linden"), (7605.8, -8695.6, "oak"),
        (7543.2, -8947.4, "birch"), (7650.7, -8821.1, "linden"), (7730.5, -8817.3, "oak"),
        (7595.0, -8640.0, "linden"), (7675.0, -8735.0, "birch"), (7700.0, -8685.0, "oak"),
    ],
    "nw_e": [
        (7826.7, -8965.1, "linden"), (7885.0, -8908.4, "oak"), (7806.1, -8697.5, "birch"),
        (7871.9, -8682.4, "linden"), (7815.7, -8883.8, "conifer"), (7802.7, -8645.6, "linden"),
        (7828.9, -8846.3, "oak"), (7808.9, -8806.3, "birch"), (7841.5, -8687.2, "linden"),
        (7837.0, -8610.5, "oak"), (7834.2, -8767.3, "birch"), (7868.0, -8832.7, "linden"),
        (7703.9, -8972.0, "linden"), (7820.0, -8930.0, "birch"), (7870.0, -8740.0, "oak"),
        (7825.0, -8725.0, "linden"), (7845.0, -8620.0, "birch"),
    ],
    "sw_w": [
        (7686.0, -9123.4, "linden"), (7673.6, -9181.0, "oak"),
        (7565.4, -9180.9, "birch"), (7578.3, -9186.7, "linden"), (7600.5, -9122.5, "oak"),
        (7567.0, -9196.6, "birch"), (7745.4, -9320.9, "linden"), (7603.3, -9029.9, "conifer"),
        (7724.2, -9297.5, "linden"), (7651.8, -9171.8, "oak"), (7640.0, -9260.5, "birch"),
        (7733.5, -9166.4, "linden"), (7552.8, -9284.1, "birch"), (7572.4, -9081.9, "linden"),
        (7718.1, -9324.9, "conifer"), (7716.0, -9271.5, "linden"), (7531.3, -9278.5, "oak"),
        (7595.2, -9009.2, "birch"), (7708.0, -9222.4, "linden"), (7611.0, -9226.0, "oak"),
        (7720.0, -9060.0, "linden"), (7580.0, -9240.0, "oak"),
    ],
    "sw_e": [
        (7802.6, -9265.1, "linden"), (7826.0, -9020.2, "oak"), (7882.5, -9013.8, "birch"),
        (7830.0, -9173.0, "linden"), (7809.8, -9010.7, "conifer"), (7856.8, -9282.2, "linden"),
        (7808.1, -9245.3, "oak"), (7841.3, -9114.1, "birch"), (7847.8, -9260.1, "linden"),
        (7828.4, -9276.5, "oak"), (7877.1, -9198.6, "birch"), (7821.2, -9202.8, "linden"),
        (7760.9, -9253.5, "conifer"), (7783.0, -9021.0, "oak"), (7752.0, -9325.0, "birch"),
        (7860.0, -9040.0, "linden"), (7760.0, -9025.0, "linden"),
    ],
    "ne_w": [
        (7976.8, -8882.8, "linden"), (8147.3, -8705.9, "oak"),
        (8048.0, -9043.3, "birch"), (7989.4, -9013.3, "linden"), (8051.5, -8924.4, "oak"),
        (8122.2, -8696.1, "birch"), (8119.7, -8620.0, "linden"), (8129.9, -8879.8, "conifer"),
        (8106.2, -8609.6, "linden"), (8105.7, -8947.9, "oak"), (7921.5, -8986.7, "linden"),
        (8004.0, -8720.1, "oak"), (7965.4, -8995.3, "birch"), (8099.5, -8818.4, "linden"),
        (8052.7, -8811.9, "conifer"), (7962.7, -8852.5, "oak"), (8141.3, -8889.8, "birch"),
        (7990.0, -8630.0, "linden"), (8085.0, -8770.0, "oak"), (7940.0, -9090.0, "birch"),
    ],
    "ne_e": [
        (8241.8, -8855.9, "linden"), (8312.7, -8848.9, "oak"), (8267.4, -9071.6, "birch"),
        (8309.5, -8664.2, "linden"), (8337.7, -8668.5, "conifer"), (8257.0, -8817.7, "linden"),
        (8231.2, -8868.0, "oak"), (8267.5, -8736.8, "birch"), (8307.5, -8864.5, "linden"),
        (8283.1, -8944.0, "oak"), (8233.1, -8651.3, "birch"), (8276.3, -8892.8, "linden"),
        (8223.4, -8853.2, "conifer"), (8207.0, -9053.6, "linden"), (8330.0, -8720.0, "oak"),
        (8320.0, -8800.0, "birch"), (8300.0, -8615.0, "linden"), (8140.0, -9085.0, "conifer"),
        # Cycle 3: densified Bossental east-rim tree belt (x 8250..8344)
        (8271.4, -8855.0, "oak"), (8286.8, -8722.2, "conifer"), (8338.0, -8679.9, "oak"),
        (8332.1, -8955.7, "birch"), (8271.5, -8625.4, "birch"), (8298.2, -9015.3, "birch"),
        (8291.9, -9061.8, "linden"), (8318.3, -8910.6, "conifer"), (8256.3, -8784.6, "birch"),
        (8301.9, -8795.4, "oak"), (8252.8, -8619.8, "oak"), (8321.8, -9081.6, "oak"),
        (8250.9, -8765.4, "oak"), (8302.6, -8700.9, "linden"), (8252.2, -8706.5, "linden"),
        (8276.3, -8765.5, "oak"),
    ],
    "se_w": [
        (7963.4, -9114.1, "conifer"), (8072.2, -9235.3, "linden"), (7987.3, -9194.7, "oak"),
        (8086.3, -9190.1, "birch"), (8171.3, -9139.0, "linden"), (7964.5, -9191.4, "oak"),
        (8135.8, -9332.9, "birch"), (8100.5, -9121.1, "linden"), (7974.4, -9169.6, "conifer"),
        (8134.7, -9129.4, "linden"), (7937.3, -9207.3, "oak"), (8062.1, -9279.1, "oak"),
        (8068.2, -9138.5, "birch"), (7997.6, -9276.9, "linden"), (8181.1, -9126.4, "conifer"),
        (7985.8, -9247.1, "oak"), (8040.0, -9340.0, "linden"), (7920.0, -9140.0, "birch"),
        (8100.0, -9300.0, "linden"),
    ],
    "se_e": [
        (8310.7, -9164.2, "linden"), (8340.7, -9271.2, "oak"), (8322.2, -9214.8, "birch"),
        (8234.2, -9171.0, "linden"), (8306.9, -9186.2, "conifer"), (8308.4, -9251.1, "linden"),
        (8301.9, -9330.6, "oak"), (8292.8, -9258.4, "birch"), (8274.7, -9226.5, "linden"),
        (8327.2, -9179.6, "oak"), (8236.8, -9190.3, "birch"), (8250.0, -9157.2, "linden"),
        (8215.4, -9142.5, "birch"), (8204.2, -9283.5, "linden"), (8181.1, -9126.4, "conifer"),
        (8217.9, -9122.9, "linden"), (8179.9, -9327.7, "birch"), (8219.1, -9286.6, "linden"),
        (8330.0, -9330.0, "linden"), (8290.0, -9135.0, "oak"),
        # Cycle 3: densified Bossental east-rim tree belt (x 8250..8344)
        (8318.4, -9122.9, "oak"), (8268.5, -9123.2, "oak"), (8321.5, -9192.2, "oak"),
        (8283.3, -9263.1, "birch"), (8311.3, -9312.3, "birch"), (8275.7, -9130.9, "oak"),
        (8302.1, -9298.1, "birch"), (8258.0, -9233.4, "linden"), (8251.9, -9191.7, "birch"),
        (8336.8, -9113.3, "conifer"), (8316.6, -9112.0, "oak"), (8311.3, -9341.8, "conifer"),
        (8267.3, -9181.9, "birch"), (8301.6, -9205.6, "birch"), (8292.4, -9187.9, "birch"),
        (8328.2, -9171.3, "birch"),
    ],
}

# Pre-existing tree positions from Cycle 1 manifests (to keep cross-block spacing >= 7 m)
ALL_RESERVED_TREES = []
for _k in ("nw_w", "nw_e", "sw_w", "sw_e", "ne_w", "ne_e", "se_w", "se_e"):
    for _t in ANCHOR_TREES[_k]:
        ALL_RESERVED_TREES.append((_t[0], _t[1]))


def _load_cycle4_plan_by_block():
    """Load validated Cycle 4 tree plan (_cycle4_plan.json) and group every point by sub-block."""
    out = {}
    p = os.path.join(SDIR, "build", "_cycle4_plan.json")
    if not os.path.exists(p):
        return out
    try:
        raw = json.load(open(p, "r", encoding="utf-8"))
    except Exception:
        return out
    for tag, pts in raw.items():
        for q in pts:
            x, z = float(q[0]), float(q[1])
            if x < 7900.0:
                k = ("nw" if z >= -9000.0 else "sw") + ("_w" if x < 7745.0 else "_e")
            else:
                k = ("ne" if z >= -9100.0 else "se") + ("_w" if x < 8125.0 else "_e")
            out.setdefault(k, []).append((x, z, tag))
    return out


_CYCLE4_PLAN_BY_BLOCK = _load_cycle4_plan_by_block()


def _load_cycle5_plan_by_block():
    """Cycle 5: validated extra native trees (SE Bossental corner cluster + Bossental/garden infill)."""
    out = {}
    p = os.path.join(SDIR, "build", "_cycle5_plan.json")
    if not os.path.exists(p):
        return out
    try:
        raw = json.load(open(p, "r", encoding="utf-8"))
    except Exception:
        return out
    for key, pts in raw.items():
        for q in pts:
            out.setdefault(key, []).append((float(q[0]), float(q[1]), str(q[2]) if len(q) > 2 else "c5"))
    return out


_CYCLE5_PLAN_BY_BLOCK = _load_cycle5_plan_by_block()


def scatter_trees_for_block(scene, rect, key, bld_pts, target_total, used_trees, rng_seed=42):
    """Add native trees up to target_total for this block: first anchors, then procedural scatter."""
    rx0, rx1, rz0, rz1 = rect
    # 1) place anchors that belong to this key
    key_anchors = ANCHOR_TREES[key]
    for i, (tx, tz, sp) in enumerate(key_anchors):
        add_tree_safe(scene, (tx, tz), species=sp, scale=round(0.86 + 0.04 * ((i * 7 + len(sp)) % 6), 2),
                      yaw=(tx * 13 + i * 29) % 360)
        used_trees.append((tx, tz))
    cur_n = len(key_anchors)
    if cur_n >= target_total:
        return cur_n
    # 2) scatter on 9 m grid inside block rect, clear of asphalt (pad 2.2 m), buildings, existing trees
    cands = []
    rng = random.Random(rng_seed)
    for gx in range(int(rx0) + 5, int(rx1) - 4, 9):
        for gz in range(int(rz0) + 5, int(rz1) - 4, 9):
            wx = gx + rng.uniform(-1.6, 1.6)
            wz = gz + rng.uniform(-1.6, 1.6)
            if not (rx0 + 3.5 <= wx <= rx1 - 3.5 and rz0 + 3.5 <= wz <= rz1 - 3.5):
                continue
            # off asphalt with 2.2 m pad
            bad = False
            for ddx, ddz in ((0, 0), (2.2, 0), (-2.2, 0), (0, 2.2), (0, -2.2),
                             (1.6, 1.6), (-1.6, 1.6), (1.6, -1.6), (-1.6, -1.6)):
                if scene.is_asphalt(wx + ddx, wz + ddz):
                    bad = True
                    break
            if bad:
                continue
            # clear of buildings
            if any((wx - bx) ** 2 + (wz - bz) ** 2 < (br + 3.0) ** 2 for bx, bz, br in bld_pts):
                continue
            cands.append((wx, wz))
    rng.shuffle(cands)
    for wx, wz in cands:
        if cur_n >= target_total:
            break
        if any((wx - px) ** 2 + (wz - pz) ** 2 < 7.4 ** 2 for px, pz in used_trees):
            continue
        sp = rng.choice(["linden", "oak", "birch", "linden", "oak", "conifer"])
        add_tree_safe(scene, (wx, wz), species=sp, scale=round(rng.uniform(0.78, 1.08), 2),
                      yaw=round(rng.uniform(0, 359), 1))
        used_trees.append((wx, wz))
        cur_n += 1
    return cur_n


def build_street_layer(scene, key, rect, bld_pts, used_trees):
    # Curbs (granite Hochbord 20 cm, smooth profile)
    for pts in CURBS_BY_KEY.get(key, []):
        add_safe_curb_ribbon(scene, pts, curb_h=0.12, width=0.20, gutter_w=0.0, skirt_depth=0.30,
                             style="granite_de", guard_asphalt=False)

    # Hedges (Cycle 3 new garden hedges use compact MASK leaf-card builder to stay inside 2.20 MiB)
    for seg, hgt, wd, sd in HEDGE_SEEDS.get(key, []):
        add_safe_hedge(scene, seg, height=hgt, width=wd, seed=sd, compact=(sd >= 300))

    # Crosswalks & StVO signs
    if key == "nw_e":
        add_prop_safe(add_rm_zebra, scene, (7753.0, -8741.5), (7775.5, -8741.5), width=3.2)
        # Eisenschmiede stop: NVV 2-bay island shelter (validated x=7778.2) + re-arraigned furniture
        add_nvv_shelter(scene, (7778.2, -8759.0), 90.0, bays=2)
        add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, (7777.8, -8766.0), clear_r=0.5, yaw=0.0)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (7777.8, -8764.4), clear_r=1.05, yaw=90.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (7777.8, -8773.8), clear_r=1.05, yaw=90.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7777.8, -8768.6), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=11)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7800.5, -8744.0), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=12)
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (7777.4, -8752.0), clear_r=0.35, style="drop_post")
        add_prop_off_asphalt(scene, furniture_de.add_stvo_bollard, (7777.4, -8756.0), clear_r=0.35, style="drop_post")
        # Muehlhaeuser Platz / Simmershaeuser stop pylons (nw_w & nw_e share corner)
        for pos, yaw in [((7592.5, -8711.2), 0.0), ((7634.4, -8694.5), 0.0), ((7632.0, -8703.5), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        # StVO signs at Eisenschmiede / Muehlhaeuser Platz crossings
        for pos, yaw, code in [
            ((7753.5, -8745.8), 90.0, "Z205"), ((7773.5, -8737.5), 270.0, "Z205"),
            ((7629.8, -8715.0), 170.0, "Z350"), ((7626.1, -8702.2), 260.0, "Z274-30"),
            ((7638.5, -8721.5), 90.0, "Z283"), ((7670.0, -8715.0), 0.0, "Z205"),
            ((7780.0, -8735.0), 270.0, "Z350"), ((7805.0, -8715.0), 0.0, "Z205"),
            ((7618.5, -8727.5), 90.0, "Z205"),
        ]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(7680.0, -8940.0), (7669.4, -8854.6), (7665.0, -8775.0),
                                  (7668.0, -8714.8), (7750.4, -8712.4), (7785.0, -8795.0),
                                  (7785.0, -8885.0), (7792.0, -8955.0), (7640.0, -8915.0)])
        # Cycle 6: NE tram catenary gap spans + Eisenschmiede frontage display stands
        try:
            add_ne_catenary_spans(scene)
        except Exception as _ecs:
            print("ne catenary warn:", _ecs)
        for pos, yaw, sty in [((7780.0, -8748.6), 270.0, "produce"), ((7780.0, -8753.2), 270.0, "backery"),
                              ((7779.6, -8760.4), 270.0, "chalkboard")]:
            add_prop_safe(add_shop_display_stand, scene, pos[0], pos[1], yaw_deg=yaw, style=sty)
        # Cycle 7: paver apron under the Eisenschmiede display stands (grey pavers, fan cells)
        try:
            _pg = _make_klin_paver_mat(scene, dark=False)
            _x0a, _x1a, _z0a, _z1a = 7776.6, 7784.2, -8764.2, -8744.0
            _nx_, _nz_ = 6, 10
            _sxa, _sza = (_x1a - _x0a) / _nx_, (_z1a - _z0a) / _nz_
            _nd = {}

            def _aid(i, j):
                k_ = (i, j)
                if k_ in _nd:
                    return _nd[k_]
                wx_ = _x0a + i * _sxa
                wz_ = _z0a + j * _sza
                gy_ = _ground_max(scene.fsb, wx_, wz_, 0.5 * min(_sxa, _sza)) + 0.040
                _nd[k_] = scene.mesh.add_vert(*scene.to_local(wx_, gy_, wz_))
                return _nd[k_]

            _invp = 1.0 / 2.4
            for _i in range(_nx_):
                for _j in range(_nz_):
                    xa_, za_ = _x0a + _i * _sxa, _z0a + _j * _sza
                    xb_, zb_ = xa_ + _sxa, za_ + _sza
                    if any(scene.fsb.has_asphalt_pad(px_, pz_, pad=0.20) for px_, pz_ in
                           ((0.5 * (xa_ + xb_), 0.5 * (za_ + zb_)), (xa_, za_), (xb_, za_), (xb_, zb_), (xa_, zb_))):
                        continue
                    i00_, i10_, i11_, i01_ = _aid(_i, _j), _aid(_i + 1, _j), _aid(_i + 1, _j + 1), _aid(_i, _j + 1)
                    l00_ = scene.mesh.verts[i00_]; l10_ = scene.mesh.verts[i10_]; l01_ = scene.mesh.verts[i01_]
                    e1_ = (l10_[0] - l00_[0], l10_[1] - l00_[1]); e2_ = (l01_[0] - l00_[0], l01_[1] - l00_[1])
                    uvs_ = [(xa_ * _invp, za_ * _invp), (xb_ * _invp, za_ * _invp),
                            (xb_ * _invp, zb_ * _invp), (xa_ * _invp, zb_ * _invp)]
                    _emit_fan_cell(scene, scene.fsb, [i00_, i10_, i11_, i01_], uvs_, 0.5 * (xa_ + xb_), 0.5 * (za_ + zb_),
                                   _pg, _invp, 0.040, flip=(e1_[0] * e2_[1] - e1_[1] * e2_[0] >= 0.0))
        except Exception as _eap:
            print("eisenschmiede apron warn:", _eap)
        # Cycle 7: HANEL wall blade sign + planter boxes under AUGENOPTIK windows
        try:
            _bkey = _make_crisp_sign_mat(scene, "PRAXIS", (236, 240, 244), (24, 78, 138))
            _gbl = float(scene.fsb.surface_y(7773.4, -8727.5, mode="max_ground"))
            # Cycle 8: broader blade sign (face runs along z, 1.15 m) hugging the facade inside the sidewalk
            add_world_box(scene, 7775.72, _gbl + 2.82, -8728.05, 7776.42, _gbl + 3.72, -8726.95, "DarkMetalFrameDE")
            _emit_uv_quad_world(scene, [
                (7775.70, _gbl + 2.90, -8726.98), (7775.70, _gbl + 2.90, -8728.02),
                (7775.70, _gbl + 3.64, -8728.02), (7775.70, _gbl + 3.64, -8726.98)],
                _bkey, (-1.0, 0.0, 0.0))
            _emit_uv_quad_world(scene, [
                (7775.70, _gbl + 2.90, -8728.02), (7775.70, _gbl + 2.90, -8726.98),
                (7775.70, _gbl + 3.64, -8726.98), (7775.70, _gbl + 3.64, -8728.02)],
                _bkey, (1.0, 0.0, 0.0))
            add_world_box(scene, 7775.80, _gbl + 3.72, -8727.54, 7775.90, _gbl + 5.15, -8727.46, "DarkMetalFrameDE")
            add_world_box(scene, 7776.30, _gbl + 3.72, -8727.54, 7776.42, _gbl + 4.55, -8727.46, "DarkMetalFrameDE")
            # Cycle 8: wall-mounted door valance (shallow projecting canopy over the PRAXIS HANEL door)
            add_world_box(scene, 7775.55, _gbl + 2.62, -8729.15, 7776.42, _gbl + 2.74, -8725.85, "DarkMetalFrameDE")
            add_world_box(scene, 7775.50, _gbl + 2.74, -8729.20, 7775.58, _gbl + 2.92, -8725.80, "RedSteelDE", skip_bottom=True)
            # Cycle 9: crisp PRAXIS text quad on the valance front fascia
            _vkey = _make_crisp_sign_mat(scene, "PRAXIS HANEL", (190, 36, 32), (248, 246, 240))
            _emit_uv_quad_world(scene, [
                (7775.47, _gbl + 2.755, -8728.65), (7775.47, _gbl + 2.755, -8726.35),
                (7775.47, _gbl + 2.91, -8726.35), (7775.47, _gbl + 2.91, -8728.65)],
                _vkey, (-1.0, 0.0, 0.0))
            for pz_ in (-8687.0, -8697.5, -8708.0):
                add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7775.9, pz_), clear_r=0.90, yaw=0.0,
                                     radius=0.52, height=0.48, with_shrub=True, seed=74 + int(abs(pz_)))
        except Exception as _ebl:
            print("hanel blade/planter warn:", _ebl)
        # Cycle 7: extra lamp between the new NE catenary masts
        add_safe_lamp_row(scene, [(7768.5, -8646.0)], spacing=1.0, min_dedup_m=20.0, height=6.6)
    elif key == "sw_e":
        add_shop_sidewalk_sw_e(scene)
        # Cycle 3: Fasanenhof Center / Amthor-row sidewalk displays (produce tables, bakery crates, chalkboards)
        for pos, yaw, sty in [
            ((7754.2, -9002.4), 90.0, "produce"),
            ((7754.2, -9012.2), 90.0, "backery"),
            ((7754.0, -9023.2), 90.0, "backery"),
            ((7753.8, -9031.0), 90.0, "chalkboard"),
            ((7754.0, -9045.0), 90.0, "produce"),
            ((7754.2, -9090.2), 90.0, "chalkboard"),
            ((7754.4, -9159.6), 90.0, "produce"),
            ((7755.0, -9177.2), 90.0, "backery"),
        ]:
            add_prop_safe(add_shop_display_stand, scene, pos[0], pos[1], yaw_deg=yaw, style=sty)
        add_prop_safe(add_rm_zebra, scene, (7761.5, -9051.0), (7775.5, -9050.7), width=3.2)
        add_prop_safe(add_rm_zebra, scene, (7763.5, -9225.8), (7787.0, -9225.8), width=3.2)
        # Cycle 4 Koboldstrasse twin stops: east 2-bay shelter + west 1-bay shelter + CAFE AMTHOR terrace
        add_nvv_shelter(scene, (7786.5, -9178.0), 270.0, bays=2)
        add_nvv_shelter(scene, (7761.5, -9182.0), 90.0, bays=1)
        for pos, yaw in [((7785.8, -9171.5), 0.0), ((7786.0, -9194.0), 0.0), ((7760.4, -9173.6), 0.0), ((7760.2, -9179.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        add_compact_bench(scene, 7759.5, -9198.0, yaw_deg=90.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7759.5, -9194.5), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=29)
        try:
            ncafe = add_cafe_terrace(scene, 7758.8, -9171.0, n_tables=3)
            print(f"  [sw_e] cafe terrace tables placed={ncafe}")
        except Exception as _ec:
            print("cafe warn:", _ec)
        for pos, yaw in [((7757.6, -9026.0), 90.0), ((7757.6, -9020.5), 90.0), ((7780.0, -9015.0), 0.0)]:
            add_compact_bench(scene, pos[0], pos[1], yaw_deg=yaw, length=1.8)
        for pos, sd in [((7757.0, -9024.0), 21), ((7757.0, -9028.8), 22), ((7758.0, -9012.0), 23)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
        for pos in [(7759.0, -9021.0), (7759.0, -9024.5), (7760.0, -9178.0), (7760.0, -9186.0)]:
            add_compact_bollard(scene, pos[0], pos[1])
        # StVO signs at Koboldstrasse & Fasanenhof Center crossing
        for pos, yaw, code in [
            ((7774.5, -9229.5), 90.0, "Z205"), ((7776.3, -9235.5), 270.0, "Z205"),
            ((7754.4, -9055.6), 90.0, "Z205"), ((7777.5, -9046.0), 270.0, "Z205"),
            ((7772.4, -9061.9), 90.0, "Z283"), ((7770.0, -9162.0), 270.0, "Z350"),
            ((7752.0, -9150.0), 90.0, "Z283"), ((7815.0, -9055.0), 0.0, "Z205"),
            ((7800.0, -9130.0), 270.0, "Z205"),
        ]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(7854.4, -9157.7), (7771.8, -9147.4), (7776.0, -9261.6),
                                  (7773.0, -9085.0), (7778.0, -9025.0), (7825.0, -9225.0),
                                  (7815.0, -9085.0), (7790.0, -9310.0), (7840.0, -9185.0)])
    elif key == "nw_w":
        # Cycle 4: Simmershaeuser 1-bay tram shelter (validated x=7642, z=-8684)
        add_nvv_shelter(scene, (7642.0, -8684.0), 270.0, bays=1)
        for pos, yaw in [((7605.0, -8820.0), 0.0), ((7600.0, -8715.0), 0.0), ((7643.5, -8679.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (7642.0, -8689.5), clear_r=1.05, yaw=0.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (7642.0, -8678.5), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=15)
        for pos, yaw in [((7615.0, -8805.0), 90.0), ((7620.0, -8730.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.05, yaw=yaw, length=1.8)
        for pos, sd in [((7612.0, -8798.0), 13), ((7626.0, -8722.0), 14)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
        for pos, yaw, code in [((7616.5, -8812.0), 90.0, "Z205"), ((7632.0, -8734.0), 270.0, "Z283")]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(7705.0, -8960.0), (7680.0, -8870.0), (7650.0, -8775.0),
                                  (7585.2, -8876.5), (7580.0, -8725.0), (7695.0, -8660.0),
                                  (7535.0, -8770.0), (7600.0, -8950.0)])
    elif key == "sw_w":
        for pos, yaw in [((7620.0, -9180.0), 0.0), ((7585.0, -9165.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        for pos, yaw in [((7625.0, -9165.0), 90.0), ((7610.0, -9245.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.05, yaw=yaw, length=1.8)
        for pos, sd in [((7618.0, -9172.0), 24), ((7606.0, -9250.0), 25), ((7575.0, -9095.0), 26)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
        for pos, yaw, code in [((7622.0, -9236.0), 90.0, "Z205"), ((7615.0, -9092.0), 270.0, "Z283")]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(7689.9, -9227.8), (7563.0, -9071.1), (7580.0, -9205.0),
                                  (7660.0, -9065.0), (7605.0, -9305.0), (7715.0, -9135.0)])
    elif key == "ne_w":
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (8033.5, -9067.0), clear_r=1.05, yaw=0.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (8005.0, -8965.0), clear_r=1.05, yaw=90.0, length=1.8)
        for pos, sd in [((8036.0, -9062.5), 31), ((8008.0, -8968.0), 32)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
        for pos, yaw in [((8010.0, -8940.0), 0.0), ((8040.0, -8840.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        for pos, yaw, code in [((8035.0, -9052.0), 90.0, "Z205"), ((8040.0, -8960.0), 270.0, "Z205"),
                               ((7985.0, -8930.0), 270.0, "Z350")]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(7983.0, -8951.9), (8050.0, -8750.0), (8082.0, -9044.9),
                                  (7990.0, -8820.0), (8090.0, -8915.0), (7950.0, -8690.0),
                                  (8040.0, -8625.0), (8015.0, -8985.0),
                                  (7985.0, -8790.0), (8070.0, -8850.0), (8025.0, -8695.0)])
        # Cycle 6: NE garden-block benches & planters
        for pos, yaw in [((7975.0, -8795.0), 0.0), ((8060.0, -8860.0), 90.0), ((8030.0, -8705.0), 0.0)]:
            add_compact_bench(scene, pos[0], pos[1], yaw_deg=yaw, length=1.8)
        for pos, sd in [((7978.0, -8792.0), 71), ((8063.0, -8857.0), 72)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
    elif key == "ne_e":
        add_klin_forecourt(scene)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (8180.0, -9085.0), clear_r=1.05, yaw=0.0, length=1.8)
        add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, (8183.0, -9080.0), clear_r=0.95, yaw=0.0,
                             radius=0.72, height=0.56, with_shrub=True, seed=33)
        add_prop_off_asphalt(scene, furniture_de.add_deutsche_post_box, (8302.3, -8701.6), clear_r=0.5, yaw=0.0)
        add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, (8220.0, -8920.0), clear_r=1.05, yaw=90.0, length=1.8)
        for pos, yaw, code in [((8160.0, -8885.0), 90.0, "Z205"), ((8225.0, -8995.0), 270.0, "Z350"),
                               ((8280.0, -8780.0), 270.0, "Z205"), ((8330.0, -8815.0), 90.0, "Z283")]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(8160.6, -8884.5), (8225.8, -8996.8), (8338.7, -8818.6),
                                  (8260.0, -8725.0), (8300.0, -8905.0), (8180.0, -8760.0),
                                  (8240.0, -9065.0), (8290.0, -8630.0)])
    elif key == "se_w":
        for pos, yaw in [((8040.0, -9185.0), 0.0), ((8045.0, -9205.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        for pos, yaw in [((8005.0, -9210.0), 0.0), ((8075.0, -9150.0), 90.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.05, yaw=yaw, length=1.8)
        for pos, sd in [((8010.0, -9204.0), 51), ((8078.0, -9155.0), 52), ((7990.0, -9285.0), 53)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
        for pos, yaw, code in [((8031.0, -9204.0), 90.0, "Z205"), ((8048.0, -9138.0), 270.0, "Z283"),
                               ((8000.0, -9142.0), 90.0, "Z205")]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(7997.7, -9222.7), (8060.0, -9150.0), (7980.0, -9330.0),
                                  (8085.0, -9285.0), (7925.0, -9275.0), (8100.0, -9115.0)])
    elif key == "se_e":
        for pos, yaw in [((8321.9, -9173.6), 0.0), ((8211.0, -9310.0), 0.0), ((8195.0, -9275.0), 90.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_german_park_bench, pos, clear_r=1.05, yaw=yaw, length=1.8)
        for pos, sd in [((8324.0, -9170.0), 41), ((8321.0, -9176.5), 42), ((8192.0, -9278.0), 43)]:
            add_prop_off_asphalt(scene, furniture_de.add_hex_concrete_planter, pos, clear_r=0.95, yaw=0.0,
                                 radius=0.72, height=0.56, with_shrub=True, seed=sd)
        for pos, yaw in [((8229.0, -9295.0), 0.0), ((8230.0, -9168.0), 0.0)]:
            add_prop_off_asphalt(scene, furniture_de.add_nvv_stop_pylon, pos, clear_r=0.5, yaw=yaw)
        for pos, yaw, code in [((8226.0, -9282.0), 90.0, "Z205"), ((8234.0, -9165.0), 270.0, "Z205"),
                               ((8205.0, -9312.0), 90.0, "Z283"), ((8318.0, -9178.0), 270.0, "Z350")]:
            add_safe_stvo_sign(scene, pos, yaw=yaw, code=code)
        add_safe_lamp_row(scene, [(8226.6, -9282.2), (8135.4, -9273.8), (8233.0, -9165.7),
                                  (8220.0, -9125.0), (8300.0, -9130.0), (8335.0, -9215.0),
                                  (8175.0, -9210.0), (8270.0, -9250.0), (8318.0, -9285.0)])
        # Cycle 11: lightly paved (grey paver) Bossental walking path: east-west z=-9211 from x 8268..8346,
        # then north-south x=8345.5 z -9268..-9211 — terrain-conforming fan cells, verified off GM_ASPHALT
        try:
            _bpg = _make_klin_paver_mat(scene, dark=False)
            _binv = 1.0 / 2.4

            def _bgrid(_x0, _x1, _z0, _z1, _nx, _nz):
                _dx, _dz = (_x1 - _x0) / _nx, (_z1 - _z0) / _nz
                _nd = {}
                # Cycle 13: subtle wear/edging variation — granite_de border cells on the
                # first/last cell rows and every 6th joint (existing texture, no new image)

                def _bid(i, j):
                    k_ = (i, j)
                    if k_ in _nd:
                        return _nd[k_]
                    wx_ = _x0 + i * _dx
                    wz_ = _z0 + j * _dz
                    gy_ = _ground_max(scene.fsb, wx_, wz_, 0.5 * min(_dx, _dz)) + 0.042
                    _nd[k_] = scene.mesh.add_vert(*scene.to_local(wx_, gy_, wz_))
                    return _nd[k_]

                for _i in range(_nx):
                    for _j in range(_nz):
                        xa_, za_ = _x0 + _i * _dx, _z0 + _j * _dz
                        xb_, zb_ = xa_ + _dx, za_ + _dz
                        if any(scene.fsb.has_asphalt_pad(px_, pz_, pad=0.16) for px_, pz_ in
                               ((0.5 * (xa_ + xb_), 0.5 * (za_ + zb_)), (xa_, za_), (xb_, za_), (xb_, zb_), (xa_, zb_))):
                            continue
                        i00_, i10_, i11_, i01_ = _bid(_i, _j), _bid(_i + 1, _j), _bid(_i + 1, _j + 1), _bid(_i, _j + 1)
                        l00_ = scene.mesh.verts[i00_]; l10_ = scene.mesh.verts[i10_]; l01_ = scene.mesh.verts[i01_]
                        e1_ = (l10_[0] - l00_[0], l10_[1] - l00_[1]); e2_ = (l01_[0] - l00_[0], l01_[1] - l00_[1])
                        uvs_ = [(xa_ * _binv, za_ * _binv), (xb_ * _binv, za_ * _binv),
                                (xb_ * _binv, zb_ * _binv), (xa_ * _binv, zb_ * _binv)]
                        # Cycle 13 fix: subtle charcoal-grey wear cells every 7th cell (keeps grey paver look)
                        _wear = ((_i + _j) % 7 == 0) and not (_nx == 1 and _nz >= 8)
                        _bmat = _make_klin_paver_mat(scene, dark=True) if _wear else _bpg
                        _emit_fan_cell(scene, scene.fsb, [i00_, i10_, i11_, i01_], uvs_, 0.5 * (xa_ + xb_), 0.5 * (za_ + zb_),
                                       _bmat, _binv, 0.042, flip=(e1_[0] * e2_[1] - e1_[1] * e2_[0] >= 0.0))

            _bgrid(8268.0, 8346.5, -9212.0, -9210.0, 18, 1)     # east-west link
            _bgrid(8344.6, 8346.4, -9268.0, -9211.8, 1, 13)     # north-south link up the east side
        except Exception as _ebp:
            print("bossental path warn:", _ebp)
        # Cycle 10/11: low trimmed hedge strips flanking the SE Bossental path (north & south edges)
        try:
            for seg in [((8300.0, -9213.4), (8316.0, -9213.4)), ((8318.0, -9213.4), (8334.0, -9213.4)),
                        ((8302.0, -9208.6), (8318.0, -9208.6)), ((8320.0, -9208.6), (8336.0, -9208.6)),
                        ((8347.4, -9262.0), (8347.4, -9244.0)), ((8347.4, -9242.0), (8347.4, -9224.0))]:
                add_safe_hedge(scene, seg, height=0.78, width=0.58, seed=6107 + int(abs(seg[0][0])) + int(abs(seg[0][1])), compact=True)
        except Exception as _ebh:
            print("bossental hedge warn:", _ebh)
        # Cycle 6: SE garden-block benches along Hummelweg / Bossental path
        for pos, yaw in [((8168.0, -9215.0), 90.0), ((8264.0, -9255.0), 0.0), ((8320.0, -9290.0), 90.0)]:
            add_compact_bench(scene, pos[0], pos[1], yaw_deg=yaw, length=1.8)
        # Cycle 12: bench + small bin along the paved Bossental E-W path (north side, west of hedges)
        # Cycle 13: backrest faces away from path (north) -> yaw 180 so bench faces north toward the path
        add_compact_bench(scene, 8289.0, -9207.6, yaw_deg=180.0, length=1.8)
        # Cycle 13: two benches on the Bossental N-S leg (east side, facing west toward path)
        add_compact_bench(scene, 8348.6, -9245.0, yaw_deg=90.0, length=1.8)
        add_compact_bench(scene, 8348.6, -9258.0, yaw_deg=90.0, length=1.8)
        # Cycle 14: compact anthracite litter bins beside the Bossental benches
        for (bx_, bz_) in ((8287.0, -9207.6), (8348.6, -9247.2), (8348.6, -9259.2)):
            if scene.is_asphalt(bx_, bz_):
                continue
            gy_ = float(scene.fsb.surface_y(bx_, bz_, mode="max_ground"))
            add_cyl_world(scene, bx_, bz_, gy_ - 0.08, gy_ + 0.78, 0.17, "FurnDE_AnthraciteSteel", segs=8, cap_top=True)
            add_cyl_world(scene, bx_, bz_, gy_ + 0.78, gy_ + 0.86, 0.19, "DarkMetalFrameDE", segs=8, cap_top=True)

    # Native trees: anchors + scatter to block target
    n_trees = scatter_trees_for_block(scene, rect, key, bld_pts, TREE_TARGETS[key], used_trees,
                                      rng_seed=100 + sum(ord(c) for c in key))
    # Cycle 4: add validated extra canopy/tree-pit plan points (105 new native trees:
    # Bossental east slope + Hummelweg granite-pit street trees + garden infill)
    extra = _CYCLE4_PLAN_BY_BLOCK.get(key, [])
    sp_cycle = ("oak", "linden", "birch", "conifer", "linden", "oak", "birch", "linden")
    for ei, (tx, tz, tag) in enumerate(extra):
        sp = sp_cycle[(ei + sum(ord(c) for c in key)) % len(sp_cycle)]
        add_tree_safe(scene, (tx, tz), species=sp,
                      scale=round(0.82 + 0.05 * ((ei * 5 + 3) % 5), 2),
                      yaw=(tx * 11 + ei * 37) % 360)
        if _in_bounds(tx, tz) and not scene.is_asphalt(tx, tz):
            used_trees.append((tx, tz))
            n_trees += 1
            # granite Baumscheibe tree pit around every Hummelweg street tree
            if tag == "hummel":
                try:
                    _add_tree_pit(scene, tx, tz, size=1.10, depth=0.04, edge_w=0.08)
                    _add_pit_grass_tufts(scene, tx, tz)
                    _add_slim_tree_guard(scene, tx, tz)
                except Exception as _tp:
                    print("treepit warn:", _tp)
    # Cycle 5: validated extra native trees (SE Bossental corner cluster + garden/Bossental infill)
    extra5 = _CYCLE5_PLAN_BY_BLOCK.get(key, [])
    for ei, (tx, tz, tag) in enumerate(extra5):
        sp = sp_cycle[(ei + 3 + sum(ord(c) for c in key)) % len(sp_cycle)]
        add_tree_safe(scene, (tx, tz), species=sp,
                      scale=round(0.84 + 0.05 * ((ei * 7 + 2) % 5), 2),
                      yaw=(tx * 17 + ei * 41) % 360)
        if _in_bounds(tx, tz) and not scene.is_asphalt(tx, tz):
            used_trees.append((tx, tz))
            n_trees += 1
    return n_trees


TREE_TARGETS = {
    "nw_w": 34, "nw_e": 38, "sw_w": 36, "sw_e": 40,
    "ne_w": 34, "ne_e": 38, "se_w": 36, "se_e": 38,
}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def keep_building(b):
    bid = str(b.get("id") or "")
    nm = (b.get("name") or "").strip()
    shop = (b.get("shop_name") or "").strip()
    bt = (b.get("building_type") or "").lower()
    area = float(b.get("area_m2") or 0)
    if bt in ("garage", "garages", "shed", "hut", "carport", "roof", "greenhouse", "barn", "allotment_house"):
        return False
    if not (bid.startswith("Building_") or nm or shop or bt in (
            "church", "commercial", "retail", "public", "school", "kindergarten",
            "hospital", "office", "industrial", "apartments")):
        if area < 48:
            return False
    return area >= 32


def block_of(cx, cz):
    if cx < 7900.0:
        zk = "nw" if cz >= -9000.0 else "sw"
        return zk + ("_w" if cx < 7745.0 else "_e")
    zk = "ne" if cz >= -9100.0 else "se"
    return zk + ("_w" if cx < 8125.0 else "_e")


def main():
    gt = kbk.load_sector_gt(SECTOR_ID)
    sec = gt["sector"]
    bbox = [float(v) for v in gt["bbox"]]
    tiles = sec["tiles"]
    # Cycle 4: replace GT Klinikum hull (way/88119253) with 16 articulated wings + glazed atrium
    buildings = [b for b in gt["buildings"] if keep_building(b) and str(b.get("id") or "") != "way/88119253"]
    print(f"[KS-060] kept buildings: {len(buildings)} (+16 Klinikum wings +1 atrium)")

    groups = {sb["key"]: [] for sb in SUB_BLOCKS}
    for bld in buildings:
        groups[block_of(float(bld["cx"]), float(bld["cz"]))].append(bld)

    for i, (u0, u1, v0, v1, kh, wmat, rstyle, seed) in enumerate(KLIN_WINGS):
        fp = _klin_uv_rect_to_world(u0, u1, v0, v1)
        groups["ne_e"].append({
            "id": f"klin_wing_{i:02d}", "name": "", "shop_name": "", "building_type": "hospital",
            "height_m": kh, "area_m2": abs(poly_signed_area(fp)),
            "polygon_world": [[p[0], p[1]] for p in fp], "_fp": fp,
            "_klin": True, "_klin_h": kh, "_wall_mat": wmat, "_klin_roof": rstyle, "_klin_seed": seed,
            "cx": poly_centroid(fp)[0], "cz": poly_centroid(fp)[1], "roof_shape": "flat",
        })
    au0, au1, av0, av1, ah = KLIN_ATRIUM
    afp = _klin_uv_rect_to_world(au0, au1, av0, av1)
    groups["ne_e"].append({
        "id": "klin_atrium", "name": "", "shop_name": "", "building_type": "hospital",
        "height_m": ah, "area_m2": abs(poly_signed_area(afp)),
        "polygon_world": [[p[0], p[1]] for p in afp], "_fp": afp,
        "_klin": True, "_klin_h": ah, "_wall_mat": "ConcreteLightDE", "_klin_roof": "atrium",
        "_klin_seed": 99, "_klin_atrium": True,
        "cx": poly_centroid(afp)[0], "cz": poly_centroid(afp)[1], "roof_shape": "flat",
    })

    NW_SHOPS = {
        "way/272383437": ("BEL HAIR", (96, 44, 68), "east"),
    }
    NW_E_SHOPS = {
        "way/272378346": ("AUGENOPTIK BAUER", (28, 68, 128), "west"),
        "way/145029930": ("PRAXIS DR HANEL", (36, 96, 120), "west"),
        "way/272383439": ("PHYSIO FASANENHOF", (60, 110, 80), "west"),
        "way/272383442": ("FACHARZTE AMTHOR", (30, 80, 140), "west"),
    }
    SW_SHOPS = {
        "way/272383457": ("BAECKEREI AMTHOR", (146, 34, 30), "east"),
        "way/272383455": ("BACHMANNS LAEDCHEN", (36, 96, 60), "east"),
        "way/272383454": ("LANDFLEISCHEREI", (150, 42, 36), "east"),
        "way/272416627": ("SPARKASSE", (196, 34, 34), "east"),
        "way/272383429": ("FASANEN APOTHEKE", (190, 36, 36), "east"),
        "way/272383430": ("PRAXIS DR WENZEL", (30, 88, 120), "east"),
        "way/272416654": ("FRISEUR SALON", (110, 50, 90), "east"),
        "way/272416656": ("FUSSPFLEGE", (40, 110, 80), "east"),
        "way/272416658": ("REISEBUERO", (30, 70, 130), "east"),
        "way/272416660": ("CAFE AMTHOR", (120, 60, 30), "east"),
    }
    SHOP_MAPS = {"nw_w": NW_SHOPS, "nw_e": NW_E_SHOPS, "sw_w": {}, "sw_e": SW_SHOPS,
                 "ne_w": {}, "ne_e": {}, "se_w": {}, "se_e": {}}
    HERO_SKIP = {"nw_w": {"way/274596967"}, "nw_e": set(), "sw_w": set(), "sw_e": set(),
                 "ne_w": set(), "ne_e": set(), "se_w": set(), "se_e": {"Building_DEHE06180000sTJa"}}
    HERO_IDS = {"nw_w": "way/274596967", "se_e": "Building_DEHE06180000sTJa"}

    # Shared set of tree positions to guarantee >= 6.2 m global separation across all 8 blocks
    used_trees = []
    registered_specs = []

    for sb in SUB_BLOCKS:
        key = sb["key"]
        rect = sb["rect"]
        scene = MapScene(name=sb["id"], tiles=tiles, anchor_xz=sb["anchor"], radius=460.0,
                         mask_bounds=bbox, cell_size=4.0)
        register_mats(scene)

        # --- Hero landmarks first ---
        if key == "nw_w":
            add_erloeserkirche(scene)
        elif key == "se_e":
            add_versoehnungskirche(scene)

        # --- Phase A: building shells ---
        recs = []
        shop_recs = []
        skip_ids = HERO_SKIP[key]
        bld_list = [b for b in groups[key] if str(b.get("id") or "") not in skip_ids]
        for idx, bld in enumerate(bld_list):
            rec = create_shell(scene, bld, idx, sb["id"], bbox, recs)
            if rec is None:
                continue
            bid = str(bld.get("id") or "")
            shop_info = SHOP_MAPS[key].get(bid)
            if shop_info is None and not rec["is_klin"]:
                sn = (bld.get("shop_name") or "").strip()
                if sn and bid not in (HERO_IDS.get(key),):
                    shop_info = (sn.upper()[:22], (120, 36, 30))
            if shop_info:
                if apply_shopfront(scene, rec, shop_info[0], shop_info[1], side=shop_info[2] if len(shop_info) > 2 else "east"):
                    shop_recs.append(rec)

        # --- Phase A2: Cycle 4 retail facade articulation (crisp sign, striped awning, display bays) ---
        for rec in shop_recs:
            info = rec.get("shop_info")
            if not info:
                continue
            rgb = tuple(info["rgb"])
            # contrast stripe: cream on dark colour, dark red on light colour
            lum = 0.30 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]
            stripe = (242, 236, 220) if lum < 150 else (56, 40, 36)
            try:
                skey = _make_crisp_sign_mat(scene, info["text"], rgb)
                if key == "nw_e":
                    # Cycle 6: per-building depth limited only by asphalt clearance
                    if rec["id"] == "way/272378346":
                        aw_d = 1.24
                    elif rec["id"] == "way/145029930":
                        aw_d = 0.60  # Cycle 7: sidewalk 0.9 m — shallow awning + wall blade sign instead
                    else:
                        aw_d = 1.30
                elif key == "sw_e":
                    aw_d = 1.32
                else:
                    aw_d = 0.95
                _decorate_shopfront(scene, rec, skey, rgb, stripe, aw_d=aw_d)
                # Cycle 5: articulate exposed side/gable face of corner shops (retail band wraps the corner)
                side_map = {"way/272416660": "north", "way/272416658": "south",
                            "way/272416656": "south", "way/272416654": "south",
                            "way/272383457": "north", "way/272383429": "north",
                            "way/272383430": "north", "way/272416627": "north"}
                if key == "nw_e":
                    side_map = {"way/272378346": "south", "way/145029930": "north",
                                "way/272383439": "north", "way/272383442": "north"}
                if rec["id"] in side_map:
                    _decorate_shop_side(scene, rec, side=side_map[rec["id"]], sign_key=skey)
            except Exception as _es:
                print("shop decor warn:", rec["id"], _es)

        # --- Phase B: budgeted windows / balconies / dormers / chimneys / roof clutter ---
        n_shells = len(recs)
        reserve_flush = 22 * n_shells + 280 * len(shop_recs) + 20
        budget_left = VBUDGET_BY_KEY.get(key, VBUDGET) - len(scene.mesh.verts) - reserve_flush - int(sb["prop_budget"])
        print(f"[{sb['id']}] shells={n_shells} verts_after_shells={len(scene.mesh.verts)} window_budget={budget_left}")

        # Klinikum facades (all 4 faces + roof plant) -- atrium first, never budget-gated: hero complex
        klin_recs = [r for r in recs if r["is_klin"]]
        klin_recs.sort(key=lambda r: (0 if r.get("klin_atrium") else 1))
        for rec in klin_recs:
            before = len(scene.mesh.verts)
            add_klin_windows(scene, rec)
            budget_left -= (len(scene.mesh.verts) - before)
        if klin_recs:
            print(f"  [{key}] klin facades done: wings={len(klin_recs)} budget_left={budget_left}")

        order = sorted([r for r in recs if not r["is_klin"]], key=lambda r: -r["area"])
        n_left = len(order)
        tall_recs = [r for r in order if r["height_m"] >= 14.0 and r["floors"] >= 4]
        mid_recs = [r for r in order if 10.0 <= r["height_m"] < 14.5 and r["floors"] >= 2
                    and r["area"] >= 100.0 and r["roof"] in ("gable", "hip")]
        for rec in order:
            if budget_left <= 0:
                break
            frame_mat = FRAME_MATS[rec["idx"] % len(FRAME_MATS)]
            allow = budget_left / max(1, n_left)
            # Balcony stacks: tall slabs always; selected mid-rise 10.7 m rows (every 3rd)
            do_balcony = (rec in tall_recs and rec["area"] >= 120.0) or (
                rec in mid_recs and (rec["idx"] % 3 == 0) and budget_left > 160)
            do_roof_clutter = rec["roof"] in ("gable", "hip") and rec["area"] <= 420.0 and rec["floors"] >= 1
            extracost = (150 if do_balcony else 0) + (48 if do_roof_clutter else 0)
            chosen = None
            for lvl in (3, 2, 1, 0):
                wins, door, ch = build_window_list(rec, lvl)
                c = plan_cost(wins, door, ch, extras=extracost)
                if c <= max(allow * 1.38, 16.0) and c <= budget_left:
                    chosen = (wins, door, ch, lvl)
                    break
            if chosen is None and budget_left >= 4:
                wins, door, ch = build_window_list(rec, 0)
                if wins:
                    chosen = (wins[:1], None, False, 0)
            if chosen is not None:
                before = len(scene.mesh.verts)
                apply_windows(scene, rec, chosen[0], chosen[1], chosen[2], frame_mat)
                if chosen[3] >= 1:
                    # pitched-gable dormer on ~50% of eligible pitched-roof houses
                    if rec["roof"] in ("gable", "hip") and rec["area"] <= 300.0 and (rec["idx"] % 2 == 0):
                        add_roof_dormer(scene, rec, 0, 0.5 if rec["idx"] % 4 == 0 else 0.36)
                if do_balcony and chosen[3] >= 1:
                    if rec in tall_recs:
                        add_balcony_custom(scene, rec, "0", 0.5, floors=list(range(1, min(rec["floors"], 5))))
                        if rec["floors"] >= 3:
                            add_balcony_custom(scene, rec, "2", 0.42, floors=list(range(1, min(rec["floors"], 4))))
                    else:
                        add_balcony_custom(scene, rec, "0", 0.5, floors=list(range(1, min(rec["floors"], 3))))
                if do_roof_clutter:
                    # Cycle 4: stack gutter+downspout + PV + ridge vents + Velux skylights on every pitched house
                    want_pv = rec["area"] >= 68.0 and (rec["idx"] % 5 != 4) and rec["shop_edge"] is None
                    add_roof_clutter_stacked(scene, rec, want_pv=want_pv)
                if rec["shop_edge"] is not None:
                    _add_shop_upper_windows(scene, rec, chosen[0], FRAME_MATS[rec["idx"] % len(FRAME_MATS)])
                budget_left -= (len(scene.mesh.verts) - before)
            else:
                if rec["shop_edge"] is not None:
                    _add_shop_upper_windows(scene, rec, None, FRAME_MATS[rec["idx"] % len(FRAME_MATS)])
            n_left -= 1

        # --- Phase C: tram corridor + platforms ---
        fsb_data = gt["fsb"]
        if key in ("nw_w", "nw_e", "sw_e"):
            add_tram_corridor(scene, fsb_data, rect)
            rail_pts = []
            for rr in (fsb_data.get("tram_rails") or []):
                rp = rr.get("pts") or []
                for ii in range(len(rp) - 1):
                    for kk in range(2):
                        tt = kk / 2.0
                        rail_pts.append((rp[ii][0] + (rp[ii + 1][0] - rp[ii][0]) * tt,
                                         rp[ii][2] + (rp[ii + 1][2] - rp[ii][2]) * tt))
            plat_counts = []
            for pl in (fsb_data.get("stops") or {}).get("platforms") or []:
                ppts = [(float(q[0]), float(q[1])) for q in (pl.get("pts") or [])]
                if len(ppts) < 2:
                    continue
                cx_p = sum(q[0] for q in ppts) / len(ppts)
                cz_p = sum(q[1] for q in ppts) / len(ppts)
                if not (rect[0] + 2.0 <= cx_p <= rect[1] - 2.0 and rect[2] + 2.0 <= cz_p <= rect[3] - 2.0):
                    continue
                near_rails = [q for q in rail_pts if abs(q[0] - cx_p) < 18.0 and abs(q[1] - cz_p) < 75.0]
                pc = add_platform_auto(scene, ppts, name=f"plat_{pl.get('place_idx')}", half_w=1.50, rail_pts=near_rails)
                plat_counts.append(pc)
            print(f"  [{key}] platforms placed (segments per FSB platform): {plat_counts}")

        # --- Phase D: street layer & trees ---
        bld_pts = [(r["cx"], r["cz"], max(5.5, math.sqrt(r["area"]) * 0.5 + 1.5)) for r in recs]
        n_trees = build_street_layer(scene, key, rect, bld_pts, used_trees)
        print(f"[{sb['id']}] before export verts={len(scene.mesh.verts)} faces={len(scene.mesh.faces)} "
              f"blds={n_shells} trees={len(scene.tree_instances)} lamps={len(scene.lamp_positions)} "
              f"cboxes={len(scene.collision_boxes)}")

        glb_path = os.path.join(OUT_DIR, f"{sb['id']}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{sb['id']}_manifest.json")
        ok, report = scene.build_and_verify(glb_path, max_mib=2.48, out_manifest_json=manifest_path, raise_on_fail=False)
        print(f"[{sb['id']}] ok={ok} size={report.get('size_mib')} MiB verts={report.get('verts')} tris={report.get('tris')} "
              f"road_hits={report.get('road_hits')} lev={report.get('max_levitation_m')} "
              f"curb_ok={report.get('wavy_curb_ok')} curb_curv={report.get('wavy_curb_max_curv')} "
              f"mask_ov={report.get('mask_overlaps')} imgs={report.get('image_count')}")
        if not ok:
            print(f"  FAILURES [{sb['id']}]:", report.get("errors"))

        registered_specs.append({
            "scene": scene,
            "id": sb["id"],
            "name": sb["name"],
            "glb": glb_path,
            "report": report,
            "extra_masks": [{
                "minX": rect[0] + 0.5, "maxX": rect[1] - 0.5,
                "minZ": rect[2] + 0.5, "maxZ": rect[3] - 0.5,
            }],
        })

    res = kbk.register_sector_scenes(SECTOR_ID, registered_specs, supersedes=SUPERSEDES)
    if isinstance(res, dict):
        print("Registered KS-060:", {k: res.get(k) for k in ("count", "glbs", "trees", "mask_overlaps") if k in res})
        print("Registered totals:", res)
    else:
        print("Registered KS-060:", res)


if __name__ == "__main__":
    main()
