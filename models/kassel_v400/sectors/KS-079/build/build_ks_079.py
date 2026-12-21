#!/usr/bin/env python3
"""KS-079 - Wolfsanger / Fulda & Ortskern (Cycle 4) builder.

Splits KS-079 [8350, 10400, -9100, -8000] into 8 strictly disjoint sub-block GLBs (<= 2.20 MiB each):
  - ks079_s1_sw_fulda          [8350, 9150, -8600, -8000]: Fasanenhof high-rise, waterworks, Edeka, Fuldatalstr SW, Fulda riparian belt
  - ks079_s2_ortskern_w        [9150, 9380, -8600, -8000]: St. Johannis Kirche, Gemeindehaus, Kirchplatz, Wirtshaus Patte, Ortskern west
  - ks079_s3_ortskern_mitte    [9380, 9660, -8600, -8000]: Zeppelinstraße south corridor, Ortskern center, Fulda bank embankment
  - ks079_s4_ortskern_ost      [9660, 10400, -8600, -8000]: Ortskern east, Wolfsanger stop, Fulda floodplain promenade & embankment
  - ks079_n1_osterberg_w       [8350, 8835, -9100, -8600]: Osterberg western wooded hillside
  - ks079_n2_osterberg_m       [8835, 9292, -9100, -8600]: Osterberg middle wooded hillside + Hörnebachweg
  - ks079_n3_schule_friedhof   [9292, 9695, -9100, -8600]: Alexander-Schmorell-Schule full multi-wing campus, hall, Friedhofskapelle, Friedhof
  - ks079_n4_osterberg_ost_garten [9695, 10400, -9100, -8600]: Gärtnerei Malkomes glasshouses/barn/Hofladen, Osterberg east

Cycle 4 upgrades: shared PIL baseline-SOF0 signage atlas per block (+ compact transit atlas),
polygon-exact emitter rescuing irregular/asphalt-clipped footprints, muted Hessian shutter/sill/awning palette,
enriched ground-floor shopfronts (recessed portal doors, striped fabric awnings, menu boards, glazing mullions),
flat-roof parapet coping / continuous ribbon bays / HVAC & skylight monitors on school and commercial roofs,
lean custom street furniture/hedges to free texture/vertex budget, fixed NVV shelter/pylon yaw convention,
and lush native tree canopy across Osterberg hillside & Fulda riverside.
"""
import os
import sys
import math
import json
import struct
import random
import hashlib
import tempfile
import time

try:
    import numpy as _np_preload  # noqa: F401
    from PIL import Image as _PIL_Image  # noqa: F401
    print("Preloaded Blender numpy/PIL:", _np_preload.__version__)
except Exception as _e:
    print("Preload warn:", _e)

for p in (
    "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/tools",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_redzone_v300",
    "/home/user/Projects/drivesim/driving-simulator.blend/models/baunatal_v300",
):
    if p not in sys.path:
        sys.path.insert(0, p)

import kassel_sector_helpers as ksh
import kassel_builder_kit as kbk
from mapkit import MapScene, furniture_de
try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    Image = ImageDraw = ImageFont = None

# ---------------------------------------------------------------- crisp signage library
FONT_CANDIDATES = (
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)

# key: (text, bg_rgb, fg_rgb)
SIGN_LIB = {
    "edeka_gt": ("EDEKA GETRÄNKEMARKT", (248, 214, 30), (196, 20, 28)),
    "edeka": ("EDEKA", (248, 214, 30), (196, 20, 28)),
    "sparkasse": ("SPARKASSE", (196, 20, 24), (252, 250, 248)),
    "lasic": ("LASIC AUTOMOBILE", (16, 46, 94), (248, 248, 250)),
    "reuter": ("KIOSK REUTER", (196, 24, 28), (252, 236, 120)),
    "fr_tonia": ("FRISEUR TONIA", (28, 28, 32), (250, 224, 206)),
    "heinemann": ("POST & KIOSK HEINEMANN", (248, 212, 32), (22, 22, 24)),
    "patte": ("WIRTSHAUS PATTE", (52, 38, 24), (246, 226, 168)),
    "landhaus": ("LANDHAUS MEISTER", (36, 68, 46), (248, 240, 214)),
    "lauch": ("ZUM GOLDENEN LAUCH", (28, 62, 38), (244, 206, 104)),
    "zahnarzt": ("ZAHNARZT PRAXIS", (244, 246, 248), (24, 84, 150)),
    "baeckerei": ("BÄCKEREI & KONDITOREI", (238, 226, 196), (96, 52, 22)),
    "cafe_zepp": ("CAFÉ ZEPPELIN", (26, 60, 44), (246, 232, 192)),
    "metzgerei": ("METZGEREI", (152, 24, 24), (250, 240, 226)),
    "floristik": ("FLORISTIK", (28, 82, 48), (246, 242, 228)),
    "eiscafe": ("EISCAFÉ & CAFÉ", (250, 242, 224), (128, 42, 62)),
    "wolfapoth": ("WOLF APOTHEKE", (186, 20, 24), (252, 250, 248)),
    "apotheke": ("APOTHEKE AM WOLFSANGER", (186, 20, 24), (252, 250, 248)),
    "vollmer": ("COIFFEUR VOLLMER", (30, 32, 38), (250, 238, 214)),
    "kisters": ("TIERARZTPRAXIS", (244, 248, 244), (28, 108, 64)),
    "frickinger": ("ZAHNARZT", (244, 246, 248), (24, 84, 150)),
    "praxis": ("ARZTPRAXIS", (244, 246, 248), (24, 84, 150)),
    "baeckerei_cafe": ("BÄCKEREI CAFÉ", (238, 226, 196), (96, 52, 22)),
    "schule": ("ALEXANDER-SCHMORELL-SCHULE", (40, 56, 84), (250, 248, 238)),
    "malkomess_hof": ("GÄRTNEREI & HOFLADEN", (30, 78, 42), (248, 244, 228)),
    "malkomess": ("GÄRTNEREI MALKOMESS", (238, 236, 224), (30, 78, 42)),
    "menu": ("TAGESKARTE\nMENÜ · SAISONAL", (236, 228, 206), (48, 42, 36)),
    "notice": ("GEÖFFNET\nMO-SA 7-18 UHR", (244, 242, 234), (40, 58, 92)),
    "fulda_info": ("FULDAUFER WOLFSANGER\nRUNDWEG · PROMENADE", (28, 62, 78), (244, 240, 224)),
    "friedhof": ("FRIEDHOF WOLFSANGER\nGEDENKSTÄTTE · PARK", (28, 54, 42), (246, 242, 228)),
}

# Per-block shared signage atlas keys (max 8 rows so the 512px-wide atlas stays <= 512x512!)
ATLAS_KEYS = {
    "ks079_s1_sw_fulda": ["edeka_gt", "edeka", "sparkasse", "apotheke", "lasic", "reuter", "fr_tonia", "zahnarzt", "heinemann", "baeckerei_cafe", "floristik"],
    "ks079_s2_ortskern_w": ["patte", "landhaus", "lauch", "zahnarzt", "baeckerei_cafe", "eiscafe", "menu"],
    "ks079_s3_ortskern_mitte": ["baeckerei", "baeckerei_cafe", "cafe_zepp", "floristik", "metzgerei", "menu"],
    "ks079_s4_ortskern_ost": ["baeckerei", "cafe_zepp", "floristik", "eiscafe", "metzgerei", "menu", "fulda_info"],
    "ks079_n1_osterberg_w": ["wolfapoth", "praxis", "vollmer", "kisters", "frickinger"],
    "ks079_n2_osterberg_m": ["praxis", "notice"],
    "ks079_n3_schule_friedhof": ["schule", "friedhof"],
    "ks079_n4_osterberg_ost_garten": ["malkomess_hof", "malkomess", "notice"],
}


def _sign_font(size):
    if ImageFont is None:
        return None
    for fp in FONT_CANDIDATES:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, int(size))
            except Exception:
                pass
    try:
        return ImageFont.load_default()
    except Exception:
        return None


def init_sign_atlas(scene, keys):
    """Build ONE shared baseline-SOF0 JPEG signage atlas per sub-block with shelf packing:
    wide single-line fascia cells (512x40, ~12.8:1) + compact 2-line board cells (256x64, 4:1)
    for menu/notice/park boards. Total atlas <= 512x512; per-key pixel UV rects stored for exact mapping."""
    if Image is None or not keys:
        scene._sign_atlas_rows = {}
        scene._sign_atlas_uv = {}
        scene._sign_atlas_mat = None
        return None
    keys = list(keys)[:12]
    tall_set = {"menu", "notice", "fulda_info", "friedhof"}
    AW = 512
    placed = []
    cur_x, cur_y, row_h = 0, 0, 0
    for key in keys:
        cw, ch = (256, 64) if key in tall_set else (512, 40)
        if cur_x + cw > AW:
            cur_x = 0
            cur_y += row_h
            row_h = 0
        placed.append((key, cur_x, cur_y, cw, ch))
        cur_x += cw
        row_h = max(row_h, ch)
    H = cur_y + row_h
    im = Image.new("RGB", (AW, H), (18, 18, 18))
    dr = ImageDraw.Draw(im)
    for key, x0, y0, cw, ch in placed:
        text, bg, fg = SIGN_LIB[key]
        lines = text.split("\n")
        dr.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=bg)
        dr.rectangle([x0 + 2, y0 + 2, x0 + cw - 3, y0 + ch - 3], outline=fg, width=2)
        n_l = len(lines)
        fsize = max(8, int(ch * (0.66 if n_l == 1 else 0.36)))
        font = _sign_font(fsize)
        if font is not None:
            bbs = [dr.textbbox((0, 0), ln, font=font) for ln in lines]
            ws = [b[2] - b[0] for b in bbs]
            hs = [b[3] - b[1] for b in bbs]
            while (max(ws) > cw - 16 or (max(hs) + 4) * n_l > ch - 8) and fsize > 7:
                fsize -= 1
                font = _sign_font(fsize)
                if font is None:
                    break
                bbs = [dr.textbbox((0, 0), ln, font=font) for ln in lines]
                ws = [b[2] - b[0] for b in bbs]
                hs = [b[3] - b[1] for b in bbs]
        if font is not None:
            lh = max(hs) + (3 if n_l > 1 else 0)
            y_cur = y0 + (ch - lh * n_l) // 2
            for ln, bb, w, hh in zip(lines, bbs, ws, hs):
                tx = x0 + (cw - w) // 2 - bb[0]
                ty = y_cur + (lh - hh) // 2 - bb[1]
                dr.text((tx, ty), ln, font=font, fill=fg)
                y_cur += lh
    hh = hashlib.md5("|".join(keys).encode("utf-8")).hexdigest()[:8]
    cdir = getattr(scene.mat_bank, "cache_dir", None) or tempfile.gettempdir()
    try:
        os.makedirs(cdir, exist_ok=True)
    except Exception:
        pass
    path = os.path.join(cdir, f"ks079_signatlas_{hh}.jpg")
    try:
        im.save(path, format="JPEG", quality=88, optimize=True, progressive=False, subsampling=0)
    except Exception:
        scene._sign_atlas_rows = {}
        scene._sign_atlas_uv = {}
        scene._sign_atlas_mat = None
        return None
    mat_name = "ShopSign_KS079_Atlas"
    scene.mat_bank._proc_files[mat_name] = path
    scene._sign_atlas_mat = mat_name
    scene._sign_atlas_rows = {k: (0, i) for i, k in enumerate(keys)}
    scene._sign_atlas_uv = {k: (x0 / float(AW), 1.0 - (y0 + ch) / float(H), (x0 + cw) / float(AW), 1.0 - y0 / float(H))
                            for (k, x0, y0, cw, ch) in placed}
    scene._sign_atlas_grid = (1, len(keys))
    scene._sign_atlas_n = len(keys)
    return mat_name


def init_transit_atlas(scene):
    """Small shared 256x256 baseline JPEG atlas (NVV H sign, timetable, POST horn, Leerung plate)."""
    if Image is None:
        scene._transit_mat = None
        return None
    S = 256
    im = Image.new("RGB", (S, S), (238, 238, 234))
    dr = ImageDraw.Draw(im)
    # Top-left (u 0..0.5, v 0.5..1.0): circular green/yellow NVV H Haltestelle sign on white plate
    dr.rectangle([0, 0, 128, 128], fill=(244, 244, 240))
    dr.ellipse([12, 12, 116, 116], fill=(242, 210, 26), outline=(18, 118, 54), width=9)
    f_big = _sign_font(72)
    if f_big is not None:
        bb = dr.textbbox((0, 0), "H", font=f_big)
        dr.text((64 - (bb[2] - bb[0]) // 2 - bb[0], 64 - (bb[3] - bb[1]) // 2 - bb[1]), "H", font=f_big, fill=(18, 110, 48))
    # Top-right (u 0.5..1, v 0.5..1): NVV timetable sheet
    dr.rectangle([128, 0, 256, 128], fill=(250, 249, 242))
    dr.rectangle([128, 0, 256, 24], fill=(22, 96, 56))
    f_sm = _sign_font(14)
    f_xs = _sign_font(9)
    if f_sm is not None:
        bb = dr.textbbox((0, 0), "NVV 26 · 27", font=f_sm)
        dr.text((192 - (bb[2] - bb[0]) // 2 - bb[0], 4), "NVV 26 · 27", font=f_sm, fill=(250, 250, 244))
    if f_xs is not None:
        for rr, tline in enumerate(("06:12  Fasanenhof", "06:32  Wolfsanger", "06:52  Zeppelinstr.", "07:12  Rathaus", "07:32  Bf. Wilhelmsh.", "07:52  Fasanenhof", "08:12  Wolfsanger", "08:32  Zeppelinstr.")):
            dr.text((134, 28 + rr * 12), tline, font=f_xs, fill=(32, 38, 44))
    dr.line([(130, 26), (254, 26), (254, 126), (130, 126), (130, 26)], fill=(70, 74, 78), width=2)
    # Bottom-left (u 0..0.5, v 0..0.5): Deutsche Post yellow plate
    dr.rectangle([0, 128, 128, 256], fill=(248, 206, 24))
    dr.rectangle([2, 130, 125, 253], outline=(26, 24, 20), width=3)
    if f_sm is not None:
        dr.text((16, 154), "DEUTSCHE", font=f_sm, fill=(22, 20, 18))
        dr.text((28, 176), "POST", font=_sign_font(28), fill=(22, 20, 18))
        dr.rectangle([24, 216, 104, 236], fill=(24, 22, 20))
    # Bottom-right (u 0.5..1, v 0.25..0.5): NVV route sub-plate
    dr.rectangle([128, 128, 256, 192], fill=(22, 96, 56))
    dr.rectangle([130, 130, 253, 189], outline=(248, 246, 236), width=2)
    if f_sm is not None:
        bb = dr.textbbox((0, 0), "NVV  26 · 27 · 96", font=f_sm)
        dr.text((192 - (bb[2] - bb[0]) // 2 - bb[0], 150), "NVV  26 · 27 · 96", font=f_sm, fill=(250, 250, 244))
    # Bottom-right lower (u 0.5..1, v 0..0.25): yellow/white Leerung plate
    dr.rectangle([128, 192, 256, 256], fill=(252, 250, 240))
    dr.rectangle([130, 194, 253, 254], outline=(28, 26, 22), width=2)
    if f_sm is not None:
        dr.text((136, 198), "LEERUNG  Mo-Fr 16:00 · Sa 11:30", font=_sign_font(10), fill=(24, 22, 20))
    cdir = getattr(scene.mat_bank, "cache_dir", None) or tempfile.gettempdir()
    path = os.path.join(cdir, "ks079_transit_atlas.jpg")
    try:
        im.save(path, format="JPEG", quality=86, optimize=True, progressive=False, subsampling=0)
    except Exception:
        scene._transit_mat = None
        return None
    mat_name = "ShopSign_KS079_Transit"
    scene.mat_bank._proc_files[mat_name] = path
    scene._transit_mat = mat_name
    return mat_name


def ensure_sign(scene, key):
    """Return the shared block signage atlas material if `key` is present in it."""
    mat = getattr(scene, "_sign_atlas_mat", None)
    rows = getattr(scene, "_sign_atlas_rows", {}) or {}
    if mat is None or key not in rows:
        return None
    return mat


def emit_uv_quad(scene, pts_w, mat, expected_n, uv_rect=(0.0, 0.0, 1.0, 1.0)):
    """Emit a world-space quad with explicit world normal and UV rectangle (viewer-correct flip)."""
    lp = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    en = (expected_n[0], -expected_n[2], expected_n[1])
    e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
    e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
    nx = e1[1] * e2[2] - e1[2] * e2[1]
    ny = e1[2] * e2[0] - e1[0] * e2[2]
    nz = e1[0] * e2[1] - e1[1] * e2[0]
    flip = (nx * en[0] + ny * en[1] + nz * en[2]) < 0.0
    u0, v0, u1, v1 = uv_rect
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if flip:
        lp = [lp[0], lp[3], lp[2], lp[1]]
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    mm = scene.mesh
    idxs = [mm.add_vert(*p) for p in lp]
    mm.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_shop_fascia(scene, wx, wy, wz, nx, nz, width, height, sign_key, depth=0.12):
    """Backed fascia sign box attached flush to a wall at (wx,wy,wz), facing world normal (nx,0,nz).
    Uses the shared per-block signage atlas UV band."""
    mat = ensure_sign(scene, sign_key)
    if mat is None:
        return
    rows = getattr(scene, "_sign_atlas_rows", {}) or {}
    uv_map = getattr(scene, "_sign_atlas_uv", {}) or {}
    if sign_key not in rows or sign_key not in uv_map:
        return
    uv_rect = uv_map[sign_key]
    nlen = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nlen, nz / nlen
    tx, tz = nz, -nx  # viewer's right when looking at the visible face
    # caller passes wall plane point; back face sits +0.04m proud, front at +0.04+depth
    hw = width * 0.5
    hh = height * 0.5
    bx, bz = wx + nx * (0.04 + depth * 0.5), wz + nz * (0.04 + depth * 0.5)
    p_fl_b = (bx - tx * hw + nx * depth * 0.5, wy - hh, bz - tz * hw + nz * depth * 0.5)
    p_fr_b = (bx + tx * hw + nx * depth * 0.5, wy - hh, bz + tz * hw + nz * depth * 0.5)
    p_fr_t = (bx + tx * hw + nx * depth * 0.5, wy + hh, bz + tz * hw + nz * depth * 0.5)
    p_fl_t = (bx - tx * hw + nx * depth * 0.5, wy + hh, bz - tz * hw + nz * depth * 0.5)
    emit_uv_quad(scene, [p_fl_b, p_fr_b, p_fr_t, p_fl_t], mat, (nx, 0.0, nz), uv_rect)
    p_bl_b = (bx - tx * hw - nx * depth * 0.5, wy - hh, bz - tz * hw - nz * depth * 0.5)
    p_br_b = (bx + tx * hw - nx * depth * 0.5, wy - hh, bz + tz * hw - nz * depth * 0.5)
    p_br_t = (bx + tx * hw - nx * depth * 0.5, wy + hh, bz + tz * hw - nz * depth * 0.5)
    p_bl_t = (bx - tx * hw - nx * depth * 0.5, wy + hh, bz - tz * hw - nz * depth * 0.5)
    frame = "KS079SchoolMetal"
    emit_uv_quad(scene, [p_br_b, p_bl_b, p_bl_t, p_br_t], frame, (-nx, 0.0, -nz), (0, 0, 1, 1))
    emit_uv_quad(scene, [p_fl_t, p_fr_t, p_br_t, p_bl_t], frame, (0.0, 1.0, 0.0), (0, 0, 1, 1))
    emit_uv_quad(scene, [p_fl_b, p_fr_b, p_br_b, p_bl_b], frame, (0.0, -1.0, 0.0), (0, 0, 1, 1))
    emit_uv_quad(scene, [p_fl_b, p_fl_t, p_bl_t, p_bl_b], frame, (-tx, 0.0, -tz), (0, 0, 1, 1))
    emit_uv_quad(scene, [p_fr_b, p_fr_t, p_br_t, p_br_b], frame, (tx, 0.0, tz), (0, 0, 1, 1))

SECTOR_ID = "KS-079"
SDIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-079"
OUT_DIR = os.path.join(ksh.ASSETS_DIR, "landmarks")
os.makedirs(OUT_DIR, exist_ok=True)
DRY = bool(os.environ.get("KS079_DRY"))

CHURCH_ID = "way/235018142"
GEMEINDEHAUS_ID = "way/235018140"
TOWER_ID = "way/88119258"
CHAPEL_ID = "way/187448838"
SCHOOL_MAIN_ID = "Building_DEHE06180000sRL7"
SCHOOL_HALL_ID = "Building_DEHE06180000sRR3"
SCHOOL_SUB_IDS = {"way/145624597", "way/145624595", "way/441774874", "way/441774876"}
GLASSHOUSE_IDS = {
    "way/373088758", "way/373088764", "way/373088763",
    "way/373088761", "way/373088762", "way/373088760",
}
BARN_ID = "way/373088768"
HOFLADEN_ID = "way/373088759"
DIGESTER_ID = "Building_DEHE06180001ji6X"

# ---------------------------------------------------------------- solid materials
_SOLIDS_DONE = set()


def reg_solids(scene):
    """Register all custom solid-color materials once per scene (cheap, no extra textures).
    Cycle 4: toned down to natural weathered Hessian hues (linear RGB) so shutters/sills/awnings
    no longer read as chalky/toy-bright."""
    specs = {
        "KS079StoneTrim": ((0.42, 0.38, 0.31), 0.86, 0.0, 0.20),
        "KS079GoldCross": ((0.68, 0.52, 0.15), 0.32, 0.78, 0.40),
        "KS079DoorWood": ((0.11, 0.065, 0.036), 0.72, 0.0, 0.24),
        "KS079BarnTimber": ((0.16, 0.10, 0.055), 0.82, 0.0, 0.20),
        "KS079PicketWood": ((0.34, 0.25, 0.15), 0.78, 0.0, 0.22),
        "KS079TowerConcrete": ((0.36, 0.35, 0.32), 0.82, 0.0, 0.20),
        "KS079TowerBalcony": ((0.40, 0.38, 0.34), 0.80, 0.0, 0.22),
        "KS079TowerTrim": ((0.11, 0.115, 0.125), 0.58, 0.25, 0.30),
        "KS079SchoolMetal": ((0.13, 0.14, 0.155), 0.52, 0.35, 0.32),
        "KS079DigesterTank": ((0.34, 0.36, 0.34), 0.72, 0.08, 0.25),
        "KS079DigesterCap": ((0.17, 0.22, 0.18), 0.64, 0.22, 0.30),
        "KS079ClockFace": ((0.62, 0.58, 0.46), 0.62, 0.0, 0.24),
        "KS079Headstone": ((0.30, 0.29, 0.26), 0.88, 0.0, 0.18),
        "KS079AwningRed": ((0.28, 0.042, 0.036), 0.78, 0.0, 0.16),
        "KS079AwningBlue": ((0.045, 0.095, 0.19), 0.78, 0.0, 0.16),
        "KS079AwningGreen": ((0.042, 0.135, 0.068), 0.78, 0.0, 0.16),
        "KS079AwningOchre": ((0.30, 0.19, 0.042), 0.78, 0.0, 0.16),
        "KS079AwningBurgundy": ((0.17, 0.032, 0.042), 0.78, 0.0, 0.16),
        "KS079AwningCream": ((0.64, 0.59, 0.48), 0.80, 0.0, 0.16),
        "KS079ShutterGreen": ((0.042, 0.092, 0.060), 0.68, 0.0, 0.22),
        "KS079ShutterWood": ((0.105, 0.062, 0.036), 0.74, 0.0, 0.22),
        "KS079ShutterBlue": ((0.052, 0.080, 0.112), 0.68, 0.0, 0.22),
        "KS079ShutterGrey": ((0.13, 0.14, 0.15), 0.66, 0.0, 0.24),
        "KS079ShutterBurgundy": ((0.095, 0.025, 0.032), 0.68, 0.0, 0.22),
        "KS079SillStone": ((0.37, 0.33, 0.26), 0.86, 0.0, 0.20),
        "KS079LouverDark": ((0.035, 0.042, 0.038), 0.72, 0.0, 0.22),
        "KS079IronRail": ((0.045, 0.052, 0.060), 0.46, 0.62, 0.32),
        "KS079CourtRed": ((0.29, 0.048, 0.036), 0.86, 0.0, 0.14),
        "KS079CourtGreen": ((0.042, 0.135, 0.068), 0.86, 0.0, 0.14),
        "KS079CourtLine": ((0.68, 0.67, 0.62), 0.84, 0.0, 0.16),
        "KS079PostYellow": ((0.78, 0.58, 0.04), 0.42, 0.05, 0.30),
        "KS079SubYellow": ((0.82, 0.64, 0.06), 0.45, 0.05, 0.28),
        "KS079BollardBand": ((0.76, 0.76, 0.72), 0.38, 0.08, 0.34),
        "KS079HvacUnit": ((0.34, 0.36, 0.38), 0.58, 0.25, 0.28),
        "KS079FabricCream": ((0.62, 0.57, 0.46), 0.82, 0.0, 0.14),
        "FurnDE_AnthraciteSteel": ((0.055, 0.060, 0.070), 0.46, 0.55, 0.32),
        "FurnDE_Timber": ((0.19, 0.115, 0.060), 0.78, 0.0, 0.20),
    }
    for name, (rgb, rough, metal, spec) in specs.items():
        try:
            scene.mat_bank.register_solid_mat(name, rgb, roughness=rough, metallic=metal, spec=spec)
        except Exception:
            pass
    # Mute default pure-white window frames to weathered ivory (avoid glowing white edges)
    try:
        if "WhiteFrameDE" in scene.mat_bank._solid_specs:
            scene.mat_bank._solid_specs["WhiteFrameDE"] = ((0.58, 0.58, 0.55), 0.52, 0.02, 0.30)
    except Exception:
        pass
    # Reuse existing PBR texture sets for rarely-used auxiliary materials to cut GLB texture bytes:
    #  - "granite_de" (shelter pads) shares concrete_block_de set (only tex_specs dict is aliased)
    #  - "plaster_grey_de" shares plaster_cream_de set
    try:
        _ts = scene.mat_bank._tex_specs
        if "concrete_block_de" in _ts and "granite_de" in _ts:
            _ts["granite_de"] = dict(_ts["concrete_block_de"])
        # Reclaim texture bytes in blocks where auxiliary paving/grey plaster is sparse:
        # block_warm_de shares concrete_block_de; plaster_grey_de shares plaster_cream_de (tinted variant).
        _bname = getattr(scene, "name", "")
        if "concrete_block_de" in _ts and "block_warm_de" in _ts:
            _ts["block_warm_de"] = dict(_ts["concrete_block_de"])
        if _bname in ("ks079_n2_osterberg_m", "ks079_n3_schule_friedhof", "ks079_n4_osterberg_ost_garten"):
            if "plaster_cream_de" in _ts and "plaster_grey_de" in _ts:
                _ts["plaster_grey_de"] = dict(_ts["plaster_cream_de"])
        # Cycle 5: blocks with headroom targets use 256px concrete_wall_006 (small flat-roof caps/basin)
        # to reclaim ~64 KiB per GLB while keeping full 512px PBR on all architectural wall/roof sets.
        if _bname in ("ks079_n1_osterberg_w", "ks079_n3_schule_friedhof",
                      "ks079_s4_ortskern_ost", "ks079_n4_osterberg_ost_garten"):
            if "concrete_conc" in _ts:
                _ts["concrete_conc"] = dict(_ts["concrete_conc"])
                _ts["concrete_conc"]["max_dim"] = 256
        # s1 'stone_wall_de' only covers the 112-vert SW pond rim; reuse concrete_block_de paving
        # to reclaim ~115 KB at 512px (stone_wall stays full PBR on the Fulda embankment in s3/s4).
        if _bname == "ks079_s1_sw_fulda":
            if "concrete_block_de" in _ts and "stone_wall_de" in _ts:
                _ts["stone_wall_de"] = dict(_ts["concrete_block_de"])
            if "roof_clay_de" in _ts and "roof_slate_de" in _ts:
                _ts["roof_slate_de"] = dict(_ts["roof_clay_de"])
    except Exception:
        pass


# ---------------------------------------------------------------- geometry helpers
def _sub3(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross3(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot3(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def emit_face_out(scene, pts_w, mat, away=None, uv_scale=0.5, force_up=False, smooth=False):
    """Emit 3 or 4 world points as a face with outward-facing winding & metric planar UVs."""
    lp = [scene.to_local(p[0], p[1], p[2]) for p in pts_w]
    if len(lp) == 4:
        n = _cross3(_sub3(lp[1], lp[0]), _sub3(lp[3], lp[0]))
    else:
        n = _cross3(_sub3(lp[1], lp[0]), _sub3(lp[2], lp[0]))
    flip = False
    if force_up:
        flip = n[2] < 0.0
    elif away is not None:
        la = scene.to_local(away[0], away[1], away[2])
        cx = sum(p[0] for p in lp) / len(lp)
        cy = sum(p[1] for p in lp) / len(lp)
        cz = sum(p[2] for p in lp) / len(lp)
        d = (cx - la[0], cy - la[1], cz - la[2])
        flip = _dot3(n, d) < 0.0
    if flip:
        if len(lp) == 4:
            lp = [lp[0], lp[3], lp[2], lp[1]]
        else:
            lp = [lp[0], lp[2], lp[1]]
    u0 = 0.5 if uv_scale is None else float(uv_scale)
    e1 = _sub3(lp[1], lp[0])
    if len(lp) == 4:
        e2 = _sub3(lp[3], lp[0])
    else:
        e2 = _sub3(lp[2], lp[0])
    eu = math.sqrt(_dot3(e1, e1)) * u0
    ev = math.sqrt(_dot3(e2, e2)) * u0
    if len(lp) == 4:
        uvs = [(0.0, 0.0), (eu, 0.0), (eu, ev), (0.0, ev)]
    else:
        uvs = [(0.0, 0.0), (eu, 0.0), (0.0, ev)]
    mm = scene.mesh
    idxs = [mm.add_vert(p[0], p[1], p[2]) for p in lp]
    mm.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def make_frame(cx, cz, yaw_deg):
    yaw = math.radians(yaw_deg)
    ca, sa = math.cos(yaw), math.sin(yaw)

    def W(u, v, wy):
        return (cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    return W


def quad_away(scene, W, pts_uv, mat, uv_scale=0.5):
    """Emit quad given world points already; see emit_face_out."""
    emit_face_out(scene, pts_uv, mat, uv_scale=uv_scale)


def obb_corners_w(cx, cz, ca, sa, L, W):
    hl, hw = L * 0.5, W * 0.5
    out = []
    for u, v in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)):
        out.append((cx + u * ca - v * sa, cz + u * sa + v * ca))
    return out


def clear_of_asphalt(scene, wx, wz, pad=1.4):
    for dx, dz in ((0.0, 0.0), (pad, 0.0), (-pad, 0.0), (0.0, pad), (0.0, -pad)):
        try:
            if scene.is_asphalt(wx + dx, wz + dz) or is_water_cover(wx + dx, wz + dz, 0.0):
                return False
        except Exception:
            return False
    return True


def corners_hit_asphalt(scene, corners, pad_m=0.55, grid_n=5):
    n = len(corners)
    cx = sum(p[0] for p in corners) / n
    cz = sum(p[1] for p in corners) / n
    p0, p1, p2, p3 = corners[0], corners[1], corners[2], corners[3]
    for iu in range(grid_n):
        u = iu / (grid_n - 1)
        for iv in range(grid_n):
            v = iv / (grid_n - 1)
            ax = p0[0] + (p1[0] - p0[0]) * u
            az = p0[1] + (p1[1] - p0[1]) * u
            bx = p3[0] + (p2[0] - p3[0]) * u
            bz = p3[1] + (p2[1] - p3[1]) * u
            wx = ax + (bx - ax) * v
            wz = az + (bz - az) * v
            if scene.is_asphalt(wx, wz) or is_water_cover(wx, wz, 0.0):
                return True
            if pad_m > 0:
                vx, vz = wx - cx, wz - cz
                vl = math.hypot(vx, vz) or 1.0
                px, pz = wx + vx / vl * pad_m, wz + vz / vl * pad_m
                if scene.is_asphalt(px, pz) or is_water_cover(px, pz, 0.0):
                    return True
    return False


def find_clear_spot(scene, wx, wz, pad=1.6, max_r=12.0):
    if clear_of_asphalt(scene, wx, wz, pad=pad) and not is_water_cover(wx, wz, max(1.1, pad * 0.8)):
        return (wx, wz)
    for r in (2.0, 3.5, 5.0, 7.0, 9.0, 11.0, 13.0):
        if r > max_r + 2.0:
            break
        for k in range(8):
            a = k * math.pi / 4.0
            nx, nz = wx + r * math.cos(a), wz + r * math.sin(a)
            if clear_of_asphalt(scene, nx, nz, pad=pad) and not is_water_cover(nx, nz, max(1.1, pad * 0.8)):
                return (nx, nz)
    return None


def add_prop_safe(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        return None


# ---------------------------------------------------------------- read-only live FSB water cover lookup
_FSB_COV_CACHE = {}


def _load_cov_tile(ix, iz):
    key = (ix, iz)
    if key in _FSB_COV_CACHE:
        return _FSB_COV_CACHE[key]
    out = None
    path = f"/home/user/.cache/drivesim-map/tiles/{ix}_{iz}.fsb"
    if os.path.exists(path):
        try:
            with open(path, "rb") as f:
                data = f.read()
            if data[:4] == b"FSB1":
                jl = struct.unpack_from("<I", data, 4)[0]
                hdr = json.loads(data[8:8 + jl].decode("utf-8"))
                sec = (hdr.get("sections") or {}).get("cov")
                if sec and int(sec.get("c", 0)) == 0 and sec.get("t") == "u8":
                    off = 8 + jl + int(sec["off"])
                    out = (float(hdr["cx"]) - 250.0, float(hdr["cz"]) - 250.0,
                           int(hdr["coverN"]), data[off:off + int(sec["n"])])
        except Exception:
            out = None
    _FSB_COV_CACHE[key] = out
    return out


def is_water_cover(wx, wz, pad=0.0):
    """True if (wx, wz) is on a live FSB COVER_WATER (17) cell. Read-only tile lookup; never emits water."""
    if pad and pad > 0.0:
        p = float(pad)
        if is_water_cover(wx, wz, 0.0):
            return True
        for dx, dz in ((p, 0.0), (-p, 0.0), (0.0, p), (0.0, -p),
                       (p, p), (p, -p), (-p, p), (-p, -p)):
            if is_water_cover(wx + dx, wz + dz, 0.0):
                return True
        return False
    ix = int(math.floor(float(wx) / 500.0)) + 400
    iz = int(math.floor(float(wz) / 500.0)) + 400
    t = _load_cov_tile(ix, iz)
    if t is None:
        return False
    x0, z0, cn, cov = t
    cell = 500.0 / float(cn)
    cx = max(0, min(cn - 1, int((wx - x0) / cell)))
    cz = max(0, min(cn - 1, int((wz - z0) / cell)))
    return cov[cz * cn + cx] == 17


def _waterward_dir(wx, wz, rmin=3.0, rmax=30.0):
    """Unit direction from a dry point toward the nearest live water cover cell (for bench/board orientation)."""
    best = None
    for k in range(24):
        ang = k * math.tau / 24.0
        ux, uz = math.cos(ang), math.sin(ang)
        for d in (rmin, rmin + 1.5, rmin + 3.0, rmin + 5.0, rmin + 7.5, rmin + 10.5, rmin + 14.0, rmin + 19.0):
            if d > rmax:
                break
            if is_water_cover(wx + ux * d, wz + uz * d, 0.0):
                if best is None or d < best[0]:
                    best = (d, ux, uz)
                break
    if best is None:
        return (1.0, 0.0)
    return (best[1], best[2])


def ground_stats(scene, pts_xz):
    """Return (gmin, gmed) of FSB max_ground over points."""
    vals = []
    for wx, wz in pts_xz:
        try:
            vals.append(float(scene.fsb.surface_y(wx, wz, mode="max_ground")))
        except Exception:
            vals.append(float(scene.ground_y(wx, wz)))
    vals.sort()
    return vals[0], vals[len(vals) // 2]


def add_rm_crosswalk(scene, p0, p1, width=3.0, stripes=5):
    """Crisp German zebra crossing decals using RM_ZebraStripeDE (exempt RM_* decal, flush +0.022m)."""
    try:
        scene.mat_bank.register_solid_mat("RM_ZebraStripeDE", (0.86, 0.86, 0.84), roughness=0.72, metallic=0.0, spec=0.18)
    except Exception:
        pass
    x0, z0 = float(p0[0]), float(p0[1])
    x1, z1 = float(p1[0]), float(p1[1])
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 1.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    W = float(width)
    mm = scene.mesh
    pitch = L / max(1, stripes)
    bar_w = min(0.50, pitch * 0.55)
    nv_tiles = max(1, int(round(W / 0.70)))
    dtile = W / nv_tiles

    def road_surface_y(wx, wz):
        try:
            return float(scene.fsb.surface_y(wx, wz, mode="road"))
        except Exception:
            return float(scene.road_y(wx, wz))

    for b in range(stripes):
        u_c = (b + 0.5) * pitch
        ua, ub = u_c - bar_w * 0.5, u_c + bar_w * 0.5
        for tv in range(nv_tiles):
            va = -W * 0.5 + tv * dtile
            vb = va + dtile
            wp = [
                (x0 + ux * ua + vx * va, z0 + uz * ua + vz * va),
                (x0 + ux * ua + vx * vb, z0 + uz * ua + vz * vb),
                (x0 + ux * ub + vx * vb, z0 + uz * ub + vz * vb),
                (x0 + ux * ub + vx * va, z0 + uz * ub + vz * va),
            ]
            mc_x = sum(p[0] for p in wp) * 0.25
            mc_z = sum(p[1] for p in wp) * 0.25
            if not scene.is_asphalt(mc_x, mc_z):
                continue
            lp = []
            for wx, wz in wp:
                ry = road_surface_y(wx, wz)
                lp.append(scene.to_local(wx, ry + 0.022, wz))
            e1 = (lp[1][0] - lp[0][0], lp[1][1] - lp[0][1], lp[1][2] - lp[0][2])
            e2 = (lp[3][0] - lp[0][0], lp[3][1] - lp[0][1], lp[3][2] - lp[0][2])
            nz_c = e1[0] * e2[1] - e1[1] * e2[0]
            if nz_c < 0.0:
                lp = [lp[0], lp[3], lp[2], lp[1]]
            idxs = [mm.add_vert(*p) for p in lp]
            mm.add_face(idxs, "RM_ZebraStripeDE", uvs=[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], smooth=False)


# ---------------------------------------------------------------- lean building emitter
WALL_PALETTE = [
    "plaster_cream_de", "plaster_cream_de", "plaster_warm_de", "plaster_cream_de",
    "plaster_warm_de", "plaster_grey_de", "plaster_cream_de", "brick_red_de",
    "plaster_warm_de", "plaster_cream_de", "plaster_warm_de", "plaster_cream_de",
    "brick_red_de", "plaster_warm_de",
]


def pick_wall(bld, idx):
    bmat = (bld.get("building_material") or "").lower()
    bcol = (bld.get("building_colour") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    if "brick" in bmat or "red" in bcol:
        return "brick_red_de"
    if "concrete" in bmat or bt in ("industrial", "warehouse", "retail", "commercial"):
        return "plaster_grey_de" if idx % 2 else "concrete_conc"
    if "yellow" in bcol or "ochre" in bcol or "beige" in bcol or "cream" in bcol:
        return "plaster_warm_de"
    return WALL_PALETTE[(idx * 5 + 3) % len(WALL_PALETTE)]


def pick_roof(bld, idx):
    rshp = (bld.get("roof_shape") or "").lower()
    rcol = (bld.get("roof_colour") or "").lower()
    bt = (bld.get("building_type") or "").lower()
    h = float(bld.get("height_m") or 8.0)
    area = float(bld.get("area_m2") or 50.0)
    tags = bld.get("tags") or {}
    if "flat" in rshp or bt in ("retail", "commercial", "industrial", "warehouse", "school"):
        rtype = "flat"
    elif str(tags.get("roof:levels", "")) == "0":
        rtype = "flat"
    elif "hip" in rshp or "pyramidal" in rshp:
        rtype = "hip"
    elif "gable" in rshp or "mansard" in rshp:
        rtype = "gable"
    elif h >= 18.0 or area > 650.0 or (area >= 350.0 and h >= 9.5 and not rshp and bt in ("yes", "commercial", "retail", "industrial")) or (area >= 280.0 and str(tags.get("roof:levels", "")) == "0") or (area >= 290.0 and h >= 9.5 and not rshp and bt in ("commercial", "retail", "apartments")):
        rtype = "flat"
    else:
        rtype = "hip" if (idx % 7 == 0) else "gable"
    if rtype == "flat":
        rmat = "concrete_conc"
    elif "black" in rcol or "grey" in rcol or "gray" in rcol or "slate" in rcol or (idx % 5 == 0):
        rmat = "roof_slate_de"
    else:
        rmat = "roof_clay_de"
    return rtype, rmat


def emit_wall_window(scene, A, B, center, y0, y1, frac, w, glass_mat="THA7WindowAtlasDE",
                     frame_mat="WhiteFrameDE", frame_dx=0.16, frame_dy=0.12, proud=0.024,
                     arched=False, deep=False, shutters_mat=None, sill_mat="KS079SillStone"):
    """Framed window on wall segment A->B. Lean 2-quad by default; `deep=True` adds projecting
    stone sill, lintel, mullion cross and optional side shutters for corridor-facing houses."""
    ax, az = float(A[0]), float(A[1])
    bx, bz = float(B[0]), float(B[1])
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1.0:
        return
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    mx, mz = ax + tx * L * frac, az + tz * L * frac
    # outward normal away from center
    if (mx - center[0]) * nx + (mz - center[1]) * nz < 0.0:
        nx, nz = -nx, -nz
    # hard guard: never emit window geometry whose footprint reaches over live asphalt or water
    max_out = (proud + 0.19) if deep else (proud + 0.05)
    extra = (0.42 if (deep and shutters_mat) else 0.05)
    for du_chk in (-(w * 0.5 + frame_dx), -(w * 0.5 + frame_dx + extra), 0.0,
                   (w * 0.5 + frame_dx), (w * 0.5 + frame_dx + extra)):
        for dout_chk in (0.0, proud + 0.05, max_out):
            px_, pz_ = mx + tx * du_chk + nx * dout_chk, mz + tz * du_chk + nz * dout_chk
            if scene.is_asphalt(px_, pz_) or is_water_cover(px_, pz_, 0.0):
                return

    def wp(du, dout, wy):
        return (mx + tx * du + nx * dout, wy, mz + tz * du + nz * dout)

    aw = (center[0], 0.5 * (y0 + y1), center[1])
    if deep:
        # projecting stone sill (top + outer face + two end caps look solid from street)
        so = proud + 0.16
        sy0 = y0 - frame_dy - 0.11
        sy1 = y0 - frame_dy - 0.01
        s_half = w * 0.5 + frame_dx + 0.07
        emit_face_out(scene, [wp(-s_half, proud - 0.02, sy1), wp(s_half, proud - 0.02, sy1),
                              wp(s_half, so, sy1), wp(-s_half, so, sy1)], sill_mat, force_up=True, uv_scale=1.0)
        emit_face_out(scene, [wp(-s_half, so, sy0), wp(s_half, so, sy0),
                              wp(s_half, so, sy1), wp(-s_half, so, sy1)], sill_mat, away=aw, uv_scale=1.0)
        # Cycle 5: soft AO recess strip under sill & reveal shadow under lintel (adds crisp depth at 1:1)
        emit_face_out(scene, [wp(-s_half + 0.02, proud - 0.005, sy0 - 0.075), wp(s_half - 0.02, proud - 0.005, sy0 - 0.075),
                              wp(s_half - 0.02, proud - 0.005, sy0), wp(-s_half + 0.02, proud - 0.005, sy0)],
                      "KS079LouverDark", away=aw, uv_scale=1.0)
        # lintel bar above opening
        ly0 = y1 + frame_dy + 0.01
        ly1 = y1 + frame_dy + 0.10
        emit_face_out(scene, [wp(-s_half, proud + 0.06, ly0), wp(s_half, proud + 0.06, ly0),
                              wp(s_half, proud + 0.06, ly1), wp(-s_half, proud + 0.06, ly1)], sill_mat, away=aw, uv_scale=1.0)
        emit_face_out(scene, [wp(-w * 0.5 - frame_dx, proud + 0.01, ly0 - 0.055), wp(w * 0.5 + frame_dx, proud + 0.01, ly0 - 0.055),
                              wp(w * 0.5 + frame_dx, proud + 0.01, ly0), wp(-w * 0.5 - frame_dx, proud + 0.01, ly0)],
                      "KS079LouverDark", away=aw, uv_scale=1.0)
    # 1) outer frame (sill-like) quad slightly proud
    emit_face_out(scene, [
        wp(-w * 0.5 - frame_dx, proud, y0 - frame_dy), wp(w * 0.5 + frame_dx, proud, y0 - frame_dy),
        wp(w * 0.5 + frame_dx, proud, y1 + frame_dy), wp(-w * 0.5 - frame_dx, proud, y1 + frame_dy),
    ], frame_mat, away=aw, uv_scale=1.0)
    # 2) glass pane slightly proud of frame
    emit_face_out(scene, [
        wp(-w * 0.5, proud + 0.018, y0), wp(w * 0.5, proud + 0.018, y0),
        wp(w * 0.5, proud + 0.018, y1), wp(-w * 0.5, proud + 0.018, y1),
    ], glass_mat, away=aw, uv_scale=1.35)
    if deep:
        # 3) mullion cross bars (centre vertical + transom)
        if w >= 0.78:
            gm = proud + 0.027
            mw = 0.045
            emit_face_out(scene, [wp(-mw, gm, y0), wp(mw, gm, y0), wp(mw, gm, y1), wp(-mw, gm, y1)],
                          frame_mat, away=aw, uv_scale=1.0)
            ym = y0 + (y1 - y0) * 0.56
            emit_face_out(scene, [wp(-w * 0.5, gm, ym - 0.022), wp(w * 0.5, gm, ym - 0.022),
                                  wp(w * 0.5, gm, ym + 0.022), wp(-w * 0.5, gm, ym + 0.022)],
                          frame_mat, away=aw, uv_scale=1.0)
        # 4) projecting side shutters (louvered village shutters) if requested
        if shutters_mat:
            sw = min(0.40, max(0.24, w * 0.36))
            sx0 = w * 0.5 + frame_dx + 0.03
            sp = proud + 0.05
            for sgn in (-1.0, 1.0):
                ua = sgn * sx0
                ub = sgn * (sx0 + sw)
                emit_face_out(scene, [wp(ua, sp, y0 - frame_dy), wp(ub, sp, y0 - frame_dy),
                                      wp(ub, sp, y1 + frame_dy), wp(ua, sp, y1 + frame_dy)],
                              shutters_mat, away=aw, uv_scale=0.9)
                # Cycle 5: shutter louver slat shadow grooves (2 per shutter, crisp panel relief)
                sl_h = y1 - y0 + 2.0 * frame_dy
                for k_sl in (0.36, 0.68):
                    ys = (y0 - frame_dy) + sl_h * k_sl
                    emit_face_out(scene, [wp(ua + sgn * 0.025, sp + 0.008, ys - 0.024),
                                          wp(ub - sgn * 0.025, sp + 0.008, ys - 0.024),
                                          wp(ub - sgn * 0.025, sp + 0.008, ys + 0.024),
                                          wp(ua + sgn * 0.025, sp + 0.008, ys + 0.024)],
                                  "KS079LouverDark", away=aw, uv_scale=1.0)
    if arched:
        h_tri = w * 0.42
        emit_face_out(scene, [
            wp(-w * 0.5 - frame_dx, proud, y1), wp(w * 0.5 + frame_dx, proud, y1),
            wp(0.0, proud, y1 + h_tri + frame_dy),
        ], frame_mat, away=aw, uv_scale=1.0)
        emit_face_out(scene, [
            wp(-w * 0.5, proud + 0.018, y1), wp(w * 0.5, proud + 0.018, y1),
            wp(0.0, proud + 0.018, y1 + h_tri),
        ], glass_mat, away=aw, uv_scale=1.35)


def emit_door(scene, A, B, center, y0, height, frac, w=0.98, mat="KS079DoorWood", frame_mat="WhiteFrameDE", detailed=False):
    ax, az = float(A[0]), float(A[1])
    bx, bz = float(B[0]), float(B[1])
    dx, dz = bx - ax, bz - az
    L = math.hypot(dx, dz)
    if L < 1.0:
        return
    tx, tz = dx / L, dz / L
    nx, nz = -tz, tx
    mx, mz = ax + tx * L * frac, az + tz * L * frac
    if (mx - center[0]) * nx + (mz - center[1]) * nz < 0.0:
        nx, nz = -nx, -nz
    for du_chk in (-(w * 0.5 + 0.14), 0.0, (w * 0.5 + 0.14)):
        for dout_chk in (0.0, 0.08):
            px_, pz_ = mx + tx * du_chk + nx * dout_chk, mz + tz * du_chk + nz * dout_chk
            if scene.is_asphalt(px_, pz_) or is_water_cover(px_, pz_, 0.0):
                return

    def wp(du, dout, wy):
        return (mx + tx * du + nx * dout, wy, mz + tz * du + nz * dout)

    aw = (center[0], y0 + height * 0.5, center[1])
    if detailed:
        # Cycle 5: grounded stone threshold step + dark weather-reveal lintel above doorway
        emit_face_out(scene, [wp(-w * 0.5 - 0.18, 0.02, y0 - 0.02), wp(w * 0.5 + 0.18, 0.02, y0 - 0.02),
                              wp(w * 0.5 + 0.18, 0.20, y0 - 0.02), wp(-w * 0.5 - 0.18, 0.20, y0 - 0.02)],
                      "KS079SillStone", force_up=True, uv_scale=1.0)
        emit_face_out(scene, [wp(-w * 0.5 - 0.18, 0.20, y0 - 0.10), wp(w * 0.5 + 0.18, 0.20, y0 - 0.10),
                              wp(w * 0.5 + 0.18, 0.20, y0 - 0.02), wp(-w * 0.5 - 0.18, 0.20, y0 - 0.02)],
                      "KS079SillStone", away=aw, uv_scale=1.0)
        emit_face_out(scene, [
            wp(-w * 0.5 - 0.14, 0.030, y0 + height + 0.10), wp(w * 0.5 + 0.14, 0.030, y0 + height + 0.10),
            wp(w * 0.5 + 0.14, 0.030, y0 + height + 0.17), wp(-w * 0.5 - 0.14, 0.030, y0 + height + 0.17),
        ], "KS079LouverDark", away=aw, uv_scale=1.0)
    emit_face_out(scene, [
        wp(-w * 0.5 - 0.12, 0.024, y0), wp(w * 0.5 + 0.12, 0.024, y0),
        wp(w * 0.5 + 0.12, 0.024, y0 + height + 0.10), wp(-w * 0.5 - 0.12, 0.024, y0 + height + 0.10),
    ], frame_mat, away=aw, uv_scale=1.0)
    emit_face_out(scene, [
        wp(-w * 0.5, 0.040, y0), wp(w * 0.5, 0.040, y0),
        wp(w * 0.5, 0.040, y0 + height), wp(-w * 0.5, 0.040, y0 + height),
    ], mat, away=aw, uv_scale=0.8)


def emit_box_local(scene, W, u0, u1, v0, v1, y0, y1, mat, top=True, away=None):
    """Axis-aligned box in building local frame using emit_face_out."""
    if away is None:
        away = W((u0 + u1) * 0.5, (v0 + v1) * 0.5, (y0 + y1) * 0.5)
    # 4 sides
    emit_face_out(scene, [W(u0, v1, y0), W(u1, v1, y0), W(u1, v1, y1), W(u0, v1, y1)], mat, away=away)
    emit_face_out(scene, [W(u1, v0, y0), W(u0, v0, y0), W(u0, v0, y1), W(u1, v0, y1)], mat, away=away)
    emit_face_out(scene, [W(u1, v1, y0), W(u1, v0, y0), W(u1, v0, y1), W(u1, v1, y1)], mat, away=away)
    emit_face_out(scene, [W(u0, v0, y0), W(u0, v1, y0), W(u0, v1, y1), W(u0, v0, y1)], mat, away=away)
    if top:
        emit_face_out(scene, [W(u0, v0, y1), W(u0, v1, y1), W(u1, v1, y1), W(u1, v0, y1)], mat,
                      force_up=True)


def poly_clear_asphalt(scene, poly_pts, pad=0.30, grid=4):
    """Check that a closed polygon (list of wx,wz) has no interior/edge/pad points on live asphalt."""
    pts = list(poly_pts)
    if len(pts) > 3 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-3:
        pts = pts[:-1]
    if len(pts) < 3:
        return False
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    if scene.is_asphalt(cx, cz):
        return False
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        for iu in range(grid):
            for iv in range(grid):
                u = iu / float(grid - 1)
                v = iv / float(grid - 1)
                w0 = 1.0 - u
                w1 = u * (1.0 - v)
                w2 = u * v
                px = w0 * a[0] + w1 * b[0] + w2 * cx
                pz = w0 * a[1] + w1 * b[1] + w2 * cz
                if scene.is_asphalt(px, pz):
                    return False
                if pad > 0.0:
                    vx, vz = cx - px, cz - pz
                    vl = math.hypot(vx, vz) or 1.0
                    if scene.is_asphalt(px + vx / vl * pad, pz + vz / vl * pad):
                        return False
    return True


def emit_building_poly_exact(scene, bld, idx, rect, deep=False, sign_specs=None, register_collider=True):
    """Polygon-exact 4+ sided building emitter for irregular/L-shaped footprints whose OBB clips asphalt.
    Uses the actual footprint vertices (with small inward scale/shift search), per-edge plinth+wall bands,
    a clean polygonal flat/parapet roof with HVAC/roof-light details, street-edge windows & door, and
    exact footprint collider."""
    ov = {}
    raw_poly = bld.get("polygon_world") or []
    if len(raw_poly) < 3:
        return None
    pts0 = [(float(p[0]), float(p[1])) for p in raw_poly]
    if len(pts0) > 3 and math.hypot(pts0[0][0] - pts0[-1][0], pts0[0][1] - pts0[-1][1]) < 1e-3:
        pts0 = pts0[:-1]
    if len(pts0) < 3:
        return None
    x0r, x1r, z0r, z1r = rect if rect else (-1e9, 1e9, -1e9, 1e9)
    # Allow footprint polygons that legitimately straddle a sub-block seam by up to 18 m
    # (still strictly inside the KS-079 sector bbox).
    pad_r = 20.0
    x0r, x1r, z0r, z1r = x0r + 1.5 - pad_r, x1r - 1.5 + pad_r, z0r + 1.5 - pad_r, z1r - 1.5 + pad_r
    area = float(bld.get("area_m2") or 40.0)
    cx0 = sum(p[0] for p in pts0) / len(pts0)
    cz0 = sum(p[1] for p in pts0) / len(pts0)

    def make_pts(sc, dx, dz):
        return [(cx0 + (p[0] - cx0) * sc + dx, cz0 + (p[1] - cz0) * sc + dz) for p in pts0]

    chosen = None
    for sc in (1.0, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65):
        for rr in (0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0):
            angs = [0.0] if rr == 0.0 else [k * math.pi / 4.0 for k in range(8)]
            for ang in angs:
                dx, dz = rr * math.cos(ang), rr * math.sin(ang)
                cand = make_pts(sc, dx, dz)
                if any(not (x0r <= p[0] <= x1r and z0r <= p[1] <= z1r) for p in cand):
                    continue
                if poly_clear_asphalt(scene, cand, pad=0.30, grid=4) and not any(is_water_cover(p[0], p[1], 0.5) for p in cand):
                    chosen = (cand, cx0 + dx, cz0 + dz)
                    break
            if chosen is not None:
                break
        if chosen is not None:
            break
    if chosen is None:
        return None
    pts, cxm, czm = chosen
    if len(pts) < 3:
        return None
    n = len(pts)
    gmin, gmed = ground_stats(scene, pts + [(cxm, czm)])
    base = gmin - 0.85
    wmat = pick_wall(bld, idx)
    rtype, rmat_default = pick_roof(bld, idx)
    rtype = "flat"
    rmat = "concrete_conc"
    h_total = max(3.2, float(bld.get("height_m") or 8.0))
    eave = gmed + max(2.85, h_total - 0.35)
    ridge = eave + 0.40
    plinth_top = gmed + 0.50
    use_plinth = area >= 56.0 or h_total >= 8.6
    w0 = plinth_top if use_plinth else base
    plinth_mat = "plinth_dark_de" if wmat.startswith("plaster") or wmat.startswith("brick") else "concrete_conc"
    ctr = (cxm, gmed + 1.5, czm)

    # walls per polygon edge (skip tiny slivers < 0.35m)
    edges = []
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.35:
            continue
        if use_plinth:
            emit_face_out(scene, [(a[0], base, a[1]), (b[0], base, b[1]), (b[0], plinth_top, b[1]), (a[0], plinth_top, a[1])],
                          plinth_mat, away=ctr, uv_scale=0.5)
        emit_face_out(scene, [(a[0], w0, a[1]), (b[0], w0, b[1]), (b[0], eave, b[1]), (a[0], eave, a[1])],
                      wmat, away=ctr, uv_scale=0.38)
        edges.append((a, b, L, i))
    # polygonal roof cap from centroid (handle concave polygons safely by triangulation fan from centroid only if convex, else ear-ish via centroid—still fine if fan visible from above)
    for (a, b, L, i) in edges:
        emit_face_out(scene, [(a[0], eave, a[1]), (b[0], eave, b[1]), (cxm, eave, czm)],
                      rmat, force_up=True, uv_scale=0.4)
    # parapet ring (outer lip + cap)
    par_h = 0.30
    for (a, b, L, i) in edges:
        emit_face_out(scene, [(a[0], eave, a[1]), (b[0], eave, b[1]), (b[0], eave + par_h, b[1]), (a[0], eave + par_h, a[1])],
                      wmat, away=ctr, uv_scale=0.4)
        dx_, dz_ = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx_, nz_ = -dz_, dx_
        if (cxm - a[0]) * nx_ + (czm - a[1]) * nz_ < 0.0:
            nx_, nz_ = -nx_, -nz_
        cw = 0.28
        a2 = (a[0] - nx_ * cw, a[1] - nz_ * cw)
        b2 = (b[0] - nx_ * cw, b[1] - nz_ * cw)
        emit_face_out(scene, [(a[0], eave + par_h, a[1]), (b[0], eave + par_h, b[1]),
                              (b2[0], eave + par_h, b2[1]), (a2[0], eave + par_h, a2[1])],
                      "KS079StoneTrim", force_up=True, uv_scale=0.6)

    # roof HVAC unit for larger buildings
    if area >= 180.0:
        emit_box_local(scene, lambda u, v, wy: (cxm + u, wy, czm + v),
                       -1.5, 1.5, -1.1, 1.1, eave, eave + 0.95, "KS079SchoolMetal", top=True, away=ctr)
        emit_box_local(scene, lambda u, v, wy: (cxm + u, wy, czm + v),
                       -1.3, 1.3, -0.9, 0.9, eave + 0.95, eave + 1.05, "concrete_conc", top=True, away=ctr)

    # windows & door on top-2 longest edges
    edges.sort(key=lambda e: -e[2])
    # choose the edge facing nearest asphalt as primary shop/front edge
    best_edge = None
    best_sc = -1.0
    for (a, b, L, i) in edges[:4]:
        if L < 3.6:
            continue
        dx_, dz_ = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx_, nz_ = -dz_, dx_
        mx_, mz_ = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
        if (mx_ - cxm) * nx_ + (mz_ - czm) * nz_ < 0:
            nx_, nz_ = -nx_, -nz_
        sc_ = 0.0
        for d_o in (3.0, 6.0, 10.0, 15.0):
            if scene.is_asphalt(mx_ + nx_ * d_o, mz_ + nz_ * d_o) or is_water_cover(mx_ + nx_ * d_o, mz_ + nz_ * d_o, 0.0):
                sc_ += 1.0 + (0.4 if d_o <= 6.0 else 0.0)
        if sc_ > best_sc:
            best_sc = sc_
            best_edge = i

    wall_h = max(2.6, eave - w0)
    floors = max(1, min(4, int(round(wall_h / 2.85))))
    floor_h = wall_h / floors
    btype = (bld.get("building_type") or "").lower()
    b_shop = bool(bld.get("shop_name")) or sign_specs is not None or (btype in ("retail", "commercial", "kiosk") and area >= 85.0)
    frame_mat = "DarkMetalFrameDE" if wmat in ("plaster_grey_de", "concrete_conc") else "WhiteFrameDE"
    for (a, b, L, i) in edges[:3]:
        if L < 3.2:
            continue
        bays = max(1, min(5, int(round(L / 5.5))))
        margin = 0.9
        span = L - 2.0 * margin
        if span < 0.8:
            continue
        bw = span / bays
        ww = min(1.45, bw * 0.52)
        wh = min(1.32, floor_h * 0.46)
        for fl in range(floors):
            yc = w0 + (fl + 0.56) * floor_h
            y0 = max(w0 + 0.30, yc - wh * 0.5)
            y1 = min(eave - 0.26, yc + wh * 0.5)
            if y1 - y0 < 0.45:
                continue
            if fl == 0 and i == best_edge and b_shop:
                for bb in range(bays):
                    fr_ = (margin + (bb + 0.5) * bw) / L
                    emit_wall_window(scene, a, b, (cxm, czm), y0 - 0.12, min(eave - 0.5, y0 + 1.9),
                                     fr_, min(bw - 0.2, 2.4), frame_mat=frame_mat)
                continue
            for bb in range(bays):
                fr_ = (margin + (bb + 0.5) * bw) / L
                if fl == 0 and i == best_edge and bb == 0 and L >= 5.0 and not b_shop:
                    emit_door(scene, a, b, (cxm, czm), w0 + 0.04, min(2.05, floor_h - 0.35), fr_, frame_mat=frame_mat, detailed=bool(deep))
                else:
                    emit_wall_window(scene, a, b, (cxm, czm), y0, y1, fr_, ww, frame_mat=frame_mat, proud=0.03)

    # fascia signs on best edge
    if sign_specs and best_edge is not None:
        for (a, b, L, i) in edges:
            if i != best_edge or L < 4.0:
                continue
            dxf, dzf = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx_, nz_ = -dzf, dxf
            mx_, mz_ = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
            if (mx_ - cxm) * nx_ + (mz_ - czm) * nz_ < 0:
                nx_, nz_ = -nx_, -nz_
            for sp in sign_specs:
                key = sp.get("key")
                if not key:
                    continue
                sw = max(2.2, min(L - 1.2, float(sp.get("width", 4.6))))
                sh = float(sp.get("height", 0.56))
                fr = float(sp.get("frac", 0.5))
                half = sw * 0.5
                fr_c = max((half + 0.35) / L, min(1.0 - (half + 0.35) / L, fr))
                sx_ = a[0] + dxf * L * fr_c
                sz_ = a[1] + dzf * L * fr_c
                sy_ = min(eave - 0.55, max(w0 + 2.25, w0 + floor_h * 0.96 + float(sp.get("dy", 0.28))))
                if scene.is_asphalt(sx_ + nx_ * 0.1, sz_ + nz_ * 0.1) or is_water_cover(sx_ + nx_ * 0.1, sz_ + nz_ * 0.1, 0.0):
                    continue
                add_shop_fascia(scene, sx_, sy_, sz_, nx_, nz_, sw, sh, key, depth=0.10)

    if register_collider:
        try:
            bx_id = f"b_{idx:03d}_{bld['id'].replace('/', '_')[:20]}"
            _, met_o = kbk.oriented_rect_from_poly(pts)
            ocx, ocz = float(met_o["cx"]), float(met_o["cz"])
            oL, oW = float(met_o["length"]), float(met_o["width"])
            oyaw = math.degrees(float(met_o["yaw_rad"]))
            oca, osa = math.cos(math.radians(oyaw)), math.sin(math.radians(oyaw))
            sc_o = 1.0
            for sc_try in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58, 0.52):
                ok_o = True
                for su in (-0.42, 0.0, 0.42):
                    for sv in (-0.42, 0.0, 0.42):
                        wx_ = ocx + su * oL * sc_try * oca - sv * oW * sc_try * osa
                        wz_ = ocz + su * oL * sc_try * osa + sv * oW * sc_try * oca
                        if scene.is_asphalt(wx_, wz_):
                            ok_o = False
                            break
                    if not ok_o:
                        break
                if ok_o:
                    sc_o = sc_try
                    break
            scene.register_collision_box(bx_id, "building", ocx, ocz,
                                         oL * sc_o, oW * sc_o, oyaw, gmin, max(2.5, ridge - gmin),
                                         footprint_xz=pts)
        except Exception:
            pass
    return {"x0": min(p[0] for p in pts), "x1": max(p[0] for p in pts),
            "z0": min(p[1] for p in pts), "z1": max(p[1] for p in pts),
            "cx": cxm, "cz": czm, "L": max(3.2, max(p[0] for p in pts) - min(p[0] for p in pts)),
            "W": max(3.2, max(p[1] for p in pts) - min(p[1] for p in pts)), "yaw": 0.0}


def emit_building(scene, bld, idx, rect, ov=None, register_collider=True, deep=False, sign_specs=None):
    """Detailed 4-sided residential/commercial building from exact LoD2/OSM footprint.
    deep=True adds multi-bay framed windows, projecting stone sills/lintels, mullion crosses,
    louvered shutters, extra dormers/attic windows; sign_specs places crisp fascia signs."""
    ov = ov or {}
    poly = bld.get("polygon_world") or []
    if len(poly) < 3:
        return None
    try:
        _, met = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return None
    cxm, czm = float(met["cx"]), float(met["cz"])
    L0, W0 = float(met["length"]), float(met["width"])
    yaw = float(met["yaw_rad"])
    ca, sa = math.cos(yaw), math.sin(yaw)
    area = float(bld.get("area_m2") or met.get("area") or 40.0)
    obb_area = max(1.0, float(met.get("area") or (L0 * W0)))
    ratio = min(1.0, area / obb_area)
    scales = []
    if ratio < 0.90:
        scales.append(max(0.66, math.sqrt(max(area * 1.03, 16.0) / obb_area)))
    scales += [1.0, 0.93, 0.86, 0.78, 0.70]
    chosen = None
    for s in scales:
        L = max(3.2, L0 * s)
        W = max(3.2, W0 * s)
        corners = obb_corners_w(cxm, czm, ca, sa, L, W)
        if not corners_hit_asphalt(scene, corners, pad_m=0.95, grid_n=7):
            chosen = (L, W, corners, cxm, czm)
            break
    if chosen is None and ratio < 0.94:
        # L-shaped / irregular footprint whose OBB clips a nearby street: try small local shifts
        # (first at reduced scale, smallest radius first) while staying inside the sub-block rect.
        x0r, x1r, z0r, z1r = rect if rect else (-1e9, 1e9, -1e9, 1e9)
        s_list = [max(0.70, min(1.0, math.sqrt(max(area * 1.04, 20.0) / obb_area))), 0.92, 0.86, 0.79]
        for scf in s_list:
            L = max(3.2, L0 * scf)
            W = max(3.2, W0 * scf)
            for rr in (1.6, 3.0, 4.5, 6.0, 7.5):
                for k in range(16):
                    ang = k * math.pi / 8.0
                    tx_, tz_ = cxm + rr * math.cos(ang), czm + rr * math.sin(ang)
                    corners = obb_corners_w(tx_, tz_, ca, sa, L, W)
                    if any(not (x0r + 2.0 <= p[0] <= x1r - 2.0 and z0r + 2.0 <= p[1] <= z1r - 2.0) for p in corners):
                        continue
                    if not corners_hit_asphalt(scene, corners, pad_m=0.85, grid_n=7):
                        chosen = (L, W, corners, tx_, tz_)
                        break
                if chosen is not None:
                    break
            if chosen is not None:
                break
    if chosen is None:
        # Cycle 4 rescue: irregular / asphalt-clipped building -> try 2-box split, then polygon-exact emitter
        x0r, x1r, z0r, z1r = rect if rect else (-1e9, 1e9, -1e9, 1e9)
        h_total = max(3.2, float(bld.get("height_m") or 8.0))
        if L0 >= 10.5 and W0 >= 8.5 and len(poly) >= 5 and area >= 120.0:
            # split along longer axis into 2 sub-OBBs and emit each half at 0.90/0.88 scale if clear
            halves = []
            if L0 >= W0:
                for u0, u1 in ((-L0 * 0.5, 0.0), (0.0, L0 * 0.5)):
                    uc = (u0 + u1) * 0.5
                    hcx = cxm + uc * ca
                    hcz = czm + uc * sa
                    hL, hW = (u1 - u0) * 0.94, W0 * 0.90
                    hc = obb_corners_w(hcx, hcz, ca, sa, hL, hW)
                    halves.append((hcx, hcz, hL, hW, hc))
            else:
                for v0, v1 in ((-W0 * 0.5, 0.0), (0.0, W0 * 0.5)):
                    vc = (v0 + v1) * 0.5
                    hcx = cxm - vc * sa
                    hcz = czm + vc * ca
                    hL, hW = L0 * 0.90, (v1 - v0) * 0.94
                    hc = obb_corners_w(hcx, hcz, ca, sa, hL, hW)
                    halves.append((hcx, hcz, hL, hW, hc))
            if all((x0r + 1.5 - 20.0 <= p[0] <= x1r - 1.5 + 20.0 and z0r + 1.5 - 20.0 <= p[1] <= z1r - 1.5 + 20.0 for p in hc_)
                   and not corners_hit_asphalt(scene, hc_, pad_m=0.75, grid_n=6)
                   for (_, _, _, _, hc_) in halves):
                emitted_any = False
                for hi, (hcx, hcz, hL, hW, hc) in enumerate(halves):
                    hb = dict(bld)
                    hb["polygon_world"] = [[p[0], p[1]] for p in hc]
                    hb["area_m2"] = area * 0.5
                    hb["height_m"] = h_total
                    inf = emit_building(scene, hb, idx * 10 + hi, None, ov=ov, register_collider=register_collider,
                                        deep=deep, sign_specs=(sign_specs if hi == 0 else None))
                    if inf is not None:
                        emitted_any = True
                if emitted_any:
                    return {"x0": min(p[0] for p in corners), "x1": max(p[0] for p in corners),
                            "z0": min(p[1] for p in corners), "z1": max(p[1] for p in corners),
                            "cx": cxm, "cz": czm, "L": L0, "W": W0, "yaw": math.degrees(yaw)}
        pe = emit_building_poly_exact(scene, bld, idx, rect, deep=deep, sign_specs=sign_specs,
                                      register_collider=register_collider)
        if pe is not None:
            return pe
        return None
    L, W, corners, cxm, czm = chosen
    hl, hw = L * 0.5, W * 0.5

    def Wf(u, v, wy):
        return (cxm + u * ca - v * sa, wy, czm + u * sa + v * ca)

    # ground stats
    gpts = [(cxm, czm)] + corners + [
        ((corners[i][0] + corners[(i + 1) % 4][0]) * 0.5, (corners[i][1] + corners[(i + 1) % 4][1]) * 0.5)
        for i in range(4)
    ]
    gmin, gmed = ground_stats(scene, gpts)
    base = gmin - 0.85

    btype = (bld.get("building_type") or "").lower()
    wmat = ov.get("wall_mat") or pick_wall(bld, idx)
    rtype, rmat_default = pick_roof(bld, idx)
    rtype = ov.get("roof") or rtype
    rmat = ov.get("roof_mat") or rmat_default
    h_total = max(3.2, float(bld.get("height_m") or 8.0))
    if rtype == "gable":
        roof_h = min(3.1, max(1.55, 0.27 * min(L, W)))
        if h_total - roof_h < 2.9:
            roof_h = max(1.15, h_total - 2.9)
        eave = gmed + (h_total - roof_h)
        ridge = gmed + h_total
    elif rtype == "hip":
        roof_h = min(2.9, max(1.45, 0.25 * min(L, W)))
        if h_total - roof_h < 2.9:
            roof_h = max(1.15, h_total - 2.9)
        eave = gmed + (h_total - roof_h)
        ridge = gmed + h_total
    else:
        eave = gmed + max(2.75, h_total - 0.35)
        ridge = eave + 0.35
        roof_h = 0.35

    center_w = (cxm, gmed + 1.5, czm)
    plinth_top = gmed + 0.50
    plinth_mat = "plinth_dark_de" if wmat.startswith("plaster") or wmat.startswith("brick") else "concrete_conc"

    # 4 walls: lower plinth band + upper wall band (small houses skip separate plinth band)
    use_plinth = area >= 56.0 or h_total >= 8.6
    w0 = plinth_top if use_plinth else base
    if use_plinth:
        emit_face_out(scene, [Wf(-hl, hw, base), Wf(hl, hw, base), Wf(hl, hw, plinth_top), Wf(-hl, hw, plinth_top)], plinth_mat, away=center_w)
        emit_face_out(scene, [Wf(hl, -hw, base), Wf(-hl, -hw, base), Wf(-hl, -hw, plinth_top), Wf(hl, -hw, plinth_top)], plinth_mat, away=center_w)
        emit_face_out(scene, [Wf(hl, hw, base), Wf(hl, -hw, base), Wf(hl, -hw, plinth_top), Wf(hl, hw, plinth_top)], plinth_mat, away=center_w)
        emit_face_out(scene, [Wf(-hl, -hw, base), Wf(-hl, hw, base), Wf(-hl, hw, plinth_top), Wf(-hl, -hw, plinth_top)], plinth_mat, away=center_w)
    emit_face_out(scene, [Wf(-hl, hw, w0), Wf(hl, hw, w0), Wf(hl, hw, eave), Wf(-hl, hw, eave)], wmat, away=center_w)
    emit_face_out(scene, [Wf(hl, -hw, w0), Wf(-hl, -hw, w0), Wf(-hl, -hw, eave), Wf(hl, -hw, eave)], wmat, away=center_w)
    emit_face_out(scene, [Wf(hl, hw, w0), Wf(hl, -hw, w0), Wf(hl, -hw, eave), Wf(hl, hw, eave)], wmat, away=center_w)
    emit_face_out(scene, [Wf(-hl, -hw, w0), Wf(-hl, hw, w0), Wf(-hl, hw, eave), Wf(-hl, -hw, eave)], wmat, away=center_w)

    # Roof
    ovh = 0.34
    if rtype == "flat":
        emit_face_out(scene, [Wf(-hl, -hw, eave), Wf(-hl, hw, eave), Wf(hl, hw, eave), Wf(hl, -hw, eave)],
                      rmat, force_up=True)
        # Cycle 4: continuous parapet coping lip around flat roofs + HVAC / skylight monitor on larger roofs
        par_h = 0.26
        par_w = 0.24 if area >= 140.0 else 0.0
        if par_w > 0.0:
            for (ua, ub, va, vb) in (
                (-hl, hl, hw - par_w, hw), (-hl, hl, -hw, -hw + par_w),
                (-hl, -hl + par_w, -hw, hw), (hl - par_w, hl, -hw, hw),
            ):
                emit_box_local(scene, Wf, ua, ub, va, vb, eave - 0.02, eave + par_h, "KS079StoneTrim", top=True, away=center_w)
        if area >= 170.0:
            # HVAC rooftop unit + duct box
            uc_h, vc_h = L * 0.14, -W * 0.10
            emit_box_local(scene, Wf, uc_h - 1.35, uc_h + 1.35, vc_h - 0.95, vc_h + 0.95,
                           eave, eave + 0.88, "KS079SchoolMetal", top=True, away=center_w)
            emit_box_local(scene, Wf, uc_h - 0.85, uc_h + 0.85, vc_h - 0.55, vc_h + 0.55,
                           eave + 0.88, eave + 1.02, "KS079SchoolMetal", top=True, away=center_w)
            # Skylight monitor bay
            uc_s, vc_s = -L * 0.16, W * 0.08
            emit_box_local(scene, Wf, uc_s - 1.5, uc_s + 1.5, vc_s - 0.65, vc_s + 0.65,
                           eave, eave + 0.32, "SpandrelPanelDE", top=True, away=center_w)
            emit_box_local(scene, Wf, uc_s - 1.55, uc_s + 1.55, vc_s - 0.70, vc_s + 0.70,
                           eave + 0.32, eave + 0.40, "KS079StoneTrim", top=True, away=center_w)
        elif area >= 60.0:
            # low roof hatch on mid-size flat roofs
            emit_box_local(scene, Wf, -0.55, 0.55, -0.55, 0.55, eave, eave + 0.38, "plinth_dark_de", top=True, away=center_w)
    elif rtype == "gable":
        ye = eave - 0.08
        # gable end walls (slightly inset overhang roof hides top)
        emit_face_out(scene, [Wf(hl, hw, eave), Wf(hl, -hw, eave), Wf(hl, 0.0, ridge)], wmat, away=center_w)
        emit_face_out(scene, [Wf(-hl, -hw, eave), Wf(-hl, hw, eave), Wf(-hl, 0.0, ridge)], wmat, away=center_w)
        # roof slopes
        emit_face_out(scene, [Wf(-hl - ovh, hw + ovh, ye), Wf(hl + ovh, hw + ovh, ye),
                              Wf(hl + ovh, 0.0, ridge), Wf(-hl - ovh, 0.0, ridge)], rmat,
                      away=(cxm, eave - 1.5, czm), uv_scale=0.42)
        emit_face_out(scene, [Wf(hl + ovh, -hw - ovh, ye), Wf(-hl - ovh, -hw - ovh, ye),
                              Wf(-hl - ovh, 0.0, ridge), Wf(hl + ovh, 0.0, ridge)], rmat,
                      away=(cxm, eave - 1.5, czm), uv_scale=0.42)
        # dormer (charming village roofscape, only medium/large houses; corridor houses get priority)
        if roof_h >= 1.65 and W >= 6.2 and L >= 7.0 and area >= 68.0 and (idx % 4 == 0 or (deep and idx % 2 == 0)):
            ud = L * (0.17 if (idx % 2 == 0) else -0.17)
            vf = 0.25 * W
            y_roof = ye + (ridge - ye) * max(0.05, 1.0 - vf / (hw + ovh))
            ydf0 = max(eave + 0.25, y_roof - 0.15)
            ydf1 = ydf0 + 1.25
            dw = 0.82
            aw_d = (cxm, ydf0 - 0.5, czm)
            emit_face_out(scene, [Wf(ud - dw, vf, ydf0), Wf(ud + dw, vf, ydf0),
                                  Wf(ud + dw, vf, ydf1), Wf(ud - dw, vf, ydf1)], wmat, away=aw_d)
            emit_face_out(scene, [Wf(ud - 0.50, vf + 0.03, ydf0 + 0.18), Wf(ud + 0.50, vf + 0.03, ydf0 + 0.18),
                                  Wf(ud + 0.50, vf + 0.03, ydf0 + 1.02), Wf(ud - 0.50, vf + 0.03, ydf0 + 1.02)],
                          "WhiteFrameDE", away=(cxm, ydf0, czm), uv_scale=1.0)
            emit_face_out(scene, [Wf(ud - 0.42, vf + 0.045, ydf0 + 0.26), Wf(ud + 0.42, vf + 0.045, ydf0 + 0.26),
                                  Wf(ud + 0.42, vf + 0.045, ydf0 + 0.94), Wf(ud - 0.42, vf + 0.045, ydf0 + 0.94)],
                          "THA7WindowAtlasDE", away=(cxm, ydf0, czm), uv_scale=1.35)
            # mini gable roof on dormer
            yr_d = ydf1 + 0.36
            v_back = vf + 1.45
            emit_face_out(scene, [Wf(ud - dw - 0.10, vf - 0.16, ydf1 - 0.02), Wf(ud, vf - 0.16, yr_d),
                                  Wf(ud, v_back, yr_d), Wf(ud - dw - 0.10, v_back, ydf1 - 0.02)], rmat,
                          away=(cxm, ydf1 - 0.8, czm), uv_scale=0.5)
            emit_face_out(scene, [Wf(ud + dw + 0.10, vf - 0.16, ydf1 - 0.02), Wf(ud, vf - 0.16, yr_d),
                                  Wf(ud, v_back, yr_d), Wf(ud + dw + 0.10, v_back, ydf1 - 0.02)], rmat,
                          away=(cxm, ydf1 - 0.8, czm), uv_scale=0.5)
            emit_face_out(scene, [Wf(ud - dw, vf, ydf1), Wf(ud + dw, vf, ydf1), Wf(ud, vf, yr_d)], wmat,
                          away=(cxm, ydf1 - 0.3, czm), uv_scale=0.5)
    else:  # hip
        ye = eave - 0.08
        r = max(0.25, hl - hw * 0.82)
        emit_face_out(scene, [Wf(-hl - ovh, hw + ovh, ye), Wf(hl + ovh, hw + ovh, ye),
                              Wf(r, 0.0, ridge), Wf(-r, 0.0, ridge)], rmat,
                      away=(cxm, eave - 1.5, czm), uv_scale=0.42)
        emit_face_out(scene, [Wf(hl + ovh, -hw - ovh, ye), Wf(-hl - ovh, -hw - ovh, ye),
                              Wf(-r, 0.0, ridge), Wf(r, 0.0, ridge)], rmat,
                      away=(cxm, eave - 1.5, czm), uv_scale=0.42)
        emit_face_out(scene, [Wf(hl + ovh, hw + ovh, ye), Wf(hl + ovh, -hw - ovh, ye), Wf(r, 0.0, ridge)], rmat,
                      away=(cxm, eave - 1.5, czm), uv_scale=0.42)
        emit_face_out(scene, [Wf(-hl - ovh, -hw - ovh, ye), Wf(-hl - ovh, hw + ovh, ye), Wf(-r, 0.0, ridge)], rmat,
                      away=(cxm, eave - 1.5, czm), uv_scale=0.42)

    # Chimney on pitched roofs (medium/large buildings only)
    if rtype in ("gable", "hip") and area >= 78.0 and (idx % 3 == 0):
        uc = L * (-0.16 if (idx % 4 == 0) else 0.19)
        if rtype == "gable":
            yc_bot = ridge - 1.3
            yc_top = ridge + 0.85
        else:
            yc_bot = ridge - 1.1
            yc_top = ridge + 0.80
        emit_box_local(scene, Wf, uc - 0.30, uc + 0.30, -0.30, 0.30, yc_bot, yc_top, "plinth_dark_de", top=True)

    # Fenestration (budget-adaptive: dense hillside houses get crisp 1-2 bay window fronts;
    # corridor `deep` houses upgrade to multi-bay framed windows with sills/lintels/shutters)
    wall_h = max(2.6, eave - w0)
    if area < 64.0 and h_total < 9.5:
        floors = 1
    elif area < 120.0:
        floors = min(2, max(1, int(round(wall_h / 2.85))))
    else:
        floors = max(1, min(4, int(round(wall_h / 2.85))))
    floor_h = wall_h / floors
    if L < 12.5:
        bay_long = 1
    elif L < 21.0:
        bay_long = 2
    else:
        bay_long = min(3, int(round(L / 8.5)))
    bay_short = 1 if area >= 110.0 else 0
    if area < 64.0:
        bay_long = 1
        bay_short = 0
    if deep:
        if area >= 55.0 or L >= 11.5:
            if L >= 15.0:
                bay_long = max(bay_long, 3)
            elif L >= 8.5:
                bay_long = max(bay_long, 2)
            if W >= 6.4 and area >= 76.0:
                bay_short = max(bay_short, 1)
        bay_long = min(bay_long, max(1, int(L / 4.0)))
        if bay_short and W < 4.8:
            bay_short = 0
    frame_mat = "DarkMetalFrameDE" if wmat in ("plaster_grey_de", "concrete_conc") else "WhiteFrameDE"
    b_shop = bool(bld.get("shop_name")) or (ov.get("shopfront") is True) or (sign_specs is not None) or (
        btype in ("retail", "commercial", "mixed", "kiosk") and area >= 85.0)

    faces = [
        ((-hl, hw), (hl, hw), L, bay_long, 0),   # +v south
        ((hl, -hw), (-hl, -hw), L, bay_long, 1),  # -v north
        ((hl, hw), (hl, -hw), W, bay_short, 2),   # +u east
        ((-hl, -hw), (-hl, hw), W, bay_short, 3),  # -u west
    ]

    # choose street-facing face by sampling live asphalt proximity along each face outward normal
    def pick_shop_face():
        best = (0.0, 0)
        for (pa, pb, Lf, bays, fidx) in faces:
            if Lf < 3.0:
                continue
            Aw = Wf(pa[0], pa[1], 0.0)
            Bw = Wf(pb[0], pb[1], 0.0)
            ax_, az_ = Aw[0], Aw[2]
            dxf, dzf = (Bw[0] - ax_) / Lf, (Bw[2] - az_) / Lf
            nx_, nz_ = -dzf, dxf
            mx_, mz_ = ax_ + dxf * Lf * 0.5, az_ + dzf * Lf * 0.5
            if (mx_ - cxm) * nx_ + (mz_ - czm) * nz_ < 0.0:
                nx_, nz_ = -nx_, -nz_
            score = 0.0
            for fr_ in (0.25, 0.5, 0.75):
                px0, pz0 = ax_ + dxf * Lf * fr_, az_ + dzf * Lf * fr_
                for d_out in (3.0, 6.0, 10.0, 15.0):
                    try:
                        if scene.is_asphalt(px0 + nx_ * d_out, pz0 + nz_ * d_out) or is_water_cover(px0 + nx_ * d_out, pz0 + nz_ * d_out, 0.0):
                            score += 1.0 + (0.4 if d_out <= 6.0 else 0.0)
                    except Exception:
                        pass
            if score > best[0]:
                best = (score, fidx)
        return best[1]

    shop_face = pick_shop_face() if (b_shop or sign_specs) else 0
    # deep window style & shutter colour (natural weathered Hessian hues, Cycle 4 muted palette)
    deep_win = bool(deep and area >= 44.0 and L >= 5.0 and not (btype in ("industrial", "warehouse", "retail") and area > 500.0))
    shutter_mat = None
    if deep_win and not wmat.startswith("brick") and wmat not in ("concrete_conc", "plaster_grey_de"):
        shutter_mat = ("KS079ShutterGreen", "KS079ShutterWood", "KS079ShutterGrey", "KS079ShutterBurgundy")[idx % 4]
    elif deep_win and wmat.startswith("brick"):
        shutter_mat = "KS079ShutterWood" if idx % 3 == 0 else None

    for (pa, pb, Lf, bays, fidx) in faces:
        if bays <= 0 or Lf < 2.8:
            continue
        margin = 0.85 if Lf > 5.5 else 0.45
        span = Lf - 2.0 * margin
        if span < 0.6:
            continue
        bay_w = span / bays
        ww = min(1.42, bay_w * 0.52)
        wh = min(1.32, floor_h * 0.48)
        if deep_win:
            ww = min(1.50, bay_w * 0.48)
            wh = min(1.38, floor_h * 0.46)
        A_w = Wf(pa[0], pa[1], 0.0)
        B_w = Wf(pb[0], pb[1], 0.0)
        A_xz, B_xz = (A_w[0], A_w[2]), (B_w[0], B_w[2])
        for fl in range(floors):
            yc = w0 + (fl + 0.56) * floor_h
            y0 = max(w0 + 0.30, yc - wh * 0.5)
            y1 = min(eave - 0.24, yc + wh * 0.5)
            if y1 - y0 < 0.45:
                continue
            if fl == 0 and fidx == shop_face and b_shop:
                # enriched commercial storefront: glazing bays + recessed portal door + striped fabric awning + menu board
                dxf, dzf = (B_xz[0] - A_xz[0]) / Lf, (B_xz[1] - A_xz[1]) / Lf
                nx, nz = -dzf, dxf
                if (A_xz[0] - cxm) * nx + (A_xz[1] - czm) * nz < 0:
                    nx, nz = -nx, -nz
                y_gl0 = y0 - 0.15
                y_gl1 = min(eave - 0.50, y0 + 1.85)
                door_bay = bays // 2 if bays >= 2 else 0
                for b in range(bays):
                    fr_ = (margin + (b + 0.5) * bay_w) / Lf
                    if b == door_bay:
                        # Cycle 5: recessed glass entrance portal with dark jamb reveal strips, transom bar & pull handle
                        emit_wall_window(scene, A_xz, B_xz, (cxm, czm), w0 + 0.05, min(eave - 0.45, w0 + 2.25),
                                         fr_, min(bay_w * 0.58, 1.55), glass_mat="THA7WindowAtlasDE",
                                         frame_mat="KS079SchoolMetal", frame_dx=0.14, frame_dy=0.10, proud=0.04)
                        mx_d = A_xz[0] + dxf * Lf * fr_
                        mz_d = A_xz[1] + dzf * Lf * fr_
                        pw = min(bay_w * 0.58, 1.55) * 0.5 + 0.14
                        # dark interior reveal strips on both jambs + transom (visible depth at 1:1)
                        for j_sgn in (-1.0, 1.0):
                            ja = mx_d + dxf * pw * j_sgn + nx * 0.048
                            jz = mz_d + dzf * pw * j_sgn + nz * 0.048
                            emit_face_out(scene, [(ja - dxf * 0.075, w0 + 0.06, jz - dzf * 0.075),
                                                  (ja + dxf * 0.075, w0 + 0.06, jz + dzf * 0.075),
                                                  (ja + dxf * 0.075, w0 + 2.22, jz + dzf * 0.075),
                                                  (ja - dxf * 0.075, w0 + 2.22, jz - dzf * 0.075)],
                                          "KS079LouverDark", away=(cxm, w0 + 1.0, czm), uv_scale=1.0)
                        # center vertical pull / mullion
                        p_b0 = (mx_d - nx * 0.05, w0 + 0.25, mz_d - nz * 0.05)
                        p_b1 = (mx_d + nx * 0.05, w0 + 0.25, mz_d + nz * 0.05)
                        p_b2 = (mx_d + nx * 0.05, w0 + 2.15, mz_d + nz * 0.05)
                        p_b3 = (mx_d - nx * 0.05, w0 + 2.15, mz_d - nz * 0.05)
                        emit_face_out(scene, [p_b0, p_b1, p_b2, p_b3], "KS079SchoolMetal", away=(mx_d + dxf, w0 + 1.0, mz_d + dzf), uv_scale=0.8)
                        # door transom bar + vertical pull handle
                        emit_face_out(scene, [(mx_d - dxf * pw + nx * 0.062, w0 + 2.10, mz_d - dzf * pw + nz * 0.062),
                                              (mx_d + dxf * pw + nx * 0.062, w0 + 2.10, mz_d + dzf * pw + nz * 0.062),
                                              (mx_d + dxf * pw + nx * 0.062, w0 + 2.17, mz_d + dzf * pw + nz * 0.062),
                                              (mx_d - dxf * pw + nx * 0.062, w0 + 2.17, mz_d - dzf * pw + nz * 0.062)],
                                      "KS079SchoolMetal", away=(cxm, w0 + 2.1, czm), uv_scale=1.0)
                        emit_face_out(scene, [(mx_d + dxf * 0.11 + nx * 0.064, w0 + 0.92, mz_d + dzf * 0.11 + nz * 0.064),
                                              (mx_d + dxf * 0.14 + nx * 0.064, w0 + 0.92, mz_d + dzf * 0.14 + nz * 0.064),
                                              (mx_d + dxf * 0.14 + nx * 0.064, w0 + 1.42, mz_d + dzf * 0.14 + nz * 0.064),
                                              (mx_d + dxf * 0.11 + nx * 0.064, w0 + 1.42, mz_d + dzf * 0.11 + nz * 0.064)],
                                      "GalvSteelDE", away=(cxm, w0 + 1.2, czm), uv_scale=1.0)
                    else:
                        emit_wall_window(scene, A_xz, B_xz, (cxm, czm), y_gl0, y_gl1,
                                         fr_, min(bay_w - 0.18, 2.35), frame_mat=frame_mat)
                        mx_m = A_xz[0] + dxf * Lf * fr_
                        mz_m = A_xz[1] + dzf * Lf * fr_
                        # thin mullion divider + lower stall-riser panel on wide shop panes
                        if deep or b == 1:
                            emit_face_out(scene, [(mx_m - dxf * 0.03 + nx * 0.028, y_gl0, mz_m - dzf * 0.03 + nz * 0.028),
                                                  (mx_m + dxf * 0.03 + nx * 0.028, y_gl0, mz_m + dzf * 0.03 + nz * 0.028),
                                                  (mx_m + dxf * 0.03 + nx * 0.028, y_gl1, mz_m + dzf * 0.03 + nz * 0.028),
                                                  (mx_m - dxf * 0.03 + nx * 0.028, y_gl1, mz_m - dzf * 0.03 + nz * 0.028)],
                                          frame_mat, away=(cxm, 2.0, czm), uv_scale=1.0)
                        # stone stall riser under shop window glazing
                        pw_ = min(bay_w - 0.18, 2.35) * 0.5 + 0.14
                        emit_face_out(scene, [(mx_m - dxf * pw_ + nx * 0.032, y_gl0 - 0.36, mz_m - dzf * pw_ + nz * 0.032),
                                              (mx_m + dxf * pw_ + nx * 0.032, y_gl0 - 0.36, mz_m + dzf * pw_ + nz * 0.032),
                                              (mx_m + dxf * pw_ + nx * 0.032, y_gl0, mz_m + dzf * pw_ + nz * 0.032),
                                              (mx_m - dxf * pw_ + nx * 0.032, y_gl0, mz_m - dzf * pw_ + nz * 0.032)],
                                      "plinth_dark_de", away=(cxm, w0 + 0.4, czm), uv_scale=0.6)
                # striped fabric awning (3 alternating colour panels sloping out from facade)
                aw_pairs = [
                    ("KS079AwningRed", "KS079AwningCream"),
                    ("KS079AwningBlue", "KS079AwningCream"),
                    ("KS079AwningGreen", "KS079AwningCream"),
                    ("KS079AwningBurgundy", "KS079AwningCream"),
                ]
                aw_a, aw_b = aw_pairs[idx % 4]
                ya0 = min(eave - 0.55, y0 + 1.95)
                ya1 = ya0 + 0.44
                out_d = 0.46
                u_start, u_end = 0.55, Lf - 0.55
                n_stripes = max(3, min(9, int(round((u_end - u_start) / 1.65))))
                for si in range(n_stripes):
                    t0 = u_start + (u_end - u_start) * si / n_stripes
                    t1 = u_start + (u_end - u_start) * (si + 1) / n_stripes
                    # never extend awning where it would overhang live asphalt
                    um = 0.5 * (t0 + t1)
                    amx = A_xz[0] + dxf * um + nx * (out_d + 0.08)
                    amz = A_xz[1] + dzf * um + nz * (out_d + 0.08)
                    if scene.is_asphalt(amx, amz):
                        continue
                    q0 = (A_xz[0] + dxf * t0 + nx * 0.05, ya1, A_xz[1] + dzf * t0 + nz * 0.05)
                    q1 = (A_xz[0] + dxf * t1 + nx * 0.05, ya1, A_xz[1] + dzf * t1 + nz * 0.05)
                    q2 = (A_xz[0] + dxf * t1 + nx * out_d, ya0 - 0.24, A_xz[1] + dzf * t1 + nz * out_d)
                    q3 = (A_xz[0] + dxf * t0 + nx * out_d, ya0 - 0.24, A_xz[1] + dzf * t0 + nz * out_d)
                    emit_face_out(scene, [q0, q1, q2, q3], (aw_a if si % 2 == 0 else aw_b), away=(cxm, ya0, czm), uv_scale=1.0)
                # hanging fold valance along street edge of awning
                v0 = (A_xz[0] + dxf * u_start + nx * out_d, ya0 - 0.24, A_xz[1] + dzf * u_start + nz * out_d)
                v1 = (A_xz[0] + dxf * u_end + nx * out_d, ya0 - 0.24, A_xz[1] + dzf * u_end + nz * out_d)
                v2 = (v1[0], ya0 - 0.52, v1[2])
                v3 = (v0[0], ya0 - 0.52, v0[2])
                if not any(scene.is_asphalt(p[0], p[2]) for p in (v0, v1)):
                    emit_face_out(scene, [v0, v1, v2, v3], aw_a, away=(cxm, ya0 - 0.3, czm), uv_scale=1.0)
                # wall-mounted menu / opening-hours board beside entrance (if present in atlas)
                menu_key = "menu" if "menu" in (getattr(scene, "_sign_atlas_rows", {}) or {}) else ("notice" if "notice" in (getattr(scene, "_sign_atlas_rows", {}) or {}) else None)
                if menu_key and Lf >= 7.5:
                    mb_fr = 0.14 if door_bay != 0 else 0.86
                    mb_x = A_xz[0] + dxf * Lf * mb_fr
                    mb_z = A_xz[1] + dzf * Lf * mb_fr
                    if not scene.is_asphalt(mb_x + nx * 0.2, mb_z + nz * 0.2):
                        add_shop_fascia(scene, mb_x, w0 + 1.48, mb_z, nx, nz, 2.05, 0.40, menu_key, depth=0.07)
                continue
            for b in range(bays):
                fr_ = (margin + (b + 0.5) * bay_w) / Lf
                if fl == 0 and fidx == shop_face and b == 0 and Lf >= 5.0 and area >= 42.0 and not b_shop:
                    emit_door(scene, A_xz, B_xz, (cxm, czm), w0 + 0.04, min(2.05, floor_h - 0.35), fr_,
                              mat="KS079DoorWood", frame_mat=frame_mat, detailed=deep_win)
                else:
                    use_shut = (shutter_mat is not None) and (fl >= 1) and (bays >= 2 or Lf >= 7.5) and (1.35 <= ww <= 1.55)
                    emit_wall_window(scene, A_xz, B_xz, (cxm, czm), y0, y1, fr_, ww, frame_mat=frame_mat,
                                     deep=deep_win, shutters_mat=(shutter_mat if use_shut else None),
                                     proud=(0.035 if deep_win else 0.024))
        # gable attic window on deep corridor houses
        if deep_win and rtype == "gable" and roof_h >= 2.0 and L >= 7.0 and fidx in (2, 3):
            yg0 = eave + 0.38
            yg1 = min(ridge - 0.25, eave + 1.28)
            if yg1 - yg0 >= 0.55:
                emit_wall_window(scene, A_xz, B_xz, (cxm, czm), yg0, yg1, 0.5, 0.72,
                                 frame_mat=frame_mat, proud=0.03)

    # crisp fascia signage on the street-facing face
    if sign_specs:
        for (pa, pb, Lf, bays, fidx) in faces:
            if fidx != shop_face or Lf < 4.0:
                continue
            A_w = Wf(pa[0], pa[1], 0.0)
            B_w = Wf(pb[0], pb[1], 0.0)
            ax_, az_ = A_w[0], A_w[2]
            dxf, dzf = (B_w[0] - ax_) / Lf, (B_w[2] - az_) / Lf
            nx_, nz_ = -dzf, dxf
            mx_, mz_ = ax_ + dxf * Lf * 0.5, az_ + dzf * Lf * 0.5
            if (mx_ - cxm) * nx_ + (mz_ - czm) * nz_ < 0.0:
                nx_, nz_ = -nx_, -nz_
            for sp in sign_specs:
                key = sp.get("key")
                if not key:
                    continue
                sw = min(Lf - 1.2, float(sp.get("width", 4.6)))
                sh = float(sp.get("height", 0.56))
                fr = float(sp.get("frac", 0.5))
                sw = max(2.2, sw)
                # stay inside the facade segment
                half = sw * 0.5
                fr_c = max((half + 0.35) / Lf, min(1.0 - (half + 0.35) / Lf, fr))
                sx_ = ax_ + dxf * Lf * fr_c
                sz_ = az_ + dzf * Lf * fr_c
                sy_ = min(eave - 0.55, max(w0 + 2.25, w0 + floor_h * 0.96 + float(sp.get("dy", 0.28))))
                # verify sign footprint clear of live asphalt & water
                if scene.is_asphalt(sx_ + nx_ * 0.1, sz_ + nz_ * 0.1) or is_water_cover(sx_ + nx_ * 0.1, sz_ + nz_ * 0.1, 0.0):
                    continue
                add_shop_fascia(scene, sx_, sy_, sz_, nx_, nz_, sw, sh, key, depth=0.10)

    if register_collider:
        try:
            bx_id = f"b_{idx:03d}_{bld['id'].replace('/', '_')[:20]}"
            scene.register_collision_box(bx_id, "building", cxm, czm, L, W, math.degrees(yaw),
                                         gmin, max(2.5, ridge - gmin), footprint_xz=corners)
        except Exception:
            pass
    return {"x0": min(p[0] for p in corners), "x1": max(p[0] for p in corners),
            "z0": min(p[1] for p in corners), "z1": max(p[1] for p in corners),
            "cx": cxm, "cz": czm, "L": L, "W": W, "yaw": math.degrees(yaw)}


def emit_garage(scene, bld, idx):
    """Very lean flat-roofed garage/shed box (~24 verts) for secondary street realism."""
    poly = bld.get("polygon_world") or []
    if len(poly) < 3:
        return False
    try:
        _, met = kbk.oriented_rect_from_poly(poly)
    except Exception:
        return False
    cxm, czm = float(met["cx"]), float(met["cz"])
    L0, W0 = float(met["length"]), float(met["width"])
    area = float(bld.get("area_m2") or 16.0)
    if area < 12.0 or L0 < 2.2 or W0 < 2.2:
        return False
    sc = min(1.0, math.sqrt(max(area * 1.05, 10.0) / max(1.0, L0 * W0)))
    L = max(2.4, L0 * sc)
    W = max(2.4, W0 * sc)
    yaw = float(met["yaw_rad"])
    ca, sa = math.cos(yaw), math.sin(yaw)
    corners = obb_corners_w(cxm, czm, ca, sa, L, W)
    if corners_hit_asphalt(scene, corners, pad_m=0.85, grid_n=5):
        return False
    hl, hw = L * 0.5, W * 0.5

    def Wf(u, v, wy):
        return (cxm + u * ca - v * sa, wy, czm + u * sa + v * ca)

    gmin, gmed = ground_stats(scene, [(cxm, czm)] + corners)
    base = gmin - 0.65
    h = max(2.3, min(3.4, float(bld.get("height_m") or 2.8)))
    top = gmed + h
    wmat = "plaster_grey_de" if idx % 3 else "concrete_conc"
    cw = (cxm, gmed + 0.5, czm)
    emit_face_out(scene, [Wf(-hl, hw, base), Wf(hl, hw, base), Wf(hl, hw, top), Wf(-hl, hw, top)], wmat, away=cw)
    emit_face_out(scene, [Wf(hl, -hw, base), Wf(-hl, -hw, base), Wf(-hl, -hw, top), Wf(hl, -hw, top)], wmat, away=cw)
    emit_face_out(scene, [Wf(hl, hw, base), Wf(hl, -hw, base), Wf(hl, -hw, top), Wf(hl, hw, top)], wmat, away=cw)
    emit_face_out(scene, [Wf(-hl, -hw, base), Wf(-hl, hw, base), Wf(-hl, hw, top), Wf(-hl, -hw, top)], wmat, away=cw)
    emit_face_out(scene, [Wf(-hl, -hw, top), Wf(-hl, hw, top), Wf(hl, hw, top), Wf(hl, -hw, top)], "concrete_conc", force_up=True)
    # garage door on +v face
    if L >= 3.0:
        emit_face_out(scene, [Wf(-L * 0.32, hw + 0.02, gmed + 0.05), Wf(L * 0.32, hw + 0.02, gmed + 0.05),
                              Wf(L * 0.32, hw + 0.02, min(top - 0.15, gmed + 2.15)), Wf(-L * 0.32, hw + 0.02, min(top - 0.15, gmed + 2.15))],
                      "plinth_dark_de", away=cw)

    def W0(u, v, wy):
        return Wf(u, v, wy)
    return True


# ---------------------------------------------------------------- bespoke heroes
def build_st_johannis_kirche(scene):
    """St. Johannis Kirche Wolfsanger (baroque 1725 Saalbau, eingestellter Westturm ~25m hood, polygonal choir)
    with Kirchplatz cobble plaza, low churchyard wall and trees."""
    cx, cz = 9213.86, -8363.25
    yaw = 8.57
    Wp = make_frame(cx, cz, yaw)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def W(u, v, wy):
        return (cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    gmin, gmed = ground_stats(scene, [(9210, -8363), (9220, -8361), (9200, -8367), (9226, -8360), (9213, -8370)])
    base = gmin - 1.1
    stone = "stone_wall_de"
    slate = "roof_slate_de"
    trim = "KS079StoneTrim"
    glass = "THA7WindowAtlasDE"
    c_mid = (cx, gmed + 3.0, cz)

    # ---- Nave box u[-15.2, +9.9], v[-6.15, +6.15]
    uL, uR, hd = -15.2, 9.9, 6.15
    eave = gmed + 7.3
    ridge = gmed + 13.3
    # long south (+v) & north (-v) walls
    emit_face_out(scene, [W(uL, hd, base), W(uR, hd, base), W(uR, hd, eave), W(uL, hd, eave)], stone, away=c_mid, uv_scale=0.35)
    emit_face_out(scene, [W(uR, -hd, base), W(uL, -hd, base), W(uL, -hd, eave), W(uR, -hd, eave)], stone, away=c_mid, uv_scale=0.35)
    # plinth band proud 0.06
    for side in (1, -1):
        vv = side * (hd + 0.05)
        pts = [W(uL, vv, base), W(uR, vv, base), W(uR, vv, gmed + 1.0), W(uL, vv, gmed + 1.0)]
        emit_face_out(scene, pts, "plinth_dark_de", away=c_mid, uv_scale=0.5)
    # west wall (gable) and east gable triangle
    emit_face_out(scene, [W(uL, -hd, base), W(uL, hd, base), W(uL, hd, eave), W(uL, -hd, eave)], stone, away=c_mid, uv_scale=0.35)
    emit_face_out(scene, [W(uL, -hd, eave), W(uL, hd, eave), W(uL, 0.0, ridge)], stone, away=c_mid, uv_scale=0.35)
    emit_face_out(scene, [W(uR, hd, eave), W(uR, -hd, eave), W(uR, 0.0, ridge)], stone, away=c_mid, uv_scale=0.35)
    # steep slate gable roof with overhang
    ov = 0.55
    ye = eave - 0.14
    emit_face_out(scene, [W(uL - ov, hd + ov, ye), W(uR + ov, hd + ov, ye), W(uR + ov, 0.0, ridge + 0.12), W(uL - ov, 0.0, ridge + 0.12)],
                  slate, away=(cx, eave - 2.0, cz), uv_scale=0.30)
    emit_face_out(scene, [W(uR + ov, -hd - ov, ye), W(uL - ov, -hd - ov, ye), W(uL - ov, 0.0, ridge + 0.12), W(uR + ov, 0.0, ridge + 0.12)],
                  slate, away=(cx, eave - 2.0, cz), uv_scale=0.30)
    # ridge cap
    emit_face_out(scene, [W(uL - ov, 0.34, ridge - 0.06), W(uR + ov, 0.34, ridge - 0.06), W(uR + ov, 0.0, ridge + 0.46), W(uL - ov, 0.0, ridge + 0.46)],
                  "plinth_dark_de", away=(cx, ridge - 0.5, cz), uv_scale=1.0)
    emit_face_out(scene, [W(uR + ov, -0.34, ridge - 0.06), W(uL - ov, -0.34, ridge - 0.06), W(uL - ov, 0.0, ridge + 0.46), W(uR + ov, 0.0, ridge + 0.46)],
                  "plinth_dark_de", away=(cx, ridge - 0.5, cz), uv_scale=1.0)

    # nave windows + buttresses
    for side in (1, -1):
        A = (W(uL, side * hd, 0.0)[0], W(uL, side * hd, 0.0)[2])
        B = (W(uR, side * hd, 0.0)[0], W(uR, side * hd, 0.0)[2])
        for u_w in (-7.3, -4.3, -1.3, 1.7, 4.7):
            fr_ = (u_w - uL) / (uR - uL)
            emit_wall_window(scene, A, B, (cx, cz), gmed + 2.6, gmed + 6.55, fr_, 1.10,
                             glass_mat=glass, frame_mat=trim, frame_dx=0.22, frame_dy=0.16, proud=0.03, arched=True)
        for u_b in (-9.0, -5.8, -2.8, 0.2, 3.2, 6.2, 8.6):
            v0 = side * hd
            v1 = side * (hd + 0.46)
            w_b = 0.27
            top_b = gmed + 5.9
            emit_face_out(scene, [W(u_b - w_b, v1, base), W(u_b + w_b, v1, base), W(u_b + w_b, v1, top_b), W(u_b - w_b, v1, top_b)],
                          trim, away=c_mid, uv_scale=0.5)
            # side faces + sloped cap
            emit_face_out(scene, [W(u_b - w_b, v0, base), W(u_b - w_b, v1, base), W(u_b - w_b, v1, top_b - 0.35), W(u_b - w_b, v0, top_b - 0.2)],
                          stone, away=(W(u_b - 2.0, side * hd, gmed + 2)[0], gmed + 2, W(u_b - 2.0, side * hd, gmed + 2)[2]), uv_scale=0.5)
            emit_face_out(scene, [W(u_b + w_b, v1, base), W(u_b + w_b, v0, base), W(u_b + w_b, v0, top_b - 0.2), W(u_b + w_b, v1, top_b - 0.35)],
                          stone, away=(W(u_b + 2.0, side * hd, gmed + 2)[0], gmed + 2, W(u_b + 2.0, side * hd, gmed + 2)[2]), uv_scale=0.5)
            emit_face_out(scene, [W(u_b - w_b, v0, top_b - 0.2), W(u_b - w_b, v1, top_b - 0.35), W(u_b + w_b, v1, top_b - 0.35), W(u_b + w_b, v0, top_b - 0.2)],
                          trim, away=(cx, top_b - 1.0, cz), uv_scale=0.5)

    # ---- Polygonal east choir / apse
    apse_pts = [(9.9, 6.15), (13.0, 5.0), (14.6, 2.9), (15.2, -0.4), (14.2, -4.2), (11.8, -5.6), (9.9, -6.15)]
    ap_eave = gmed + 6.2
    ap_apex = (10.9, 0.0, gmed + 11.1)
    ring = [W(u, v, ap_eave) for (u, v) in apse_pts]
    for i in range(len(apse_pts) - 1):
        p0 = W(apse_pts[i][0], apse_pts[i][1], base)
        p1 = W(apse_pts[i + 1][0], apse_pts[i + 1][1], base)
        p2 = W(apse_pts[i + 1][0], apse_pts[i + 1][1], ap_eave)
        p3 = W(apse_pts[i][0], apse_pts[i][1], ap_eave)
        emit_face_out(scene, [p0, p1, p2, p3], stone, away=(cx + 2.0 * ca, gmed + 3.0, cz + 2.0 * sa), uv_scale=0.35)
        emit_face_out(scene, [ring[i], ring[i + 1], ap_apex], slate,
                      away=(W(10.5, 0.0, ap_eave - 1.8)[0], ap_eave - 1.8, W(10.5, 0.0, ap_eave - 1.8)[2]), uv_scale=0.35)
        # choir windows on the middle 4 faces
        if i in (1, 2, 3, 4):
            A = (W(apse_pts[i][0], apse_pts[i][1], 0.0)[0], W(apse_pts[i][0], apse_pts[i][1], 0.0)[2])
            B = (W(apse_pts[i + 1][0], apse_pts[i + 1][1], 0.0)[0], W(apse_pts[i + 1][0], apse_pts[i + 1][1], 0.0)[2])
            emit_wall_window(scene, A, B, (cx, cz), gmed + 2.3, gmed + 5.2, 0.5, 0.82,
                             glass_mat=glass, frame_mat=trim, frame_dx=0.18, frame_dy=0.12, proud=0.035, arched=True)

    # ---- West tower (eingestellter Westturm), u[-15.3,-9.5], v[-3.55,3.55]
    tu0, tu1 = -15.3, -9.45
    tv0, tv1 = -3.55, 3.55
    t_cx = 0.5 * (tu0 + tu1)
    tower_top = gmed + 20.6
    tw_c = (W(t_cx, 0.0, gmed + 10.0)[0], gmed + 10.0, W(t_cx, 0.0, gmed + 10.0)[2])
    emit_face_out(scene, [W(tu0, tv1, base), W(tu1, tv1, base), W(tu1, tv1, tower_top), W(tu0, tv1, tower_top)], stone, away=tw_c, uv_scale=0.35)
    emit_face_out(scene, [W(tu1, tv0, base), W(tu0, tv0, base), W(tu0, tv0, tower_top), W(tu1, tv0, tower_top)], stone, away=tw_c, uv_scale=0.35)
    emit_face_out(scene, [W(tu1, tv1, base), W(tu1, tv0, base), W(tu1, tv0, tower_top), W(tu1, tv1, tower_top)], stone, away=tw_c, uv_scale=0.35)
    emit_face_out(scene, [W(tu0, tv0, base), W(tu0, tv1, base), W(tu0, tv1, tower_top), W(tu0, tv0, tower_top)], stone, away=tw_c, uv_scale=0.35)
    # corner quoins / corner pilasters (4 vertical strips on west corners)
    for cu in (tu0, tu1):
        for cv in (tv0, tv1):
            s_u = 0.01 if cu == tu0 else -0.01
            s_v = 0.01 if cv == tv0 else -0.01
            emit_box_local(scene, W, min(cu, cu + s_u * 0.45) - 0.0, max(cu, cu + s_u * 0.45), min(cv, cv + s_v * 0.45), max(cv, cv + s_v * 0.45),
                           base, tower_top - 0.3, trim, top=False, away=tw_c)
    # cornice bands
    for (yb, yt, exp) in ((gmed + 8.9, gmed + 9.35, 0.22), (tower_top - 0.55, tower_top, 0.30)):
        hw_tu = 0.5 * (tu1 - tu0) + exp
        hw_tv = 0.5 * (tv1 - tv0) + exp
        emit_box_local(scene, W, t_cx - hw_tu, t_cx + hw_tu, -hw_tv, hw_tv, yb, yt, trim, top=True, away=tw_c)
    # belfry louvres, clock faces, narrow lower lancets on all 4 tower faces
    faces_t = [
        ((tu0, tv1), (tu1, tv1), (W(t_cx, 0.0, gmed + 10.0)[0], W(t_cx, 0.0, gmed + 10.0)[2])),
        ((tu1, tv0), (tu0, tv0), (W(t_cx, 0.0, gmed + 10.0)[0], W(t_cx, 0.0, gmed + 10.0)[2])),
        ((tu1, tv1), (tu1, tv0), (W(t_cx, 0.0, gmed + 10.0)[0], W(t_cx, 0.0, gmed + 10.0)[2])),
        ((tu0, tv0), (tu0, tv1), (W(t_cx, 0.0, gmed + 10.0)[0], W(t_cx, 0.0, gmed + 10.0)[2])),
    ]
    for (pa, pb, ctr2) in faces_t:
        A = (W(pa[0], pa[1], 0.0)[0], W(pa[0], pa[1], 0.0)[2])
        B = (W(pb[0], pb[1], 0.0)[0], W(pb[0], pb[1], 0.0)[2])
        # twin belfry louvres
        for frac in (0.40, 0.60):
            emit_wall_window(scene, A, B, ctr2, gmed + 16.6, gmed + 19.7, frac, 0.88,
                             glass_mat="DarkMetalFrameDE", frame_mat=trim, frame_dx=0.14, frame_dy=0.12, proud=0.04)
        # clock face + ring
        emit_wall_window(scene, A, B, ctr2, gmed + 11.6, gmed + 13.4, 0.5, 1.45,
                         glass_mat="KS079ClockFace", frame_mat="plinth_dark_de", frame_dx=0.20, frame_dy=0.20, proud=0.045)
        # small lower lancet
        emit_wall_window(scene, A, B, ctr2, gmed + 4.1, gmed + 7.2, 0.5, 0.48,
                         glass_mat=glass, frame_mat=trim, frame_dx=0.14, frame_dy=0.10, proud=0.035)

    # West portal on tower west face (u = tu0)
    A_wp = (W(tu0, tv0, 0.0)[0], W(tu0, tv0, 0.0)[2])
    B_wp = (W(tu0, tv1, 0.0)[0], W(tu0, tv1, 0.0)[2])
    ctr_wp = (W(t_cx, 0.0, gmed + 2.0)[0], W(t_cx, 0.0, gmed + 2.0)[2])
    emit_wall_window(scene, A_wp, B_wp, ctr_wp, gmed + 0.05, gmed + 2.95, 0.5, 2.05,
                     glass_mat="KS079DoorWood", frame_mat=trim, frame_dx=0.32, frame_dy=0.26, proud=0.05)
    emit_wall_window(scene, A_wp, B_wp, ctr_wp, gmed + 3.1, gmed + 4.15, 0.5, 1.25,
                     glass_mat=trim, frame_mat=trim, frame_dx=0.22, frame_dy=0.16, proud=0.055)
    # small portal canopy hood
    emit_face_out(scene, [W(tu0 - 0.75, -1.5, gmed + 3.55), W(tu0 + 0.1, -1.5, gmed + 3.85),
                          W(tu0 + 0.1, 1.5, gmed + 3.85), W(tu0 - 0.75, 1.5, gmed + 3.55)], slate,
                  away=(cx, gmed + 2.5, cz), uv_scale=0.5)

    # ---- Baroque tower hood ("welsche Haube"): flare -> bell taper -> spire -> gold finial + cross
    def frustum_box(c_u, c_v, hu0, hv0, y0, hu1, hv1, y1, mat):
        b0, b1, b2, b3 = W(c_u - hu0, c_v - hv0, y0), W(c_u + hu0, c_v - hv0, y0), W(c_u + hu0, c_v + hv0, y0), W(c_u - hu0, c_v + hv0, y0)
        t0, t1, t2, t3 = W(c_u - hu1, c_v - hv1, y1), W(c_u + hu1, c_v - hv1, y1), W(c_u + hu1, c_v + hv1, y1), W(c_u - hu1, c_v + hv1, y1)
        aw = (W(c_u, c_v, y0 - 2.0)[0], y0 - 2.0, W(c_u, c_v, y0 - 2.0)[2])
        emit_face_out(scene, [b0, b1, t1, t0], mat, away=aw, uv_scale=0.35)
        emit_face_out(scene, [b1, b2, t2, t1], mat, away=aw, uv_scale=0.35)
        emit_face_out(scene, [b2, b3, t3, t2], mat, away=aw, uv_scale=0.35)
        emit_face_out(scene, [b3, b0, t0, t3], mat, away=aw, uv_scale=0.35)

    hu_t = 0.5 * (tu1 - tu0)
    hv_t = 0.5 * (tv1 - tv0)
    frustum_box(t_cx, 0.0, hu_t + 0.30, hv_t + 0.30, tower_top, hu_t + 0.42, hv_t + 0.42, tower_top + 0.48, "plinth_dark_de")
    frustum_box(t_cx, 0.0, hu_t + 0.42, hv_t + 0.42, tower_top + 0.48, 2.15, 2.45, tower_top + 3.15, slate)
    frustum_box(t_cx, 0.0, 2.15, 2.45, tower_top + 3.15, 0.22, 0.22, tower_top + 6.85, slate)
    # lantern finial + gold ball + cross
    top_c = W(t_cx, 0.0, tower_top + 6.9)
    emit_box_local(scene, W, t_cx - 0.13, t_cx + 0.13, -0.13, 0.13, tower_top + 6.8, tower_top + 8.5, "KS079GoldCross", top=True)
    emit_box_local(scene, W, t_cx - 0.62, t_cx + 0.62, -0.09, 0.09, tower_top + 7.75, tower_top + 8.0, "KS079GoldCross", top=True)

    # collider
    scene.register_collision_box("hero_kirche", "building", cx, cz, 30.5, 12.6, math.degrees(math.atan2(sa, ca)),
                                 gmin, 25.5, footprint_xz=obb_corners_w(cx, cz, ca, sa, 30.5, 12.6))

    # ---- Kirchplatz: cobbled forecourt west & south of church (hugging FSB +0.035, no asphalt)
    def paved_patch(x0, x1, z0, z1, mat="cobble_cool_de", step=3.0):
        nx = max(1, int(math.ceil((x1 - x0) / step)))
        nz = max(1, int(math.ceil((z1 - z0) / step)))
        dx = (x1 - x0) / nx
        dz = (z1 - z0) / nz
        for ix in range(nx):
            for iz in range(nz):
                xa, xb = x0 + ix * dx, x0 + (ix + 1) * dx
                za, zb = z0 + iz * dz, z0 + (iz + 1) * dz
                mcx, mcz = 0.5 * (xa + xb), 0.5 * (za + zb)
                if scene.is_asphalt(mcx, mcz) or scene.is_asphalt(xa, za) or scene.is_asphalt(xb, zb):
                    continue
                pts = []
                for (vx, vz) in ((xa, za), (xb, za), (xb, zb), (xa, zb)):
                    try:
                        gy = float(scene.fsb.surface_y(vx, vz, mode="max_ground"))
                    except Exception:
                        gy = float(scene.ground_y(vx, vz))
                    pts.append((vx, gy + 0.036, vz))
                emit_face_out(scene, pts, mat, force_up=True, uv_scale=0.42)

    # south strip & west square in church local frame
    def frame_rect_patch(u0, u1, v0, v1, mat="cobble_cool_de", step=3.0):
        nu = max(1, int(math.ceil((u1 - u0) / step)))
        nv = max(1, int(math.ceil((v1 - v0) / step)))
        du = (u1 - u0) / nu
        dv = (v1 - v0) / nv
        for iu in range(nu):
            for iv in range(nv):
                ua, ub = u0 + iu * du, u0 + (iu + 1) * du
                va, vb = v0 + iv * dv, v0 + (iv + 1) * dv
                cs = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
                wcs = [W(u, v, 0.0) for (u, v) in cs]
                if any(scene.is_asphalt(p[0], p[2]) for p in wcs):
                    continue
                pts = []
                for p in wcs:
                    try:
                        gy = float(scene.fsb.surface_y(p[0], p[2], mode="max_ground"))
                    except Exception:
                        gy = float(scene.ground_y(p[0], p[2]))
                    pts.append((p[0], gy + 0.036, p[2]))
                emit_face_out(scene, pts, mat, force_up=True, uv_scale=0.42)

    frame_rect_patch(-13.0, 10.4, 6.25, 9.4, "cobble_cool_de", 2.6)     # south strip along nave
    frame_rect_patch(-20.3, -15.4, -6.4, 8.8, "cobble_cool_de", 2.6)   # west forecourt at portal
    frame_rect_patch(-15.4, -13.0, -1.2, 8.8, "cobble_cool_de", 2.6)   # link to west square

    # low churchyard stone wall around west forecourt & south strip with openings
    def low_wall(u0, v0, u1, v1, h=0.85, th=0.36, mat="stone_wall_de"):
        A = W(u0, v0, 0.0)
        B = W(u1, v1, 0.0)
        ax, az, bx, bz = A[0], A[2], B[0], B[2]
        Lw = math.hypot(bx - ax, bz - az)
        if Lw < 0.8:
            return
        tx, tz = (bx - ax) / Lw, (bz - az) / Lw
        nx, nz = -tz, tx
        g0 = scene.ground_y(ax, az)
        g1 = scene.ground_y(bx, bz)
        yb = min(g0, g1) - 0.45
        yt0, yt1 = g0 + h, g1 + h
        c1 = (ax - nx * th * 0.5, az - nz * th * 0.5)
        c2 = (bx - nx * th * 0.5, bz - nz * th * 0.5)
        c3 = (bx + nx * th * 0.5, bz + nz * th * 0.5)
        c4 = (ax + nx * th * 0.5, az + nz * th * 0.5)
        aw = (0.5 * (ax + bx), g0 + 0.2, 0.5 * (az + bz))
        # two long faces + top + ends
        emit_face_out(scene, [(c1[0], yb, c1[1]), (c2[0], yb, c2[1]), (c2[0], yt1, c2[1]), (c1[0], yt0, c1[1])], mat, away=(aw[0] + nx, aw[1], aw[2] + nz), uv_scale=0.45)
        emit_face_out(scene, [(c2[0], yb, c2[1]), (c1[0], yb, c1[1]), (c1[0], yt0, c1[1]), (c2[0], yt1, c2[1])], mat, away=(aw[0] - nx, aw[1], aw[2] - nz), uv_scale=0.45)
        emit_face_out(scene, [(c4[0], yt0, c4[1]), (c3[0], yt1, c3[1]), (c2[0], yt1, c2[1]), (c1[0], yt0, c1[1])], "KS079StoneTrim", force_up=True, uv_scale=0.5)
        emit_face_out(scene, [(c4[0], yb, c4[1]), (c1[0], yb, c1[1]), (c1[0], yt0, c1[1]), (c4[0], yt0, c4[1])], mat, away=(aw[0] - tx * 2, aw[1], aw[2] - tz * 2), uv_scale=0.45)
        emit_face_out(scene, [(c3[0], yb, c3[1]), (c2[0], yb, c2[1]), (c2[0], yt1, c2[1]), (c3[0], yt1, c3[1])], mat, away=(aw[0] + tx * 2, aw[1], aw[2] + tz * 2), uv_scale=0.45)

    low_wall(-20.25, -6.4, -20.25, -1.3)
    low_wall(-20.25, 1.3, -20.25, 8.75)
    low_wall(-20.25, 8.75, -13.1, 8.75)
    low_wall(-13.1, 9.38, -2.2, 9.38)
    low_wall(1.8, 9.38, 10.35, 9.38)
    return True


def build_gemeindehaus(scene, bld):
    """Gemeindehaus Wolfsanger: exact 16-pt footprint walls + large slate gable roof + windows."""
    poly = bld.get("polygon_world") or []
    if len(poly) < 4:
        return False
    cx = sum(p[0] for p in poly) / len(poly)
    cz = sum(p[1] for p in poly) / len(poly)
    gmin, gmed = ground_stats(scene, [(p[0], p[1]) for p in poly])
    base = gmin - 0.9
    eave = gmed + 6.6
    ridge = gmed + 10.7
    yaw = 8.57
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def W(u, v, wy):
        return (cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    # transform polygon to local u,v
    lpts = []
    for (px, pz) in poly:
        dx, dz = px - cx, pz - cz
        lpts.append((dx * ca + dz * sa, -dx * sa + dz * ca))
    us = [p[0] for p in lpts]
    vs = [p[1] for p in lpts]
    umin, umax, vmin, vmax = min(us), max(us), min(vs), max(vs)
    c_mid = (cx, gmed + 2.5, cz)
    wall_mat = "plaster_warm_de"
    n = len(lpts)
    for i in range(n):
        a = lpts[i]
        b = lpts[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 0.6:
            continue
        emit_face_out(scene, [W(a[0], a[1], base), W(b[0], b[1], base), W(b[0], b[1], gmed + 0.55), W(a[0], a[1], gmed + 0.55)],
                      "plinth_dark_de", away=c_mid, uv_scale=0.5)
        emit_face_out(scene, [W(a[0], a[1], gmed + 0.55), W(b[0], b[1], gmed + 0.55), W(b[0], b[1], eave), W(a[0], a[1], eave)],
                      wall_mat, away=c_mid, uv_scale=0.4)
    # big slate gable roof spanning footprint
    u0r, u1r, v0r, v1r = umin - 0.45, umax + 0.45, vmin - 0.45, vmax + 0.45
    v_ridge = 0.5 * (vmin + vmax) - 1.0
    ye = eave - 0.08
    emit_face_out(scene, [W(u0r, v1r, ye), W(u1r, v1r, ye), W(u1r, v_ridge, ridge), W(u0r, v_ridge, ridge)],
                  "roof_slate_de", away=(cx, eave - 1.6, cz), uv_scale=0.35)
    emit_face_out(scene, [W(u1r, v0r, ye), W(u0r, v0r, ye), W(u0r, v_ridge, ridge), W(u1r, v_ridge, ridge)],
                  "roof_slate_de", away=(cx, eave - 1.6, cz), uv_scale=0.35)
    emit_face_out(scene, [W(umax, vmax, eave), W(umax, vmin, eave), W(umax, v_ridge, ridge)], wall_mat, away=c_mid, uv_scale=0.4)
    emit_face_out(scene, [W(umin, vmin, eave), W(umin, vmax, eave), W(umin, v_ridge, ridge)], wall_mat, away=c_mid, uv_scale=0.4)

    # windows / door on main straight facade edges (world edge endpoints)
    def edge_worlds(i):
        a = poly[i]
        b = poly[(i + 1) % len(poly)]
        return (a[0], a[1]), (b[0], b[1])

    def windows_on_edge(i, bays, floors=2, door=False, ww=1.15):
        A, B = edge_worlds(i)
        L = math.hypot(B[0] - A[0], B[1] - A[1])
        if L < 3.0:
            return
        margin = 1.0
        span = L - 2 * margin
        bw = span / bays
        for fl in range(floors):
            yc = gmed + 0.55 + (fl + 0.58) * 2.85
            y0, y1 = yc - 0.68, yc + 0.68
            for b in range(bays):
                fr_ = (margin + (b + 0.5) * bw) / L
                if door and fl == 0 and b == bays // 2:
                    emit_door(scene, A, B, (cx, cz), gmed + 0.06, 2.15, fr_, w=1.15, mat="KS079DoorWood")
                else:
                    emit_wall_window(scene, A, B, (cx, cz), y0, y1, fr_, min(ww, bw * 0.62))

    # west wall edge (2->3), east wall edge (10->11), south facade facing church (13->14), short returns
    windows_on_edge(2, 2)
    windows_on_edge(10, 2)
    windows_on_edge(13, 2, door=True)
    windows_on_edge(4, 2)
    windows_on_edge(8, 2)
    scene.register_collision_box("hero_gemeindehaus", "building", cx, cz, abs(umax - umin), abs(vmax - vmin), yaw,
                                 gmin, ridge - gmin, footprint_xz=[(p[0], p[1]) for p in poly])
    return True


def build_friedhofskapelle(scene):
    """Friedhofskapelle Wolfsanger (ctr ~9190,-8768) + small cemetery (low wall, gravel path, headstones)."""
    cx, cz = 9191.0, -8769.0
    yaw = 16.6
    Wp = make_frame(cx, cz, yaw)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def W(u, v, wy):
        return (cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    gmin, gmed = ground_stats(scene, [(9191, -8769), (9186, -8773), (9196, -8765), (9190, -8766)])
    base = gmin - 0.9
    hl, hw = 5.9, 4.3
    eave = gmed + 4.4
    ridge = gmed + 8.1
    c_mid = (cx, gmed + 2.0, cz)
    stone = "plaster_cream_de"
    emit_face_out(scene, [W(-hl, hw, base), W(hl, hw, base), W(hl, hw, eave), W(-hl, hw, eave)], stone, away=c_mid, uv_scale=0.4)
    emit_face_out(scene, [W(hl, -hw, base), W(-hl, -hw, base), W(-hl, -hw, eave), W(hl, -hw, eave)], stone, away=c_mid, uv_scale=0.4)
    emit_face_out(scene, [W(-hl, -hw, base), W(-hl, hw, base), W(-hl, hw, eave), W(-hl, -hw, eave)], stone, away=c_mid, uv_scale=0.4)
    emit_face_out(scene, [W(-hl, -hw, eave), W(-hl, hw, eave), W(-hl, 0.0, ridge)], stone, away=c_mid, uv_scale=0.4)
    emit_face_out(scene, [W(hl, hw, base), W(hl, -hw, base), W(hl, -hw, eave), W(hl, hw, eave)], stone, away=c_mid, uv_scale=0.4)
    emit_face_out(scene, [W(hl, hw, eave), W(hl, -hw, eave), W(hl, 0.0, ridge)], stone, away=c_mid, uv_scale=0.4)
    # plinth
    for side in (1, -1):
        vv = side * (hw + 0.04)
        emit_face_out(scene, [W(-hl, vv, base), W(hl, vv, base), W(hl, vv, gmed + 0.65), W(-hl, vv, gmed + 0.65)],
                      "plinth_dark_de", away=c_mid, uv_scale=0.5)
    ov = 0.45
    ye = eave - 0.08
    emit_face_out(scene, [W(-hl - ov, hw + ov, ye), W(hl + ov, hw + ov, ye), W(hl + ov, 0.0, ridge + 0.08), W(-hl - ov, 0.0, ridge + 0.08)],
                  "roof_slate_de", away=(cx, eave - 1.2, cz), uv_scale=0.35)
    emit_face_out(scene, [W(hl + ov, -hw - ov, ye), W(-hl - ov, -hw - ov, ye), W(-hl - ov, 0.0, ridge + 0.08), W(hl + ov, 0.0, ridge + 0.08)],
                  "roof_slate_de", away=(cx, eave - 1.2, cz), uv_scale=0.35)
    # west arched door, side windows, east window
    A_w = (W(-hl, -hw, 0.0)[0], W(-hl, -hw, 0.0)[2])
    B_w = (W(-hl, hw, 0.0)[0], W(-hl, hw, 0.0)[2])
    emit_wall_window(scene, A_w, B_w, (cx, cz), gmed + 0.05, gmed + 2.25, 0.5, 1.25, glass_mat="KS079DoorWood",
                     frame_mat="KS079StoneTrim", frame_dx=0.22, frame_dy=0.16, proud=0.04, arched=True)
    for side in (1, -1):
        A = (W(-hl, side * hw, 0.0)[0], W(-hl, side * hw, 0.0)[2])
        B = (W(hl, side * hw, 0.0)[0], W(hl, side * hw, 0.0)[2])
        for fr_ in (0.30, 0.70):
            emit_wall_window(scene, A, B, (cx, cz), gmed + 1.65, gmed + 3.45, fr_, 0.85,
                             frame_mat="KS079StoneTrim", frame_dx=0.16, frame_dy=0.12, proud=0.03, arched=True)
    A_e = (W(hl, hw, 0.0)[0], W(hl, hw, 0.0)[2])
    B_e = (W(hl, -hw, 0.0)[0], W(hl, -hw, 0.0)[2])
    emit_wall_window(scene, A_e, B_e, (cx, cz), gmed + 1.7, gmed + 3.6, 0.5, 0.95,
                     frame_mat="KS079StoneTrim", frame_dx=0.16, frame_dy=0.12, proud=0.03, arched=True)
    # ridge bell turret + slate cap + gold cross
    emit_box_local(scene, W, -0.55, 0.55, -0.55, 0.55, ridge - 0.3, ridge + 1.45, "KS079BarnTimber", top=False)
    emit_face_out(scene, [W(-0.78, -0.78, ridge + 1.45), W(-0.78, 0.78, ridge + 1.45), W(0.0, 0.0, ridge + 2.35)],
                  "roof_slate_de", away=(cx, ridge + 0.8, cz), uv_scale=0.5)
    emit_face_out(scene, [W(0.78, 0.78, ridge + 1.45), W(0.78, -0.78, ridge + 1.45), W(0.0, 0.0, ridge + 2.35)],
                  "roof_slate_de", away=(cx, ridge + 0.8, cz), uv_scale=0.5)
    emit_face_out(scene, [W(0.78, -0.78, ridge + 1.45), W(-0.78, -0.78, ridge + 1.45), W(0.0, 0.0, ridge + 2.35)],
                  "roof_slate_de", away=(cx, ridge + 0.8, cz), uv_scale=0.5)
    emit_face_out(scene, [W(-0.78, 0.78, ridge + 1.45), W(0.78, 0.78, ridge + 1.45), W(0.0, 0.0, ridge + 2.35)],
                  "roof_slate_de", away=(cx, ridge + 0.8, cz), uv_scale=0.5)
    emit_box_local(scene, W, -0.06, 0.06, -0.06, 0.06, ridge + 2.3, ridge + 3.25, "KS079GoldCross", top=True)
    emit_box_local(scene, W, -0.32, 0.32, -0.05, 0.05, ridge + 2.80, ridge + 2.92, "KS079GoldCross", top=True)

    scene.register_collision_box("hero_kapelle", "building", cx, cz, 11.8, 8.6, yaw, gmin, 8.5,
                                 footprint_xz=obb_corners_w(cx, cz, ca, sa, 11.8, 8.6))

    # gravel path + headstone rows north-east of chapel
    def paved_rect(x0, x1, z0, z1, mat="block_warm_de", step=2.5):
        nx = max(1, int(math.ceil((x1 - x0) / step)))
        nz = max(1, int(math.ceil((z1 - z0) / step)))
        dx, dz = (x1 - x0) / nx, (z1 - z0) / nz
        for ix in range(nx):
            for iz in range(nz):
                xa, xb = x0 + ix * dx, x0 + (ix + 1) * dx
                za, zb = z0 + iz * dz, z0 + (iz + 1) * dz
                cs = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
                if any(scene.is_asphalt(p[0], p[1]) for p in cs):
                    continue
                pts = []
                for (vx, vz) in cs:
                    try:
                        gy = float(scene.fsb.surface_y(vx, vz, mode="max_ground"))
                    except Exception:
                        gy = float(scene.ground_y(vx, vz))
                    pts.append((vx, gy + 0.036, vz))
                emit_face_out(scene, pts, mat, force_up=True, uv_scale=0.45)

    paved_rect(9183.5, 9198.5, -8775.0, -8761.0, "block_warm_de", 2.5)
    hs_added = 0
    for row_i in range(3):
        for col_i in range(4):
            wx = 9200.5 + col_i * 2.2 + (row_i % 2) * 0.5
            wz = -8776.5 + row_i * 3.0
            if not clear_of_asphalt(scene, wx, wz, pad=1.2):
                continue
            gy = scene.ground_y(wx, wz)
            hh = 0.95 if (row_i + col_i) % 3 else 1.15
            # stone slab facing west toward chapel (3 thin quads)
            tx, tz = math.cos(math.radians(16.6)), math.sin(math.radians(16.6))
            nx, nz = -tz, tx
            w2 = 0.30
            pF0 = (wx - nx * 0.07, gy - 0.25, wz - nz * 0.07)
            pF1 = (wx + tx * w2 - nx * 0.07, gy - 0.25, wz + tz * w2 - nz * 0.07)
            pF2 = (wx + tx * w2 - nx * 0.07, gy + hh, wz + tz * w2 - nz * 0.07)
            pF3 = (wx - nx * 0.07, gy + hh, wz - nz * 0.07)
            emit_face_out(scene, [pF0, pF1, pF2, pF3], "KS079Headstone", away=(wx + nx * 5, gy + 0.5, wz + nz * 5), uv_scale=1.0)
            pB0 = (wx - tx * w2 + nx * 0.07, gy - 0.25, wz - tz * w2 + nz * 0.07)
            pB1 = (wx + nx * 0.07, gy - 0.25, wz + nz * 0.07)
            pB2 = (wx + nx * 0.07, gy + hh, wz + nz * 0.07)
            pB3 = (wx - tx * w2 + nx * 0.07, gy + hh, wz - tz * w2 + nz * 0.07)
            emit_face_out(scene, [pB0, pB1, pB2, pB3], "KS079Headstone", away=(wx - nx * 5, gy + 0.5, wz - nz * 5), uv_scale=1.0)
            hs_added += 1
    return True


def build_fasanenhof_tower(scene):
    """Fasanenhof high-rise (way/88119258, 53.5m, 3-wing Y-plan exact 9-gon footprint)."""
    cx, cz = 8466.0, -8565.8
    gmin, gmed = ground_stats(scene, [(cx, cz), (cx - 15, cz), (cx + 15, cz), (cx, cz - 12), (cx, cz + 12)])
    base = gmin - 1.0
    top = gmed + 53.5
    # exact Y outline relative center (u = world dx, v = world dz)
    rel = [(-4.8, 12.4), (5.8, 12.3), (5.7, 5.2), (15.4, -0.9), (8.3, -12.2),
           (0.0, -6.9), (-9.1, -12.1), (-15.5, -0.9), (-4.8, 5.2)]

    def W(u, v, wy):
        return (cx + u, wy, cz + v)

    ctr = (cx, gmed + 20.0, cz)
    n = len(rel)
    for i in range(n):
        a = rel[i]
        b = rel[(i + 1) % n]
        emit_face_out(scene, [W(a[0], a[1], base), W(b[0], b[1], base), W(b[0], b[1], top), W(a[0], a[1], top)],
                      "KS079TowerConcrete", away=ctr, uv_scale=0.30)
        # plinth band
        emit_face_out(scene, [W(a[0], a[1], base), W(b[0], b[1], base), W(b[0], b[1], gmed + 1.1), W(a[0], a[1], gmed + 1.1)],
                      "plinth_dark_de", away=ctr, uv_scale=0.45)
    # roof cap fan
    for i in range(n):
        a = rel[i]
        b = rel[(i + 1) % n]
        emit_face_out(scene, [W(a[0], a[1], top), W(b[0], b[1], top), W(0.0, 0.0, top)], "concrete_conc", force_up=True, uv_scale=0.4)

    # window bands / balconies per floor across the 3 outer wings & hub faces
    n_fl = 15
    y_start = gmed + 3.6
    fh = (top - y_start - 2.2) / n_fl
    for fl in range(n_fl):
        y0 = y_start + fl * fh
        y1 = y0 + fh - 0.75
        if y1 - y0 < 0.8:
            y1 = y0 + 0.9
        for i in range(n):
            a = rel[i]
            b = rel[(i + 1) % n]
            dx, dz = b[0] - a[0], b[1] - a[1]
            Lf = math.hypot(dx, dz)
            if Lf < 5.5:
                continue
            tx, tz = dx / Lf, dz / Lf
            nx, nz = -tz, tx
            mx, mz = cx + 0.5 * (a[0] + b[0]), cz + 0.5 * (a[1] + b[1])
            if (mx - cx) * nx + (mz - cz) * nz < 0:
                nx, nz = -nx, -nz
            A_xz = (cx + a[0], cz + a[1])
            B_xz = (cx + b[0], cz + b[1])
            bays = max(1, min(3, int(round(Lf / 4.6))))
            for bay in range(bays):
                fr_ = (bay + 0.5) / bays
                emit_wall_window(scene, A_xz, B_xz, (cx, cz), y0, y1, fr_, min(2.2, Lf / bays * 0.55),
                                 glass_mat="THA7WindowAtlasDE", frame_mat="KS079TowerTrim", frame_dx=0.12, frame_dy=0.10, proud=0.05)
            # balcony slab strip on the 3 broad outer wings every other floor
            if i in (0, 3, 6) and Lf >= 10.0 and (fl % 2 == 0):
                ua, ub = 0.18 * Lf, 0.82 * Lf
                out_d = 0.85
                p0 = (cx + a[0] + tx * ua + nx * 0.06, y0 - 0.16, cz + a[1] + tz * ua + nz * 0.06)
                p1 = (cx + a[0] + tx * ub + nx * 0.06, y0 - 0.16, cz + a[1] + tz * ub + nz * 0.06)
                p2 = (cx + a[0] + tx * ub + nx * out_d, y0 - 0.16, cz + a[1] + tz * ub + nz * out_d)
                p3 = (cx + a[0] + tx * ua + nx * out_d, y0 - 0.16, cz + a[1] + tz * ua + nz * out_d)
                emit_face_out(scene, [p0, p1, p2, p3], "KS079TowerBalcony", force_up=True, uv_scale=0.8)
                # balcony parapet rail (0.95m high thin quad)
                q0 = (cx + a[0] + tx * ua + nx * out_d, y0 + 0.02, cz + a[1] + tz * ua + nz * out_d)
                q1 = (cx + a[0] + tx * ub + nx * out_d, y0 + 0.02, cz + a[1] + tz * ub + nz * out_d)
                q2 = (cx + a[0] + tx * ub + nx * out_d, y0 + 0.95, cz + a[1] + tz * ub + nz * out_d)
                q3 = (cx + a[0] + tx * ua + nx * out_d, y0 + 0.95, cz + a[1] + tz * ua + nz * out_d)
                emit_face_out(scene, [q0, q1, q2, q3], "KS079TowerBalcony", away=(cx, y0, cz), uv_scale=0.8)
    # ground-floor entrance canopy (south wing) + stair core slab
    emit_face_out(scene, [(cx - 3.0, gmed + 3.3, cz + 13.4), (cx + 3.8, gmed + 3.3, cz + 13.4),
                          (cx + 3.8, gmed + 3.3, cz + 11.4), (cx - 3.0, gmed + 3.3, cz + 11.4)],
                  "KS079TowerTrim", force_up=True, uv_scale=0.6)
    emit_face_out(scene, [(cx - 3.0, gmed + 2.9, cz + 13.4), (cx + 3.8, gmed + 2.9, cz + 13.4),
                          (cx + 3.8, gmed + 3.3, cz + 13.4), (cx - 3.0, gmed + 3.3, cz + 13.4)],
                  "KS079TowerTrim", away=(cx, gmed + 3.0, cz + 8.0), uv_scale=0.6)
    # roof penthouse + antenna
    emit_box_local(scene, W, -2.6, 2.6, -2.2, 2.2, top, top + 2.5, "KS079TowerTrim", top=True)
    emit_box_local(scene, W, -0.14, 0.14, -0.14, 0.14, top + 2.5, top + 6.0, "KS079TowerTrim", top=True)
    emit_box_local(scene, W, -0.8, 0.8, -0.06, 0.06, top + 5.0, top + 5.15, "KS079TowerTrim", top=True)
    scene.register_collision_box("hero_hochhaus_core", "building", cx, cz, 13.0, 13.0, 0.0, gmin, 56.0,
                                 footprint_xz=[(cx - 6.5, cz - 6.5), (cx + 6.5, cz - 6.5), (cx + 6.5, cz + 6.5), (cx - 6.5, cz + 6.5)])
    return True


def build_waterworks(scene):
    """SW waterworks: circular digester tank (r=11m), smaller tank, open aeration basin rim, pipe bridge."""
    gy = scene.ground_y(8471.5, -8025.5)
    lx, ly, lz = scene.to_local(8471.5, gy - 1.4, -8025.5)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 13.4, 11.0, "KS079DigesterTank", segs=18, cap_top=False, cap_bottom=False)
    lx2, ly2, lz2 = scene.to_local(8471.5, gy + 12.0, -8025.5)
    scene.mesh.add_cylinder_world(lx2, ly2, lz2, lz2 + 1.1, 6.0, "KS079DigesterCap", segs=14, cap_top=True, cap_bottom=False)
    # outer walkway ring / top rim
    scene.mesh.add_cylinder_world(lx, ly, lz + 12.0, lz + 12.5, 11.5, "concrete_conc", segs=18, cap_top=True, cap_bottom=False)
    # second smaller tank
    gy2 = scene.ground_y(8444.0, -8020.0)
    lx, ly, lz = scene.to_local(8444.0, gy2 - 1.2, -8020.0)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 8.2, 4.4, "KS079DigesterTank", segs=14, cap_top=False, cap_bottom=False)
    scene.mesh.add_cylinder_world(lx, ly, lz + 7.4, lz + 8.4, 2.4, "KS079DigesterCap", segs=12, cap_top=True, cap_bottom=False)
    # open aeration basin rim (concrete walls around 20x14m, NO opaque water plane)
    # Cycle 5: relocated to verified dry shelf (8458,-8088) west of the SW pond (0 water cells, 0 asphalt)
    bx, bz = 8458.0, -8088.0
    if not corners_hit_asphalt(scene, [(bx - 10, bz - 7), (bx + 10, bz - 7), (bx + 10, bz + 7), (bx - 10, bz + 7)], pad_m=0.5, grid_n=5):
        gmin, gmed = ground_stats(scene, [(bx - 10, bz - 7), (bx + 10, bz - 7), (bx + 10, bz + 7), (bx - 10, bz + 7), (bx, bz)])

        def Wb(u, v, wy):
            return (bx + u, wy, bz + v)

        yb, yt = gmin - 0.6, gmed + 1.5
        ctr = (bx, gmin, bz)
        # Cycle 5: internal concrete settling baffles + walkway slabs so basin interior reads as structured
        emit_box_local(scene, lambda u, v, wy: (bx + u, wy, bz + v), -8.8, 8.8, -0.25, 0.25, gmin - 0.30, gmin + 0.62, "concrete_conc", top=True)
        emit_box_local(scene, lambda u, v, wy: (bx + u, wy, bz + v), -0.24, 0.24, -5.8, 5.8, gmin - 0.30, gmin + 0.52, "concrete_conc", top=True)
        emit_box_local(scene, lambda u, v, wy: (bx + u, wy, bz + v), -7.6, 7.6, -5.9, -5.2, gmin - 0.30, gmin + 0.85, "KS079SchoolMetal", top=True)
        emit_box_local(scene, lambda u, v, wy: (bx + u, wy, bz + v), -7.6, 7.6, 5.2, 5.9, gmin - 0.30, gmin + 0.85, "KS079SchoolMetal", top=True)
        emit_face_out(scene, [Wb(-10, -7, yb), Wb(10, -7, yb), Wb(10, -7, yt), Wb(-10, -7, yt)], "concrete_conc", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wb(10, 7, yb), Wb(-10, 7, yb), Wb(-10, 7, yt), Wb(10, 7, yt)], "concrete_conc", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wb(10, -7, yb), Wb(10, 7, yb), Wb(10, 7, yt), Wb(10, -7, yt)], "concrete_conc", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wb(-10, 7, yb), Wb(-10, -7, yb), Wb(-10, -7, yt), Wb(-10, 7, yt)], "concrete_conc", away=ctr, uv_scale=0.4)
        # rim caps 0.35m thick (reuses concrete_conc instead of adding granite_de textures)
        for (u0, u1, v0, v1) in ((-10, 10, -7, -6.65), (-10, 10, 6.65, 7), (-10, -9.65, -7, 7), (9.65, 10, -7, 7)):
            emit_face_out(scene, [Wb(u0, v0, yt), Wb(u0, v1, yt), Wb(u1, v1, yt), Wb(u1, v0, yt)], "concrete_conc", force_up=True, uv_scale=0.6)
        scene.register_collision_box("hero_basin", "structure", bx, bz, 20.0, 14.0, 0.0, gmin, 1.5)
    return True


def _emit_wing(scene, W, u0, u1, v0, v1, base, gmed, h_total, wall_mat, roof_type, roof_mat,
               floors, plinth_mat="plinth_dark_de", ribbon=True, frame_mat="WhiteFrameDE",
               ridge_along="u", roof_h=None, deep_basic=False, tall_ground=False, collider_tag=None):
    """Rectangular campus wing in local frame with 4 walls, plinth band, pitched/flat roof, ribbon windows."""
    hl0, hl1 = u0, u1
    hv0, hv1 = v0, v1
    uc, vc = 0.5 * (hl0 + hl1), 0.5 * (hv0 + hv1)
    L = hl1 - hl0
    Wd = hv1 - hv0
    ctr = W(uc, vc, gmed + 2.0)
    pl_top = gmed + 0.55
    if roof_type == "flat":
        eave = gmed + h_total
        ridge = eave + 0.4
    else:
        if roof_h is None:
            short = min(L, Wd)
            roof_h = min(3.4, max(1.8, 0.24 * short))
        eave = gmed + max(3.0, h_total - roof_h)
        ridge = gmed + h_total
    # walls
    emit_face_out(scene, [W(hl0, hv1, base), W(hl1, hv1, base), W(hl1, hv1, pl_top), W(hl0, hv1, pl_top)], plinth_mat, away=ctr, uv_scale=0.45)
    emit_face_out(scene, [W(hl0, hv1, pl_top), W(hl1, hv1, pl_top), W(hl1, hv1, eave), W(hl0, hv1, eave)], wall_mat, away=ctr, uv_scale=0.35)
    emit_face_out(scene, [W(hl1, hv0, base), W(hl0, hv0, base), W(hl0, hv0, pl_top), W(hl1, hv0, pl_top)], plinth_mat, away=ctr, uv_scale=0.45)
    emit_face_out(scene, [W(hl1, hv0, pl_top), W(hl0, hv0, pl_top), W(hl0, hv0, eave), W(hl1, hv0, eave)], wall_mat, away=ctr, uv_scale=0.35)
    emit_face_out(scene, [W(hl1, hv1, base), W(hl1, hv0, base), W(hl1, hv0, pl_top), W(hl1, hv1, pl_top)], plinth_mat, away=ctr, uv_scale=0.45)
    emit_face_out(scene, [W(hl1, hv1, pl_top), W(hl1, hv0, pl_top), W(hl1, hv0, eave), W(hl1, hv1, eave)], wall_mat, away=ctr, uv_scale=0.35)
    emit_face_out(scene, [W(hl0, hv0, base), W(hl0, hv1, base), W(hl0, hv1, pl_top), W(hl0, hv0, pl_top)], plinth_mat, away=ctr, uv_scale=0.45)
    emit_face_out(scene, [W(hl0, hv0, pl_top), W(hl0, hv1, pl_top), W(hl0, hv1, eave), W(hl0, hv0, eave)], wall_mat, away=ctr, uv_scale=0.35)
    # roof
    ov = 0.45
    ye = eave - 0.10
    if roof_type == "flat":
        emit_face_out(scene, [W(hl0, hv0, eave), W(hl0, hv1, eave), W(hl1, hv1, eave), W(hl1, hv0, eave)],
                      "concrete_conc", force_up=True, uv_scale=0.35)
        # Cycle 4: continuous raised parapet walls + pale stone coping cap around flat roofs
        par_h = 0.44
        par_t = 0.30
        emit_box_local(scene, W, hl0, hl1, hv1 - par_t, hv1, eave, eave + par_h, wall_mat, top=False, away=ctr)
        emit_box_local(scene, W, hl0, hl1, hv0, hv0 + par_t, eave, eave + par_h, wall_mat, top=False, away=ctr)
        emit_box_local(scene, W, hl0, hl0 + par_t, hv0, hv1, eave, eave + par_h, wall_mat, top=False, away=ctr)
        emit_box_local(scene, W, hl1 - par_t, hl1, hv0, hv1, eave, eave + par_h, wall_mat, top=False, away=ctr)
        for (a0, a1, b0, b1) in ((hl0, hl1, hv1 - par_t - 0.04, hv1 + 0.04), (hl0, hl1, hv0 - 0.04, hv0 + par_t + 0.04),
                                 (hl0 - 0.04, hl0 + par_t + 0.04, hv0, hv1), (hl1 - par_t - 0.04, hl1 + 0.04, hv0, hv1)):
            emit_face_out(scene, [W(a0, b0, eave + par_h), W(a0, b1, eave + par_h), W(a1, b1, eave + par_h), W(a1, b0, eave + par_h)],
                          "KS079StoneTrim", force_up=True, uv_scale=0.5)
        # Roofline articulation: clerestory skylight monitor + HVAC units on long flat wings
        if max(L, Wd) >= 20.0:
            long_u = L >= Wd
            if long_u:
                n_mon = max(1, int(round(L / 18.0)))
                for k in range(n_mon):
                    uc_m = hl0 + (k + 0.5) * L / n_mon
                    emit_box_local(scene, W, uc_m - 2.4, uc_m + 2.4, vc - 1.15, vc + 1.15, eave, eave + 0.52,
                                   "KS079SchoolMetal", top=True, away=ctr)
                    emit_box_local(scene, W, uc_m - 2.1, uc_m + 2.1, vc - 0.88, vc + 0.88, eave + 0.52, eave + 0.60,
                                   "SpandrelPanelDE", top=True, away=ctr)
                # HVAC unit offset from monitor
                emit_box_local(scene, W, hl0 + L * 0.27 - 1.15, hl0 + L * 0.27 + 1.15,
                               vc + min(2.2, Wd * 0.24) - 0.85, vc + min(2.2, Wd * 0.24) + 0.85,
                               eave, eave + 0.85, "KS079SchoolMetal", top=True, away=ctr)
            else:
                emit_box_local(scene, W, uc - 1.15, uc + 1.15, hv0 + Wd * 0.45 - 1.8, hv0 + Wd * 0.45 + 1.8,
                               eave, eave + 0.64, "KS079SchoolMetal", top=True, away=ctr)
    elif ridge_along == "u":
        emit_face_out(scene, [W(hl1, hv1, eave), W(hl1, hv0, eave), W(hl1, vc, ridge)], wall_mat, away=ctr, uv_scale=0.35)
        emit_face_out(scene, [W(hl0, hv0, eave), W(hl0, hv1, eave), W(hl0, vc, ridge)], wall_mat, away=ctr, uv_scale=0.35)
        emit_face_out(scene, [W(hl0 - ov, hv1 + ov, ye), W(hl1 + ov, hv1 + ov, ye), W(hl1 + ov, vc, ridge), W(hl0 - ov, vc, ridge)],
                      roof_mat, away=(ctr[0], eave - 1.8, ctr[2]), uv_scale=0.38)
        emit_face_out(scene, [W(hl1 + ov, hv0 - ov, ye), W(hl0 - ov, hv0 - ov, ye), W(hl0 - ov, vc, ridge), W(hl1 + ov, vc, ridge)],
                      roof_mat, away=(ctr[0], eave - 1.8, ctr[2]), uv_scale=0.38)
    else:
        emit_face_out(scene, [W(hl0, hv1, eave), W(hl0, hv0, eave), W(uc, hv0, ridge)], wall_mat, away=ctr, uv_scale=0.35)
        emit_face_out(scene, [W(hl1, hv0, eave), W(hl1, hv1, eave), W(uc, hv1, ridge)], wall_mat, away=ctr, uv_scale=0.35)
        emit_face_out(scene, [W(hl0 - ov, hv1 + ov, ye), W(hl0 - ov, hv0 - ov, ye), W(uc, hv0 - ov, ridge), W(uc, hv1 + ov, ridge)],
                      roof_mat, away=(ctr[0], eave - 1.8, ctr[2]), uv_scale=0.38)
        emit_face_out(scene, [W(hl1 + ov, hv1 + ov, ye), W(hl1 + ov, hv0 - ov, ye), W(uc, hv0 - ov, ridge), W(uc, hv1 + ov, ridge)],
                      roof_mat, away=(ctr[0], eave - 1.8, ctr[2]), uv_scale=0.38)
    # windows
    wall_h = max(2.6, eave - pl_top)
    fh = wall_h / max(1, floors)
    fmat = frame_mat
    if ribbon:
        for (pa, pb, Lf, fidx) in (
            ((hl0, hv1), (hl1, hv1), L, 0),
            ((hl1, hv0), (hl0, hv0), L, 1),
            ((hl1, hv1), (hl1, hv0), Wd, 2),
            ((hl0, hv0), (hl0, hv1), Wd, 3),
        ):
            if Lf < 3.2:
                continue
            bays = max(1, min(8, int(round(Lf / (5.2 if fidx < 2 else 5.8)))))
            margin = 0.85
            span = Lf - 2 * margin
            if span < 1.0:
                continue
            bw = span / bays
            A_w = W(pa[0], pa[1], 0.0)
            B_w = W(pb[0], pb[1], 0.0)
            A_xz, B_xz = (A_w[0], A_w[2]), (B_w[0], B_w[2])
            for fl in range(floors):
                yc = pl_top + (fl + 0.56) * fh
                wh = min(1.55, fh * 0.52)
                y0 = max(pl_top + 0.28, yc - wh * 0.5)
                y1 = min(eave - 0.25, yc + wh * 0.5)
                if y1 - y0 < 0.5:
                    continue
                for b in range(bays):
                    fr_ = (margin + (b + 0.5) * bw) / Lf
                    ww = min(bw * 0.74, 2.6)
                    if deep_basic:
                        ww = min(bw * 0.62, 2.15)
                        emit_wall_window(scene, A_xz, B_xz, (uc, vc), y0, y1, fr_, ww,
                                         frame_mat=fmat, frame_dx=0.13, frame_dy=0.11, proud=0.04,
                                         deep=True, sill_mat="KS079StoneTrim")
                    else:
                        emit_wall_window(scene, A_xz, B_xz, (uc, vc), y0, y1, fr_, ww,
                                         frame_mat=fmat, frame_dx=0.10, frame_dy=0.09, proud=0.035)
            if deep_basic and fl == 0:
                # ground-floor entrance doors for campus wings
                nd = max(1, min(4, int(round(Lf / 14.0))))
                for dd in range(nd):
                    fr_ = (dd + 0.5) / nd
                    emit_door(scene, A_xz, B_xz, (uc, vc), max(pl_top + 0.04, gmed + 0.06), 2.25, fr_, w=1.35,
                              mat=("KS079DoorWood" if frame_mat == "WhiteFrameDE" else "KS079SchoolMetal"),
                              frame_mat=frame_mat)
        if deep_basic:
            # window sills / string course accents: thin projecting floor belt between storeys
            yb = pl_top + fh * floors - 0.12
            for (pa, pb) in (((hl0, hv1 + 0.05), (hl1, hv1 + 0.05)), ((hl1, hv0 - 0.05), (hl0, hv0 - 0.05)),
                             ((hl1 + 0.05, hv1), (hl1 + 0.05, hv0)), ((hl0 - 0.05, hv0), (hl0 - 0.05, hv1))):
                emit_face_out(scene, [W(pa[0], pa[1], yb), W(pb[0], pb[1], yb),
                                      W(pb[0], pb[1], yb + 0.16), W(pa[0], pa[1], yb + 0.16)],
                              "KS079StoneTrim", away=ctr, uv_scale=0.6)
    return {"L": L, "W": Wd}


def build_alexander_schmorell_schule(scene):
    """Full multi-wing red-brick Alexander-Schmorell-Schule (sRL7/595/597/874/876) in exact rotated frame:
    west classroom wings + east-west bar + north connector wing + east brick wing + SE diagonal arts wing +
    inner courtyards/lawns/sports court + glazed courtyard entrance canopy + sports hall sRR3."""
    cx, cz = 9321.0, -9053.0
    yaw = 24.0
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def W(u, v, wy):
        return (cx + u * ca - v * sa, wy, cz + u * sa + v * ca)

    def ground_of(u, v):
        p = W(u, v, 0.0)
        try:
            return float(scene.fsb.surface_y(p[0], p[2], mode="max_ground"))
        except Exception:
            return float(scene.ground_y(p[0], p[2]))

    reg_solids(scene)
    brick = "brick_red_de"
    cream = "plaster_cream_de"
    warm = "plaster_warm_de"
    slate = "roof_slate_de"
    clay = "roof_clay_de"
    # (key, u0,u1,v0,v1, h, wall, roof_type, roof_mat, floors, ridge_along, roof_h, deep_basic)
    wings = [
        ("W_upper",    -34.4, -12.0,   7.6,  45.4, 12.4, warm,  "gable", slate, 3, "v", 2.6, True),   # west height wing (595/597)
        ("W_bar_w",    -56.8, -36.0,  -9.6,   1.9,  7.1, brick, "flat",  "concrete_conc", 2, "u", None, False),  # bar west brick block (597)
        ("W_bar_e",    -36.0,  18.2,  -9.6,   1.9,  7.1, warm,  "flat",  "concrete_conc", 2, "u", None, False),
        ("W_mid",      -38.4,  18.2, -20.2,  -9.6,  7.1, warm,  "flat",  "concrete_conc", 2, "u", None, False),  # bar south annex (597)
        ("W_lower_top",-38.4,   0.7, -28.2, -20.2,  7.4, warm,  "flat",  "concrete_conc", 2, "u", None, False),  # lower classroom block (597)
        ("W_lower",    -38.4, -15.7, -44.3, -28.2,  7.4, warm,  "flat",  "concrete_conc", 2, "u", None, False),
        ("W_sw_ext",   -28.9, -15.7, -56.1, -44.3,  7.2, warm,  "flat",  "concrete_conc", 2, "u", None, False),  # SW classroom block (597)
        ("W_link_ne",   -5.5,  14.3,   2.0,   8.1,  7.1, warm,  "flat",  "concrete_conc", 2, "u", None, False),  # north link to east wing (597)
        ("E_main",      31.0,  51.8,  -2.4,  25.8, 11.0, brick, "gable", clay,   3, "v", 2.4, True),   # east main brick teaching wing (595)
        ("E_topbar",    17.6,  40.8,  26.0,  32.4, 10.6, brick, "gable", clay,   3, "u", 2.2, False),  # east top hook wing (595)
        ("E_low",       25.3,  40.8,  -8.8,  -2.4, 10.4, brick, "gable", clay,   3, "u", 2.2, False),  # east south bar (595)
        ("D_bar",        9.4,  30.8, -29.6, -20.4,  7.0, warm,  "flat",  "concrete_conc", 2, "u", None, False),  # SE connector (874)
    ]
    wing_rects = []
    coll_boxes = []
    ctr_main = (cx, ground_of(0, 0) + 2.0, cz)
    ok_any = False
    for wi, (nm, u0, u1, v0, v1, h, wm, rt, rm, fl, ra, rh, dbasic) in enumerate(wings):
        corners = [W(u0, v0, 0.0), W(u1, v0, 0.0), W(u1, v1, 0.0), W(u0, v1, 0.0)]
        c2 = [(p[0], p[2]) for p in corners]
        if corners_hit_asphalt(scene, c2, pad_m=0.45, grid_n=7):
            # small inward shift only (preserve full-sized wing)
            uc_, vc_ = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            shifted = False
            for du_, dv_ in ((0, 0.6), (0, -0.6), (0.6, 0), (-0.6, 0), (0.6, 0.6), (-0.6, -0.6)):
                tu0, tu1, tv0, tv1 = u0 + du_, u1 + du_, v0 + dv_, v1 + dv_
                tcs = [W(tu0, tv0, 0.0), W(tu1, tv0, 0.0), W(tu1, tv1, 0.0), W(tu0, tv1, 0.0)]
                tc2 = [(p[0], p[2]) for p in tcs]
                if not corners_hit_asphalt(scene, tc2, pad_m=0.35, grid_n=7):
                    u0, u1, v0, v1 = tu0, tu1, tv0, tv1
                    corners, c2 = tcs, tc2
                    shifted = True
                    break
            if not shifted:
                print(f"  [school] wing {nm} skipped (asphalt)")
                continue
        # per-wing terrain-following ground so buried plinth hugs local slope
        gvals = []
        for p in corners:
            try:
                gvals.append(float(scene.fsb.surface_y(p[0], p[2], mode="max_ground")))
            except Exception:
                gvals.append(float(scene.ground_y(p[0], p[2])))
        cwp = W(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.0)
        try:
            gvals.append(float(scene.fsb.surface_y(cwp[0], cwp[2], mode="max_ground")))
        except Exception:
            gvals.append(float(scene.ground_y(cwp[0], cwp[2])))
        gvals.sort()
        wgmin, wgmed = gvals[0], gvals[len(gvals) // 2]
        wbase = wgmin - 1.1
        _emit_wing(scene, W, u0, u1, v0, v1, wbase, wgmed, h, wm, rt, rm, fl, ribbon=True, frame_mat="WhiteFrameDE",
                   ridge_along=ra, roof_h=rh, deep_basic=dbasic)
        wing_rects.append((u0, u1, v0, v1))
        ok_any = True
        c_cx, c_cz = W(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.0)[0], W(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.0)[2]
        scene.register_collision_box(f"hero_schule_{nm}", "building", c_cx, c_cz, abs(u1 - u0), abs(v1 - v0), yaw,
                                     wgmin, h + 1.0, footprint_xz=c2)
        coll_boxes.append((min(p[0] for p in c2) - 0.5, max(p[0] for p in c2) + 0.5,
                           min(p[1] for p in c2) - 0.5, max(p[1] for p in c2) + 0.5))

    # ---- SE diagonal arts/classroom wing (way/441774874), rotated -68deg in local school uv
    dcu, dcv, dang, dL, dWd = 27.0, -40.0, -68.0, 31.0, 12.0
    dar = math.radians(dang)
    ddu, ddv = math.cos(dar), math.sin(dar)
    dpu, dpv = -ddv, ddu

    def Wd(a, b, wy):
        return W(dcu + a * ddu + b * dpu, dcv + a * ddv + b * dpv, wy)

    d_corners = [Wd(-dL * 0.5, -dWd * 0.5, 0.0), Wd(dL * 0.5, -dWd * 0.5, 0.0),
                 Wd(dL * 0.5, dWd * 0.5, 0.0), Wd(-dL * 0.5, dWd * 0.5, 0.0)]
    dc2 = [(p[0], p[2]) for p in d_corners]
    if not corners_hit_asphalt(scene, dc2, pad_m=0.45, grid_n=7):
        dgvals = [ground_of(dcu + su * dL * 0.5 * ddu + sv * dWd * 0.5 * dpu,
                            dcv + su * dL * 0.5 * ddv + sv * dWd * 0.5 * dpv)
                  for su in (-1, 1) for sv in (-1, 1)] + [ground_of(dcu, dcv)]
        dgvals.sort()
        dgmin, dgmed = dgvals[0], dgvals[len(dgvals) // 2]
        _emit_wing(scene, Wd, -dL * 0.5, dL * 0.5, -dWd * 0.5, dWd * 0.5, dgmin - 1.1, dgmed, 10.6, brick,
                   "gable", clay, 3, ribbon=True, frame_mat="WhiteFrameDE", ridge_along="u", roof_h=2.3, deep_basic=False)
        d_cx, d_cz = Wd(0.0, 0.0, 0.0)[0], Wd(0.0, 0.0, 0.0)[2]
        scene.register_collision_box("hero_schule_D", "building", d_cx, d_cz, dL, dWd, yaw + dang, dgmin, 11.8,
                                     footprint_xz=dc2)
        coll_boxes.append((min(p[0] for p in dc2) - 0.5, max(p[0] for p in dc2) + 0.5,
                           min(p[1] for p in dc2) - 0.5, max(p[1] for p in dc2) + 0.5))
        ok_any = True
    else:
        print("  [school] D wing diagonal skipped (asphalt)")

    # ---- North connector wing (way/441774876) closing the north side of the courtyard
    gvals = [ground_of(u, v) for u in (-23.2, 7.8) for v in (45.8, 57.6)] + [ground_of(-8.0, 52.0)]
    gvals.sort()
    cgmin, cgmed = gvals[0], gvals[len(gvals) // 2]
    n_corners = [W(-23.2, 45.8, 0.0), W(7.8, 45.8, 0.0), W(7.8, 57.6, 0.0), W(-23.2, 57.6, 0.0)]
    nc2 = [(p[0], p[2]) for p in n_corners]
    if not corners_hit_asphalt(scene, nc2, pad_m=0.45, grid_n=7):
        _emit_wing(scene, W, -23.2, 7.8, 45.8, 57.6, cgmin - 1.1, cgmed, 7.8, cream, "flat", "concrete_conc", 2,
                   ribbon=True, frame_mat="WhiteFrameDE", deep_basic=False)
        wing_rects.append((-23.2, 7.8, 45.8, 57.6))
        ncx, ncz = W(-7.7, 51.7, 0.0)[0], W(-7.7, 51.7, 0.0)[2]
        scene.register_collision_box("hero_schule_C", "building", ncx, ncz, 31.0, 11.8, yaw, cgmin, 8.8, footprint_xz=nc2)
        coll_boxes.append((min(p[0] for p in nc2) - 0.5, max(p[0] for p in nc2) + 0.5,
                           min(p[1] for p in nc2) - 0.5, max(p[1] for p in nc2) + 0.5))
        ok_any = True

    # ---- Glazed entrance canopy on the courtyard (south) side of north connector wing (Cycle 4: translucent glass roof + steel ribs)
    ce_u0, ce_u1, ce_v = -13.5, -0.5, 45.8
    ce_gs = [ground_of(u, v) for u in (ce_u0, ce_u1) for v in (ce_v - 2.6, ce_v)] + [ground_of(-7.0, ce_v - 1.0)]
    ce_gs.sort()
    egmin, egmed = ce_gs[0], ce_gs[len(ce_gs) // 2]
    # steel perimeter frame beams + cross ribs at 2.6 m spacing
    for uu in (ce_u0 - 0.5, ce_u1 + 0.5):
        emit_box_local(scene, W, uu - 0.12, uu + 0.12, ce_v - 2.5, ce_v, egmed + 4.02, egmed + 4.26, "KS079SchoolMetal", top=True)
    emit_box_local(scene, W, ce_u0 - 0.5, ce_u1 + 0.5, ce_v - 2.55, ce_v - 2.35, egmed + 3.96, egmed + 4.14, "KS079SchoolMetal", top=True)
    for k in range(1, 5):
        uu_r = ce_u0 + k * (ce_u1 - ce_u0) / 5.0
        emit_box_local(scene, W, uu_r - 0.07, uu_r + 0.07, ce_v - 2.45, ce_v, egmed + 4.01, egmed + 4.18, "KS079SchoolMetal", top=True)
    # translucent glass canopy glazing panels (sloped slightly from building wall to front beam)
    for k in range(5):
        ua = ce_u0 + k * (ce_u1 - ce_u0) / 5.0 + 0.08
        ub = ce_u0 + (k + 1) * (ce_u1 - ce_u0) / 5.0 - 0.08
        emit_face_out(scene, [W(ua, ce_v - 2.40, egmed + 4.35), W(ub, ce_v - 2.40, egmed + 4.35),
                              W(ub, ce_v - 0.05, egmed + 4.52), W(ua, ce_v - 0.05, egmed + 4.52)],
                      "BusShelterGlassDE", force_up=True, uv_scale=0.5)
    # canopy support columns (3 steel posts)
    for uu in (ce_u0, 0.5 * (ce_u0 + ce_u1), ce_u1):
        emit_box_local(scene, W, uu - 0.12, uu + 0.12, ce_v - 2.40, ce_v - 2.16, egmin - 1.0, egmed + 4.04,
                       "KS079SchoolMetal", top=False)
    # glazed entrance portal (double door + sidelights) on connector south wall
    A_c = (W(ce_u0, ce_v, 0.0)[0], W(ce_u0, ce_v, 0.0)[2])
    B_c = (W(ce_u1, ce_v, 0.0)[0], W(ce_u1, ce_v, 0.0)[2])
    emit_wall_window(scene, A_c, B_c, (W(-7.0, 40.0, 0.0)[0], W(-7.0, 40.0, 0.0)[2]), egmed + 0.12, egmed + 2.95, 0.5, 5.4,
                     glass_mat="THA7WindowAtlasDE", frame_mat="DarkMetalFrameDE", frame_dx=0.20, frame_dy=0.16, proud=0.05)
    # school name fascia above canopy
    sc_mat = ensure_sign(scene, "schule")
    if sc_mat is not None:
        fx0, fx1 = ce_u0 - 1.0, ce_u1 + 1.0
        fx_mid = 0.5 * (fx0 + fx1)
        p_mid = W(fx_mid, ce_v - 2.56, egmed + 4.68)
        # world outward normal toward courtyard (-v direction in local frame)
        nx_, nz_ = sa, -ca
        # ensure outward (from school center toward courtyard: point at W(-7, 30))
        cp = W(-7.0, 30.0, 0.0)
        if (cp[0] - p_mid[0]) * nx_ + (cp[2] - p_mid[2]) * nz_ < 0:
            nx_, nz_ = -nx_, -nz_
        add_shop_fascia(scene, p_mid[0], p_mid[1], p_mid[2], nx_, nz_, 11.2, 0.78, "schule", depth=0.12)

    # ---- Grounds: schoolyard asphalt-free concrete/block paving, sports court, lawns, paths, benches
    # Cycle 5: terrain at the school has a convex +0.4 m bump over the court; the FSB height field is
    # piecewise-triangular on a 4 m grid, so quads must be fine (0.8-1.4 m) and each nested layer
    # stepped >= 2 cm above its parent to avoid terrain poke-through / z-fighting seen in c5 render.
    def frame_patch(u0, u1, v0, v1, mat, step=1.4, lift=0.13, check_asph=True):
        nu = max(1, int(math.ceil((u1 - u0) / step)))
        nv = max(1, int(math.ceil((v1 - v0) / step)))
        du, dv = (u1 - u0) / nu, (v1 - v0) / nv
        for iu in range(nu):
            for iv in range(nv):
                ua, ub = u0 + iu * du, u0 + (iu + 1) * du
                va, vb = v0 + iv * dv, v0 + (iv + 1) * dv
                um, vm = 0.5 * (ua + ub), 0.5 * (va + vb)
                if any(r0 - 0.25 <= um <= r1 + 0.25 and s0 - 0.25 <= vm <= s1 + 0.25 for (r0, r1, s0, s1) in wing_rects):
                    continue
                wcs = [W(u, v, 0.0) for (u, v) in ((ua, va), (ub, va), (ub, vb), (ua, vb))]
                if check_asph and any(scene.is_asphalt(p[0], p[2]) for p in wcs):
                    continue
                pts = []
                for p in wcs:
                    try:
                        gy = float(scene.fsb.surface_y(p[0], p[2], mode="max_ground"))
                    except Exception:
                        gy = float(scene.ground_y(p[0], p[2]))
                    pts.append((p[0], gy + lift, p[2]))
                emit_face_out(scene, pts, mat, force_up=True, uv_scale=0.42)

    # courtyard circulation paving (single coarse-free slab grid; covers all wings' yard)
    frame_patch(-12.2, 29.8, 2.1, 45.4, "concrete_block_de", 1.4, lift=0.130)
    # green courtyard lawns (sit +5.5 cm above paving; chord err <= 0.058 m at step 1.2)
    frame_patch(-9.2, 6.2, 8.0, 31.0, "grass", 1.2, lift=0.185)
    frame_patch(-9.2, 14.4, 34.0, 44.2, "grass", 1.2, lift=0.185)
    frame_patch(16.2, 28.6, 8.4, 24.0, "grass", 1.2, lift=0.185)
    # painted primary school sports court: north of E_topbar is blocked (v 26..32.4), so new frame is
    # u 17.2..27.4, v 10.2..22.2. Each nested colour layer steps +5 cm to prevent z-fighting.
    frame_patch(16.2, 28.4, 9.2, 23.0, "concrete_block_de", 1.1, lift=0.240)
    frame_patch(17.2, 27.4, 10.2, 22.2, "KS079CourtRed", 1.0, lift=0.290)
    frame_patch(18.2, 26.4, 11.2, 21.2, "KS079CourtGreen", 1.0, lift=0.340)
    # white boundary lines, centre line and free-throw circles on top of the green court
    frame_patch(18.0, 26.6, 11.0, 11.26, "KS079CourtLine", 0.9, lift=0.390)
    frame_patch(18.0, 26.6, 21.14, 21.40, "KS079CourtLine", 0.9, lift=0.390)
    frame_patch(18.0, 18.26, 11.0, 21.4, "KS079CourtLine", 0.9, lift=0.390)
    frame_patch(26.34, 26.60, 11.0, 21.4, "KS079CourtLine", 0.9, lift=0.390)
    frame_patch(22.17, 22.43, 11.0, 21.4, "KS079CourtLine", 0.9, lift=0.390)
    for (cu_, cv_, rr_) in ((22.3, 16.2, 1.15), (22.3, 12.6, 0.95), (22.3, 19.8, 0.95)):
        segn = 20
        for s_i in range(segn):
            a0 = s_i * math.tau / segn
            a1 = (s_i + 1) * math.tau / segn
            p0 = W(cu_ + math.cos(a0) * rr_, cv_ + math.sin(a0) * rr_, 0.0)
            p1 = W(cu_ + math.cos(a1) * rr_, cv_ + math.sin(a1) * rr_, 0.0)
            px_, pz_ = p1[0] - p0[0], p1[2] - p0[2]
            pl_ = math.hypot(px_, pz_) or 1.0
            nxs, nzs = -pz_ / pl_ * 0.055, px_ / pl_ * 0.055
            y_l = ground_of(cu_ + math.cos(0.5 * (a0 + a1)) * rr_, cv_ + math.sin(0.5 * (a0 + a1)) * rr_) + 0.405
            emit_face_out(scene, [(p0[0] - nxs, y_l, p0[2] - nzs), (p1[0] - nxs, y_l, p1[2] - nzs),
                                  (p1[0] + nxs, y_l, p1[2] + nzs), (p0[0] + nxs, y_l, p0[2] + nzs)],
                          "KS079CourtLine", force_up=True, uv_scale=1.0)

    # basketball hoops at north & south court ends + west side (galvanized steel post, board, red rim)
    def add_hoop(u_h, v_h, dir_v):
        g_h = ground_of(u_h, v_h)
        emit_box_local(scene, W, u_h - 0.07, u_h + 0.07, v_h - 0.07, v_h + 0.07, g_h - 0.35, g_h + 3.36, "GalvSteelDE", top=True)
        v_arm0, v_arm1 = sorted((v_h, v_h + dir_v * 0.58))
        emit_box_local(scene, W, u_h - 0.05, u_h + 0.05, v_arm0, v_arm1, g_h + 2.98, g_h + 3.06, "GalvSteelDE", top=True)
        vb = v_h + dir_v * 0.58
        emit_box_local(scene, W, u_h - 0.90, u_h + 0.90, vb - 0.03, vb + 0.03, g_h + 2.72, g_h + 3.78, "WhiteFrameDE", top=True)
        emit_box_local(scene, W, u_h - 0.32, u_h + 0.32, vb - 0.045, vb + 0.045, g_h + 3.02, g_h + 3.48, "KS079CourtRed", top=False)
        v_rc = vb + dir_v * 0.42
        ctr_r = W(u_h, v_rc, 0.0)
        y_r = g_h + 3.05
        rad_r = 0.23
        for si in range(8):
            a0 = si * math.tau / 8.0
            a1 = (si + 1) * math.tau / 8.0
            am = 0.5 * (a0 + a1)
            x0_, z0_ = ctr_r[0] + math.cos(a0) * rad_r, ctr_r[2] + math.sin(a0) * rad_r
            x1_, z1_ = ctr_r[0] + math.cos(a1) * rad_r, ctr_r[2] + math.sin(a1) * rad_r
            tx_, tz_ = math.cos(am), math.sin(am)
            nx_, nz_ = -tz_ * 0.022, tx_ * 0.022
            emit_face_out(scene, [(x0_ - nx_, y_r, z0_ - nz_), (x1_ - nx_, y_r, z1_ - nz_),
                                  (x1_ + nx_, y_r, z1_ + nz_), (x0_ + nx_, y_r, z0_ + nz_)],
                          "KS079CourtRed", force_up=True, uv_scale=1.0)
            emit_face_out(scene, [(x0_ - nx_, y_r - 0.02, z0_ - nz_), (x0_ + nx_, y_r - 0.02, z0_ + nz_),
                                  (x1_ + nx_, y_r - 0.02, z1_ + nz_), (x1_ - nx_, y_r - 0.02, z1_ - nz_)],
                          "KS079CourtRed", away=(ctr_r[0], y_r + 1.0, ctr_r[2]), uv_scale=1.0)
        # small steel rim bracket
        emit_box_local(scene, W, u_h - 0.04, u_h + 0.04, vb, vb + dir_v * 0.42, g_h + 3.01, g_h + 3.06, "GalvSteelDE", top=True)
    add_hoop(22.3, 9.2, 1.0)
    add_hoop(22.3, 23.2, -1.0)

    # courtyard trees (inside lawn areas, clear of asphalt/buildings; scale modest)
    def court_tree(u, v, sp, sc_):
        p = W(u, v, 0.0)
        if scene.is_asphalt(p[0], p[2]) or is_water_cover(p[0], p[2], 0.0):
            return
        if any(r0 - 1.2 <= u <= r1 + 1.2 and s0 - 1.2 <= v <= s1 + 1.2 for (r0, r1, s0, s1) in wing_rects):
            return
        if 16.0 <= u <= 28.6 and 8.6 <= v <= 23.4:
            return
        try:
            scene.add_tree((p[0], p[2]), species=sp, scale=sc_, yaw_deg=(u * 13.0 + v * 7.0) % 360.0)
            if not hasattr(scene, "_tree_positions_cache"):
                scene._tree_positions_cache = []
            scene._tree_positions_cache.append((p[0], p[2]))
        except Exception:
            pass

    for idx_t, (u, v, sp, scl) in enumerate([
        (-6.0, 13.0, "linden", 0.72), (-5.0, 28.5, "linden", 0.70), (1.0, 20.5, "oak", 0.68),
        (1.0, 12.5, "linden", 0.68), (17.0, 43.5, "birch", 0.70), (14.8, 12.0, "linden", 0.64),
        (14.8, 27.5, "oak", 0.64), (2.0, 31.5, "linden", 0.68),
    ]):
        court_tree(u, v, sp, scl)

    # courtyard benches + schoolyard furniture (Cycle 4: 3 flagpoles, playground climbing/slide, extra benches)
    # Cycle 5: layered curved concrete-block promenade path connecting south bar walkway around the lawn edge
    # (subdivided 3x per span & per-vertex terrain height so it hugs the bump; +3.5 cm above lawn)
    path_uv = [(-7.0, 43.6), (-5.8, 41.2), (-4.2, 38.4), (-2.2, 35.4), (0.2, 32.2), (2.2, 28.8),
               (3.4, 24.8), (3.6, 20.6), (2.8, 16.4), (3.2, 12.4), (5.4, 9.6)]
    sub_p = 3
    for i_p in range(len(path_uv) - 1):
        ua0, va0 = path_uv[i_p]
        ub0, vb0 = path_uv[i_p + 1]
        dx_p, dy_p = ub0 - ua0, vb0 - va0
        Lp = math.hypot(dx_p, dy_p) or 1.0
        nx_p, ny_p = -dy_p / Lp * 0.95, dx_p / Lp * 0.95
        for k_p in range(sub_p):
            ta = k_p / sub_p
            tb = (k_p + 1) / sub_p
            ua, va = ua0 + dx_p * ta, va0 + dy_p * ta
            ub, vb = ua0 + dx_p * tb, va0 + dy_p * tb
            qs = [W(ua + nx_p, va + ny_p, 0.0), W(ua - nx_p, va - ny_p, 0.0),
                  W(ub - nx_p, vb - ny_p, 0.0), W(ub + nx_p, vb + ny_p, 0.0)]
            if any(scene.is_asphalt(q[0], q[2]) for q in qs):
                continue
            pts_p = []
            for q in qs:
                try:
                    gq = float(scene.fsb.surface_y(q[0], q[2], mode="max_ground"))
                except Exception:
                    gq = float(scene.ground_y(q[0], q[2]))
                pts_p.append((q[0], gq + 0.220, q[2]))
            emit_face_out(scene, pts_p, "concrete_block_de", force_up=True, uv_scale=0.45)
    # white-striped schoolyard benches along the new court east apron
    for (bu_, bv_, byaw) in ((28.5, 14.4, 90.0), (28.5, 18.6, 90.0), (20.0, 23.6, 0.0)):
        bg_ = ground_of(bu_, bv_)
        br = math.radians(byaw)
        cb_, sb_ = math.cos(br), math.sin(br)
        def Wbj(uu, vv, wy, _c=W(bu_, bv_, 0.0), _g=bg_, _cb=cb_, _sb=sb_):
            return (_c[0] + uu * _cb - vv * _sb, wy, _c[2] + uu * _sb + vv * _cb)
        emit_box_local(scene, Wbj, -0.86, 0.86, -0.24, 0.24, bg_ + 0.43, bg_ + 0.49, "FurnDE_Timber", top=True)
        emit_box_local(scene, Wbj, -0.86, 0.86, -0.27, -0.20, bg_ + 0.56, bg_ + 0.95, "FurnDE_Timber", top=True)
        for uu in (-0.72, 0.72):
            emit_box_local(scene, Wbj, uu - 0.04, uu + 0.04, -0.26, -0.19, bg_ - 0.10, bg_ + 0.95, "FurnDE_AnthraciteSteel", top=True)
            emit_box_local(scene, Wbj, uu - 0.04, uu + 0.04, -0.20, 0.20, bg_ - 0.10, bg_ + 0.43, "FurnDE_AnthraciteSteel", top=True)
    # 3 galvanized steel school flagpoles on the north lawn apron west of canopy
    for fi, (fu, fv) in enumerate(((-8.5, 38.6), (-6.2, 38.2), (-3.9, 37.8))):
        pfg = ground_of(fu, fv)
        emit_box_local(scene, W, fu - 0.05, fu + 0.05, fv - 0.05, fv + 0.05,
                       pfg - 0.35, pfg + 3.4, "GalvSteelDE", top=True, away=(W(fu + 1.0, fv, pfg)[0], pfg + 1.0, W(fu + 1.0, fv, pfg)[2]))
        emit_box_local(scene, W, fu - 0.16, fu + 0.16, fv - 0.16, fv + 0.16, pfg - 0.25, pfg + 0.10, "concrete_conc", top=True)

    # small playground timber/steel climbing frame + slide on south-west lawn (-7..-1, 15..22)
    pg_u0, pg_v0 = -8.2, 15.5
    pg_g = ground_of(pg_u0, pg_v0)
    for du_p in (0.0, 2.2):
        for dv_p in (0.0, 2.2):
            emit_box_local(scene, W, pg_u0 + du_p - 0.06, pg_u0 + du_p + 0.06,
                           pg_v0 + dv_p - 0.06, pg_v0 + dv_p + 0.06,
                           pg_g - 0.3, pg_g + 2.35, "FurnDE_Timber", top=True)
    emit_box_local(scene, W, pg_u0 - 0.1, pg_u0 + 2.3, pg_v0 - 0.1, pg_v0 + 2.3, pg_g + 2.20, pg_g + 2.32, "FurnDE_Timber", top=True)
    # slide ramp descending east from platform
    emit_face_out(scene, [W(pg_u0 + 2.2, pg_v0 + 0.4, pg_g + 1.35), W(pg_u0 + 2.2, pg_v0 + 1.8, pg_g + 1.35),
                          W(pg_u0 + 5.0, pg_v0 + 1.8, pg_g + 0.22), W(pg_u0 + 5.0, pg_v0 + 0.4, pg_g + 0.22)],
                  "GalvSteelDE", force_up=True, uv_scale=0.8)
    emit_box_local(scene, W, pg_u0 + 4.85, pg_u0 + 5.02, pg_v0 + 0.40, pg_v0 + 0.52, pg_g - 0.3, pg_g + 0.25, "GalvSteelDE", top=True)
    emit_box_local(scene, W, pg_u0 + 4.85, pg_u0 + 5.02, pg_v0 + 1.68, pg_v0 + 1.80, pg_g - 0.3, pg_g + 0.25, "GalvSteelDE", top=True)

    # courtyard benches + bike shelter rack (simple grounded structures)
    for (u, v, yaw_b) in ((14.0, 29.0, 24.0), (14.6, 4.8, 24.0), (3.0, 42.0, 204.0),
                          (3.0, 8.2, 204.0), (13.4, 26.2, 114.0)):
        p = W(u, v, 0.0)
        gy = scene.ground_y(p[0], p[2])
        bx = (p[0], gy, p[2])
        by = math.radians(yaw_b)
        cxb, sxb = math.cos(by), math.sin(by)

        def Wb(uu, vv, wy):
            return (bx[0] + uu * cxb - vv * sxb, wy, bx[2] + uu * sxb + vv * cxb)

        for uu in (-0.70, 0.70):
            emit_box_local(scene, Wb, uu - 0.05, uu + 0.05, -0.22, 0.22, gy - 0.18, gy + 0.45, "FurnDE_AnthraciteSteel", top=True)
        emit_box_local(scene, Wb, -0.86, 0.86, -0.24, 0.24, gy + 0.43, gy + 0.49, "FurnDE_Timber", top=True)
        emit_box_local(scene, Wb, -0.86, 0.86, -0.27, -0.20, gy + 0.56, gy + 0.95, "FurnDE_Timber", top=True)
        for uu in (-0.70, 0.70):
            emit_box_local(scene, Wb, uu - 0.04, uu + 0.04, -0.26, -0.19, gy - 0.10, gy + 0.95, "FurnDE_AnthraciteSteel", top=True)

    # covered bicycle shelter (grounded steel frame + translucent roof) on courtyard east side
    bu_c, bv_c = 12.0, 9.0
    bg = ground_of(bu_c, bv_c)
    for uu in (-3.0, 0.0, 3.0):
        for vv in (-1.0, 1.0):
            emit_box_local(scene, W, bu_c + uu - 0.05, bu_c + uu + 0.05, bv_c + vv - 0.05, bv_c + vv + 0.05,
                           bg - 0.25, bg + 2.25, "DarkMetalFrameDE", top=True)
    emit_box_local(scene, W, bu_c - 3.3, bu_c + 3.3, bv_c - 1.25, bv_c + 1.25, bg + 2.25, bg + 2.34, "KS079SchoolMetal", top=True)
    # bike rack hoops
    for uu in (-2.0, -1.0, 1.0, 2.0):
        emit_box_local(scene, W, bu_c + uu - 0.03, bu_c + uu + 0.03, bv_c - 0.55, bv_c + 0.55, bg - 0.2, bg + 0.78, "GalvSteelDE", top=True)

    # ---- Sports hall sRR3 (L-plan: long south bar + west block) in frame ctr (9288.1,-8971.2), yaw 24.1
    hcx, hcz = 9288.1, -8971.2
    hyaw = 24.1
    hca, hsa = math.cos(math.radians(hyaw)), math.sin(math.radians(hyaw))

    def Wh(u, v, wy):
        return (hcx + u * hca - v * hsa, wy, hcz + u * hsa + v * hca)

    for (u0, u1, v0, v1, hh, wm, rt, rm, fl, ra, rh, dbasic, tag) in [
        (-37.0, 38.0, 3.0, 18.0, 10.0, "brick_red_de", "gable", "roof_slate_de", 2, "u", 3.0, False, "hero_turnhalle"),
        (-37.0, -16.0, -17.0, 3.0, 8.4, "plaster_warm_de", "flat", "concrete_conc", 2, "u", None, False, "hero_turnhalle_w"),
    ]:
        corners = [Wh(u0, v0, 0.0), Wh(u1, v0, 0.0), Wh(u1, v1, 0.0), Wh(u0, v1, 0.0)]
        c2 = [(p[0], p[2]) for p in corners]
        if corners_hit_asphalt(scene, c2, pad_m=0.45, grid_n=5):
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            u0, u1 = uc + (u0 - uc) * 0.9, uc + (u1 - uc) * 0.9
            v0, v1 = vc + (v0 - vc) * 0.9, vc + (v1 - vc) * 0.9
            corners = [Wh(u0, v0, 0.0), Wh(u1, v0, 0.0), Wh(u1, v1, 0.0), Wh(u0, v1, 0.0)]
            c2 = [(p[0], p[2]) for p in corners]
        if corners_hit_asphalt(scene, c2, pad_m=0.4, grid_n=5):
            print("  [hall] wing skipped (asphalt)")
            continue
        hgs = []
        for p in corners:
            try:
                hgs.append(float(scene.fsb.surface_y(p[0], p[2], mode="max_ground")))
            except Exception:
                hgs.append(float(scene.ground_y(p[0], p[2])))
        hwp = Wh(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.0)
        hgs.append(scene.ground_y(hwp[0], hwp[2]))
        hgs.sort()
        hgmin_w, hgmed_w = hgs[0], hgs[len(hgs) // 2]
        _emit_wing(scene, Wh, u0, u1, v0, v1, hgmin_w - 1.1, hgmed_w, hh, wm, rt, rm, fl, ribbon=True,
                   frame_mat="WhiteFrameDE", ridge_along=ra, roof_h=rh, plinth_mat="plinth_dark_de", deep_basic=dbasic)
        hcx_, hcz_ = Wh(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.0)[0], Wh(0.5 * (u0 + u1), 0.5 * (v0 + v1), 0.0)[2]
        scene.register_collision_box(tag, "building", hcx_, hcz_, abs(u1 - u0), abs(v1 - v0), hyaw,
                                     hgmin_w, hh + 0.8, footprint_xz=c2)
        coll_boxes.append((min(p[0] for p in c2) - 0.5, max(p[0] for p in c2) + 0.5,
                           min(p[1] for p in c2) - 0.5, max(p[1] for p in c2) + 0.5))

    # expose hero building boxes so landmark/tree scatter keeps clear of the whole campus
    if not hasattr(scene, "_hero_boxes_cache"):
        scene._hero_boxes_cache = []
    scene._hero_boxes_cache.extend(coll_boxes)
    return ok_any


def build_gartenbau_complex(scene, gt, rect):
    """Gartneri Malkomes NE: 6 translucent glasshouses (BusShelterGlassDE + white frame), timber barn, Hofladen."""
    reg_solids(scene)
    # ---- Glasshouses (exact OBB footprints)
    gh_count = 0
    for b in gt["buildings"]:
        if b["id"] not in GLASSHOUSE_IDS:
            continue
        cx, cz = float(b["cx"]), float(b["cz"])
        if not (rect[0] <= cx <= rect[1] and rect[2] <= cz <= rect[3]):
            continue
        poly = b.get("polygon_world") or []
        if len(poly) < 3:
            continue
        _, met = kbk.oriented_rect_from_poly(poly)
        L0, W0 = float(met["length"]), float(met["width"])
        area = float(b.get("area_m2") or L0 * W0)
        s = min(1.0, math.sqrt(max(area * 1.02, 40.0) / max(1.0, L0 * W0)))
        L, W = max(6.0, L0 * s), max(5.0, W0 * s)
        cxm, czm = float(met["cx"]), float(met["cz"])
        yaw = float(met["yaw_rad"])
        ca, sa = math.cos(yaw), math.sin(yaw)
        corners = obb_corners_w(cxm, czm, ca, sa, L, W)
        if corners_hit_asphalt(scene, corners, pad_m=0.45, grid_n=4):
            s *= 0.9
            L, W = L * 0.9, W * 0.9
            corners = obb_corners_w(cxm, czm, ca, sa, L, W)
            if corners_hit_asphalt(scene, corners, pad_m=0.35, grid_n=4):
                continue
        hl, hw = L * 0.5, W * 0.5

        def Wg(u, v, wy):
            return (cxm + u * ca - v * sa, wy, czm + u * sa + v * ca)

        gmin, gmed = ground_stats(scene, [(cxm, czm)] + corners)
        base = gmin - 0.55
        eave = gmed + 2.75
        ridge = eave + min(2.4, max(1.4, 0.22 * W))
        glass = "BusShelterGlassDE"
        frame = "WhiteFrameDE"
        ctr = (cxm, gmed + 2.0, czm)
        # perimeter walls (glass) + eave/ridge/gable frames
        for (pa, pb) in (((-hl, hw), (hl, hw)), ((hl, -hw), (-hl, -hw)), ((hl, hw), (hl, -hw)), ((-hl, -hw), (-hl, hw))):
            emit_face_out(scene, [Wg(pa[0], pa[1], base), Wg(pb[0], pb[1], base), Wg(pb[0], pb[1], eave), Wg(pa[0], pa[1], eave)],
                          glass, away=ctr, uv_scale=0.5)
        # gable triangles glass
        emit_face_out(scene, [Wg(hl, hw, eave), Wg(hl, -hw, eave), Wg(hl, 0.0, ridge)], glass, away=ctr, uv_scale=0.5)
        emit_face_out(scene, [Wg(-hl, -hw, eave), Wg(-hl, hw, eave), Wg(-hl, 0.0, ridge)], glass, away=ctr, uv_scale=0.5)
        # multi-ridge glass roof
        n_r = max(1, min(4, int(round(W / 5.0))))
        w_sub = W / n_r
        for ri in range(n_r):
            v0 = -hw + ri * w_sub
            vm = v0 + w_sub * 0.5
            v1 = v0 + w_sub
            r_y = eave + min(2.2, max(1.2, 0.20 * w_sub))
            if n_r == 1:
                vm = 0.0
                r_y = ridge
            emit_face_out(scene, [Wg(-hl, v0, eave), Wg(hl, v0, eave), Wg(hl, vm, r_y), Wg(-hl, vm, r_y)],
                          glass, away=(cxm, eave - 1.0, czm), uv_scale=0.5)
            emit_face_out(scene, [Wg(hl, v1, eave), Wg(-hl, v1, eave), Wg(-hl, vm, r_y), Wg(hl, vm, r_y)],
                          glass, away=(cxm, eave - 1.0, czm), uv_scale=0.5)
            # ridge girder
            emit_box_local(scene, Wg, -hl, hl, vm - 0.045, vm + 0.045, r_y - 0.04, r_y + 0.10, frame, top=True, away=ctr)
        # eave beams along both long sides
        for sv in (-hw, hw):
            emit_box_local(scene, Wg, -hl, hl, sv - 0.05, sv + 0.05, eave - 0.08, eave + 0.06, frame, top=True, away=ctr)
        # vertical mullions on long walls
        nm = max(2, int(round(L / 3.2)))
        for k in range(nm + 1):
            uu = -hl + k * (L / nm)
            if k % 2 == 0 or True:
                emit_box_local(scene, Wg, uu - 0.045, uu + 0.045, hw - 0.05, hw + 0.05, base, eave, frame, top=False, away=ctr)
                emit_box_local(scene, Wg, uu - 0.045, uu + 0.045, -hw - 0.05, -hw + 0.05, base, eave, frame, top=False, away=ctr)
        # gable end posts + mid post
        for su in (-hl, hl):
            for sv in (-hw, hw):
                emit_box_local(scene, Wg, su - 0.055, su + 0.055, sv - 0.055, sv + 0.055, base, eave, frame, top=False, away=ctr)
        scene.register_collision_box(f"hero_glas_{gh_count}", "structure", cxm, czm, L, W, math.degrees(yaw),
                                     gmin, 5.0, footprint_xz=corners)
        gh_count += 1

    # ---- Barn way/373088768 (big timber/brick barn, ~40x29m, gable clay roof)
    barn = next((b for b in gt["buildings"] if b["id"] == BARN_ID), None)
    if barn is not None:
        poly = barn["polygon_world"]
        _, met = kbk.oriented_rect_from_poly(poly)
        L0, W0 = float(met["length"]), float(met["width"])
        area = float(barn.get("area_m2") or L0 * W0)
        s = min(1.0, math.sqrt(max(area * 1.02, 60.0) / max(1.0, L0 * W0)))
        L, W = L0 * s, W0 * s
        cxm, czm, yaw = float(met["cx"]), float(met["cz"]), float(met["yaw_rad"])
        ca, sa = math.cos(yaw), math.sin(yaw)
        corners = obb_corners_w(cxm, czm, ca, sa, L, W)
        gmin, gmed = ground_stats(scene, [(cxm, czm)] + corners)
        base = gmin - 1.0
        eave = gmed + 5.2
        ridge = gmed + 10.4

        def Wb(u, v, wy):
            return (cxm + u * ca - v * sa, wy, czm + u * sa + v * ca)

        hl, hw = L * 0.5, W * 0.5
        ctr = (cxm, gmed + 2.5, czm)
        # lower brick-sand band + timber upper band
        for (pa, pb) in (((-hl, hw), (hl, hw)), ((hl, -hw), (-hl, -hw)), ((hl, hw), (hl, -hw)), ((-hl, -hw), (-hl, hw))):
            emit_face_out(scene, [Wb(pa[0], pa[1], base), Wb(pb[0], pb[1], base), Wb(pb[0], pb[1], gmed + 2.1), Wb(pa[0], pa[1], gmed + 2.1)],
                          "concrete_block_de", away=ctr, uv_scale=0.4)
            emit_face_out(scene, [Wb(pa[0], pa[1], gmed + 2.1), Wb(pb[0], pb[1], gmed + 2.1), Wb(pb[0], pb[1], eave), Wb(pa[0], pa[1], eave)],
                          "KS079BarnTimber", away=ctr, uv_scale=0.45)
        # gable ends timber
        emit_face_out(scene, [Wb(hl, hw, eave), Wb(hl, -hw, eave), Wb(hl, 0.0, ridge)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        emit_face_out(scene, [Wb(-hl, -hw, eave), Wb(-hl, hw, eave), Wb(-hl, 0.0, ridge)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        # roof
        ov = 0.6
        ye = eave - 0.10
        emit_face_out(scene, [Wb(-hl - ov, hw + ov, ye), Wb(hl + ov, hw + ov, ye), Wb(hl + ov, 0.0, ridge), Wb(-hl - ov, 0.0, ridge)],
                      "roof_clay_de", away=(cxm, eave - 1.5, czm), uv_scale=0.35)
        emit_face_out(scene, [Wb(hl + ov, -hw - ov, ye), Wb(-hl - ov, -hw - ov, ye), Wb(-hl - ov, 0.0, ridge), Wb(hl + ov, 0.0, ridge)],
                      "roof_clay_de", away=(cxm, eave - 1.5, czm), uv_scale=0.35)
        # big timber barn doors on both gable ends + hayloft openings
        for su in (-hl, hl):
            A = (Wb(su, -hw, 0.0)[0], Wb(su, -hw, 0.0)[2])
            B = (Wb(su, hw, 0.0)[0], Wb(su, hw, 0.0)[2])
            emit_wall_window(scene, A, B, (cxm, czm), gmed + 0.05, gmed + 4.4, 0.5, 4.6, glass_mat="KS079BarnTimber",
                             frame_mat="plinth_dark_de", frame_dx=0.22, frame_dy=0.18, proud=0.05)
            emit_wall_window(scene, A, B, (cxm, czm), eave + 0.5, ridge - 0.9, 0.5, 1.4, glass_mat="DarkMetalFrameDE",
                             frame_mat="KS079BarnTimber", frame_dx=0.14, frame_dy=0.12, proud=0.045)
        # stable windows on long sides
        for side in (1, -1):
            A = (Wb(-hl, side * hw, 0.0)[0], Wb(-hl, side * hw, 0.0)[2])
            B = (Wb(hl, side * hw, 0.0)[0], Wb(hl, side * hw, 0.0)[2])
            for fr_ in (0.18, 0.38, 0.62, 0.82):
                emit_wall_window(scene, A, B, (cxm, czm), gmed + 2.4, gmed + 3.6, fr_, 0.85,
                                 frame_mat="KS079BarnTimber", frame_dx=0.12, frame_dy=0.10, proud=0.04)
        scene.register_collision_box("hero_scheune_gross", "building", cxm, czm, L, W, math.degrees(yaw), gmin, 11.0, footprint_xz=corners)

    # ---- Hofladen way/373088759 (farmhouse shop, 25.6 x 15.6m, timber gable + shopfront + awning)
    hof = next((b for b in gt["buildings"] if b["id"] == HOFLADEN_ID), None)
    if hof is not None:
        poly = hof["polygon_world"]
        _, met = kbk.oriented_rect_from_poly(poly)
        L0, W0 = float(met["length"]), float(met["width"])
        area = float(hof.get("area_m2") or L0 * W0)
        s = min(1.0, math.sqrt(max(area * 1.02, 60.0) / max(1.0, L0 * W0)))
        L, W = L0 * s, W0 * s
        cxm, czm, yaw = float(met["cx"]), float(met["cz"]), float(met["yaw_rad"])
        ca, sa = math.cos(yaw), math.sin(yaw)
        corners = obb_corners_w(cxm, czm, ca, sa, L, W)
        gmin, gmed = ground_stats(scene, [(cxm, czm)] + corners)
        base = gmin - 1.0
        eave = gmed + 6.3
        ridge = gmed + 10.4

        def Wh(u, v, wy):
            return (cxm + u * ca - v * sa, wy, czm + u * sa + v * ca)

        hl, hw = L * 0.5, W * 0.5
        ctr = (cxm, gmed + 2.5, czm)
        emit_face_out(scene, [Wh(-hl, hw, base), Wh(hl, hw, base), Wh(hl, hw, gmed + 2.2), Wh(-hl, hw, gmed + 2.2)], "plaster_warm_de", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wh(-hl, hw, gmed + 2.2), Wh(hl, hw, gmed + 2.2), Wh(hl, hw, eave), Wh(-hl, hw, eave)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        emit_face_out(scene, [Wh(hl, -hw, base), Wh(-hl, -hw, base), Wh(-hl, -hw, gmed + 2.2), Wh(hl, -hw, gmed + 2.2)], "plaster_warm_de", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wh(hl, -hw, gmed + 2.2), Wh(-hl, -hw, gmed + 2.2), Wh(-hl, -hw, eave), Wh(hl, -hw, eave)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        emit_face_out(scene, [Wh(-hl, -hw, base), Wh(-hl, hw, base), Wh(-hl, hw, gmed + 2.2), Wh(-hl, -hw, gmed + 2.2)], "plaster_warm_de", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wh(-hl, -hw, gmed + 2.2), Wh(-hl, hw, gmed + 2.2), Wh(-hl, hw, eave), Wh(-hl, -hw, eave)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        emit_face_out(scene, [Wh(-hl, -hw, eave), Wh(-hl, hw, eave), Wh(-hl, 0.0, ridge)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        emit_face_out(scene, [Wh(hl, hw, base), Wh(hl, -hw, base), Wh(hl, -hw, gmed + 2.2), Wh(hl, hw, gmed + 2.2)], "plaster_warm_de", away=ctr, uv_scale=0.4)
        emit_face_out(scene, [Wh(hl, hw, gmed + 2.2), Wh(hl, -hw, gmed + 2.2), Wh(hl, -hw, eave), Wh(hl, hw, eave)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        emit_face_out(scene, [Wh(hl, hw, eave), Wh(hl, -hw, eave), Wh(hl, 0.0, ridge)], "KS079BarnTimber", away=ctr, uv_scale=0.45)
        ov = 0.55
        ye = eave - 0.10
        emit_face_out(scene, [Wh(-hl - ov, hw + ov, ye), Wh(hl + ov, hw + ov, ye), Wh(hl + ov, 0.0, ridge), Wh(-hl - ov, 0.0, ridge)],
                      "roof_clay_de", away=(cxm, eave - 1.5, czm), uv_scale=0.35)
        emit_face_out(scene, [Wh(hl + ov, -hw - ov, ye), Wh(-hl - ov, -hw - ov, ye), Wh(-hl - ov, 0.0, ridge), Wh(hl + ov, 0.0, ridge)],
                      "roof_clay_de", away=(cxm, eave - 1.5, czm), uv_scale=0.35)
        # shopfront on +v long face
        A_s = (Wh(-hl, hw, 0.0)[0], Wh(-hl, hw, 0.0)[2])
        B_s = (Wh(hl, hw, 0.0)[0], Wh(hl, hw, 0.0)[2])
        for fr_ in (0.16, 0.32, 0.50, 0.68, 0.84):
            emit_wall_window(scene, A_s, B_s, (cxm, czm), gmed + 0.55, gmed + 2.65, fr_, 2.0,
                             frame_mat="KS079BarnTimber", frame_dx=0.12, frame_dy=0.10, proud=0.04)
        # red awning strip + farm sign board
        emit_face_out(scene, [Wh(-hl + 0.8, hw + 0.05, gmed + 3.15), Wh(hl - 0.8, hw + 0.05, gmed + 3.15),
                              Wh(hl - 0.8, hw + 1.15, gmed + 2.75), Wh(-hl + 0.8, hw + 1.15, gmed + 2.75)],
                      "KS079AwningRed", away=(cxm, gmed + 2.0, czm), uv_scale=0.6)
        # crisp Hofladen fascia board (replaces blank ochre board)
        A_hl = (Wh(-hl, hw, 0.0)[0], Wh(-hl, hw, 0.0)[2])
        B_hl = (Wh(hl, hw, 0.0)[0], Wh(hl, hw, 0.0)[2])
        dxf_, dzf_ = (B_hl[0] - A_hl[0]) / L, (B_hl[1] - A_hl[1]) / L
        nx_, nz_ = -dzf_, dxf_
        mx_h, mz_h = Wh(0.0, hw, 0.0)[0], Wh(0.0, hw, 0.0)[2]
        if (mx_h - cxm) * nx_ + (mz_h - czm) * nz_ < 0:
            nx_, nz_ = -nx_, -nz_
        add_shop_fascia(scene, mx_h, gmed + 4.48, mz_h, nx_, nz_, min(L - 3.6, 11.0), 0.66, "malkomess_hof", depth=0.14)
        # malkomess fascia on the north long side
        A_hn = (Wh(hl, -hw, 0.0)[0], Wh(hl, -hw, 0.0)[2])
        B_hn = (Wh(-hl, -hw, 0.0)[0], Wh(-hl, -hw, 0.0)[2])
        dxn_, dzn_ = (B_hn[0] - A_hn[0]) / L, (B_hn[1] - A_hn[1]) / L
        nxn_, nzn_ = -dzn_, dxn_
        mx_n, mz_n = Wh(0.0, -hw, 0.0)[0], Wh(0.0, -hw, 0.0)[2]
        if (mx_n - cxm) * nxn_ + (mz_n - czm) * nzn_ < 0:
            nxn_, nzn_ = -nxn_, -nzn_
        add_shop_fascia(scene, mx_n, gmed + 4.42, mz_n, nxn_, nzn_, min(L - 3.6, 9.0), 0.62, "malkomess", depth=0.14)
        # north face windows
        A_n = (Wh(hl, -hw, 0.0)[0], Wh(hl, -hw, 0.0)[2])
        B_n = (Wh(-hl, -hw, 0.0)[0], Wh(-hl, -hw, 0.0)[2])
        for fr_ in (0.18, 0.50, 0.82):
            emit_wall_window(scene, A_n, B_n, (cxm, czm), gmed + 3.7, gmed + 4.85, fr_, 1.1, frame_mat="KS079BarnTimber")
        # gable ends: windows + door
        for su in (-hl, hl):
            A = (Wh(su, -hw, 0.0)[0], Wh(su, -hw, 0.0)[2])
            B = (Wh(su, hw, 0.0)[0], Wh(su, hw, 0.0)[2])
            emit_wall_window(scene, A, B, (cxm, czm), gmed + 1.2, gmed + 2.25, 0.5, 1.1, frame_mat="KS079BarnTimber")
            emit_wall_window(scene, A, B, (cxm, czm), gmed + 3.75, gmed + 4.85, 0.5, 1.1, frame_mat="KS079BarnTimber")
        scene.register_collision_box("hero_hofladen", "building", cxm, czm, L, W, math.degrees(yaw), gmin, 11.0, footprint_xz=corners)
    return gh_count


# ---------------------------------------------------------------- fence helper
def add_picket_fence(scene, pts_xz, height=0.88, gap_m=0.115):
    """Lean grounded wooden picket fence along a polyline (~12 verts/m vs ~100 verts/m previously).
    Uses solid double-sided plank bands split into 2 m picket-slotted panels with posts every 2 m.
    Every panel is checked against live asphalt so road_hits stays 0."""
    mat = "KS079PicketWood"
    total = 0.0
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        dx, dz = x1 - x0, z1 - z0
        L = math.hypot(dx, dz)
        if L < 1.2:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        n_pan = max(1, int(round(L / 2.2)))
        pl = L / n_pan
        for k in range(n_pan):
            ua = k * pl
            ub = ua + pl
            um = 0.5 * (ua + ub)
            clear = True
            for uu in (ua, um, ub):
                for lat in (-0.18, 0.0, 0.18):
                    if scene.is_asphalt(x0 + ux * uu + nx * lat, z0 + uz * uu + nz * lat):
                        clear = False
                        break
                if not clear:
                    break
            if not clear:
                continue
            mx, mz = x0 + ux * um, z0 + uz * um
            gy0 = scene.ground_y(x0 + ux * ua, z0 + uz * ua) - 0.10
            gy1 = scene.ground_y(x0 + ux * ub, z0 + uz * ub) - 0.10
            # main slatted panel: 2 narrow vertical gaps simulated by 2 horizontal rails + 3 vertical board strips (cheap: 1 upper+lower band + post)
            p_a0 = (x0 + ux * ua, gy0, z0 + uz * ua)
            p_b0 = (x0 + ux * ub, gy1, z0 + uz * ub)
            p_b1 = (p_b0[0], gy1 + height + 0.10, p_b0[2])
            p_a1 = (p_a0[0], gy0 + height + 0.10, p_a0[2])
            emit_face_out(scene, [p_a0, p_b0, p_b1, p_a1], mat, away=(mx + nx * 3, gy0 + 0.5, mz + nz * 3), uv_scale=1.0)
            # top rail cap slightly proud on both sides (reads as a 2-rail post & rail timber fence from street level)
            cap_a = (p_a0[0], gy0 + height * 0.58, p_a0[2])
            cap_b = (p_b0[0], gy1 + height * 0.58, p_b0[2])
            emit_face_out(scene, [cap_a, cap_b, (cap_b[0], cap_b[1] + 0.09, cap_b[2]), (cap_a[0], cap_a[1] + 0.09, cap_a[2])],
                          mat, away=(mx + nx * 3, gy0 + 0.75, mz + nz * 3), uv_scale=1.0)
            # post at panel start (grounded -0.18 m)
            pa = (p_a0[0], p_a0[1] - 0.08, p_a0[2])
            pb = (pa[0] + ux * 0.13, gy1 - 0.08, pa[2] + uz * 0.13)
            emit_face_out(scene, [pa, pb, (pb[0], gy1 + height + 0.16, pb[2]), (pa[0], gy0 + height + 0.16, pa[2])],
                          mat, away=(mx + nx * 3, gy0 + 0.5, mz + nz * 3), uv_scale=1.0)
        total += L
    return total


# ---------------------------------------------------------------- streetscape / props
def _snapshot(scene):
    return (len(scene.mesh.verts), len(scene.mesh.faces), len(scene.curb_profiles), len(scene.prop_anchors), len(scene.collision_boxes))


def _rollback(scene, snap):
    nv, nf, ncp, npa, ncb = snap
    del scene.mesh.verts[nv:]
    del scene.mesh.face_mats[nf:]
    del scene.mesh.face_uvs[nf:]
    del scene.mesh.face_smooth[nf:]
    del scene.mesh.faces[nf:]
    del scene.curb_profiles[ncp:]
    del scene.prop_anchors[npa:]
    del scene.collision_boxes[ncb:]


def add_clean_sidewalks(scene, rect, street_names, max_runs=18, chunk_n=16):
    """Dense-knot (0.85 m) offset sidewalk + granite curb runs along real street polylines.
    Accepts shorter ~13 m runnable chunks so steep Osterberg lanes (N1-N3) and street bends can
    host beveled granite curb/paver runs. Each candidate is post-validated against
    scene.curb_profiles[-1].y_top (1 m bin median step <= 0.032 m and curvature <= 0.055 1/m)
    and rolled back on failure (guarantees curb_wavy == 0)."""
    from mapkit.terrain_math import smooth_road_edge_y
    from mapkit.streets import _polyline_normals
    x0, x1, z0, z1 = rect
    runs_added = []
    name_order = [n for n in street_names] if isinstance(street_names, (list, tuple)) else list(street_names)
    name_rank = {n: i for i, n in enumerate(name_order)}
    streets_sorted = sorted(
        [st for st in scene._streets_cache if st.get("name") in name_rank],
        key=lambda st: name_rank.get(st.get("name"), 999),
    )
    for st in streets_sorted:
        g = st.get("geometry_world") or []
        if len(g) < 2:
            continue
        # resample street centerline every 0.85 m
        cl = []
        for i in range(len(g) - 1):
            ax, az = float(g[i][0]), float(g[i][1])
            bx, bz = float(g[i + 1][0]), float(g[i + 1][1])
            L = math.hypot(bx - ax, bz - az)
            n = max(1, int(round(L / 0.85)))
            for k in range(n):
                t = k / float(n)
                cl.append((ax + (bx - ax) * t, az + (bz - az) * t))
        cl.append((float(g[-1][0]), float(g[-1][1])))
        if len(cl) < 12:
            continue
        i = 0
        while i + chunk_n <= len(cl):
            chunk = cl[i:i + chunk_n]
            i += chunk_n
            if len(runs_added) >= max_runs:
                return runs_added
            mid = chunk[len(chunk) // 2]
            if not (x0 + 3.5 <= mid[0] <= x1 - 3.5 and z0 + 3.5 <= mid[1] <= z1 - 3.5):
                continue
            if not all(x0 + 1.5 <= p[0] <= x1 - 1.5 and z0 + 1.5 <= p[1] <= z1 - 1.5 for p in chunk):
                continue
            for side in (1, -1):
                offs = []
                ok = True
                for j, (x, z) in enumerate(chunk):
                    j0 = max(0, j - 2)
                    j1 = min(len(chunk) - 1, j + 2)
                    ddx, ddz = chunk[j1][0] - chunk[j0][0], chunk[j1][1] - chunk[j0][1]
                    LL = math.hypot(ddx, ddz) or 1.0
                    nx, nz = -ddz / LL, ddx / LL
                    ox, oz = x + nx * 3.45 * side, z + nz * 3.45 * side
                    if scene.is_asphalt(ox, oz):
                        ok = False
                        break
                    for dd in (0.3, 1.0, 1.90):
                        if scene.is_asphalt(x + nx * (3.45 + dd) * side, z + nz * (3.45 + dd) * side):
                            ok = False
                            break
                    if not ok:
                        break
                    offs.append((ox, oz))
                if not ok or len(offs) < 8:
                    continue
                snap = _snapshot(scene)
                try:
                    scene.add_sidewalk(offs, side=side, width=1.8, curb_h=0.12,
                                       paver="concrete_block_de", sett_gutter=0.0,
                                       curb_style="granite_de", guard_asphalt=True)
                    cp = scene.curb_profiles[-1]
                    if cp["max_curv"] > cp["max_curv_allowed"] + 1e-4:
                        _rollback(scene, snap)
                        continue
                    pxz = cp["pts_xz"]
                    ytop = cp["y_top"]
                    S = [0.0]
                    for k in range(1, len(pxz)):
                        S.append(S[-1] + math.hypot(float(pxz[k, 0] - pxz[k - 1, 0]), float(pxz[k, 1] - pxz[k - 1, 1])))
                    if S[-1] < 11.0:
                        _rollback(scene, snap)
                        continue
                    nb = int(math.ceil(S[-1] / 1.0))
                    bins = [[] for _ in range(nb)]
                    for k in range(len(pxz)):
                        b = min(nb - 1, int(S[k]))
                        bins[b].append(float(ytop[k]))
                    by = [float(sorted(bb)[len(bb) // 2]) for bb in bins if bb]
                    if len(by) < 3:
                        _rollback(scene, snap)
                        continue
                    bad = False
                    for k in range(len(by) - 1):
                        if abs(by[k + 1] - by[k]) > 0.032:
                            bad = True
                            break
                    if not bad:
                        for k in range(1, len(by) - 1):
                            if abs(by[k + 1] - 2.0 * by[k] + by[k - 1]) > 0.055:
                                bad = True
                                break
                    if not bad:
                        ax_, ay_, az_ = scene.anchor_x, scene.anchor_y, scene.anchor_z
                        for (lx, ly, lz) in scene.mesh.verts[snap[0]:]:
                            wx = lx + ax_
                            wz = -ly + az_
                            wy = lz + ay_
                            if scene.is_asphalt(wx, wz):
                                ry = scene.fsb.surface_y(wx, wz, mode="road")
                                dy = wy - ry
                                if -0.35 <= dy < 5.2 and dy > 0.30:
                                    bad = True
                                    break
                    if bad:
                        _rollback(scene, snap)
                        continue
                    runs_added.append((offs, side))
                    break
                except Exception:
                    _rollback(scene, snap)
                    continue
    return runs_added


def add_lean_hedge(scene, pts_xz, height=1.15, width=0.85, style="privet_trimmed", seed=42):
    """Leaner organic alphaMode='MASK' botanical hedge using only BotanicalLeafMaskDE cards + dark core
    (drops the extra purple leaf variant & trims card density ~2x to save ~1500 verts/block)."""
    pts = [tuple(map(float, p[:2])) for p in pts_xz]
    if len(pts) < 2:
        return
    rng = random.Random(int(seed))
    is_wild = (style == "wild_shrub_slope")
    step = 0.90 if not is_wild else 1.05
    samples = []
    for i in range(len(pts) - 1):
        x0, z0 = pts[i]
        x1, z1 = pts[i + 1]
        sl = math.hypot(x1 - x0, z1 - z0)
        n_st = max(1, int(math.ceil(sl / step)))
        for k in range(n_st + (1 if i == len(pts) - 2 else 0)):
            t = k / float(n_st)
            wx = x0 + (x1 - x0) * t
            wz = z0 + (z1 - z0) * t
            samples.append((wx, wz, scene.ground_y(wx, wz)))
    if len(samples) < 2:
        return
    core_w = width * 0.55
    core_pts = []
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(len(samples) - 1, idx + 1)
        dx, dz = samples[i1][0] - samples[i0][0], samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / tl, dx / tl
        h_cur = height * ((0.86 + 0.18 * math.sin(idx * 0.55 + seed)) if is_wild else 0.94)
        hl = 0.5 * core_w
        y_bot = gy - 0.16
        y_top = gy + h_cur * 0.78
        core_pts.append([
            (wx + nx * hl, y_bot, wz + nz * hl),
            (wx - nx * hl, y_bot, wz - nz * hl),
            (wx - nx * hl * 0.78, y_top, wz - nz * hl * 0.78),
            (wx + nx * hl * 0.78, y_top, wz + nz * hl * 0.78),
        ])
    for i in range(len(core_pts) - 1):
        a0, b0, c0, d0 = core_pts[i]
        a1, b1, c1, d1 = core_pts[i + 1]
        for (pa0, pb0, pa1, pb1) in ((a0, d0, a1, d1), (b0, c0, b1, c1), (d0, c0, d1, c1)):
            la0 = scene.to_local(*pa0)
            lb0 = scene.to_local(*pb0)
            la1 = scene.to_local(*pa1)
            lb1 = scene.to_local(*pb1)
            idxs = [scene.mesh.add_vert(*p) for p in (la0, la1, lb1, lb0)]
            scene.mesh.add_face(idxs, "BotanicalLeafMaskDE", uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)
    n_s = len(samples)
    for idx, (wx, wz, gy) in enumerate(samples):
        i0 = max(0, idx - 1)
        i1 = min(n_s - 1, idx + 1)
        dx, dz = samples[i1][0] - samples[i0][0], samples[i1][1] - samples[i0][1]
        tl = math.hypot(dx, dz) or 1.0
        ux, uz = dx / tl, dz / tl
        nx, nz = -uz, ux
        h_var = 1.0 if not is_wild else (0.82 + 0.36 * (0.5 + 0.5 * math.sin(idx * 0.62 + seed * 0.3)))
        h_cur = height * h_var
        w_cur = width * (1.08 if is_wild else 1.0)
        card_sz = 0.68 if not is_wild else 0.78

        def emit_card(px, py, pz, yaw_rad, tilt_rad, size):
            cy, sy = math.cos(yaw_rad), math.sin(yaw_rad)
            ct, st = math.cos(tilt_rad), math.sin(tilt_rad)
            u_vec = (cy * ct, sy * ct, st)
            v_vec = (-sy * 0.92, cy * 0.92, 0.92)
            c_loc = scene.to_local(px, py, pz)
            scene.add_foliage_card(c_loc, u_vec, v_vec, size * 0.55, size * 0.52, mat_name="BotanicalLeafMaskDE")

        for side in (-1.0, 1.0):
            for tier in (0.36, 0.86):
                lat = side * (0.5 * w_cur * (1.0 - 0.10 * max(0.0, tier - 0.7) / 0.3) + rng.uniform(-0.05, 0.06))
                y_cur = gy + h_cur * tier + rng.uniform(-0.04, 0.05)
                px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
                pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
                yaw_c = math.atan2(-nz * side, nx * side) + rng.uniform(-0.45, 0.45)
                emit_card(px, y_cur, pz, yaw_c, rng.uniform(-0.30, 0.30), card_sz * rng.uniform(0.90, 1.12))
        # top crown card(s)
        for kt in range(2 if w_cur >= 0.70 else 1):
            frac = (-0.24 if kt == 0 else 0.24) if w_cur >= 0.70 else 0.0
            lat = frac * w_cur
            px = wx + nx * lat + ux * rng.uniform(-0.10, 0.10)
            pz = wz + nz * lat + uz * rng.uniform(-0.10, 0.10)
            y_cur = gy + h_cur - 0.10 * (frac * 2.0) ** 2 + rng.uniform(-0.03, 0.05)
            emit_card(px, y_cur, pz, rng.uniform(0, math.tau), math.pi * 0.5 + rng.uniform(-0.45, 0.45), card_sz * rng.uniform(0.92, 1.15))
        if idx in (0, n_s - 1):
            sgn = -1.0 if idx == 0 else 1.0
            for iw in (-0.22, 0.22):
                ex = wx + ux * sgn * 0.08 + nx * iw * w_cur
                ez = wz + uz * sgn * 0.08 + nz * iw * w_cur
                emit_card(ex, gy + h_cur * 0.62, ez, math.atan2(-uz * sgn, ux * sgn), 0.0, card_sz * 0.95)


def add_lean_planter(scene, wx, wz, yaw=0.0, with_shrub=True):
    """Lean hex concrete planter (~84 verts vs 296 with texture atlas overhead)."""
    gy = scene.ground_y(wx, wz)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    def W(u, v, wy): return (wx + u * ca - v * sa, wy, wz + u * sa + v * ca)
    # hex bowl: 6 sides outer + top rim
    r_t, r_b = 0.54, 0.42
    h = 0.56
    top_ring = []
    bot_ring = []
    for k in range(6):
        ang = math.radians(30 + k * 60)
        ct, st = math.cos(ang), math.sin(ang)
        bot_ring.append(W(r_b * ct, r_b * st, gy - 0.25))
        top_ring.append(W(r_t * ct, r_t * st, gy + h))
    for k in range(6):
        kn = (k + 1) % 6
        emit_face_out(scene, [bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]], "concrete_conc", away=W(0, 0, gy + 0.2), uv_scale=0.8)
        # top hex rim lip + dark soil fan toward center
        c_top = W(0.0, 0.0, gy + h)
        emit_face_out(scene, [top_ring[k], top_ring[kn], c_top], "concrete_conc", force_up=True, uv_scale=0.8)
    # inner soil cushion (slightly recessed)
    c_soil = W(0.0, 0.0, gy + h - 0.04)
    soil_ring = []
    for k in range(6):
        ang = math.radians(30 + k * 60)
        soil_ring.append(W(0.44 * math.cos(ang), 0.44 * math.sin(ang), gy + h + 0.02))
    for k in range(6):
        kn = (k + 1) % 6
        emit_face_out(scene, [soil_ring[k], soil_ring[kn], c_soil], "plinth_dark_de", force_up=True, uv_scale=1.0)
    if with_shrub:
        for k in range(6):
            ang = math.radians(k * 60.0)
            ct, st = math.cos(ang), math.sin(ang)
            nx, nz = -st, ct
            c_loc = scene.to_local(wx, gy + h + 0.28, wz)
            u_vec = (ct * 0.85, -st * 0.85, 0.25)
            v_vec = (nx * 0.95, nz * 0.95, 0.42)
            scene.add_foliage_card(c_loc, u_vec, v_vec, 0.46, 0.42, mat_name="BotanicalLeafMaskDE")
    return True


def add_lean_postbox(scene, wx, wz, yaw=0.0):
    """Lean grounded yellow Deutsche Post box with shared transit atlas decal (~70 verts vs 810)."""
    gy = scene.ground_y(wx, wz)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    def W(u, v, wy): return (wx + u * ca - v * sa, wy, wz + u * sa + v * ca)
    emit_box_local(scene, W, -0.06, 0.06, -0.06, 0.06, gy - 0.25, gy + 0.55, "KS079SchoolMetal", top=True)
    emit_box_local(scene, W, -0.24, 0.24, -0.16, 0.16, gy + 0.50, gy + 1.28, "KS079PostYellow", top=True)
    emit_box_local(scene, W, -0.27, 0.27, -0.19, 0.19, gy + 1.28, gy + 1.35, "KS079SchoolMetal", top=True)
    # slot + transit atlas decal on +v face
    emit_face_out(scene, [W(-0.17, 0.168, gy + 0.94), W(0.17, 0.168, gy + 0.94),
                          W(0.17, 0.168, gy + 1.02), W(-0.17, 0.168, gy + 1.02)], "KS079SchoolMetal",
                  away=W(0, 0, gy + 0.98), uv_scale=1.0)
    tmat = getattr(scene, "_transit_mat", None)
    if tmat:
        p0, p1, p2, p3 = W(-0.20, 0.168, gy + 0.70), W(0.20, 0.168, gy + 0.70), W(0.20, 0.168, gy + 0.98), W(-0.20, 0.168, gy + 0.98)
        emit_uv_quad(scene, [p0, p1, p2, p3], tmat, (-sa, 0.0, ca), (0.0, 0.0, 0.5, 0.5))
        l0, l1, l2, l3 = W(-0.14, 0.168, gy + 0.52), W(0.14, 0.168, gy + 0.52), W(0.14, 0.168, gy + 0.66), W(-0.14, 0.168, gy + 0.66)
        emit_uv_quad(scene, [l0, l1, l2, l3], tmat, (-sa, 0.0, ca), (0.5, 0.0, 1.0, 0.25))
    return True


def add_lean_bollard(scene, wx, wz, yaw=0.0):
    """Lean grounded steel drop-post bollard with reflective band (~42 verts vs 456)."""
    gy = scene.ground_y(wx, wz)
    lx, ly, lz = scene.to_local(wx, gy - 0.25, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 1.05, 0.055, "KS079SchoolMetal", segs=7, cap_top=True, cap_bottom=False)
    scene.mesh.add_cylinder_world(lx, ly, lz + 0.82, lz + 0.92, 0.060, "KS079BollardBand", segs=7, cap_top=False, cap_bottom=False)
    return True


def add_lean_nvv_pylon(scene, wx, wz, yaw=0.0, height=3.15, add_collider=True):
    """Lean grounded NVV H-stop pylon with shared transit atlas (sign, timetable, bin) (~105 verts vs 894
    and zero extra furnde_* texture images!). Open face normal = (+sin yaw, +cos yaw) matching furniture_de."""
    gy = scene.ground_y(wx, wz)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # front face normal n = (+sin yaw, +cos yaw) = same as shelter open front; viewer's right = (+cos yaw, -sin yaw)
    rx, rz = ca, -sa
    def W(u, v, wy):
        return (wx + u * rx + v * sa, wy, wz + u * rz + v * ca)
    # buried post + base collar
    lx, ly, lz = scene.to_local(wx, gy - 0.30, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + height + 0.30, 0.042, "GalvSteelDE", segs=8, cap_top=True, cap_bottom=False)
    # H-sign frame plate + atlas UV (top-left quadrant: u 0..0.5, v 0.5..1.0)
    tmat = getattr(scene, "_transit_mat", None)
    cy_h = gy + height - 0.34
    hw = 0.30
    for side in (1, -1):
        d = side * 0.058
        nx, nz = sa * side, ca * side
        emit_face_out(scene, [W(-hw - 0.03, d, cy_h - hw - 0.03), W(hw + 0.03, d, cy_h - hw - 0.03),
                              W(hw + 0.03, d, cy_h + hw + 0.03), W(-hw - 0.03, d, cy_h + hw + 0.03)],
                      "KS079SchoolMetal", away=(wx - nx * 2, cy_h, wz - nz * 2), uv_scale=1.0)
        if tmat:
            uv_r = (0.0, 0.5, 0.5, 1.0) if side == 1 else (0.5, 0.5, 0.0, 1.0)
            emit_uv_quad(scene, [W(-hw, d + side * 0.006, cy_h - hw), W(hw, d + side * 0.006, cy_h - hw),
                                 W(hw, d + side * 0.006, cy_h + hw), W(-hw, d + side * 0.006, cy_h + hw)],
                         tmat, (nx, 0.0, nz), uv_r)
    # NVV route sub-plate (u 0.5..1.0, v 0.5..1.0) & timetable board (u 0.5..1.0, v 0..0.5)
    if tmat:
        z_sub = gy + height - 0.82
        emit_face_out(scene, [W(-0.26, 0.058, z_sub - 0.08), W(0.26, 0.058, z_sub - 0.08),
                              W(0.26, 0.058, z_sub + 0.08), W(-0.26, 0.058, z_sub + 0.08)],
                      "KS079SchoolMetal", away=(wx - sa * 2, z_sub, wz - ca * 2), uv_scale=1.0)
        emit_uv_quad(scene, [W(-0.24, 0.065, z_sub - 0.065), W(0.24, 0.065, z_sub - 0.065),
                             W(0.24, 0.065, z_sub + 0.065), W(-0.24, 0.065, z_sub + 0.065)],
                     tmat, (sa, 0.0, ca), (0.5, 0.25, 1.0, 0.5))
        z_t0, z_t1 = gy + 1.05, gy + 1.95
        emit_face_out(scene, [W(-0.28, 0.055, z_t0 - 0.03), W(0.28, 0.055, z_t0 - 0.03),
                              W(0.28, 0.055, z_t1 + 0.03), W(-0.28, 0.055, z_t1 + 0.03)],
                      "KS079SchoolMetal", away=(wx - sa * 2, 1.5 + gy, wz - ca * 2), uv_scale=1.0)
        emit_uv_quad(scene, [W(-0.24, 0.064, z_t0), W(0.24, 0.064, z_t0),
                             W(0.24, 0.064, z_t1), W(-0.24, 0.064, z_t1)],
                     tmat, (sa, 0.0, ca), (0.5, 0.5, 1.0, 1.0))
    # small pole-mounted waste bin (8-seg cylinder)
    lbx, lby, lbz = scene.to_local(*W(0.0, 0.17, gy + 0.58))
    scene.mesh.add_cylinder_world(lbx, lby, lbz, lbz + 0.42, 0.115, "FurnDE_AnthraciteSteel", segs=8, cap_top=True, cap_bottom=True)
    scene.mesh.add_cylinder_world(lbx, lby, lbz + 0.42, lbz + 0.48, 0.125, "KS079AwningBurgundy", segs=8, cap_top=True, cap_bottom=False)
    if hasattr(scene, "prop_anchors"):
        scene.prop_anchors.append({
            "kind": "nvv_stop_pylon",
            "pos_xz": (round(wx, 2), round(wz, 2)),
            "min_ground_y": round(gy, 3), "anchor_y": round(gy - 0.25, 3),
            "bottom_y": round(gy - 0.25, 3), "embed_m": 0.25, "local_base_z": 0.0,
        })
    if add_collider and hasattr(scene, "register_collision_box"):
        # Consistent yaw convention with bus shelter: local +X (width) is along (+cos yaw, -sin yaw)
        # -> atan2(dz, dx) = -yaw, normalized to (-180, 180] exactly like the shelter collider.
        by = -float(yaw)
        while by > 180.0:
            by -= 360.0
        while by <= -180.0:
            by += 360.0
        box_id = f"{getattr(scene, 'name', 'furn_de')}_nvv_stop_pylon_{len(getattr(scene, 'collision_boxes', [])) + 1:02d}"
        scene.register_collision_box(box_id, "nvv_stop_pylon", wx, wz, 0.62, 0.34, by, gy, height)
    return {"kind": "nvv_stop_pylon", "base_y": gy, "yaw": yaw}


def add_info_board(scene, wx, wz, nx, nz, width=2.15, height=0.46, sign_key="notice", post_h=1.15):
    """Grounded 2-post park/cemetery/waterfront information board with shared-atlas face on both sides (~140 verts)."""
    gy = scene.ground_y(wx, wz)
    nl = math.hypot(nx, nz) or 1.0
    nx, nz = nx / nl, nz / nl
    tx, tz = nz, -nx

    def W(u, v, wy):
        return (wx + u * tx + v * nx, wy, wz + u * tz + v * nz)

    # two grounded timber posts with buried skirts
    for uu in (-width * 0.5 + 0.10, width * 0.5 - 0.10):
        emit_box_local(scene, W, uu - 0.055, uu + 0.055, -0.055, 0.055, gy - 0.30, gy + post_h + height + 0.14,
                       "KS079PicketWood", top=True, away=W(0, 2.0, gy + 1.0))
    # sign board backing + atlas face on both sides
    yc = gy + post_h + height * 0.5
    emit_box_local(scene, W, -width * 0.5, width * 0.5, -0.055, 0.055, yc - height * 0.5 - 0.06, yc + height * 0.5 + 0.06,
                   "KS079PicketWood", top=True, away=W(0, 2.0, yc))
    mat = ensure_sign(scene, sign_key)
    if mat is not None:
        rows = getattr(scene, "_sign_atlas_rows", {}) or {}
        uv_map = getattr(scene, "_sign_atlas_uv", {}) or {}
        if sign_key in rows and sign_key in uv_map:
            u0, v_bot, u1, v_top = uv_map[sign_key]
            for side in (1.0, -1.0):
                vv = side * 0.064
                rr = 1.0 if side > 0 else -1.0
                p0 = W(-rr * width * 0.48, vv, yc - height * 0.48)
                p1 = W(rr * width * 0.48, vv, yc - height * 0.48)
                p2 = W(rr * width * 0.48, vv, yc + height * 0.48)
                p3 = W(-rr * width * 0.48, vv, yc + height * 0.48)
                emit_uv_quad(scene, [p0, p1, p2, p3], mat, (nx * side, 0.0, nz * side), (u0, v_bot, u1, v_top))
    return True


def add_clean_stvo_sign(scene, wx, wz, yaw=0.0, code_border=True):
    """Lean grounded StVO Z205 parking sign: 1 post cylinder + 1 framed plate (30 verts vs 109, zero floating rim)."""
    try:
        gy = scene.ground_y(wx, wz)
    except Exception:
        return None
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    # post: 8-seg cylinder from buried -0.25 to +2.30 m
    lx, ly, lz = scene.to_local(wx, gy - 0.25, wz)
    scene.mesh.add_cylinder_world(lx, ly, lz, lz + 2.55, 0.032, "GalvSteelDE", segs=8, cap_top=True, cap_bottom=False)
    # plate (0.62 x 0.62) centered at gy+1.85, facing +yaw, offset 0.045m in front of post
    fx, fz = ca, sa
    rx, rz = -sa, ca
    cy = gy + 1.85
    hw = 0.31
    for d_out, hw_p, mat, uv_s in ((0.048, hw, "THA7WindowAtlasDE" if False else "plinth_dark_de", 1.0), (0.054, hw * 0.86, "WhiteFrameDE", 1.0)):
        p0 = (wx + fx * 0.048 + fx * 0.006 * (0 if d_out < 0.05 else 1) - rx * hw_p, cy - hw_p, wz + fz * 0.048 - rz * hw_p)
        p1 = (wx + fx * 0.048 + fx * 0.006 * (0 if d_out < 0.05 else 1) + rx * hw_p, cy - hw_p, wz + fz * 0.048 + rz * hw_p)
        p2 = (p1[0], cy + hw_p, p1[2])
        p3 = (p0[0], cy + hw_p, p0[2])
        # face toward viewer when viewed from -fx,-fz? emit double-sided via away from post
        emit_face_out(scene, [p0, p1, p2, p3], mat, away=(wx - fx * 2.0, cy, wz - fz * 2.0), uv_scale=uv_s)
    return True


def add_park_bench_slim(scene, wx, wz, yaw):
    """Ground-supported 4-box wooden park bench (96 verts vs 1344 in furniture_de)."""
    gy = scene.ground_y(wx, wz)
    ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def W(u, v, wy):
        return (wx + u * ca - v * sa, wy, wz + u * sa + v * ca)

    def box(u0, u1, v0, v1, y0, y1, mat):
        emit_box_local(scene, W, u0, u1, v0, v1, y0, y1, mat, top=True)

    # buried legs (grounded), seat box overlapping legs, backrest box overlapping seat
    for u in (-0.72, 0.72):
        box(u - 0.05, u + 0.05, -0.21, 0.21, gy - 0.18, gy + 0.45, "FurnDE_AnthraciteSteel")
    box(-0.875, 0.875, -0.24, 0.24, gy + 0.43, gy + 0.49, "FurnDE_Timber")
    box(-0.875, 0.875, -0.27, -0.20, gy + 0.56, gy + 0.95, "FurnDE_Timber")
    # back posts connecting seat to backrest
    for u in (-0.72, 0.72):
        box(u - 0.04, u + 0.04, -0.26, -0.19, gy - 0.10, gy + 0.95, "FurnDE_AnthraciteSteel")
    try:
        scene.register_collision_box(f"bench_{int(wx)}_{int(wz)}", "furniture", wx, wz, 1.8, 0.6, yaw, gy, 0.95)
    except Exception:
        pass


def add_riverside_promenade(scene, rect, rng):
    """Fulda riparian green belt + floodplain footpath. NO opaque water quads - live Sierra Water only."""
    x0, x1, z0, z1 = rect
    placed = 0

    def try_tree(wx, wz, sp, sc_, max_gy=148.0, min_gy=134.65, spacing=7.2):
        nonlocal placed
        if not (x0 + 4.0 <= wx <= x1 - 4.0 and z0 + 4.0 <= wz <= z1 - 4.0):
            return False
        try:
            gy = scene.ground_y(wx, wz)
            if gy > max_gy or gy < min_gy:  # floodplain / dry bank only; never in water
                return False
            if scene.is_asphalt(wx, wz) or not clear_of_asphalt(scene, wx, wz, pad=1.35):
                return False
            if is_water_cover(wx, wz, 1.6):
                return False
            for (tx, tz) in scene._tree_positions_cache:
                if (wx - tx) ** 2 + (wz - tz) ** 2 < spacing ** 2:
                    return False
            for bb in getattr(scene, "_bld_boxes_cache", []):
                if bb[0] - 2.2 <= wx <= bb[1] + 2.2 and bb[2] - 2.2 <= wz <= bb[3] + 2.2:
                    return False
            for bb in getattr(scene, "_hero_boxes_cache", []):
                if bb[0] - 2.2 <= wx <= bb[1] + 2.2 and bb[2] - 2.2 <= wz <= bb[3] + 2.2:
                    return False
            scene.add_tree((wx, wz), species=sp, scale=sc_, yaw_deg=rng.uniform(0, 360))
            scene._tree_positions_cache.append((wx, wz))
            placed += 1
            return True
        except Exception:
            return False

    # lush floodplain / dry-bank belt (scan biased to low-lying terrain in this block)
    low_cells = []
    step = 14.0
    nx = max(1, int((x1 - x0 - 16) / step))
    nz = max(1, int((z1 - z0 - 16) / step))
    for ix in range(nx):
        wx = x0 + 8.0 + (ix + 0.5) * step
        for iz in range(nz):
            wz = z0 + 8.0 + (iz + 0.5) * step
            try:
                gy = scene.ground_y(wx, wz)
            except Exception:
                continue
            if 134.7 <= gy <= 147.0 and not scene.is_asphalt(wx, wz) and not is_water_cover(wx, wz, 1.6):
                low_cells.append((wx, wz, gy))
    rng.shuffle(low_cells)
    n_target = int(os.environ.get("KS079_FLOOD_TREES", "0") or 0)
    if n_target <= 0:
        n_target = {"s1": 56, "s2": 20, "s3": 30, "s4": 84, "n4": 20}.get(getattr(scene, "_block_tag", ""), 0)
    for (wx, wz, gy) in low_cells:
        if placed >= n_target:
            break
        sp = rng.choice(["linden", "linden", "oak", "birch", "linden", "oak"])
        sc_ = rng.uniform(1.05, 1.62) if gy < 141.5 else rng.uniform(0.95, 1.35)
        if rng.random() < 0.72:
            try_tree(wx + rng.uniform(-4.5, 4.5), wz + rng.uniform(-4.5, 4.5), sp, sc_)
    # second pass: riverside tree rows close to water/embankment regardless of low_cells dispersion
    tries = 0
    while placed < n_target and tries < 500:
        tries += 1
        wx = rng.uniform(x0 + 6.0, x1 - 6.0)
        wz = rng.uniform(z0 + 6.0, z1 - 6.0)
        try:
            gy = scene.ground_y(wx, wz)
        except Exception:
            continue
        if not (134.75 <= gy <= 143.0):
            continue
        sp = rng.choice(["linden", "oak", "birch", "linden", "oak"])
        try_tree(wx, wz, sp, rng.uniform(1.10, 1.60))

    # gravel floodplain footpath hugging terrain (light strip, +0.032 above max_ground, no asphalt)
    path_pts = None
    if (x1 - x0) > 500 and z1 == -8000:
        zpath = -8062.0
        path_pts = [(x0 + 40.0 + t * 12.0, zpath + math.sin(t * 0.9) * 4.0) for t in range(int((x1 - x0 - 70) / 12.0))]
    elif (x1 - x0) > 500 and z1 == -8600:
        path_pts = [(x0 + 30.0 + 30.0 * k + math.sin(k * 1.3) * 3.0, -8645.0 + math.cos(k * 1.1) * 3.0) for k in range(int((x1 - x0 - 60) / 30.0))]
    if path_pts:
        for i in range(len(path_pts) - 1):
            ax, az = path_pts[i]
            bx, bz = path_pts[i + 1]
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 0.5:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz * 1.1, ux * 1.1
            cs = [(ax - nx, az - nz), (bx - nx, bz - nz), (bx + nx, bz + nz), (ax + nx, az + nz)]
            if any(scene.is_asphalt(c[0], c[1]) or is_water_cover(c[0], c[1], 0.2) for c in cs):
                continue
            if is_water_cover(0.5 * (ax + bx), 0.5 * (az + bz), 0.2):
                continue
            if not all(x0 + 1.5 <= c[0] <= x1 - 1.5 and z0 + 1.5 <= c[1] <= z1 - 1.5 for c in cs):
                continue
            wcs = []
            for (vx, vz) in cs:
                try:
                    gy = float(scene.fsb.surface_y(vx, vz, mode="max_ground"))
                except Exception:
                    gy = float(scene.ground_y(vx, vz))
                wcs.append((vx, gy + 0.032, vz))
            emit_face_out(scene, wcs, "concrete_block_de", force_up=True, uv_scale=0.5)
    return placed


# ---------------------------------------------------------------- Fulda embankment / promenade
FULDA_BANK = [
    # Cycle 5: snapped to true live FSB COVER_WATER west shoreline (-2.2 m landward, 0 water cells on wall)
    (10149.8, -8596), (10131.8, -8590), (10113.8, -8584), (10095.8, -8578),
    (10077.8, -8572), (10059.8, -8566), (10041.8, -8560), (10023.8, -8554),
    (10005.8, -8548), (9987.8, -8542), (9953.8, -8530), (9935.8, -8524),
    (9917.8, -8518), (9899.8, -8512), (9881.8, -8506), (9863.8, -8500),
    (9841.8, -8488), (9823.8, -8476), (9805.8, -8464), (9785.8, -8452),
    (9767.8, -8440), (9749.8, -8428), (9731.8, -8416), (9713.8, -8404),
    (9695.8, -8392), (9677.8, -8380), (9651.8, -8368), (9631.8, -8356),
    (9617.8, -8344), (9603.8, -8326), (9593.8, -8308), (9583.8, -8290),
    (9573.8, -8272), (9563.8, -8254), (9559.8, -8236), (9557.8, -8218),
    (9555.8, -8200), (9553.8, -8182), (9559.8, -8164), (9567.8, -8146),
    (9575.8, -8128), (9579.8, -8110), (9587.8, -8092), (9597.8, -8074),
    (9605.8, -8056), (9613.8, -8038), (9621.8, -8020),
]


def add_fulda_embankment(scene, rect, rng):
    """Natural dressed-stone Fulda riverbank retaining wall + cap (3D wall face/top, buried footing)
    + iron promenade railing posts/top rail + riverside benches. ZERO opaque water quads;
    stays on the landward shelf (never covers live Sierra Water)."""
    x0, x1, z0, z1 = rect
    # resample bank water-edge polyline ~11 m
    pts = [FULDA_BANK[0]]
    for i in range(len(FULDA_BANK) - 1):
        ax, az = FULDA_BANK[i]
        bx, bz = FULDA_BANK[i + 1]
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(round(L / 11.0)))
        for k in range(1, n + 1):
            t = k / float(n)
            pts.append((ax + (bx - ax) * t, az + (bz - az) * t))

    def gmax_at(wx, wz):
        try:
            return float(scene.fsb.surface_y(wx, wz, mode="max_ground"))
        except Exception:
            return float(scene.ground_y(wx, wz))

    line = []
    for i, (x, z) in enumerate(pts):
        i0 = max(0, i - 1)
        i1 = min(len(pts) - 1, i + 1)
        tx, tz = pts[i1][0] - pts[i0][0], pts[i1][1] - pts[i0][1]
        L = math.hypot(tx, tz) or 1.0
        tx, tz = tx / L, tz / L
        nx, nz = -tz, tx
        g1 = gmax_at(x + nx * 3.0, z + nz * 3.0)
        g2 = gmax_at(x - nx * 3.0, z - nz * 3.0)
        sgn = 1.0 if g1 > g2 else -1.0
        ox, oz = x + nx * sgn * 1.55, z + nz * sgn * 1.55
        gx = gmax_at(ox, oz)
        gx2 = gmax_at(x + nx * sgn * 4.5, z + nz * sgn * 4.5)
        line.append((ox, oz, gx, gx2, tx, tz, sgn))

    def clear_strip(wx, wz, pad=0.55):
        for dx, dz in ((0, 0), (pad, 0), (-pad, 0), (0, pad), (0, -pad)):
            if scene.is_asphalt(wx + dx, wz + dz) or is_water_cover(wx + dx, wz + dz, 0.0):
                return False
        return True

    wall_mat = "stone_wall_de"
    cap_mat = "KS079StoneTrim"
    rail_mat = "KS079IronRail"
    seg_len = 0.0
    n_posts = 0
    n_bench = 0
    prev_wall_top = None
    prev_valid = False
    for i in range(len(line) - 1):
        ax, az, ga, ga2, tax, taz, sgn = line[i]
        bx, bz, gb, gb2, tbx, tbz, sgnb = line[i + 1]
        if not (x0 + 2.5 <= ax <= x1 - 2.5 and z0 + 2.5 <= az <= z1 - 2.5 and
                x0 + 2.5 <= bx <= x1 - 2.5 and z0 + 2.5 <= bz <= z1 - 2.5):
            prev_valid = False
            continue
        # only dry shelf segments (no water/flooded cells, no bad normal jumps, no asphalt)
        if not (133.9 <= ga <= 138.6 and 133.9 <= gb <= 138.6 and 133.9 <= ga2 <= 140.0 and 133.9 <= gb2 <= 140.0):
            prev_valid = False
            continue
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        if not (clear_strip(ax, az, 0.75) and clear_strip(bx, bz, 0.75) and clear_strip(mx, mz, 0.75)):
            prev_valid = False
            continue
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        if L < 2.0:
            prev_valid = False
            continue
        ux, uz = dx / L, dz / L
        # landward unit normal from per-station sign, aligned for consistent wall face outward (toward water)
        # waterward normal = -landward; derive landward n via sgn & tangent
        lnx, lnz = -uz * sgn, ux * sgn
        # recompute nearest tangent average for smoother wall
        wnx, wnz = -lnx, -lnz
        wall_h = 0.85
        th = 0.42
        top_a = ga + wall_h
        top_b = gb + wall_h
        bot_a = ga - 1.15
        bot_b = gb - 1.15
        # 4 corners (water side & land side) of wall
        a_w = (ax - lnx * th * 0.5, az - lnz * th * 0.5)
        b_w = (bx - lnx * th * 0.5, bz - lnz * th * 0.5)
        a_l = (ax + lnx * th * 0.5, az + lnz * th * 0.5)
        b_l = (bx + lnx * th * 0.5, bz + lnz * th * 0.5)
        away_w = (mx + lnx * 3.0, ga + 0.5, mz + lnz * 3.0)
        # river-side dressed-stone wall face
        emit_face_out(scene, [(a_w[0], bot_a, a_w[1]), (b_w[0], bot_b, b_w[1]),
                              (b_w[0], top_b, b_w[1]), (a_w[0], top_a, a_w[1])],
                      wall_mat, away=away_w, uv_scale=0.55)
        # land-side face (promenade retaining edge)
        emit_face_out(scene, [(b_l[0], bot_b, b_l[1]), (a_l[0], bot_a, a_l[1]),
                              (a_l[0], top_a, a_l[1]), (b_l[0], top_b, b_l[1])],
                      wall_mat, away=(mx - lnx * 3.0, ga + 0.5, mz - lnz * 3.0), uv_scale=0.55)
        # stone cap
        emit_face_out(scene, [(a_l[0], top_a + 0.07, a_l[1]), (b_l[0], top_b + 0.07, b_l[1]),
                              (b_w[0], top_b + 0.07, b_w[1]), (a_w[0], top_a + 0.07, a_w[1])],
                      cap_mat, force_up=True, uv_scale=0.8)
        # end caps for first/last segment of a run
        if not prev_valid:
            emit_face_out(scene, [(a_l[0], bot_a, a_l[1]), (a_w[0], bot_a, a_w[1]),
                                  (a_w[0], top_a, a_w[1]), (a_l[0], top_a, a_l[1])],
                          wall_mat, away=(ax - ux * 2.0, ga, az - uz * 2.0), uv_scale=0.6)
        # ---- promenade railing: 2 posts per 11 m segment + top/mid rails (posts buried into ground)
        # posts on land side of wall cap, grounded to gmax_at
        # promenade railing: share one post per ~10 m segment at the segment start + top/mid rails
        # (buried into ground; cuts redundant verts vs 2 posts/segment)
        post_pts = [(ax + lnx * 0.05, az + lnz * 0.05, ga + wall_h)]
        rail_h = 0.96
        for (px_, pz_, ybase) in post_pts:
            emit_box_local(scene, lambda u, v, wy, _x=px_, _z=pz_: (_x + u, wy, _z + v),
                           -0.045, 0.045, -0.045, 0.045, ybase - 0.55, ybase + rail_h, rail_mat, top=True)
            n_posts += 1
        # rails (thin quads with thickness look via box along run; buried into posts at ends)
        rx0, rz0 = a_l[0], a_l[1]
        rx1, rz1 = b_l[0], b_l[1]
        def rail_quad(y_off, hh, thick=0.045):
            # oriented thin box segment from (rx0,rz0) to (rx1,rz1)
            px, pz = -uz * thick * 0.5, ux * thick * 0.5
            ya = ga + wall_h + y_off
            yb = gb + wall_h + y_off
            q0 = (rx0 - px, ya, rz0 - pz)
            q1 = (rx1 - px, yb, rz1 - pz)
            q2 = (rx1 - px, yb + hh, rz1 - pz)
            q3 = (rx0 - px, ya + hh, rz0 - pz)
            q4 = (rx0 + px, ya, rz0 + pz)
            q5 = (rx1 + px, yb, rz1 + pz)
            q6 = (rx1 + px, yb + hh, rz1 + pz)
            q7 = (rx0 + px, ya + hh, rz0 + pz)
            emit_face_out(scene, [q0, q1, q2, q3], rail_mat, away=(mx - lnx * 2.0, ya, mz - lnz * 2.0), uv_scale=1.0)
            emit_face_out(scene, [q5, q4, q7, q6], rail_mat, away=(mx + lnx * 2.0, ya, mz + lnz * 2.0), uv_scale=1.0)
            emit_face_out(scene, [q3, q2, q6, q7], rail_mat, force_up=True, uv_scale=1.0)
        rail_quad(rail_h - 0.06, 0.06, 0.055)
        rail_quad(rail_h * 0.52, 0.045, 0.040)
        # Cycle 5: vertical picket balusters every ~2.2 m along the riverside iron railing
        n_bal = max(1, int(round(L / 2.2)))
        for bi in range(n_bal):
            tb = (bi + 0.5) / n_bal
            bx_b = rx0 + (rx1 - rx0) * tb
            bz_b = rz0 + (rz1 - rz0) * tb
            by_b = ga + wall_h + (gb - ga) * tb
            emit_face_out(scene, [(bx_b - ux * 0.028, by_b + 0.04, bz_b - uz * 0.028),
                                  (bx_b + ux * 0.028, by_b + 0.04, bz_b + uz * 0.028),
                                  (bx_b + ux * 0.028, by_b + rail_h - 0.05, bz_b + uz * 0.028),
                                  (bx_b - ux * 0.028, by_b + rail_h - 0.05, bz_b - uz * 0.028)],
                          rail_mat, away=(mx - lnx * 2.0, by_b + 0.5, mz - lnz * 2.0), uv_scale=1.0)
        seg_len += L
        # riverside bench every ~4 segments on landward shelf (clear of asphalt, looking over river)
        if i % 7 == 3:
            bx_, bz_ = mx + lnx * 1.1, mz + lnz * 1.1
            if clear_strip(bx_, bz_, 1.4) and x0 + 3.0 <= bx_ <= x1 - 3.0 and z0 + 3.0 <= bz_ <= z1 - 3.0:
                try:
                    gb_ = scene.ground_y(bx_, bz_)
                    yaw_deg = math.degrees(math.atan2(-lnz, lnx))
                    cxb, sxb = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))

                    def Wb(uu, vv, wy, _x=bx_, _z=bz_, _c=cxb, _s=sxb):
                        return (_x + uu * _c - vv * _s, wy, _z + uu * _s + vv * _c)

                    for uu in (-0.68, 0.68):
                        emit_box_local(scene, Wb, uu - 0.05, uu + 0.05, -0.20, 0.20, gb_ - 0.22, gb_ + 0.44,
                                       "FurnDE_AnthraciteSteel", top=True)
                    emit_box_local(scene, Wb, -0.84, 0.84, -0.23, 0.23, gb_ + 0.42, gb_ + 0.48, "FurnDE_Timber", top=True)
                    emit_box_local(scene, Wb, -0.84, 0.84, 0.19, 0.26, gb_ + 0.55, gb_ + 0.93, "FurnDE_Timber", top=True)
                    for uu in (-0.68, 0.68):
                        emit_box_local(scene, Wb, uu - 0.04, uu + 0.04, 0.18, 0.25, gb_ - 0.10, gb_ + 0.94,
                                       "FurnDE_AnthraciteSteel", top=True)
                    n_bench += 1
                except Exception:
                    pass
        prev_wall_top = (top_b, mx, mz)
        prev_valid = True

    # ---- SW floodplain pond edge (s1): low dressed-stone basin rim (dry shelf only, 0 water quads)
    if getattr(scene, "_block_tag", "") == "s1":
        # Cycle 5: rim snapped to verified dry north/east bank 2.4 m landward of live water cover
        rim_pts = [
            (8572.0, -8060.4), (8584.0, -8068.4), (8596.0, -8072.4), (8608.0, -8078.4),
            (8620.0, -8084.4), (8632.0, -8086.4), (8644.0, -8090.4), (8656.0, -8092.4),
            (8668.0, -8094.4), (8680.0, -8094.4), (8704.0, -8094.4), (8716.0, -8094.4),
            (8728.0, -8092.4), (8740.0, -8088.4), (8752.0, -8084.4), (8764.0, -8080.4),
            (8776.0, -8076.4), (8788.0, -8072.4), (8800.0, -8070.4), (8812.0, -8066.4),
            (8824.0, -8062.4), (8836.0, -8058.4), (8848.0, -8054.4), (8860.0, -8046.4),
            (8872.0, -8038.4), (8884.0, -8030.4), (8896.0, -8022.4), (8908.0, -8012.4),
            (8920.0, -8004.4),
        ]
        for i in range(len(rim_pts) - 1):
            ax, az = rim_pts[i]
            bx, bz = rim_pts[i + 1]
            if not (x0 + 2 <= ax <= x1 - 2 and z0 + 1 <= az <= z1 - 1 and x0 + 2 <= bx <= x1 - 2 and z0 + 1 <= bz <= z1 - 1):
                continue
            ga, gb = gmax_at(ax, az), gmax_at(bx, bz)
            if not (133.9 <= ga <= 138.5 and 133.9 <= gb <= 138.5):
                continue
            if any(scene.is_asphalt(p[0], p[1]) or is_water_cover(p[0], p[1], 0.0)
                   for p in ((ax, az), (bx, bz), (0.5 * (ax + bx), 0.5 * (az + bz)))):
                continue
            dx, dz = bx - ax, bz - az
            L = math.hypot(dx, dz)
            if L < 2.0:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            # orient normal toward basin center (8710,-8040)
            if (8710.0 - ax) * nx + (-8040.0 - az) * nz < 0:
                nx, nz = -nx, -nz
            th = 0.40
            hh = 0.78
            a_in = (ax + nx * th * 0.5, az + nz * th * 0.5)
            b_in = (bx + nx * th * 0.5, bz + nz * th * 0.5)
            a_out = (ax - nx * th * 0.5, az - nz * th * 0.5)
            b_out = (bx - nx * th * 0.5, bz - nz * th * 0.5)
            cxm_, czm_ = 0.5 * (ax + bx), 0.5 * (az + bz)
            emit_face_out(scene, [(a_in[0], ga - 0.9, a_in[1]), (b_in[0], gb - 0.9, b_in[1]),
                                  (b_in[0], gb + hh, b_in[1]), (a_in[0], ga + hh, a_in[1])],
                          wall_mat, away=(cxm_, ga, czm_), uv_scale=0.55)
            emit_face_out(scene, [(b_out[0], gb - 0.9, b_out[1]), (a_out[0], ga - 0.9, a_out[1]),
                                  (a_out[0], ga + hh, a_out[1]), (b_out[0], gb + hh, b_out[1])],
                          wall_mat, away=(cxm_ - nx * 5, ga, czm_ - nz * 5), uv_scale=0.55)
            emit_face_out(scene, [(a_out[0], ga + hh + 0.06, a_out[1]), (b_out[0], gb + hh + 0.06, b_out[1]),
                                  (b_in[0], gb + hh + 0.06, b_in[1]), (a_in[0], ga + hh + 0.06, a_in[1])],
                          cap_mat, force_up=True, uv_scale=0.8)
            seg_len += L
    return {"seg_len": round(seg_len, 1), "posts": n_posts, "benches": n_bench}


def _species_for_tree(tree_id, wx, wz):
    """Recover tree species from the deterministic MapScene.add_tree id suffix (`..._oak`, `..._linden`, etc.)."""
    tid = str(tree_id).lower()
    for sp in ("conifer", "linden", "birch", "oak", "pine", "broadleaf"):
        if tid.endswith("_" + sp):
            return sp
    return "linden"


def _add_block_landmarks(scene, block_key, rect, gt, rng):
    x0, x1, z0, z1 = rect
    reg_solids(scene)
    streets = gt["osm"].get("streets") or []
    scene._streets_cache = streets
    scene._tree_positions_cache = [(float(t.get("x", 0.0)), float(t.get("z", 0.0)))
                                   for t in getattr(scene, "tree_instances", [])]
    scene._lamp_cache = []
    if not hasattr(scene, "_hero_boxes_cache"):
        scene._hero_boxes_cache = []

    # ---- per-block street priority (main corridors + N1-N3 residential lanes + bends)
    STREET_PLAN = {
        "ks079_s1_sw_fulda": ["Fuldatalstraße", "Wolfsangerstraße", "Roßpfad", "Am Fasanenhof",
                              "Gartenstraße", "Fischmannstraße", "Hinter dem Fasanenhof", "Wolfsgraben"],
        "ks079_s2_ortskern_w": ["Fuldatalstraße", "Spiekershäuser Straße", "Fischmannstraße", "Wolfsangerstraße",
                                "Im Bornhof", "Opferberg", "Meierstraße", "Zeppelinstraße"],
        "ks079_s3_ortskern_mitte": ["Zeppelinstraße", "Fuldatalstraße", "Spiekershäuser Straße", "Bergweg",
                                    "Fuldablick", "Wolfsangerstraße", "Sängerweg"],
        "ks079_s4_ortskern_ost": ["Fuldatalstraße", "Wolfsangerstraße", "Bergweg", "Fuldablick",
                                  "In den Weiden", "Mühlenweg", "Metzelsteinstraße", "Im Mühlenfeld"],
        "ks079_n1_osterberg_w": ["Wolfsangerstraße", "Am Würzberg", "Im Eichenhof", "Fuhrmannsbreite",
                                 "Ebereschenweg", "Weißdornweg", "Im Bossental", "Goldregenweg"],
        "ks079_n2_osterberg_m": ["Wolfsangerstraße", "Rainbrunnenweg", "Fischmannstraße", "Nelkenweg",
                                 "Auf der Freiheit", "Hörnebachweg", "Spiekershäuser Straße", "Wolfsgraben", "Veilchenweg"],
        "ks079_n3_schule_friedhof": ["Zeppelinstraße", "Im Bodden", "Mayenfeldstraße", "Triftweg",
                                     "Spiekershäuser Straße", "Vogelherdweg", "Wolfsgraben", "Dessenborn"],
        "ks079_n4_osterberg_ost_garten": ["Spiekershäuser Straße", "Metzelsteinstraße", "Atzelbergweg",
                                          "Osterbachweg", "Wolfsäckerweg", "Fuldatalstraße", "Vogelherdweg", "Mayenfeldstraße"],
    }
    street_order = STREET_PLAN.get(block_key, ["Wolfsangerstraße", "Fuldatalstraße"])
    run_cap = {
        "ks079_s1_sw_fulda": 13, "ks079_s2_ortskern_w": 11, "ks079_s3_ortskern_mitte": 13,
        "ks079_s4_ortskern_ost": 13, "ks079_n1_osterberg_w": 7, "ks079_n2_osterberg_m": 7,
        "ks079_n3_schule_friedhof": 5, "ks079_n4_osterberg_ost_garten": 8,
    }.get(block_key, 9)

    def try_tree(wx, wz, sp, sc_, spacing=7.3, max_gy=None, min_gy=134.65, pad=1.35):
        if not (x0 + 3.8 <= wx <= x1 - 3.8 and z0 + 3.8 <= wz <= z1 - 3.8):
            return False
        try:
            gy = scene.ground_y(wx, wz)
            if gy < min_gy:
                return False
            if max_gy is not None and gy > max_gy:
                return False
            if scene.is_asphalt(wx, wz) or not clear_of_asphalt(scene, wx, wz, pad=pad):
                return False
            for (tx, tz) in scene._tree_positions_cache:
                if (wx - tx) ** 2 + (wz - tz) ** 2 < spacing ** 2:
                    return False
            for bb in scene._bld_boxes_cache:
                if bb[0] - 2.0 <= wx <= bb[1] + 2.0 and bb[2] - 2.0 <= wz <= bb[3] + 2.0:
                    return False
            for bb in scene._hero_boxes_cache:
                if bb[0] - 2.2 <= wx <= bb[1] + 2.2 and bb[2] - 2.2 <= wz <= bb[3] + 2.2:
                    return False
            scene.add_tree((wx, wz), species=sp, scale=sc_, yaw_deg=rng.uniform(0, 360))
            scene._tree_positions_cache.append((wx, wz))
            return True
        except Exception:
            return False

    # 1) Sidewalk + curb runs along ordered street priorities (chunk_n=16 ~13m runs; safe on slopes/bends)
    runs = add_clean_sidewalks(scene, rect, street_order, max_runs=run_cap, chunk_n=16)

    # 2) Street lamps along accepted sidewalks / safe junction fallback
    for (offs, side) in runs[:9]:
        try:
            scene.add_lamp_row(offs, spacing=34.0, style="de_galv_led", min_dedup_m=22.0, height=7.8)
        except Exception:
            pass
    if len(scene.lamp_positions) < 3:
        for k in range(60):
            if len(scene.lamp_positions) >= 3:
                break
            wx = rng.uniform(x0 + 20, x1 - 20)
            wz = rng.uniform(z0 + 20, z1 - 20)
            if scene.is_asphalt(wx, wz) or not clear_of_asphalt(scene, wx, wz, pad=1.4):
                continue
            try:
                scene.add_lamp_row([(wx, wz)], spacing=30.0, style="de_galv_led", min_dedup_m=24.0, height=7.8)
            except Exception:
                pass

    # 3) Street trees along accepted sidewalks (linden / oak / birch)
    for (offs, side) in runs[:11]:
        if len(offs) >= 2:
            p0, p1 = offs[0], offs[-1]
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            L = math.hypot(dx, dz)
            if L < 10.0:
                continue
            ux, uz = dx / L, dz / L
            nx, nz = -uz, ux
            for t in (0.35, 0.72):
                bx, bz = p0[0] + dx * t, p0[1] + dz * t
                for sgn in (1, -1):
                    if try_tree(bx + nx * 2.95 * sgn, bz + nz * 2.95 * sgn,
                                rng.choice(["linden", "linden", "oak", "birch"]), rng.uniform(0.92, 1.18)):
                        break

    # 4) Lush residential / hillside garden / Friedhof / floodplain trees (native tree_*_lod1.glb, 0 GLB tris!)
    n_block_targets = {
        "ks079_s1_sw_fulda": 78, "ks079_s2_ortskern_w": 34, "ks079_s3_ortskern_mitte": 48,
        "ks079_s4_ortskern_ost": 108, "ks079_n1_osterberg_w": 96, "ks079_n2_osterberg_m": 92,
        "ks079_n3_schule_friedhof": 66, "ks079_n4_osterberg_ost_garten": 86,
    }
    target_extra = n_block_targets.get(block_key, 18)
    added_extra = 0
    tries = 0
    # 4a) low/floodplain belt handled by add_riverside_promenade for s1/s3/s4/n4
    if block_key in ("ks079_s1_sw_fulda", "ks079_s3_ortskern_mitte", "ks079_s4_ortskern_ost", "ks079_n4_osterberg_ost_garten"):
        scene._block_tag = block_key.split("_")[1]
        added_extra += add_riverside_promenade(scene, rect, rng)
    # 4b) hillside / garden / cemetery scatter (high ground + some low gaps); wooded Osterberg slopes favor oak/linden/birch/conifer
    is_wooded = block_key in ("ks079_n1_osterberg_w", "ks079_n2_osterberg_m", "ks079_n3_schule_friedhof", "ks079_n4_osterberg_ost_garten")
    sp_pool = (["oak", "linden", "birch", "conifer", "oak", "linden", "conifer", "birch"] if is_wooded
               else ["linden", "oak", "birch", "linden", "oak", "conifer"])
    while added_extra < target_extra and tries < 4200:
        tries += 1
        wx = rng.uniform(x0 + 8, x1 - 8)
        wz = rng.uniform(z0 + 8, z1 - 8)
        # keep clear sightlines for Cycle 4 diagnostic hero cameras
        if block_key == "ks079_s4_ortskern_ost" and math.hypot(wx - 9820.4, wz + 8469.2) < 22.0:
            continue
        if block_key == "ks079_s4_ortskern_ost" and math.hypot(wx - 9711.4, wz + 8421.6) < 12.0:
            continue
        if block_key == "ks079_n3_schule_friedhof" and math.hypot(wx - 9320.3, wz + 9015.0) < 22.0:
            continue
        if try_tree(wx, wz, rng.choice(sp_pool), rng.uniform(0.88, 1.30), spacing=7.3):
            added_extra += 1

    # 4c) explicit cemetery avenue + school courtyard perimeter trees (n3/n2) & Kirchplatz lindens (s2)
    if block_key in ("ks079_n3_schule_friedhof", "ks079_n2_osterberg_m"):
        for (wx, wz, sp, sc_) in (
            (9172.0, -8792.0, "linden", 1.15), (9198.0, -8808.0, "linden", 1.12),
            (9222.0, -8772.0, "oak", 1.10), (9178.0, -8738.0, "linden", 1.08),
            (9212.0, -8748.0, "birch", 1.05), (9244.0, -8762.0, "linden", 1.08),
            (9256.0, -8802.0, "oak", 1.05), (9158.0, -8712.0, "linden", 1.05),
        ):
            try_tree(wx, wz, sp, sc_, spacing=6.8)
    if block_key == "ks079_n3_schule_friedhof":
        # trees around the outer school perimeter (explicit verified asphalt-free positions)
        for (wx, wz, sp, sc_) in (
            (9262.0, -8998.0, "linden", 1.02), (9268.0, -9018.0, "oak", 0.98),
            (9382.0, -9034.0, "linden", 1.05), (9394.0, -9012.0, "birch", 1.00),
            (9404.0, -8994.0, "linden", 0.98), (9374.0, -9058.0, "oak", 1.02),
            (9310.0, -9112.0, "linden", 0.96), (9340.0, -9106.0, "linden", 0.98),
        ):
            try_tree(wx, wz, sp, sc_, spacing=6.8)
    if block_key == "ks079_s2_ortskern_w":
        for (wx, wz, sp, sc_) in (
            (9192.0, -8352.0, "linden", 1.15), (9246.0, -8368.0, "linden", 1.10),
            (9250.0, -8384.0, "oak", 1.05), (9172.0, -8322.0, "linden", 1.05),
        ):
            try_tree(wx, wz, sp, sc_, spacing=6.8)

    # 5) Crosswalks from OSM crossings
    cw = 0
    for c in (gt["osm"].get("crossings") or []):
        wx, wz = float(c.get("wx", 0.0)), float(c.get("wz", 0.0))
        if not (x0 + 8.0 <= wx <= x1 - 8.0 and z0 + 8.0 <= wz <= z1 - 8.0):
            continue
        if cw >= 3:
            break
        if scene.is_asphalt(wx, wz):
            best = None
            for st in streets:
                g = st.get("geometry_world") or []
                for i in range(len(g) - 1):
                    ax, az = g[i][0], g[i][1]
                    bx, bz = g[i + 1][0], g[i + 1][1]
                    ddx, ddz = bx - ax, bz - az
                    LL = math.hypot(ddx, ddz)
                    if LL < 3.0:
                        continue
                    t = max(0.0, min(1.0, ((wx - ax) * ddx + (wz - az) * ddz) / (LL * LL)))
                    dist = math.hypot(wx - (ax + ddx * t), wz - (az + ddz * t))
                    if dist < 12.0 and (best is None or dist < best[0]):
                        best = (dist, ddx / LL, ddz / LL, LL)
            if best is not None:
                _, tx, tz, LL = best
                nx, nz = -tz, tx
                half = 3.6
                p0 = (wx - nx * half, wz - nz * half)
                p1 = (wx + nx * half, wz + nz * half)
                if scene.is_asphalt(*p0) and scene.is_asphalt(*p1):
                    add_prop_safe(add_rm_crosswalk, scene, p0, p1, width=3.0, stripes=5)
                    cw += 1

    # 6) Explicit glass NVV bus shelters at verified OSM platform poses (shelter=yes)
    #    yaw convention: shelter open front direction = (+sin yaw, +cos yaw); shelter collider yaw = -yaw
    #    (local +X along (+cos yaw, -sin yaw)), identical to lean NVV pylon collider convention.
    SHELTER_PLAN = {
        "ks079_s1_sw_fulda": [
            (8475.0, -8504.19, 25.0), (8940.5, -8439.5, -27.1),
            (8465.47, -8489.02, -150.0), (8944.1, -8448.16, 150.0),
        ],
        "ks079_s2_ortskern_w": [
            (9163.16, -8308.96, -28.1),
        ],
        "ks079_s4_ortskern_ost": [
            (9714.38, -8416.15, 208.9),
        ],
    }
    placed_stops = []
    shelter_boxes = []
    for si, (sx, sz, syaw) in enumerate(SHELTER_PLAN.get(block_key, [])):
        if not (x0 + 4.0 <= sx <= x1 - 4.0 and z0 + 4.0 <= sz <= z1 - 4.0):
            continue
        # don't stack shelters on top of each other (e.g. two opposite platforms 9 m apart)
        if any(math.hypot(sx - pxx, sz - pzz) < 14.0 for (pxx, pzz) in placed_stops):
            continue
        # must be completely clear of live asphalt over full pad + 0.35m margin
        free = True
        cyaw, syaw_r = math.cos(math.radians(syaw)), math.sin(math.radians(syaw))
        for lx in (-3.0, -1.5, 0.0, 1.5, 3.0):
            for ly in (-1.15, 0.0, 1.15):
                px = sx + lx * cyaw - ly * syaw_r
                pz = sz - (lx * syaw_r + ly * cyaw)
                if scene.is_asphalt(px, pz):
                    free = False
                    break
            if not free:
                break
        if not free:
            print(f"  [{block_key}] shelter {si} skipped (asphalt)")
            continue
        try:
            res_sh = scene.add_bus_shelter((sx, sz), syaw, bays=2, style="de_glass_dark")
            # unique collider id & clean telemetry anchor
            if scene.collision_boxes and scene.collision_boxes[-1].get("id") == f"{scene.name}_bus_shelter":
                scene.collision_boxes.pop()
            if scene.prop_anchors and scene.prop_anchors[-1].get("kind") == "bus_shelter":
                scene.prop_anchors.pop()
            a_y = math.radians(syaw)
            txw, tzw = math.cos(a_y), -math.sin(a_y)
            box_yaw = math.degrees(math.atan2(tzw, txw))
            # normalize to (-180, 180] so both pylon & shelter colliders share identical convention
            if box_yaw > 180.0:
                box_yaw -= 360.0
            if box_yaw <= -180.0:
                box_yaw += 360.0
            gmin_sh = float(res_sh.get("min_ground_y", scene.ground_y(sx, sz) - 0.25))
            anc = float(res_sh.get("anchor_y", gmin_sh - 0.24))
            scene.register_collision_box(f"{scene.name}_bus_shelter_{si + 1}", "bus_shelter", sx, sz, 5.30, 1.65,
                                         box_yaw, gmin_sh, 2.65)
            scene.prop_anchors.append({"kind": "bus_shelter", "pos_xz": (round(sx, 2), round(sz, 2)),
                                       "min_ground_y": round(gmin_sh, 3), "anchor_y": round(anc, 3),
                                       "bottom_y": round(anc, 3), "embed_m": 0.24})
            placed_stops.append((sx, sz))
            shelter_boxes.append((sx - 3.2, sx + 3.2, sz - 2.2, sz + 2.2))
            # NVV H-stop pylon ~3.5 m along shelter axis (verified clear side)
            pylon_ok = False
            for lx_, ly_ in ((3.55, -0.45), (-3.55, 0.45), (3.55, 0.45), (-3.55, -0.45), (3.8, 0.0)):
                px = sx + lx_ * cyaw - ly_ * syaw_r
                pz = sz - (lx_ * syaw_r + ly_ * cyaw)
                if clear_of_asphalt(scene, px, pz, pad=1.15) and x0 + 1.5 <= px <= x1 - 1.5 and z0 + 1.5 <= pz <= z1 - 1.5:
                    r_p = add_prop_safe(add_lean_nvv_pylon, scene, px, pz, yaw=syaw)
                    if r_p:
                        pylon_ok = True
                        break
            # slim bench beside stop
            if pylon_ok:
                for lx_, ly_ in ((4.8, 0.8), (-4.8, -0.8)):
                    px = sx + lx_ * cyaw - ly_ * syaw_r
                    pz = sz - (lx_ * syaw_r + ly_ * cyaw)
                    if clear_of_asphalt(scene, px, pz, pad=1.5) and x0 + 2.5 <= px <= x1 - 2.5 and z0 + 2.5 <= pz <= z1 - 2.5:
                        add_prop_safe(add_park_bench_slim, scene, px, pz, syaw + 180.0)
                        break
        except Exception as exc:
            print(f"  [{block_key}] shelter {si} err: {exc}")
    scene._hero_boxes_cache.extend(shelter_boxes)

    # 6b) remaining generic OSM stops: NVV pylons only (no duplicates near explicit shelters, no automatic shelters)
    stops = [s for s in (gt["osm"].get("transit_stops") or []) if s.get("kind") in ("platform", "bus_stop", "tram_stop")]
    for s in stops:
        if len(placed_stops) >= 8:
            break
        wx, wz = float(s.get("wx") or 0.0), float(s.get("wz") or 0.0)
        if not (x0 + 4.0 <= wx <= x1 - 4.0 and z0 + 4.0 <= wz <= z1 - 4.0):
            continue
        if any(math.hypot(wx - px, wz - pz) < 24.0 for (px, pz) in placed_stops):
            continue
        p = find_clear_spot(scene, wx, wz, pad=1.5, max_r=10.0)
        if p is None:
            continue
        px, pz = p
        yaw_s = rng.uniform(-0.6, 0.6)
        r = add_prop_safe(add_lean_nvv_pylon, scene, px, pz, yaw=yaw_s)
        if r is None:
            continue
        placed_stops.append((px, pz))
        bp = find_clear_spot(scene, px + 2.6, pz + 0.6, pad=1.5, max_r=5.0)
        if bp is not None and x0 + 3.0 <= bp[0] <= x1 - 3.0 and z0 + 3.0 <= bp[1] <= z1 - 3.0:
            add_prop_safe(add_park_bench_slim, scene, bp[0], bp[1], yaw_s + math.pi * 0.5)

    # 7) Village furniture + Fulda embankment / promenade
    emb_stats = None
    if block_key == "ks079_s2_ortskern_w":
        for (wx, wz, yaw_b) in ((9203.0, -8353.5, 0.2), (9229.0, -8362.5, 1.9)):
            if clear_of_asphalt(scene, wx, wz, pad=1.8):
                add_prop_safe(add_park_bench_slim, scene, wx, wz, yaw_b)
        for (wx, wz, yaw_p) in ((9200.0, -8349.5, 0.0), (9235.0, -8341.0, 0.4), (9205.0, -8379.0, 0.2)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        for (wx, wz) in ((9193.5, -8351.5), (9198.0, -8352.5), (9193.0, -8376.0)):
            p = find_clear_spot(scene, wx, wz, pad=1.3, max_r=6.0)
            if p:
                add_prop_safe(add_lean_bollard, scene, p[0], p[1], yaw=0.0)
        p = find_clear_spot(scene, 9231.5, -8344.0, pad=1.6, max_r=6.0)
        if p:
            add_prop_safe(add_lean_postbox, scene, p[0], p[1], yaw=0.3)
        fx0, fz0 = 9236.0, -8349.0
        add_picket_fence(scene, [(fx0, fz0), (fx0 + 1.5, fz0 - 13.0)])
        add_picket_fence(scene, [(9190.0, -8395.0), (9205.0, -8398.0)])
        hpts = [(9228.0, -8384.0), (9240.0, -8387.0), (9249.0, -8388.5)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.25, width=0.85, style="privet_trimmed", seed=79)
        for (wx, wz, yaw) in ((9212.0, -8383.5, 0.2), (9242.0, -8398.0, 1.4)):
            p = find_clear_spot(scene, wx, wz, pad=1.3, max_r=6.0)
            if p:
                add_prop_safe(add_clean_stvo_sign, scene, p[0], p[1], yaw=yaw)
    elif block_key == "ks079_s1_sw_fulda":
        for (wx, wz, yaw_p) in ((8882.0, -8501.0, 0.0), (8894.0, -8500.0, 0.3), (8908.0, -8500.0, 0.0)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        for (wx, wz) in ((8876.0, -8497.0), (8884.0, -8496.5)):
            p = find_clear_spot(scene, wx, wz, pad=1.3, max_r=6.0)
            if p:
                add_prop_safe(add_lean_bollard, scene, p[0], p[1], yaw=0.0)
        p = find_clear_spot(scene, 8870.0, -8498.0, pad=1.6, max_r=6.0)
        if p:
            add_prop_safe(add_lean_postbox, scene, p[0], p[1], yaw=0.2)
        add_picket_fence(scene, [(8480.0, -8608.0), (8505.0, -8611.0)])
        add_picket_fence(scene, [(8528.0, -8518.0), (8548.0, -8524.0)])
        hpts = [(8462.0, -8628.0), (8480.0, -8634.0)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.2, width=0.85, style="privet_trimmed", seed=81)
        # SW pond bank dressed-stone rim (inside add_fulda_embankment s1 branch)
        emb_stats = add_fulda_embankment(scene, rect, rng)
    elif block_key == "ks079_s3_ortskern_mitte":
        # Cycle 5: add dry-shelf promenade benches + pedestrian lamps along true river bank north of Ortskern
        emb_stats = add_fulda_embankment(scene, rect, rng)
        for (wx, wz) in ((9611.0, -8340.0), (9587.0, -8300.0), (9563.0, -8260.0),
                         (9555.0, -8220.0), (9552.0, -8185.0), (9567.0, -8140.0), (9581.0, -8100.0)):
            wx_d, wz_d = _waterward_dir(wx, wz)
            yaw_b = math.degrees(math.atan2(-wx_d, wz_d))
            add_prop_safe(add_park_bench_slim, scene, wx, wz, yaw_b)
        for (lx_, lz_) in ((9581.0, -8290.0), (9565.0, -8260.0), (9555.0, -8200.0),
                           (9559.0, -8160.0), (9578.0, -8110.0), (9607.0, -8050.0)):
            if clear_of_asphalt(scene, lx_, lz_, pad=1.1) and not is_water_cover(lx_, lz_, 1.4):
                add_prop_safe(scene.add_lamp_row, [(lx_, lz_)], spacing=30.0, style="pilzleuchte",
                              min_dedup_m=10.0, height=3.8)
        for (wx, wz, yaw_b) in ((9440.0, -8588.0, 1.8), (9452.0, -8558.0, 1.5), (9418.0, -8436.0, 0.3)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_park_bench_slim, scene, p[0], p[1], yaw_b)
        for (wx, wz, yaw_p) in ((9448.0, -8596.0, 0.0), (9440.0, -8574.0, 0.2), (9415.0, -8428.0, 0.4)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        add_picket_fence(scene, [(9410.0, -8600.0), (9434.0, -8608.0)])
        add_picket_fence(scene, [(9482.0, -8530.0), (9502.0, -8534.0)])
        hpts = [(9470.0, -8496.0), (9488.0, -8498.0), (9502.0, -8499.0)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.15, width=0.85, style="privet_trimmed", seed=83)
        for (wx, wz, yaw) in ((9428.0, -8425.0, 0.2), (9410.0, -8445.0, 1.5)):
            p = find_clear_spot(scene, wx, wz, pad=1.3, max_r=6.0)
            if p:
                add_prop_safe(add_clean_stvo_sign, scene, p[0], p[1], yaw=yaw)
    elif block_key == "ks079_s4_ortskern_ost":
        # Cycle 5: riverside promenade props moved onto verified dry shelf (0 live water cells, 0 asphalt)
        # & oriented toward the river; also adds grounded pedestrian lamps + reed/shrub belt along promenade.
        emb_stats = add_fulda_embankment(scene, rect, rng)
        prom_bench_pts = [(9876.0, -8505.0), (9838.0, -8488.0), (9810.0, -8470.0),
                          (9764.0, -8440.0), (9716.0, -8408.0)]
        for (wx, wz) in prom_bench_pts:
            wx_d, wz_d = _waterward_dir(wx, wz)
            # add_park_bench_slim: backrest at v<0, sitter faces +v = (-sin yaw, cos yaw); yaw in degrees
            yaw_b = math.degrees(math.atan2(-wx_d, wz_d))
            add_prop_safe(add_park_bench_slim, scene, wx, wz, yaw_b)
        for (wx, wz, yaw_p) in ((9718.0, -8412.0, 0.0), (9704.0, -8405.0, 0.3), (9890.0, -8400.0, 0.0)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        add_picket_fence(scene, [(9862.0, -8408.0), (9884.0, -8404.0)])
        add_picket_fence(scene, [(9900.0, -8420.0), (9922.0, -8424.0)])
        hpts = [(9900.0, -8422.0), (9918.0, -8424.0)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.2, width=0.85, style="privet_trimmed", seed=85)
        # riverside promenade info board + pedestrian lamps along dry shelf near Fulda bend
        xd_i, zd_i = _waterward_dir(9846.0, -8492.0)
        add_prop_safe(add_info_board, scene, 9846.0, -8492.0, xd_i, zd_i, 2.15, 0.46, "fulda_info", 1.15)
        prom_lamp_pts = [(9878.0, -8510.0), (9818.0, -8472.0), (9762.0, -8438.0), (9740.0, -8428.0)]
        for (lx_, lz_) in prom_lamp_pts:
            if clear_of_asphalt(scene, lx_, lz_, pad=1.1) and not is_water_cover(lx_, lz_, 1.4):
                add_prop_safe(scene.add_lamp_row, [(lx_, lz_)], spacing=30.0, style="pilzleuchte",
                              min_dedup_m=10.0, height=3.8)
        # riverside reed/shrub belt on dry shelf landward of embankment wall (natural bank softening)
        for pts_h in ([(9838.0, -8487.0), (9822.0, -8478.0), (9804.0, -8466.0)],
                      [(9786.0, -8454.0), (9768.0, -8442.0)]):
            if all(clear_of_asphalt(scene, p[0], p[1], pad=1.6) and not is_water_cover(p[0], p[1], 0.5) for p in pts_h):
                add_prop_safe(add_lean_hedge, scene, pts_h, height=1.25, width=0.95, style="wild_shrub_slope", seed=95)
    elif block_key == "ks079_n1_osterberg_w":
        for (wx, wz, yaw_p) in ((8640.0, -8648.0, 0.0), (8790.0, -8688.0, 0.3)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        add_picket_fence(scene, [(8580.0, -8668.0), (8605.0, -8672.0)])
        add_picket_fence(scene, [(8720.0, -8624.0), (8732.0, -8648.0)])
        hpts = [(8660.0, -8664.0), (8678.0, -8666.5)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.15, width=0.85, style="privet_trimmed", seed=87)
        for (wx, wz, yaw_b) in ((8622.0, -8652.0, 0.3),):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_park_bench_slim, scene, p[0], p[1], yaw_b)
    elif block_key == "ks079_n2_osterberg_m":
        for (wx, wz, yaw_p) in ((9005.0, -8996.0, 0.0), (8935.0, -8792.0, 0.3)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        add_picket_fence(scene, [(8942.0, -8760.0), (8968.0, -8756.0)])
        add_picket_fence(scene, [(9025.0, -8940.0), (9030.0, -8964.0)])
        hpts = [(8984.0, -8806.0), (9004.0, -8808.0)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.15, width=0.85, style="privet_trimmed", seed=89)
        for (wx, wz, yaw_b) in ((8990.0, -8792.0, 0.2),):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=7.0)
            if p:
                add_prop_safe(add_park_bench_slim, scene, p[0], p[1], yaw_b)
    elif block_key == "ks079_n3_schule_friedhof":
        # School forecourt: bollards, planters, benches, bike racks/hedge
        for (wx, wz) in ((9270.0, -9028.0), (9276.0, -9014.0), (9264.0, -9006.0)):
            p = find_clear_spot(scene, wx, wz, pad=1.4, max_r=7.0)
            if p:
                add_prop_safe(add_lean_bollard, scene, p[0], p[1], yaw=0.4)
        for (wx, wz, yaw_p) in ((9382.0, -9044.0, 0.4), (9392.0, -9020.0, 0.4), (9388.0, -8990.0, 0.0)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=8.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        for (wx, wz, yaw_b) in ((9376.0, -9032.0, 1.4), (9386.0, -9008.0, 0.4), (9300.0, -9004.0, 0.4)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=8.0)
            if p:
                add_prop_safe(add_park_bench_slim, scene, p[0], p[1], yaw_b)
        add_picket_fence(scene, [(9388.0, -9046.0), (9402.0, -9052.0)])
        hpts = [(9396.0, -8982.0), (9410.0, -8984.0)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.15, width=0.85, style="privet_trimmed", seed=91)
        # Cycle 4: Friedhof Wolfsanger entrance information board beside cemetery path
        add_prop_safe(add_info_board, scene, 9208.0, -8762.0, -0.68, 0.73, 2.15, 0.46, "friedhof", 1.15)
    elif block_key == "ks079_n4_osterberg_ost_garten":
        for (wx, wz, yaw_p) in ((10248.0, -8848.0, 0.4), (10280.0, -8824.0, 0.2), (10178.0, -8862.0, 0.0)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=8.0)
            if p:
                add_prop_safe(add_lean_planter, scene, p[0], p[1], yaw=yaw_p, with_shrub=True)
        for (wx, wz, yaw_b) in ((10252.0, -8820.0, 1.8), (10242.0, -8846.0, 1.8)):
            p = find_clear_spot(scene, wx, wz, pad=1.7, max_r=8.0)
            if p:
                add_prop_safe(add_park_bench_slim, scene, p[0], p[1], yaw_b)
        p = find_clear_spot(scene, 10234.0, -8812.0, pad=1.6, max_r=6.0)
        if p:
            add_prop_safe(add_lean_postbox, scene, p[0], p[1], yaw=0.3)
        # Cycle 4: Gaertnerei Malkomes opening-hours board by Spiekershaeuser Strasse
        add_prop_safe(add_info_board, scene, 10246.0, -8872.0, -0.41, -0.91, 2.15, 0.46, "notice", 1.15)
        add_picket_fence(scene, [(10238.0, -8840.0), (10240.0, -8858.0)])
        add_picket_fence(scene, [(10286.0, -8812.0), (10292.0, -8832.0)])
        hpts = [(10292.0, -8796.0), (10296.0, -8812.0)]
        if all(clear_of_asphalt(scene, p[0], p[1], pad=1.4) for p in hpts):
            add_prop_safe(add_lean_hedge, scene, hpts, height=1.15, width=0.85, style="privet_trimmed", seed=93)

    # 8) Generic bench/sign props if block still has < 2 benches
    if len(scene.prop_anchors) < 4:
        for k in range(50):
            wx = rng.uniform(x0 + 12, x1 - 12)
            wz = rng.uniform(z0 + 12, z1 - 12)
            if not clear_of_asphalt(scene, wx, wz, pad=1.8):
                continue
            add_prop_safe(add_park_bench_slim, scene, wx, wz, rng.uniform(0, 6.28))
            if len(scene.prop_anchors) >= 6:
                break
    scene._emb_stats = emb_stats
    # MapScene.add_tree stores only the deterministic id (`..._oak`, `..._linden`, `..._birch`, `..._conifer`);
    # attach explicit `species` so kbk registers the correct native tree_*_lod1.glb variant per instance.
    for _t in getattr(scene, "tree_instances", []):
        if "species" not in _t:
            _t["species"] = _species_for_tree(_t.get("id", ""), _t.get("x", 0.0), _t.get("z", 0.0))
    return len(runs)


# ---------------------------------------------------------------- main
def main():
    t_start = time.time()
    gt = kbk.load_sector_gt(SECTOR_ID)
    bbox = gt["bbox"]
    xmin, xmax, zmin, zmax = [float(v) for v in bbox]
    tiles = gt["sector"].get("tiles", [])

    blocks = [
        {"key": "ks079_s1_sw_fulda", "id": "ks079_s1_sw_fulda", "name": "KS-079 S1 SW Fulda & Fasanenhof",
         "rect": (8350.0, 9150.0, -8600.0, -8000.0), "cap": 200},
        {"key": "ks079_s2_ortskern_w", "id": "ks079_s2_ortskern_w", "name": "KS-079 S2 Ortskern West & St. Johannis",
         "rect": (9150.0, 9380.0, -8600.0, -8000.0), "cap": 200},
        {"key": "ks079_s3_ortskern_mitte", "id": "ks079_s3_ortskern_mitte", "name": "KS-079 S3 Ortskern Mitte Zeppelinstrasse",
         "rect": (9380.0, 9660.0, -8600.0, -8000.0), "cap": 200},
        {"key": "ks079_s4_ortskern_ost", "id": "ks079_s4_ortskern_ost", "name": "KS-079 S4 Ortskern Ost & Fulda Bogen",
         "rect": (9660.0, 10400.0, -8600.0, -8000.0), "cap": 200},
        {"key": "ks079_n1_osterberg_w", "id": "ks079_n1_osterberg_w", "name": "KS-079 N1 Osterberg West",
         "rect": (8350.0, 8835.0, -9100.0, -8600.0), "cap": 240},
        {"key": "ks079_n2_osterberg_m", "id": "ks079_n2_osterberg_m", "name": "KS-079 N2 Osterberg Mitte",
         "rect": (8835.0, 9292.0, -9100.0, -8600.0), "cap": 240},
        {"key": "ks079_n3_schule_friedhof", "id": "ks079_n3_schule_friedhof", "name": "KS-079 N3 Alexander-Schmorell-Schule",
         "rect": (9292.0, 9695.0, -9100.0, -8600.0), "cap": 240},
        {"key": "ks079_n4_osterberg_ost_garten", "id": "ks079_n4_osterberg_ost_garten", "name": "KS-079 N4 Osterberg Ost & Gaertnerei",
         "rect": (9695.0, 10400.0, -9100.0, -8600.0), "cap": 240},
    ]

    HERO_SKIP = {CHURCH_ID, GEMEINDEHAUS_ID, TOWER_ID, CHAPEL_ID, SCHOOL_MAIN_ID, SCHOOL_HALL_ID,
                 BARN_ID, HOFLADEN_ID, DIGESTER_ID} | SCHOOL_SUB_IDS | GLASSHOUSE_IDS
    HERO_FORCE_BLOCK = {CHURCH_ID: "ks079_s2_ortskern_w", GEMEINDEHAUS_ID: "ks079_s2_ortskern_w",
                        TOWER_ID: "ks079_s1_sw_fulda", CHAPEL_ID: "ks079_n3_schule_friedhof",
                        SCHOOL_MAIN_ID: "ks079_n3_schule_friedhof", SCHOOL_HALL_ID: "ks079_n3_schule_friedhof",
                        BARN_ID: "ks079_n4_osterberg_ost_garten", HOFLADEN_ID: "ks079_n4_osterberg_ost_garten",
                        DIGESTER_ID: "ks079_s1_sw_fulda"}

    EX_TYPES = {"garage", "garages", "shed", "roof", "digester", "carport", "hut", "greenhouse"}

    by_key = {b["key"]: [] for b in blocks}
    garage_by_key = {b["key"]: [] for b in blocks}
    seen_ids = set()
    for b in gt["buildings"]:
        bid = b["id"]
        if bid in seen_ids:
            continue
        seen_ids.add(bid)
        cx, cz = float(b["cx"]), float(b["cz"])
        area = float(b.get("area_m2") or 0.0)
        bt = (b.get("building_type") or "").lower()
        if not (xmin <= cx <= xmax and zmin <= cz <= zmax):
            continue
        target = None
        if bid in HERO_FORCE_BLOCK:
            target = HERO_FORCE_BLOCK[bid]
        elif bid in GLASSHOUSE_IDS:
            target = "ks079_n4_osterberg_ost_garten"
        else:
            for blk in blocks:
                x0, x1, z0, z1 = blk["rect"]
                if x0 <= cx < x1 and z0 < cz <= z1:
                    target = blk["key"]
                    break
        if target is None:
            continue
        if bid in HERO_SKIP:
            if bid not in (CHURCH_ID, GEMEINDEHAUS_ID, TOWER_ID, CHAPEL_ID, SCHOOL_MAIN_ID, SCHOOL_HALL_ID,
                           BARN_ID, HOFLADEN_ID, DIGESTER_ID):
                continue
            by_key[target].append(b)
            continue
        if bt in EX_TYPES or area < 20.0:
            if area >= 11.0 and bt in ("garage", "garages", "shed", "carport", "farm_auxiliary"):
                garage_by_key[target].append(b)
            continue
        by_key[target].append(b)

    rng = random.Random(7902)
    scenes_to_register = []
    stats = {}
    only = set(x.strip() for x in os.environ.get("KS079_BLOCKS", "").split(",") if x.strip())
    blocks_run = [b for b in blocks if (not only) or (b["key"] in only)]
    if only and not DRY:
        # keep non-run blocks registered using saved manifests (they are already on disk)
        pass

    for blk in blocks_run:
        k = blk["key"]
        x0, x1, z0, z1 = blk["rect"]
        anc_x = round((x0 + x1) * 0.5, 2)
        anc_z = round((z0 + z1) * 0.5, 2)
        radius = round(math.hypot(x1 - x0, z1 - z0) * 0.58 + 140.0, 1)
        sc = MapScene(name=k, tiles=tiles, anchor_xz=(anc_x, anc_z), radius=radius)
        reg_solids(sc)
        init_sign_atlas(sc, ATLAS_KEYS.get(k, []))
        init_transit_atlas(sc)

        # emit buildings
        blds = by_key[k]
        # deterministic order: large/named first
        blds_sorted = sorted(blds, key=lambda b: (0 if b["id"] in HERO_SKIP else 1,
                                                  -(float(b.get("area_m2") or 0)), b["id"]))
        v_limit = 34000  # soft cap before switching off secondary window density; trimmed in dry tune
        emitted = 0
        sc._bld_boxes_cache = []
        sc._hero_boxes_cache = []
        # ---- corridor proximity scoring for deep window upgrades & signs
        MAIN_STREET_NAMES = {
            "Zeppelinstraße", "Wolfsangerstraße", "Fuldatalstraße", "Meierstraße", "Spiekershäuser Straße",
            "Gilsastraße", "Bergweg", "Fuldablick", "Am Würzberg", "Im Eichenhof", "Fuhrmannsbreite",
            "Ebereschenweg", "Weißdornweg", "Im Bossental", "Goldregenweg", "Rainbrunnenweg", "Nelkenweg",
            "Auf der Freiheit", "Hörnebachweg", "Wolfsgraben", "Im Bodden", "Mayenfeldstraße", "Triftweg",
            "Vogelherdweg", "Dessenborn", "Metzelsteinstraße", "Atzelbergweg", "Osterbachweg",
            "Wolfsäckerweg", "Fischmannstraße", "Roßpfad", "Am Fasanenhof", "Im Bornhof", "Opferberg",
            "In den Weiden", "Mühlenweg", "Sängerweg", "Gartenstraße", "Hinter dem Fasanenhof",
        }
        segs_main = []
        for st_ in gt["osm"].get("streets") or []:
            if st_.get("name") in MAIN_STREET_NAMES:
                g_ = st_.get("geometry_world") or []
                for si in range(len(g_) - 1):
                    ax_, az_ = float(g_[si][0]), float(g_[si][1])
                    bx_, bz_ = float(g_[si + 1][0]), float(g_[si + 1][1])
                    if math.hypot(bx_ - ax_, bz_ - az_) > 0.5:
                        segs_main.append((ax_, az_, bx_, bz_))

        def street_dist(px_, pz_):
            best_d = 999.0
            for ax_, az_, bx_, bz_ in segs_main:
                ddx_, ddz_ = bx_ - ax_, bz_ - az_
                LL2 = ddx_ * ddx_ + ddz_ * ddz_ or 1.0
                tt = max(0.0, min(1.0, ((px_ - ax_) * ddx_ + (pz_ - az_) * ddz_) / LL2))
                dd = math.hypot(px_ - (ax_ + ddx_ * tt), pz_ - (az_ + ddz_ * tt))
                if dd < best_d:
                    best_d = dd
            return best_d

        DEEP_CAPS = {
            "ks079_s1_sw_fulda": 13, "ks079_s2_ortskern_w": 19, "ks079_s3_ortskern_mitte": 11,
            "ks079_s4_ortskern_ost": 9, "ks079_n1_osterberg_w": 11, "ks079_n2_osterberg_m": 11,
            "ks079_n3_schule_friedhof": 4, "ks079_n4_osterberg_ost_garten": 12,
        }
        deep_cap = DEEP_CAPS.get(k, 16)
        EX_T_TYPES = {"garage", "garages", "shed", "roof", "digester", "carport", "hut", "greenhouse"}
        cand_deep = []
        for idx_, b_ in enumerate(blds_sorted):
            bid_ = b_["id"]
            if bid_ in HERO_SKIP:
                continue
            btype_ = (b_.get("building_type") or "").lower()
            ar_ = float(b_.get("area_m2") or 0.0)
            ht_ = float(b_.get("height_m") or 0.0)
            if btype_ in EX_T_TYPES or ar_ < 62.0 or ht_ < 5.3 or ar_ > 1500.0:
                continue
            d_ = street_dist(float(b_.get("cx") or 0.0), float(b_.get("cz") or 0.0))
            if d_ <= 26.0:
                cand_deep.append((d_, -ar_, idx_))
        cand_deep.sort()
        deep_ids = {blds_sorted[i_]["id"] for (_, _, i_) in cand_deep[:deep_cap]}

        # crisp village signage onto named OSM POI buildings
        SIGNS_BY_BLD = {
            "way/360208784": [{"key": "edeka_gt", "width": 8.6, "height": 0.86, "dy": 0.35}],
            "way/33970031": [
                {"key": "edeka", "width": 6.5, "height": 0.84, "dy": 0.28, "frac": 0.30},
                {"key": "sparkasse", "width": 5.6, "height": 0.74, "dy": 0.28, "frac": 0.66},
                {"key": "apotheke", "width": 6.6, "height": 0.70, "dy": 0.28, "frac": 0.48, "height_alt": 0.7},
            ],
            "way/144555029": [{"key": "lasic", "width": 5.6, "height": 0.72}],
            "way/144555055": [{"key": "reuter", "width": 4.6, "height": 0.64}],
            "way/144555042": [{"key": "fr_tonia", "width": 4.8, "height": 0.64}],
            "way/144555032": [{"key": "zahnarzt", "width": 4.8, "height": 0.64}],
            "way/277558021": [{"key": "heinemann", "width": 5.8, "height": 0.68}],
            "way/235022878": [{"key": "patte", "width": 6.2, "height": 0.72}],
            "way/235022229": [{"key": "landhaus", "width": 8.0, "height": 0.78}],
            "way/235028352": [{"key": "lauch", "width": 5.6, "height": 0.70}],
            "way/277558087": [{"key": "zahnarzt", "width": 4.6, "height": 0.64}],
            "way/144525383": [
                {"key": "wolfapoth", "width": 5.4, "height": 0.70, "dy": 0.30},
                {"key": "praxis", "width": 4.8, "height": 0.64, "dy": 0.30},
            ],
            "way/144557666": [{"key": "vollmer", "width": 4.8, "height": 0.64}],
            "way/144555026": [{"key": "kisters", "width": 5.0, "height": 0.66}],
            "way/144525388": [{"key": "frickinger", "width": 4.6, "height": 0.64}],
            "way/144557637": [{"key": "praxis", "width": 4.8, "height": 0.64}],
            "way/373088757": [{"key": "malkomess", "width": 6.0, "height": 0.70}],
        }
        # extra village retail/cafe fascias on selected commercial corridor houses in s3/s4/s2/s1
        GENERIC_CORRIDOR_SIGNS = {
            "ks079_s3_ortskern_mitte": [(0, "baeckerei_cafe"), (1, "cafe_zepp"), (2, "floristik"), (3, "metzgerei"), (4, "baeckerei")],
            "ks079_s4_ortskern_ost": [(0, "baeckerei"), (1, "cafe_zepp"), (2, "floristik"), (3, "eiscafe"), (4, "metzgerei")],
            "ks079_s1_sw_fulda": [(0, "baeckerei_cafe"), (1, "floristik")],
            "ks079_s2_ortskern_w": [(0, "eiscafe"), (1, "baeckerei_cafe")],
        }
        gen_sign_ids = {}
        if k in GENERIC_CORRIDOR_SIGNS:
            used_gen = 0
            for (d_, neg_ar_, i_) in cand_deep:
                if used_gen >= len(GENERIC_CORRIDOR_SIGNS[k]):
                    break
                b_ = blds_sorted[i_]
                if b_["id"] in SIGNS_BY_BLD or b_["id"] in gen_sign_ids:
                    continue
                if float(b_.get("area_m2") or 0.0) < 85.0:
                    continue
                btype_ = (b_.get("building_type") or "").lower()
                if btype_ in ("industrial", "warehouse", "retail", "apartment", "apartments"):
                    continue
                gen_sign_ids[b_["id"]] = [{"key": GENERIC_CORRIDOR_SIGNS[k][used_gen][1], "width": 4.8, "height": 0.64}]
                used_gen += 1

        for idx, b in enumerate(blds_sorted):
            bid = b["id"]
            if bid in HERO_SKIP:
                continue
            info = None
            sign_specs = SIGNS_BY_BLD.get(bid) or gen_sign_ids.get(bid)
            is_deep = bid in deep_ids
            try:
                info = emit_building(sc, b, idx, blk["rect"], deep=is_deep, sign_specs=sign_specs)
            except Exception as e:
                print(f"  [{k}] bld {bid} ERR {e}")
            if info is not None:
                emitted += 1
                sc._bld_boxes_cache.append((info["x0"], info["x1"], info["z0"], info["z1"]))
            elif is_deep:
                # retry lean if deep windows fail
                try:
                    info = emit_building(sc, b, idx, blk["rect"], deep=False, sign_specs=sign_specs)
                except Exception as e:
                    print(f"  [{k}] bld {bid} ERR2 {e}")
                if info is not None:
                    emitted += 1
                    sc._bld_boxes_cache.append((info["x0"], info["x1"], info["z0"], info["z1"]))

        # garages (lean; cap dense hill blocks to protect 2.20 MiB budget)
        g_em = 0
        g_cap = 36 if k in ("ks079_n4_osterberg_ost_garten", "ks079_n1_osterberg_w") else (14 if k == "ks079_n3_schule_friedhof" else 24)
        if len(sc.mesh.verts) < 48000:
            for gi, b in enumerate(garage_by_key[k][:g_cap]):
                try:
                    if emit_garage(sc, b, gi):
                        g_em += 1
                except Exception:
                    pass

        # hero bespoke builds
        if k == "ks079_s1_sw_fulda":
            build_fasanenhof_tower(sc)
            build_waterworks(sc)
        elif k == "ks079_s2_ortskern_w":
            build_st_johannis_kirche(sc)
            gem = next((b for b in blds if b["id"] == GEMEINDEHAUS_ID), None)
            if gem is not None:
                build_gemeindehaus(sc, gem)
        elif k == "ks079_n3_schule_friedhof":
            build_alexander_schmorell_schule(sc)
            build_friedhofskapelle(sc)
        elif k == "ks079_n4_osterberg_ost_garten":
            build_gartenbau_complex(sc, gt, blk["rect"])

        # streetscape / props / trees
        n_runs = _add_block_landmarks(sc, k, blk["rect"], gt, rng)
        if getattr(sc, "_emb_stats", None):
            print(f"  [{k}] embankment {sc._emb_stats}  deep={len(deep_ids)} signs={sum(1 for b in blds if b['id'] in SIGNS_BY_BLD or b['id'] in gen_sign_ids)}")

        stats[k] = {
            "blds": len(blds), "emitted": emitted, "garages": len(garage_by_key[k]), "g_em": g_em,
            "verts": len(sc.mesh.verts), "tris": sc.mesh.triangle_count(),
            "trees": len(sc.tree_instances), "lamps": len(sc.lamp_positions), "runs": n_runs,
            "faces": len(sc.mesh.faces), "mats": len(set(sc.mesh.face_mats)),
            "els": round(time.time() - t_start, 1),
        }
        print(f"[{k}] emitted={emitted}/{len(blds)} garages={g_em}/{len(garage_by_key[k])} "
              f"verts={len(sc.mesh.verts)} tris={sc.mesh.triangle_count()} faces={len(sc.mesh.faces)} "
              f"mats={len(set(sc.mesh.face_mats))} trees={len(sc.tree_instances)} lamps={len(sc.lamp_positions)} runs={n_runs} t={stats[k]['els']}s")

        if DRY:
            # estimate geometry bytes: 36 bytes/vert (pos+normal+uv) + 6 bytes/index + ~90 bytes/face overhead
            est_geom = len(sc.mesh.verts) * 44 + len(sc.mesh.faces) * 6
            stats[k]["est_geom_mib"] = round(est_geom / 1048576.0, 2)
            print(f"   DRY est geom {stats[k]['est_geom_mib']:.2f} MiB")
            continue

        glb_path = os.path.join(OUT_DIR, f"{k}.glb")
        manifest_path = os.path.join(SDIR, "build", f"{k}_manifest.json")
        ok, rep = sc.build_and_verify(
            glb_path,
            max_mib=2.20,
            out_manifest_json=manifest_path,
            raise_on_fail=False,
        )
        size_mib = os.path.getsize(glb_path) / (1024 * 1024) if os.path.exists(glb_path) else 0.0
        print(f"  [{k}] build ok={ok} size={size_mib:.2f}MiB imgs={rep.get('image_count')} mats={rep.get('material_count')} "
              f"trees={len(rep.get('tree_instances', []))} masks={len(rep.get('masks', []))}")
        if not ok:
            print(f"  [{k}] FAILURES: {rep.get('errors')}")
        scenes_to_register.append({
            "scene": sc,
            "id": blk["id"],
            "name": blk["name"],
            "glb": glb_path,
            "report": rep,
            "extra_masks": [{
                "minX": x0 + 0.5,
                "maxX": x1 - 0.5,
                "minZ": z0 + 0.5,
                "maxZ": z1 - 0.5,
            }],
        })

    if DRY:
        print("DRY DONE", round(time.time() - t_start, 1), "s")
        print("TOTAL verts", sum(s["verts"] for s in stats.values()), "tris", sum(s["tris"] for s in stats.values()))
        return

    res = kbk.register_sector_scenes(
        SECTOR_ID,
        scenes_to_register,
        supersedes=gt["sector"].get("existing_landmark_ids", ["kassel_wolfsanger_fulda"]),
    )
    print("REGISTERED KS-079:", {kk: res.get(kk) for kk in ("total_buildings", "registered", "replaced_sector_entries", "removed_legacy_superseded", "sacred_tha_intact") if isinstance(res, dict) and kk in res})
    print("CYCLE4 BUILD DONE in", round(time.time() - t_start, 1), "s")


if __name__ == "__main__":
    main()
