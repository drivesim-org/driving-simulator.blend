#!/usr/bin/env python3
"""
KS-003 Kulturbahnhof / Hauptbahnhof -- Cycle 1 ultra-fidelity builder.
Builds 5 sub-block GLBs (<= 3.45 MiB each) into docs/game_assets/landmarks/:
  ks003_kulturbahnhof_hero.glb
  ks003_bahnhofsplatz_tram.glb
  ks003_rail_platforms.glb
  ks003_blocks_west.glb
  ks003_blocks_east.glb

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
    --python /home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-003/build/build_ks_003.py
"""
import os
import sys
import json
import math
import random

BLEND_ROOT = "/home/user/Projects/drivesim/driving-simulator.blend"
REDZONE_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_redzone_v300")
V300_DIR = os.path.join(BLEND_ROOT, "models", "baunatal_v300")
TOOLS_DIR = os.path.join(BLEND_ROOT, "models", "kassel_v400", "tools")
SECTOR_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_DIR = os.path.join(SECTOR_DIR, "build")
ASSETS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets")
GLB_DIR = os.path.join(ASSETS_DIR, "landmarks")
TEX_DIR = os.path.join(REDZONE_DIR, "mapkit", "_tex_cache")
for _p in (REDZONE_DIR, V300_DIR, TOOLS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from mapkit import MapScene
import mapkit.core as mk_core
from mapkit import furniture_de as furn_de

TILES = [(411, 384), (411, 385), (412, 384), (412, 385)]
BBOX = (5600.0, 6340.0, -7480.0, -7280.0)
SX0, SX1, SZ0, SZ1 = 5602.0, 6338.0, -7478.0, -7282.0

# ---------------------------------------------------------------------------
FONT_B = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
if not os.path.exists(FONT_B):
    FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
if not os.path.exists(FONT_B):
    FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def _patch_font_loader():
    """Fix mapkit/furniture font lookup so verified DejaVuSans-Bold is used for crisp signage."""
    def _load_font_fixed(size, bold=True):
        for fp in (
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ) if bold else (
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ):
            if os.path.exists(fp):
                try:
                    return ImageFont.truetype(fp, int(size))
                except Exception:
                    pass
        return ImageFont.load_default()
    mk_core._load_font = _load_font_fixed
    furn_de._load_font = _load_font_fixed
    furn_de._font = lambda size, bold=True: _load_font_fixed(int(size), bold=bold)


def _save_jpg(im, name):
    path = os.path.join(TEX_DIR, name)
    os.makedirs(TEX_DIR, exist_ok=True)
    im.convert("RGB").save(path, "JPEG", quality=84, optimize=True, progressive=False, subsampling=0)
    with open(path, "rb") as f:
        raw = f.read()
    assert b"\xff\xc2" not in raw, "SOF2 in " + name
    return path


def _save_png(im, name):
    path = os.path.join(TEX_DIR, name)
    os.makedirs(TEX_DIR, exist_ok=True)
    im.save(path, "PNG", optimize=True, compress_level=9)
    return path



def ensure_kb_textures():
    """Generate custom baseline textures in mapkit _tex_cache using exact mk_* cache names."""
    names = []
    rng = random.Random(101)

    # 1) Mint / teal resin-aggregate paving (Rainer-Dierichs-Platz) + second tone
    def _mint_tex(fname, base_rgb, joint_rgb, seed):
        r = random.Random(seed)
        W = 512
        arr = np.zeros((W, W, 3), dtype=np.float32)
        base = np.array(base_rgb, dtype=np.float32)
        arr[:, :, :] = base
        noise = np.array([r.randint(-12, 12) for _ in range(W * W)], dtype=np.float32).reshape(W, W)
        arr += noise[:, :, None]
        sp = np.array([r.randint(-18, 18) for _ in range(W * W)], dtype=np.float32).reshape(W, W)
        arr += (sp * 0.32)[:, :, None]
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
        dr = ImageDraw.Draw(im)
        for k in range(0, W, 128):
            dr.line([(k, 0), (k, W)], fill=joint_rgb, width=2)
            dr.line([(0, k), (W, k)], fill=joint_rgb, width=2)
        _save_jpg(im, fname)

    if not os.path.exists(os.path.join(TEX_DIR, "mk_kb_mint_resin_512.jpg")):
        _mint_tex("mk_kb_mint_resin_512.jpg", (138.0, 178.0, 162.0), (112, 146, 134), 101)
    names.append("kb_mint_resin")
    _mint_tex("mk_kb_mint_resin2_512.jpg", (124.0, 166.0, 156.0), (102, 134, 126), 202)
    names.append("kb_mint_resin2")

    # 2) Warm honey-cedar slatted timber vault (RegioTram / train hall arch interior) -- always refreshed
    # Authentic rich honey-orange timber plank PBR with per-slat grain, knots and dark recessed seams (non-emissive).
    # Cycle 5: hotter, more saturated amber-honey base so the downward-facing ceiling still reads warm honey
    # under the cool hemisphere ground bounce (no emissive on architecture).
    W = 512
    Wt = 512
    r = random.Random(42)
    # Cycle 5: saturated amber-honey palette — the vault faces DOWN so it is lit by the cool/olive hemisphere
    # ground bounce; a high-R / low-B albedo is needed for the result to read warm orange-honey timber.
    im = Image.new("RGB", (Wt, W), (255, 196, 76))
    dr = ImageDraw.Draw(im)
    n_slats = 12
    sw = Wt / n_slats
    for i in range(n_slats):
        x0 = int(i * sw); x1 = int((i + 1) * sw)
        t = r.randint(-10, 8)
        col = (max(246, min(255, 255 + min(0, t))), max(186, min(246, 212 + int(t * 0.85))), max(66, min(148, 98 + int(t * 0.55))))
        dr.rectangle([x0 + 3, 0, x1 - 3, W], fill=col)
        # fine vertical wood grain streaks
        for s in range(14):
            gx = r.randint(x0 + 4, max(x0 + 5, x1 - 4))
            dg = r.randint(-22, 18)
            dr.line([(gx, 0), (gx, W)], fill=(max(0, col[0] + dg), max(0, col[1] + int(dg * 0.8)), max(0, col[2] + int(dg * 0.6))), width=1)
        # subtle darker horizontal plank butt seams & knots
        for _k in range(2):
            ky = r.randint(20, W - 20); kx = r.randint(x0 + 8, max(x0 + 9, x1 - 8))
            dr.ellipse([kx - 3, ky - 6, kx + 3, ky + 6], fill=(max(0, col[0] - 48), max(0, col[1] - 42), max(0, col[2] - 30)))
        # dark recessed seams between slats
        dr.rectangle([x0, 0, x0 + 3, W], fill=(96, 60, 20))
        dr.rectangle([x1 - 3, 0, x1, W], fill=(108, 68, 24))
        dr.line([(x0 + 4, 0), (x0 + 4, W)], fill=(226, 154, 52), width=1)
        dr.line([(x1 - 4, 0), (x1 - 4, W)], fill=(190, 124, 38), width=1)
    # subtle plank butt joints + slight global varnish variation along length
    for _b in range(36):
        bx = r.randint(3, Wt - 4); by = r.randint(24, W - 24)
        dr.line([(bx - 14, by), (bx + 14, by)], fill=(92, 63, 34), width=1)
    arr = np.asarray(im).astype(np.float32)
    yy = np.linspace(-1.0, 1.0, W, dtype=np.float32)[:, None, None]
    arr *= (1.0 + 0.075 * yy)
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    _save_jpg(im, "mk_kb_wood_vault_512.jpg")
    names.append("kb_wood_vault")

    # 2b) Weathered German concrete-block / granite paver platform deck texture (always refreshed, non-emissive)
    # Cycle 5: tuned to medium weathered concrete (not over-bright) so close-up sv_commons_09 matches ref exposure
    Wp = 512
    rp = random.Random(303)
    npx = 8
    pxw = Wp / npx
    imp = Image.new("RGB", (Wp, Wp), (140, 129, 113))
    drp = ImageDraw.Draw(imp)
    for iy in range(npx):
        for ix in range(npx):
            x0 = int(ix * pxw); y0 = int(iy * pxw)
            v = rp.randint(-26, 20)
            stain = rp.randint(-16, 8)
            col = (max(92, min(194, 147 + v + stain)), max(82, min(184, 136 + v + stain)), max(70, min(166, 116 + v + stain)))
            drp.rectangle([x0 + 2, y0 + 2, x0 + int(pxw) - 2, y0 + int(pxw) - 2], fill=col)
            # subtle per-paver top-left highlight & bottom-right shade for concrete block relief
            drp.line([(x0 + 3, y0 + 3), (x0 + int(pxw) - 3, y0 + 3)], fill=(min(255, col[0] + 16), min(255, col[1] + 16), min(255, col[2] + 15)), width=1)
            drp.line([(x0 + 3, y0 + int(pxw) - 3), (x0 + int(pxw) - 3, y0 + int(pxw) - 3)], fill=(max(0, col[0] - 20), max(0, col[1] - 20), max(0, col[2] - 18)), width=1)
    # subtle aggregate speckle noise
    arrp = np.asarray(imp).astype(np.float32)
    noise = np.array([rp.randint(-20, 20) for _ in range(Wp * Wp)], dtype=np.float32).reshape(Wp, Wp)
    arrp += noise[:, :, None]
    arrp = np.clip(arrp, 0, 255)
    imp = Image.fromarray(arrp.astype(np.uint8), "RGB")
    drp = ImageDraw.Draw(imp)
    # expansion joints & weathered dark seams
    for k in range(0, Wp, int(pxw)):
        drp.line([(k, 0), (k, Wp)], fill=(58, 56, 52), width=3)
        drp.line([(0, k), (Wp, k)], fill=(62, 60, 56), width=3)
    # a couple of subtle rubber/scuff marks for authenticity
    for _ in range(22):
        sx = rp.randint(10, Wp - 30); sy = rp.randint(10, Wp - 30)
        drp.line([(sx, sy), (sx + rp.randint(8, 24), sy + rp.randint(-6, 6))], fill=(96, 94, 90), width=2)
    _save_jpg(imp, "mk_kb_platform_paver_512.jpg")
    names.append("kb_plat_surface_de")

    # 3) Crushed grey railway ballast (multiscale angular stone specks, weathered crushed-stone; always refreshed)
    r2 = random.Random(7)
    Wb = 512
    arrb = np.zeros((Wb, Wb, 3), dtype=np.float32)
    for c, lo, hi in ((0, 144, 230), (1, 135, 218), (2, 114, 193)):
        arrb[:, :, c] = np.array([r2.randint(lo, hi) for _ in range(Wb * Wb)], dtype=np.float32).reshape(Wb, Wb)
    imb = Image.fromarray(np.clip(arrb, 0, 255).astype(np.uint8), "RGB")
    drb = ImageDraw.Draw(imb)
    # 3,400 angular crushed stones in varying warm-grey/beige/umber tones with highlight & shadow facets
    for _ in range(3400):
        cx = r2.randint(0, Wb - 1); cy = r2.randint(0, Wb - 1)
        rx = r2.randint(3, 9); ry = r2.randint(2, 7)
        base_v = r2.randint(160, 252)
        warm = r2.randint(-12, 12)
        col = (max(56, min(252, base_v + warm)), max(54, min(250, base_v)), max(50, min(246, base_v - warm - 6)))
        pts = [(cx - rx, cy - ry * 0.4), (cx - rx * 0.3, cy - ry), (cx + rx * 0.8, cy - ry * 0.7), (cx + rx, cy + ry * 0.3), (cx + rx * 0.2, cy + ry), (cx - rx * 0.7, cy + ry * 0.6)]
        drb.polygon(pts, fill=col)
        # bright top facet & dark lower shadow facet for 3D crushed stone relief
        drb.line([pts[0], pts[1], pts[2]], fill=(min(255, col[0] + 30), min(253, col[1] + 30), min(250, col[2] + 30)), width=2)
        drb.line([pts[4], pts[5]], fill=(max(28, col[0] - 48), max(28, col[1] - 48), max(28, col[2] - 46)), width=2)
        drb.line([(cx - rx * 0.4, cy - ry * 0.1), (cx + rx * 0.5, cy + ry * 0.2)], fill=(max(40, col[0] - 26), max(40, col[1] - 26), max(40, col[2] - 26)), width=1)
    _save_jpg(imb, "mk_kb_ballast_512.jpg")
    names.append("kb_ballast")

    # 3c) DB BR642 Desiro / RB destination display strip (amber LED text on dark matrix, non-mirrored)
    def _strip_tex(key, elements, w, h, bg=(10, 10, 12), border=(42, 44, 48), border_w=4):
        path = os.path.join(TEX_DIR, f"mk_{key}_512.jpg")
        ims = Image.new("RGB", (w, h), bg)
        drs = ImageDraw.Draw(ims)
        if border:
            drs.rectangle([2, 2, w - 3, h - 3], outline=border, width=border_w)
        # elements: list of (x0frac, x1frac, text, fg, font_frac)
        for (x0f, x1f, text, fg, ffrac) in elements:
            fsz = int(h * ffrac)
            fo = ImageFont.truetype(FONT_B, fsz) if os.path.exists(FONT_B) else ImageFont.load_default()
            bb = drs.textbbox((0, 0), text, font=fo)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            bx0 = int(w * x0f); bx1 = int(w * x1f)
            if tw > (bx1 - bx0) - 8:
                fsz = max(8, int(fsz * ((bx1 - bx0) - 10) / max(1, tw)))
                fo = ImageFont.truetype(FONT_B, fsz) if os.path.exists(FONT_B) else ImageFont.load_default()
                bb = drs.textbbox((0, 0), text, font=fo); tw, th = bb[2] - bb[0], bb[3] - bb[1]
            drs.text((bx0 + ((bx1 - bx0) - tw) // 2 - bb[0], (h - th) // 2 - bb[1]), text, fill=fg, font=fo)
        _save_jpg(ims, f"mk_{key}_512.jpg")
        names.append(key)

    # 4) Sign textures (always regenerated with verified DejaVuSans-Bold for crisp legibility)
    def sign_tex(key, text, w, h, bg, fg, border=None, font_frac=0.70):
        path = os.path.join(TEX_DIR, f"mk_{key}_512.jpg")
        im = Image.new("RGB", (w, h), bg)
        dr = ImageDraw.Draw(im)
        if border:
            dr.rectangle([2, 2, w - 3, h - 3], outline=border, width=max(5, h // 18))
        fsz = int(h * font_frac)
        f = ImageFont.truetype(FONT_B, fsz) if os.path.exists(FONT_B) else ImageFont.load_default()
        bb = dr.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw > w - 26:
            fsz = max(8, int(fsz * (w - 30) / max(1, tw)))
            f = ImageFont.truetype(FONT_B, fsz) if os.path.exists(FONT_B) else ImageFont.load_default()
            bb = dr.textbbox((0, 0), text, font=f)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
        # Cycle 5: subtle dark drop shadow behind bold lettering for crisp readability at distance
        dr.text(((w - tw) // 2 - bb[0] + max(2, h // 70), (h - th) // 2 - bb[1] + max(2, h // 70)), text,
                fill=tuple(max(0, int(c * 0.25)) for c in fg), font=f)
        dr.text(((w - tw) // 2 - bb[0], (h - th) // 2 - bb[1]), text, fill=fg, font=f)
        _save_jpg(im, f"mk_{key}_512.jpg")
        names.append(key)
    # Cycle 5: sharper, higher-resolution standard shop fascia signs (768x128, bold white border + drop shadow)
    _orig_make_shop = mk_core.MaterialBank.make_shop_sign_tex
    if not getattr(mk_core.MaterialBank, "_kb_shop_patched", False):
        import hashlib as _hl
        def _make_shop_sign_tex_kb5(self, text, bg_rgb=(32, 96, 58), fg_rgb=(248, 246, 238)):
            key = "ShopSign_" + _hl.md5(f"{text}|{bg_rgb}|{fg_rgb}".encode("utf-8")).hexdigest()[:10]
            path = os.path.join(self.cache_dir, f"mk_{key}.jpg")
            self._proc_files[key] = path
            Ws, Hs = 768, 128
            ims2 = Image.new("RGB", (Ws, Hs), bg_rgb)
            drs2 = ImageDraw.Draw(ims2)
            drs2.rectangle([4, 4, Ws - 5, Hs - 5], outline=fg_rgb, width=6)
            fsz = 86 if len(text) <= 10 else (74 if len(text) <= 14 else 60)
            fo2 = ImageFont.truetype(FONT_B, fsz) if os.path.exists(FONT_B) else ImageFont.load_default()
            bb2 = drs2.textbbox((0, 0), text, font=fo2)
            tw2, th2 = bb2[2] - bb2[0], bb2[3] - bb2[1]
            if tw2 > Ws - 44:
                fsz = max(18, int(fsz * (Ws - 50) / max(1, tw2)))
                fo2 = ImageFont.truetype(FONT_B, fsz) if os.path.exists(FONT_B) else ImageFont.load_default()
                bb2 = drs2.textbbox((0, 0), text, font=fo2); tw2, th2 = bb2[2] - bb2[0], bb2[3] - bb2[1]
            tx0 = (Ws - tw2) // 2 - bb2[0]; ty0 = (Hs - th2) // 2 - bb2[1]
            drs2.text((tx0 + 3, ty0 + 3), text, fill=tuple(max(0, int(c * 0.30)) for c in fg_rgb), font=fo2)
            drs2.text((tx0, ty0), text, fill=fg_rgb, font=fo2)
            _save_jpg(ims2, f"mk_{key}.jpg")
            return key
        mk_core.MaterialBank.make_shop_sign_tex = _make_shop_sign_tex_kb5
        mk_core.MaterialBank._kb_shop_patched = True

    # 3c-2) DB BR642 Desiro front destination LED strip: crisp large amber "RB4 Korbach Hbf" on dark matrix
    _strip_tex("kb_sign_rb642", [(0.015, 0.985, "RB4 Korbach Hbf", (255, 200, 40), 0.66)], 640, 176,
               bg=(6, 7, 9), border=(28, 30, 34), border_w=6)

    # 3d) Architectural details sheet 1 (256x256): window sills/string-course/stone lintels tile
    # 3e) Architectural side-wing plaques & shop/bank signs for Bahnhofsplatz hall
    sign_tex("kb_sign_bahnhofsviertel_plaque", "BAHNHOFSPLATZ", 1024, 144, (16, 22, 34), (255, 255, 248), border=(230, 230, 220), font_frac=0.70)
    sign_tex("kb_sign_sparkasse", "SPARKASSE", 1024, 160, (255, 255, 252), (216, 12, 22), border=(216, 12, 22), font_frac=0.72)
    sign_tex("kb_sign_polizei", "POLIZEI", 1024, 160, (8, 66, 38), (255, 255, 250), border=(255, 255, 250), font_frac=0.72)
    sign_tex("kb_sign_bahn", "DEUTSCHE BAHN", 1024, 160, (255, 255, 252), (218, 12, 26), border=(28, 30, 34), font_frac=0.70)

    # 3b) Venetian blind slat textures (bright silver / dark charcoal) for strong alternating contrast
    def _blind_tex(fname, hi, lo, slat_px=10, seed=1):
        rb = random.Random(seed)
        Wd, Hd = 128, 256
        imb = Image.new("RGB", (Wd, Hd), lo)
        drb = ImageDraw.Draw(imb)
        for y in range(0, Hd, slat_px):
            t = rb.randint(-6, 6)
            c = (max(0, min(255, hi[0] + t)), max(0, min(255, hi[1] + t)), max(0, min(255, hi[2] + t)))
            drb.rectangle([0, y, Wd, y + slat_px - 3], fill=c)
        _save_jpg(imb, fname)

    _blind_tex("mk_kb_blind_silver_512.jpg", (214, 217, 222), (92, 98, 108), 10, 3)
    names.append("kb_blind_silver")
    _blind_tex("mk_kb_blind_dark_512.jpg", (104, 108, 116), (32, 34, 40), 10, 4)
    names.append("kb_blind_dark")


    sign_tex("kb_sign_hbf", "HAUPTBAHNHOF", 1024, 144, (252, 252, 248), (10, 18, 30), border=(210, 20, 28), font_frac=0.72)
    sign_tex("kb_sign_db", "DB", 256, 256, (206, 18, 30), (255, 255, 255), border=(120, 8, 14), font_frac=0.66)
    sign_tex("kb_sign_kultur", "KulturBahnhof", 1024, 144, (252, 250, 244), (206, 14, 22), border=(32, 36, 44), font_frac=0.72)
    sign_tex("kb_sign_carica", "CARICATURA", 512, 96, (252, 250, 246), (198, 12, 18), border=(198, 12, 18), font_frac=0.68)
    sign_tex("kb_sign_carica_top", "CARICATURA   KULTURBAHNHOF", 1024, 112, (250, 248, 242), (194, 12, 18), border=(194, 12, 18), font_frac=0.66)
    sign_tex("kb_sign_bali", "BALI KINO", 512, 128, (250, 236, 200), (164, 14, 18), border=(92, 14, 16), font_frac=0.68)
    sign_tex("kb_sign_reis", "HOTEL REISS", 1024, 160, (8, 18, 46), (255, 232, 158), border=(224, 188, 100), font_frac=0.82)
    sign_tex("kb_sign_viertel", "BAHNHOFVIERTEL", 1024, 144, (252, 252, 248), (10, 42, 108), border=(10, 42, 108), font_frac=0.72)
    sign_tex("kb_sign_nvv", "NVV REGIOTRAM", 768, 128, (252, 252, 248), (204, 12, 24), border=(204, 12, 24), font_frac=0.68)
    sign_tex("kb_sign_hbfblue", "KASSEL HAUPTBAHNHOF", 1024, 144, (10, 62, 146), (255, 255, 255), border=(255, 255, 255), font_frac=0.70)
    sign_tex("kb_sign_dfi", "ABFAHRT 10:42  RT1", 512, 112, (6, 8, 10), (255, 214, 44), border=(92, 94, 98), font_frac=0.56)
    sign_tex("kb_sign_dfi2", "GLEIS 4 A   NVV 10:48", 512, 112, (6, 8, 10), (255, 214, 44), border=(92, 94, 98), font_frac=0.52)
    for tk, tx in (("6a", "6 A"), ("a52", "A 5.2"), ("51a", "5.1 A"), ("4a", "4 A"),
                   ("1a", "1 A"), ("2a", "2 A"), ("3a", "3 A"), ("7a", "7 A"), ("8a", "8 A"),
                   ("9a", "9 A"), ("10a", "10 A"), ("11a", "11 A"), ("12a", "12 A"), ("13a", "13 A"), ("14a", "14 A")):
        sign_tex("kb_sign_" + tk, tx, 512, 320, (6, 56, 140), (255, 255, 255), border=(255, 255, 255), font_frac=0.72)
    sign_tex("kb_sign_street", "Rainer-Dierichs-Platz", 512, 112, (16, 70, 142), (250, 252, 255), border=(244, 246, 250), font_frac=0.48)
    sign_tex("kb_sign_taxi", "TAXI", 256, 96, (248, 222, 64), (16, 16, 16), border=(24, 24, 24), font_frac=0.68)
    sign_tex("kb_sign_sbahn", "S-BAHN  NVV", 512, 112, (14, 74, 158), (255, 255, 255), border=(244, 246, 250), font_frac=0.58)

    # Register custom textures as procedural/special materials via MaterialBank.get patch
    kb_paths = {
        "kb_mint_resin": os.path.join(TEX_DIR, "mk_kb_mint_resin_512.jpg"),
        "kb_mint_resin2": os.path.join(TEX_DIR, "mk_kb_mint_resin2_512.jpg"),
        "kb_wood_vault": os.path.join(TEX_DIR, "mk_kb_wood_vault_512.jpg"),
        "kb_ballast": os.path.join(TEX_DIR, "mk_kb_ballast_512.jpg"),
        "kb_plat_surface_de": os.path.join(TEX_DIR, "mk_kb_platform_paver_512.jpg"),
        "kb_blind_silver": os.path.join(TEX_DIR, "mk_kb_blind_silver_512.jpg"),
        "kb_blind_dark": os.path.join(TEX_DIR, "mk_kb_blind_dark_512.jpg"),
        "kb_sign_hbf": os.path.join(TEX_DIR, "mk_kb_sign_hbf_512.jpg"),
        "kb_sign_db": os.path.join(TEX_DIR, "mk_kb_sign_db_512.jpg"),
        "kb_sign_kultur": os.path.join(TEX_DIR, "mk_kb_sign_kultur_512.jpg"),
        "kb_sign_carica": os.path.join(TEX_DIR, "mk_kb_sign_carica_512.jpg"),
        "kb_sign_bali": os.path.join(TEX_DIR, "mk_kb_sign_bali_512.jpg"),
        "kb_sign_reis": os.path.join(TEX_DIR, "mk_kb_sign_reis_512.jpg"),
        "kb_sign_viertel": os.path.join(TEX_DIR, "mk_kb_sign_viertel_512.jpg"),
        "kb_sign_nvv": os.path.join(TEX_DIR, "mk_kb_sign_nvv_512.jpg"),
        "kb_sign_hbfblue": os.path.join(TEX_DIR, "mk_kb_sign_hbfblue_512.jpg"),
        "kb_sign_dfi": os.path.join(TEX_DIR, "mk_kb_sign_dfi_512.jpg"),
        "kb_sign_dfi2": os.path.join(TEX_DIR, "mk_kb_sign_dfi2_512.jpg"),
        "kb_sign_carica_top": os.path.join(TEX_DIR, "mk_kb_sign_carica_top_512.jpg"),
        "kb_sign_taxi": os.path.join(TEX_DIR, "mk_kb_sign_taxi_512.jpg"),
        "kb_sign_street": os.path.join(TEX_DIR, "mk_kb_sign_street_512.jpg"),
        "kb_sign_sbahn": os.path.join(TEX_DIR, "mk_kb_sign_sbahn_512.jpg"),
        "kb_sign_rb642": os.path.join(TEX_DIR, "mk_kb_sign_rb642_512.jpg"),
        "kb_sign_bahnhofsviertel_plaque": os.path.join(TEX_DIR, "mk_kb_sign_bahnhofsviertel_plaque_512.jpg"),
        "kb_sign_sparkasse": os.path.join(TEX_DIR, "mk_kb_sign_sparkasse_512.jpg"),
        "kb_sign_polizei": os.path.join(TEX_DIR, "mk_kb_sign_polizei_512.jpg"),
        "kb_sign_bahn": os.path.join(TEX_DIR, "mk_kb_sign_bahn_512.jpg"),
    }
    for tk in ("6a", "a52", "51a", "4a", "1a", "2a", "3a", "7a", "8a", "9a", "10a", "11a", "12a", "13a", "14a"):
        kb_paths["kb_sign_" + tk] = os.path.join(TEX_DIR, f"mk_kb_sign_{tk}_512.jpg")
    if not getattr(mk_core.MaterialBank.get, "_kb_patched", False):
        _orig_get = mk_core.MaterialBank.get

        def patched_get(self, name):
            import bpy as _bpy
            cache = self._blender_mats if hasattr(self, "_blender_mats") else {}
            if name in _bpy.data.materials:
                cache[name] = name
                return _bpy.data.materials[name]
            if name in ("kb_wood_glow", "kb_wood_glow2"):
                self._proc_files["kb_wood_vault"] = kb_paths["kb_wood_vault"]
                self._proc_files["kb_wood_glow"] = kb_paths["kb_wood_vault"]
                # Authentic non-emissive warm honey-timber PBR (roughness ~0.65, crisp real shadows)
                mat = self._build_special_mat(name, tex_key="kb_wood_vault", roughness=0.65, metallic=0.0, spec=0.26, double_sided=True, emissive_zero=True)
                cache[name] = name
                return mat
            if name == "THA7WindowAtlasDE":
                # Make THA7 window atlas double-sided so window panes are never culled by facade winding.
                mat = _orig_get(self, name)
                try:
                    mat.use_backface_culling = False
                except Exception:
                    pass
                cache[name] = name
                return mat
            if name in kb_paths:
                self._proc_files[name] = kb_paths[name]
                if name.startswith("kb_sign_"):
                    mat = self._build_special_mat(name, tex_key=name, roughness=0.52, metallic=0.04, spec=0.30, double_sided=True, emissive_zero=True)
                elif name.startswith("kb_blind_"):
                    mat = self._build_special_mat(name, tex_key=name, roughness=0.46, metallic=0.28, spec=0.38, double_sided=True, emissive_zero=True)
                elif name == "kb_plat_surface_de":
                    mat = self._build_special_mat(name, tex_key=name, roughness=0.74, metallic=0.0, spec=0.24, double_sided=True, emissive_zero=True)
                elif name == "kb_ballast":
                    mat = self._build_special_mat(name, tex_key=name, roughness=0.88, metallic=0.0, spec=0.16, double_sided=True, emissive_zero=True)
                elif name == "kb_wood_vault":
                    mat = self._build_special_mat(name, tex_key=name, roughness=0.65, metallic=0.0, spec=0.26, double_sided=True, emissive_zero=True)
                else:
                    mat = self._build_special_mat(name, tex_key=name, roughness=0.78, metallic=0.0, spec=0.22, double_sided=True, emissive_zero=True)
                cache[name] = name
                return mat
            return _orig_get(self, name)
        patched_get._kb_patched = True
        mk_core.MaterialBank.get = patched_get
    return names


def register_kb_solids(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("KB_TravertineDE", (0.90, 0.88, 0.82), 0.60, 0.0, 0.25)
    mb.register_solid_mat("KB_TravertineWarmDE", (0.83, 0.77, 0.66), 0.64, 0.0, 0.25)
    mb.register_solid_mat("KB_CreamStuccoDE", (0.88, 0.82, 0.66), 0.80, 0.0, 0.22)
    mb.register_solid_mat("KB_WaffleGreyDE", (0.40, 0.42, 0.45), 0.74, 0.02, 0.24)
    mb.register_solid_mat("KB_DarkSteelDE", (0.14, 0.15, 0.18), 0.40, 0.62, 0.38)
    mb.register_solid_mat("KB_SilverSteelDE", (0.92, 0.93, 0.95), 0.32, 0.26, 0.44)
    mb.register_solid_mat("KB_StainlessDE", (0.95, 0.95, 0.96), 0.18, 0.72, 0.50)
    mb.register_solid_mat("KB_RoyalBlueDE", (0.08, 0.20, 0.50), 0.48, 0.02, 0.30)
    mb.register_solid_mat("KB_SignRedDE", (0.70, 0.09, 0.12), 0.50, 0.04, 0.30)
    mb.register_solid_mat("KB_SignWhiteDE", (0.94, 0.94, 0.92), 0.50, 0.02, 0.30)
    mb.register_solid_mat("KB_WarmLightDE", (0.99, 0.93, 0.72), 0.40, 0.0, 0.30)
    mb.register_solid_mat("KB_WarmCeilingDE", (0.99, 0.93, 0.76), 0.55, 0.0, 0.25)
    mb.register_solid_mat("KB_BlindSilverDE", (0.70, 0.72, 0.75), 0.56, 0.12, 0.30)
    mb.register_solid_mat("KB_BlindDarkDE", (0.20, 0.22, 0.25), 0.50, 0.20, 0.32)
    mb.register_solid_mat("KB_TactileWhiteDE", (0.95, 0.95, 0.92), 0.70, 0.0, 0.22)
    mb.register_solid_mat("KB_SafetyYellowDE", (0.95, 0.76, 0.10), 0.58, 0.0, 0.25)
    mb.register_solid_mat("KB_SkyGlassDE", (0.54, 0.70, 0.80), 0.20, 0.30, 0.45)
    mb.register_solid_mat("KB_CatenaryWireDE", (0.20, 0.21, 0.23), 0.42, 0.55, 0.35)
    mb.register_solid_mat("KB_FigurePantsDE", (0.86, 0.70, 0.12), 0.66, 0.0, 0.20)
    mb.register_solid_mat("KB_FigureShirtDE", (0.44, 0.12, 0.62), 0.64, 0.0, 0.22)
    mb.register_solid_mat("KB_FigureSkinDE", (0.84, 0.64, 0.48), 0.62, 0.0, 0.22)
    mb.register_solid_mat("KB_WoodBenchDE", (0.44, 0.29, 0.17), 0.74, 0.0, 0.22)
    # Brushed light-steel arch ribs/columns: non-emissive; Cycle 5 brighter brushed silver so daylight reads light metal
    mb.register_solid_mat("KB_RibBrightDE", (0.97, 0.97, 0.98), 0.34, 0.10, 0.42)
    mb.register_solid_mat("KB_ShedRoofDE", (0.72, 0.75, 0.78), 0.42, 0.14, 0.40)
    mb.register_solid_mat("KB_TrainRedDE", (1.00, 0.15, 0.14), 0.38, 0.06, 0.36)
    mb.register_solid_mat("KB_TrainWhiteDE", (0.97, 0.97, 0.95), 0.40, 0.04, 0.30)
    mb.register_solid_mat("KB_RoofGreyDE", (0.64, 0.66, 0.69), 0.48, 0.16, 0.32)
    mb.register_solid_mat("KB_CanopyGreyDE", (0.86, 0.86, 0.85), 0.46, 0.12, 0.32)
    mb.register_solid_mat("KB_CanopyUnderDE", (0.70, 0.70, 0.70), 0.55, 0.08, 0.28)
    mb.register_solid_mat("KB_RailSteelDE", (0.84, 0.85, 0.88), 0.22, 0.58, 0.50)
    mb.register_solid_mat("KB_HVACGreyDE", (0.80, 0.82, 0.84), 0.44, 0.22, 0.36)
    mb.register_solid_mat("KB_AwningGreenDE", (0.10, 0.30, 0.18), 0.78, 0.0, 0.20)
    mb.register_solid_mat("KB_AwningRedDE", (0.48, 0.08, 0.10), 0.78, 0.0, 0.20)
    mb.register_solid_mat("KB_AwningBlueDE", (0.10, 0.20, 0.42), 0.78, 0.0, 0.20)
    mb.register_solid_mat("KB_StoneDarkDE", (0.34, 0.32, 0.29), 0.78, 0.0, 0.22)
    mb.register_solid_mat("KB_WarmCeilingGlowDE", (0.99, 0.92, 0.74), 0.55, 0.0, 0.25)
    mb.register_solid_mat("KB_CanopyUnderGlowDE", (0.91, 0.89, 0.85), 0.48, 0.04, 0.28)
    mb.register_solid_mat("RM_ZebraWhiteDE", (0.90, 0.90, 0.88), 0.72, 0.0, 0.18)
    mb.register_solid_mat("RM_TramRailSteel", (0.30, 0.31, 0.33), 0.32, 0.88, 0.50)
    # Cycle 3 additions: bright shop glass, RegioTram livery, sleeper timber, platform deck, cafe
    mb.register_solid_mat("KB_ShopGlassBrightDE", (0.62, 0.72, 0.80), 0.20, 0.22, 0.42)
    mb.register_solid_mat("KB_RegioSilverDE", (0.97, 0.98, 0.99), 0.32, 0.12, 0.36)
    mb.register_solid_mat("KB_RegioGreenDE", (0.12, 0.58, 0.24), 0.42, 0.04, 0.32)
    mb.register_solid_mat("KB_RegioYellowDE", (1.00, 0.86, 0.12), 0.40, 0.04, 0.30)
    mb.register_solid_mat("KB_RegioWindowDE", (0.27, 0.34, 0.45), 0.13, 0.36, 0.50)
    mb.register_solid_mat("KB_SleeperWoodDE", (0.66, 0.55, 0.40), 0.82, 0.0, 0.18)
    mb.register_solid_mat("KB_PlatformDeckDE", (0.72, 0.70, 0.66), 0.58, 0.0, 0.24)
    mb.register_solid_mat("KB_PlatformSideDE", (0.73, 0.71, 0.66), 0.76, 0.0, 0.22)
    mb.register_solid_mat("KB_CafeWhiteDE", (0.90, 0.89, 0.85), 0.46, 0.08, 0.32)
    mb.register_solid_mat("KB_TowerGlassDE", (0.26, 0.34, 0.44), 0.16, 0.36, 0.46)
    mb.register_solid_mat("KB_ParasolCreamDE", (0.88, 0.82, 0.66), 0.80, 0.0, 0.20)


# 2. Generic world-space geometry helpers
# ---------------------------------------------------------------------------

def _loc(scene, p):
    return scene.to_local(p[0], p[1], p[2])


def emit_quad_w(scene, pts_w, mat, out_w=None, uvs=None, uv_m=2.5, smooth=False):
    locs = [scene.to_local(*p) for p in pts_w]
    n = len(locs)
    is_tex_uv = False
    if uvs is None:
        lu = math.dist(locs[0], locs[1]) / uv_m
        lv = math.dist(locs[0], locs[-1]) / uv_m
        uvs = [(0.0, 0.0), (lu, 0.0), (lu, lv), (0.0, lv)][:n]
        is_tex_uv = True
    if out_w is not None:
        o = (out_w[0], -out_w[2], out_w[1])
        e1 = [locs[1][i] - locs[0][i] for i in range(3)]
        e2 = [locs[-1][i] - locs[0][i] for i in range(3)]
        cx = e1[1] * e2[2] - e1[2] * e2[1]
        cy = e1[2] * e2[0] - e1[0] * e2[2]
        cz = e1[0] * e2[1] - e1[1] * e2[0]
        if cx * o[0] + cy * o[1] + cz * o[2] < 0.0:
            locs = list(reversed(locs))
            uvs = list(reversed(uvs))
    else:
        o = None
    if is_tex_uv and n == 4:
        # World-space tiling helper: project local verts onto the facade plane (right, up)
        # so textures are upright and never mirrored regardless of edge direction or which
        # side of the quad faces the camera.  Explicit `uvs=` (signs/decals) are never touched.
        e1 = [locs[1][i] - locs[0][i] for i in range(3)]
        e2 = [locs[-1][i] - locs[0][i] for i in range(3)]
        gn = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]]
        gl = math.sqrt(sum(v * v for v in gn)) or 1.0
        gn = [v / gl for v in gn]
        # local Blender coords: [0]=East, [1]=North, [2]=Up
        if abs(gn[2]) > 0.92:
            # near-horizontal surface (floor/roof): planar East/North UVs
            uvs = [(p[0] / uv_m, p[1] / uv_m) for p in locs]
        else:
            # right = up x normal = (-ny, nx, 0) so +u runs to the viewer's right on the front face
            rgt = [-gn[1], gn[0], 0.0]
            rl = math.sqrt(sum(v * v for v in rgt)) or 1.0
            rgt = [v / rl for v in rgt]
            u0 = sum(locs[0][i] * rgt[i] for i in range(3))
            v0 = locs[0][2]
            uvs = [((p[0] * rgt[0] + p[1] * rgt[1] - u0) / uv_m,
                    (p[2] - v0) / uv_m) for p in locs]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_tri_w(scene, pts_w, mat, out_w=None, uvs=None, smooth=False):
    locs = [scene.to_local(*p) for p in pts_w]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    if out_w is not None:
        o = (out_w[0], -out_w[2], out_w[1])
        e1 = [locs[1][i] - locs[0][i] for i in range(3)]
        e2 = [locs[2][i] - locs[0][i] for i in range(3)]
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        if nx * o[0] + ny * o[1] + nz * o[2] < 0.0:
            locs = [locs[0], locs[2], locs[1]]
            uvs = [uvs[0], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in locs]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def emit_box_w(scene, x0, x1, y0, y1, z0, z1, mat, uv_m=2.5, skip_bottom=True, skip_top=False):
    if x1 < x0: x0, x1 = x1, x0
    if y1 < y0: y0, y1 = y1, y0
    if z1 < z0: z0, z1 = z1, z0
    # +x
    emit_quad_w(scene, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], mat, (1, 0, 0), uv_m=uv_m)
    # -x
    emit_quad_w(scene, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], mat, (-1, 0, 0), uv_m=uv_m)
    # +z
    emit_quad_w(scene, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, (0, 0, 1), uv_m=uv_m)
    # -z
    emit_quad_w(scene, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], mat, (0, 0, -1), uv_m=uv_m)
    # top
    if not skip_top:
        emit_quad_w(scene, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], mat, (0, 1, 0), uv_m=uv_m)
    # bottom
    if not skip_bottom:
        emit_quad_w(scene, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], mat, (0, -1, 0), uv_m=uv_m)


def emit_prism_w(scene, poly_xz, y0, y1, mat_wall, mat_top=None, uv_m=2.5, emit_bottom=False):
    """Emit subdivided vertical wall quads (and top fan cap) for convex polygon in world XZ."""
    n = len(poly_xz)
    cx = sum(p[0] for p in poly_xz) / n
    cz = sum(p[1] for p in poly_xz) / n
    for i in range(n):
        x0, z0 = poly_xz[i]
        x1, z1 = poly_xz[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 1e-4:
            continue
        mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
        out = (mx - cx, 0.0, mz - cz)
        ns = max(1, min(24, int(math.ceil(L / 4.5))))
        nv = 2 if abs(y1 - y0) > 2.4 else 1
        ymid = 0.5 * (y0 + y1)
        ys = [y0, ymid, y1] if nv == 2 else [y0, y1]
        for si in range(ns):
            ua0 = si / ns; ua1 = (si + 1) / ns
            ax0 = x0 + (x1 - x0) * ua0; az0 = z0 + (z1 - z0) * ua0
            ax1 = x0 + (x1 - x0) * ua1; az1 = z0 + (z1 - z0) * ua1
            for vi in range(len(ys) - 1):
                ya, yb = ys[vi], ys[vi + 1]
                pts = [(ax0, ya, az0), (ax1, ya, az1), (ax1, yb, az1), (ax0, yb, az0)]
                lu = L * (ua1 - ua0) / uv_m
                lv = abs(yb - ya) / uv_m
                uvs = [(0.0, 0.0), (lu, 0.0), (lu, lv), (0.0, lv)]
                emit_quad_w(scene, pts, mat_wall, out_w=out, uvs=uvs)
    if mat_top:
        for i in range(n):
            x0, z0 = poly_xz[i]
            x1, z1 = poly_xz[(i + 1) % n]
            emit_tri_w(scene, [(cx, y1, cz), (x0, y1, z0), (x1, y1, z1)], mat_top, out_w=(0, 1, 0))


def emit_cyl_w(scene, p0_w, p1_w, r0, r1, mat, segs=10, smooth=True, cap0=True, cap1=True):
    a = np.array(_loc(scene, p0_w), dtype=np.float64)
    b = np.array(_loc(scene, p1_w), dtype=np.float64)
    axis = b - a
    L = float(np.linalg.norm(axis))
    if L < 1e-5:
        return
    w = axis / L
    # perpendicular basis
    ref = np.array([0.0, 1.0, 0.0]) if abs(w[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(w, ref); u /= np.linalg.norm(u)
    v = np.cross(w, u)
    ring0 = []
    ring1 = []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        d = math.cos(ang) * u + math.sin(ang) * v
        ring0.append(tuple(a + d * r0))
        ring1.append(tuple(b + d * r1))
    for k in range(segs):
        kn = (k + 1) % segs
        idxs = [scene.mesh.add_vert(*ring0[k]), scene.mesh.add_vert(*ring0[kn]),
                scene.mesh.add_vert(*ring1[kn]), scene.mesh.add_vert(*ring1[k])]
        # orientation: outward from axis. Check with cross product
        e1 = np.array(ring0[kn]) - np.array(ring0[k])
        e2 = np.array(ring1[kn]) - np.array(ring0[k])
        nx = e1[1] * e2[2] - e1[2] * e2[1]
        ny = e1[2] * e2[0] - e1[0] * e2[2]
        nz = e1[0] * e2[1] - e1[1] * e2[0]
        mid = 0.5 * (np.array(ring0[k]) + np.array(ring0[kn])) - a
        if nx * mid[0] + ny * mid[1] + nz * mid[2] < 0.0:
            idxs = [idxs[0], idxs[3], idxs[2], idxs[1]]
        circ = 2.0 * math.pi * max(r0, r1) * 0.5 / 2.0
        uv = [(0.0, 0.0), (circ, 0.0), (circ, L / 2.0), (0.0, L / 2.0)]
        scene.mesh.add_face(idxs, mat, uvs=uv, smooth=smooth)
    if cap0 and r0 > 1e-4:
        c0 = scene.mesh.add_vert(*a)
        for k in range(segs):
            kn = (k + 1) % segs
            scene.mesh.add_face((c0, scene.mesh.add_vert(*ring0[kn]), scene.mesh.add_vert(*ring0[k])), mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)])
    if cap1 and r1 > 1e-4:
        c1 = scene.mesh.add_vert(*b)
        for k in range(segs):
            kn = (k + 1) % segs
            scene.mesh.add_face((c1, scene.mesh.add_vert(*ring1[k]), scene.mesh.add_vert(*ring1[kn])), mat, uvs=[(0.5, 0.5), (0, 0), (1, 0)])


def emit_disc_w(scene, center_w, u_dir, v_dir, radius, mat, segs=24, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Emit a disc centered at center_w lying in plane spanned by u_dir, v_dir (normal = u x v)."""
    c = np.array(center_w, dtype=np.float64)
    ud = np.array(u_dir, dtype=np.float64); ud /= np.linalg.norm(ud)
    vd = np.array(v_dir, dtype=np.float64); vd /= np.linalg.norm(vd)
    ring = [tuple(c + (math.cos(2 * math.pi * k / segs) * ud + math.sin(2 * math.pi * k / segs) * vd) * radius) for k in range(segs)]
    cl = scene.mesh.add_vert(*_loc(scene, tuple(c)))
    u0, v0, u1, v1 = uv_rect
    cu, cv = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
    rl = [scene.mesh.add_vert(*_loc(scene, p)) for p in ring]
    for k in range(segs):
        kn = (k + 1) % segs
        a0 = 2 * math.pi * k / segs; a1 = 2 * math.pi * kn / segs
        uvs = [(cu, cv),
               (cu + math.cos(a1) * (u1 - u0) * 0.5, cv + math.sin(a1) * (v1 - v0) * 0.5),
               (cu + math.cos(a0) * (u1 - u0) * 0.5, cv + math.sin(a0) * (v1 - v0) * 0.5)]
        scene.mesh.add_face((cl, rl[kn], rl[k]), mat, uvs=uvs, smooth=False)


# ---------------------------------------------------------------------------
# 3. Station UV frame helpers (verified legacy layout)
# ---------------------------------------------------------------------------
OX, OZ = 6170.0, -7305.0
UX, UZ = 0.9585, 0.2851
VX, VZ = 0.2851, -0.9585
Y_DATUM = 183.30


def uv2xz(u, v):
    return (OX + u * UX + v * VX, OZ + u * UZ + v * VZ)


def uv_pt(u, v, z):
    x, zz = uv2xz(u, v)
    return (x, Y_DATUM + z, zz)


def emit_tex_quad_w(scene, pts_w, mat, out_w, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Textured quad from 4 world corners + outward normal, mapped so the texture reads
    upright and unmirrored when viewed from outside along -out_w.
    Uses Blender UV convention (v up; glTF exporter flips V so images show upright)."""
    pts = [(float(p[0]), float(p[1]), float(p[2])) for p in pts_w]
    ox, oy, oz = float(out_w[0]), float(out_w[1]), float(out_w[2])
    # viewer's right in world (E,Up,S) = (out_z, 0, -out_x)
    rx, rz = oz, -ox
    rl = math.hypot(rx, rz)
    u0, v0, u1, v1 = uv_rect
    umid = 0.5 * (u0 + u1); vmid = 0.5 * (v0 + v1)
    if rl < 1e-6:
        xs = [p[0] for p in pts]; zs = [p[2] for p in pts]
        cx = 0.5 * (min(xs) + max(xs)); cz = 0.5 * (min(zs) + max(zs))
        hx = max(1e-6, 0.5 * (max(xs) - min(xs))); hz = max(1e-6, 0.5 * (max(zs) - min(zs)))
        uvs = []
        for p in pts:
            fx = (p[0] - cx) / hx; fz = (p[2] - cz) / hz
            if oy >= 0:
                uvs.append((umid + 0.5 * fx * (u1 - u0), vmid - 0.5 * fz * (v1 - v0)))
            else:
                uvs.append((umid + 0.5 * fx * (u1 - u0), vmid + 0.5 * fz * (v1 - v0)))
    else:
        rx /= rl; rz /= rl
        ss = [p[0] * rx + p[2] * rz for p in pts]
        ys = [p[1] for p in pts]
        sc = 0.5 * (min(ss) + max(ss)); yc = 0.5 * (min(ys) + max(ys))
        hs = max(1e-6, 0.5 * (max(ss) - min(ss))); hy = max(1e-6, 0.5 * (max(ys) - min(ys)))
        uvs = [((umid + 0.5 * ((p[0] * rx + p[2] * rz) - sc) / hs * (u1 - u0)),
                (vmid + 0.5 * ((p[1] - yc) / hy) * (v1 - v0))) for p in pts]
    emit_quad_w(scene, pts, mat, out_w=out_w, uvs=uvs)


def u_plane_quad(scene, u, v0, v1, z0, z1, facing_pos_u, mat, uv_rect=None, uv_m=2.5):
    p0 = uv_pt(u, v0, z0); p1 = uv_pt(u, v1, z0); p2 = uv_pt(u, v1, z1); p3 = uv_pt(u, v0, z1)
    s = 1.0 if facing_pos_u else -1.0
    out = (UX * s, 0.0, UZ * s)
    if uv_rect is None and not str(mat).startswith("kb_sign_"):
        emit_quad_w(scene, [p0, p1, p2, p3], mat, out_w=out, uv_m=uv_m)
    else:
        emit_tex_quad_w(scene, [p0, p1, p2, p3], mat, out, uv_rect if uv_rect is not None else (0.0, 0.0, 1.0, 1.0))


def v_plane_quad(scene, v, u0, u1, z0, z1, facing_pos_v, mat, uv_rect=None, uv_m=2.5):
    p0 = uv_pt(u0, v, z0); p1 = uv_pt(u1, v, z0); p2 = uv_pt(u1, v, z1); p3 = uv_pt(u0, v, z1)
    s = 1.0 if facing_pos_v else -1.0
    out = (VX * s, 0.0, VZ * s)
    if uv_rect is None and not str(mat).startswith("kb_sign_"):
        emit_quad_w(scene, [p0, p1, p2, p3], mat, out_w=out, uv_m=uv_m)
    else:
        emit_tex_quad_w(scene, [p0, p1, p2, p3], mat, out, uv_rect if uv_rect is not None else (0.0, 0.0, 1.0, 1.0))


def uv_prism(scene, u0, u1, v0, v1, z0, z1, mat_wall, mat_top=None, uv_m=2.5, clip=True):
    """Axis-aligned box in UV frame, optionally clipped to sector rect in world XZ."""
    poly_uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if clip:
        poly_uv = clip_uv_poly_to_sector(poly_uv)
        if len(poly_uv) < 3:
            return []
    poly_xz = [uv2xz(u, v) for u, v in poly_uv]
    y0 = Y_DATUM + z0
    y1 = Y_DATUM + z1
    emit_prism_w(scene, poly_xz, y0, y1, mat_wall, mat_top=mat_top, uv_m=uv_m)
    return poly_xz


def clip_poly_halfplane(poly, a, b, c):
    """Clip polygon to a*x + b*y <= c (Sutherland-Hodgman)."""
    out = []
    n = len(poly)
    for i in range(n):
        p0 = poly[i]; p1 = poly[(i + 1) % n]
        d0 = a * p0[0] + b * p0[1] - c
        d1 = a * p1[0] + b * p1[1] - c
        in0 = d0 <= 1e-9
        in1 = d1 <= 1e-9
        if in0:
            out.append(p0)
        if in0 != in1:
            t = d0 / (d0 - d1)
            out.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])))
    return out


def clip_uv_poly_to_sector(poly_uv):
    # world x = OX + u*UX + v*VX in [SX0, SX1]
    # world z = OZ + u*UZ + v*VZ in [SZ0, SZ1]
    p = list(poly_uv)
    p = clip_poly_halfplane(p, UX, VX, SX1 - OX)
    p = clip_poly_halfplane(p, -UX, -VX, OX - SX0)
    p = clip_poly_halfplane(p, UZ, VZ, SZ1 - OZ)
    p = clip_poly_halfplane(p, -UZ, -VZ, OZ - SZ0)
    # remove tiny duplicates
    clean = []
    for pt in p:
        if not clean or (abs(pt[0] - clean[-1][0]) + abs(pt[1] - clean[-1][1])) > 1e-3:
            clean.append(pt)
    if len(clean) > 2 and (abs(clean[0][0] - clean[-1][0]) + abs(clean[0][1] - clean[-1][1])) < 1e-3:
        clean.pop()
    return clean


def clip_poly_rect_xz(poly_xz, x0, x1, z0, z1):
    p = list(poly_xz)
    p = clip_poly_halfplane(p, 1.0, 0.0, x1)
    p = clip_poly_halfplane(p, -1.0, 0.0, -x0)
    p = clip_poly_halfplane(p, 0.0, 1.0, z1)
    p = clip_poly_halfplane(p, 0.0, -1.0, -z0)
    return p


# ---------------------------------------------------------------------------
# 4. Scene factory
# ---------------------------------------------------------------------------

def patch_glb_emissive(glb_path, mat_factors, emissive_tex_names=()):
    """Set bounded glTF emissiveFactor on selected materials.  For textured materials listed in
    emissive_tex_names (e.g. honey-timber vault), also bind emissiveTexture = baseColorTexture so the
    self-lit fill is modulated by the wood planks/grain (never a flat shadowless wash)."""
    import struct
    with open(glb_path, "rb") as f:
        raw = f.read()
    magic, ver, total = struct.unpack_from("<III", raw, 0)
    jlen, jtype = struct.unpack_from("<II", raw, 12)
    gltf = json.loads(raw[20:20 + jlen].decode("utf-8"))
    bin_off = 20 + jlen
    bin_chunk = raw[bin_off:]
    emit_tex = set(emissive_tex_names or ())
    changed = False
    for m in gltf.get("materials", []):
        nm = m.get("name", "")
        if nm in mat_factors:
            ef = [float(v) for v in mat_factors[nm]]
            m["emissiveFactor"] = ef
            changed = True
            if nm in emit_tex:
                pbr = m.get("pbrMetallicRoughness", {}) or {}
                bt = pbr.get("baseColorTexture")
                if isinstance(bt, dict) and isinstance(bt.get("index"), int):
                    m["emissiveTexture"] = {"index": int(bt["index"])}
    if not changed:
        return False
    jb = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(jb) % 4 != 0:
        jb += b" "
    out = bytearray()
    out += struct.pack("<III", magic, ver, 12 + 8 + len(jb) + len(bin_chunk))
    out += struct.pack("<II", len(jb), jtype)
    out += jb
    out += bin_chunk
    with open(glb_path, "wb") as f:
        f.write(out)
    return True


def make_scene(name, anchor_xz, radius):
    scene = MapScene(name, TILES, anchor_xz, radius=radius)
    register_kb_solids(scene)
    scene._kb_masks = []
    return scene


def add_kb_mask(scene, x0, x1, z0, z1):
    x0 = max(BBOX[0] + 0.05, min(BBOX[1] - 0.05, float(x0)))
    x1 = max(BBOX[0] + 0.05, min(BBOX[1] - 0.05, float(x1)))
    z0 = max(BBOX[2] + 0.05, min(BBOX[3] - 0.05, float(z0)))
    z1 = max(BBOX[2] + 0.05, min(BBOX[3] - 0.05, float(z1)))
    if x1 - x0 > 0.5 and z1 - z0 > 0.5:
        scene._kb_masks.append({"minX": round(x0, 2), "maxX": round(x1, 2), "minZ": round(z0, 2), "maxZ": round(z1, 2)})


def gz(scene, wx, wz):
    """Local z relative Y_DATUM from terrain height."""
    return scene.fsb.hgt_at(wx, wz) - Y_DATUM


_FULL_FSB = None


def _full_fsb():
    """Whole-sector FSB sampler (no narrow ROI) for reliable asphalt/terrain checks."""
    global _FULL_FSB
    if _FULL_FSB is None:
        _FULL_FSB = mk_core.FSBSurfaceSampler(TILES, anchor_x=5970.0, anchor_z=-7380.0, roi=None, cell_size=8.0)
    return _FULL_FSB


# ---------------------------------------------------------------------------

def _win_uv(sc, u_face, v0, v1, z0, z1, facing_pos_u, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE",
            recess=0.18, uv_rect=(0.05, 0.05, 0.45, 0.95), mullions=1, sill=True):
    """Recessed-looking UV-frame window: dark reveal box behind glass plane + proud frame bars + sill."""
    s = 1.0 if facing_pos_u else -1.0
    out = (UX * s, 0.0, UZ * s)
    dim = "KB_SignWhiteDE" if frame_mat == "KB_SignWhiteDE" else "KB_DarkSteelDE"
    # glass plane slightly PROUD of the solid wall (wall has no punched holes, so a recessed
    # plane behind the wall face would be depth-occluded and invisible). Proud glass + deep
    # surrounding frame bars + reveal liners give the recessed-window look reliably.
    u_g = u_face + 0.035 * s
    u_plane_quad(sc, u_g, v0, v1, z0, z1, facing_pos_u, mat, uv_rect=uv_rect)
    # dark reveal liner on top & bottom & sides (thin prisms from wall face out to frame front)
    ua, ub = (u_face, u_g) if s > 0 else (u_g, u_face)
    if ua > ub: ua, ub = ub, ua
    uv_prism(sc, ua, ub, v0, v1, z1 - 0.10, z1, dim, mat_top=None, uv_m=1.5, clip=False)
    if sill:
        uv_prism(sc, u_face - 0.02 * s - 0.06, u_face + 0.16 * s + 0.06, v0 - 0.12, v1 + 0.12, z0 - 0.10, z0, frame_mat, mat_top=None, uv_m=1.2, clip=False)
    else:
        uv_prism(sc, ua, ub, v0, v1, z0, z0 + 0.08, dim, mat_top=None, uv_m=1.5, clip=False)
    uv_prism(sc, ua, ub, v0, v0 + 0.08, z0, z1, dim, mat_top=None, uv_m=1.5, clip=False)
    uv_prism(sc, ua, ub, v1 - 0.08, v1, z0, z1, dim, mat_top=None, uv_m=1.5, clip=False)
    # proud frame bars on facade
    fa = u_face
    fb = u_face + 0.12 * s
    lo, hi = (fa, fb) if fa < fb else (fb, fa)
    uv_prism(sc, lo, hi, v0 - 0.06, v0 + 0.04, z0, z1, frame_mat, mat_top=None, uv_m=1.0, clip=False)
    uv_prism(sc, lo, hi, v1 - 0.04, v1 + 0.06, z0, z1, frame_mat, mat_top=None, uv_m=1.0, clip=False)
    uv_prism(sc, lo, hi, v0, v1, z1 - 0.05, z1 + 0.05, frame_mat, mat_top=None, uv_m=1.0, clip=False)
    for m in range(mullions):
        mv = v0 + (v1 - v0) * (m + 1) / (mullions + 1)
        uv_prism(sc, lo, hi, mv - 0.035, mv + 0.035, z0, z1, frame_mat, mat_top=None, uv_m=1.0, clip=False)


def _win_v(sc, v_face, u0, u1, z0, z1, facing_pos_v, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE",
           recess=0.18, uv_rect=(0.05, 0.05, 0.45, 0.95), mullions=1, sill=True):
    """Same recessed window helper on a constant-V facade (facing +V or -V)."""
    s = 1.0 if facing_pos_v else -1.0
    dim = "KB_SignWhiteDE" if frame_mat == "KB_SignWhiteDE" else "KB_DarkSteelDE"
    v_g = v_face + 0.035 * s
    v_plane_quad(sc, v_g, u0, u1, z0, z1, facing_pos_v, mat, uv_rect=uv_rect)
    va, vb = (v_face, v_g) if v_face < v_g else (v_g, v_face)
    uv_prism(sc, u0, u1, va, vb, z1 - 0.10, z1, dim, mat_top=None, uv_m=1.5, clip=False)
    if sill:
        uv_prism(sc, u0 - 0.12, u1 + 0.12, v_face - 0.06 - 0.10 * s, v_face + 0.10 * s + 0.06, z0 - 0.10, z0, frame_mat, mat_top=None, uv_m=1.2, clip=False)
    else:
        uv_prism(sc, u0, u1, va, vb, z0, z0 + 0.08, dim, mat_top=None, uv_m=1.5, clip=False)
    uv_prism(sc, u0, u0 + 0.08, va, vb, z0, z1, dim, mat_top=None, uv_m=1.5, clip=False)
    uv_prism(sc, u1 - 0.08, u1, va, vb, z0, z1, dim, mat_top=None, uv_m=1.5, clip=False)
    lo, hi = (v_face, v_face + 0.12 * s) if s > 0 else (v_face + 0.12 * s, v_face)
    uv_prism(sc, u0 - 0.06, u0 + 0.04, lo, hi, z0, z1, frame_mat, mat_top=None, uv_m=1.0, clip=False)
    uv_prism(sc, u1 - 0.04, u1 + 0.06, lo, hi, z0, z1, frame_mat, mat_top=None, uv_m=1.0, clip=False)
    uv_prism(sc, u0, u1, lo, hi, z1 - 0.05, z1 + 0.05, frame_mat, mat_top=None, uv_m=1.0, clip=False)
    for m in range(mullions):
        mv = u0 + (u1 - u0) * (m + 1) / (mullions + 1)
        uv_prism(sc, mv - 0.035, mv + 0.035, lo, hi, z0, z1, frame_mat, mat_top=None, uv_m=1.0, clip=False)


def _clock_u(sc, u, v, z, r):
    """Round skeleton clock facing +U at UV (u, v, z)."""
    c = uv_pt(u, v, z)
    ud = (VX, 0.0, VZ)      # V x Up = +U
    vd = (0.0, 1.0, 0.0)
    # dark rim disc
    emit_disc_w(sc, c, ud, vd, r * 1.12, "KB_DarkSteelDE", segs=24)
    c2 = uv_pt(u + 0.04, v, z)
    emit_disc_w(sc, c2, ud, vd, r * 0.96, "KB_SignWhiteDE", segs=24)
    # hands (12:10)
    for ang_deg, L, w in ((60.0, r * 0.62, 0.08), (30.0, r * 0.85, 0.06)):
        a = math.radians(90.0 - ang_deg)
        tip = uv_pt(u + 0.07, v + math.cos(a) * L, z + math.sin(a) * L)
        base = uv_pt(u + 0.07, v, z)
        emit_cyl_w(sc, base, tip, w, w * 0.5, "KB_DarkSteelDE", segs=6)


def _clock_v(sc, v, u, z, r, facing_pos_v=False):
    """Round clock on a constant-v wall (facing +/-V): plane spanned by U and Up."""
    c = uv_pt(u, v, z)
    s = 1.0 if facing_pos_v else -1.0
    # normal of (U x Up) = ? (UX,0,UZ)x(0,1,0) = (-UZ, 0, UX) = (-0.285, 0, 0.958) = world direction perpendicular to U = -V? V=(0.285,-0.9585) yes that's -V.
    ud = (UX * s, 0.0, UZ * s)
    vd = (0.0, 1.0, 0.0)
    emit_disc_w(sc, c, ud, vd, r * 1.14, "KB_DarkSteelDE", segs=24)
    c2 = uv_pt(u, v - 0.04 * s, z)
    emit_disc_w(sc, c2, ud, vd, r * 0.97, "KB_SignWhiteDE", segs=24)
    for ang_deg, L, w in ((60.0, r * 0.60, 0.09), (25.0, r * 0.86, 0.07)):
        a = math.radians(90.0 - ang_deg)
        tip = uv_pt(u + math.cos(a) * L * s, v - 0.07 * s, z + math.sin(a) * L)
        base = uv_pt(u, v - 0.07 * s, z)
        emit_cyl_w(sc, base, tip, w, w * 0.5, "KB_DarkSteelDE", segs=6)


# ---------------------------------------------------------------------------

def build_hero():
    name = "ks003_kulturbahnhof_hero"
    anchor = (6120.0, -7320.0)
    radius = 190.0
    sc = make_scene(name, anchor, radius)
    fsb = sc.fsb

    # =====================================================================
    # A. MAIN 1950s RECEPTION HALL with genuinely recessed glazed foyer
    # =====================================================================
    h_u0, h_u1 = -20.7, 2.4
    h_v0, h_v1 = -23.0, 22.6
    REC = 2.5
    FV0, FV1 = -13.6, 6.8           # foyer opening
    FZ0, FZ1 = 0.15, 4.62           # foyer height
    Z_TOP = 13.05

    # solid rear core (stops 2.5 m behind facade so foyer is real void)
    uv_prism(sc, h_u0, h_u1 - REC, h_v0, h_v1, -5.5, Z_TOP, "KB_TravertineDE", mat_top="concrete_conc", uv_m=3.0, clip=False)
    # left & right front wings flanking the foyer
    uv_prism(sc, h_u1 - REC, h_u1, h_v0, FV0, -2.5, Z_TOP, "KB_TravertineDE", mat_top=None, uv_m=3.0, clip=False)
    uv_prism(sc, h_u1 - REC, h_u1, FV1, h_v1, -2.5, Z_TOP, "KB_TravertineDE", mat_top=None, uv_m=3.0, clip=False)
    # lintel / upper floors above foyer
    uv_prism(sc, h_u1 - REC, h_u1, FV0, FV1, FZ1, Z_TOP, "KB_TravertineDE", mat_top=None, uv_m=3.0, clip=False)
    # full roof slab + parapet
    uv_prism(sc, h_u0, h_u1, h_v0, h_v1, Z_TOP, Z_TOP + 0.30, "concrete_conc", mat_top="concrete_conc", uv_m=4.0, clip=False)
    uv_prism(sc, h_u1 - 0.35, h_u1 + 0.15, h_v0 - 0.1, h_v1 + 0.1, Z_TOP + 0.25, Z_TOP + 0.62, "KB_TravertineDE", mat_top=None, uv_m=2.5, clip=False)
    # hero mask covering the entire hall block
    c_xs = [uv2xz(u, v)[0] for u in (h_u0, h_u1) for v in (h_v0, h_v1)]
    c_zs = [uv2xz(u, v)[1] for u in (h_u0, h_u1) for v in (h_v0, h_v1)]
    add_kb_mask(sc, min(c_xs) - 0.3, max(c_xs) + 0.3, min(c_zs) - 0.3, max(c_zs) + 0.3)

    # ---- Foyer recess: floor, warm lit ceiling, dark glazed back wall, interior piers, doors ----
    # floor slab
    emit_quad_w(sc, [uv_pt(h_u1 - REC, FV0, FZ0), uv_pt(h_u1 + 0.1, FV0, FZ0), uv_pt(h_u1 + 0.1, FV1, FZ0), uv_pt(h_u1 - REC, FV1, FZ0)],
                "KB_TravertineWarmDE", out_w=(0, 1, 0), uv_m=2.0)
    # warm lit soffit ceiling inside foyer (facing down)
    emit_quad_w(sc, [uv_pt(h_u1 - REC, FV0, FZ1), uv_pt(h_u1 - REC, FV1, FZ1), uv_pt(h_u1, FV1, FZ1), uv_pt(h_u1, FV0, FZ1)],
                "KB_WarmCeilingDE", out_w=(0, -1, 0), uv_m=3.0)
    # glowing light strips on foyer ceiling
    for lv in (-11.4, -8.0, -4.6, 2.6, 5.6):
        emit_quad_w(sc, [uv_pt(h_u1 - 2.0, lv - 0.28, FZ1 - 0.02), uv_pt(h_u1 - 2.0, lv + 0.28, FZ1 - 0.02),
                         uv_pt(h_u1 - 0.25, lv + 0.28, FZ1 - 0.02), uv_pt(h_u1 - 0.25, lv - 0.28, FZ1 - 0.02)],
                    "KB_WarmLightDE", out_w=(0, -1, 0))
    # dark glazed foyer back wall (recessed 2.4 m)
    u_plane_quad(sc, h_u1 - REC + 0.02, FV0 + 0.2, -2.2, 0.18, 4.50, True, "THA7WindowAtlasDE", uv_rect=(0.0, 0.0, 4.0, 1.0))
    u_plane_quad(sc, h_u1 - REC + 0.02, -1.6, FV1 - 0.2, 0.18, 4.50, True, "kb_blind_dark", uv_rect=(0.0, 0.0, 2.5, 1.0))
    # glass entrance doors (proud dark frames at recess front)
    for dv0, dv1 in ((-11.9, -9.4), (-8.6, -6.1), (1.4, 3.9)):
        uv_prism(sc, h_u1 - 1.72, h_u1 - 1.56, dv0, dv1, 0.18, 3.05, "KB_DarkSteelDE", mat_top=None, uv_m=1.5, clip=False)
        u_plane_quad(sc, h_u1 - 1.70, dv0 + 0.14, dv1 - 0.14, 0.34, 2.86, True, "THA7WindowAtlasDE", uv_rect=(0.1, 0.1, 0.42, 0.9))
        u_plane_quad(sc, h_u1 - 1.70, dv0 + 0.14, dv1 - 0.14, 2.15, 2.86, True, "KB_WarmLightDE")
    # deep travertine piers inside the foyer (0.95 m wide, 1.4 m deep) + proud front piers
    for pv in (FV0 + 0.55, -10.4, -6.3, -1.9, 3.6, FV1 - 0.55):
        uv_prism(sc, h_u1 - 2.35, h_u1 + 0.42, pv - 0.48, pv + 0.48, 0.0, FZ1, "KB_TravertineDE", mat_top=None, uv_m=2.2, clip=False)
        # brass/bronze base kick
        uv_prism(sc, h_u1 - 2.36, h_u1 + 0.44, pv - 0.50, pv + 0.50, 0.0, 0.34, "KB_StoneDarkDE", mat_top=None, uv_m=1.5, clip=False)
    # foyer side jamb returns (travertine)
    uv_prism(sc, h_u1 - REC, h_u1 + 0.05, FV0 - 0.14, FV0 + 0.02, 0.0, FZ1 + 0.1, "KB_TravertineDE", mat_top=None, uv_m=2.0, clip=False)
    uv_prism(sc, h_u1 - REC, h_u1 + 0.05, FV1 - 0.02, FV1 + 0.14, 0.0, FZ1 + 0.1, "KB_TravertineDE", mat_top=None, uv_m=2.0, clip=False)
    # foyer hanging station clock + info board
    _clock_u(sc, h_u1 - 1.55, 0.2, 3.45, 0.62)

    # ---- Dramatic cantilevered forecourt canopy (deep overhang, tie rods, warm downlights) ----
    CAN_U = h_u1 + 5.4
    uv_prism(sc, h_u1, CAN_U, FV0 - 0.8, FV1 + 0.8, 4.64, 5.02, "KB_SignWhiteDE", mat_top="KB_TravertineDE", uv_m=2.5, clip=False)
    # dark steel fascia all around
    uv_prism(sc, CAN_U - 0.10, CAN_U + 0.14, FV0 - 0.95, FV1 + 0.95, 4.55, 5.12, "KB_DarkSteelDE", mat_top="KB_DarkSteelDE", uv_m=1.5, clip=False)
    uv_prism(sc, h_u1, CAN_U, FV0 - 0.98, FV0 - 0.72, 4.55, 5.12, "KB_DarkSteelDE", mat_top=None, uv_m=1.5, clip=False)
    uv_prism(sc, h_u1, CAN_U, FV1 + 0.72, FV1 + 0.98, 4.55, 5.12, "KB_DarkSteelDE", mat_top=None, uv_m=1.5, clip=False)
    # slender tie rods from canopy nose up to facade
    for rv in (FV0 + 0.6, -6.0, -0.2, 5.2, FV1 - 0.6):
        a = uv_pt(CAN_U - 0.25, rv, 5.1)
        b = uv_pt(h_u1 + 0.15, rv, 9.05)
        emit_cyl_w(sc, a, b, 0.055, 0.055, "KB_DarkSteelDE", segs=6)
    # recessed downlight strips under canopy
    for lv in (-11.5, -7.0, -2.5, 2.0, 6.0):
        emit_quad_w(sc, [uv_pt(h_u1 + 1.2, lv - 0.22, 4.625), uv_pt(h_u1 + 1.2, lv + 0.22, 4.625),
                         uv_pt(CAN_U - 0.9, lv + 0.22, 4.625), uv_pt(CAN_U - 0.9, lv - 0.22, 4.625)],
                    "KB_WarmLightDE", out_w=(0, -1, 0))
    # stone threshold step in front of foyer
    uv_prism(sc, h_u1 + 0.0, CAN_U + 0.5, FV0 - 0.6, FV1 + 0.6, -0.2, 0.17, "KB_TravertineWarmDE", mat_top="KB_TravertineWarmDE", uv_m=2.5, clip=False)

    # ---- Facade upper floors: deep pilasters, recessed ribbon windows, alternating blinds ----
    uf = h_u1
    # spandrel bands + cornice
    for bz0, bz1 in ((4.62, 5.38), (8.22, 9.22), (12.25, 13.05)):
        uv_prism(sc, uf - 0.02, uf + 0.30, h_v0 - 0.12, h_v1 + 0.12, bz0, bz1, "KB_TravertineDE", mat_top=None, uv_m=2.6, clip=False)
    uv_prism(sc, uf - 0.05, uf + 0.55, h_v0 - 0.3, h_v1 + 0.3, 12.82, 13.18, "KB_TravertineDE", mat_top="KB_TravertineDE", uv_m=2.6, clip=False)
    # deep proud vertical pilasters
    vv = h_v0 + 0.35
    bay_i = 0
    while vv <= h_v1 - 0.2:
        uv_prism(sc, uf - 0.02, uf + 0.36, vv - 0.28, vv + 0.28, 5.30, 12.90, "KB_TravertineDE", mat_top=None, uv_m=2.4, clip=False)
        vv += 3.6
        bay_i += 1
    # bays: recessed windows with frames, sills, rich alternating Venetian blind variance (both floors)
    bv = h_v0 + 0.65
    b_i = 0
    _blind_cycle = ("kb_blind_silver", "THA7WindowAtlasDE", "kb_blind_dark", "kb_blind_silver", "THA7WindowAtlasDE", "kb_blind_dark", "THA7WindowAtlasDE")
    while bv + 3.1 <= h_v1 - 0.35:
        # floor 1 ribbon: varied blind states (some fully lowered silver, some dark, some open glass)
        mat1 = _blind_cycle[b_i % len(_blind_cycle)]
        if mat1 == "kb_blind_dark" and b_i % 2 == 0:
            mat1 = "THA7WindowAtlasDE"
        _win_uv(sc, uf, bv, bv + 3.0, 5.42, 8.18, True, mat=mat1, frame_mat="KB_SignWhiteDE",
                recess=0.24, uv_rect=(0.04, 0.06, 0.46, 0.94), mullions=2, sill=True)
        # floor 2 alternating blinds (silver / dark / glass) -- strong contrast with staggered phase
        mat2 = _blind_cycle[(b_i + 2) % len(_blind_cycle)]
        _win_uv(sc, uf, bv, bv + 3.0, 9.26, 12.22, True, mat=mat2, frame_mat="KB_SignWhiteDE",
                recess=0.24, uv_rect=(0.04, 0.06, 0.46, 0.94), mullions=2, sill=True)
        # small bronze balcony rail on every third bay floor 1
        if b_i % 3 == 1:
            uv_prism(sc, uf + 0.30, uf + 0.98, bv + 0.35, bv + 2.65, 5.36, 5.48, "KB_TravertineDE", mat_top="KB_TravertineDE", uv_m=1.5, clip=False)
            for rv2 in (bv + 0.4, bv + 1.5, bv + 2.6):
                uv_prism(sc, uf + 0.90, uf + 0.98, rv2 - 0.04, rv2 + 0.04, 5.42, 6.35, "KB_DarkSteelDE", mat_top=None, uv_m=1.0, clip=False)
            uv_prism(sc, uf + 0.90, uf + 0.98, bv + 0.4, bv + 2.6, 6.28, 6.40, "KB_DarkSteelDE", mat_top="KB_DarkSteelDE", uv_m=1.0, clip=False)
        bv += 3.6
        b_i += 1
    # station name lettering above canopy
    u_plane_quad(sc, uf + 0.32, -8.6, 1.4, 5.86, 7.26, True, "kb_sign_hbf")
    # side-wing & forecourt signage: DB plaque + BAHNHOFSPLATZ street plaque on canopy fascia,
    # S-Bahn sign inside Nordfluegel colonnade
    u_plane_quad(sc, CAN_U + 0.145, -9.6, -6.9, 4.58, 5.08, True, "kb_sign_bahn")
    u_plane_quad(sc, CAN_U + 0.145, 1.2, 4.44, 4.56, 5.10, True, "kb_sign_bahnhofsviertel_plaque")

    # side walls (south v=h_v0 facing -V, north v=h_v1 facing +V): framed windows & service doors
    for su_c in (-17.0, -12.5, -8.0, -3.5, 1.0):
        _win_v(sc, h_v0, su_c - 1.25, su_c + 1.25, 1.6, 3.9, False, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE", recess=0.2, mullions=1)
        _win_v(sc, h_v0, su_c - 1.25, su_c + 1.25, 5.6, 8.0, False, mat=("kb_blind_silver" if int(abs(su_c)) % 3 == 0 else "THA7WindowAtlasDE"),
               frame_mat="KB_SignWhiteDE", recess=0.2, mullions=1)
        _win_v(sc, h_v0, su_c - 1.25, su_c + 1.25, 9.5, 11.9, False, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE", recess=0.2, mullions=1)
        _win_v(sc, h_v1, su_c - 1.25, su_c + 1.25, 1.6, 3.9, True, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE", recess=0.2, mullions=1)
        _win_v(sc, h_v1, su_c - 1.25, su_c + 1.25, 5.6, 8.0, True, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE", recess=0.2, mullions=1)
        _win_v(sc, h_v1, su_c - 1.25, su_c + 1.25, 9.5, 11.9, True, mat=("kb_blind_dark" if int(abs(su_c)) % 4 == 0 else "THA7WindowAtlasDE"),
               frame_mat="KB_SignWhiteDE", recess=0.2, mullions=1)

    # Roof clutter: skylight monitors + HVAC units + parapet
    for (u_s0, u_s1, v_s0, v_s1) in ((-16.5, -12.5, -16.0, -6.0), (-16.5, -12.5, 0.0, 12.0)):
        uv_prism(sc, u_s0, u_s1, v_s0, v_s1, Z_TOP + 0.30, Z_TOP + 1.15, "KB_HVACGreyDE", mat_top="KB_SkyGlassDE", uv_m=2.5, clip=False)
    for (hu, hv, hw, hd) in ((-8.0, 14.0, 4.0, 5.5), (-6.5, -17.0, 3.2, 4.2)):
        uv_prism(sc, hu - hw * 0.5, hu + hw * 0.5, hv - hd * 0.5, hv + hd * 0.5, Z_TOP + 0.30, Z_TOP + 2.15, "KB_HVACGreyDE", mat_top="KB_HVACGreyDE", uv_m=2.2, clip=False)
        uv_prism(sc, hu - hw * 0.28, hu + hw * 0.28, hv - hd * 0.28, hv + hd * 0.28, Z_TOP + 2.15, Z_TOP + 2.32, "KB_DarkSteelDE", mat_top=None, uv_m=1.4, clip=False)

    # Rooftop 3-part sign: dark backing frame + bright lettering faces + red DB cube
    for sv in (-17.5, -12.0, -6.5, -1.0, 4.5, 10.5, 14.5):
        emit_cyl_w(sc, uv_pt(uf - 0.9, sv, Z_TOP + 0.3), uv_pt(uf - 0.9, sv, 16.15), 0.10, 0.09, "KB_DarkSteelDE", segs=6)
    for sv in (-16.0, -8.0, 0.0, 10.0, 14.5):
        emit_cyl_w(sc, uv_pt(uf - 0.9, sv, Z_TOP + 0.3), uv_pt(uf - 0.55, sv, 15.45), 0.055, 0.055, "KB_DarkSteelDE", segs=5)
    for (v0, v1, key, z0, z1, u0, u1) in (
        (-18.2, -3.0, "kb_sign_hbf", 13.55, 16.05, uf - 0.70, uf - 0.22),
        (-2.1, 2.9, "kb_sign_db", 13.38, 16.22, uf - 0.62, uf - 0.14),
        (3.7, 14.9, "kb_sign_kultur", 13.55, 16.05, uf - 0.70, uf - 0.22),
    ):
        uv_prism(sc, u0 - 0.12, u1 + 0.12, v0 - 0.16, v1 + 0.16, z0 - 0.14, z1 + 0.14, "KB_DarkSteelDE", mat_top="KB_DarkSteelDE", uv_m=2.0, clip=False)
        u_plane_quad(sc, u1 + 0.135, v0, v1, z0, z1, True, key)
        u_plane_quad(sc, u0 - 0.135, v0, v1, z0, z1, False, key)
        # under-sign support beams
        uv_prism(sc, u0 - 0.05, u1 + 0.05, v0, v1, z0 - 0.34, z0 - 0.16, "KB_DarkSteelDE", mat_top=None, uv_m=1.5, clip=False)

    # skeleton clock on facade (v = -19.4, z = 10.6)
    _clock_u(sc, uf + 0.42, -19.6, 10.55, 1.30)

    # =====================================================================
    # B. NORDFLUEGEL / CARICATURA (u -4.1..14.5, v 22.0..62.5)
    # =====================================================================
    n_u0, n_u1 = -4.1, 14.5
    n_v0, n_v1 = 22.0, 62.5
    NREC = 1.9
    NZT = 19.58
    # solid recessed shell
    uv_prism(sc, n_u0, n_u1 - NREC, n_v0, n_v1, -5.5, NZT, "KB_TravertineDE", mat_top="concrete_conc", uv_m=3.4, clip=False)
    # front upper block (above ground-floor colonnade): z 4.55..19.58, thickness NREC
    uv_prism(sc, n_u1 - NREC, n_u1, n_v0, n_v1, 4.55, NZT, "KB_TravertineDE", mat_top=None, uv_m=3.2, clip=False)
    # ground-floor recessed colonnade backdrop (bright glazed Kulturbahnhof storefronts & Caricatura gallery)
    u_plane_quad(sc, n_u1 - NREC + 0.03, n_v0 + 0.3, n_v1 - 0.3, 0.15, 4.45, True, "KB_ShopGlassBrightDE", uv_rect=(0.0, 0.0, 10.0, 1.0))
    # storefront mullions and stallrisers along the recessed colonnade glazing
    for smi in range(13):
        smv = n_v0 + 1.6 + smi * 3.15
        if smv < n_v1 - 1.0:
            uv_prism(sc, n_u1 - NREC + 0.04, n_u1 - NREC + 0.14, smv - 0.09, smv + 0.09, 0.15, 4.45, "KB_DarkSteelDE", mat_top=None, uv_m=1.5, clip=False)
    uv_prism(sc, n_u1 - NREC + 0.04, n_u1 - NREC + 0.16, n_v0 + 0.3, n_v1 - 0.3, 0.15, 0.68, "plinth_dark_de", mat_top=None, uv_m=2.0, clip=False)
    # crisp storefront fascia signs inside the colonnade
    u_plane_quad(sc, n_u1 - NREC + 0.22, 26.5, 37.5, 3.35, 4.30, True, "kb_sign_carica_top")
    u_plane_quad(sc, n_u1 - NREC + 0.22, 42.0, 53.0, 3.35, 4.30, True, "kb_sign_kultur")
    u_plane_quad(sc, n_u1 - NREC + 0.22, 21.0, 26.0, 3.45, 4.25, True, "kb_sign_nvv")
    u_plane_quad(sc, n_u1 - NREC + 0.22, 56.2, 59.7, 3.44, 4.20, True, "kb_sign_sbahn")
    # warm interior glazing panels behind select bays (well lit gallery windows)
    for (gv0, gv1) in ((23.0, 25.8), (33.4, 36.2), (40.0, 42.6), (46.8, 49.4), (53.5, 56.2), (58.2, 60.8)):
        u_plane_quad(sc, n_u1 - NREC + 0.05, gv0, gv1, 0.85, 2.95, True, "KB_WarmCeilingDE")
    # colonnade ceiling soffit
    emit_quad_w(sc, [uv_pt(n_u1 - NREC, n_v0 + 0.2, 4.52), uv_pt(n_u1 - NREC, n_v1 - 0.2, 4.52),
                     uv_pt(n_u1, n_v1 - 0.2, 4.52), uv_pt(n_u1, n_v0 + 0.2, 4.52)], "KB_WarmCeilingDE", out_w=(0, -1, 0))
    # colonnade floor
    emit_quad_w(sc, [uv_pt(n_u1 - NREC, n_v0 + 0.2, 0.14), uv_pt(n_u1, n_v0 + 0.2, 0.14),
                     uv_pt(n_u1, n_v1 - 0.2, 0.14), uv_pt(n_u1 - NREC, n_v1 - 0.2, 0.14)], "KB_TravertineWarmDE", out_w=(0, 1, 0), uv_m=2.5)
    c_xs = [uv2xz(u, v)[0] for u in (n_u0, n_u1) for v in (n_v0, n_v1)]
    c_zs = [uv2xz(u, v)[1] for u in (n_u0, n_u1) for v in (n_v0, n_v1)]
    add_kb_mask(sc, min(c_xs) - 0.3, max(c_xs) + 0.3, min(c_zs) - 0.3, max(c_zs) + 0.3)
    # round white colonnade pillars (proud at front edge)
    for ci in range(11):
        cv = 23.6 + ci * 3.80
        wx, wz = uv2xz(n_u1 + 0.10, cv)
        yb = fsb.hgt_at(wx, wz) - 0.6
        emit_cyl_w(sc, (wx, yb, wz), (wx, Y_DATUM + 4.50, wz), 0.20, 0.19, "plaster_cream_de", segs=12)
    # thin travertine canopy slab over colonnade
    uv_prism(sc, n_u1, n_u1 + 1.65, n_v0 - 0.1, n_v1 + 0.1, 4.46, 4.76, "KB_TravertineDE", mat_top="KB_TravertineDE", uv_m=2.5, clip=False)
    # East facade (facing +U): deeply recessed dark glazing + 3D waffle grid above 4.85
    u_plane_quad(sc, n_u1 - 0.30, n_v0 + 0.4, n_v1 - 0.4, 4.90, 18.40, True, "THA7WindowAtlasDE", uv_rect=(0.0, 0.0, 8.0, 4.0))
    # alternating blind panels behind selected waffle cells (second & third floor)
    for row_z0, row_z1, cyc in ((8.55, 11.40, 0), (11.95, 14.80, 2)):
        for ci in range(16):
            if ci % 4 == cyc:
                cv0 = n_v0 + 1.45 + ci * 2.30; cv1 = cv0 + 2.05
                if cv1 < n_v1 - 1.0:
                    u_plane_quad(sc, n_u1 - 0.27, cv0, cv1, row_z0, row_z1, True,
                                 "kb_blind_silver" if row_z0 < 10 else "kb_blind_dark", uv_rect=(0.0, 0.0, 1.0, 1.0))
    # Horizontal deep waffle bands
    for hz in (4.82, 8.22, 11.62, 15.02, 18.42):
        uv_prism(sc, n_u1 - 0.55, n_u1 + 0.42, n_v0 + 0.1, n_v1 - 0.1, hz - 0.27, hz + 0.27, "KB_WaffleGreyDE", mat_top="KB_WaffleGreyDE" if hz > 18 else None, uv_m=2.0, clip=False)
    # Vertical deep waffle mullions
    for col_i in range(18):
        mv = n_v0 + 1.25 + col_i * 2.30
        if mv > n_v1 - 0.5:
            break
        uv_prism(sc, n_u1 - 0.55, n_u1 + 0.44, mv - 0.19, mv + 0.19, 4.65, 18.70, "KB_WaffleGreyDE", mat_top=None, uv_m=2.0, clip=False)
        # white fabric awnings on selected bays
        if col_i in (6, 7, 8, 9, 12, 13, 14, 15):
            for az in (5.6, 9.0):
                p0 = uv_pt(n_u1 + 0.46, mv + 0.22, az + 0.98)
                p1 = uv_pt(n_u1 + 0.46, mv + 2.08, az + 0.98)
                p2 = uv_pt(n_u1 + 1.18, mv + 2.08, az + 0.12)
                p3 = uv_pt(n_u1 + 1.18, mv + 0.22, az + 0.12)
                emit_quad_w(sc, [p0, p1, p2, p3], "KB_SignWhiteDE", out_w=(UX * 0.4, 1.0, UZ * 0.4))
                emit_quad_w(sc, [p3, p2, p1, p0], "KB_SignWhiteDE", out_w=(UX * 0.4, -1.0, UZ * 0.4))
    # Red CARICATURA sign + glass poster vitrines in the colonnade + big rooftop/oriel banner
    u_plane_quad(sc, n_u1 - 1.55, 23.8, 34.0, 2.90, 4.16, True, "kb_sign_carica")
    # large crisp east-face Caricatura banner at upper facade (readable from overview and plaza)
    uv_prism(sc, n_u1 + 0.40, n_u1 + 0.56, 24.6, 38.2, 15.65, 18.05, "KB_DarkSteelDE", mat_top=None, uv_m=2.0, clip=False)
    u_plane_quad(sc, n_u1 + 0.58, 25.0, 37.8, 15.85, 17.85, True, "kb_sign_carica")
    # bold white/red band at colonnade parapet facing plaza
    u_plane_quad(sc, n_u1 + 0.42, 23.5, 38.5, 4.05, 4.78, True, "kb_sign_carica_top")
    for psv in (36.0, 44.5, 53.0):
        uv_prism(sc, n_u1 - 1.62, n_u1 - 1.54, psv - 2.5, psv + 2.5, 1.05, 3.55, "KB_DarkSteelDE", mat_top=None, uv_m=1.5, clip=False)
        u_plane_quad(sc, n_u1 - 1.52, psv - 2.35, psv + 2.35, 1.18, 3.42, True, "KB_ShopGlassBrightDE", uv_rect=(0.0, 0.0, 2.0, 1.0))
    # South gable wall (v = n_v0, facing -V): 3x3 framed square windows + giant clock
    for su_w in (3.4, 5.9, 8.4):
        for sz_w in (8.0, 11.5, 15.0):
            _win_v(sc, n_v0, su_w - 0.74, su_w + 0.74, sz_w - 0.80, sz_w + 0.80, False,
                   mat=("kb_blind_silver" if (su_w > 5 and sz_w > 12) else "THA7WindowAtlasDE"), frame_mat="KB_SignWhiteDE", recess=0.28, mullions=1)
    _clock_v(sc, n_v0 - 0.22, 11.2, 13.6, 1.62, facing_pos_v=False)
    # Roof: parapet + mechanical penthouses + stair bulkhead + chimneys
    uv_prism(sc, n_u0 - 0.05, n_u1 - 0.25, n_v0 - 0.05, n_v1 + 0.05, NZT, NZT + 0.42, "concrete_conc", mat_top="concrete_conc", uv_m=4.0, clip=False)
    uv_prism(sc, 0.5, 5.5, 28.0, 38.0, NZT + 0.42, NZT + 1.90, "concrete_conc", mat_top="concrete_conc", uv_m=3.0, clip=False)
    uv_prism(sc, 6.5, 10.5, 44.0, 52.0, NZT + 0.42, NZT + 1.65, "KB_HVACGreyDE", mat_top="KB_HVACGreyDE", uv_m=2.4, clip=False)
    for cv2 in (31.0, 40.0, 50.0, 58.0):
        uv_prism(sc, 1.2, 2.0, cv2 - 0.8, cv2 + 0.8, NZT + 0.42, NZT + 2.55, "brick_red_de", mat_top=None, uv_m=1.5, clip=False)
        uv_prism(sc, 1.05, 2.15, cv2 - 0.95, cv2 + 0.95, NZT + 2.55, NZT + 2.75, "KB_DarkSteelDE", mat_top=None, uv_m=1.2, clip=False)
    # green rooftop railing edge (thin)
    uv_prism(sc, n_u1 - 0.12, n_u1 - 0.02, n_v0, n_v1, NZT + 0.42, NZT + 1.45, "KB_RoofGreyDE", mat_top=None, uv_m=2.0, clip=False)

    # =====================================================================
    # C. SUEDFLUEGEL (terracotta clay roof + cream stucco + deep window reveals)
    # =====================================================================
    su_u0, su_u1 = -172.9, -20.7
    sv_v0, sv_v1 = -60.4, -42.6
    su_poly_uv = clip_uv_poly_to_sector([(su_u0, sv_v0), (su_u1, sv_v0), (su_u1, sv_v1), (su_u0, sv_v1)])
    su_poly_xz = [uv2xz(u, v) for u, v in su_poly_uv]
    su_ground = min(fsb.hgt_at(x, z) for x, z in su_poly_xz)
    z_base = su_ground - Y_DATUM - 1.8
    uv_prism(sc, su_u0, su_u1, sv_v0, sv_v1, z_base, 8.0, "KB_CreamStuccoDE", mat_top=None, uv_m=3.5, clip=True)
    ridge_v = -51.5
    z_eave = 8.0
    z_ridge = 12.75
    for v_eave in (sv_v1, sv_v0):
        quad_uv = [(su_u0, v_eave), (su_u1, v_eave), (su_u1, ridge_v), (su_u0, ridge_v)]
        cl = clip_uv_poly_to_sector(quad_uv)
        if len(cl) >= 3:
            pts = []
            for (uu, vv) in cl:
                t = (vv - v_eave) / (ridge_v - v_eave)
                zz = z_eave + t * (z_ridge - z_eave)
                pts.append(uv_pt(uu, vv, zz))
            for i in range(1, len(pts) - 1):
                emit_tri_w(sc, [pts[0], pts[i], pts[i + 1]], "roof_clay_de", out_w=(0.0, 1.0, 0.0), uvs=[(0, 0), (2, 0), (1, 2)])
    # gable end wall west
    g0 = uv_pt(su_u0, sv_v0, z_eave); g1 = uv_pt(su_u0, sv_v1, z_eave); gr = uv_pt(su_u0, ridge_v, z_ridge)
    emit_tri_w(sc, [g0, g1, gr], "KB_CreamStuccoDE", out_w=(-UX, 0.0, -UZ))
    # roof ridge cap
    emit_cyl_w(sc, uv_pt(su_u0, ridge_v, z_ridge + 0.05), uv_pt(-64.0, ridge_v, z_ridge + 0.05), 0.20, 0.20, "roof_clay_de", segs=6)
    # deep eave soffit & white gutter line along south wall (v=sv_v1) and north wall (v=sv_v0)
    for v_eave, sgn in ((sv_v1, 1.0), (sv_v0, -1.0)):
        quad_uv = [(su_u0, v_eave + 0.35 * sgn), (su_u1, v_eave + 0.35 * sgn), (su_u1, v_eave), (su_u0, v_eave)]
        cl = clip_uv_poly_to_sector(quad_uv)
        if len(cl) >= 3:
            pts = [uv_pt(uu, vv, z_eave - 0.08) for uu, vv in cl]
            for i in range(1, len(pts) - 1):
                emit_tri_w(sc, [pts[0], pts[i], pts[i + 1]], "KB_SignWhiteDE", out_w=(0.0, -1.0, 0.0), uvs=[(0, 0), (2, 0), (1, 1)])
    # windows south eave wall (facing +V)
    u_lim_v1 = (SZ1 - OZ + 0.9585 * sv_v1) / 0.2851
    wu = su_u0 + 4.0
    while wu <= min(su_u1 - 3.0, u_lim_v1 - 2.0):
        for wz0, wz1 in ((1.55, 3.75), (4.85, 7.05)):
            _win_v(sc, sv_v1, wu - 1.48, wu + 1.48, wz0, wz1, True,
                   mat=("kb_blind_silver" if (int(abs(wu)) % 3 == 0 and wz0 > 4) else "THA7WindowAtlasDE"),
                   frame_mat="KB_SignWhiteDE", recess=0.24, mullions=2)
        wu += 6.2
    # windows north eave wall (facing -V) -- this is the long street-facing facade inside the sector
    u_lim_v0 = (SZ1 - OZ - 0.9585 * sv_v0) / 0.2851 if False else (SZ1 - OZ + 0.9585 * sv_v0) / 0.2851
    wu = su_u0 + 4.0
    i_n = 0
    while wu <= min(su_u1 - 4.5, u_lim_v0 - 5.0):
        for wz0, wz1 in ((1.55, 3.75), (4.85, 7.05)):
            mmat = "THA7WindowAtlasDE"
            if wz0 > 4 and (i_n % 4 == 1):
                mmat = "kb_blind_dark"
            elif wz0 > 4 and (i_n % 4 == 3):
                mmat = "kb_blind_silver"
            _win_v(sc, sv_v0, wu - 1.48, wu + 1.48, wz0, wz1, False, mat=mmat, frame_mat="KB_SignWhiteDE", recess=0.24, mullions=2)
        # ground-floor arched shop door / entrance every other bay
        def _n_free(du_s, dv_s):
            px, pz = uv2xz(wu + du_s, sv_v0 + dv_s)
            return (not fsb.has_asphalt_pad(px, pz, pad=0.6)) and pz < SZ1 - 0.8
        if i_n % 2 == 0 and _n_free(0.0, -1.2) and _n_free(1.4, -1.2) and _n_free(-1.4, -1.2):
            uv_prism(sc, wu - 1.15, wu + 1.15, sv_v0 - 0.22, sv_v0 + 0.05, 0.0, 2.95, "KB_DarkSteelDE", mat_top=None, uv_m=1.6, clip=False)
            v_plane_quad(sc, sv_v0 - 0.23, wu - 0.98, wu + 0.98, 0.12, 2.82, False, "THA7WindowAtlasDE")
            v_plane_quad(sc, sv_v0 - 0.23, wu - 0.98, wu + 0.98, 2.15, 2.82, False, "KB_WarmLightDE")
            # small iron canopy over door
            uv_prism(sc, wu - 1.45, wu + 1.45, sv_v0 - 1.1, sv_v0, 3.12, 3.26, "KB_DarkSteelDE", mat_top="KB_DarkSteelDE", uv_m=1.5, clip=False)
        # iron wall lantern between bays (only where safely off asphalt & in sector)
        if _n_free(4.0, 0.6):
            wy = Y_DATUM + 3.55
            wxw, wzw = uv2xz(wu + 4.0, sv_v0 - 0.22)
            emit_box_w(sc, wxw - 0.11, wxw + 0.11, wy, wy + 0.34, wzw - 0.11, wzw + 0.11, "KB_WarmLightDE", uv_m=1.0)
        wu += 6.2
        i_n += 1
    # dormers + roof lights on north slope (visible inside sector)
    du = su_u0 + 7.5
    while du <= min(su_u1 - 5.0, u_lim_v0 - 4.0):
        vc = 0.5 * (sv_v0 + ridge_v) + 0.6
        t = (vc - sv_v0) / (ridge_v - sv_v0)
        zb = z_eave + t * (z_ridge - z_eave)
        dz0 = zb + 0.1
        # dormer body
        uv_prism(sc, du - 1.25, du + 1.25, vc - 0.9, vc + 1.4, dz0, dz0 + 1.85, "KB_CreamStuccoDE", mat_top=None, uv_m=2.5, clip=False)
        # dormer gable roof (two sloped quads)
        p_l0 = uv_pt(du - 1.42, vc + 1.5, dz0 + 1.75); p_r0 = uv_pt(du + 1.42, vc + 1.5, dz0 + 1.75)
        p_l1 = uv_pt(du - 1.42, vc - 1.0, dz0 + 1.75); p_r1 = uv_pt(du + 1.42, vc - 1.0, dz0 + 1.75)
        p_top = uv_pt(du, vc + 0.25, dz0 + 2.55)
        emit_tri_w(sc, [p_l0, p_r0, p_top], "roof_clay_de", out_w=(0.2, 1.0, 0.6))
        emit_tri_w(sc, [p_r1, p_l1, p_top], "roof_clay_de", out_w=(-0.2, 1.0, -0.6))
        # dormer window
        _win_v(sc, vc - 0.92, du - 0.72, du + 0.72, dz0 + 0.55, dz0 + 1.6, False, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE", recess=0.12, mullions=1)
        du += 9.0
    # skylights / roof windows on south slope where visible
    du = su_u0 + 9.0
    while du <= min(su_u1 - 5.0, u_lim_v1 - 4.0):
        vc = 0.5 * (sv_v1 + ridge_v)
        t = (vc - sv_v1) / (ridge_v - sv_v1)
        zb = z_eave + t * (z_ridge - z_eave)
        p0 = uv_pt(du - 1.0, vc - 0.7, zb + 0.12); p1 = uv_pt(du + 1.0, vc - 0.7, zb + 0.12)
        p2 = uv_pt(du + 1.0, vc + 0.7, zb + 0.12 + 0.55); p3 = uv_pt(du - 1.0, vc + 0.7, zb + 0.12 + 0.55)
        emit_quad_w(sc, [p0, p1, p2, p3], "KB_SkyGlassDE", out_w=(0, 1, 0), uv_m=2.0)
        du += 8.0
    # chimneys along ridge
    for cu in (-165.0, -145.0, -125.0, -105.0, -88.0, -70.0):
        xc, zc = uv2xz(cu, ridge_v)
        emit_box_w(sc, xc - 0.55, xc + 0.55, Y_DATUM + z_ridge - 0.6, Y_DATUM + z_ridge + 1.15, zc - 0.45, zc + 0.45, "brick_red_de", uv_m=1.6, skip_bottom=True)
        emit_box_w(sc, xc - 0.68, xc + 0.68, Y_DATUM + z_ridge + 1.15, Y_DATUM + z_ridge + 1.32, zc - 0.58, zc + 0.58, "KB_StoneDarkDE", uv_m=1.4)
    # BALI KINO marquee signs on the north wall (in-sector, off asphalt) + corner pavilion banner
    for ku in (-165.0, -150.0, -126.0):
        _bx, _bz = uv2xz(ku, sv_v0 - 0.3)
        if (not fsb.has_asphalt_pad(_bx, _bz, pad=0.35)) and _bz <= SZ1 - 1.0:
            v_plane_quad(sc, sv_v0 - 0.30, ku - 3.0, ku + 3.0, 3.38, 4.68, False, "kb_sign_bali")
            uv_prism(sc, ku - 3.22, ku + 3.22, sv_v0 - 0.28, sv_v0, 3.20, 4.86, "KB_DarkSteelDE", mat_top="KB_DarkSteelDE", uv_m=2.0, clip=False)
            # small overhang brackets
            for bu2 in (ku - 2.4, ku + 2.4):
                emit_cyl_w(sc, uv_pt(bu2, sv_v0, 4.86), uv_pt(bu2, sv_v0, 5.45), 0.04, 0.04, "KB_DarkSteelDE", segs=5)
    # big vertical / horizontal BALI KINO rooftop gable sign at west end of Suedfluegel
    emit_box_w(sc, uv2xz(-154.0, ridge_v)[0] - 0.25, uv2xz(-154.0, ridge_v)[0] + 0.25, Y_DATUM + z_ridge + 0.15, Y_DATUM + z_ridge + 2.55, uv2xz(-154.0, ridge_v)[1] - 3.4, uv2xz(-154.0, ridge_v)[1] + 3.4, "KB_DarkSteelDE", uv_m=2.0)
    v_plane_quad(sc, ridge_v + 0.4, -155.2, -151.8, z_ridge + 0.25, z_ridge + 2.35, False, "kb_sign_bali")
    # Suedfluegel mask
    su_xs = [p[0] for p in su_poly_xz]; su_zs = [p[1] for p in su_poly_xz]
    add_kb_mask(sc, min(su_xs) - 0.2, max(su_xs) + 0.2, min(su_zs) - 0.2, max(su_zs) + 0.2)

    # =====================================================================
    # D. WEST RETAIL ANNEX (u -198..-172.9, v -60.4..-42.6)
    # =====================================================================
    r_u0, r_u1 = -198.0, -172.9
    r_v0, r_v1 = -60.4, -42.6
    r_poly = [uv2xz(u, v) for u, v in [(r_u0, r_v0), (r_u1, r_v0), (r_u1, r_v1), (r_u0, r_v1)]]
    r_ground = min(fsb.hgt_at(x, z) for x, z in r_poly)
    uv_prism(sc, r_u0, r_u1, r_v0, r_v1, r_ground - Y_DATUM - 1.5, 8.2, "KB_WaffleGreyDE", mat_top=None, uv_m=3.5, clip=True)
    uv_prism(sc, r_u0, r_u1, r_v0, r_v1, 8.2, 8.60, "roof_metal_de", mat_top="roof_metal_de", uv_m=4.0, clip=True)
    # parapet rim
    uv_prism(sc, r_u0, r_u1, r_v0 - 0.12, r_v0 + 0.12, 8.2, 9.15, "KB_WaffleGreyDE", mat_top=None, uv_m=2.5, clip=True)
    uv_prism(sc, r_u0, r_u1, r_v1 - 0.12, r_v1 + 0.12, 8.2, 9.15, "KB_WaffleGreyDE", mat_top=None, uv_m=2.5, clip=True)
    uv_prism(sc, r_u1 - 0.12, r_u1 + 0.12, r_v0, r_v1, 8.2, 9.15, "KB_WaffleGreyDE", mat_top=None, uv_m=2.5, clip=True)
    # rooftop HVAC units
    for (hu2, hv2) in ((-186.0, -52.0), (-180.0, -57.0)):
        uv_prism(sc, hu2 - 1.6, hu2 + 1.6, hv2 - 1.4, hv2 + 1.4, 8.6, 10.2, "KB_HVACGreyDE", mat_top="KB_HVACGreyDE", uv_m=2.2, clip=True)
    # Annex east face windows with deep reveals
    for wv in (-58.0, -53.5, -49.0, -45.0):
        _win_uv(sc, r_u1 + 0.02, wv - 1.25, wv + 1.25, 1.9, 4.15, True, mat="THA7WindowAtlasDE", frame_mat="KB_DarkSteelDE", recess=0.2, mullions=1)
        _win_uv(sc, r_u1 + 0.02, wv - 1.25, wv + 1.25, 5.25, 7.35, True,
                mat=("kb_blind_silver" if wv in (-53.5, -45.0) else "THA7WindowAtlasDE"), frame_mat="KB_DarkSteelDE", recess=0.2, mullions=1)
    # Ground-floor shopfront glazing + sign on east face
    for wv in (-56.5, -51.0, -46.0):
        uv_prism(sc, r_u1 + 0.0, r_u1 + 0.10, wv - 2.0, wv + 2.0, 0.2, 3.0, "KB_DarkSteelDE", mat_top=None, uv_m=1.8, clip=False)
        u_plane_quad(sc, r_u1 + 0.11, wv - 1.85, wv + 1.85, 0.35, 2.80, True, "THA7WindowAtlasDE", uv_rect=(0.0, 0.0, 2.0, 1.0))
    u_plane_quad(sc, r_u1 + 0.06, -54.0, -48.0, 3.35, 4.05, True, "kb_sign_kultur")
    # north wall (v=r_v0 facing -V) shopfronts & windows
    for wu2 in (-193.0, -187.0, -180.5, -175.5):
        _win_v(sc, r_v0, wu2 - 1.2, wu2 + 1.2, 4.6, 6.9, False, mat="THA7WindowAtlasDE", frame_mat="KB_DarkSteelDE", recess=0.18, mullions=1)
        v_plane_quad(sc, r_v0 - 0.07, wu2 - 1.5, wu2 + 1.5, 1.1, 3.35, False, "THA7WindowAtlasDE", uv_rect=(0.0, 0.0, 2.0, 1.0))
    r_xs = [p[0] for p in r_poly]; r_zs = [p[1] for p in r_poly]
    add_kb_mask(sc, min(r_xs) - 0.2, max(r_xs) + 0.2, min(r_zs) - 0.2, max(r_zs) + 0.2)

    # =====================================================================
    # E. small white connecting block between Hall and Suedfluegel (u -36..-20.7, v -42.6..-23.0)
    # =====================================================================
    uv_prism(sc, -36.0, -20.7, -42.6, -23.0, -4.5, 9.6, "KB_TravertineDE", mat_top=None, uv_m=3.2, clip=False)
    uv_prism(sc, -36.2, -20.5, -42.8, -22.8, 9.6, 10.05, "concrete_conc", mat_top="concrete_conc", uv_m=4.0, clip=False)
    # windows on the exposed south-ish long face v=-23 (facing +V toward plaza)
    for cu2 in (-33.0, -28.2, -23.5):
        _win_v(sc, -23.0, cu2 - 1.3, cu2 + 1.3, 1.6, 3.9, True, mat="THA7WindowAtlasDE", frame_mat="KB_SignWhiteDE", recess=0.22, mullions=1)
        _win_v(sc, -23.0, cu2 - 1.3, cu2 + 1.3, 5.4, 7.8, True, mat=("kb_blind_silver" if cu2 < -30 else "THA7WindowAtlasDE"), frame_mat="KB_SignWhiteDE", recess=0.22, mullions=1)
    uv_prism(sc, -29.0, -26.5, -33.0, -30.0, 10.05, 11.15, "KB_HVACGreyDE", mat_top="KB_HVACGreyDE", uv_m=2.2, clip=False)
    c_xs = [uv2xz(u, v)[0] for u in (-36.0, -20.7) for v in (-42.6, -23.0)]
    c_zs = [uv2xz(u, v)[1] for u in (-36.0, -20.7) for v in (-42.6, -23.0)]
    add_kb_mask(sc, min(c_xs) - 0.2, max(c_xs) + 0.2, min(c_zs) - 0.2, max(c_zs) + 0.2)

    # =====================================================================
    # F. WEST STATION WING (LoD2 xdKQ, world hull south of tracks, h 7.2)
    # =====================================================================
    lod = _load_lod2()
    kq = None
    for b in lod:
        if b["id"].endswith("xdKQ"):
            kq = b; break
    if kq is not None:
        hull = [(float(p[0]), float(p[1])) for p in kq["convex_hull_world"]]
        poly = clip_poly_rect_xz(hull, SX0, SX1, SZ0, SZ1)
        if len(poly) >= 3:
            gm = min(fsb.hgt_at(x, z) for x, z in poly)
            emit_prism_w(sc, poly, gm - 1.6, gm + 7.2, "KB_TravertineWarmDE", mat_top="roof_metal_de", uv_m=3.0)
            # roof cap with low hip-ish parapet
            emit_prism_w(sc, poly, gm + 7.2, gm + 7.55, "KB_TravertineWarmDE", mat_top="roof_metal_de", uv_m=3.0)
            # detail windows on the two longest edges
            ne = len(poly)
            edges = []
            for i in range(ne):
                p0 = poly[i]; p1 = poly[(i + 1) % ne]
                L, ux, uz, nx, nz = _face_axes(p0, p1)
                edges.append((L, p0, p1, ux, uz, nx, nz))
            edges.sort(key=lambda e: -e[0])
            for (L, p0, p1, ux, uz, nx, nz) in edges[:2]:
                if L < 6.0:
                    continue
                nb = max(2, int(L / 3.2))
                bw = L / nb
                for b in range(nb):
                    uc = (b + 0.5) * bw
                    for fy0, fy1 in ((gm + 1.6, gm + 3.6), (gm + 4.6, gm + 6.5)):
                        a = _fpt(p0, ux, uz, nx, nz, uc - 0.75, fy0, 0.05); bb = _fpt(p0, ux, uz, nx, nz, uc + 0.75, fy0, 0.05)
                        c = _fpt(p0, ux, uz, nx, nz, uc + 0.75, fy1, 0.05); dd = _fpt(p0, ux, uz, nx, nz, uc - 0.75, fy1, 0.05)
                        emit_quad_w(sc, [a, bb, c, dd], "THA7WindowAtlasDE", out_w=(nx, 0, nz), uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
                        emit_thin_bar_w(sc, p0, ux, uz, nx, nz, uc - 0.82, uc + 0.82, fy0 - 0.09, fy0 + 0.01, 0.0, 0.16, "KB_SignWhiteDE")
                        emit_thin_bar_w(sc, p0, ux, uz, nx, nz, uc - 0.80, uc - 0.73, fy0, fy1, 0.0, 0.09, "KB_SignWhiteDE")
                        emit_thin_bar_w(sc, p0, ux, uz, nx, nz, uc + 0.73, uc + 0.80, fy0, fy1, 0.0, 0.09, "KB_SignWhiteDE")
            xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
            add_kb_mask(sc, min(xs) - 0.2, max(xs) + 0.2, min(zs) - 0.2, max(zs) + 0.2)

    out_glb = os.path.join(GLB_DIR, name + ".glb")
    manifest = os.path.join(BUILD_DIR, f"manifest_{name}.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=manifest, raise_on_fail=False)
    _augment_manifest(manifest, sc, rep)
    if ok:
        patch_glb_emissive(out_glb, {
            "KB_WarmLightDE": (2.6, 1.95, 0.92),
            "KB_WarmCeilingDE": (1.9, 1.55, 0.82),
            "KB_WarmCeilingGlowDE": (1.9, 1.55, 0.82),
            "KB_ShopGlassBrightDE": (0.55, 0.66, 0.78),
        })
    print(f"[HERO] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}")
    return ok, rep




def build_plaza():
    name = "ks003_bahnhofsplatz_tram"
    anchor = (6210.0, -7315.0)
    radius = 130.0
    sc = make_scene(name, anchor, radius)
    fsb = sc.fsb

    # ---- A. Mint resin plaza grid cells with granite banding, skipping asphalt & buildings ----
    def excluded(x, z):
        if z > SZ1 - 1.0 or z < SZ0 + 2.0 or x > 6234.5 or x < 6150.0:
            return True
        dx = x - OX; dz = z - OZ
        uu = dx * UX + dz * UZ
        vv = dx * VX + dz * VZ
        if uu < 3.3:
            return True
        if vv > 21.0 and uu < 16.5:
            return True
        if vv < -22.6 and uu < -19.4:
            return True
        return False

    cell = 2.6
    u = 3.9
    cells = 0
    border_cells = 0
    while u < 58.0:
        vv = -38.0
        while vv < 30.0:
            uc, vc = u + cell * 0.5, vv + cell * 0.5
            wx, wz = uv2xz(uc, vc)
            if not excluded(wx, wz):
                corners = [(u, vv), (u + cell, vv), (u + cell, vv + cell), (u, vv + cell)]
                wcs = [uv2xz(a, b) for a, b in corners]
                okc = True
                for (cx, cz) in wcs:
                    if cz > SZ1 - 0.5 or cx > SX1 - 0.5:
                        okc = False; break
                    if fsb.has_asphalt_pad(cx, cz, pad=0.42):
                        okc = False; break
                if okc and not fsb.has_asphalt_pad(wx, wz, pad=0.55):
                    iu = int(round((uc - 3.9) / cell))
                    iv = int(round((vc + 38.0) / cell))
                    # light granite banding every 5 cells in both axes + darker mint checker
                    if (iu % 5 == 0) or (iv % 5 == 0):
                        mat = "granite_de"
                        border_cells += 1
                    elif (iu + iv) % 2 == 0:
                        mat = "kb_mint_resin"
                    else:
                        mat = "kb_mint_resin2"
                    pts = []
                    for (cx, cz) in wcs:
                        gy = fsb.surface_y(cx, cz, mode="max_ground")
                        pts.append((cx, gy + 0.028, cz))
                    emit_quad_w(sc, pts, mat, out_w=(0, 1, 0), uv_m=2.8 if mat != "granite_de" else 2.2)
                    cells += 1
            vv += cell
        u += cell
    print(f"  [plaza] paving cells={cells} granite_band_cells={border_cells}")

    # ---- B. Himmelsstuermer (Man Walking to the Sky) at (6188.0, -7303.1) ----
    hx, hz = 6188.0, -7303.1
    hy = fsb.hgt_at(hx, hz)
    SU = np.array([UX, 0.0, UZ]); SV = np.array([VX, 0.0, VZ]); UP = np.array([0.0, 1.0, 0.0])
    # two-tier basalt/granite circular plinth with steel collar
    emit_cyl_w(sc, (hx, hy - 0.5, hz), (hx, hy + 0.10, hz), 1.62, 1.60, "granite_de", segs=28)
    emit_cyl_w(sc, (hx, hy + 0.10, hz), (hx, hy + 0.18, hz), 1.22, 1.20, "KB_StainlessDE", segs=28)
    emit_disc_w(sc, (hx, hy + 0.19, hz), (1, 0, 0), (0, 0, 1), 1.05, "KB_DarkSteelDE", segs=24)
    # stainless anchor flange ring + 8 bolted gusset ribs at the pole base (Cycle 6: tapered gussets + hex bolts)
    for gb in range(8):
        ga = 2.0 * math.pi * gb / 8.0 + 0.2
        gdx, gdz = math.cos(ga), math.sin(ga)
        gx0 = hx + gdx * 0.30; gz0 = hz + gdz * 0.30
        gx1 = hx + gdx * 0.90; gz1 = hz + gdz * 0.90
        emit_box_w(sc, min(gx0, gx1) - 0.075, max(gx0, gx1) + 0.075, hy + 0.18, hy + 0.34, min(gz0, gz1) - 0.075, max(gz0, gz1) + 0.075,
                   "KB_StainlessDE", uv_m=1.0, skip_bottom=True)
        # upper tapered rib wedge + bolt head + washer on the flange plate
        emit_box_w(sc, min(gx0, gx1) - 0.05, max(gx0, gx1) + 0.05, hy + 0.34, hy + 0.78 + 0.1 * (gb % 2), min(gz0, gz1) - 0.05, max(gz0, gz1) + 0.05,
                   "KB_SilverSteelDE", uv_m=1.0, skip_bottom=True)
        bxp = hx + gdx * 1.06; bzp = hz + gdz * 1.06
        emit_cyl_w(sc, (bxp, hy + 0.06, bzp), (bxp, hy + 0.20, bzp), 0.085, 0.075, "KB_SilverSteelDE", segs=6)
        emit_cyl_w(sc, (bxp, hy + 0.20, bzp), (bxp, hy + 0.27, bzp), 0.055, 0.050, "KB_StainlessDE", segs=6)
    # tilted 25m stainless pole (63 deg above horizontal, leaning SSW-SE orientation)
    hdir = (-SV * 0.96 + SU * 0.28)
    hdir /= np.linalg.norm(hdir)
    tilt = math.radians(63.0)
    pdir = hdir * math.cos(tilt) + UP * math.sin(tilt)
    pdir /= np.linalg.norm(pdir)
    base = np.array([hx, hy + 0.12, hz])
    pole_len = 25.0
    top = base + pdir * pole_len
    # lower thicker section + upper tapered section with welded seam rings
    mid = base + pdir * 3.2
    emit_cyl_w(sc, tuple(base - pdir * 0.6), tuple(mid), 0.34, 0.30, "KB_StainlessDE", segs=16, cap0=False, cap1=False)
    emit_cyl_w(sc, tuple(mid), tuple(top), 0.30, 0.15, "KB_StainlessDE", segs=16, cap0=False, cap1=True)
    for k in range(1, 16):
        cp = base + pdir * (k * 1.62)
        r_seam = 0.30 - (0.15 * (k * 1.62) / pole_len) + 0.028
        emit_cyl_w(sc, tuple(cp - pdir * 0.05), tuple(cp + pdir * 0.05), r_seam, r_seam, "KB_SilverSteelDE", segs=14, cap0=False, cap1=False)
    # small cap finial
    emit_cyl_w(sc, tuple(top - pdir * 0.35), tuple(top + pdir * 0.22), 0.11, 0.04, "KB_StainlessDE", segs=10, cap0=False)
    # ground uplights (3) around base
    for ang_deg in (150.0, 210.0, 270.0):
        arad = math.radians(ang_deg)
        off = SU * math.cos(arad) * 2.1 + SV * math.sin(arad) * 2.1
        ul = base + off
        emit_cyl_w(sc, (ul[0], hy - 0.4, ul[2]), (ul[0], hy + 0.11, ul[2]), 0.20, 0.18, "KB_SilverSteelDE", segs=10)
        emit_cyl_w(sc, (ul[0], hy + 0.11, ul[2]), (ul[0], hy + 0.145, ul[2]), 0.13, 0.13, "KB_WarmLightDE", segs=8)
    # painted striding figure at 16.2 m along pipe (Cycle 5: dynamic mid-stride pose, bent elbows/knees,
    # visible hand grip on the pipe, sculpted trousers cuffs/hem + shirt fold + collar, sneakers with laces/heel)
    s_lat = np.cross(pdir, UP); s_lat /= np.linalg.norm(s_lat)
    n_up = np.cross(s_lat, pdir); n_up /= np.linalg.norm(n_up)
    if n_up[1] < 0: n_up = -n_up
    fscl = 1.40
    mb = base + pdir * 16.2 + n_up * (0.34 * fscl)
    # leading leg planted forward, trailing leg kicked back (classic mid-stride stride)
    f_front = mb + (pdir * 0.86 + s_lat * 0.10) * fscl
    f_back = mb + (pdir * -0.78 - s_lat * 0.12) * fscl
    knee_f = f_front + (n_up * 0.47 + pdir * 0.34) * fscl
    knee_b = f_back + (n_up * 0.55 + pdir * 0.05) * fscl
    pelvis = mb + (n_up * 1.06 + pdir * 0.08) * fscl
    chest = pelvis + (n_up * 0.68 + pdir * 0.16) * fscl
    neck = chest + n_up * (0.20 * fscl)
    head_c = neck + n_up * (0.225 * fscl)
    # bent leading arm reaching forward to grip the pipe with white-knuckled hand; trailing arm swung back
    sh_l = chest + s_lat * (0.30 * fscl) + n_up * (0.03 * fscl)
    sh_r = chest - s_lat * (0.30 * fscl) + n_up * (0.03 * fscl)
    grip_pt = mb + (pdir * 0.42 + s_lat * 0.26 + n_up * 0.30) * fscl
    el_l = sh_l + (n_up * -0.20 + pdir * 0.34 + s_lat * 0.10) * fscl
    hd_l = grip_pt + (pdir * -0.04 + n_up * 0.06) * fscl
    el_r = sh_r + (n_up * -0.30 - pdir * 0.24 - s_lat * 0.12) * fscl
    hd_r = el_r + (n_up * -0.26 - pdir * 0.32) * fscl
    # sculpted sneakers with distinct soles + toe boxes + laces + heel counters
    for f_pt, f_dir in ((f_front, pdir * 0.34), (f_back, pdir * 0.20)):
        emit_cyl_w(sc, tuple(f_pt - f_dir * 0.15 * fscl + n_up * 0.02 * fscl), tuple(f_pt + f_dir * 0.26 * fscl + n_up * 0.04 * fscl),
                   0.095 * fscl, 0.082 * fscl, "KB_DarkSteelDE", segs=10)
        emit_cyl_w(sc, tuple(f_pt - f_dir * 0.17 * fscl - n_up * 0.04 * fscl), tuple(f_pt + f_dir * 0.28 * fscl - n_up * 0.01 * fscl),
                   0.105 * fscl, 0.092 * fscl, "KB_SignWhiteDE", segs=10)
        for li in range(3):
            lp = f_pt + f_dir * (0.02 + li * 0.07) * fscl + n_up * 0.085 * fscl
            emit_box_w(sc, lp[0] - 0.045, lp[0] + 0.045, lp[1] - 0.012, lp[1] + 0.012, lp[2] - 0.02, lp[2] + 0.02, "KB_DarkSteelDE", uv_m=1.0, skip_bottom=True)
    # yellow trousers (smooth tapered thigh/calf with wide stride, ankle cuff hems, hip block + belt buckle)
    for (pa, pb, r0, r1) in (
        (f_front, knee_f, 0.090 * fscl, 0.126 * fscl),
        (knee_f, pelvis + s_lat * 0.12 * fscl, 0.126 * fscl, 0.158 * fscl),
        (f_back, knee_b, 0.090 * fscl, 0.126 * fscl),
        (knee_b, pelvis - s_lat * 0.12 * fscl, 0.126 * fscl, 0.158 * fscl),
        (pelvis - n_up * 0.12 * fscl, pelvis + n_up * 0.17 * fscl, 0.242 * fscl, 0.232 * fscl),
    ):
        emit_cyl_w(sc, tuple(pa), tuple(pb), r0, r1, "KB_FigurePantsDE", segs=12)
    # trouser ankle cuffs (slightly flared hem just above each sneaker)
    for f_pt, kn_pt in ((f_front, knee_f), (f_back, knee_b)):
        cd = kn_pt - f_pt; cd /= (np.linalg.norm(cd) + 1e-9)
        emit_cyl_w(sc, tuple(f_pt + n_up * 0.16 * fscl), tuple(f_pt + cd * 0.05 * fscl), 0.118 * fscl, 0.106 * fscl, "KB_FigurePantsDE", segs=12, cap0=False)
    # Cycle 6: spherical joint blends (multi-axis collars) at knees, hips, elbows & shoulders for smooth limb junctions
    def joint_blend(center, r, mat, segs=10):
        c = tuple(center)
        for ax in ((n_up[0], n_up[1], n_up[2]), (pdir[0], pdir[1], pdir[2]), (s_lat[0], s_lat[1], s_lat[2])):
            d = np.array(ax, dtype=float) * (r * 0.85)
            emit_cyl_w(sc, (c[0] - d[0], c[1] - d[1], c[2] - d[2]), (c[0] + d[0], c[1] + d[1], c[2] + d[2]), r, r, mat, segs=segs)
    for jc, jr, jm in ((knee_f, 0.132 * fscl, "KB_FigurePantsDE"), (knee_b, 0.132 * fscl, "KB_FigurePantsDE"),
                       (pelvis + s_lat * 0.12 * fscl, 0.165 * fscl, "KB_FigurePantsDE"),
                       (pelvis - s_lat * 0.12 * fscl, 0.165 * fscl, "KB_FigurePantsDE"),
                       (el_l, 0.092 * fscl, "KB_FigureSkinDE"), (el_r, 0.092 * fscl, "KB_FigureSkinDE"),
                       (sh_l, 0.132 * fscl, "KB_FigureShirtDE"), (sh_r, 0.132 * fscl, "KB_FigureShirtDE")):
        joint_blend(jc, jr, jm)
    # dark belt + bright buckle
    emit_cyl_w(sc, tuple(pelvis + n_up * 0.17 * fscl), tuple(pelvis + n_up * 0.24 * fscl), 0.236 * fscl, 0.230 * fscl, "KB_DarkSteelDE", segs=12, cap0=False, cap1=False)
    bp = pelvis + n_up * 0.205 * fscl + pdir * 0.235 * fscl
    emit_box_w(sc, bp[0] - 0.055, bp[0] + 0.055, bp[1] - 0.045, bp[1] + 0.045, bp[2] - 0.035, bp[2] + 0.035, "KB_SignWhiteDE", uv_m=1.0, skip_bottom=True)
    # violet T-shirt torso (waist, ribcage, broad shoulders, collar ring + hem overhang)
    emit_cyl_w(sc, tuple(pelvis + n_up * 0.20 * fscl), tuple(pelvis + n_up * 0.52 * fscl), 0.238 * fscl, 0.268 * fscl, "KB_FigureShirtDE", segs=14)
    emit_cyl_w(sc, tuple(pelvis + n_up * 0.52 * fscl), tuple(chest + n_up * 0.07 * fscl), 0.268 * fscl, 0.305 * fscl, "KB_FigureShirtDE", segs=14)
    emit_cyl_w(sc, tuple(chest + n_up * 0.07 * fscl), tuple(chest + n_up * 0.21 * fscl), 0.305 * fscl, 0.236 * fscl, "KB_FigureShirtDE", segs=14, cap0=False)
    # shirt hem flare + sleeve cuffs
    emit_cyl_w(sc, tuple(pelvis + n_up * 0.15 * fscl), tuple(pelvis + n_up * 0.25 * fscl), 0.262 * fscl, 0.250 * fscl, "KB_FigureShirtDE", segs=14, cap0=False, cap1=False)
    # sleeves (short sleeves on upper arm) + bare swinging arms with sculpted hands
    for idx_arm, (a, b, r0, r1) in enumerate(((sh_l, el_l, 0.108 * fscl, 0.090 * fscl), (el_l, hd_l, 0.078 * fscl, 0.062 * fscl),
                         (sh_r, el_r, 0.108 * fscl, 0.090 * fscl), (el_r, hd_r, 0.078 * fscl, 0.062 * fscl))):
        emit_cyl_w(sc, tuple(a), tuple(a + (b - a) * 0.42), r0, r1, "KB_FigureShirtDE", segs=10, cap1=False)
        emit_cyl_w(sc, tuple(a + (b - a) * 0.40), tuple(b), r1 * 0.94, (r1 * 0.82 if idx_arm in (0, 2) else r1), "KB_FigureSkinDE", segs=9)
    # sleeve cuffs rings
    for sh_pt, el_pt in ((sh_l, el_l), (sh_r, el_r)):
        cpt = sh_pt + (el_pt - sh_pt) * 0.44
        cd = el_pt - sh_pt; cd /= (np.linalg.norm(cd) + 1e-9)
        emit_cyl_w(sc, tuple(cpt - cd * 0.02 * fscl), tuple(cpt + cd * 0.03 * fscl), 0.104 * fscl, 0.100 * fscl, "KB_FigureShirtDE", segs=10, cap0=False, cap1=False)
    # sculpted hands: palm block + knuckles (gripping hand closes on the pipe)
    for hpt, hdir in ((hd_l, -pdir * 0.3 + n_up * 0.1), (hd_r, -pdir * 0.2 - n_up * 0.1)):
        hd_u = hdir / (np.linalg.norm(hdir) + 1e-9)
        emit_cyl_w(sc, tuple(hpt - hd_u * 0.03 * fscl), tuple(hpt + hd_u * 0.11 * fscl), 0.072 * fscl, 0.058 * fscl, "KB_FigureSkinDE", segs=9)
        for fi in range(4):
            fp = hpt + hd_u * (0.12 * fscl) + s_lat * ((fi - 1.5) * 0.034 * fscl)
            emit_cyl_w(sc, tuple(fp), tuple(fp + hd_u * 0.075 * fscl), 0.021 * fscl, 0.017 * fscl, "KB_FigureSkinDE", segs=6)
    # neck, sculpted head (jaw + cranium + ear bumps + brow) + brown hair cap
    emit_cyl_w(sc, tuple(neck - n_up * 0.04 * fscl), tuple(neck + n_up * 0.14 * fscl), 0.100 * fscl, 0.094 * fscl, "KB_FigureSkinDE", segs=12)
    emit_cyl_w(sc, tuple(neck + n_up * 0.08 * fscl), tuple(head_c - n_up * 0.05 * fscl), 0.104 * fscl, 0.148 * fscl, "KB_FigureSkinDE", segs=14)
    emit_cyl_w(sc, tuple(head_c - n_up * 0.05 * fscl), tuple(head_c + n_up * 0.14 * fscl), 0.148 * fscl, 0.128 * fscl, "KB_FigureSkinDE", segs=14)
    emit_cyl_w(sc, tuple(head_c + n_up * 0.07 * fscl), tuple(head_c + n_up * 0.20 * fscl), 0.156 * fscl, 0.104 * fscl, "KB_WoodBenchDE", segs=12)
    # ears + nose ridge + chin
    for se in (-1.0, 1.0):
        ep = head_c + s_lat * (0.148 * fscl * se) + pdir * 0.02 * fscl
        emit_cyl_w(sc, tuple(ep - n_up * 0.04 * fscl), tuple(ep + n_up * 0.035 * fscl), 0.034 * fscl, 0.030 * fscl, "KB_FigureSkinDE", segs=6)
    emit_cyl_w(sc, tuple(head_c - n_up * 0.01 * fscl + pdir * 0.140 * fscl), tuple(head_c - n_up * 0.05 * fscl + pdir * 0.190 * fscl), 0.038 * fscl, 0.025 * fscl, "KB_FigureSkinDE", segs=7)

    # ---- C. Plaza furniture ----
    def safe(x, z, pad=0.8, hero_pad=0.0):
        return (not fsb.has_asphalt_pad(x, z, pad=pad)) and (not excluded(x, z))

    def furn_call(fn, *args, **kw):
        try:
            fn(sc, *args, **kw)
            return True
        except Exception as exc:
            print("  [plaza] furn skipped:", getattr(fn, "__name__", fn), exc)
            return False

    # Royal-blue glazed planters (existing style kept as accents)
    for (pu, pv) in ((9.5, -25.5), (9.5, -31.5), (9.5, -37.0), (24.0, -24.5), (24.0, 17.0), (34.0, -18.0), (40.0, 10.0)):
        wx, wz = uv2xz(pu, pv)
        if not safe(wx, wz, pad=0.9):
            continue
        gy = fsb.hgt_at(wx, wz)
        emit_cyl_w(sc, (wx, gy - 0.40, wz), (wx, gy + 0.78, wz), 0.42, 0.56, "KB_RoyalBlueDE", segs=12)
        emit_cyl_w(sc, (wx, gy + 0.76, wz), (wx, gy + 0.86, wz), 0.58, 0.58, "KB_RoyalBlueDE", segs=12)
        emit_cyl_w(sc, (wx, gy + 0.86, wz), (wx, gy + 0.88, wz), 0.46, 0.46, "basalt_cobble", segs=10)

    # Detailed German park benches
    bench_specs = [(6186.0, -7306.0, 180.0), (6196.0, -7308.0, 180.0), (6212.0, -7300.0, 160.0),
                   (6222.0, -7308.0, 200.0), (6204.0, -7326.0, 120.0), (6192.0, -7318.0, 150.0)]
    nb = 0
    for (bx0, bz0, byaw) in bench_specs:
        if safe(bx0, bz0, pad=1.2):
            gy = float(fsb.hgt_at(bx0, bz0))
            if furn_call(furn_de.add_german_park_bench, (bx0, bz0), yaw=byaw, length=1.8, base_y=gy - 0.35):
                nb += 1
    print(f"  [plaza] benches={nb}")

    # Hex concrete planters with shrubs around plaza edges
    hex_specs = [(6172.0, -7314.0, 0.0, 11), (6174.0, -7308.0, 0.0, 12), (6208.0, -7330.0, 30.0, 13),
                 (6226.0, -7320.0, 60.0, 14), (6232.0, -7300.0, 15.0, 15), (6190.0, -7288.0, 45.0, 16)]
    nh = 0
    for (px0, pz0, pyaw, seed) in hex_specs:
        if safe(px0, pz0, pad=1.4):
            gy = float(fsb.hgt_at(px0, pz0))
            if furn_call(furn_de.add_hex_concrete_planter, (px0, pz0), yaw=pyaw, radius=0.78, height=0.60,
                         with_shrub=True, seed=seed, base_y=gy - 0.30):
                nh += 1
    print(f"  [plaza] hex planters={nh}")

    # Bollards along plaza/road edge
    bol_specs = [(6166.0, -7322.0, "urban_bollard"), (6168.0, -7328.0, "urban_bollard"), (6170.0, -7334.0, "urban_bollard"),
                 (6228.0, -7322.0, "drop_post"), (6224.0, -7316.0, "drop_post"), (6204.0, -7352.0, "drop_post")]
    nbo = 0
    for (px0, pz0, pstyle) in bol_specs:
        if safe(px0, pz0, pad=0.55):
            gy = float(fsb.hgt_at(px0, pz0))
            if furn_call(furn_de.add_stvo_bollard, (px0, pz0), yaw=0.0, style=pstyle, base_y=gy - 0.28):
                nbo += 1
    print(f"  [plaza] bollards={nbo}")

    # NVV stop pylon + Deutsche Post mailbox
    for (px0, pz0, pyaw) in ((6178.0, -7319.0, 25.0), (6224.0, -7314.0, 205.0)):
        if safe(px0, pz0, pad=0.9):
            gy = float(fsb.hgt_at(px0, pz0))
            furn_call(furn_de.add_nvv_stop_pylon, (px0, pz0), yaw=pyaw, base_y=gy - 0.35)
    if safe(6180.0, -7316.5, pad=0.8):
        gy = float(fsb.hgt_at(6180.0, -7316.5))
        furn_call(furn_de.add_deutsche_post_box, (6180.0, -7316.5), yaw=160.0, base_y=gy - 0.35)

    # Detailed modern light masts (dark base / warm glow / silver top) + arms
    masts = ((15.0, -24.0), (15.0, 16.0), (34.0, -18.0), (34.0, 14.0), (50.0, -12.0), (50.0, 16.0),
             (24.0, -2.0), (42.0, -4.0))
    nmast = 0
    for (mu, mv) in masts:
        wx, wz = uv2xz(mu, mv)
        if not safe(wx, wz, pad=0.7):
            continue
        gy = fsb.hgt_at(wx, wz)
        emit_cyl_w(sc, (wx, gy - 0.6, wz), (wx, gy + 2.4, wz), 0.15, 0.15, "KB_DarkSteelDE", segs=10)
        emit_cyl_w(sc, (wx, gy + 2.4, wz), (wx, gy + 5.4, wz), 0.15, 0.14, "KB_WarmLightDE", segs=10)
        emit_cyl_w(sc, (wx, gy + 5.4, wz), (wx, gy + 8.2, wz), 0.14, 0.10, "KB_SilverSteelDE", segs=10, cap0=False)
        # twin short outreach arms with warm LED heads
        for sgn in (-1.0, 1.0):
            tip = (wx + SU[0] * sgn * 0.95, gy + 8.05, wz + SU[2] * sgn * 0.95)
            emit_cyl_w(sc, (wx, gy + 8.15, wz), tip, 0.045, 0.04, "KB_SilverSteelDE", segs=6)
            emit_box_w(sc, tip[0] - 0.18, tip[0] + 0.18, gy + 7.92, gy + 8.05, tip[2] - 0.18, tip[2] + 0.18, "KB_WarmLightDE", uv_m=1.0)
        nmast += 1
    print(f"  [plaza] light masts={nmast}")
    # standard LED street lamps (verified off-asphalt stations)
    nlamp = 0
    for (lx, lz) in [(6200.0, -7295.0), (6221.8, -7292.0), (6192.0, -7306.0), (6213.8, -7307.5), (6210.0, -7330.0)]:
        if not safe(lx, lz, pad=0.9):
            continue
        try:
            before = len(sc.lamp_positions)
            sc.add_lamp_row([(lx, lz)], spacing=1.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)
            if len(sc.lamp_positions) > before:
                nlamp += 1
        except Exception as exc:
            print("  [plaza] lamp skipped:", exc)
    print(f"  [plaza] lamps={nlamp}")

    # Blue street sign Rainer-Dierichs-Platz (two separate faces offset 12 mm so each side reads correctly)
    sx, sz = uv2xz(52.0, -15.5)
    if safe(sx, sz, pad=0.4):
        gy = fsb.hgt_at(sx, sz)
        emit_cyl_w(sc, (sx, gy - 0.4, sz), (sx, gy + 3.25, sz), 0.045, 0.045, "KB_SilverSteelDE", segs=8)
        for sf in (1.0, -1.0):
            ox_s = UX * sf * 0.012; oz_s = UZ * sf * 0.012
            p0 = (sx - 0.70 + ox_s, gy + 2.76, sz + oz_s); p1 = (sx + 0.70 + ox_s, gy + 2.76, sz + oz_s)
            p2 = (sx + 0.70 + ox_s, gy + 3.04, sz + oz_s); p3 = (sx - 0.70 + ox_s, gy + 3.04, sz + oz_s)
            emit_tex_quad_w(sc, [p0, p1, p2, p3], "kb_sign_street", (UX * sf, 0, UZ * sf))

    # Glass tram/bus shelter near south edge (with NVV vitrine style)
    sh_x, sh_z = 6226.0, -7288.8
    if safe(sh_x, sh_z, pad=2.0):
        try:
            sc.add_bus_shelter((sh_x, sh_z), yaw=25.0, bays=2, style="de_glass_dark")
        except Exception as exc:
            print("  [plaza] shelter skipped:", exc)

    # StVO signs near plaza corners
    for (sux, suz, yaw, code) in ((6204.0, -7289.0, 200.0, "Z205"), (6172.0, -7321.0, 30.0, "Z205"),
                                  (6228.0, -7326.0, 260.0, "Z215"), (6188.0, -7354.0, 80.0, "Z286")):
        if safe(sux, suz, pad=0.6):
            try:
                sc.add_stvo_sign((sux, suz), yaw, code=code)
            except Exception as exc:
                print("  [plaza] sign skipped:", exc)

    # Native trees along plaza edge (off asphalt, separated > 8 m)
    tree_pts = [(6212.0, -7312.0, "linden", 0.92), (6220.0, -7294.0, "linden", 0.86),
                (6176.0, -7295.0, "linden", 0.82), (6230.0, -7304.0, "linden", 0.90),
                (6202.0, -7344.0, "linden", 0.82)]
    for tx, tz, sp, scl in tree_pts:
        if safe(tx, tz, pad=1.2):
            try:
                sc.add_tree((tx, tz), species=sp, scale=scl)
            except Exception as exc:
                print("  [plaza] tree skipped:", exc)

    # Organic alpha-MASK hedges in front of hall & along plaza edges (safe check: 3-point width)
    def hedge_safe(pts, pad=1.0, halfw=0.55):
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.2:
                continue
            nx, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
            n = max(1, int(L / 0.6))
            for k in range(n + 1):
                t = k / float(n)
                x = a[0] + (b[0] - a[0]) * t; z = a[1] + (b[1] - a[1]) * t
                for o in (-halfw, 0.0, halfw):
                    px, pz = x + nx * o, z + nz * o
                    if fsb.has_asphalt_pad(px, pz, pad=pad) or excluded(px, pz):
                        return False
        return True

    hedge_segs = [
        [(6182.0, -7312.0), (6185.0, -7317.0), (6188.0, -7322.0)],
        [(6212.0, -7316.0), (6216.0, -7319.0), (6220.0, -7322.0)],
        [(6194.0, -7289.5), (6202.0, -7290.5), (6210.0, -7292.0)],
        [(6220.0, -7299.0), (6224.0, -7303.0), (6227.0, -7308.0)],
    ]
    nhedge = 0
    for hi, seg in enumerate(hedge_segs):
        # ensure points in sector bounds
        seg = [(max(SX0 + 1, min(SX1 - 1, x)), max(SZ0 + 1, min(SZ1 - 1, z))) for x, z in seg]
        if hedge_safe(seg, pad=1.0):
            try:
                sc.add_hedge(seg, height=0.95, width=0.72, style="privet_trimmed", seed=700 + hi)
                nhedge += 1
            except Exception as exc:
                print("  [plaza] hedge skipped:", exc)
    print(f"  [plaza] hedges={nhedge}")

    # Colorful terraced cafe terrace near Nordfluegel / Kulturbahnhof colonnade
    cafe_spots = [(6194.8, -7325.0, 20.0), (6197.0, -7327.3, 35.0), (6199.2, -7329.6, 50.0), (6201.2, -7332.0, 65.0), (6196.2, -7333.5, 10.0)]
    ncafe = 0
    for ci, (cx, cz, cyaw) in enumerate(cafe_spots):
        if not safe(cx, cz, pad=1.1):
            continue
        gy = float(fsb.hgt_at(cx, cz))
        # round bistro table + pedestal
        emit_cyl_w(sc, (cx, gy - 0.15, cz), (cx, gy + 0.03, cz), 0.26, 0.24, "KB_DarkSteelDE", segs=10)
        emit_cyl_w(sc, (cx, gy + 0.03, cz), (cx, gy + 0.72, cz), 0.042, 0.036, "KB_DarkSteelDE", segs=8)
        emit_cyl_w(sc, (cx, gy + 0.72, cz), (cx, gy + 0.77, cz), 0.42, 0.40, "KB_CafeWhiteDE", segs=14)
        # two bistro chairs (seats, legs, backrests)
        ang0 = math.radians(cyaw)
        for k_ch in (0.0, 2.6):
            a = ang0 + k_ch
            ox = math.cos(a) * 0.78; oz = math.sin(a) * 0.78
            chx = cx + ox; chz = cz + oz
            # seat box aligned world
            emit_box_w(sc, chx - 0.21, chx + 0.21, gy + 0.40, gy + 0.46, chz - 0.21, chz + 0.21, "KB_WoodBenchDE", uv_m=1.2)
            for lx_s in (-0.17, 0.17):
                for lz_s in (-0.17, 0.17):
                    emit_box_w(sc, chx + lx_s - 0.02, chx + lx_s + 0.02, gy - 0.04, gy + 0.41, chz + lz_s - 0.02, chz + lz_s + 0.02, "KB_DarkSteelDE", uv_m=1.0)
            # backrest facing table (away from table outward)
            bx_off = ox / max(0.001, math.hypot(ox, oz)) * 0.21
            bz_off = oz / max(0.001, math.hypot(ox, oz)) * 0.21
            emit_box_w(sc, chx + bx_off - 0.22, chx + bx_off + 0.22, gy + 0.62, gy + 0.92, chz + bz_off - 0.04, chz + bz_off + 0.04, "KB_WoodBenchDE", uv_m=1.2)
        # fabric parasol on half the tables (alternating cream / red / green accents)
        if ci % 2 == 0:
            p_mat = ("KB_ParasolCreamDE", "KB_AwningRedDE", "KB_AwningGreenDE")[ci // 2 % 3]
            emit_cyl_w(sc, (cx, gy - 0.1, cz), (cx, gy + 2.56, cz), 0.026, 0.022, "KB_DarkSteelDE", segs=6)
            emit_cyl_w(sc, (cx, gy + 2.12, cz), (cx, gy + 2.56, cz), 1.38, 0.055, p_mat, segs=12, cap0=True, cap1=True)
        ncafe += 1
    print(f"  [plaza] cafe tables={ncafe}")

    # Modern bike racks (5 galvanised U-hoops) along south-west plaza edge
    nbike = 0
    for bi, bx in enumerate((6213.5, 6215.4, 6217.3, 6219.2, 6221.1)):
        bz = -7334.5
        if not safe(bx, bz, pad=0.6):
            continue
        gy = float(fsb.hgt_at(bx, bz))
        for bz_off in (-0.32, 0.32):
            emit_cyl_w(sc, (bx, gy - 0.06, bz + bz_off), (bx, gy + 0.86, bz + bz_off), 0.032, 0.032, "KB_SilverSteelDE", segs=8)
        emit_cyl_w(sc, (bx, gy + 0.86, bz - 0.32), (bx, gy + 0.86, bz + 0.32), 0.032, 0.032, "KB_SilverSteelDE", segs=8)
        # cross brake bar
        emit_cyl_w(sc, (bx, gy + 0.58, bz - 0.30), (bx, gy + 0.58, bz + 0.30), 0.022, 0.022, "KB_SilverSteelDE", segs=6)
        nbike += 1
    print(f"  [plaza] bike racks={nbike}")

    # Short-stay parking bay + 4 grounded parked cars + 2 yellow TAXI cabs (wheel_sink=0)
    try:
        sc.add_parking_bay([(6206.8, -7345.0), (6222.8, -7345.0)], bays=4, angle_deg=90,
                           surface="cobble_cool_de", with_cars=False, depth=5.0)
        car_specs = [
            (6208.9, -7342.5, "wagon", (168, 174, 182)),
            (6213.3, -7342.5, "sedan", (42, 58, 96)),
            (6217.7, -7342.5, "sedan", (146, 38, 34)),
            (6222.1, -7342.5, "wagon", (214, 212, 204)),
        ]
        for (cx, cz, cstyle, ccol) in car_specs:
            gy_c = float(fsb.hgt_at(cx, cz))
            sc.add_parked_car((cx, cz), 90.0, style=cstyle, color=ccol, base_y_override=gy_c + 0.020)
        # two taxis parked near the east plaza taxi rank
        for (tx, tz) in ((6229.0, -7334.5), (6229.5, -7339.5)):
            gy_t = min(float(fsb.hgt_at(tx + dx, tz + dz)) for dx in (-0.9, 0.0, 0.9) for dz in (-2.1, 0.0, 2.1))
            sc.add_parked_car((tx, tz), 90.0, style="sedan", color=(244, 214, 72), base_y_override=gy_t)
            # illuminated TAXI roof sign box across roof
            y_top = gy_t + 1.47
            emit_box_w(sc, tx - 0.24, tx + 0.24, y_top + 0.01, y_top + 0.19, tz - 0.065, tz + 0.065, "KB_SignWhiteDE", uv_m=1.0, skip_bottom=True)
            for sgn_x in (-1.0, 1.0):
                q0 = (tx + sgn_x * 0.245, y_top + 0.03, tz - 0.055)
                q1 = (tx + sgn_x * 0.245, y_top + 0.03, tz + 0.055)
                q2 = (tx + sgn_x * 0.245, y_top + 0.17, tz + 0.055)
                q3 = (tx + sgn_x * 0.245, y_top + 0.17, tz - 0.055)
                emit_tex_quad_w(sc, [q0, q1, q2, q3], "kb_sign_taxi", (sgn_x, 0, 0))
        print("  [plaza] parking cars=4 taxis=2")
    except Exception as exc:
        print("  [plaza] parking/taxi failed:", exc)

    # Overhead tram catenary masts & contact/messenger wires along the plaza tram lane (x=6227.5)
    tram_mast_z = (-7290.0, -7302.0, -7316.0, -7330.0, -7344.0)
    nmtram = 0
    for mz in tram_mast_z:
        mx = 6231.0
        if not safe(mx, mz, pad=0.82):
            mx = 6229.6
        gy = float(fsb.hgt_at(mx, mz))
        emit_cyl_w(sc, (mx, gy - 0.85, mz), (mx, gy + 7.35, mz), 0.15, 0.105, "KB_DarkSteelDE", segs=10, cap1=True)
        # concrete base collar
        emit_cyl_w(sc, (mx, gy - 0.30, mz), (mx, gy + 0.55, mz), 0.23, 0.20, "concrete_conc", segs=10)
        # cantilever arm out to wire lane x=6227.5 with hanging insulator & brace
        wire_x = 6227.5
        gy_w = float(fsb.hgt_at(wire_x, mz))
        emit_cyl_w(sc, (mx, gy + 6.35, mz), (wire_x, gy_w + 6.28, mz), 0.05, 0.042, "KB_DarkSteelDE", segs=6)
        emit_cyl_w(sc, (mx, gy + 7.10, mz), (wire_x, gy_w + 6.30, mz), 0.028, 0.028, "KB_DarkSteelDE", segs=5)
        emit_cyl_w(sc, (wire_x, gy_w + 6.28, mz), (wire_x, gy_w + 5.58, mz), 0.03, 0.03, "KB_DarkSteelDE", segs=5)
        # small glowing NVV stop info box on mast
        emit_box_w(sc, mx - 0.14, mx + 0.14, gy + 2.25, gy + 2.85, mz - 0.14, mz + 0.14, "KB_DarkSteelDE", uv_m=1.2, skip_bottom=True)
        nmtram += 1
    # contact wire + messenger wire along tram lane z from -7288 to -7354
    for dw, rad in ((5.58, 0.022), (6.26, 0.018)):
        prev = None
        for zz in range(-7288, -7355, -6):
            wx = 6227.5
            gy = float(fsb.hgt_at(wx, float(zz)))
            cur = (wx, gy + dw + (0.05 if dw > 6 else 0.0) * math.sin(zz * 0.17), float(zz))
            if prev is not None:
                emit_cyl_w(sc, prev, cur, rad, rad, "KB_CatenaryWireDE", segs=4, cap0=False, cap1=False)
            prev = cur
    for zz in range(-7296, -7352, -12):
        wx = 6227.5
        gy = float(fsb.hgt_at(wx, float(zz)))
        emit_cyl_w(sc, (wx, gy + 5.58, float(zz)), (wx, gy + 6.26, float(zz)), 0.015, 0.015, "KB_CatenaryWireDE", segs=4, cap0=False, cap1=False)
    print(f"  [plaza] tram catenary masts={nmtram}")

    # ---- D. Zebra crosswalks on Rainer-Dierichs-Platz roads (RM_* decals at +0.018 m) ----
    def emit_zebra(p0, p1, width=3.2):
        x0, z0 = p0; x1, z1 = p1
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 2.0:
            return False
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        # require the central walk strip to be asphalt for most of its length
        n_test = max(3, int(L / 1.5))
        n_asph = 0
        for k in range(n_test + 1):
            t = k / float(n_test)
            if fsb.has_asphalt(x0 + dx * t, z0 + dz * t):
                n_asph += 1
        if n_asph < n_test * 0.55:
            return False
        bar_w = 0.50; gap = 0.50
        margin = max(0.35, (L - 5.0) * 0.18)
        usable = L - 2.0 * margin
        n_bars = max(3, int(usable / (bar_w + gap)))
        pitch = usable / n_bars
        for b in range(n_bars):
            uc = margin + (b + 0.5) * pitch
            ua = max(0.02, uc - bar_w * 0.5); ub = min(L - 0.02, uc + bar_w * 0.5)
            va, vb = -width * 0.5, width * 0.5
            pts = []
            ok = True
            for (uu, vv) in ((ua, va), (ua, vb), (ub, vb), (ub, va)):
                wx = x0 + ux * uu + vx * vv; wz = z0 + uz * uu + vz * vv
                if not fsb.has_asphalt(wx, wz):
                    ok = False; break
                ry = fsb.surface_y(wx, wz, mode="road") + 0.018
                pts.append((wx, ry, wz))
            if not ok:
                continue
            emit_quad_w(sc, pts, "RM_ZebraWhiteDE", out_w=(0, 1, 0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        return True

    nzebra = 0
    for (zp0, zp1, zw) in (((6240.0, -7359.5), (6240.0, -7344.0), 3.2),
                           ((6260.0, -7317.3), (6260.0, -7298.7), 3.2),
                           ((6236.8, -7350.0), (6250.0, -7350.0), 3.0)):
        if emit_zebra(zp0, zp1, zw):
            nzebra += 1
    print(f"  [plaza] zebra crossings={nzebra}")

    # masks: plaza open space -> single mask starting strictly east of hero mask (hero maxX ~ 6179.04)
    add_kb_mask(sc, 6179.4, 6236.0, -7360.0, -7282.6)

    out_glb = os.path.join(GLB_DIR, name + ".glb")
    manifest = os.path.join(BUILD_DIR, f"manifest_{name}.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.45, out_manifest_json=manifest, raise_on_fail=False)
    _augment_manifest(manifest, sc, rep)
    if ok:
        patch_glb_emissive(out_glb, {
            "KB_WarmLightDE": (2.8, 2.05, 0.92),
        })
    print(f"[PLAZA] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}")
    return ok, rep




def _win_fp(sc, p0, ux, uz, nx, nz, u0, u1, y0, y1, frame_mat="WhiteFrameDE", glass_mat="THA7WindowAtlasDE",
            reveal=0.16, mullions=1, sill=True, uv_rect=(0.05, 0.05, 0.45, 0.95)):
    """Window on arbitrary facade edge p0+(ux,uz)*u + (nx,nz)*d: dark reveal recess, frame bars, sill."""
    dim = "DarkMetalFrameDE" if frame_mat == "DarkMetalFrameDE" else frame_mat
    # glass plane slightly inside (for shadow depth look) and reveal liner bars
    g0 = _fpt(p0, ux, uz, nx, nz, u0, y0, 0.02)
    g1 = _fpt(p0, ux, uz, nx, nz, u1, y0, 0.02)
    g2 = _fpt(p0, ux, uz, nx, nz, u1, y1, 0.02)
    g3 = _fpt(p0, ux, uz, nx, nz, u0, y1, 0.02)
    emit_quad_w(sc, [g0, g1, g2, g3], glass_mat, out_w=(nx, 0, nz), uvs=[uv_rect[0:2], (uv_rect[2], uv_rect[1]), (uv_rect[2], uv_rect[3]), (uv_rect[0], uv_rect[3])])
    # proud frame around (top/bottom/sides)
    emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0, u0 + 0.08, y0, y1, 0.0, 0.11, frame_mat)
    emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u1 - 0.08, u1, y0, y1, 0.0, 0.11, frame_mat)
    emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0, u1, y1 - 0.08, y1, 0.0, 0.11, frame_mat)
    emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0, u1, y0, y0 + 0.08, 0.0, 0.11, frame_mat)
    for m in range(mullions):
        um = u0 + (u1 - u0) * (m + 1) / (mullions + 1)
        emit_thin_bar_w(sc, p0, ux, uz, nx, nz, um - 0.032, um + 0.032, y0, y1, 0.0, 0.09, frame_mat)
    if sill:
        emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0 - 0.10, u1 + 0.10, y0 - 0.09, y0 + 0.015, 0.0, 0.20, frame_mat)


def build_rail():
    """Cycle 2 rail core:
    - Masks the giant baked FSB station-core shell (xdKB etc.) across the whole yard
    - Raised +0.76 m island platforms (never 4 m walls) across the real track corridors
    - Open ballasted tracks with steel rails & sleepers
    - RegioTram honey-wood vaulted arch canopy over the north tracks (fills platform cameras)
    - Mainline train-shed butterfly canopies on steel columns over southern platforms (c01/c03/c05/c07)
    - Blue DB platform/track signs, hanging DFIs & clocks, benches, catenary masts + full contact wires
    """
    name = "ks003_rail_platforms"
    anchor = (6050.0, -7335.0)
    radius = 130.0
    sc = make_scene(name, anchor, radius)
    fsb = sc.fsb

    OXW, OZW = OX, OZ

    def uv2w(u, v):
        return uv2xz(u, v)

    # Estimated terrain height function along track axis (works even inside 130 m ROI)
    ffsb_r = _full_fsb()

    def est_base(u, v):
        wx, wz = uv2xz(u, v)
        return float(ffsb_r.hgt_at(wx, wz))

    def _rail_asph(wx, wz, pad=0.5):
        return bool(ffsb_r.has_asphalt_pad(wx, wz, pad=pad))

    def P(u, v, dz=0.0):
        wx, wz = uv2xz(u, v)
        return (wx, est_base(u, v) + dz, wz)

    # =====================================================================
    # A. Open ballast beds + steel rails in track corridors
    # =====================================================================
    TRACK_CORRIDORS = [
        # (v_center, gauge, u0, u1)
        (-14.98, 1.435, -215.0, -75.0),    # between P34 and P51A
        (-14.98, 1.435, -272.0, -226.0),   # west stub
        (-7.45, 1.435, -215.0, -75.0),     # between P51A and P6A
        (-7.45, 1.435, -272.0, -226.0),    # west stub
        (2.20, 1.435, -215.0, -75.0),      # north of P78 corridor
        (2.20, 1.435, -272.0, -226.0),     # west stub
        (5.80, 1.435, -268.0, -75.0),      # south of P78 corridor
        (21.50, 1.435, -268.0, -75.0),     # between P78 and P910
        (28.00, 1.435, -268.0, -75.0),
        (42.50, 1.435, -266.0, -76.5),     # between P910 and P1112
        (47.60, 1.435, -266.0, -76.5),
        (59.70, 1.435, -266.0, -76.5),     # between P1112 and P1314
        (65.00, 1.435, -266.0, -100.0),
        (75.80, 1.435, -266.0, -102.0),    # south of P1314
    ]
    BALLAST_STRIPS = [
        (-274.0, -74.5, 5.2, 76.0),        # yard ballast bed (south of road crossing)
        (-216.0, -74.5, -23.0, 5.2),       # arch-area ballast bed east of road crossing
        (-274.0, -225.5, -23.0, 5.2),      # west arch ballast bed west of road crossing
    ]

    def emit_strip(u0, u1, v0, v1, dz, mat, out_up=True, uv_m=3.0, seg_u=24.0):
        n = max(1, int(math.ceil((u1 - u0) / seg_u)))
        du = (u1 - u0) / n
        for si in range(n):
            ua = u0 + si * du; ub = ua + du
            a00 = uv2xz(ua, v0); b00 = uv2xz(ub, v0); a01 = uv2xz(ua, v1); b01 = uv2xz(ub, v1)
            ya = est_base(ua, 0.5 * (v0 + v1)) + dz
            yb = est_base(ub, 0.5 * (v0 + v1)) + dz
            emit_quad_w(sc, [(a00[0], ya, a00[1]), (b00[0], yb, b00[1]), (b01[0], yb, b01[1]), (a01[0], ya, a01[1])],
                        mat, out_w=(0, 1, 0) if out_up else (0, -1, 0), uv_m=uv_m)

    for (u0, u1, v0, v1) in BALLAST_STRIPS:
        emit_strip(u0, u1, v0, v1, -0.10, "kb_ballast", uv_m=3.4)

    # Steel rails (two thin elevated strips per track on the ballast)
    for (vc, gauge, u0, u1) in TRACK_CORRIDORS:
        for side in (-0.5, 0.5):
            vr = vc + side * gauge
            # rail head strip 0.09 m wide raised +0.14 m above ground
            emit_strip(u0, u1, vr - 0.055, vr + 0.055, 0.13, "KB_RailSteelDE", uv_m=2.0, seg_u=16.0)
        emit_strip(u0, u1, vc - gauge * 0.5 + 0.06, vc + gauge * 0.5 - 0.06, 0.015, "kb_ballast", uv_m=3.0, seg_u=32.0)
        # Cycle 3: timber/concrete sleepers along open track corridors (clean quad tops, 0.82 m pitch)
        sl_len = gauge * 0.5 + 0.52
        su = math.ceil(u0 / 0.82) * 0.82
        def _sleeper_asph_free(u_c, v_c, half_v):
            for dv_c in (-half_v, -half_v * 0.5, 0.0, half_v * 0.5, half_v):
                for du_c in (-0.14, 0.14):
                    wx_c, wz_c = uv2xz(u_c + du_c, v_c + dv_c)
                    if _rail_asph(wx_c, wz_c, pad=0.38):
                        return False
            return True
        while su < u1 - 0.4:
            if _sleeper_asph_free(su, vc, sl_len):
                ya = est_base(su, vc) + 0.085
                # sleeper top aligned along V, 0.24 m wide along U, extending sl_len each side of track centre
                p0 = uv2xz(su - 0.12, vc - sl_len); p1 = uv2xz(su + 0.12, vc - sl_len)
                p2 = uv2xz(su + 0.12, vc + sl_len); p3 = uv2xz(su - 0.12, vc + sl_len)
                sl_mat = "KB_SleeperWoodDE" if (int(round(su / 0.82)) % 5 == 0) else "concrete_conc"
                emit_quad_w(sc, [(p0[0], ya, p0[1]), (p1[0], ya, p1[1]), (p2[0], ya, p2[1]), (p3[0], ya, p3[1])],
                            sl_mat, out_w=(0, 1, 0), uv_m=1.5)
            su += 0.82

    # Track crossovers / switches (diagonal S-curve connections + rails + sleepers)
    def emit_crossover(vc1, vc2, ua, ub):
        n_seg = 14
        for i in range(n_seg):
            t0 = i / n_seg; t1 = (i + 1) / n_seg
            def cpt(t, dv=0.0):
                u = ua + (ub - ua) * t
                s = t * t * (3.0 - 2.0 * t)
                return u, vc1 + (vc2 - vc1) * s + dv
            u0_, v0_ = cpt(t0); u1_, v1_ = cpt(t1)
            # ballast shoulders for the switch
            for side in (-0.72, 0.72):
                for sgn_r in (-0.5, 0.5):
                    ra = cpt(t0, side + sgn_r * 0.0 + 0.0)
            # two rails following the curve
            for side in (-0.7175, 0.7175):
                va0 = cpt(t0, side); va1 = cpt(t1, side)
                x0, z0 = uv2xz(*va0); x1, z1 = uv2xz(*va1)
                y0 = est_base(va0[0], va0[1]) + 0.13; y1 = est_base(va1[0], va1[1]) + 0.13
                # rail ribbon oriented along curve tangent
                du = va1[0] - va0[0]; dv = va1[1] - va0[1]
                L = math.hypot(du, dv) or 1.0
                nvu = -dv / L; nvv = du / L
                hw = 0.055
                q0 = uv2xz(va0[0] + nvu * hw, va0[1] + nvv * hw)
                q1 = uv2xz(va0[0] - nvu * hw, va0[1] - nvv * hw)
                q2 = uv2xz(va1[0] - nvu * hw, va1[1] - nvv * hw)
                q3 = uv2xz(va1[0] + nvu * hw, va1[1] + nvv * hw)
                emit_quad_w(sc, [(q0[0], y0, q0[1]), (q1[0], y0, q1[1]), (q2[0], y1, q2[1]), (q3[0], y1, q3[1])],
                            "KB_RailSteelDE", out_w=(0, 1, 0), uv_m=1.6)
            # switch timber sleepers
            for k in range(2):
                tk = (i + (k + 0.5) / 2.0) / n_seg
                uc, vc_ = cpt(tk)
                if not _sleeper_asph_free(uc, vc_, 1.36):
                    continue
                yc = est_base(uc, vc_) + 0.085
                p0 = uv2xz(uc - 0.11, vc_ - 1.35); p1 = uv2xz(uc + 0.11, vc_ - 1.35)
                p2 = uv2xz(uc + 0.11, vc_ + 1.35); p3 = uv2xz(uc - 0.11, vc_ + 1.35)
                emit_quad_w(sc, [(p0[0], yc, p0[1]), (p1[0], yc, p1[1]), (p2[0], yc, p2[1]), (p3[0], yc, p3[1])],
                            "KB_SleeperWoodDE", out_w=(0, 1, 0), uv_m=1.5)

    for (vc1, vc2, ua, ub) in ((21.5, 28.0, -206.0, -182.0), (42.5, 47.6, -205.0, -181.0), (-14.98, -7.45, -246.0, -226.0)):
        emit_crossover(vc1, vc2, ua, ub)

    # =====================================================================
    # B. Raised +0.76 m island platforms (realistic low concrete decks)
    # =====================================================================
    PLAT_H = 0.76

    def emit_platform(u_start, u_end, v0, v1, n_seg=10, num_signs=True, label_key=None):
        du = (u_end - u_start) / n_seg
        for si in range(n_seg):
            ua = u_start + si * du
            ub = ua + du
            ya = est_base(ua, 0.5 * (v0 + v1)) + PLAT_H
            yb = est_base(ub, 0.5 * (v0 + v1)) + PLAT_H
            a00 = uv2xz(ua, v0); a01 = uv2xz(ua, v1); b00 = uv2xz(ub, v0); b01 = uv2xz(ub, v1)
            # concrete deck top
            emit_quad_w(sc, [(a00[0], ya, a00[1]), (b00[0], yb, b00[1]), (b01[0], yb, b01[1]), (a01[0], ya, a01[1])],
                        "concrete_conc", out_w=(0, 1, 0), uv_m=3.2)
            # asphalt/paving centre strip (light warm grey platform surface)
            for vt0, vt1 in ((v0 + 0.55, v1 - 0.55),):
                c00 = uv2xz(ua, vt0); c01 = uv2xz(ua, vt1); d00 = uv2xz(ub, vt0); d01 = uv2xz(ub, vt1)
                emit_quad_w(sc, [(c00[0], ya + 0.012, c00[1]), (d00[0], yb + 0.012, d00[1]), (d01[0], yb + 0.012, d01[1]), (c01[0], ya + 0.012, c01[1])],
                            "kb_plat_surface_de", out_w=(0, 1, 0), uv_m=2.8)
            # white tactile edge strips at both platform edges
            for vt0, vt1 in ((v0 + 0.14, v0 + 0.52), (v1 - 0.52, v1 - 0.14)):
                c00 = uv2xz(ua, vt0); c01 = uv2xz(ua, vt1); d00 = uv2xz(ub, vt0); d01 = uv2xz(ub, vt1)
                emit_quad_w(sc, [(c00[0], ya + 0.028, c00[1]), (d00[0], yb + 0.028, d00[1]), (d01[0], yb + 0.028, d01[1]), (c01[0], ya + 0.028, c01[1])],
                            "KB_TactileWhiteDE", out_w=(0, 1, 0), uv_m=2.0)
            # yellow safety line just inside tactile strips (classic German platform edge)
            for vt_c in (v0 + 0.72, v1 - 0.72):
                c00 = uv2xz(ua, vt_c - 0.07); c01 = uv2xz(ua, vt_c + 0.07); d00 = uv2xz(ub, vt_c - 0.07); d01 = uv2xz(ub, vt_c + 0.07)
                emit_quad_w(sc, [(c00[0], ya + 0.032, c00[1]), (d00[0], yb + 0.032, d00[1]), (d01[0], yb + 0.032, d01[1]), (c01[0], ya + 0.032, c01[1])],
                            "KB_SafetyYellowDE", out_w=(0, 1, 0), uv_m=1.0)
            # short side walls (0.76 m deck + skirt down 1.2 m — NEVER a 4 m wall)
            for vv, flip in ((v0, 1.0), (v1, -1.0)):
                e0 = uv2xz(ua, vv); e1 = uv2xz(ub, vv)
                out = (VX * flip, 0.0, VZ * flip)
                emit_quad_w(sc, [(e0[0], ya - 1.15, e0[1]), (e1[0], yb - 1.15, e1[1]), (e1[0], yb, e1[1]), (e0[0], ya, e0[1])],
                            "KB_PlatformSideDE", out_w=out, uv_m=2.5)
        # end caps with sloped ramp hint
        for ue, sgn in ((u_start, -1.0), (u_end, 1.0)):
            ye = est_base(ue, 0.5 * (v0 + v1)) + PLAT_H
            c0 = uv2xz(ue, v0); c1 = uv2xz(ue, v1)
            out = (UX * sgn, 0.0, UZ * sgn)
            emit_quad_w(sc, [(c0[0], ye - 1.15, c0[1]), (c1[0], ye - 1.15, c1[1]), (c1[0], ye, c1[1]), (c0[0], ye, c0[1])],
                        "KB_PlatformSideDE", out_w=out, uv_m=2.5)

    PLATFORMS = [
        # (u0, u1, v0, v1, name)
        (-216.0, -76.0, -23.2, -16.7, "P34"),
        (-214.0, -76.0, -13.25, -9.20, "P51A"),
        (-214.0, -76.0, -5.70, -1.10, "P6A"),
        (-268.0, -76.0, 9.0, 19.0, "P78"),      # camera c01 (v20.4) / c03/c05 stand right beside it
        (-268.0, -76.0, 30.6, 39.6, "P910"),    # camera c07 at v42.5 looks across it
        (-268.0, -76.0, 50.2, 58.3, "P1112"),
        (-268.0, -101.0, 69.2, 74.6, "P1314"),
    ]
    for (pu0, pu1, pv0, pv1, plabel) in PLATFORMS:
        emit_platform(pu0, pu1, pv0, pv1, n_seg=12 if pu1 - pu0 > 120 else 8)

    # =====================================================================
    # C. RegioTram / mainline honey-wood vaulted arch canopy
    #    Spans v -23.4 .. +40.0 at WIDE arch so cameras c01/c03/c05 (v~20.5) sit UNDER the vault
    # =====================================================================
    ARCH_U0, ARCH_U1 = -266.0, -73.5
    A_V0, A_V1 = -22.8, 44.2
    A_VM = 0.5 * (A_V0 + A_V1)
    A_HW = 0.5 * (A_V1 - A_V0)
    Z_SPRING = 4.25
    H_RISE = 2.45
    N_ARC = 16
    N_BAYS = 24
    bay_du = (ARCH_U1 - ARCH_U0) / N_BAYS
    ROOF_START_U = ARCH_U0   # Cycle 5: timber vault roof now starts at the west portal (-266) so it fills the
                             # top of the frame from the western yard cameras (sv_commons_09/02) like the real hall

    def arch_vz(t):
        theta = math.pi * t
        v = A_VM - A_HW * math.cos(theta)
        return v, Z_SPRING + H_RISE * (math.sin(theta) ** 0.55)

    def arch_base(u, v):
        return est_base(u, min(42.0, max(-24.0, v)))

    def AP(u, v, dz=0.0):
        wx, wz = uv2xz(u, v)
        return (wx, arch_base(u, v) + dz, wz)

    # outer roof + warm honey wood-slatted ceiling, segmented into 11 bays x 16 arc segments
    for bi in range(N_BAYS):
        ua = ARCH_U0 + bi * bay_du
        ub = ua + bay_du
        for ai in range(N_ARC):
            va, za = arch_vz(ai / N_ARC)
            vb, zb = arch_vz((ai + 1) / N_ARC)
            if ua < ROOF_START_U:
                # open rib-only shed bays at the west approach (lets daylight through)
                if ai % 2 == 0:
                    emit_cyl_w(sc, AP(ua, va, za + 0.12), AP(ua, vb, zb + 0.12), 0.085, 0.085, "KB_RibBrightDE", segs=5, cap0=False, cap1=False)
                continue
            # Cycle 6: extra wide open skylight bays near the west portal (bays 0-3) + regular odd bays,
            # flooding daylight into the arch over c04/c07 while even regular bays stay timber-roofed.
            is_sky = (bi % 2 == 1 and ((bi in (0, 1, 2) and ai in (5, 6, 7, 8, 9, 10)) or (bi >= 3 and ai in (4, 5, 6, 7, 8, 9, 10, 11, 12, 13)))) or (bi in (14, 16) and ai in (6, 7, 8, 9, 10, 11)) or (bi in (12, 18) and ai in (7, 8, 9, 10))
            if is_sky:
                # Real open rooflight skylight (daylight floods into the timber vault; no emissive glass).
                # Slim dark-steel glazing transoms + longitudinal mullion frame the opening.
                pa = AP(ua, va, za + 0.10); pb = AP(ub, va, za + 0.10)
                pc = AP(ub, vb, zb + 0.10); pd = AP(ua, vb, zb + 0.10)
                for (q0, q1) in ((pa, pb), (pd, pc)):
                    emit_cyl_w(sc, q0, q1, 0.075, 0.075, "KB_DarkSteelDE", segs=4, cap0=False, cap1=False)
                for frac in (0.5,):
                    um = ua + (ub - ua) * frac
                    q0 = AP(um, va, za + 0.10); q1 = AP(um, vb, zb + 0.10)
                    emit_cyl_w(sc, q0, q1, 0.055, 0.055, "KB_DarkSteelDE", segs=4, cap0=False, cap1=False)
                continue
            p0 = AP(ua, va, za + 0.30); p1 = AP(ub, va, za + 0.30); p2 = AP(ub, vb, zb + 0.30); p3 = AP(ua, vb, zb + 0.30)
            emit_quad_w(sc, [p0, p1, p2, p3], "KB_ShedRoofDE", out_w=(0, 1, 0), uv_m=3.0)
            q0 = AP(ua, va, za); q1 = AP(ub, va, za); q2 = AP(ub, vb, zb); q3 = AP(ua, vb, zb)
            # UV mapping along slat direction
            lu = abs(ub - ua) / 2.8
            lv = math.hypot(uv2xz(ua, vb)[0] - uv2xz(ua, va)[0], uv2xz(ua, vb)[1] - uv2xz(ua, va)[1]) / 2.8
            emit_quad_w(sc, [q0, q1, q2, q3], "kb_wood_glow", out_w=(0, -1, 0), uvs=[(0, 0), (lv, 0), (lv, lu), (0, lu)])
        # small recessed LED linear luminaire strips under the timber vault ceiling (every bay, 4 longitudinal lines)
        if ua >= ROOF_START_U:
            for lv_f in (-14.5, -1.0, 12.5, 28.0):
                _, zc_l = arch_vz(max(0.02, min(0.98, (lv_f - A_V0) / (A_V1 - A_V0))))
                yh = arch_base(ub, lv_f) + zc_l - 0.08
                # slim dark aluminium housing facing down
                h0 = uv2xz(ua + 1.4, lv_f - 0.14); h1 = uv2xz(ub - 1.4, lv_f - 0.14)
                h2 = uv2xz(ub - 1.4, lv_f + 0.14); h3 = uv2xz(ua + 1.4, lv_f + 0.14)
                emit_quad_w(sc, [(h0[0], yh, h0[1]), (h1[0], yh, h1[1]), (h2[0], yh, h2[1]), (h3[0], yh, h3[1])],
                            "KB_DarkSteelDE", out_w=(0, -1, 0), uv_m=1.0)
                # warm LED diffuser strip slightly proud below housing
                d0 = uv2xz(ua + 1.55, lv_f - 0.085); d1 = uv2xz(ub - 1.55, lv_f - 0.085)
                d2 = uv2xz(ub - 1.55, lv_f + 0.085); d3 = uv2xz(ua + 1.55, lv_f + 0.085)
                emit_quad_w(sc, [(d0[0], yh - 0.025, d0[1]), (d1[0], yh - 0.025, d1[1]),
                                 (d2[0], yh - 0.025, d2[1]), (d3[0], yh - 0.025, d3[1])],
                            "KB_WarmLightDE", out_w=(0, -1, 0), uv_m=1.0)
        # longitudinal bright silver fascia beams along both springlines
        for sv_edge in (A_V0, A_V1):
            a0 = AP(ua, sv_edge, Z_SPRING - 0.12); b0 = AP(ub, sv_edge, Z_SPRING - 0.12)
            a1 = AP(ua, sv_edge, Z_SPRING + 0.52); b1 = AP(ub, sv_edge, Z_SPRING + 0.52)
            emit_quad_w(sc, [a0, b0, b1, a1], "KB_RibBrightDE", out_w=(0, 0, 1), uv_m=2.0)
            emit_quad_w(sc, [a0, b0, b1, a1], "KB_RibBrightDE", out_w=(0, 0, -1), uv_m=2.0)
            # under-fascia warm wood trim

    # 12 bright silver/white arched ribs (thicker box-like approach via pairs of cylinders)
    for ri in range(N_BAYS + 1):
        ur = ARCH_U0 + ri * bay_du
        for ai in range(N_ARC):
            va, za = arch_vz(ai / N_ARC)
            vb, zb = arch_vz((ai + 1) / N_ARC)
            emit_cyl_w(sc, AP(ur, va, za - 0.12), AP(ur, vb, zb - 0.12), 0.20, 0.20, "KB_RibBrightDE", segs=5, cap0=False, cap1=False)
            # secondary thin rib shadow line (primary bays only to keep GLB compressed budget headroom)
            if ri % 4 == 0:
                emit_cyl_w(sc, AP(ur + 0.18, va, za - 0.10), AP(ur + 0.18, vb, zb - 0.10), 0.08, 0.08, "KB_SilverSteelDE", segs=4, cap0=False, cap1=False)
        # columns at every other rib on springline (grounded, off asphalt)
        if ri % 2 == 0:
            for sv_col in (A_V0, A_V1):
                wx, wz = uv2xz(ur, sv_col)
                if _rail_asph(wx, wz, pad=0.6):
                    continue
                if min(abs(sv_col - tv) for tv, _, _, _ in TRACK_CORRIDORS) < 1.5:
                    continue
                yb = arch_base(ur, sv_col)
                emit_cyl_w(sc, (wx, yb - 1.35, wz), (wx, yb + Z_SPRING - 0.12, wz), 0.24, 0.20, "KB_RibBrightDE", segs=10, cap1=True)
                # diagonal knee brace
                sgn_b = 1.0 if sv_col == A_V0 else -1.0
                kx, kz = uv2xz(ur, sv_col + sgn_b * 1.8)
                emit_cyl_w(sc, (kx, yb + 3.9, kz), (wx, yb + Z_SPRING - 0.15, wz), 0.09, 0.09, "KB_RibBrightDE", segs=6)
                # concrete plinth pad
                emit_box_w(sc, wx - 0.42, wx + 0.42, yb - 0.4, yb + 0.32, wz - 0.42, wz + 0.42, "concrete_conc", uv_m=2.0)
    # portal end arch fascia rims (bright white curved frames at west & east portals)
    for u_end in (ARCH_U0, ARCH_U1):
        for ai in range(N_ARC):
            va, za = arch_vz(ai / N_ARC)
            vb, zb = arch_vz((ai + 1) / N_ARC)
            p0 = AP(u_end, va, za); p1 = AP(u_end, vb, zb)
            p2 = AP(u_end, vb, zb + 0.42); p3 = AP(u_end, va, za + 0.42)
            sgn = -1.0 if u_end == ARCH_U0 else 1.0
            out = (UX * sgn, 0.0, UZ * sgn)
            emit_quad_w(sc, [p0, p1, p2, p3], "KB_RibBrightDE", out_w=out, uv_m=2.0)
            emit_quad_w(sc, [p1, p0, p3, p2], "KB_RibBrightDE", out_w=(-out[0], 0.0, -out[2]), uv_m=2.0)
        # portal hanging station sign (double-sided, blue DB panel; faces offset +/-22 mm so both sides read forward)
        cm_v = 8.0
        ua_s = u_end + (0.5 if u_end == ARCH_U0 else -0.5)
        z_hi_rel = (yb_portal := arch_base(u_end, cm_v)) + Z_SPRING + 0.35
        z_lo_rel = z_hi_rel - 1.05
        hw2 = 5.5
        for sf in (1.0, -1.0):
            u_face = ua_s + sf * 0.022
            a0 = (uv2xz(u_face, cm_v - hw2)[0], z_lo_rel, uv2xz(u_face, cm_v - hw2)[1])
            a1 = (uv2xz(u_face, cm_v + hw2)[0], z_lo_rel, uv2xz(u_face, cm_v + hw2)[1])
            a2 = (uv2xz(u_face, cm_v + hw2)[0], z_hi_rel, uv2xz(u_face, cm_v + hw2)[1])
            a3 = (uv2xz(u_face, cm_v - hw2)[0], z_hi_rel, uv2xz(u_face, cm_v - hw2)[1])
            emit_tex_quad_w(sc, [a0, a1, a2, a3], "kb_sign_hbfblue", (UX * sf, 0, UZ * sf))
        # dark steel backing panel between the two sign faces
        b0 = (uv2xz(ua_s, cm_v - hw2 - 0.06)[0], z_lo_rel - 0.06, uv2xz(ua_s, cm_v - hw2 - 0.06)[1])
        b1 = (uv2xz(ua_s, cm_v + hw2 + 0.06)[0], z_lo_rel - 0.06, uv2xz(ua_s, cm_v + hw2 + 0.06)[1])
        b2 = (uv2xz(ua_s, cm_v + hw2 + 0.06)[0], z_hi_rel + 0.06, uv2xz(ua_s, cm_v + hw2 + 0.06)[1])
        b3 = (uv2xz(ua_s, cm_v - hw2 - 0.06)[0], z_hi_rel + 0.06, uv2xz(ua_s, cm_v - hw2 - 0.06)[1])
        emit_quad_w(sc, [b0, b1, b2, b3], "KB_DarkSteelDE", out_w=(UX, 0, UZ))
        emit_quad_w(sc, [b0, b1, b2, b3], "KB_DarkSteelDE", out_w=(-UX, 0, -UZ))
        for sv_h in (cm_v - hw2 + 0.6, cm_v + hw2 - 0.6):
            _, zc_h = arch_vz(max(0.02, min(0.98, (sv_h - A_V0) / (A_V1 - A_V0))))
            emit_cyl_w(sc, (uv2xz(ua_s, sv_h)[0], z_hi_rel, uv2xz(ua_s, sv_h)[1]),
                       AP(u_end, sv_h, zc_h - 0.08), 0.035, 0.035, "KB_SilverSteelDE", segs=5)

    # =====================================================================
    # C2. Mainline train-shed butterfly canopies on steel columns over southern platforms
    #     (visible from c01/c03/c05 looking west + c07)
    # =====================================================================
    def butterfly_canopy_platform(pv0, pv1, u0, u1, n_col, z_ridge=4.55, z_eave=3.55, wing=2.7):
        """Dual-pitch grey steel butterfly canopy sheltering an island platform (columns on platform centre)."""
        cm = 0.5 * (pv0 + pv1)
        e0_v = pv0 - wing
        e1_v = pv1 + wing
        nu = max(4, int((u1 - u0) / 13.0))
        du = (u1 - u0) / nu
        for si in range(nu):
            ua = u0 + si * du; ub = ua + du
            ya = est_base(ua, cm); yb = est_base(ub, cm)
            # two pitched boards meeting at ridge over platform centre
            for v_edge, z_eave_off, half in ((e0_v, z_eave, 0), (e1_v, z_eave, 1)):
                pts_top = [
                    (uv2xz(ua, cm)[0], ya + z_ridge, uv2xz(ua, cm)[1]),
                    (uv2xz(ub, cm)[0], yb + z_ridge, uv2xz(ub, cm)[1]),
                    (uv2xz(ub, v_edge)[0], yb + z_eave_off, uv2xz(ub, v_edge)[1]),
                    (uv2xz(ua, v_edge)[0], ya + z_eave_off, uv2xz(ua, v_edge)[1]),
                ]
                vsg = -1.0 if half == 0 else 1.0
                out = (VX * vsg * 0.5, 1.0, VZ * vsg * 0.5)
                emit_quad_w(sc, pts_top, "KB_CanopyGreyDE", out_w=out, uv_m=3.0)
                pts_bot = [(p[0], p[1] - 0.10, p[2]) for p in pts_top]
                emit_quad_w(sc, pts_bot, "KB_CanopyUnderGlowDE", out_w=(out[0], -1.0, out[2]), uv_m=3.0)
                fa = pts_top[3]; fb = pts_top[2]
                emit_quad_w(sc, [(fa[0], fa[1] - 0.20, fa[2]), (fb[0], fb[1] - 0.20, fb[2]), fb, fa], "KB_RibBrightDE",
                            out_w=(VX * vsg, 0.0, VZ * vsg), uv_m=2.0)
            # warm linear luminaire strip under each wing
            for kv in (pv0 + 0.8, pv1 - 0.8):
                l0 = uv2xz(ua + 1.0, kv); l1 = uv2xz(ua + 4.0, kv)
                yl = ya + 3.95
                vv2 = 0.30
                emit_quad_w(sc, [(l0[0], yl, l0[1]), (l1[0], yl, l1[1]),
                                 (l1[0] + VX * vv2, yl, l1[1] + VZ * vv2), (l0[0] + VX * vv2, yl, l0[1] + VZ * vv2)],
                            "KB_WarmLightDE", out_w=(0, -1, 0))
        # ridge beam along U
        r0 = uv2xz(u0, cm); r1 = uv2xz(u1, cm)
        emit_cyl_w(sc, (r0[0], est_base(u0, cm) + z_ridge - 0.10, r0[1]),
                   (r1[0], est_base(u1, cm) + z_ridge - 0.10, r1[1]), 0.13, 0.13, "KB_DarkSteelDE", segs=8, cap0=True, cap1=True)
        # columns on platform centre + V-struts to eave beams
        for ci in range(n_col):
            uc = u0 + (u1 - u0) * (ci + 0.5) / n_col
            wx, wz = uv2xz(uc, cm)
            if fsb.has_asphalt_pad(wx, wz, pad=0.45):
                continue
            yb = est_base(uc, cm) + PLAT_H
            ytop = est_base(uc, cm) + z_ridge - 0.05
            emit_cyl_w(sc, (wx, yb - 0.35, wz), (wx, ytop, wz), 0.17, 0.14, "KB_DarkSteelDE", segs=6, cap1=True)
            emit_cyl_w(sc, (wx, yb, wz), (wx, yb + 0.5, wz), 0.26, 0.22, "KB_DarkSteelDE", segs=8)
            for tv in (e0_v, e1_v):
                tx, tz = uv2xz(uc, tv)
                emit_cyl_w(sc, (wx, est_base(uc, cm) + z_ridge - 0.85, wz), (tx, est_base(uc, tv) + z_eave - 0.06, tz), 0.07, 0.055, "KB_DarkSteelDE", segs=6)

    butterfly_canopy_platform(50.2, 58.3, -262.0, -78.5, 12)
    butterfly_canopy_platform(69.2, 74.6, -262.0, -102.0, 11, z_ridge=4.35, z_eave=3.5, wing=2.2)
    # NOTE Cycle 3: P34, P78 and P910 sit beneath the extended honey-wood RegioTram arch vault
    # (v -22.8..44.2), so their separate butterfly canopies are omitted to keep the warm timber
    # arch ceiling and bright silver ribs fully open overhead in platform views c01/c02/c03/c05/c07.

    # =====================================================================
    # C2b. Column pairs under the arch for mainline platforms P78 / P910 (keeps honey-wood vault fully open)
    # =====================================================================
    occ_p78 = (-248.0, -210.0, -170.0, -130.0, -258.0, -236.0, -214.0, -192.0, -170.0, -148.0, -124.0)
    occ_p910 = (-246.0, -210.0, -170.0, -132.0, -256.0, -232.0, -208.0, -184.0, -160.0, -136.0)
    for (pv_c, occ_list) in ((14.0, occ_p78), (35.1, occ_p910)):
        for cu_i in range(9):
            uc = -252.0 + cu_i * 21.5
            if any(abs(uc - ou) < 2.4 for ou in occ_list):
                continue
            wx, wz = uv2xz(uc, pv_c)
            if _rail_asph(wx, wz, pad=0.45):
                continue
            yb = est_base(uc, pv_c) + PLAT_H
            emit_cyl_w(sc, (wx, yb - 0.35, wz), (wx, est_base(uc, pv_c) + 4.65, wz), 0.17, 0.14, "KB_RibBrightDE", segs=8, cap1=True)
            emit_cyl_w(sc, (wx, yb, wz), (wx, yb + 0.45, wz), 0.25, 0.21, "KB_DarkSteelDE", segs=8)
            # short twin cantilever brackets to warm LED linear fixtures
            for sgn_v in (-1.0, 1.0):
                tx, tz = uv2xz(uc, pv_c + sgn_v * 2.1)
                emit_cyl_w(sc, (wx, est_base(uc, pv_c) + 4.30, wz), (tx, est_base(uc, pv_c) + 4.45, tz), 0.055, 0.045, "KB_RibBrightDE", segs=5)
                l0 = uv2xz(uc - 0.95, pv_c + sgn_v * 2.1); l1 = uv2xz(uc + 0.95, pv_c + sgn_v * 2.1)
                emit_box_w(sc, min(l0[0], l1[0]) - 0.08, max(l0[0], l1[0]) + 0.08, est_base(uc, pv_c) + 4.38, est_base(uc, pv_c) + 4.46, min(l0[1], l1[1]) - 0.08, max(l0[1], l1[1]) + 0.08, "KB_WarmLightDE", uv_m=1.0)

    # =====================================================================
    # D. Platform signs, hanging DFIs, clocks, benches, elevators, glass windscreens
    # =====================================================================
    def arch_ceil_z(v):
        t = max(0.02, min(0.98, (v - A_V0) / (A_V1 - A_V0)))
        _, zz = arch_vz(t)
        return zz

    def emit_sign_u(c_u, c_v, z_bot, z_hi, width, height, key):
        """Double-sided hanging platform sign PERPENDICULAR to the tracks (faces +/-U),
        width spanning across V. Text reads upright & unmirrored from both sides."""
        d0, d1 = -width * 0.5, width * 0.5
        du = 0.022
        # +U-facing face (viewer on +U side)
        p00 = (uv2xz(c_u + du, c_v + d0)[0], z_bot, uv2xz(c_u + du, c_v + d0)[1])
        p10 = (uv2xz(c_u + du, c_v + d1)[0], z_bot, uv2xz(c_u + du, c_v + d1)[1])
        p11 = (uv2xz(c_u + du, c_v + d1)[0], z_hi, uv2xz(c_u + du, c_v + d1)[1])
        p01 = (uv2xz(c_u + du, c_v + d0)[0], z_hi, uv2xz(c_u + du, c_v + d0)[1])
        emit_tex_quad_w(sc, [p00, p10, p11, p01], key, (UX, 0.0, UZ), (0.0, 0.0, 1.0, 1.0))
        # -U-facing face (viewer on -U side)
        q00 = (uv2xz(c_u - du, c_v + d0)[0], z_bot, uv2xz(c_u - du, c_v + d0)[1])
        q10 = (uv2xz(c_u - du, c_v + d1)[0], z_bot, uv2xz(c_u - du, c_v + d1)[1])
        q11 = (uv2xz(c_u - du, c_v + d1)[0], z_hi, uv2xz(c_u - du, c_v + d1)[1])
        q01 = (uv2xz(c_u - du, c_v + d0)[0], z_hi, uv2xz(c_u - du, c_v + d0)[1])
        emit_tex_quad_w(sc, [q00, q10, q11, q01], key, (-UX, 0.0, -UZ), (0.0, 0.0, 1.0, 1.0))
        # dark steel backing/frame rim
        f0 = (uv2xz(c_u, c_v + d0 - 0.08)[0], z_bot - 0.08, uv2xz(c_u, c_v + d0 - 0.08)[1])
        f1 = (uv2xz(c_u, c_v + d1 + 0.08)[0], z_bot - 0.08, uv2xz(c_u, c_v + d1 + 0.08)[1])
        f2 = (uv2xz(c_u, c_v + d1 + 0.08)[0], z_hi + 0.08, uv2xz(c_u, c_v + d1 + 0.08)[1])
        f3 = (uv2xz(c_u, c_v + d0 - 0.08)[0], z_hi + 0.08, uv2xz(c_u, c_v + d0 - 0.08)[1])
        emit_quad_w(sc, [f0, f1, f2, f3], "KB_DarkSteelDE", out_w=(UX, 0, UZ))
        emit_quad_w(sc, [f0, f1, f2, f3], "KB_DarkSteelDE", out_w=(-UX, 0, -UZ))

    def emit_round_clock_u(cpt, r, keymat="KB_SignWhiteDE"):
        emit_disc_w(sc, cpt, (VX, 0, VZ), (0, 1, 0), r * 1.18, "KB_DarkSteelDE", segs=18)
        for sgn_d, uu in ((1.0, 0.03), (-1.0, -0.03)):
            c2 = (cpt[0] + UX * uu, cpt[1], cpt[2] + UZ * uu)
            nrm = (UX * sgn_d, 0, UZ * sgn_d)
            vdir = (VX * sgn_d, 0, VZ * sgn_d)
            emit_disc_w(sc, c2, vdir, (0, 1, 0), r, keymat, segs=18)
            # 12 crisp dark hour tick bars around white dial
            for hi in range(12):
                ang = 2.0 * math.pi * hi / 12.0
                tv = math.cos(ang) * 0.9; tz = math.sin(ang)
                # in plane spanned by vdir (+V) and Up: u = math.cos -> vdir, v = math.sin -> Up
                p_in = (c2[0] + VX * sgn_d * tv * r * 0.72, c2[1] + tz * r * 0.72, c2[2] + VZ * sgn_d * tv * r * 0.72)
                p_out = (c2[0] + VX * sgn_d * tv * r * 0.92, c2[1] + tz * r * 0.92, c2[2] + VZ * sgn_d * tv * r * 0.92)
                emit_cyl_w(sc, p_in, p_out, max(0.02, r * 0.045), max(0.015, r * 0.035), "KB_DarkSteelDE", segs=4, cap0=False, cap1=False)
            # bold hour & minute hands (10:10)
            crh = (c2[0] + UX * sgn_d * 0.02, c2[1], c2[2] + UZ * sgn_d * 0.02)
            for ang_deg, L, w in ((60.0, r * 0.56, max(0.04, r * 0.085)), (10.0, r * 0.80, max(0.03, r * 0.065))):
                ar = math.radians(ang_deg)
                tip = (crh[0] + VX * sgn_d * math.sin(ar) * L, crh[1] + math.cos(ar) * L, crh[2] + VZ * sgn_d * math.sin(ar) * L)
                emit_cyl_w(sc, crh, tip, w, w * 0.45, "KB_DarkSteelDE", segs=5)
            emit_disc_w(sc, (c2[0] + UX * sgn_d * 0.035, c2[1], c2[2] + UZ * sgn_d * 0.035), vdir, (0, 1, 0), max(0.04, r * 0.12), "KB_SignRedDE", segs=8)

    # Blue DB / RegioTram track signs hanging under arch and under butterfly canopies
    sign_sets = [
        # (u, v, key)
        (-155.0, -20.0, "kb_sign_3a"), (-155.0, -11.2, "kb_sign_51a"), (-155.0, -3.4, "kb_sign_6a"),
        (-120.0, -20.0, "kb_sign_3a"), (-120.0, -11.2, "kb_sign_51a"), (-120.0, -3.4, "kb_sign_6a"),
        (-88.0, -20.0, "kb_sign_3a"), (-88.0, -11.2, "kb_sign_51a"), (-88.0, -3.4, "kb_sign_6a"),
        # mainline platforms under butterfly / open sky (on poles at platform centre)
        (-248.0, 14.0, "kb_sign_7a"), (-210.0, 14.0, "kb_sign_7a"), (-170.0, 14.0, "kb_sign_7a"), (-130.0, 14.0, "kb_sign_7a"),
        (-246.0, 35.1, "kb_sign_9a"), (-210.0, 35.1, "kb_sign_9a"), (-170.0, 35.1, "kb_sign_9a"), (-132.0, 35.1, "kb_sign_9a"),
        (-248.0, 54.2, "kb_sign_11a"), (-210.0, 54.2, "kb_sign_11a"), (-170.0, 54.2, "kb_sign_11a"), (-134.0, 54.2, "kb_sign_11a"),
        (-250.0, 71.8, "kb_sign_13a"), (-220.0, 71.8, "kb_sign_13a"), (-190.0, 71.8, "kb_sign_13a"), (-160.0, 71.8, "kb_sign_13a"),
    ]
    # lookup platform v-range containing a v
    def platform_v(v):
        for (pu0, pu1, pv0, pv1, _) in PLATFORMS:
            if pv0 <= v <= pv1:
                return (pv0, pv1)
        return None

    for (su, sv, skey) in sign_sets:
        pv = platform_v(sv)
        if pv is None:
            continue
        pb = est_base(su, sv) + PLAT_H
        # free-standing double-sided platform sign on twin steel posts
        z_lo = pb + 2.35
        z_hi = z_lo + 0.62
        emit_sign_u(su, sv, z_lo, z_hi, 1.12, 0.70, skey)
        for pv2 in (sv - 0.66, sv + 0.66):
            wx, wz = uv2xz(su, pv2)
            emit_cyl_w(sc, (wx, pb - 0.15, wz), (wx, z_hi, wz), 0.04, 0.04, "KB_SilverSteelDE", segs=6)
        # round clock on every second sign
        if int(abs(su)) % 4 == 0:
            emit_round_clock_u((uv2xz(su, sv)[0], z_hi + 0.55, uv2xz(su, sv)[1]), 0.34)

    # hanging DFI displays + larger clocks under arch canopy
    for di_idx, (du2, dv2) in enumerate(((-164.0, -6.6), (-118.0, -6.6), (-164.0, -18.4), (-118.0, -18.4), (-164.0, 14.0), (-130.0, 14.0), (-118.0, 35.1))):
        yb = est_base(du2, dv2)
        zb = yb + 3.55
        emit_sign_u(du2, dv2, zb, zb + 0.78, 2.00, 0.66, "kb_sign_dfi" if di_idx % 2 == 0 else "kb_sign_dfi2")
        for hx2 in (du2 - 0.6, du2 + 0.6):
            emit_cyl_w(sc, (uv2xz(hx2, dv2)[0], zb + 0.68, uv2xz(hx2, dv2)[1]),
                       AP(du2, dv2, arch_ceil_z(dv2) - 0.08), 0.03, 0.03, "KB_SilverSteelDE", segs=5)
        emit_round_clock_u((uv2xz(du2 + 1.80, dv2)[0], zb + 0.32, uv2xz(du2 + 1.80, dv2)[1]), 0.46)
        emit_cyl_w(sc, (uv2xz(du2 + 1.80, dv2)[0], zb + 0.78, uv2xz(du2 + 1.80, dv2)[1]),
                   AP(du2, dv2, arch_ceil_z(dv2) - 0.08), 0.025, 0.025, "KB_SilverSteelDE", segs=5)

    # benches on all platforms (near platform centre line, clear of tactile strips)
    def bench_at(bu, bv, yaw_side=0.0):
        pv = platform_v(bv)
        if pv is None:
            return
        wx, wz = uv2xz(bu, bv)
        if fsb.has_asphalt_pad(wx, wz, pad=0.9):
            return
        yb = est_base(bu, bv) + PLAT_H
        # bench box aligned along U
        hdw = 0.45
        c0 = uv2xz(bu - 1.0, bv - hdw); c1 = uv2xz(bu + 1.0, bv - hdw)
        c2 = uv2xz(bu + 1.0, bv + hdw); c3 = uv2xz(bu - 1.0, bv + hdw)
        # seat slats
        pts = [(c0[0], yb + 0.46, c0[1]), (c1[0], yb + 0.46, c1[1]), (c2[0], yb + 0.46, c2[1]), (c3[0], yb + 0.46, c3[1])]
        emit_quad_w(sc, pts, "KB_WoodBenchDE", out_w=(0, 1, 0), uv_m=1.5)
        emit_quad_w(sc, [(p[0], p[1] - 0.07, p[2]) for p in pts], "KB_WoodBenchDE", out_w=(0, -1, 0), uv_m=1.5)
        # backrest along far edge
        for sgn_b in (-1.0, 1.0):
            e0 = uv2xz(bu - 1.0, bv + sgn_b * hdw); e1 = uv2xz(bu + 1.0, bv + sgn_b * hdw)
            emit_quad_w(sc, [(e0[0], yb + 0.46, e0[1]), (e1[0], yb + 0.46, e1[1]), (e1[0], yb + 0.92, e1[1]), (e0[0], yb + 0.92, e0[1])],
                        "KB_WoodBenchDE", out_w=(VX * sgn_b, 0, VZ * sgn_b), uv_m=1.5)
        # steel legs
        for lu in (bu - 0.78, bu + 0.78):
            for lv in (bv - 0.36, bv + 0.36):
                lx, lz = uv2xz(lu, lv)
                emit_box_w(sc, lx - 0.05, lx + 0.05, yb - 0.2, yb + 0.44, lz - 0.05, lz + 0.05, "KB_DarkSteelDE", uv_m=1.2)

    for (bu, bv) in ((-258.0, 14.0), (-236.0, 14.0), (-214.0, 14.0), (-192.0, 14.0), (-170.0, 14.0), (-148.0, 14.0), (-124.0, 14.0),
                     (-256.0, 35.1), (-232.0, 35.1), (-208.0, 35.1), (-184.0, 35.1), (-160.0, 35.1), (-136.0, 35.1),
                     (-256.0, 54.2), (-232.0, 54.2), (-208.0, 54.2), (-184.0, 54.2), (-160.0, 54.2), (-136.0, 54.2),
                     (-254.0, 71.8), (-226.0, 71.8), (-198.0, 71.8), (-170.0, 71.8),
                     (-108.0, -11.2), (-134.0, -11.2), (-108.0, -3.4), (-134.0, -3.4), (-110.0, -19.8), (-140.0, -19.8)):
        bench_at(bu, bv)

    # glazed platform lifts on mainline islands (east end) + stair headhouses
    for (ev_v, ev_u) in ((-11.2, -78.8), (-3.4, -78.8), (14.0, -80.5), (35.1, -80.5), (54.2, -80.5)):
        yb = est_base(ev_u, ev_v) + PLAT_H
        hw = 1.15
        c0 = uv2xz(ev_u - hw, ev_v - hw); c1 = uv2xz(ev_u + hw, ev_v - hw)
        c2 = uv2xz(ev_u + hw, ev_v + hw); c3 = uv2xz(ev_u - hw, ev_v + hw)
        corners = [c0, c1, c2, c3]
        # glazed shaft walls (4 quads)
        for i in range(4):
            a = corners[i]; b = corners[(i + 1) % 4]
            out = (b[1] - a[1], 0, -(b[0] - a[0]))  # approximate outward
            # orient by checking relative to center
            cx4 = 0.25 * sum(p[0] for p in corners); cz4 = 0.25 * sum(p[1] for p in corners)
            mx, mz = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if out[0] * (mx - cx4) + out[2] * (mz - cz4) < 0:
                out = (-out[0], 0, -out[2])
            emit_quad_w(sc, [(a[0], yb - 0.3, a[1]), (b[0], yb - 0.3, b[1]), (b[0], yb + 4.1, b[1]), (a[0], yb + 4.1, a[1])],
                        "THA7WindowAtlasDE", out_w=out, uv_m=2.0)
        # roof cap
        emit_quad_w(sc, [(p[0], yb + 4.1, p[1]) for p in corners], "KB_SilverSteelDE", out_w=(0, 1, 0), uv_m=2.0)
        emit_quad_w(sc, [(p[0], yb + 4.1, p[1]) for p in reversed(corners)], "KB_DarkSteelDE", out_w=(0, -1, 0), uv_m=2.0)
        emit_quad_w(sc, [(p[0], yb + 4.36, p[1]) for p in corners], "KB_SilverSteelDE", out_w=(0, 1, 0), uv_m=2.0)
        # corner steel posts
        for cp in corners:
            emit_box_w(sc, cp[0] - 0.09, cp[0] + 0.09, yb - 0.4, yb + 4.2, cp[1] - 0.09, cp[1] + 0.09, "KB_DarkSteelDE", uv_m=1.5)

    # =====================================================================
    # E. Catenary masts + full contact wires over all mainline tracks
    # =====================================================================
    mast_specs = []
    mast_us = [-262.0, -232.0, -202.0, -172.0, -142.0, -112.0, -84.0]
    # masts on platform ends / between platform edges
    for mx_u in mast_us:
        # masts on platform centre lines (P78, P1112, P1314) with cantilever arms over adjacent tracks
        for mv in (14.0, 54.2, 71.8):
            wx, wz = uv2xz(mx_u, mv)
            if _rail_asph(wx, wz, pad=0.6):
                continue
            yb = est_base(mx_u, mv)
            top_y = yb + 7.9
            emit_cyl_w(sc, (wx, yb - 1.4, wz), (wx, top_y, wz), 0.17, 0.115, "KB_DarkSteelDE", segs=6, cap1=True)
            # cantilever arm out over the nearest track
            arm_dir = -1.0 if mv == 14.0 else 1.0
            tip_x, tip_z = uv2xz(mx_u, mv + arm_dir * 3.2)
            emit_cyl_w(sc, (wx, top_y, wz), (tip_x, top_y - 0.25, tip_z), 0.06, 0.05, "KB_DarkSteelDE", segs=6)
            # registration arm dropper
            emit_cyl_w(sc, (wx, top_y - 0.7, wz), (tip_x, top_y - 0.25, tip_z), 0.035, 0.035, "KB_DarkSteelDE", segs=5)
            mast_specs.append((mx_u, mv, mv + arm_dir * 3.2, top_y - 0.55))

    # contact wires: along U for each track (pair of lines: messenger + contact)
    for (vc, gauge, u0, u1) in TRACK_CORRIDORS:
        if vc < 5.0:
            continue  # RegioTram tracks under arch have their own wire below ceiling
        # contact wire at ~ +6.1 m above ground, messenger at +7.0 m
        for dz_w, rad, matw in ((6.0, 0.024, "KB_CatenaryWireDE"), (6.95, 0.020, "KB_CatenaryWireDE")):
            pts_u = []
            us = list(range(int(u0), int(u1) + 1, 14))
            if us[-1] != int(u1):
                us.append(int(u1))
            for uu in us:
                wx, wz = uv2xz(uu, vc)
                yy = est_base(uu, vc) + dz_w + (0.16 if dz_w > 6.5 else 0.0) * math.sin(uu * 0.11)
                pts_u.append((wx, yy, wz))
            for i in range(len(pts_u) - 1):
                emit_cyl_w(sc, pts_u[i], pts_u[i + 1], rad, rad, matw, segs=3, cap0=False, cap1=False)
        # vertical droppers every ~28 m
        uu = int(u0) + 10
        while uu < int(u1) - 6:
            wx, wz = uv2xz(uu, vc)
            yb = est_base(uu, vc)
            emit_cyl_w(sc, (wx, yb + 6.0, wz), (wx, yb + 6.95, wz), 0.015, 0.015, "KB_CatenaryWireDE", segs=3, cap0=False, cap1=False)
            uu += 28

    # RegioTram overhead wires inside arch
    for vc in (-15.9, -7.55, 0.60):
        for dz_w in (5.35, 6.15):
            prev = None
            for uu in range(int(ARCH_U0) + 2, int(ARCH_U1), 15):
                wx, wz = uv2xz(uu, vc)
                yy = est_base(uu, vc) + dz_w
                cur = (wx, yy, wz)
                if prev is not None:
                    emit_cyl_w(sc, prev, cur, 0.022, 0.022, "KB_CatenaryWireDE", segs=3, cap0=False, cap1=False)
                prev = cur
        # droppers
        uu = int(ARCH_U0) + 10
        while uu < int(ARCH_U1) - 6:
            wx, wz = uv2xz(uu, vc)
            yb = est_base(uu, vc)
            emit_cyl_w(sc, (wx, yb + 5.35, wz), (wx, yb + 6.15, wz), 0.015, 0.015, "KB_CatenaryWireDE", segs=3, cap0=False, cap1=False)
            uu += 24

    # =====================================================================
    # F. Ground catch fences, platform number totems & train silhouette on Gleis 7/8
    # =====================================================================
    # Sculpted DB Regio BR 642 (Siemens Desiro Classic) 2-car articulated EMU + iconic Kassel NVV RegioTram
    def emit_train(u0, u1, vc, detail_bogies=False):
        """Sculpted DB BR642 Desiro (Verkehrsrot): curved aerodynamic raked cab nose, panoramic dark
        windshield, red/silver-white livery, dark window band, white-framed doors + amber LED
        'RB4 Korbach Hbf' front destination display. Cab nose points toward +U (u1, east end)."""
        L_tot = u1 - u0
        yb = est_base(0.5 * (u0 + u1), vc)
        hw = 1.43
        mid = 0.5 * (u0 + u1)
        cab_len = 3.4

        def W(uu, vv, dz):
            x, z = uv2xz(uu, vv)
            return (x, yb + dz, z)

        def quad(uvz, out, mat, um=2.2):
            emit_quad_w(sc, [W(*q) for q in uvz], mat, out_w=out, uv_m=um)

        def ubox(u0b, u1b, v0b, v1b, z0b, z1b, mat, uv_m=1.2, skip_bottom=True):
            # axis-aligned box expressed in rail (u,v) coordinates (handles rotated V axis)
            cx0, cz0 = uv2xz(u0b, v0b); cx1, cz1 = uv2xz(u1b, v1b)
            emit_box_w(sc, min(cx0, cx1), max(cx0, cx1), yb + z0b, yb + z1b, min(cz0, cz1), max(cz0, cz1), mat, uv_m=uv_m, skip_bottom=skip_bottom)
        # ---- Cars: body sides, window band, doors, roofs (car 2 ends at cab base) ----
        cars = [(u0 + 0.05, mid - 0.35), (mid + 0.35, u1 - cab_len)]
        for ci, (sa, sb) in enumerate(cars):
            c0 = uv2xz(sa, vc - hw); c1 = uv2xz(sb, vc - hw)
            c2 = uv2xz(sb, vc + hw); c3 = uv2xz(sa, vc + hw)
            for (a, b, out, sgn_o) in ((c0, c1, (-VX, 0, -VZ), -1.0), (c2, c3, (VX, 0, VZ), 1.0)):
                # red lower body 0.42..1.90
                emit_quad_w(sc, [(a[0], yb + 0.42, a[1]), (b[0], yb + 0.42, b[1]), (b[0], yb + 1.90, b[1]), (a[0], yb + 1.90, a[1])], "KB_TrainRedDE", out_w=out, uv_m=2.4)
                # silver-white window surround band 1.90..3.00 (stronger waist)
                emit_quad_w(sc, [(a[0], yb + 1.90, a[1]), (b[0], yb + 1.90, b[1]), (b[0], yb + 3.00, b[1]), (a[0], yb + 3.00, a[1])], "KB_TrainWhiteDE", out_w=out, uv_m=2.4)
                # bold white waist stripe along lower red flank 1.52..1.72
                wa = uv2xz(sa, vc + sgn_o * (hw + 0.012)); wb = uv2xz(sb, vc + sgn_o * (hw + 0.012))
                emit_quad_w(sc, [(wa[0], yb + 1.44, wa[1]), (wb[0], yb + 1.44, wb[1]), (wb[0], yb + 1.72, wb[1]), (wa[0], yb + 1.72, wa[1])], "KB_TrainWhiteDE", out_w=out, uv_m=2.4)
                # grey cantrail 3.00..3.32
                emit_quad_w(sc, [(a[0], yb + 3.00, a[1]), (b[0], yb + 3.00, b[1]), (b[0], yb + 3.32, b[1]), (a[0], yb + 3.32, a[1])], "KB_RoofGreyDE", out_w=out, uv_m=2.4)
                # dark underframe skirt 0.14..0.42
                emit_quad_w(sc, [(a[0], yb + 0.14, a[1]), (b[0], yb + 0.14, b[1]), (b[0], yb + 0.42, b[1]), (a[0], yb + 0.42, a[1])], "KB_DarkSteelDE", out_w=out, uv_m=2.0)
                # continuous dark panoramic window strip 2.10..2.86
                a_in = uv2xz(sa + 0.25, vc + sgn_o * (hw + 0.015)); b_in = uv2xz(sb - 0.25, vc + sgn_o * (hw + 0.015))
                emit_quad_w(sc, [(a_in[0], yb + 2.18, a_in[1]), (b_in[0], yb + 2.18, b_in[1]), (b_in[0], yb + 2.86, b_in[1]), (a_in[0], yb + 2.86, a_in[1])], "KB_RegioWindowDE", out_w=out, uv_m=2.0)
                # white pillars splitting the window band into individual Desiro windows
                n_win = 6
                for wi in range(n_win + 1):
                    wp = sa + 0.25 + (sb - sa - 0.5) * wi / n_win
                    pw = uv2xz(wp, vc + sgn_o * (hw + 0.022))
                    p0 = uv2xz(wp - 0.10, vc + sgn_o * (hw + 0.022)); p1 = uv2xz(wp + 0.10, vc + sgn_o * (hw + 0.022))
                    emit_quad_w(sc, [(p0[0], yb + 2.06, p0[1]), (p1[0], yb + 2.06, p1[1]), (p1[0], yb + 2.96, p1[1]), (p0[0], yb + 2.96, p0[1])], "KB_TrainWhiteDE", out_w=out, uv_m=1.4)
                # white-framed doors (2 per car): dark-glazed leaves with white frame + red lower kick
                for di in range(2):
                    du_c = sa + (0.16 if di == 0 else 0.80) * (sb - sa)
                    d0 = du_c - 0.62; d1 = du_c + 0.62
                    da = uv2xz(d0, vc + sgn_o * (hw + 0.03)); db = uv2xz(d1, vc + sgn_o * (hw + 0.03))
                    # white door leaf
                    emit_quad_w(sc, [(da[0], yb + 0.42, da[1]), (db[0], yb + 0.42, db[1]), (db[0], yb + 2.96, db[1]), (da[0], yb + 2.96, da[1])], "KB_TrainWhiteDE", out_w=out, uv_m=1.6)
                    # dark door windows (upper leaf)
                    ga = uv2xz(d0 + 0.10, vc + sgn_o * (hw + 0.04)); gb = uv2xz(d1 - 0.10, vc + sgn_o * (hw + 0.04))
                    emit_quad_w(sc, [(ga[0], yb + 1.42, ga[1]), (gb[0], yb + 1.42, gb[1]), (gb[0], yb + 2.82, gb[1]), (ga[0], yb + 2.82, ga[1])], "KB_RegioWindowDE", out_w=out, uv_m=1.4)
                    # white door surround frame (crisp white edges visible at distance)
                    ubox(du_c - 0.70, du_c + 0.70, vc + sgn_o * (hw + 0.020) - 0.02, vc + sgn_o * (hw + 0.020) + 0.02, 2.98, 3.06, "KB_TrainWhiteDE", uv_m=1.0)
                    # centre split line + red lower warning band
                    gm = uv2xz(du_c, vc + sgn_o * (hw + 0.045))
                    emit_quad_w(sc, [(gm[0] - UX * 0.02, yb + 0.44, gm[1] - UZ * 0.02), (gm[0] + UX * 0.02, yb + 0.44, gm[1] + UZ * 0.02),
                                     (gm[0] + UX * 0.02, yb + 2.94, gm[1] + UZ * 0.02), (gm[0] - UX * 0.02, yb + 2.94, gm[1] - UZ * 0.02)], "KB_DarkSteelDE", out_w=out, uv_m=1.0)
                    emit_quad_w(sc, [(da[0], yb + 0.44, da[1]), (db[0], yb + 0.44, db[1]), (db[0], yb + 0.86, db[1]), (da[0], yb + 0.86, da[1])], "KB_TrainRedDE", out_w=out, uv_m=1.4)
            # roof: slightly cambered grey roof cap with dark AC pods + pantograph
            emit_quad_w(sc, [(p[0], yb + 3.32, p[1]) for p in (c0, c1, c2, c3)], "KB_RoofGreyDE", out_w=(0, 1, 0), uv_m=3.0)
            # Cycle 12: high-contrast rail-aligned roof HVAC pods: medium-grey body, light top cap, bold dark louvre slats
            for (ra, rb) in ((sa + 1.2, sa + 4.6), (sb - 4.6, sb - 1.2)):
                if rb > ra:
                    ubox(ra, rb, vc - 0.94, vc + 0.94, 3.34, 3.70, "KB_RoofGreyDE", uv_m=2.0)
                    ubox(ra + 0.12, rb - 0.12, vc - 0.86, vc + 0.86, 3.70, 3.78, "KB_HVACGreyDE", uv_m=2.0)
                    # bold dark louvre grille slats on both pod flanks (3 horizontal bars)
                    for sgn_p in (-1.0, 1.0):
                        for zi_l, zf_l in ((3.42, 3.47), (3.51, 3.56), (3.60, 3.65)):
                            ubox(ra + 0.30, rb - 0.30, vc + sgn_p * 0.96 - 0.025, vc + sgn_p * 0.96 + 0.025, zi_l, zf_l, "KB_DarkSteelDE", uv_m=0.8)
                    # dark end grilles
                    ubox(ra - 0.025, ra + 0.02, vc - 0.70, vc + 0.70, 3.44, 3.64, "KB_DarkSteelDE", uv_m=0.8)
                    ubox(rb - 0.02, rb + 0.025, vc - 0.70, vc + 0.70, 3.44, 3.64, "KB_DarkSteelDE", uv_m=0.8)
            # thin roof cable trough along centreline
            ubox(sa + 0.5, sb - 0.5, vc - 0.16, vc + 0.16, 3.33, 3.40, "KB_DarkSteelDE", uv_m=1.5)
            # cab roof HVAC/AC pod on the driving cab roof (grey box with dark louvre cap, visible from platforms)
            if detail_bogies:
                ubox(u1 - 2.25, u1 - 1.15, vc - 0.64, vc + 0.64, 3.21, 3.49, "KB_RoofGreyDE", uv_m=2.0)
                ubox(u1 - 2.15, u1 - 1.25, vc - 0.54, vc + 0.54, 3.49, 3.56, "KB_HVACGreyDE", uv_m=2.0)
                for sgn_p in (-1.0, 1.0):
                    ubox(u1 - 2.16, u1 - 1.24, vc + sgn_p * 0.66 - 0.025, vc + sgn_p * 0.66 + 0.025, 3.33, 3.43, "KB_DarkSteelDE", uv_m=0.8)
                # slim radio antenna mast behind cab
                emit_cyl_w(sc, (uv2xz(u1 - 2.7, vc)[0], yb + 3.30, uv2xz(u1 - 2.7, vc)[1]),
                           (uv2xz(u1 - 2.7, vc)[0], yb + 4.05, uv2xz(u1 - 2.7, vc)[1]), 0.022, 0.012, "KB_DarkSteelDE", segs=4)
            # end caps (corridor ends only, nose handled by lofted cab below)
            for (e0, e1, out) in ((c3, c2, (-UX, 0, -UZ)),):
                if ci == 0:
                    emit_quad_w(sc, [(e0[0], yb + 0.42, e0[1]), (e1[0], yb + 0.42, e1[1]), (e1[0], yb + 3.28, e1[1]), (e0[0], yb + 3.28, e0[1])], "KB_TrainRedDE", out_w=out, uv_m=2.2)
                    emit_quad_w(sc, [(e0[0], yb + 2.05, e0[1]), (e1[0], yb + 2.05, e1[1]), (e1[0], yb + 2.95, e1[1]), (e0[0], yb + 2.95, e0[1])], "KB_TrainWhiteDE", out_w=out, uv_m=2.2)
        # gangway bellows between the 2 cars
        g0a = uv2xz(mid - 0.42, vc - hw + 0.10); g1a = uv2xz(mid + 0.42, vc - hw + 0.10)
        g2a = uv2xz(mid + 0.42, vc + hw - 0.10); g3a = uv2xz(mid - 0.42, vc + hw - 0.10)
        for (a, b, out) in ((g0a, g1a, (-VX, 0, -VZ)), (g2a, g3a, (VX, 0, VZ))):
            emit_quad_w(sc, [(a[0], yb + 0.30, a[1]), (b[0], yb + 0.30, b[1]), (b[0], yb + 3.20, b[1]), (a[0], yb + 3.20, a[1])], "KB_DarkSteelDE", out_w=out, uv_m=1.6)

        # ---- Bogies / wheelsets + underframe equipment boxes (Cycle 6: grounded, no floating skirt) ----
        # LOD: near trains (facing c01/c07) get full bogie wheelsets; far trains get a lightweight
        # dark underframe + 2 simple bogie beams to keep the rail GLB <= 3.10 MiB.
        for (sa, sb) in ((u0 + 0.05, mid - 0.35), (mid + 0.35, u1 - cab_len)):
            ubox(0.5 * (sa + sb) - 1.6, 0.5 * (sa + sb) + 1.6, vc - 0.95, vc + 0.95, 0.14, 0.42, "KB_HVACGreyDE", uv_m=2.0)
            if not detail_bogies:
                continue
            for bu in (sa + 2.3, sb - 2.3):
                # bogie bolster beam + side frames spanning the two axles
                ubox(bu - 0.95, bu + 0.95, vc - 0.14, vc + 0.14, 0.30, 0.62, "KB_DarkSteelDE")
                for sgn_b in (-1.0, 1.0):
                    vf = vc + sgn_b * 0.92
                    ubox(bu - 0.84, bu + 0.84, vf - 0.09, vf + 0.09, 0.42, 0.66, "KB_DarkSteelDE")
                    for au in (bu - 0.62, bu + 0.62):
                        wx_c, wz_c = uv2xz(au, vf - sgn_b * 0.08)
                        # dark wheel tyre + proud brushed-steel wheel rim disc face (cheap disc cap)
                        emit_cyl_w(sc, (wx_c, yb + 0.53, wz_c), (wx_c + sgn_b * VX * 0.14, yb + 0.53, wz_c + sgn_b * VZ * 0.14), 0.42, 0.42, "KB_DarkSteelDE", segs=8, cap0=False, cap1=True)
                        emit_disc_w(sc, (wx_c + sgn_b * VX * 0.155, yb + 0.53, wz_c + sgn_b * VZ * 0.155), (UX, 0.0, UZ), (0.0, -sgn_b, 0.0), 0.34, "KB_RailSteelDE", segs=8)
        # ---- Sculpted curved aerodynamic cab nose at east end (+U, tip at u1) ----
        # Cycle 5: 7-section SMOOTH-SHADED loft (shared ring vertices -> blended vertex normals across the
        # whole nose, no faceted quad bands), rounded superellipse roof shoulders, raked panoramic windshield,
        # white/silver surround and a LARGE tilted amber LED 'RB4 Korbach Hbf' destination header.
        # (du_from_tip, hw_scale, zt, zwt, zwb, zb, zbot)
        nose_secs = [
            (cab_len, 1.00, 3.34, 3.06, 1.98, 1.26, 0.42),
            (2.55, 0.99, 3.32, 3.04, 1.97, 1.25, 0.42),
            (1.70, 0.975, 3.26, 2.98, 1.96, 1.24, 0.43),
            (0.95, 0.965, 3.22, 2.94, 1.95, 1.23, 0.43),
            (0.42, 0.960, 3.20, 2.92, 1.94, 1.23, 0.44),
            (0.10, 0.955, 3.16, 2.88, 1.93, 1.23, 0.45),
            (0.02, 0.940, 3.12, 2.84, 1.92, 1.23, 0.46),
        ]
        def _ring_pts(du, hws, zt, zwt, zwb, zb, zbot):
            h = hw * hws
            prof = [
                (0.00, zt), (0.42, zt - 0.018), (0.76, zt - 0.095), (0.95, zt - 0.30),
                (1.00, zwt), (1.00, zwb), (0.99, zb), (0.93, zbot + 0.10), (0.72, zbot),
                (0.00, zbot),
            ]
            pts = [(u1 - du, vc + h * vf, zz) for (vf, zz) in prof]
            for (vf, zz) in reversed(prof[1:-1]):
                pts.append((u1 - du, vc - h * vf, zz))
            return pts
        rings = [_ring_pts(*ns) for ns in nose_secs]
        nR = len(rings[0])
        # shared-vertex smooth mesh: add verts once per ring (UV -> world via W), faces reference them ->
        # Blender computes smoothly blended vertex normals across the whole curved nose shell.
        rings_w = [[W(*p) for p in rpw] for rpw in rings]
        ring_idx = []
        for rpw in rings_w:
            ring_idx.append([sc.mesh.add_vert(*sc.to_local(p[0], p[1], p[2])) for p in rpw])
        for si in range(len(rings_w) - 1):
            ra = rings_w[si]; rb = rings_w[si + 1]
            ia = ring_idx[si]; ib = ring_idx[si + 1]
            za_t = nose_secs[si][2]; za_w = nose_secs[si][3]; za_wb = nose_secs[si][4]; za_b = nose_secs[si][5]; za_bot = nose_secs[si][6]
            for k in range(nR):
                kn = (k + 1) % nR
                pa_w = ra[k]; pb_w = ra[kn]; pc_w = rb[kn]; pd_w = rb[k]
                zc = 0.25 * (pa_w[1] + pb_w[1] + pc_w[1] + pd_w[1]) - yb
                vc_m = 0.25 * (pa_w[2] + pb_w[2] + pc_w[2] + pd_w[2])
                cxm = 0.25 * (pa_w[0] + pb_w[0] + pc_w[0] + pd_w[0])
                czm = 0.25 * (pa_w[2] + pb_w[2] + pc_w[2] + pd_w[2])
                ax_x, ax_z = uv2xz(u1 - 0.5 * nose_secs[si][0], vc)
                # radial fraction in V relative to this section's half-width (world)
                nvec_rad = ((cxm - ax_x) * VX + (czm - ax_z) * VZ) / (hw * nose_secs[si][1] + 1e-6)
                if zc > za_t - 0.26 and abs(nvec_rad) < 0.62:
                    mat = "KB_RoofGreyDE"             # cab roof / cantrail
                elif abs(nvec_rad) >= 0.62 and 1.98 <= zc <= 3.00:
                    mat = "KB_TrainWhiteDE"           # silver-white window band wrapping cab flanks
                elif abs(nvec_rad) >= 0.62 and 1.50 <= zc <= 1.74:
                    mat = "KB_TrainWhiteDE"           # bold white waist stripe on cab flanks
                elif zc > 0.62:
                    mat = "KB_TrainRedDE"             # Verkehrsrot DB BR642 red cab nose
                else:
                    mat = "KB_DarkSteelDE"
                e1 = [pb_w[i] - pa_w[i] for i in range(3)]
                e2 = [pd_w[i] - pa_w[i] for i in range(3)]
                nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]; nz = e1[0] * e2[1] - e1[1] * e2[0]
                ox = cxm - ax_x; oy = (0.25 * (pa_w[1] + pb_w[1] + pc_w[1] + pd_w[1])) - (yb + 1.85); oz = czm - ax_z
                quad_idx = (ia[k], ia[kn], ib[kn], ib[k])
                if nx * ox + ny * oy + nz * oz < 0.0:
                    quad_idx = (ia[k], ib[k], ib[kn], ia[kn])
                lu = 0.9 / 2.2; lv = 0.8 / 2.2
                sc.mesh.add_face(quad_idx, mat, uvs=[(0.0, 0.0), (lu, 0.0), (lu, lv), (0.0, lv)], smooth=True)
        # front nose cap (last ring) — dark windshield upper + red lower bumper, smooth triangles
        rt = rings_w[-1]; it = ring_idx[-1]
        ctr_z = 0.5 * (nose_secs[-1][2] + nose_secs[-1][6])
        ctr_top = W(u1 - 0.02, vc, ctr_z)
        ct_idx = sc.mesh.add_vert(*sc.to_local(*ctr_top))
        for k in range(nR):
            kn = (k + 1) % nR
            zc = 0.5 * (rt[k][1] + rt[kn][1]) - yb
            mat = "KB_DarkSteelDE" if zc < 0.60 else ("KB_TrainWhiteDE" if zc < 0.80 else "KB_TrainRedDE")
            pa_w = rt[k]; pb_w = rt[kn]
            v0 = ct_idx; v1 = it[k]; v2 = it[kn]
            e1 = [pb_w[i] - pa_w[i] for i in range(3)]; e2 = [ctr_top[i] - pa_w[i] for i in range(3)]
            nx = e1[1] * e2[2] - e1[2] * e2[1]; ny = e1[2] * e2[0] - e1[0] * e2[2]; nz = e1[0] * e2[1] - e1[1] * e2[0]
            if nx * UX + nz * UZ < 0.0:
                v1, v2 = v2, v1
            sc.mesh.add_face((v0, v1, v2), mat, uvs=[(0.5, 1.0), (0.0, 0.0), (1.0, 0.0)], smooth=True)
        # Cycle 9: FLAT upright cab face (proud of the blunt loft cap at u1-0.02):
        # black outer bezel -> silver-white fascia surround -> dark panoramic windshield (1x white divider + wipers);
        # amber LED 'RB4 Korbach Hbf' panel in the red face; twin warm LED headlights + red markers in bumper.
        out_ws = (UX * 0.995, 0.10, UZ * 0.995)
        uq = u1 - 0.008
        fr = [W(uq, vc - 1.08, 1.66), W(uq, vc + 1.08, 1.66), W(uq, vc + 1.02, 2.72), W(uq, vc - 1.02, 2.72)]
        emit_quad_w(sc, fr, "KB_DarkSteelDE", out_w=out_ws, uv_m=1.5)
        uq += 0.008
        ws_frame = [W(uq, vc - 1.02, 1.72), W(uq, vc + 1.02, 1.72), W(uq, vc + 0.96, 2.66), W(uq, vc - 0.96, 2.66)]
        emit_quad_w(sc, ws_frame, "KB_TrainWhiteDE", out_w=out_ws, uv_m=1.5)
        uq += 0.008
        ws = [W(uq, vc - 0.94, 1.79), W(uq, vc + 0.94, 1.79), W(uq, vc + 0.89, 2.59), W(uq, vc - 0.89, 2.59)]
        emit_quad_w(sc, ws, "KB_RegioWindowDE", out_w=out_ws, uv_m=2.0)
        uq += 0.008
        emit_quad_w(sc, [W(uq, vc - 0.035, 1.79), W(uq, vc + 0.035, 1.79),
                         W(uq, vc + 0.035, 2.59), W(uq, vc - 0.035, 2.59)],
                    "KB_TrainWhiteDE", out_w=out_ws, uv_m=1.0)
        for wg_s in (-0.44, 0.44):
            emit_quad_w(sc, [W(uq, vc + wg_s - 0.022, 1.84), W(uq, vc + wg_s + 0.022, 1.84),
                             W(uq, vc + wg_s + 0.36, 2.22), W(uq, vc + wg_s + 0.33, 2.22)],
                        "KB_DarkSteelDE", out_w=out_ws, uv_m=1.0)
        # amber LED destination panel 'RB4 Korbach Hbf' low in the front nose face
        out_dsp = (UX * 0.995, 0.10, UZ * 0.995)
        uq = u1 - 0.006
        hz0 = W(uq, vc - 0.96, 1.02); hz1 = W(uq, vc + 0.96, 1.02)
        hz2 = W(uq, vc + 0.92, 1.58); hz3 = W(uq, vc - 0.92, 1.58)
        emit_quad_w(sc, [hz0, hz1, hz2, hz3], "KB_DarkSteelDE", out_w=out_dsp, uv_m=1.5)
        uq += 0.010
        dsp = [W(uq, vc - 0.92, 1.06), W(uq, vc + 0.92, 1.06),
               W(uq, vc + 0.88, 1.54), W(uq, vc - 0.88, 1.54)]
        emit_tex_quad_w(sc, dsp, "kb_sign_rb642", out_dsp)
        # headlights: twin warm LED clusters low in the front bumper + red marker lamps
        for sgn_l in (-0.62, 0.62):
            hl = W(u1 - 0.004, vc + sgn_l, 0.86)
            emit_box_w(sc, hl[0] - 0.08, hl[0] + 0.08, yb + 0.76, yb + 0.94, hl[2] - 0.16, hl[2] + 0.16, "KB_WarmLightDE", uv_m=1.0, skip_bottom=True)
            emit_box_w(sc, hl[0] - 0.07, hl[0] + 0.07, yb + 0.62, yb + 0.72, hl[2] - 0.12, hl[2] + 0.12, "KB_SignRedDE", uv_m=1.0, skip_bottom=True)
        # Cycle 13: raised single-arm pantograph on car roof — bright silver Z-frame, ceramic insulators
        # and a wide double-strip collector head pressed to the contact wire (clearly visible from c07/c01).
        pu = 0.66 * mid + 0.34 * u0
        ppx, ppz = uv2xz(pu, vc)
        # base frame + 2 dark insulators
        ubox(pu - 0.75, pu + 0.75, vc - 0.42, vc + 0.42, 3.32, 3.42, "KB_DarkSteelDE", uv_m=1.5)
        for ip in (-0.55, 0.55):
            ix, iz = uv2xz(pu + ip, vc)
            emit_cyl_w(sc, (ix, yb + 3.42, iz), (ix, yb + 3.58, iz), 0.085, 0.075, "KB_TrainWhiteDE", segs=6)
        # lower arm (from west insulator knee up-east) + upper arm (knee up-west to collector)
        kx, kz = uv2xz(pu - 0.15, vc)
        ax0, az0 = uv2xz(pu - 0.62, vc)
        hx0, hz0 = uv2xz(pu + 0.08, vc)
        emit_cyl_w(sc, (ax0, yb + 3.58, az0), (kx, yb + 4.38, kz), 0.065, 0.055, "KB_SilverSteelDE", segs=6)
        emit_cyl_w(sc, (kx, yb + 4.38, kz), (hx0, yb + 4.98, hz0), 0.055, 0.045, "KB_SilverSteelDE", segs=6)
        # diagonal stabilising push-rod
        emit_cyl_w(sc, (uv2xz(pu + 0.55, vc)[0], yb + 3.58, uv2xz(pu + 0.55, vc)[1]),
                   (kx, yb + 4.12, kz), 0.032, 0.028, "KB_DarkSteelDE", segs=4)
        # collector head: wide bow across V with two bright contact strips + dark horns
        for dz_h in (4.99, 5.07):
            pa_h = uv2xz(pu + 0.08, vc - 0.98); pb_h = uv2xz(pu + 0.08, vc + 0.98)
            emit_cyl_w(sc, (pa_h[0], yb + dz_h, pa_h[1]), (pb_h[0], yb + dz_h, pb_h[1]), 0.048, 0.048, "KB_RailSteelDE", segs=5)
        for sgn_p in (-1.0, 0.0, 1.0):
            pc_h = uv2xz(pu + 0.08, vc + sgn_p * 0.98)
            emit_cyl_w(sc, (pc_h[0], yb + 4.96, pc_h[1]), (pc_h[0], yb + 5.10, pc_h[1]), 0.036, 0.036, "KB_DarkSteelDE", segs=4)
        # contact wire drop stub
        emit_cyl_w(sc, (hx0, yb + 5.12, hz0), (hx0, yb + 5.20, hz0), 0.02, 0.02, "KB_CatenaryWireDE", segs=4)

    def emit_regiotram(u0, u1, vc):
        """Iconic Kassel NVV RegioTram (Alstom RegioCitadis 3-car): silver body, bright green/yellow livery, low floor."""
        u_mid = 0.5 * (u0 + u1)
        yb = est_base(u_mid, vc)
        hw = 1.32
        # 3-car articulated segments with narrow gangway joint lines
        L_tot = u1 - u0
        segs = [(u0, u0 + L_tot * 0.315), (u0 + L_tot * 0.335, u0 + L_tot * 0.665), (u0 + L_tot * 0.685, u1)]
        for (sa, sb) in segs:
            c0 = uv2xz(sa, vc - hw); c1 = uv2xz(sb, vc - hw); c2 = uv2xz(sb, vc + hw); c3 = uv2xz(sa, vc + hw)
            for (a, b, out, sgn_o) in ((c0, c1, (-VX, 0, -VZ), -1.0), (c2, c3, (VX, 0, VZ), 1.0)):
                # silver base body skirt 0.38..3.25
                emit_quad_w(sc, [(a[0], yb + 0.38, a[1]), (b[0], yb + 0.38, b[1]), (b[0], yb + 3.28, b[1]), (a[0], yb + 3.28, a[1])], "KB_RegioSilverDE", out_w=out, uv_m=2.5)
                # bright green NVV lower livery band 0.55..1.55
                emit_quad_w(sc, [(a[0], yb + 0.55, a[1]), (b[0], yb + 0.55, b[1]), (b[0], yb + 1.52, b[1]), (a[0], yb + 1.52, a[1])], "KB_RegioGreenDE", out_w=out, uv_m=2.5)
                # golden-yellow accent swoosh band under windows 1.55..1.88
                emit_quad_w(sc, [(a[0], yb + 1.54, a[1]), (b[0], yb + 1.54, b[1]), (b[0], yb + 1.90, b[1]), (a[0], yb + 1.90, a[1])], "KB_RegioYellowDE", out_w=out, uv_m=2.5)
                # continuous dark window strip 1.92..2.72
                emit_quad_w(sc, [(a[0], yb + 1.92, a[1]), (b[0], yb + 1.92, b[1]), (b[0], yb + 2.74, b[1]), (a[0], yb + 2.74, a[1])], "KB_RegioWindowDE", out_w=out, uv_m=2.5)
                # white cantrail stripe above windows 2.74..3.10
                emit_quad_w(sc, [(a[0], yb + 2.74, a[1]), (b[0], yb + 2.74, b[1]), (b[0], yb + 3.12, b[1]), (a[0], yb + 3.12, a[1])], "KB_TrainWhiteDE", out_w=out, uv_m=2.5)
                # silver window pillars + green/yellow door panels
                n_win = 5
                for wi in range(n_win + 1):
                    wu_pos = sa + (sb - sa) * wi / n_win
                    pw = uv2xz(wu_pos, vc + sgn_o * hw)
                    pwa = uv2xz(wu_pos - 0.10, vc + sgn_o * hw); pwb = uv2xz(wu_pos + 0.10, vc + sgn_o * hw)
                    emit_quad_w(sc, [(pwa[0], yb + 1.90, pwa[1]), (pwb[0], yb + 1.90, pwb[1]), (pwb[0], yb + 2.78, pwb[1]), (pwa[0], yb + 2.78, pwa[1])], "KB_RegioSilverDE", out_w=out, uv_m=1.8)
                # door leaves near one end of each segment
                d_u0 = sa + 0.7; d_u1 = sa + 1.85
                da, db = uv2xz(d_u0, vc + sgn_o * hw), uv2xz(d_u1, vc + sgn_o * hw)
                emit_quad_w(sc, [(da[0], yb + 0.42, da[1]), (db[0], yb + 0.42, db[1]), (db[0], yb + 2.82, db[1]), (da[0], yb + 2.82, da[1])], "KB_RegioGreenDE", out_w=out, uv_m=2.0)
                dad_mid = uv2xz(0.5 * (d_u0 + d_u1), vc + sgn_o * hw)
                emit_box_w(sc, dad_mid[0] - 0.05, dad_mid[0] + 0.05, yb + 0.42, yb + 2.82, dad_mid[1] - 0.08, dad_mid[1] + 0.08, "KB_RegioYellowDE", uv_m=1.2, skip_bottom=True)
                # underframe dark skirt 0.16..0.38
                emit_quad_w(sc, [(a[0], yb + 0.16, a[1]), (b[0], yb + 0.16, b[1]), (b[0], yb + 0.38, b[1]), (a[0], yb + 0.38, a[1])], "KB_DarkSteelDE", out_w=out, uv_m=2.0)
            # roof cap silver-grey + equipment pods
            emit_quad_w(sc, [(p[0], yb + 3.28, p[1]) for p in (c0, c1, c2, c3)], "KB_RoofGreyDE", out_w=(0, 1, 0), uv_m=3.0)
            for (ru_a, ru_b) in ((sa + 1.8, sa + 4.2), (sb - 4.2, sb - 1.8)):
                if ru_b > ru_a:
                    r0 = uv2xz(ru_a, vc - 0.85); r1 = uv2xz(ru_b, vc - 0.85); r2 = uv2xz(ru_b, vc + 0.85); r3 = uv2xz(ru_a, vc + 0.85)
                    # low roof unit
                    emit_quad_w(sc, [(r0[0], yb + 3.28, r0[1]), (r3[0], yb + 3.28, r3[1]), (r3[0], yb + 3.58, r3[1]), (r0[0], yb + 3.58, r0[1])], "KB_HVACGreyDE", out_w=(-VX, 0, -VZ), uv_m=2.0)
                    emit_quad_w(sc, [(r1[0], yb + 3.28, r1[1]), (r2[0], yb + 3.28, r2[1]), (r2[0], yb + 3.58, r2[1]), (r1[0], yb + 3.58, r1[1])], "KB_HVACGreyDE", out_w=(VX, 0, VZ), uv_m=2.0)
                    emit_quad_w(sc, [(r0[0], yb + 3.58, r0[1]), (r1[0], yb + 3.58, r1[1]), (r2[0], yb + 3.58, r2[1]), (r3[0], yb + 3.58, r3[1])], "KB_HVACGreyDE", out_w=(0, 1, 0), uv_m=2.0)
        # articulation bellows between cars (dark recessed connectors)
        for jc_u in (u0 + L_tot * 0.325, u0 + L_tot * 0.675):
            j0 = uv2xz(jc_u - 0.45, vc - hw + 0.12); j1 = uv2xz(jc_u + 0.45, vc - hw + 0.12)
            j2 = uv2xz(jc_u + 0.45, vc + hw - 0.12); j3 = uv2xz(jc_u - 0.45, vc + hw - 0.12)
            for (a, b, out) in ((j0, j1, (-VX, 0, -VZ)), (j2, j3, (VX, 0, VZ))):
                emit_quad_w(sc, [(a[0], yb + 0.30, a[1]), (b[0], yb + 0.30, b[1]), (b[0], yb + 3.18, b[1]), (a[0], yb + 3.18, a[1])], "KB_DarkSteelDE", out_w=out, uv_m=1.8)
            emit_quad_w(sc, [(p[0], yb + 3.18, p[1]) for p in (j0, j1, j2, j3)], "KB_DarkSteelDE", out_w=(0, 1, 0), uv_m=1.8)
        # sloped aerodynamic front & rear cab noses (bright green/yellow + large windshield)
        for (u_end_cab, out_u, dir_u) in ((u0, (-UX, 0.2, -UZ), 1.0), (u1, (UX, 0.2, UZ), -1.0)):
            f0 = uv2xz(u_end_cab, vc - hw); f1 = uv2xz(u_end_cab, vc + hw)
            f2 = uv2xz(u_end_cab + dir_u * 0.35, vc + hw - 0.12); f3 = uv2xz(u_end_cab + dir_u * 0.35, vc - hw + 0.12)
            emit_quad_w(sc, [(f0[0], yb + 0.38, f0[1]), (f1[0], yb + 0.38, f1[1]), (f1[0], yb + 1.55, f1[1]), (f0[0], yb + 1.55, f0[1])], "KB_RegioGreenDE", out_w=out_u, uv_m=2.2)
            emit_quad_w(sc, [(f0[0], yb + 1.55, f0[1]), (f1[0], yb + 1.55, f1[1]), (f1[0], yb + 1.90, f1[1]), (f0[0], yb + 1.90, f0[1])], "KB_RegioYellowDE", out_w=out_u, uv_m=2.2)
            emit_quad_w(sc, [(f0[0], yb + 1.90, f0[1]), (f1[0], yb + 1.90, f1[1]), (f1[0], yb + 2.95, f1[1]), (f0[0], yb + 2.95, f0[1])], "KB_RegioWindowDE", out_w=out_u, uv_m=2.2)
            emit_quad_w(sc, [(f0[0], yb + 2.95, f0[1]), (f1[0], yb + 2.95, f1[1]), (f1[0], yb + 3.25, f1[1]), (f0[0], yb + 3.25, f0[1])], "KB_RegioSilverDE", out_w=out_u, uv_m=2.2)
            # sloped roof cab nose cap
            emit_quad_w(sc, [(f3[0], yb + 3.25, f3[1]), (f2[0], yb + 3.25, f2[1]), (f1[0], yb + 3.25, f1[1]), (f0[0], yb + 3.25, f0[1])], "KB_RoofGreyDE", out_w=(0, 1, 0), uv_m=2.5)
            # headlights
            for sgn_l in (-0.72, 0.72):
                hl = uv2xz(u_end_cab + dir_u * 0.03, vc + sgn_l)
                emit_box_w(sc, hl[0] - 0.08, hl[0] + 0.08, yb + 1.05, yb + 1.28, hl[1] - 0.14, hl[1] + 0.14, "KB_WarmLightDE", uv_m=1.0, skip_bottom=True)
        # roof pantograph (single-arm) rising to the RegioTram catenary at yb+5.30
        pu = u_mid
        ppx, ppz = uv2xz(pu, vc)
        emit_cyl_w(sc, (ppx, yb + 3.28, ppz), (ppx, yb + 4.28, ppz), 0.055, 0.05, "KB_DarkSteelDE", segs=5)
        for sgn_p in (-1.0, 1.0):
            ap0 = uv2xz(pu + sgn_p * 1.25, vc)
            emit_cyl_w(sc, (ppx, yb + 4.28, ppz), (ap0[0], yb + 5.18, ap0[1]), 0.038, 0.032, "KB_DarkSteelDE", segs=4)
        hw_pa = uv2xz(pu, vc - 0.95); hw_pb = uv2xz(pu, vc + 0.95)
        emit_cyl_w(sc, (hw_pa[0], yb + 5.24, hw_pa[1]), (hw_pb[0], yb + 5.24, hw_pb[1]), 0.04, 0.04, "KB_CatenaryWireDE", segs=4)
        # NVV side fleet sign strip on middle car (TWO faces offset +/-30 mm, each mapped upright/unmirrored for its own side)
        for sf_s in (1.0, -1.0):
            v_face = vc + sf_s * (hw + 0.03)
            n0 = uv2xz(u_mid - 2.6, v_face); n1 = uv2xz(u_mid + 2.6, v_face)
            nm_p0 = (n0[0], yb + 2.82, n0[1]); nm_p1 = (n1[0], yb + 2.82, n1[1])
            nm_p2 = (n1[0], yb + 3.24, n1[1]); nm_p3 = (n0[0], yb + 3.24, n0[1])
            emit_tex_quad_w(sc, [nm_p0, nm_p1, nm_p2, nm_p3], "kb_sign_nvv", (VX * sf_s, 0, VZ * sf_s))

    # Parked trains cleanly OFF asphalt crossings:
    # - Kassel RegioTram (silver/green/yellow) on RegioTram track v=2.20 beside P6A/P78
    emit_regiotram(-212.0, -174.0, 2.20)
    # - second RegioTram on track v=0.90 deeper under arch
    emit_regiotram(-166.0, -130.0, 0.90)
    # - DB BR642 Desiro RB4 "Korbach Hbf" on adjacent track v=21.50 right beside camera commons_01 (u=-185, v=20.4)
    emit_train(-250.0, -208.0, 21.5, detail_bogies=True)
    # - DB BR642 Desiro RB39 at platform beside camera commons_07 (u=-138, v=42.5)
    emit_train(-198.0, -153.0, 42.5, detail_bogies=True)
    # - DB Desiro on mainline track v=-7.45 (east of road crossing)
    emit_train(-213.0, -173.0, -7.45)
    # - DB Desiro on track v=59.70 between P1112 and P1314
    emit_train(-224.0, -150.0, 59.7)

    # =====================================================================
    # G. Station core masks (hide the giant baked FSB xdKB slab over the entire yard/platforms)
    # =====================================================================
    # Core yard footprint x 5906..6126, z -7478..-7315.5 (hero south wing & arch north edge handled by hero/plaza masks)
    add_kb_mask(sc, 5906.0, 6126.0, -7478.0, -7315.6)
    # east arch/yard strip x 6090..6126, z -7315.6..-7306.5 (arch base slab xdKS / xdKR area west of hero)
    add_kb_mask(sc, 5906.0, 6090.0, -7315.6, -7306.8)

    out_glb = os.path.join(GLB_DIR, name + ".glb")
    manifest = os.path.join(BUILD_DIR, f"manifest_{name}.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=3.26, out_manifest_json=manifest, raise_on_fail=False)
    _augment_manifest(manifest, sc, rep)
    if ok:
        # Cycle 4: ALL architectural surfaces strictly non-emissive PBR (kb_wood_glow, ribs, steel,
        # platform pavers, tactile/safety strips and trains all have emissiveFactor [0,0,0]).
        # Self-luminous surfaces are ONLY real luminaires / roof skylight glazing:
        #   KB_WarmLightDE  = recessed LED strip fixtures & lamp heads
        #   KB_SkyGlassDE   = translucent glass roof lights letting daylight into the vault
        patch_glb_emissive(out_glb, {
            "KB_WarmLightDE": (4.0, 3.2, 1.5),
            "kb_sign_rb642": (7.5, 5.6, 1.4),
        }, emissive_tex_names=("kb_sign_rb642",))
    print(f"[RAIL] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}")
    return ok, rep




def _augment_manifest(manifest, scene, rep):
    try:
        with open(manifest, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["kb_masks"] = list(getattr(scene, "_kb_masks", []))
        with open(manifest, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=True)
    except Exception as exc:
        print("  [manifest augment failed]:", exc)


# ---------------------------------------------------------------------------
# 8. LOD2 DISTRICT BLOCKS (West / East / East-South)
# ---------------------------------------------------------------------------

def _load_lod2():
    p = os.path.join(SECTOR_DIR, "refs", "lod2_ground_truth.json")
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)["buildings"]


def _poly_area_xz(pts):
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, z0 = pts[i]; x1, z1 = pts[(i + 1) % n]
        s += x0 * z1 - x1 * z0
    return abs(s) * 0.5


def _simplify_hull(pts, tol=1.2):
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 3 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < tol:
        out.pop()
    changed = True
    while changed and len(out) > 4:
        changed = False
        n = len(out)
        for i in range(n):
            a = out[(i - 1) % n]; b = out[i]; c = out[(i + 1) % n]
            cross = abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
            base = math.hypot(c[0] - a[0], c[1] - a[1]) + 1e-9
            if cross / base < 0.55:
                out.pop(i)
                changed = True
                break
    return out


def _obb_of_hull(pts):
    best = None
    n = len(pts)
    for i in range(n):
        ax, az = pts[i]; bx, bz = pts[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 0.5:
            continue
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        us = [p[0] * ux + p[1] * uz for p in pts]
        vs = [p[0] * vx + p[1] * vz for p in pts]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        area = (u1 - u0) * (v1 - v0)
        if best is None or area < best[0]:
            corners = []
            for (u, v) in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                corners.append((u * ux + v * vx, u * uz + v * vz))
            best = (area, corners)
    return best


def _asphalt_free(scene, poly):
    fsb = scene.fsb
    n = len(poly)
    for i in range(n):
        x0, z0 = poly[i]; x1, z1 = poly[(i + 1) % n]
        L = math.hypot(x1 - x0, z1 - z0)
        steps = max(1, int(L / 1.5))
        for k in range(steps + 1):
            t = k / steps
            wx = x0 + (x1 - x0) * t; wz = z0 + (z1 - z0) * t
            if fsb.has_asphalt_pad(wx, wz, pad=0.25):
                return False
    cx = sum(p[0] for p in poly) / n; cz = sum(p[1] for p in poly) / n
    xs = [p[0] for p in poly]; zs = [p[1] for p in poly]
    for i in range(3):
        for j in range(3):
            wx = min(xs) + (max(xs) - min(xs)) * (i + 0.5) / 3.0
            wz = min(zs) + (max(zs) - min(zs)) * (j + 0.5) / 3.0
            if fsb.has_asphalt_pad(wx, wz, pad=0.15):
                return False
    return True


WALL_MATS = ["plaster_cream_de", "plaster_warm_de", "plaster_grey_de", "brick_sand_de", "brick_red_de", "stone_wall_de", "plaster_cream_de", "concrete_conc"]
ROOF_MATS = ["roof_clay_de", "roof_slate_de", "roof_clay_de", "roof_metal_de"]
SHOP_NAMES = ["BAECKEREI", "APOTHEKE", "HOTEL", "CAFE", "REISEBUERO", "KIOSK", "BLUMEN", "OPTIK", "FUSSPFLEGE", "DROGERIE", "RESTAURANT", "FRISEUR"]
AWNING_MATS = ["KB_AwningGreenDE", "KB_AwningRedDE", "KB_AwningBlueDE"]
# Cycle 3: recover previously skipped SE/East LoD2 blocks (OBB bloat or center-outside-sector filter)
RECOVER_IDS = {"xdFE", "xdDR", "xdE6", "xdBb", "xdBe", "xdCl", "xdBf", "xdE1", "xdFC", "xdFJ", "xdFM", "xdBk", "xdBj"}


def _face_axes(p0, p1):
    """Edge p0->p1 of a CCW (signed area > 0 in x/z) building polygon: returns L, unit tangent
    (ux,uz) and the OUTWARD unit normal (nx,nz) = (uz,-ux)."""
    dx = p1[0] - p0[0]; dz = p1[1] - p0[1]
    L = math.hypot(dx, dz) or 1.0
    ux, uz = dx / L, dz / L
    nx, nz = uz, -ux
    return L, ux, uz, nx, nz


def _fpt(p0, ux, uz, nx, nz, u, y, d):
    return (p0[0] + ux * u + nx * d, y, p0[1] + uz * u + nz * d)


def emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0, u1, y0, y1, d0, d1, mat):
    a = _fpt(p0, ux, uz, nx, nz, u0, y0, d1)
    b = _fpt(p0, ux, uz, nx, nz, u1, y0, d1)
    c = _fpt(p0, ux, uz, nx, nz, u1, y1, d1)
    d = _fpt(p0, ux, uz, nx, nz, u0, y1, d1)
    out = (nx, 0.0, nz)
    emit_quad_w(sc, [a, b, c, d], mat, out_w=out, uv_m=1.0)
    if u1 - u0 > 0.25:
        a0 = _fpt(p0, ux, uz, nx, nz, u0, y1, d0); b0 = _fpt(p0, ux, uz, nx, nz, u1, y1, d0)
        emit_quad_w(sc, [a0, b0, c, d], mat, out_w=(0, 1, 0), uv_m=1.0)
        a0b = _fpt(p0, ux, uz, nx, nz, u0, y0, d0); b0b = _fpt(p0, ux, uz, nx, nz, u1, y0, d0)
        emit_quad_w(sc, [a0b, b0b, b, a], mat, out_w=(0, -1, 0), uv_m=1.0)
        a_l = _fpt(p0, ux, uz, nx, nz, u0, y0, d0); d_l = _fpt(p0, ux, uz, nx, nz, u0, y1, d0)
        emit_quad_w(sc, [a_l, d_l, d, a], mat, out_w=(-ux, 0, -uz), uv_m=1.0)
        b_r = _fpt(p0, ux, uz, nx, nz, u1, y0, d0); c_r = _fpt(p0, ux, uz, nx, nz, u1, y1, d0)
        emit_quad_w(sc, [b_r, c_r, c, b], mat, out_w=(ux, 0, uz), uv_m=1.0)


def _bar_front_w(sc, p0, ux, uz, nx, nz, u0, u1, y0, y1, d, mat, uv_m=1.0):
    """Single outward-facing bar quad (cheap 2-tri frame member)."""
    a = _fpt(p0, ux, uz, nx, nz, u0, y0, d)
    b = _fpt(p0, ux, uz, nx, nz, u1, y0, d)
    c = _fpt(p0, ux, uz, nx, nz, u1, y1, d)
    e = _fpt(p0, ux, uz, nx, nz, u0, y1, d)
    emit_quad_w(sc, [a, b, c, e], mat, out_w=(nx, 0, nz), uv_m=uv_m)


def _bar_lite_w(sc, p0, ux, uz, nx, nz, u0, u1, y0, y1, d0, d1, mat, front=True, top=False, side=''):
    """Low-vertex bar: only visible outer faces (front/top/one side) -> 1-3 quads (4-12 verts)
    instead of 5 quads.  Keeps crisp 3D shading while freeing significant GLB budget."""
    if front:
        a = _fpt(p0, ux, uz, nx, nz, u0, y0, d1); b = _fpt(p0, ux, uz, nx, nz, u1, y0, d1)
        c = _fpt(p0, ux, uz, nx, nz, u1, y1, d1); d = _fpt(p0, ux, uz, nx, nz, u0, y1, d1)
        emit_quad_w(sc, [a, b, c, d], mat, out_w=(nx, 0.0, nz), uv_m=1.0)
    if top:
        a0 = _fpt(p0, ux, uz, nx, nz, u0, y1, d0); b0 = _fpt(p0, ux, uz, nx, nz, u1, y1, d0)
        c1 = _fpt(p0, ux, uz, nx, nz, u1, y1, d1); d1p = _fpt(p0, ux, uz, nx, nz, u0, y1, d1)
        emit_quad_w(sc, [a0, b0, c1, d1p], mat, out_w=(0, 1, 0), uv_m=1.0)
    if side == 'u0':
        a = _fpt(p0, ux, uz, nx, nz, u0, y0, d0); d = _fpt(p0, ux, uz, nx, nz, u0, y1, d0)
        c = _fpt(p0, ux, uz, nx, nz, u0, y1, d1); b = _fpt(p0, ux, uz, nx, nz, u0, y0, d1)
        emit_quad_w(sc, [a, d, c, b], mat, out_w=(-ux, 0, -uz), uv_m=1.0)
    elif side == 'u1':
        a = _fpt(p0, ux, uz, nx, nz, u1, y0, d0); d = _fpt(p0, ux, uz, nx, nz, u1, y1, d0)
        c = _fpt(p0, ux, uz, nx, nz, u1, y1, d1); b = _fpt(p0, ux, uz, nx, nz, u1, y0, d1)
        emit_quad_w(sc, [a, d, c, b], mat, out_w=(ux, 0, uz), uv_m=1.0)


def _win_fp_real(sc, p0, ux, uz, nx, nz, u0, u1, y0, y1, frame_mat="WhiteFrameDE", glass_mat="THA7WindowAtlasDE",
                 mullions=1, sill=True, uv_rect=(0.05, 0.05, 0.45, 0.95), balcony=False):
    """Facade window on arbitrary edge: glass proud of wall + frame bars + sill + optional Juliet balcony."""
    g0 = _fpt(p0, ux, uz, nx, nz, u0, y0, 0.045)
    g1 = _fpt(p0, ux, uz, nx, nz, u1, y0, 0.045)
    g2 = _fpt(p0, ux, uz, nx, nz, u1, y1, 0.045)
    g3 = _fpt(p0, ux, uz, nx, nz, u0, y1, 0.045)
    emit_quad_w(sc, [g0, g1, g2, g3], glass_mat, out_w=(nx, 0, nz), uvs=[uv_rect[0:2], (uv_rect[2], uv_rect[1]), (uv_rect[2], uv_rect[3]), (uv_rect[0], uv_rect[3])])
    _bar_front_w(sc, p0, ux, uz, nx, nz, u0 - 0.06, u0 + 0.07, y0, y1, 0.11, frame_mat)
    _bar_front_w(sc, p0, ux, uz, nx, nz, u1 - 0.07, u1 + 0.06, y0, y1, 0.11, frame_mat)
    _bar_front_w(sc, p0, ux, uz, nx, nz, u0 - 0.06, u1 + 0.06, y1 - 0.07, y1 + 0.05, 0.11, frame_mat)
    _bar_front_w(sc, p0, ux, uz, nx, nz, u0 - 0.06, u1 + 0.06, y0 - 0.03, y0 + 0.07, 0.11, frame_mat)
    for m in range(mullions):
        um = u0 + (u1 - u0) * (m + 1) / (mullions + 1)
        _bar_front_w(sc, p0, ux, uz, nx, nz, um - 0.035, um + 0.035, y0, y1, 0.105, frame_mat)
    if sill:
        _bar_lite_w(sc, p0, ux, uz, nx, nz, u0 - 0.14, u1 + 0.14, y0 - 0.11, y0 + 0.01, 0.0, 0.22, frame_mat, front=True, top=True)
    if balcony:
        _bar_lite_w(sc, p0, ux, uz, nx, nz, u0 - 0.25, u1 + 0.25, y0 - 0.18, y0 - 0.05, 0.0, 0.65, "concrete_conc", front=True, top=True)
        _bar_lite_w(sc, p0, ux, uz, nx, nz, u0 - 0.25, u1 + 0.25, y0 + 0.72, y0 + 0.80, 0.55, 0.62, "DarkMetalFrameDE", front=True, top=False)
        _bar_lite_w(sc, p0, ux, uz, nx, nz, u0 - 0.25, u0 - 0.18, y0, y0 + 0.74, 0.55, 0.62, "DarkMetalFrameDE", front=True, top=False)
        _bar_lite_w(sc, p0, ux, uz, nx, nz, u1 + 0.18, u1 + 0.25, y0, y0 + 0.74, 0.55, 0.62, "DarkMetalFrameDE", front=True, top=False)
        for bi3 in range(1, 4):
            ub2 = u0 + (u1 - u0) * bi3 / 4.0
            _bar_lite_w(sc, p0, ux, uz, nx, nz, ub2 - 0.02, ub2 + 0.02, y0, y0 + 0.78, 0.55, 0.60, "DarkMetalFrameDE", front=True, top=False)


def _add_lod2_building(sc, bldg, rng, allow_pitched=True):
    hull = bldg.get("convex_hull_world") or []
    if len(hull) < 3:
        return False
    bid4 = bldg["id"][-4:]
    area = float(bldg["footprint_area_m2"])
    h = float(bldg["height_above_ground_m"])
    allow_small = bid4 in RECOVER_IDS
    if area < (15.0 if allow_small else 55.0):
        return False
    hull_pts = [(float(p[0]), float(p[1])) for p in hull]
    obb = _obb_of_hull(hull_pts)

    def _prep_poly(raw_poly):
        p = clip_poly_rect_xz(raw_poly, SX0, SX1, SZ0, SZ1)
        if len(p) < 3:
            return None
        clean = []
        for pt in p:
            if not clean or math.hypot(pt[0] - clean[-1][0], pt[1] - clean[-1][1]) > 0.5:
                clean.append((float(pt[0]), float(pt[1])))
        if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 0.5:
            clean.pop()
        if len(clean) < 3:
            return None
        min_area = 20.0 if allow_small else 34.0
        if _poly_area_xz(clean) < min_area:
            return None
        if not _asphalt_free(sc, clean):
            return None
        sa = 0.0
        for i in range(len(clean)):
            x0, z0 = clean[i]; x1, z1 = clean[(i + 1) % len(clean)]
            sa += x0 * z1 - x1 * z0
        if sa < 0:
            clean = list(reversed(clean))
        return clean

    # Try OBB rectangle for clean gable roofs, else/fallback to hull polygon (fixes OBB bloat over asphalt)
    poly = None
    use_pitched = False
    if obb is not None:
        obb_area, corners = obb
        rect_ratio = area / max(1.0, obb_area)
        if rect_ratio >= 0.68 and allow_pitched:
            cand = _prep_poly(corners)
            if cand is not None:
                poly = cand
                use_pitched = True
    if poly is None:
        poly = _prep_poly(_simplify_hull(hull_pts))
    if poly is None and allow_small and obb is not None:
        poly = _prep_poly(obb[1])
    if poly is None:
        return False
    n_edges = len(poly)

    wall_mat = rng.choice(WALL_MATS)
    roof_mat = rng.choice(ROOF_MATS)
    modern = (h >= 21.0) or (wall_mat == "concrete_conc") or (h / 3.1 >= 7.2)
    # Named landmark special-casing
    is_reiss = (bid4 == "xdDD")
    is_bank = (bid4 in ("xdJF", "xdxF"))
    if is_reiss:
        wall_mat = "stone_wall_de"
        modern = True
        roof_mat = "roof_metal_de"
    if bid4 == "xdFE":
        # 40.3 m East high-rise tower: modern glass/concrete tower with blue-dark curtain wall
        wall_mat = "plaster_grey_de"
        modern = True
        roof_mat = "roof_metal_de"
    if bid4 == "xdDR":
        # Large SE retail/warehouse hall: clean metal roof
        wall_mat = "brick_sand_de"
        modern = False
        roof_mat = "roof_metal_de"
    if n_edges == 4 and h <= 19.5 and use_pitched and not modern:
        roof_style = "gable" if rng.random() < 0.70 else "hip"
        L0 = math.hypot(poly[1][0] - poly[0][0], poly[1][1] - poly[0][1])
        L1 = math.hypot(poly[2][0] - poly[1][0], poly[2][1] - poly[1][1])
        short_span = min(L0, L1)
        roof_h = min(3.6, max(1.7, short_span * 0.31)) if roof_style == "gable" else min(3.3, max(1.5, short_span * 0.28))
    else:
        roof_style = "flat"
        roof_h = 0.60
        if modern:
            if rng.random() < 0.55 and not is_reiss:
                wall_mat = rng.choice(["plaster_grey_de", "concrete_conc", "plaster_cream_de"])
            roof_mat = "roof_metal_de" if not is_reiss else "roof_metal_de"

    plinth_h = 0.55
    target_wall = max(3.0, h - roof_h - plinth_h)
    floors = max(1, int(round(target_wall / 3.05)))
    floors = min(floors, 12)
    floor_h = max(2.6, min(4.1, target_wall / floors))

    gmin = min(sc.fsb.hgt_at(p[0], p[1]) for p in poly)
    cx = sum(p[0] for p in poly) / n_edges
    cz = sum(p[1] for p in poly) / n_edges
    for i in range(n_edges):
        a, b = poly[i], poly[(i + 1) % n_edges]
        gmin = min(gmin, sc.fsb.hgt_at(0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])))
    gmin = min(gmin, sc.fsb.hgt_at(cx, cz))
    y_base = gmin - 1.8
    plinth_top = gmin + plinth_h
    eave = plinth_top + floors * floor_h

    # plinth + wall shell
    plinth_mat = "plinth_dark_de" if wall_mat.startswith("plaster") else "concrete_conc"
    emit_prism_w(sc, poly, y_base, plinth_top + 0.06, plinth_mat, mat_top=None, uv_m=2.6)
    emit_prism_w(sc, poly, plinth_top, eave, wall_mat, mat_top=None, uv_m=3.2)
    # cornice band just under eave (proud 0.22)
    for i in range(n_edges):
        p0 = poly[i]; p1 = poly[(i + 1) % n_edges]
        L, ux, uz, nx, nz = _face_axes(p0, p1)
        if L > 1.5:
            _bar_lite_w(sc, p0, ux, uz, nx, nz, 0.0, L, eave - 0.32, eave, 0.0, 0.24, "KB_SignWhiteDE" if not modern else "KB_RoofGreyDE", front=True, top=True)
            # plinth string course
            _bar_lite_w(sc, p0, ux, uz, nx, nz, 0.0, L, plinth_top - 0.08, plinth_top + 0.10, 0.0, 0.12, "KB_StoneDarkDE", front=True, top=True)

    # roof + roof clutter
    if roof_style == "flat":
        # parapet wall
        emit_prism_w(sc, poly, eave, eave + 0.62, wall_mat, mat_top=None, uv_m=3.0)
        # parapet coping edge
        for i in range(n_edges):
            p0 = poly[i]; p1 = poly[(i + 1) % n_edges]
            L, ux, uz, nx, nz = _face_axes(p0, p1)
            if L > 1.5:
                _bar_lite_w(sc, p0, ux, uz, nx, nz, 0.0, L, eave + 0.58, eave + 0.72, -0.10, 0.16, "KB_RoofGreyDE", front=True, top=True)
        # inset roof deck
        inset = min(0.85, 0.12 * min(max(p[0] for p in poly) - min(p[0] for p in poly),
                                     max(p[1] for p in poly) - min(p[1] for p in poly)))
        deck_poly = []
        for i in range(n_edges):
            p_prev = poly[(i - 1) % n_edges]; p_cur = poly[i]; p_next = poly[(i + 1) % n_edges]
            Lp, ux1, uz1, nx1, nz1 = _face_axes(p_prev, p_cur)
            _, ux2, uz2, nx2, nz2 = _face_axes(p_cur, p_next)
            deck_poly.append((p_cur[0] - nx1 * inset - nx2 * inset, p_cur[1] - nz1 * inset - nz2 * inset))
        if len(deck_poly) >= 3:
            dcx = sum(p[0] for p in deck_poly) / len(deck_poly); dcz = sum(p[1] for p in deck_poly) / len(deck_poly)
            for i in range(len(deck_poly)):
                p0 = deck_poly[i]; p1 = deck_poly[(i + 1) % len(deck_poly)]
                emit_tri_w(sc, [(dcx, eave + 0.34, dcz), (p0[0], eave + 0.34, p0[1]), (p1[0], eave + 0.34, p1[1])],
                           roof_mat if modern else "concrete_conc", out_w=(0, 1, 0), uvs=[(0, 0), (2, 0), (1, 2)])
        # rooftop HVAC / stair penthouse / skylights
        if area > 90:
            sq = math.sqrt(area)
            bw = min(4.8, 0.26 * sq); bd = min(3.4, 0.20 * sq)
            offx = rng.uniform(-0.16, 0.16) * (max(p[0] for p in poly) - min(p[0] for p in poly))
            offz = rng.uniform(-0.16, 0.16) * (max(p[1] for p in poly) - min(p[1] for p in poly))
            emit_box_w(sc, cx + offx - bw * 0.5, cx + offx + bw * 0.5, eave + 0.34, eave + 2.05, cz + offz - bd * 0.5, cz + offz + bd * 0.5,
                       "KB_HVACGreyDE", uv_m=2.4, skip_bottom=True)
            emit_box_w(sc, cx + offx - bw * 0.26, cx + offx + bw * 0.26, eave + 2.05, eave + 2.22, cz + offz - bd * 0.26, cz + offz + bd * 0.26,
                       "KB_DarkSteelDE", uv_m=1.5, skip_bottom=True)
        if area > 240 and not is_reiss:
            # second smaller unit + skylight strip
            ox2 = rng.uniform(-0.25, 0.25) * (max(p[0] for p in poly) - min(p[0] for p in poly))
            oz2 = rng.uniform(-0.25, 0.25) * (max(p[1] for p in poly) - min(p[1] for p in poly))
            emit_box_w(sc, cx + ox2 - 1.4, cx + ox2 + 1.4, eave + 0.34, eave + 1.35, cz + oz2 - 1.1, cz + oz2 + 1.1,
                       "KB_HVACGreyDE", uv_m=2.0, skip_bottom=True)
        if is_reiss:
            # Hotel Reiss rooftop: large dark sign frames on both street faces + roof mast
            for i in range(n_edges):
                p0 = poly[i]; p1 = poly[(i + 1) % n_edges]
                L, ux, uz, nx, nz = _face_axes(p0, p1)
                if L < 14.0:
                    continue
                uc = L * 0.5
                # sign box proud on facade top (2.6 m tall band)
                sw = min(9.0, L * 0.42)
                s0 = uc - sw * 0.5; s1 = uc + sw * 0.5
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, s0 - 0.28, s1 + 0.28, eave - 2.85, eave + 0.62, 0.0, 0.38, "KB_DarkSteelDE")
                q0 = _fpt(p0, ux, uz, nx, nz, s0, eave - 2.60, 0.40)
                q1 = _fpt(p0, ux, uz, nx, nz, s1, eave - 2.60, 0.40)
                q2 = _fpt(p0, ux, uz, nx, nz, s1, eave + 0.38, 0.40)
                q3 = _fpt(p0, ux, uz, nx, nz, s0, eave + 0.38, 0.40)
                emit_tex_quad_w(sc, [q0, q1, q2, q3], "kb_sign_reis", (nx, 0, nz))
            # roof mast
            emit_cyl_w(sc, (cx, eave + 0.62, cz), (cx, eave + 5.4, cz), 0.11, 0.05, "KB_DarkSteelDE", segs=6)
        if bid4 == "xdDT":
            # BAHNHOFVIERTEL welcome sign on WH22 low building near plaza
            for i in range(n_edges):
                p0 = poly[i]; p1 = poly[(i + 1) % n_edges]
                L, ux, uz, nx, nz = _face_axes(p0, p1)
                if L < 12.0:
                    continue
                uc = L * 0.5; sw = min(7.5, L * 0.5)
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, uc - sw * 0.5 - 0.2, uc + sw * 0.5 + 0.2, plinth_top + 2.95, plinth_top + 3.85, 0.0, 0.22, "KB_DarkSteelDE")
                q0 = _fpt(p0, ux, uz, nx, nz, uc - sw * 0.5, plinth_top + 3.05, 0.24)
                q1 = _fpt(p0, ux, uz, nx, nz, uc + sw * 0.5, plinth_top + 3.05, 0.24)
                q2 = _fpt(p0, ux, uz, nx, nz, uc + sw * 0.5, plinth_top + 3.75, 0.24)
                q3 = _fpt(p0, ux, uz, nx, nz, uc - sw * 0.5, plinth_top + 3.75, 0.24)
                emit_tex_quad_w(sc, [q0, q1, q2, q3], "kb_sign_viertel", (nx, 0, nz))
                break
    else:
        L0 = math.hypot(poly[1][0] - poly[0][0], poly[1][1] - poly[0][1])
        L1 = math.hypot(poly[2][0] - poly[1][0], poly[2][1] - poly[1][1])
        over = 0.34
        ev = []
        for i in range(4):
            p_prev = poly[(i - 1) % 4]; p_cur = poly[i]; p_next = poly[(i + 1) % 4]
            _, ux1, uz1, nx1, nz1 = _face_axes(p_prev, p_cur)
            _, ux2, uz2, nx2, nz2 = _face_axes(p_cur, p_next)
            ev.append((p_cur[0] + nx1 * over + nx2 * over, p_cur[1] + nz1 * over + nz2 * over))
        zr = eave + roof_h
        if L0 >= L1:
            r0 = ((ev[0][0] + ev[3][0]) * 0.5, (ev[0][1] + ev[3][1]) * 0.5)
            r1 = ((ev[1][0] + ev[2][0]) * 0.5, (ev[1][1] + ev[2][1]) * 0.5)
            if roof_style == "hip":
                rx = r1[0] - r0[0]; rz = r1[1] - r0[1]
                r0h = (r0[0] + rx * 0.22, r0[1] + rz * 0.22); r1h = (r1[0] - rx * 0.22, r1[1] - rz * 0.22)
                emit_quad_w(sc, [(ev[0][0], eave, ev[0][1]), (ev[1][0], eave, ev[1][1]), (r1h[0], zr, r1h[1]), (r0h[0], zr, r0h[1])], roof_mat, out_w=(0, 1, 0), uv_m=2.8)
                emit_quad_w(sc, [(ev[2][0], eave, ev[2][1]), (ev[3][0], eave, ev[3][1]), (r0h[0], zr, r0h[1]), (r1h[0], zr, r1h[1])], roof_mat, out_w=(0, 1, 0), uv_m=2.8)
                emit_tri_w(sc, [(ev[3][0], eave, ev[3][1]), (ev[0][0], eave, ev[0][1]), (r0h[0], zr, r0h[1])], roof_mat, out_w=(-1 if ev[3][0] < ev[0][0] else 1, 0.5, 0))
                emit_tri_w(sc, [(ev[1][0], eave, ev[1][1]), (ev[2][0], eave, ev[2][1]), (r1h[0], zr, r1h[1])], roof_mat, out_w=(1 if ev[2][0] > ev[1][0] else -1, 0.5, 0))
            else:
                emit_quad_w(sc, [(ev[0][0], eave, ev[0][1]), (ev[1][0], eave, ev[1][1]), (r1[0], zr, r1[1]), (r0[0], zr, r0[1])], roof_mat, out_w=(0, 1, 0), uv_m=2.8)
                emit_quad_w(sc, [(ev[2][0], eave, ev[2][1]), (ev[3][0], eave, ev[3][1]), (r0[0], zr, r0[1]), (r1[0], zr, r1[1])], roof_mat, out_w=(0, 1, 0), uv_m=2.8)
                _, _, _, n3x, n3z = _face_axes(poly[3], poly[0])
                _, _, _, n1x, n1z = _face_axes(poly[1], poly[2])
                emit_tri_w(sc, [(poly[3][0], eave, poly[3][1]), (poly[0][0], eave, poly[0][1]), (r0[0], zr, r0[1])], wall_mat, out_w=(n3x, 0, n3z))
                emit_tri_w(sc, [(poly[1][0], eave, poly[1][1]), (poly[2][0], eave, poly[2][1]), (r1[0], zr, r1[1])], wall_mat, out_w=(n1x, 0, n1z))
                # Cycle 6: gable-end enrichment — bargeboard/fascia trim + central attic louver window on both gable ends
                if area > 55 and (not modern):
                    for (gA, gB, gR, gnx, gnz) in ((poly[3], poly[0], r0, n3x, n3z), (poly[1], poly[2], r1, n1x, n1z)):
                        gx, gz = 0.5 * (gA[0] + gB[0]), 0.5 * (gA[1] + gB[1])
                        z_mid = eave + roof_h * 0.42
                        # attic louver/window quad on the gable triangle
                        hw_a = 0.55; hh_a = 0.72
                        q0 = (gx - gnz * hw_a + gnx * 0.05, z_mid - hh_a * 0.5, gz + gnx * hw_a + gnz * 0.05)
                        q1 = (gx + gnz * hw_a + gnx * 0.05, z_mid - hh_a * 0.5, gz - gnx * hw_a + gnz * 0.05)
                        q2 = (q1[0], z_mid + hh_a * 0.5, q1[2]); q3 = (q0[0], z_mid + hh_a * 0.5, q0[2])
                        emit_quad_w(sc, [q0, q1, q2, q3], "KB_DarkSteelDE", out_w=(gnx, 0, gnz), uv_m=1.0)
                        emit_quad_w(sc, [(q0[0] + gnx * 0.03, q0[1] + 0.06, q0[2] + gnz * 0.03), (q1[0] + gnx * 0.03, q1[1] + 0.06, q1[2] + gnz * 0.03),
                                         (q2[0] + gnx * 0.03, q2[1] - 0.06, q2[2] + gnz * 0.03), (q3[0] + gnx * 0.03, q3[1] - 0.06, q3[2] + gnz * 0.03)],
                                    "KB_BlindSilverDE", out_w=(gnx, 0, gnz), uv_m=1.0)
        else:
            r0 = ((ev[0][0] + ev[1][0]) * 0.5, (ev[0][1] + ev[1][1]) * 0.5)
            r1 = ((ev[2][0] + ev[3][0]) * 0.5, (ev[2][1] + ev[3][1]) * 0.5)
            emit_quad_w(sc, [(ev[1][0], eave, ev[1][1]), (ev[2][0], eave, ev[2][1]), (r1[0], zr, r1[1]), (r0[0], zr, r0[1])], roof_mat, out_w=(0, 1, 0), uv_m=2.8)
            emit_quad_w(sc, [(ev[3][0], eave, ev[3][1]), (ev[0][0], eave, ev[0][1]), (r0[0], zr, r0[1]), (r1[0], zr, r1[1])], roof_mat, out_w=(0, 1, 0), uv_m=2.8)
            _, _, _, n0x, n0z = _face_axes(poly[0], poly[1])
            _, _, _, n2x, n2z = _face_axes(poly[2], poly[3])
            emit_tri_w(sc, [(poly[0][0], eave, poly[0][1]), (poly[1][0], eave, poly[1][1]), (r0[0], zr, r0[1])], wall_mat, out_w=(n0x, 0, n0z))
            emit_tri_w(sc, [(poly[2][0], eave, poly[2][1]), (poly[3][0], eave, poly[3][1]), (r1[0], zr, r1[1])], wall_mat, out_w=(n2x, 0, n2z))
            if area > 55 and (not modern):
                for (gA, gB, gR, gnx, gnz) in ((poly[0], poly[1], r0, n0x, n0z), (poly[2], poly[3], r1, n2x, n2z)):
                    gx, gz = 0.5 * (gA[0] + gB[0]), 0.5 * (gA[1] + gB[1])
                    z_mid = eave + roof_h * 0.42
                    hw_a = 0.55; hh_a = 0.72
                    q0 = (gx - gnz * hw_a + gnx * 0.05, z_mid - hh_a * 0.5, gz + gnx * hw_a + gnz * 0.05)
                    q1 = (gx + gnz * hw_a + gnx * 0.05, z_mid - hh_a * 0.5, gz - gnx * hw_a + gnz * 0.05)
                    q2 = (q1[0], z_mid + hh_a * 0.5, q1[2]); q3 = (q0[0], z_mid + hh_a * 0.5, q0[2])
                    emit_quad_w(sc, [q0, q1, q2, q3], "KB_DarkSteelDE", out_w=(gnx, 0, gnz), uv_m=1.0)
                    emit_quad_w(sc, [(q0[0] + gnx * 0.03, q0[1] + 0.06, q0[2] + gnz * 0.03), (q1[0] + gnx * 0.03, q1[1] + 0.06, q1[2] + gnz * 0.03),
                                     (q2[0] + gnx * 0.03, q2[1] - 0.06, q2[2] + gnz * 0.03), (q3[0] + gnx * 0.03, q3[1] - 0.06, q3[2] + gnz * 0.03)],
                                "KB_BlindSilverDE", out_w=(gnx, 0, gnz), uv_m=1.0)
        if roof_style == "gable":
            # ridge cap tube + ridge-seated brick chimneys (always on ridge -> structurally connected) + dormers + skylights
            if L0 >= L1:
                emit_cyl_w(sc, (r0[0], zr + 0.04, r0[1]), (r1[0], zr + 0.04, r1[1]), 0.16, 0.16, "KB_StoneDarkDE", segs=6)
            rdx_c = r1[0] - r0[0]; rdz_c = r1[1] - r0[1]
            t_ch = rng.uniform(0.30, 0.42)
            ch_x = r0[0] + rdx_c * t_ch; ch_z = r0[1] + rdz_c * t_ch
            emit_box_w(sc, ch_x - 0.46, ch_x + 0.46, eave + 0.05, zr + 0.75, ch_z - 0.34, ch_z + 0.34, "brick_red_de", uv_m=1.4, skip_bottom=True)
            emit_box_w(sc, ch_x - 0.58, ch_x + 0.58, zr + 0.75, zr + 0.88, ch_z - 0.46, ch_z + 0.46, "KB_StoneDarkDE", uv_m=1.2, skip_bottom=True)
            # second brick chimney on long gable roofs
            if area > 180:
                t_ch2 = rng.uniform(0.66, 0.78)
                ch2_x = r0[0] + rdx_c * t_ch2; ch2_z = r0[1] + rdz_c * t_ch2
                emit_box_w(sc, ch2_x - 0.38, ch2_x + 0.38, eave + 0.05, zr + 0.62, ch2_z - 0.28, ch2_z + 0.28, "brick_red_de", uv_m=1.4, skip_bottom=True)
                emit_box_w(sc, ch2_x - 0.48, ch2_x + 0.48, zr + 0.62, zr + 0.72, ch2_z - 0.38, ch2_z + 0.38, "KB_StoneDarkDE", uv_m=1.2, skip_bottom=True)
            # roof dormers along ridge for authentic silhouette
            if area > 150 and (L0 if L0 >= L1 else L1) > 11.0:
                n_dorm = 2 if area > 260 else 1
                rdx = r1[0] - r0[0]; rdz = r1[1] - r0[1]
                rlen = math.hypot(rdx, rdz) or 1.0
                rux, ruz = rdx / rlen, rdz / rlen
                # outward normal toward south-ish slope (positive z = south)
                rnx, rnz = -ruz, rux
                if rnz < 0:
                    rnx, rnz = -rnx, -rnz
                for di in range(n_dorm):
                    t_d = (di + 0.5) / n_dorm if n_dorm > 1 else 0.5
                    bx_d = r0[0] + rdx * t_d + rnx * 1.45
                    bz_d = r0[1] + rdz * t_d + rnz * 1.45
                    # dormer box body + pitched cap
                    hwd = 1.25; dw_along = 0.95
                    # corners oriented along ridge: front/back 2*dw_along, side 2*hwd
                    c0 = (bx_d - rux * dw_along - rnx * hwd, bz_d - ruz * dw_along - rnz * hwd)
                    c1 = (bx_d + rux * dw_along - rnx * hwd, bz_d + ruz * dw_along - rnz * hwd)
                    c2 = (bx_d + rux * dw_along + rnx * hwd, bz_d + ruz * dw_along + rnz * hwd)
                    c3 = (bx_d - rux * dw_along + rnx * hwd, bz_d - ruz * dw_along + rnz * hwd)
                    zd0 = eave + roof_h * 0.26
                    zd1 = zd0 + 1.55
                    zcap = zd1 + 0.55
                    d_poly = [c0, c1, c2, c3]
                    for ei2 in range(4):
                        qa = d_poly[ei2]; qb = d_poly[(ei2 + 1) % 4]
                        mx = 0.5 * (qa[0] + qb[0]) - bx_d; mz = 0.5 * (qa[1] + qb[1]) - bz_d
                        emit_quad_w(sc, [(qa[0], zd0, qa[1]), (qb[0], zd0, qb[1]), (qb[0], zd1, qb[1]), (qa[0], zd1, qa[1])],
                                    wall_mat, out_w=(mx, 0.0, mz), uv_m=2.6)
                    # gable cap roof facing ridge
                    cap_f0 = (bx_d + rnx * (hwd + 0.18), bz_d + rnz * (hwd + 0.18))
                    emit_quad_w(sc, [(c0[0], zd1, c0[1]), (c3[0], zd1, c3[1]), (cap_f0[0], zcap, cap_f0[1]), (cap_f0[0], zcap, cap_f0[1])], roof_mat, out_w=(rnx * 0.7, 1.0, rnz * 0.7), uv_m=2.4)
                    emit_quad_w(sc, [(c3[0], zd1, c3[1]), (c2[0], zd1, c2[1]), (cap_f0[0], zcap, cap_f0[1]), (cap_f0[0], zcap, cap_f0[1])], roof_mat, out_w=(rnx * 0.7, 1.0, rnz * 0.7), uv_m=2.4)
                    emit_quad_w(sc, [(c1[0], zd1, c1[1]), (c0[0], zd1, c0[1]), (cap_f0[0], zcap, cap_f0[1]), (cap_f0[0], zcap, cap_f0[1])], roof_mat, out_w=(rnx * 0.7, 1.0, rnz * 0.7), uv_m=2.4)
                    emit_quad_w(sc, [(c2[0], zd1, c2[1]), (c1[0], zd1, c1[1]), (cap_f0[0], zcap, cap_f0[1]), (cap_f0[0], zcap, cap_f0[1])], roof_mat, out_w=(rnx * 0.7, 1.0, rnz * 0.7), uv_m=2.4)
                    # dormer window on front face
                    gw0 = _fpt(c0, rux, ruz, rnx, rnz, 0.30, zd0 + 0.42, 0.04)
                    gw1 = _fpt(c0, rux, ruz, rnx, rnz, 2 * dw_along - 0.30, zd0 + 0.42, 0.04)
                    gw2 = _fpt(c0, rux, ruz, rnx, rnz, 2 * dw_along - 0.30, zd1 - 0.14, 0.04)
                    gw3 = _fpt(c0, rux, ruz, rnx, rnz, 0.30, zd1 - 0.14, 0.04)
                    emit_quad_w(sc, [gw0, gw1, gw2, gw3], "THA7WindowAtlasDE", out_w=(rnx, 0, rnz), uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
            if area > 260 and (L0 if L0 >= L1 else L1) > 18.0:
                # roof skylight panels on south-ish slope
                sk0 = (cx - 1.2, eave + roof_h * 0.42, cz - 1.8)
                sk1 = (cx + 1.2, eave + roof_h * 0.42, cz - 1.8)
                sk2 = (cx + 1.2, eave + roof_h * 0.62, cz + 0.4)
                sk3 = (cx - 1.2, eave + roof_h * 0.62, cz + 0.4)
                emit_quad_w(sc, [sk0, sk1, sk2, sk3], "KB_SkyGlassDE", out_w=(0, 1, 0), uv_m=2.0)

    # ---- Facade windows on ALL edges (deep frames, sills, blinds, occasional balconies/awnings) ----
    edge_info = []
    for i in range(n_edges):
        p0 = poly[i]; p1 = poly[(i + 1) % n_edges]
        L, ux, uz, nx, nz = _face_axes(p0, p1)
        edge_info.append((L, i, p0, p1, ux, uz, nx, nz))
    order = sorted(edge_info, key=lambda e: -e[0])
    detail_edges = {e[1] for e in order[:3]}

    frame_mat = "DarkMetalFrameDE" if modern else "WhiteFrameDE"
    for (L, ei, p0, p1, ux, uz, nx, nz) in edge_info:
        if L < 4.0:
            continue
        is_detail = ei in detail_edges
        bay_w_target = 3.9 if modern else 3.35
        nb = max(1, min(14, int(round(L / bay_w_target))))
        bw = L / nb
        ww = min(bw * 0.56, 1.72 if not modern else bw * 0.84)
        wh = min(1.65, floor_h - 1.05) if not modern else floor_h * 0.72
        for fl in range(floors):
            fy0 = plinth_top + fl * floor_h + (0.92 if not modern else 0.40)
            fy1 = fy0 + wh
            for b in range(nb):
                uc = (b + 0.5) * bw
                u0 = uc - ww * 0.5; u1 = uc + ww * 0.5
                # glass / blind material selection: strong alternating Venetian blind contrast
                gmat = "THA7WindowAtlasDE"
                if is_reiss:
                    gmat = "THA7WindowAtlasDE" if (fl % 2 == 0) else ("kb_blind_silver" if b % 3 == 0 else "THA7WindowAtlasDE")
                elif modern and (b + fl) % 4 == 1:
                    gmat = "KB_BlindSilverDE" if (fl == floors - 1 or b % 2 == 0) else "KB_BlindDarkDE"
                elif modern and (b + fl) % 4 == 3:
                    gmat = "kb_blind_dark"
                elif (not modern) and (b % 4 == 1) and fl > 0:
                    gmat = "kb_blind_silver"
                elif (not modern) and (b % 5 == 3):
                    gmat = "kb_blind_dark"
                if is_detail:
                    want_balcony = (not modern) and (not is_reiss) and (fl == 1) and (b % 3 == 1) and (L > 8.5) and (ei in (order[0][1], order[1][1]))
                    _win_fp_real(sc, p0, ux, uz, nx, nz, u0, u1, fy0, fy1, frame_mat=frame_mat, glass_mat=gmat,
                                 mullions=(2 if ww > 1.25 else 1), sill=True, uv_rect=(0.05, 0.05, 0.45, 0.95), balcony=want_balcony)
                else:
                    g0 = _fpt(p0, ux, uz, nx, nz, u0, fy0, 0.025)
                    g1 = _fpt(p0, ux, uz, nx, nz, u1, fy0, 0.025)
                    g2 = _fpt(p0, ux, uz, nx, nz, u1, fy1, 0.025)
                    g3 = _fpt(p0, ux, uz, nx, nz, u0, fy1, 0.025)
                    emit_quad_w(sc, [g0, g1, g2, g3], gmat, out_w=(nx, 0, nz), uvs=[(0.05, 0.05), (0.45, 0.05), (0.45, 0.95), (0.05, 0.95)])
                    # Cycle 5: rear/side facades no longer plain — add a centre mullion, top lintel bar and bottom sill
                    # on every window (cheap single-quad bars) + occasional small rail to break the flat wall.
                    um = 0.5 * (u0 + u1)
                    _bar_front_w(sc, p0, ux, uz, nx, nz, um - 0.03, um + 0.03, fy0, fy1, 0.035, frame_mat)
                    _bar_front_w(sc, p0, ux, uz, nx, nz, u0 - 0.05, u1 + 0.05, fy1 - 0.06, fy1 + 0.03, 0.045, frame_mat)
                    _bar_lite_w(sc, p0, ux, uz, nx, nz, u0 - 0.12, u1 + 0.12, fy0 - 0.10, fy0 + 0.01, 0.0, 0.16, frame_mat, front=True, top=True)
                    if (not modern) and (not is_reiss) and fl == 1 and b % 2 == 0 and L > 7.0:
                        _bar_lite_w(sc, p0, ux, uz, nx, nz, u0 - 0.18, u1 + 0.18, fy0 + 0.66, fy0 + 0.74, 0.05, 0.30, "DarkMetalFrameDE", front=True, top=False)
                        for ub2 in (u0 - 0.18, u1 + 0.18):
                            _bar_front_w(sc, p0, ux, uz, nx, nz, ub2 - 0.025, ub2 + 0.025, fy0, fy0 + 0.72, 0.28, "DarkMetalFrameDE")

        # Floor string-courses / belt bands: a continuous horizontal moulding per floor on every facade breaks
        # up the plain rear/side wall planes (only on non-shop storeys; one quad per floor per edge).
        if floors >= 2:
            for fl in range(1, floors):
                fy = plinth_top + fl * floor_h - (0.24 if not modern else 0.12)
                _bar_lite_w(sc, p0, ux, uz, nx, nz, 0.0, L, fy, fy + 0.20, 0.0, 0.13, "KB_SignWhiteDE" if not modern else "KB_RoofGreyDE", front=True, top=True)
        # corner pilasters on every edge corner for rear/side 3D articulation
        if (not modern) and L >= 5.0:
            for uc_c in (0.16, L - 0.16):
                _bar_lite_w(sc, p0, ux, uz, nx, nz, uc_c - 0.16, uc_c + 0.16, plinth_top, eave - 0.34, 0.0, 0.14, "KB_SignWhiteDE" if not modern else "KB_RoofGreyDE", front=True, top=False)

        # ground floor shopfront on the two longest edges (+ third street edge) for street-corner buildings
        shop_edges = (order[0][1], order[1][1])
        if len(order) > 2 and order[2][0] >= 7.0 and (not modern) and rng.random() < 0.45:
            shop_edges = (order[0][1], order[1][1], order[2][1])
        do_shop = (ei in shop_edges) and L >= 6.5 and floors <= 7 and not is_reiss and wall_mat != "concrete_conc" and rng.random() < 0.86
        # high-rise glass curtain accent for xdFE east tower
        if bid4 == "xdFE" and ei in (order[0][1], order[1][1]) and L >= 10.0:
            su0 = 0.8; su1 = L - 0.8
            a0 = _fpt(p0, ux, uz, nx, nz, su0, plinth_top + 0.3, 0.06); a1 = _fpt(p0, ux, uz, nx, nz, su1, plinth_top + 0.3, 0.06)
            a2 = _fpt(p0, ux, uz, nx, nz, su1, eave - 0.5, 0.06); a3 = _fpt(p0, ux, uz, nx, nz, su0, eave - 0.5, 0.06)
            emit_quad_w(sc, [a0, a1, a2, a3], "KB_TowerGlassDE", out_w=(nx, 0, nz), uvs=[(0, 0), (4, 0), (4, 2), (0, 2)])
            # vertical silver mullions every 3.2 m
            nmm = max(2, int((su1 - su0) / 3.2))
            for mi in range(nmm + 1):
                um = su0 + (su1 - su0) * mi / nmm
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, um - 0.12, um + 0.12, plinth_top + 0.3, eave - 0.5, 0.0, 0.16, "KB_SilverSteelDE")
            # horizontal spandrel bands every 3.1 m
            nf_e = max(2, int((eave - plinth_top) / 3.1))
            for fi in range(nf_e + 1):
                fy = plinth_top + fi * (eave - plinth_top) / nf_e
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, su0, su1, fy - 0.16, fy + 0.16, 0.0, 0.16, "KB_DarkSteelDE")
        elif is_reiss and ei in (order[0][1], order[1][1]) and L >= 10.0:
            # Hotel Reiss ground-floor glazing + entrance canopy + HOTEL REISS fascia sign
            su0 = 0.8; su1 = L - 0.8
            a0 = _fpt(p0, ux, uz, nx, nz, su0, plinth_top + 0.14, 0.04); a1 = _fpt(p0, ux, uz, nx, nz, su1, plinth_top + 0.14, 0.04)
            a2 = _fpt(p0, ux, uz, nx, nz, su1, plinth_top + 3.0, 0.04); a3 = _fpt(p0, ux, uz, nx, nz, su0, plinth_top + 3.0, 0.04)
            emit_quad_w(sc, [a0, a1, a2, a3], "THA7WindowAtlasDE", out_w=(nx, 0, nz), uvs=[(0, 0), (5, 0), (5, 1), (0, 1)])
            for mi in range(1, 6):
                um = su0 + (su1 - su0) * mi / 6.0
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, um - 0.07, um + 0.07, plinth_top + 0.14, plinth_top + 3.0, 0.0, 0.12, "KB_SignWhiteDE")
            # dark bronze fascia band + gold lettering panel
            emit_thin_bar_w(sc, p0, ux, uz, nx, nz, su0 - 0.2, su1 + 0.2, plinth_top + 3.05, plinth_top + 3.72, 0.0, 0.22, "KB_DarkSteelDE")
            sc0 = su0 + (su1 - su0) * 0.22; sc1 = su1 - (su1 - su0) * 0.22
            f0 = _fpt(p0, ux, uz, nx, nz, sc0, plinth_top + 3.12, 0.24); f1 = _fpt(p0, ux, uz, nx, nz, sc1, plinth_top + 3.12, 0.24)
            f2 = _fpt(p0, ux, uz, nx, nz, sc1, plinth_top + 3.66, 0.24); f3 = _fpt(p0, ux, uz, nx, nz, sc0, plinth_top + 3.66, 0.24)
            emit_tex_quad_w(sc, [f0, f1, f2, f3], "kb_sign_reis", (nx, 0, nz))
            # cantilevered entrance canopy
            emit_thin_bar_w(sc, p0, ux, uz, nx, nz, L * 0.35 - 2.4, L * 0.35 + 2.4, plinth_top + 3.85, plinth_top + 4.05, 0.0, 2.0, "KB_DarkSteelDE")
            emit_thin_bar_w(sc, p0, ux, uz, nx, nz, L * 0.35 - 2.45, L * 0.35 + 2.45, plinth_top + 4.05, plinth_top + 4.2, 0.0, 2.06, "KB_RibBrightDE")
        elif do_shop:
            try:
                sign_text = rng.choice(SHOP_NAMES)
                bgc = rng.choice([(26, 32, 40), (92, 18, 22), (18, 58, 44), (20, 36, 74)])
                sign_key = sc.mat_bank.make_shop_sign_tex(sign_text, bg_rgb=bgc, fg_rgb=(242, 240, 234))
                su0 = 0.55; su1 = L - 0.55
                if L > 12.0:
                    # keep shopfront inset modest
                    su0 = 0.8; su1 = L - 0.8
                a0 = _fpt(p0, ux, uz, nx, nz, su0, plinth_top + 0.12, 0.04); a1 = _fpt(p0, ux, uz, nx, nz, su1, plinth_top + 0.12, 0.04)
                a2 = _fpt(p0, ux, uz, nx, nz, su1, plinth_top + 2.78, 0.04); a3 = _fpt(p0, ux, uz, nx, nz, su0, plinth_top + 2.78, 0.04)
                emit_quad_w(sc, [a0, a1, a2, a3], "THA7WindowAtlasDE", out_w=(nx, 0, nz), uvs=[(0, 0), (4, 0), (4, 1), (0, 1)])
                # stallriser dark band
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, su0, su1, plinth_top, plinth_top + 0.38, 0.0, 0.10, "KB_DarkSteelDE")
                # dark fascia band with sign
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, su0, su1, plinth_top + 2.82, plinth_top + 3.40, 0.0, 0.14, "KB_DarkSteelDE")
                sc_u0 = su0 + (su1 - su0) * 0.20; sc_u1 = su1 - (su1 - su0) * 0.20
                s0 = _fpt(p0, ux, uz, nx, nz, sc_u0, plinth_top + 2.87, 0.17); s1 = _fpt(p0, ux, uz, nx, nz, sc_u1, plinth_top + 2.87, 0.17)
                s2 = _fpt(p0, ux, uz, nx, nz, sc_u1, plinth_top + 3.35, 0.17); s3 = _fpt(p0, ux, uz, nx, nz, sc_u0, plinth_top + 3.35, 0.17)
                emit_tex_quad_w(sc, [s0, s1, s2, s3], sign_key, (nx, 0, nz))
                nm_sh = max(2, int((su1 - su0) / 2.3))
                for mi in range(1, nm_sh):
                    um = su0 + (su1 - su0) * mi / nm_sh
                    emit_thin_bar_w(sc, p0, ux, uz, nx, nz, um - 0.05, um + 0.05, plinth_top + 0.12, plinth_top + 2.78, 0.0, 0.10, "DarkMetalFrameDE")
                # fabric awning over shopfront on ~55% of shops (only if outer lip stays clear of asphalt)
                if rng.random() < 0.55:
                    aw_mat = rng.choice(AWNING_MATS)
                    aw0 = su0 + 0.15; aw1 = su1 - 0.15
                    _aw_ok = True
                    for _f in (0.0, 0.33, 0.66, 1.0):
                        _ut = aw0 + (aw1 - aw0) * _f
                        _qa = _fpt(p0, ux, uz, nx, nz, _ut, 0.0, 1.40)
                        if sc.fsb.has_asphalt_pad(_qa[0], _qa[2], pad=0.12):
                            _aw_ok = False; break
                    if not _aw_ok:
                        pass
                    else:
                      p_a0 = _fpt(p0, ux, uz, nx, nz, aw0, plinth_top + 3.42, 0.10)
                      p_a1 = _fpt(p0, ux, uz, nx, nz, aw1, plinth_top + 3.42, 0.10)
                      p_a2 = _fpt(p0, ux, uz, nx, nz, aw1, plinth_top + 2.72, 1.15)
                      p_a3 = _fpt(p0, ux, uz, nx, nz, aw0, plinth_top + 2.72, 1.15)
                      emit_quad_w(sc, [p_a0, p_a1, p_a2, p_a3], aw_mat, out_w=(nx * 0.5, 1.0, nz * 0.5), uv_m=1.5)
                      emit_quad_w(sc, [p_a3, p_a2, p_a1, p_a0], aw_mat, out_w=(-nx * 0.5, -1.0, -nz * 0.5), uv_m=1.5)
                      # awning front valance
                      p_v0 = p_a3; p_v1 = p_a2
                      emit_quad_w(sc, [p_v0, p_v1, (p_v1[0], p_v1[1] - 0.22, p_v1[2]), (p_v0[0], p_v0[1] - 0.22, p_v0[2])], aw_mat, out_w=(nx, 0, nz), uv_m=1.2)
            except Exception as exc:
                print("  [block] shopfront failed:", exc)
        elif ei in (order[0][1], order[1][1]) and L >= 5.0:
            uc = L * 0.5
            dw = 1.20
            u0 = uc - dw * 0.5; u1 = uc + dw * 0.5
            emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0 - 0.20, u0, plinth_top, plinth_top + 2.42, 0.0, 0.16, "granite_de")
            emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u1, u1 + 0.20, plinth_top, plinth_top + 2.42, 0.0, 0.16, "granite_de")
            emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0 - 0.24, u1 + 0.24, plinth_top + 2.42, plinth_top + 2.64, 0.0, 0.20, "granite_de")
            d0 = _fpt(p0, ux, uz, nx, nz, u0 + 0.03, plinth_top + 0.02, 0.06)
            d1 = _fpt(p0, ux, uz, nx, nz, u1 - 0.03, plinth_top + 0.02, 0.06)
            d2 = _fpt(p0, ux, uz, nx, nz, u1 - 0.03, plinth_top + 2.38, 0.06)
            d3 = _fpt(p0, ux, uz, nx, nz, u0 + 0.03, plinth_top + 2.38, 0.06)
            emit_quad_w(sc, [d0, d1, d2, d3], "plinth_dark_de", out_w=(nx, 0, nz))
            _dc0 = _fpt(p0, ux, uz, nx, nz, u0 - 0.28, 0.0, 1.25)
            _dc1 = _fpt(p0, ux, uz, nx, nz, u1 + 0.28, 0.0, 1.25)
            if not (sc.fsb.has_asphalt_pad(_dc0[0], _dc0[2], pad=0.12) or sc.fsb.has_asphalt_pad(_dc1[0], _dc1[2], pad=0.12)):
                emit_thin_bar_w(sc, p0, ux, uz, nx, nz, u0 - 0.28, u1 + 0.28, plinth_top + 2.70, plinth_top + 2.82, 0.0, 1.05, "roof_metal_de")

    # collision box
    try:
        best = None
        for i in range(n_edges):
            p0 = poly[i]; p1 = poly[(i + 1) % n_edges]
            L, ux, uz, nx, nz = _face_axes(p0, p1)
            if L < 1.0:
                continue
            vx, vz = -uz, ux
            us = [p[0] * ux + p[1] * uz for p in poly]
            vs = [p[0] * vx + p[1] * vz for p in poly]
            u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
            ar = (u1 - u0) * (v1 - v0)
            if best is None or ar < best[0]:
                best = (ar, (u0, u1, v0, v1), ux, uz, vx, vz)
        if best is not None:
            _, (u0, u1, v0, v1), ux, uz, vx, vz = best
            lu, lv = u1 - u0, v1 - v0
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            bcx = uc * ux + vc * vx; bcz = uc * uz + vc * vz
            if lu >= lv:
                yaw = math.degrees(math.atan2(uz, ux)); length, width = lu, lv
            else:
                yaw = math.degrees(math.atan2(vz, vx)); length, width = lv, lu
            # Ensure collision box 3x3 interior sample never touches FSB asphalt (matches mapkit verify yaw convention)
            for shrink_try in range(8):
                hit_a = False
                rad_y = math.radians(yaw)
                cy_y, sy_y = math.cos(rad_y), math.sin(rad_y)
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        cwx = bcx + su * length * cy_y - sv * width * sy_y
                        cwz = bcz + su * length * sy_y + sv * width * cy_y
                        if sc.is_asphalt(cwx, cwz):
                            hit_a = True; break
                    if hit_a: break
                if not hit_a:
                    break
                length *= 0.88; width *= 0.88
            sc.register_collision_box(
                box_id=f"{sc.name}_{bldg['id'][-4:]}", kind="building",
                cx=bcx, cz=bcz, length=length, width=width, yaw_deg=yaw,
                base_y=gmin, height=(eave - gmin + (roof_h + 0.6 if roof_style != "flat" else 0.7)),
                footprint_xz=poly,
            )
    except Exception as exc:
        print("  [block] collision failed:", exc)
    return True


def _emit_rm_zebra(sc, p0, p1, width=3.2):
    """Zebra crossing decal (RM_ZebraWhiteDE at road_y + 0.018). Returns True if drawn."""
    fsb = sc.fsb
    x0, z0 = p0; x1, z1 = p1
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return False
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    ntest = max(3, int(L / 1.5))
    nasph = 0
    for k in range(ntest + 1):
        t = k / float(ntest)
        if fsb.has_asphalt(x0 + dx * t, z0 + dz * t):
            nasph += 1
    if nasph < ntest * 0.55:
        return False
    bar_w = 0.50; gap = 0.50
    margin = max(0.35, (L - 5.0) * 0.18)
    usable = L - 2.0 * margin
    nbars = max(3, int(usable / (bar_w + gap)))
    pitch = usable / nbars
    drawn = 0
    for b in range(nbars):
        uc = margin + (b + 0.5) * pitch
        ua = max(0.02, uc - bar_w * 0.5); ub = min(L - 0.02, uc + bar_w * 0.5)
        va, vb = -width * 0.5, width * 0.5
        pts = []
        ok = True
        for (uu, vv) in ((ua, va), (ua, vb), (ub, vb), (ub, va)):
            wx = x0 + ux * uu + vx * vv; wz = z0 + uz * uu + vz * vv
            if not fsb.has_asphalt(wx, wz):
                ok = False; break
            ry = fsb.surface_y(wx, wz, mode="road") + 0.018
            pts.append((wx, ry, wz))
        if not ok:
            continue
        emit_quad_w(sc, pts, "RM_ZebraWhiteDE", out_w=(0, 1, 0), uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
        drawn += 1
    return drawn > 0


def _struct_safe_line(sc, pts, pad=1.15, halfw=0.5, extra_boxes=()):
    """Check a hedge polyline against asphalt & building AABBs."""
    fsb = sc.fsb
    aabbs = [cb["aabb"] for cb in sc.collision_boxes if cb.get("kind") == "building" and cb.get("aabb")]
    aabbs.extend(extra_boxes)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.15:
            continue
        nx, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        nv = max(1, int(L / 0.55))
        for k in range(nv + 1):
            t = k / float(nv)
            x = a[0] + (b[0] - a[0]) * t; z = a[1] + (b[1] - a[1]) * t
            for o in (-halfw, 0.0, halfw):
                px, pz = x + nx * o, z + nz * o
                if px < SX0 + 1.0 or px > SX1 - 1.0 or pz < SZ0 + 1.0 or pz > SZ1 - 1.0:
                    return False
                if fsb.has_asphalt_pad(px, pz, pad=pad):
                    return False
                for (ax0, ax1, az0, az1) in aabbs:
                    if ax0 - 0.35 <= px <= ax1 + 0.35 and az0 - 0.35 <= pz <= az1 + 0.35:
                        return False
    return True


def build_blocks(name, anchor, radius, select_fn, tree_list, hedge_candidates=None, lamp_pts=None, sign_specs=None, zebra_specs=None):
    sc = make_scene(name, anchor, radius)
    fsb = sc.fsb
    lod2 = _load_lod2()
    rng = random.Random(sum((i + 1) * ord(ch) for i, ch in enumerate(name)) & 0xFFFF)
    built = 0
    skipped = []
    for bldg in lod2:
        c = bldg.get("center_world") or [0, 0]
        if not select_fn(bldg, c[0], c[1]):
            continue
        okb = _add_lod2_building(sc, bldg, rng)
        if okb:
            built += 1
        else:
            skipped.append(bldg["id"][-4:])
    print(f"  [{name}] buildings built={built} skipped={skipped}")

    # native trees
    for (tx, tz, sp, scl) in tree_list:
        if not (SX0 < tx < SX1 and SZ0 < tz < SZ1):
            continue
        if fsb.has_asphalt_pad(tx, tz, pad=1.0):
            continue
        try:
            sc.add_tree((tx, tz), species=sp, scale=scl)
        except Exception as exc:
            print("  [block] tree skipped:", exc)

    # organic alpha-MASK hedges (validated against asphalt + building AABBs)
    nhedge = 0
    if hedge_candidates:
        for hi, pts in enumerate(hedge_candidates):
            pts = [(max(SX0 + 1.2, min(SX1 - 1.2, x)), max(SZ0 + 1.2, min(SZ1 - 1.2, z))) for (x, z) in pts]
            if _struct_safe_line(sc, pts, pad=1.05, halfw=0.48):
                try:
                    sc.add_hedge(pts, height=1.02, width=0.74, style="privet_trimmed", seed=410 + hi * 7)
                    nhedge += 1
                except Exception as exc:
                    print("  [block] hedge skipped:", exc)
    print(f"  [{name}] hedges={nhedge}")

    # street lamps: verified stations placed one-by-one (register_lamp dedups >= 11 m)
    nlamp = 0
    if lamp_pts:
        for (lx, lz) in lamp_pts:
            if not (SX0 + 1 < lx < SX1 - 1 and SZ0 + 1 < lz < SZ1 - 1):
                continue
            if fsb.has_asphalt_pad(lx, lz, pad=0.8):
                continue
            try:
                before = len(sc.lamp_positions)
                sc.add_lamp_row([(lx, lz)], spacing=1.0, style="de_galv_led", min_dedup_m=11.0, height=8.2)
                if len(sc.lamp_positions) > before:
                    nlamp += 1
            except Exception as exc:
                print("  [block] lamp skipped:", exc)
    print(f"  [{name}] lamps={nlamp}")

    # StVO traffic signs at street corners
    nsign = 0
    if sign_specs:
        for (sx, sz, yaw, code) in sign_specs:
            if not (SX0 + 1 < sx < SX1 - 1 and SZ0 + 1 < sz < SZ1 - 1):
                continue
            if fsb.has_asphalt_pad(sx, sz, pad=0.55):
                continue
            try:
                sc.add_stvo_sign((sx, sz), yaw, code=code)
                nsign += 1
            except Exception as exc:
                print("  [block] sign skipped:", exc)
    print(f"  [{name}] signs={nsign}")

    # zebra crossings on main district roads
    nzebra = 0
    if zebra_specs:
        for (zp0, zp1, zw) in zebra_specs:
            if _emit_rm_zebra(sc, zp0, zp1, zw):
                nzebra += 1
    print(f"  [{name}] zebra={nzebra}")

    # masks from collision boxes aabbs (disjoint merging handled in registration)
    for cb in sc.collision_boxes:
        if isinstance(cb.get("aabb"), list) and len(cb["aabb"]) == 4 and cb.get("kind") == "building":
            a = cb["aabb"]
            add_kb_mask(sc, a[0], a[1], a[2], a[3])

    out_glb = os.path.join(GLB_DIR, name + ".glb")
    manifest = os.path.join(BUILD_DIR, f"manifest_{name}.json")
    ok, rep = sc.build_and_verify(out_glb, max_mib=(3.22 if name in ("ks003_blocks_west", "ks003_blocks_east_south") else 3.44), out_manifest_json=manifest, raise_on_fail=False)
    _augment_manifest(manifest, sc, rep)
    print(f"[{name}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} errs={rep.get('errors')}")
    return ok, rep


WEST_LAMPS = [(5822.9, -7309.8), (5797.8, -7316.5), (5772.7, -7323.2), (5856.0, -7329.0), (5835.2, -7344.6),
              (5813.6, -7359.0), (5739.9, -7348.3), (5811.3, -7379.7), (5834.9, -7390.5), (5858.6, -7401.3),
              (5663.9, -7431.1), (5684.2, -7447.4), (5803.6, -7298.6), (5740.0, -7440.0), (5766.0, -7440.0), (5792.0, -7440.0),
              (5818.0, -7440.0), (5844.0, -7438.5), (5869.9, -7436.9), (5895.9, -7435.3)]

EAST_LAMPS = [(6213.0, -7391.0), (6265.0, -7391.0), (6217.0, -7375.0), (6233.0, -7367.0), (6265.0, -7367.0),
              (6249.0, -7355.0), (6265.0, -7351.0), (6333.0, -7351.0), (6237.0, -7343.0), (6309.0, -7343.0),
              (6253.0, -7339.0), (6277.0, -7339.0), (6237.0, -7327.0), (6317.0, -7327.0), (6333.0, -7327.0),
              (6261.0, -7319.0), (6289.0, -7319.0), (6237.0, -7311.0), (6265.0, -7303.0), (6229.0, -7291.0),
              (6317.0, -7287.0), (6333.0, -7287.0)]

EAST_SOUTH_LAMPS = [(6209.0, -7475.0), (6261.0, -7475.0), (6301.0, -7475.0), (6209.0, -7459.0),
                    (6253.0, -7459.0), (6205.0, -7443.0), (6226.0, -7468.0), (6240.0, -7452.0),
                    (6250.0, -7442.0), (6276.0, -7454.0), (6294.0, -7444.0), (6318.0, -7464.0),
                    (6324.0, -7436.0), (6230.0, -7422.0)]

PLAZA_LAMPS = [(6200.0, -7295.0), (6221.8, -7292.0), (6192.0, -7306.0), (6213.8, -7307.5), (6210.0, -7330.0)]


def build_west():
    def sel(b, cx, cz):
        return cx < 5912.0 and 5605.0 <= cx <= 6335.0 and -7475.0 <= cz <= -7283.0
    trees = [
        (5710.0, -7356.0, "linden", 0.9), (5810.0, -7325.0, "linden", 0.85),
        (5855.0, -7345.0, "oak", 0.8), (5705.0, -7386.0, "linden", 0.85),
        (5760.0, -7318.0, "linden", 0.8), (5820.0, -7418.0, "linden", 0.84),
        (5682.0, -7412.0, "linden", 0.84), (5618.0, -7348.0, "linden", 0.86),
        (5862.0, -7298.0, "linden", 0.82), (5755.0, -7415.0, "oak", 0.84),
    ]
    hedges = [
        [(5705.0, -7425.0), (5722.0, -7428.0), (5740.0, -7432.0)],
        [(5795.0, -7418.0), (5812.0, -7420.0), (5828.0, -7422.0)],
        [(5820.0, -7372.0), (5842.0, -7378.0), (5864.0, -7384.0)],
        [(5654.0, -7376.0), (5670.0, -7380.0)],
        [(5773.0, -7322.0), (5792.0, -7328.0)],
        [(5864.0, -7422.0), (5888.0, -7424.0)],
    ]
    signs = [
        (5724.0, -7369.0, 30.0, "Z205"), (5634.0, -7363.0, 260.0, "Z205"),
        (5688.0, -7351.0, 120.0, "Z215"), (5742.0, -7333.0, 300.0, "Z286"),
        (5790.0, -7315.0, 45.0, "Z205"), (5832.0, -7303.0, 200.0, "Z205"),
        (5868.0, -7303.0, 315.0, "Z215"), (5810.0, -7418.0, 20.0, "Z286"),
    ]
    zebras = [
        ((5722.0, -7368.0), (5722.0, -7354.5), 3.2),
        ((5682.0, -7351.0), (5682.0, -7344.5), 2.8),
        ((5711.0, -7339.5), (5718.5, -7337.2), 2.6),
        ((5735.0, -7332.0), (5729.5, -7334.0), 2.6),
    ]
    return build_blocks("ks003_blocks_west", (5800.0, -7370.0), 235.0, sel, trees, hedges, WEST_LAMPS, signs, zebras)


def build_east():
    EXCLUDE = {"xdIx", "xdD0", "xdvZ", "xdKM", "xdKz", "xdKE", "xdxy"}
    def sel(b, cx, cz):
        if b["id"][-4:] in EXCLUDE:
            return False
        if b["id"][-4:] in RECOVER_IDS and cz >= -7395.0:
            return True
        return cx >= 6203.0 and 5605.0 <= cx <= 6335.0 and -7395.0 <= cz <= -7283.0
    trees = [
        (6240.0, -7332.0, "linden", 0.85), (6290.0, -7378.0, "linden", 0.9),
        (6325.0, -7340.0, "linden", 0.85), (6208.0, -7363.0, "linden", 0.8),
        (6322.0, -7388.0, "linden", 0.82),
    ]
    hedges = [
        [(6210.0, -7376.0), (6212.0, -7388.0)],
        [(6242.0, -7362.0), (6244.0, -7372.0)],
        [(6230.0, -7348.0), (6240.0, -7352.0)],
        [(6300.0, -7318.0), (6318.0, -7322.0)],
        [(6214.0, -7300.0), (6224.0, -7304.0)],
    ]
    # Cycle 3: verified crossing coordinates for East and West districts
    signs = [
        (6265.0, -7393.0, 90.0, "Z205"), (6211.0, -7386.0, 270.0, "Z205"),
        (6331.0, -7350.0, 0.0, "Z215"), (6247.0, -7332.0, 180.0, "Z286"),
        (6283.0, -7332.0, 200.0, "Z205"), (6259.0, -7290.0, 300.0, "Z205"),
    ]
    zebras = [
        ((6240.0, -7358.5), (6240.0, -7345.5), 3.2),
        ((6260.0, -7316.5), (6260.0, -7299.0), 3.2),
        ((6238.5, -7349.0), (6248.0, -7349.0), 3.0),
        ((6238.0, -7310.0), (6249.0, -7310.0), 3.0),
        ((6240.0, -7354.0), (6244.8, -7340.0), 2.8),
        ((6236.0, -7300.0), (6250.0, -7304.0), 3.0),
        ((6272.0, -7329.0), (6290.0, -7325.0), 3.0),
    ]
    ok1, rep1 = build_blocks("ks003_blocks_east", (6260.0, -7350.0), 155.0, sel, trees, hedges, EAST_LAMPS, signs, zebras)
    return ok1, rep1


def build_east_south():
    EXCLUDE = {"xdIx", "xdD0", "xdvZ", "xdKM", "xdKz", "xdKE", "xdxy"}
    def sel(b, cx, cz):
        if b["id"][-4:] in EXCLUDE:
            return False
        # include SE/east RECOVER_IDS even when center is just outside sector boundary (clipped polygons inside)
        if b["id"][-4:] in RECOVER_IDS and cz < -7395.0:
            return True
        return cx >= 6203.0 and 5605.0 <= cx <= 6335.0 and -7475.0 <= cz < -7395.0
    trees = [
        (6248.0, -7438.0, "oak", 0.85), (6315.0, -7458.0, "linden", 0.85),
        (6255.0, -7470.0, "linden", 0.8), (6210.0, -7462.0, "linden", 0.8),
        # Cycle 4: fill SE block gaps with verified native trees (>14 m spacing, asphalt-free, off AABBs)
        (6208.0, -7412.0, "linden", 0.86), (6220.0, -7448.0, "oak", 0.82), (6228.0, -7428.0, "linden", 0.84),
        (6244.0, -7424.0, "linden", 0.80), (6268.0, -7424.0, "oak", 0.86), (6276.0, -7448.0, "linden", 0.84),
        (6280.0, -7412.0, "linden", 0.82), (6312.0, -7416.0, "oak", 0.84), (6316.0, -7436.0, "linden", 0.86),
        (6228.0, -7468.0, "linden", 0.82), (6212.0, -7432.0, "linden", 0.84),
    ]
    hedges = [
        [(6218.0, -7460.0), (6226.0, -7460.0)],
        [(6224.0, -7450.0), (6232.0, -7450.0)],
        [(6296.0, -7450.0), (6304.0, -7450.0)],
        [(6266.0, -7440.0), (6274.0, -7440.0)],
        [(6278.0, -7440.0), (6286.0, -7440.0)],
        [(6315.0, -7450.0), (6315.0, -7442.0)],
        # Cycle 4: additional organic alpha-MASK hedges filling SE verges
        [(6216.0, -7440.0), (6224.0, -7440.0)],
        [(6278.0, -7432.0), (6286.0, -7432.0)],
        [(6308.0, -7424.0), (6314.0, -7424.0)],
        [(6228.0, -7434.0), (6236.0, -7434.0)],
    ]
    signs = [
        (6211.0, -7472.0, 270.0, "Z205"), (6301.0, -7471.0, 90.0, "Z215"),
        (6259.0, -7433.0, 180.0, "Z286"), (6217.5, -7468.0, 270.0, "Z205"),
        (6253.0, -7465.0, 90.0, "Z205"), (6310.0, -7430.0, 0.0, "Z205"),
        (6232.0, -7458.0, 180.0, "Z205"), (6280.0, -7455.0, 0.0, "Z215"),
    ]
    zebras = [
        ((6212.1, -7460.0), (6215.2, -7460.0), 2.2),
        ((6212.1, -7464.0), (6215.2, -7464.0), 2.2),
        ((6255.1, -7460.0), (6258.1, -7460.0), 2.2),
        ((6257.1, -7448.0), (6260.1, -7448.0), 2.2),
        ((6259.1, -7440.0), (6262.1, -7440.0), 2.2),
        ((6263.1, -7414.0), (6266.1, -7414.0), 2.2),
    ]
    return build_blocks("ks003_blocks_east_south", (6260.0, -7438.0), 125.0, sel, trees, hedges, EAST_SOUTH_LAMPS, signs, zebras)


# ---------------------------------------------------------------------------
# 9. Main
# ---------------------------------------------------------------------------

def main():
    os.makedirs(GLB_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    _patch_font_loader()
    ensure_kb_textures()
    results = {}
    for label, fn in (("hero", build_hero), ("plaza", build_plaza), ("rail", build_rail), ("west", build_west), ("east", build_east), ("east_south", build_east_south)):
        try:
            ok, rep = fn()
            results[label] = {"ok": bool(ok), "errors": rep.get("errors", []), "size_mib": rep.get("size_mib"), "tris": rep.get("tris")}
        except Exception as exc:
            import traceback
            traceback.print_exc()
            results[label] = {"ok": False, "errors": [str(exc)]}
    with open(os.path.join(BUILD_DIR, "build_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("BUILD RESULTS:", json.dumps(results, indent=1))
    # Run atomic disjoint-mask registration into docs/game_assets/landmarks.json
    try:
        import subprocess as _sp
        reg_script = os.path.join(BUILD_DIR, "register_ks_003.py")
        if os.path.exists(reg_script):
            _venv_py = "/home/user/.local/opt/drivesim-venv/bin/python"
            _py = _venv_py if os.path.exists(_venv_py) else sys.executable
            _sp.run([_py, reg_script], check=False)
    except Exception as exc:
        print("  [register spawn failed]:", exc)


if __name__ == "__main__":
    main()
