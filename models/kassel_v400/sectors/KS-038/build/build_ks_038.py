#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KS-038 -- Bugasee / Fuldaaue (Tier 2, Waldau)
Cycle 5 Builder: builds 6 spatial sub-block GLBs (<= 2.20 MiB each) using
mapkit + kassel_builder_kit + bespoke lakeside/park architecture:
  * Cycle 4: rebalanced ks038_bugasee_south_bay.glb headroom (compact windows,
    < 2.12 MiB) + 6 timber slip-edge mooring bollards with rings & coiled rope;
    closed 2-riser timber stair flight bridging the 0.24 m veranda-to-pergola step
    + south-edge accessible timber transition ramp (opening in south rail);
    Waldau industrial yard painted parking bays, hatched pedestrian corridors &
    6 LED yard lamp posts; Fuldaseen timetable vitrine route-number header blades,
    dark ribbed rear cladding + NVV glass bus shelters on aligned waiting aprons;
    east hill park-map interpretive board at stair landing + elevation-grounded
    dense woodland-edge shrub thickets ringing the 155 m summit pavilion;
    NW bay buoy/dinghy moved clear of reed fringes. Native FSB COVER_WATER is
    exposed cleanly (0 flat water overlay sheets) and the open central lake basin
    (x=6820..7120, z=-4780..-4450) stays completely unobstructed.
  1. ks038_bugasee_north_shore.glb  -- NW Bugasee shore, weather shelter & WC pavilion,
                                        NW T-pier & reed-bay pier, lakeside promenade,
                                        lush wild_shrub_slope reed/willow belts,
                                        moored curved-hull sailing dinghies & buoys,
                                        organic hedges, park benches, native trees.
  2. ks038_seglerheim_hero.glb      -- Seglerheim / Seglergaststaette main clubhouse (north
                                        cluster, idx 28/32/17/etc.), bespoke glazed
                                        veranda conservatory + timber fascia signage +
                                        closed 2-step timber stair flight + timber pergola
                                        terrace + south accessible ramp + outdoor dining
                                        tables & parasols, West T-pier, moored dinghies &
                                        buoys in west bay, east-shore reed belts, park
                                        entrance sign, hedges, benches, trees.
  3. ks038_bugasee_south_bay.glb    -- Seglerheim south boathouses & club halls (compact
                                        framed windows for safe < 2.12 MiB headroom),
                                        boathouse slip-pier + 6 slip-edge timber mooring
                                        bollards with rings & coiled rope, moored dinghies
                                        & buoys, south observation pier with gazebo lookout,
                                        arched south-bay timber footbridge, SE/E shoreline
                                        wild_shrub_slope reed & willow belts, benches,
                                        hedges, trees.
  4. ks038_fuldaaue_hill.glb        -- East hill viewpoint pavilion, hillside timber stairs,
                                        NEW trailside park-map interpretive board at the
                                        stair landing, elevation-grounded dense woodland
                                        undergrowth thickets around summit pavilion and
                                        hillside stairs, lower terrace viewing bench
                                        mid-slope, park benches, native trees.
  5. ks038_fuldaaue_stops.glb       -- Fuldaseen NVV bus stops with aligned waiting aprons,
                                        tactile paving, NVV glass bus shelters (burgundy
                                        steel + tinted glass + backlit vitrine), timetable
                                        vitrines with route-number header blades & dark ribbed
                                        rear cladding, bike racks, waste bins, trail bollards,
                                        recycling bank, Fuldaaue park furniture, native trees.
  6. ks038_waldau_industry.glb      -- NE Waldau commercial/industrial halls (POLYMA Werk 2
                                        etc.) with contrasting brick/metal cladding, roof
                                        monitors & skylights, loading docks/canopies, rooftop
                                        HVAC/vents, containers & pallets, painted yard bays
                                        & hatched pedestrian corridors, 6 LED yard lamps,
                                        yard hedges, native trees.

Strictly ASCII / English (zero Cyrillic). Run via sector_pipeline.py --run.
"""
from __future__ import annotations

import json
import math
import os
import random
import struct
import sys

import numpy as np

SECTOR_ID = "KS-038"
SECTOR_DIR = "/home/user/Projects/drivesim/driving-simulator.blend/models/kassel_v400/sectors/KS-038"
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

from PIL import Image, ImageDraw, ImageFont

from mapkit import MapScene, furniture_de
from mapkit.core import _load_font as _mk_load_font, _draw_centered, _save_baseline_jpeg
from mapkit.architecture import _emit_face_box, _emit_face_quad
import kassel_builder_kit as kbk
import kassel_sector_helpers as ksh

# Cycle 6: Local crisp TrueType font resolver (mapkit._load_font looks for legacy font paths
# that fall back to tiny bitmap font on this host; NotoSans / DejaVu TTF paths exist here).
def _load_font(size, bold=True):
    cands = (
        [
            "/usr/share/fonts/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for _fp in cands:
        if os.path.exists(_fp):
            try:
                return ImageFont.truetype(_fp, int(size))
            except Exception:
                pass
    return _mk_load_font(size, bold=bold)


# ==============================================================================
# Cycle 6: KS-038-local optimized texture cache & custom PBR texture generators
# ==============================================================================
_TEX_OPT_DIR = os.path.join(BUILD_DIR, "tex_cache_opt")
_BASE_TEX_CACHE = os.path.join(MODELS_ROOT, "baunatal_redzone_v300", "mapkit", "_tex_cache")
_TEX_OPT_READY = False


def _save_baseline_png(im, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, format="PNG", optimize=True, compress_level=9)
    return path


def _gen_sand_pbr(W, base_rgb, amp_rip, amp_grain, fleck_amt, seed, peak_contrast=1.0):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    u = xx / float(W)
    v = yy / float(W)
    tau = 2.0 * math.pi
    warp = 0.18 * np.sin(tau * (2.0 * u + 1.0 * v) + 0.7) + 0.08 * np.sin(tau * (4.0 * u - 3.0 * v) + 2.1)
    phase = tau * (5.0 * u + 2.0 * v) + warp
    rip1 = np.sin(phase)
    rip2 = np.sin(tau * (11.0 * u + 5.0 * v) + 1.3 + 0.6 * np.sin(tau * (3.0 * u - 2.0 * v)))
    rip3 = np.sin(tau * (2.0 * u + 7.0 * v) + 0.4)
    height = amp_rip * (0.58 * rip1 + 0.27 * rip2 + 0.15 * rip3)
    grain = np.zeros((W, W), dtype=np.float32)
    for _ in range(26):
        kx = int(rng.integers(-22, 23))
        ky = int(rng.integers(-22, 23))
        if kx == 0 and ky == 0:
            continue
        freq = math.hypot(kx, ky)
        amp = 1.0 / (freq ** 0.72)
        ph = float(rng.uniform(0, tau))
        grain += amp * np.sin(tau * (kx * u + ky * v) + ph)
    grain /= (np.std(grain) + 1e-6)
    height += amp_grain * grain
    peb_h = np.zeros((W, W), dtype=np.float32)
    for _ in range(130):
        cx = float(rng.uniform(0, W))
        cy = float(rng.uniform(0, W))
        rad = float(rng.uniform(1.0, 2.6))
        amp = float(rng.uniform(-1.0, 1.8))
        dx = ((xx - cx + W * 0.5) % W) - W * 0.5
        dy = ((yy - cy + W * 0.5) % W) - W * 0.5
        peb_h += amp * np.exp(-(dx * dx + dy * dy) / (2.0 * rad * rad))
    height += 0.33 * peb_h
    h_x = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    h_y = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -h_x * 2.0
    ny = -h_y * 2.0
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    n_rgb = np.stack([(nx * inv * 0.5 + 0.5) * 255.0, (ny * inv * 0.5 + 0.5) * 255.0, (nz * inv * 0.5 + 0.5) * 255.0], axis=-1)
    nor_im = Image.fromarray(np.clip(n_rgb, 0, 255).astype(np.uint8), mode="RGB")
    col = np.zeros((W, W, 3), dtype=np.float32)
    col[:, :, 0] = base_rgb[0]
    col[:, :, 1] = base_rgb[1]
    col[:, :, 2] = base_rgb[2]
    rip_shade = 0.55 * rip1 + 0.25 * rip2 + 0.20 * rip3
    col *= (1.0 + 0.045 * peak_contrast * rip_shade)[:, :, None]
    col += (grain * 3.4 * fleck_amt)[:, :, None]
    patch = 0.5 * np.sin(tau * (u + 0.9)) + 0.5 * np.sin(tau * (3.0 * v - 2.0 * u) + 2.3)
    col *= (1.0 + 0.022 * patch)[:, :, None]
    col += (peb_h * 5.5)[:, :, None] * np.array([1.0, 0.92, 0.78])
    speck = rng.normal(0, 1, (W, W))
    specks = (np.abs(speck) > 2.45).astype(np.float32) * np.sign(speck) * 11.0
    col += specks[:, :, None] * np.array([1.0, 0.95, 0.85])
    col = np.clip(col, 12, 250)
    return Image.fromarray(col.astype(np.uint8), mode="RGB"), nor_im


def _gen_sand_edge_pbr(W=256, seed=6104):
    """Pebble & dry dune-ribbon transitional sand texture (outer beach fringe)."""
    diff, nor = _gen_sand_pbr(W, (176, 162, 118), 0.22, 0.28, 1.2, seed, 0.6)
    rnd = random.Random(seed + 7)
    dr = ImageDraw.Draw(diff)
    # scatter warm grey/tan/ochre pebbles & dry grass flecks blended into sand
    for _ in range(190):
        cx = rnd.randint(4, W - 5)
        cy = rnd.randint(4, W - 5)
        rx = rnd.randint(2, 5)
        ry = max(1, int(rx * rnd.uniform(0.55, 0.9)))
        base_v = rnd.randint(104, 188)
        col = (
            min(255, base_v + rnd.randint(-10, 18)),
            min(255, int(base_v * rnd.uniform(0.86, 0.98))),
            max(30, int(base_v * rnd.uniform(0.68, 0.82))),
        )
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col, outline=(max(20, col[0] - 34), max(20, col[1] - 34), max(20, col[2] - 30)))
    for _ in range(140):
        cx = rnd.randint(3, W - 4)
        cy = rnd.randint(3, W - 4)
        col = (86 + rnd.randint(-14, 22), 118 + rnd.randint(-18, 26), 58 + rnd.randint(-12, 16))
        dr.line([(cx, cy), (cx + rnd.randint(-5, 5), cy - rnd.randint(3, 8))], fill=col, width=1)
    return diff, nor


def _gen_gravel_pbr(W=256, seed=6201):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    cell = 8
    ng = W // cell
    pts = []
    for gy in range(ng):
        for gx in range(ng):
            px = (gx + rng.uniform(0.15, 0.85)) * cell
            py = (gy + rng.uniform(0.15, 0.85)) * cell
            pts.append((px, py, rng.normal(0, 1)))
    d1 = np.full((W, W), 1e9, dtype=np.float32)
    d2 = np.full((W, W), 1e9, dtype=np.float32)
    c1 = np.zeros((W, W), dtype=np.float32)
    for (px, py, cb) in pts:
        dx = ((xx - px + W * 0.5) % W) - W * 0.5
        dy = ((yy - py + W * 0.5) % W) - W * 0.5
        dist = np.sqrt(dx * dx + dy * dy)
        m1 = dist < d1
        m2 = (~m1) & (dist < d2)
        d2 = np.where(m1, d1, np.where(m2, dist, d2))
        d1 = np.where(m1, dist, d1)
        c1 = np.where(m1, cb, c1)
    radius = cell * 0.46
    edge = np.clip((d2 - d1) / (cell * 0.5), 0, 1)
    dome = np.sqrt(np.clip(1.0 - (d1 / (radius * 1.15)) ** 2, 0.0, 1.0))
    grain = rng.normal(0, 1, (W, W)).astype(np.float32)
    height = 0.65 * dome + 0.35 * edge + 0.07 * grain
    h_x = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    h_y = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx = -h_x * 4.0
    ny = -h_y * 4.0
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    n_rgb = np.stack([(nx * inv * 0.5 + 0.5) * 255.0, (ny * inv * 0.5 + 0.5) * 255.0, (nz * inv * 0.5 + 0.5) * 255.0], axis=-1)
    nor_im = Image.fromarray(np.clip(n_rgb, 0, 255).astype(np.uint8), mode="RGB")
    base = np.zeros((W, W, 3), dtype=np.float32)
    vv = np.clip(0.5 + 0.22 * c1, 0.1, 0.9)
    base[:, :, 0] = 150 + 50 * vv
    base[:, :, 1] = 142 + 40 * vv
    base[:, :, 2] = 128 + 26 * vv
    gapmask = 1.0 - np.clip(edge * 1.4, 0, 1)
    base *= (1.0 - 0.35 * gapmask)[:, :, None]
    base += (grain * 6.0)[:, :, None]
    base = np.clip(base, 20, 245)
    return Image.fromarray(base.astype(np.uint8), mode="RGB"), nor_im


def _gen_tha7_sky(W=192):
    """Sky-reflective 2x2 pane atlas for THA7WindowAtlasDE (bright blue sky reflection gradient + soft cloud sheen)."""
    arr = np.zeros((W, W, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    half = W // 2
    px = (xx % half) / float(half - 1)
    py = (yy % half) / float(half - 1)
    top_col = np.array([152.0, 184.0, 222.0])
    bot_col = np.array([70.0, 94.0, 124.0])
    grad = (1.0 - py) ** 1.15
    arr[:, :, 0] = bot_col[0] + (top_col[0] - bot_col[0]) * grad
    arr[:, :, 1] = bot_col[1] + (top_col[1] - bot_col[1]) * grad
    arr[:, :, 2] = bot_col[2] + (top_col[2] - bot_col[2]) * grad
    streak1 = np.exp(-((py - (0.22 + 0.42 * px)) ** 2) / (2 * 0.075 ** 2))
    streak2 = np.exp(-((py - (0.55 + 0.35 * px)) ** 2) / (2 * 0.045 ** 2)) * 0.55
    arr += (streak1 * 38.0 + streak2 * 26.0)[:, :, None]
    blind = np.clip((0.10 - py) / 0.10, 0, 1)
    arr *= (1.0 - 0.25 * blind)[:, :, None]
    warm = np.exp(-(((px - 0.55) ** 2) / (2 * 0.16 ** 2) + ((py - 0.72) ** 2) / (2 * 0.12 ** 2)))
    arr += warm[:, :, None] * np.array([14.0, 10.0, 4.0])
    # subtle per-pane edge darkening
    for ci in range(2):
        x0 = ci * half
        arr[:, x0:x0 + 2, :] *= 0.66
        arr[:, x0 + half - 2:x0 + half, :] *= 0.66
    for ri in range(2):
        y0 = ri * half
        arr[y0:y0 + 2, :, :] *= 0.66
        arr[y0 + half - 2:y0 + half, :, :] *= 0.66
    rng = np.random.default_rng(303)
    arr = np.clip(arr + rng.normal(0, 1.8, size=arr.shape), 28, 240)
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")


def _gen_foam_mask(W=256, H=64, seed=6305):
    """Organic scalloped white shoreline swash foam strip (RGBA alpha MASK texture).
    Cycle 8: crisp bright leading crest band at the live Sierra Water contact (PNG top = water side),
    dense lacy wash body behind it and broken trailing bubbles toward the sand."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # Broad continuous foam body (outer crest = v~0.14..0.62, trailing wash = v~0.62..0.90)
    band_y0 = int(H * 0.14)
    band_y1 = int(H * 0.62)
    for y in range(band_y0, band_y1):
        taper = math.sin(math.pi * (y - band_y0) / float(max(1, band_y1 - band_y0 - 1))) ** 0.50
        for x in range(0, W, 2):
            wob = 0.5 + 0.5 * math.sin(x * 0.16 + y * 0.22 + 1.3)
            if rng.random() < (0.50 + 0.42 * taper) * (0.60 + 0.40 * wob):
                dr.rectangle([x, y, x + 2, y + 1], fill=(250, 253, 254, 255))
    # Dense lacy foam blobs across the full swash width
    for _ in range(560):
        cx = int(rng.integers(0, W))
        cy = int(rng.normal(H * 0.34, H * 0.19))
        cy = max(3, min(H - 4, cy))
        rx = int(rng.integers(6, 28))
        ry = int(rng.integers(3, 10))
        aa = int(rng.integers(215, 255))
        col = (253, 255, 255, aa)
        for ox in (-W, 0, W):
            dr.ellipse([cx + ox - rx, cy - ry, cx + ox + rx, cy + ry], fill=col)
    # Cycle 8: crisp bright continuous crest line hugging the water-side edge (y ~ 0.19*H..0.30*H)
    for x in range(0, W):
        yy_ = int(H * 0.21 + 4.0 * math.sin(x * 0.11) + 2.4 * math.sin(x * 0.27 + 1.1))
        th = 4 if (x % 41) not in (0, 1, 2) else 2
        dr.rectangle([x, yy_ - th, x + 1, yy_ + th + 2], fill=(255, 255, 255, 255))
        if (x * 7 + 3) % 11 < 7:
            dr.rectangle([x, yy_ + th + 2, x + 1, yy_ + th + 8], fill=(252, 255, 255, 252))
    # Trailing inner-wash bubbles thinning toward the sand
    for _ in range(170):
        cx = int(rng.integers(0, W))
        cy = int(rng.integers(int(H * 0.55), H - 3))
        rr = int(rng.integers(1, 4))
        aa = int(rng.integers(190, 250))
        dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(246, 251, 252, aa))
    # Cut small dark gaps in the wash body (never across the crisp crest) so foam reads as broken lacy surf
    for _ in range(110):
        cx = int(rng.integers(0, W))
        cy = int(rng.integers(int(H * 0.36), int(H * 0.86)))
        rx = int(rng.integers(3, 9))
        ry = int(rng.integers(1, 3))
        for ox in (-W, 0, W):
            dr.ellipse([cx + ox - rx, cy - ry, cx + ox + rx, cy + ry], fill=(0, 0, 0, 0))
    return im


def _save_opt_jpeg(im, path, quality=88):
    """Save baseline SOF0 JPEG (no progressive), retrying without optimize if libjpeg trips."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rgb = im.convert("RGB") if im.mode != "RGB" else im
    for opt in (True, False):
        try:
            rgb.save(path, format="JPEG", quality=int(quality), optimize=opt, progressive=False, subsampling=0)
            break
        except OSError:
            continue
    return path


def _prepare_ks038_tex_cache():
    """Build KS-038-local compact texture cache (192px PBR base, 256px alpha, bright sky THA7, sand/gravel PBR).

    Frees ~0.3-0.6 MiB embedded texture budget per GLB and keeps global mapkit cache untouched."""
    global _TEX_OPT_READY
    import mapkit.core as _mk_core
    import mapkit.furniture_de as _mk_furn

    if not _TEX_OPT_READY:
        os.makedirs(_TEX_OPT_DIR, exist_ok=True)
        # Downscaled alpha cutouts from global cache (preserve crisp foliage silhouettes at 256px)
        for src_name, dst_name, max_sz in (
            ("mk_botanical_privet_leaf_mask.png", "mk_botanical_privet_leaf_mask.png", 256),
            ("furnde_v2_planter_shrub_card.png", "furnde_v2_planter_shrub_card.png", 256),
            ("mk_stvo_signs_atlas.png", "mk_stvo_signs_atlas.png", 512),
        ):
            sp = os.path.join(_BASE_TEX_CACHE, src_name)
            dp = os.path.join(_TEX_OPT_DIR, dst_name)
            if os.path.exists(sp):
                try:
                    im = Image.open(sp).convert("RGBA")
                    if max(im.size) > max_sz:
                        sc_f = max_sz / float(max(im.size))
                        im = im.resize((max(1, int(round(im.width * sc_f))), max(1, int(round(im.height * sc_f)))), Image.Resampling.LANCZOS)
                    _save_baseline_png(im, dp)
                except Exception as _exc:
                    print("[warn] opt alpha tex:", src_name, _exc)
        # Symlink small procedural furniture/surface textures (<= 40 KiB) from global cache.
        # IMPORTANT: skip mk_cycle_crossing_red_de.jpg (128 KiB, unused by KS-038) so MaterialBank
        # regenerates/uses a tiny placeholder instead of copying 128 KiB into every GLB.
        for fn in (
            "mk_galv_steel_de.jpg", "mk_red_steel_de.jpg", "mk_white_stripe_de.jpg",
            "mk_asphalt_cross_de.jpg", "mk_sign_back_de.jpg",
            "mk_bordstein_granit_de_diff.jpg", "mk_bordstein_granit_de_nor.jpg",
            "mk_bordstein_granit_de_rough.jpg",
            "mk_spandrel_panel_de.jpg", "mk_garage_door_steel_de.jpg",
            "furnde_timber.jpg", "furnde_h_pylon_sign.png", "furnde_nvv_vitrine_sign.png",
            "furnde_nvv_timetable_sign.png", "furnde_nvv_sub_sign.png", "furnde_nvv_stripe_sign.png",
            "furnde_v2_glass_bank_labels.png", "furnde_v2_glass_manifest.png",
            "furnde_v2_post_horn_sign.png", "furnde_v2_post_leerung_plate.png",
            "furnde_v2_planter_soil.jpg", "furnde_solar_cells.jpg",
            "furnde_parkschein_p_sign.png", "furnde_parkschein_screen_sign.png",
        ):
            sp = os.path.join(_BASE_TEX_CACHE, fn)
            dp = os.path.join(_TEX_OPT_DIR, fn)
            if os.path.exists(sp) and not os.path.exists(dp):
                try:
                    os.symlink(sp, dp)
                except Exception:
                    pass
        # Tiny 8x8 gray placeholder for mk_cycle_crossing_red_de.jpg (not used in KS-038; prevents
        # MaterialBank.ensure_procedural_textures from writing 128 KiB red-asphalt into the cache)
        try:
            _ph = Image.new("RGB", (8, 8), (128, 128, 128))
            _save_opt_jpeg(_ph, os.path.join(_TEX_OPT_DIR, "mk_cycle_crossing_red_de.jpg"), quality=60)
        except Exception:
            pass

        # Always write fresh custom textures: bright sky-reflective THA7 2x2 atlas
        _save_opt_jpeg(_gen_tha7_sky(192), os.path.join(_TEX_OPT_DIR, "mk_tha7_windows_dark_de.jpg"), quality=90)

        # Custom rippled golden sand / damp / wet / pebble-edge PBR textures (Cycle 7: warmer golden tone, softer fine ripples)
        for tag, rgb, ar, ag, fl, sd, pc in (
            ("sand_warm", (208, 173, 115), 0.44, 0.28, 0.75, 6101, 0.90),
            ("sand_damp", (150, 126, 86), 0.38, 0.22, 0.70, 6102, 0.80),
            ("sand_wet", (70, 62, 50), 0.42, 0.15, 0.52, 6103, 0.68),
        ):
            d_im, n_im = _gen_sand_pbr(256, rgb, ar, ag, fl, sd, pc)
            if tag == "sand_wet":
                # Cycle 8: micro specular wet-sand streaks following ripple troughs (glossy sheen highlights)
                arr_w = np.asarray(d_im).astype(np.float32)
                yy_w, xx_w = np.mgrid[0:256, 0:256].astype(np.float32)
                ph_w = 2.0 * np.pi * (5.0 * xx_w / 256.0 + 2.0 * yy_w / 256.0) + 0.55 * np.sin(
                    2.0 * np.pi * (2.0 * xx_w / 256.0 + yy_w / 256.0) + 0.7)
                st_w = (np.sin(ph_w) > 0.70).astype(np.float32) * (
                    0.55 + 0.45 * np.sin(2.0 * np.pi * (3.0 * xx_w / 256.0 - yy_w / 256.0) + 1.1) ** 2)
                arr_w = np.clip(arr_w + st_w[:, :, None] * np.array([62.0, 64.0, 66.0], dtype=np.float32), 0, 255)
                d_im = Image.fromarray(arr_w.astype(np.uint8), mode="RGB")
            _save_opt_jpeg(d_im, os.path.join(_TEX_OPT_DIR, f"{tag}_diff.jpg"), quality=86)
            # Cycle 10: 192px sand normal maps reclaim ~25 KiB of hill GLB headroom for beach furniture
            n_sm = n_im.resize((192, 192), Image.Resampling.LANCZOS)
            _save_opt_jpeg(n_sm, os.path.join(_TEX_OPT_DIR, f"{tag}_nor.jpg"), quality=88)
        d_im, n_im = _gen_sand_edge_pbr(256, 6104)
        _save_opt_jpeg(d_im, os.path.join(_TEX_OPT_DIR, "sand_edge_diff.jpg"), quality=68)
        _save_opt_jpeg(n_im.resize((192, 192), Image.Resampling.LANCZOS), os.path.join(_TEX_OPT_DIR, "sand_edge_nor.jpg"), quality=88)
        # Cycle 9: 192px gravel maps reclaim ~25 KiB of hill GLB headroom for new beach props
        d_im, n_im = _gen_gravel_pbr(192, 6201)
        _save_opt_jpeg(d_im, os.path.join(_TEX_OPT_DIR, "gravel_diff.jpg"), quality=70)
        _save_opt_jpeg(n_im, os.path.join(_TEX_OPT_DIR, "gravel_nor.jpg"), quality=68)
        _save_baseline_png(_gen_foam_mask(256, 64, 6305), os.path.join(_TEX_OPT_DIR, "foam_mask.png"))
        _TEX_OPT_READY = True

    if getattr(_mk_core, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_core.TEX_CACHE_DIR = _TEX_OPT_DIR
    if getattr(_mk_furn, "TEX_CACHE_DIR", None) != _TEX_OPT_DIR:
        _mk_furn.TEX_CACHE_DIR = _TEX_OPT_DIR
    if hasattr(_mk_furn, "_TEX_MAT_DEFS") and isinstance(_mk_furn._TEX_MAT_DEFS, dict):
        _mk_furn._TEX_MAT_DEFS.clear()
    return _TEX_OPT_DIR


# Custom KS-038 local PBR material recipes: name -> (diff_file, nor_file, roughness, metallic, spec, nor_strength)
_KS038_PBR = {
    "BeachSandWarmTexDE": ("sand_warm_diff.jpg", "sand_warm_nor.jpg", 0.94, 0.0, 0.10, 0.62),
    "BeachSandDampTexDE": ("sand_damp_diff.jpg", "sand_damp_nor.jpg", 0.68, 0.0, 0.24, 0.70),
    "BeachSandWetTexDE": ("sand_wet_diff.jpg", "sand_wet_nor.jpg", 0.16, 0.0, 0.60, 0.62),
    "BeachSandEdgeDE": ("sand_edge_diff.jpg", "sand_edge_nor.jpg", 0.93, 0.0, 0.10, 0.62),
    "TerraceGravelTexDE": ("gravel_diff.jpg", "gravel_nor.jpg", 0.90, 0.0, 0.12, 0.92),
}


def _build_ks_pbr_mat(name, diff_fn, nor_fn, roughness, metallic, spec, nor_strength):
    import bpy

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(os.path.join(_TEX_OPT_DIR, diff_fn), check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = bpy.data.images.load(os.path.join(_TEX_OPT_DIR, nor_fn), check_existing=True)
    tex_n.image.colorspace_settings.name = "Non-Color"
    nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = float(nor_strength)
    nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_ks_foam_mat(name="BeachSwashFoamDE"):
    import bpy

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.35
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.20
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.50
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(_TEX_OPT_DIR, "foam_mask.png"), check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.30
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs["Value"], bsdf.inputs["Alpha"])
    return mat

TILES = [(413, 390), (413, 391), (414, 390), (414, 391)]
BBOX = (6600.0, 7500.0, -4850.0, -4250.0)
INNER_BBOX = (6600.6, 7499.4, -4849.4, -4250.6)
ANCHOR_XZ = (7215.0, -4475.0)
SUPERSEDES = ["kassel_bugasee_fuldaaue"]

DECK_Y = 138.50   # pier deck height above Bugasee water surface
WATER_Y = 136.78  # exact Bugasee water surface elevation (lakebed 136.3-136.7 m)

GLB_NORTH = "ks038_bugasee_north_shore"
GLB_HERO = "ks038_seglerheim_hero"
GLB_SOUTH = "ks038_bugasee_south_bay"
GLB_HILL = "ks038_fuldaaue_hill"
GLB_STOPS = "ks038_fuldaaue_stops"
GLB_WALDAU = "ks038_waldau_industry"


# ==============================================================================
# Region partition (5 disjoint sub-blocks -> strictly disjoint masks)
# ==============================================================================

def block_of(wx: float, wz: float) -> int:
    if wx < 7005.0:
        return 1
    if wz > -4410.0:
        return 5 if wx < 7360.0 else 6
    if wx < 7315.5:
        return 2 if wz > -4478.7 else 3
    return 4


BLOCK_MASKS = {
    1: {"minX": 6600.5, "maxX": 7004.5, "minZ": -4849.5, "maxZ": -4250.5},
    2: {"minX": 7005.5, "maxX": 7315.0, "minZ": -4478.2, "maxZ": -4410.5},
    3: {"minX": 7005.5, "maxX": 7315.0, "minZ": -4849.5, "maxZ": -4479.2},
    4: {"minX": 7316.0, "maxX": 7499.5, "minZ": -4849.5, "maxZ": -4410.5},
    5: {"minX": 7005.5, "maxX": 7359.5, "minZ": -4409.5, "maxZ": -4250.5},
    6: {"minX": 7360.5, "maxX": 7499.5, "minZ": -4409.5, "maxZ": -4250.5},
}

# Cycle 5: 250 native tree_*_lod1 parkland/woodland canopy instances (0 GLB tris).
# All (wx, wz, species, scale) verified strictly dry (FSB gy >= block min_y, non-asphalt),
# pairwise spacing >= 7.17 m, cross-sector tree clearance >= 39 m, and clear of the beach
# cove (7358..7442, -4848.5..-4756), central Bugasee basin, sunbathing meadows, Seglerheim
# west pier/terrace view corridor, Fuldaseen stop aprons and Waldau industrial yard core.
TREES_B1 = [
    (6791.89, -4721.63, "oak", 1.10), (6784.00, -4812.00, "linden", 1.04), (6814.00, -4788.00, "birch", 0.94),
    (6835.00, -4810.00, "oak", 1.06), (6742.00, -4320.00, "linden", 0.96), (6767.00, -4790.00, "birch", 0.98),
    (6848.00, -4642.00, "linden", 1.05), (6787.00, -4744.00, "oak", 1.02), (6785.64, -4276.61, "conifer", 0.95),
    (6862.07, -4259.53, "linden", 0.93), (6778.39, -4500.39, "birch", 0.99), (6786.59, -4549.34, "linden", 0.83),
    (6910.90, -4321.91, "conifer", 0.87), (6957.26, -4273.82, "oak", 0.85), (6946.27, -4313.02, "oak", 0.99),
    (6940.40, -4301.24, "birch", 0.89), (6623.13, -4710.20, "oak", 0.98), (6722.13, -4285.49, "linden", 0.86),
    (6695.85, -4268.72, "oak", 1.10), (6809.33, -4609.58, "linden", 0.93), (6743.16, -4271.17, "oak", 0.88),
    (6947.74, -4289.46, "oak", 0.95), (6754.28, -4286.47, "birch", 0.84), (6882.93, -4271.00, "oak", 0.89),
    (6791.79, -4556.15, "birch", 1.06), (6793.94, -4259.00, "conifer", 0.84), (6925.52, -4300.70, "oak", 0.97),
    (6857.85, -4270.20, "conifer", 0.89), (6795.59, -4571.17, "linden", 1.03), (6716.89, -4320.25, "conifer", 1.01),
    (6816.82, -4279.80, "oak", 0.89), (6874.06, -4290.00, "linden", 1.05), (6790.31, -4519.00, "conifer", 0.91),
    (6812.14, -4479.00, "birch", 1.03), (6758.87, -4271.04, "linden", 0.92), (6796.09, -4274.41, "birch", 1.06),
    (6932.02, -4270.43, "linden", 0.95), (6618.70, -4760.05, "linden", 1.01), (6685.29, -4555.50, "oak", 1.08),
    (6830.85, -4289.72, "oak", 0.87), (6768.62, -4255.00, "linden", 1.02), (6971.42, -4268.12, "linden", 0.89),
    (6848.96, -4300.94, "oak", 0.85), (6887.38, -4315.17, "linden", 1.03), (6744.50, -4259.39, "birch", 1.11),
    (6909.81, -4275.47, "oak", 0.92), (6906.35, -4265.67, "linden", 0.87), (6720.97, -4333.06, "birch", 1.11),
    (6934.98, -4315.05, "conifer", 1.10), (6920.10, -4307.09, "oak", 1.09),
    # Cycle 6: 20 additional native trees along far-west dry rim (x=6603..6635) to thicken western horizon canopy
    (6607.0, -4764.0, "oak", 1.02), (6611.0, -4756.0, "linden", 0.96), (6623.0, -4750.0, "birch", 0.94),
    (6615.0, -4746.0, "oak", 1.04), (6605.0, -4746.0, "conifer", 0.92), (6621.0, -4736.0, "linden", 1.00),
    (6611.0, -4736.0, "birch", 0.98), (6619.0, -4726.0, "oak", 1.05), (6609.0, -4726.0, "linden", 0.95),
    (6617.0, -4716.0, "birch", 0.92), (6607.0, -4716.0, "oak", 1.03), (6615.0, -4706.0, "linden", 0.97),
    (6603.0, -4706.0, "conifer", 0.94), (6631.0, -4698.0, "oak", 1.01), (6623.0, -4702.0, "birch", 0.95),
    (6615.0, -4696.0, "linden", 0.99), (6605.0, -4696.0, "oak", 1.04), (6635.0, -4690.0, "conifer", 0.93),
    (6627.0, -4686.0, "birch", 0.96), (6617.0, -4686.0, "linden", 0.98),
]

TREES_B2 = [
    (7248.00, -4432.00, "linden", 1.00), (7268.00, -4454.00, "oak", 1.04), (7252.00, -4418.00, "birch", 0.96),
    (7312.00, -4442.00, "oak", 1.06), (7236.00, -4466.00, "linden", 0.95), (7268.00, -4414.00, "linden", 1.00),
    (7286.00, -4446.00, "oak", 1.02), (7221.13, -4449.37, "birch", 0.93), (7300.73, -4427.82, "oak", 0.90),
    (7262.04, -4433.34, "oak", 0.98), (7262.45, -4471.13, "oak", 0.98), (7290.57, -4470.04, "oak", 0.84),
    (7274.02, -4425.18, "linden", 0.93), (7090.78, -4417.35, "linden", 1.06), (7231.28, -4428.58, "linden", 0.99),
    (7159.57, -4428.62, "linden", 1.11), (7127.57, -4429.25, "conifer", 0.90), (7217.60, -4428.37, "conifer", 0.98),
    (7293.80, -4438.57, "oak", 0.98), (7287.56, -4429.20, "linden", 1.04), (7142.51, -4418.91, "oak", 0.88),
    (7127.06, -4416.88, "conifer", 0.99), (7107.43, -4429.25, "linden", 1.10),
]

TREES_B3 = [
    (7288.00, -4480.00, "linden", 1.00), (7282.00, -4518.00, "oak", 1.04), (7296.00, -4552.00, "linden", 0.98),
    (7312.00, -4586.00, "oak", 1.05), (7300.00, -4622.00, "birch", 0.94), (7310.00, -4708.00, "linden", 1.00),
    (7293.00, -4691.00, "oak", 1.00), (7242.00, -4550.00, "birch", 0.95), (7295.66, -4576.37, "linden", 0.88),
    (7279.85, -4653.14, "conifer", 0.91), (7211.43, -4528.88, "birch", 1.05), (7273.67, -4489.40, "linden", 0.85),
    (7279.22, -4598.39, "oak", 0.84), (7196.99, -4505.45, "oak", 1.09), (7205.24, -4545.50, "oak", 0.97),
    (7237.46, -4617.07, "birch", 1.04), (7309.91, -4697.49, "birch", 0.87), (7259.14, -4484.51, "conifer", 1.05),
    (7228.10, -4586.33, "oak", 0.89), (7217.30, -4494.37, "oak", 0.95), (7257.56, -4649.96, "linden", 0.86),
    (7300.34, -4486.88, "conifer", 0.95), (7308.45, -4653.80, "oak", 0.94), (7303.63, -4702.48, "oak", 1.11),
    (7279.81, -4664.53, "oak", 0.95), (7292.23, -4676.82, "linden", 1.11), (7256.76, -4587.06, "oak", 1.00),
    (7262.72, -4494.90, "oak", 1.11), (7310.96, -4526.26, "birch", 0.84), (7209.72, -4493.68, "linden", 1.04),
    (7268.91, -4578.15, "linden", 1.03), (7269.03, -4606.09, "birch", 0.96), (7196.82, -4525.45, "birch", 0.96),
    (7262.66, -4609.38, "conifer", 1.06), (7304.23, -4581.64, "conifer", 0.88), (7237.24, -4488.13, "oak", 0.96),
]

TREES_B4 = [
    (7338.00, -4502.00, "linden", 1.00), (7352.00, -4538.00, "oak", 1.06), (7366.00, -4552.00, "birch", 0.96),
    (7340.00, -4612.00, "oak", 1.04), (7362.00, -4632.00, "linden", 0.99), (7388.00, -4632.00, "birch", 0.95),
    (7412.00, -4572.00, "oak", 1.06), (7424.00, -4618.00, "linden", 1.02), (7438.00, -4660.00, "oak", 1.05),
    (7410.00, -4702.00, "birch", 0.97), (7428.00, -4746.00, "linden", 1.00), (7438.00, -4782.00, "oak", 1.04),
    (7460.00, -4466.00, "oak", 1.06), (7394.00, -4542.00, "linden", 1.00), (7404.00, -4674.00, "oak", 1.02),
    (7382.00, -4728.00, "birch", 0.95), (7440.00, -4560.00, "linden", 1.00), (7460.00, -4622.00, "oak", 1.04),
    (7332.00, -4486.00, "linden", 0.98), (7318.00, -4468.00, "oak", 1.02), (7322.00, -4652.00, "birch", 0.95),
    (7342.00, -4692.00, "linden", 1.00), (7369.00, -4731.00, "oak", 1.03), (7346.00, -4638.00, "conifer", 1.00),
    (7479.52, -4633.96, "birch", 0.84), (7474.85, -4769.56, "linden", 0.92), (7479.13, -4671.65, "conifer", 1.03),
    (7428.47, -4514.57, "linden", 0.89), (7390.66, -4603.78, "oak", 1.09), (7348.18, -4607.73, "conifer", 0.83),
    (7389.5, -4746.5, "birch", 1.02), (7361.35, -4519.40, "oak", 0.92), (7393.08, -4642.82, "birch", 0.88),
    (7324.38, -4559.44, "birch", 1.09), (7459.89, -4723.86, "birch", 1.01), (7486.34, -4616.91, "oak", 0.88),
    (7486.36, -4717.03, "birch", 0.85), (7443.14, -4612.32, "oak", 1.02), (7427.99, -4588.29, "conifer", 0.93),
    (7472.91, -4845.50, "oak", 0.90), (7426.33, -4597.04, "linden", 0.92), (7354.21, -4510.50, "oak", 1.09),
    (7351.26, -4706.79, "oak", 0.89), (7491.03, -4606.44, "linden", 0.93), (7460.61, -4531.41, "linden", 0.86),
    (7479.76, -4488.52, "conifer", 1.05), (7368.87, -4628.05, "oak", 0.86), (7470.17, -4822.31, "oak", 0.96),
    (7349.34, -4623.23, "linden", 0.83), (7457.24, -4835.38, "oak", 0.88), (7474.52, -4536.54, "linden", 1.04),
    (7467.84, -4736.36, "oak", 0.91), (7462.61, -4650.11, "birch", 1.10), (7444.89, -4593.77, "oak", 0.84),
    (7464.04, -4806.40, "linden", 0.89), (7484.92, -4627.08, "oak", 1.01), (7412.06, -4608.19, "linden", 0.89),
    (7449.61, -4472.35, "linden", 1.09), (7464.19, -4759.03, "birch", 0.89), (7325.32, -4627.16, "conifer", 0.92),
    (7474.27, -4686.95, "birch", 1.05), (7330.24, -4478.25, "oak", 1.01), (7478.00, -4478.26, "linden", 1.04),
    (7407.61, -4540.67, "oak", 0.92), (7491.20, -4728.59, "linden", 0.83), (7493.92, -4655.96, "oak", 0.88),
    (7335.80, -4493.07, "oak", 1.07), (7442.49, -4576.42, "conifer", 0.94), (7365.25, -4715.60, "conifer", 1.09),
    (7474.20, -4790.53, "linden", 0.93), (7467.95, -4795.98, "oak", 1.05), (7402.58, -4707.55, "conifer", 1.10),
    (7479.14, -4523.95, "linden", 0.93), (7452.78, -4503.03, "oak", 1.09), (7432.56, -4614.12, "birch", 0.96),
    (7381.92, -4621.82, "linden", 0.88), (7386.03, -4524.11, "oak", 0.97), (7483.26, -4789.95, "oak", 0.91),
    (7391.32, -4729.15, "linden", 0.89), (7468.62, -4588.72, "conifer", 0.87), (7386.56, -4514.70, "birch", 1.05),
    (7387.34, -4575.09, "birch", 0.90), (7465.30, -4544.57, "linden", 0.83), (7457.22, -4559.96, "linden", 0.98),
    (7476.21, -4722.55, "birch", 0.93), (7442.14, -4633.96, "oak", 1.10), (7408.0, -4743.5, "birch", 1.06),
    (7390.12, -4504.01, "birch", 0.84), (7324.29, -4571.08, "oak", 1.05), (7447.53, -4486.97, "birch", 1.09),
    (7478.10, -4591.96, "birch", 0.96), (7333.27, -4619.26, "linden", 0.94),
    # Cycle 6: 4 extra grassy-perimeter cove framing trees (replace the 2 trees formerly on the sand)
    (7423.5, -4842.5, "oak", 1.02), (7432.5, -4832.5, "birch", 0.96),
    (7429.5, -4761.5, "linden", 1.00), (7419.0, -4754.0, "oak", 1.04),
]

TREES_B5 = [
    (7336.00, -4342.00, "linden", 1.00), (7232.00, -4342.00, "linden", 0.98), (7260.00, -4310.00, "oak", 1.04),
    (7284.00, -4282.00, "linden", 0.98), (7350.00, -4260.00, "oak", 1.04), (7337.00, -4286.00, "birch", 0.95),
    (7246.00, -4384.00, "linden", 1.00), (7331.50, -4401.00, "birch", 0.92), (7333.20, -4391.40, "linden", 0.96),
    (7327.60, -4386.40, "linden", 0.92), (7313.80, -4400.60, "oak", 0.98), (7310.60, -4356.60, "linden", 0.94),
    (7291.50, -4344.50, "birch", 0.92), (7290.20, -4358.20, "linden", 0.94), (7303.00, -4342.00, "birch", 0.92),
    (7241.41, -4293.75, "linden", 0.91), (7253.20, -4304.78, "linden", 0.86), (7246.66, -4349.90, "birch", 0.93),
    (7108.42, -4343.01, "linden", 1.08), (7279.92, -4359.79, "linden", 1.01), (7128.20, -4265.59, "conifer", 0.93),
    (7194.67, -4351.38, "conifer", 1.10), (7018.37, -4266.59, "oak", 1.01), (7071.51, -4254.78, "birch", 0.89),
    (7138.91, -4349.83, "oak", 0.99), (7248.89, -4289.04, "birch", 0.94), (7211.69, -4366.20, "conifer", 0.95),
    (7320.44, -4324.31, "oak", 0.87), (7097.94, -4370.07, "linden", 0.85), (7289.34, -4319.97, "oak", 0.88),
    (7214.39, -4286.83, "oak", 0.90), (7168.33, -4354.70, "linden", 0.91), (7023.50, -4257.00, "oak", 1.10),
    (7191.16, -4266.51, "birch", 0.98), (7157.45, -4263.01, "linden", 1.12),
]

TREES_B6 = [
    (7490.00, -4352.00, "birch", 0.98), (7486.00, -4324.00, "oak", 1.04), (7452.00, -4372.00, "linden", 0.98),
    (7392.00, -4312.00, "oak", 1.02), (7482.00, -4258.00, "birch", 0.95), (7460.00, -4258.00, "linden", 0.96),
    (7374.00, -4282.00, "linden", 0.95), (7436.00, -4344.00, "oak", 1.02), (7364.23, -4256.96, "oak", 0.98),
    (7471.20, -4255.29, "birch", 0.90), (7369.09, -4400.03, "birch", 1.04), (7493.52, -4301.95, "birch", 1.03),
    (7492.07, -4364.10, "oak", 1.06), (7441.12, -4256.09, "conifer", 0.96),
]


# ==============================================================================
# Custom materials & sign textures
# ==============================================================================

SIGN_MAP = {
    "SignSeglerheimDE": "ShopSign_ks038_seglerheim",
    "SignPlaqueBugaseeDE": "ShopSign_ks038_plaque_bugasee",
    "SignFuldaaueDE": "ShopSign_ks038_fuldaaue",
    "SignTimetableDE": "ShopSign_ks038_timetable",
    "SignRouteBladeDE": "ShopSign_ks038_route_blade",
    "SignHillMapDE": "ShopSign_ks038_hillmap",
    # Cycle 5: SE Sandstrand / DLRG / Strandbar / Seglerheim gastronomy signs
    "SignDlrgDE": "ShopSign_ks038_dlrg",
    "SignStrandbarDE": "ShopSign_ks038_strandbar",
    "SignBeachRulesDE": "ShopSign_ks038_beach_rules",
    "SignPierBooteDE": "ShopSign_ks038_pier_boote",
    "SignMenuDE": "ShopSign_ks038_menu",
    "SignSeglerheimMenuDE": "ShopSign_ks038_seglerheim_menu",
    # Cycle 6: colorful Strandbar chalkboard specials easel
    "SignChalkboardDE": "ShopSign_ks038_chalkboard",
    # Cycle 7: Strandbar side fascia sign facing the approach path
    "SignStrandbarSideDE": "ShopSign_ks038_strandbar_side",
}


def rmat(name: str) -> str:
    return SIGN_MAP.get(name, name)


def make_sign_tex(scene, name: str, text: str, bg_rgb, fg_rgb, sub_text=None, sub_rgb=None, w=512, h=128):
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    im = Image.new("RGB", (w, h), bg_rgb)
    dr = ImageDraw.Draw(im)
    dr.rectangle([3, 3, w - 4, h - 4], outline=fg_rgb, width=4)
    hs = float(h) / 128.0
    if sub_text:
        box_h = int(h * 0.64)
        base_fs = 94 if len(text) <= 12 else (78 if len(text) <= 18 else 64)
        fsize = max(20, int(round(base_fs * hs)))
        while fsize > 18:
            f_try = _load_font(fsize)
            bb = dr.textbbox((0, 0), text, font=f_try)
            if bb[2] - bb[0] <= w - 26:
                break
            fsize -= 2
        _draw_centered(dr, (12, 4, w - 12, box_h), text, f_try, fg_rgb)
        fs2 = max(14, int(round(38 * hs)))
        while fs2 > 12:
            f2 = _load_font(fs2)
            bb2 = dr.textbbox((0, 0), sub_text, font=f2)
            if bb2[2] - bb2[0] <= w - 24:
                break
            fs2 -= 1
        _draw_centered(dr, (12, box_h - 2, w - 12, h - 6), sub_text, f2, sub_rgb or fg_rgb)
    else:
        base_fs = 94 if len(text) <= 12 else (78 if len(text) <= 18 else 60)
        fsize = max(20, int(round(base_fs * hs)))
        while fsize > 18:
            f_try = _load_font(fsize)
            bb = dr.textbbox((0, 0), text, font=f_try)
            if bb[2] - bb[0] <= w - 24:
                break
            fsize -= 2
        _draw_centered(dr, (12, 6, w - 12, h - 8), text, f_try, fg_rgb)
    _save_baseline_jpeg(im, path, quality=84)
    return full


def make_chalkboard_tex(scene, name: str = "SignChalkboardDE", w: int = 320, h: int = 420):
    """Cycle 6: Colorful Strandbar chalkboard daily specials easel poster (baseline SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    rng = random.Random(441)
    im = Image.new("RGB", (w, h), (116, 74, 36))
    dr = ImageDraw.Draw(im)
    # Slate board with soft chalk-dust smudges
    dr.rectangle([10, 10, w - 11, h - 11], fill=(24, 36, 32))
    for _ in range(85):
        cx = rng.randint(16, w - 16)
        cy = rng.randint(16, h - 16)
        rx = rng.randint(8, 36)
        ry = rng.randint(6, 22)
        col = (32 + rng.randint(0, 16), 46 + rng.randint(0, 18), 42 + rng.randint(0, 14))
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    dr.rectangle([14, 14, w - 15, h - 15], outline=(214, 202, 172), width=2)
    # Bright chalk header
    _draw_centered(dr, (16, 22, w - 16, 78), "HEUTE", _load_font(46), (252, 224, 92))
    _draw_centered(dr, (16, 76, w - 16, 114), "IM STRANDBAR", _load_font(24), (124, 232, 224))
    for x in range(26, w - 26, 8):
        yy_ = 124 + int(3 * math.sin(x * 0.14))
        dr.ellipse([x - 2, yy_ - 2, x + 2, yy_ + 2], fill=(248, 150, 176))
    items = [
        ("FISCHBROETCHEN", "3,50", (250, 244, 224)),
        ("EISBECHER BUGASEE", "2,80", (252, 224, 92)),
        ("APFELSCHORLE", "2,50", (124, 232, 224)),
        ("ALSTER / COLA", "3,00", (248, 150, 176)),
        ("KAFFEE TO GO", "2,20", (250, 244, 224)),
        ("SEKT SUNSET", "4,50", (252, 190, 96)),
    ]
    fi = _load_font(19)
    for i, (nm, pr, col) in enumerate(items):
        yy = 142 + i * 38
        dr.text((26, yy), nm, fill=col, font=fi)
        dr.text((w - 76, yy), pr, fill=col, font=fi)
        dr.line([(24, yy + 29), (w - 24, yy + 29)], fill=(72, 92, 84), width=1)
    _draw_centered(dr, (16, 368, w - 16, 404), "KALT GETRAENKE - SONNE - SEE", _load_font(15), (252, 224, 92))
    # Cycle 12: downscale chalkboard to 272x357 to fund planter blooms within 2.08 MiB hill GLB
    im = im.resize((272, 357), Image.Resampling.LANCZOS)
    _save_baseline_jpeg(im, path, quality=74)
    return full


def make_timetable_tex(scene, name: str = "SignTimetableDE"):
    """Cycle 3: Crisp NVV Fuldaseen bus-stop timetable poster (baseline SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 320, 420
    im = Image.new("RGB", (w, h), (242, 244, 240))
    dr = ImageDraw.Draw(im)
    # Dark green NVV header band
    dr.rectangle([0, 0, w, 74], fill=(18, 82, 50))
    dr.rectangle([0, 74, w, 84], fill=(232, 190, 36))
    _draw_centered(dr, (6, 6, w - 6, 48), "FULDASEEN", _load_font(36), (248, 250, 246))
    _draw_centered(dr, (6, 44, w - 6, 74), "NVV LINIEN 10 / 16", _load_font(18), (248, 224, 112))
    # Route strip
    dr.rectangle([12, 94, w - 12, 134], fill=(224, 232, 224), outline=(18, 82, 50), width=2)
    _draw_centered(dr, (16, 98, w - 16, 132), "KASSEL WALDAU - BUGASEE", _load_font(17), (24, 42, 32))
    # Timetable rows
    rows = [
        ("05", "38  58"), ("06", "18  38  58"), ("07", "08  18  28  48"),
        ("08", "08  28  48"), ("09", "08  28  48"), ("10", "08  28  48"),
        ("11", "08  28  48"), ("12", "08  28  48"), ("13", "08  28  48"),
        ("14", "08  28  48"), ("15", "08  28  48"), ("16", "08  28  48"),
        ("17", "08  18  38  58"), ("18", "18  38  58"), ("19", "18  38  58"),
    ]
    f_row = _load_font(19)
    f_hr = _load_font(17)
    y0 = 146
    rh = 16
    for i, (hh, mins) in enumerate(rows):
        yy = y0 + i * rh
        if i % 2 == 0:
            dr.rectangle([16, yy, w - 16, yy + rh - 1], fill=(232, 236, 230))
        dr.text((22, yy), hh, fill=(18, 82, 50), font=f_hr)
        dr.text((60, yy), mins, fill=(26, 30, 28), font=f_row)
    # Footer note + border
    dr.rectangle([16, h - 54, w - 16, h - 14], outline=(18, 82, 50), width=2)
    _draw_centered(dr, (20, h - 52, w - 20, h - 16), "TAEGLICH 05:00 - 20:00", _load_font(17), (26, 38, 30))
    dr.rectangle([2, 2, w - 3, h - 3], outline=(24, 32, 28), width=3)
    _save_baseline_jpeg(im, path, quality=90)
    return full


def make_route_blade_tex(scene, name: str = "SignRouteBladeDE"):
    """Cycle 4: Crisp NVV route-number header blade for Fuldaseen timetable vitrines (SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 384, 96
    im = Image.new("RGB", (w, h), (16, 74, 46))
    dr = ImageDraw.Draw(im)
    # Outer white/yellow frame
    dr.rectangle([2, 2, w - 3, h - 3], outline=(244, 246, 240), width=3)
    # Left yellow NVV badge
    dr.rectangle([8, 12, 86, h - 13], fill=(236, 190, 34))
    _draw_centered(dr, (8, 12, 86, h - 13), "NVV", _load_font(34), (14, 48, 32))
    # Route numbers large in white center
    _draw_centered(dr, (90, 6, 288, 58), "10 | 16", _load_font(48), (248, 250, 246))
    _draw_centered(dr, (90, 54, 288, 86), "BUSLINIEN", _load_font(19), (236, 198, 82))
    # Right stop name
    dr.line([(288, 12), (288, h - 12)], fill=(244, 246, 240), width=2)
    _draw_centered(dr, (290, 8, w - 8, 56), "FULDASEEN", _load_font(20), (248, 250, 246))
    _draw_centered(dr, (290, 52, w - 8, 86), "WALDAU", _load_font(19), (236, 198, 82))
    _save_baseline_jpeg(im, path, quality=92)
    return full


def make_hillmap_tex(scene, name: str = "SignHillMapDE"):
    """Cycle 4: Trailside park map & interpretive panel for East Fuldaaue hill stair landing."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 512, 360
    im = Image.new("RGB", (w, h), (236, 234, 214))
    dr = ImageDraw.Draw(im)
    # Top dark green title banner
    dr.rectangle([0, 0, w, 58], fill=(18, 74, 44))
    dr.rectangle([0, 58, w, 64], fill=(228, 190, 40))
    _draw_centered(dr, (10, 4, w - 10, 36), "FULDAAUE AUSSICHTSPUNKT", _load_font(28), (248, 250, 244))
    _draw_centered(dr, (10, 32, w - 10, 56), "WANDERWEG & PARKKARTE - WALDAU", _load_font(17), (232, 204, 112))
    # Water body (Bugasee) on left side
    dr.polygon([(34, 138), (96, 118), (140, 142), (132, 206), (86, 232), (42, 198)], fill=(122, 174, 206), outline=(52, 104, 138))
    dr.line([(34, 138), (96, 118), (140, 142), (132, 206), (86, 232), (42, 198), (34, 138)], fill=(52, 104, 138), width=2)
    _draw_centered(dr, (46, 156, 124, 196), "BUGASEE", _load_font(18), (18, 58, 86))
    # Park green zones and hill contours
    dr.ellipse([240, 104, 430, 286], fill=(190, 214, 166), outline=(110, 148, 96), width=2)
    for rr, col in ((84, (128, 160, 108)), (64, (116, 148, 96)), (44, (104, 136, 86)), (24, (92, 124, 76))):
        dr.ellipse([338 - rr, 196 - rr, 338 + rr, 196 + rr], outline=col, width=2)
    # Secondary woodland patches
    for cx, cy, rx, ry in ((176, 104, 34, 22), (420, 116, 32, 20), (188, 272, 42, 20), (452, 258, 34, 26), (294, 294, 38, 16)):
        dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(156, 192, 136), outline=(98, 136, 86), width=1)
    # Park paths (light cream)
    paths = [
        [(20, 292), (128, 264), (236, 252), (318, 256), (420, 278), (492, 262)],
        [(150, 70), (186, 152), (242, 222), (310, 240), (380, 228)],
        [(242, 222), (250, 166), (318, 142), (396, 158), (452, 216)],
    ]
    for pts in paths:
        dr.line(pts, fill=(226, 214, 180), width=7)
        dr.line(pts, fill=(150, 128, 96), width=2)
    # Highlighted viewpoint trail (red dashed)
    trail = [(118, 268), (188, 252), (258, 258), (306, 244), (338, 204)]
    for i in range(len(trail) - 1):
        x0, y0 = trail[i]; x1, y1 = trail[i + 1]
        steps = 5
        for s in range(steps):
            if s % 2 == 0:
                dr.line([(x0 + (x1 - x0) * s / steps, y0 + (y1 - y0) * s / steps),
                         (x0 + (x1 - x0) * (s + 1) / steps, y0 + (y1 - y0) * (s + 1) / steps)],
                        fill=(184, 44, 32), width=4)
    # Standort (You are here) red dot + label near trailhead
    dr.ellipse([106, 256, 130, 280], fill=(196, 34, 26), outline=(252, 250, 244), width=3)
    dr.rectangle([28, 284, 150, 310], fill=(252, 250, 244), outline=(24, 60, 38), width=2)
    _draw_centered(dr, (30, 286, 148, 308), "STANDORT", _load_font(16), (176, 34, 24))
    # Ausichtspunkt star near summit
    dr.ellipse([330, 196, 346, 212], fill=(228, 188, 36), outline=(84, 34, 12), width=2)
    dr.rectangle([352, 180, 452, 204], fill=(252, 250, 244), outline=(24, 60, 38), width=2)
    _draw_centered(dr, (354, 181, 450, 203), "AUSSICHT 155 m", _load_font(14), (22, 48, 30))
    # Compass rose top-right of map field
    dr.ellipse([450, 74, 496, 120], outline=(22, 48, 30), width=2)
    dr.polygon([(473, 76), (481, 104), (473, 98), (465, 104)], fill=(184, 44, 32))
    _draw_centered(dr, (450, 96, 496, 120), "N", _load_font(16), (22, 48, 30))
    # Bottom legend strip
    dr.rectangle([0, 316, w, h], fill=(24, 68, 44))
    dr.rectangle([0, 316, w, 320], fill=(228, 190, 40))
    _draw_centered(dr, (12, 322, 250, 354), "PARKWEG / WANDERPFAD / AUSSICHT", _load_font(16), (242, 244, 236))
    _draw_centered(dr, (260, 322, w - 12, 354), "FULDA-RADWEG  1.2 km  |  SEGLERHEIM  650 m", _load_font(15), (232, 204, 112))
    im = im.resize((432, 304), Image.Resampling.LANCZOS)
    _save_baseline_jpeg(im, path, quality=78)
    return full


def make_beach_rules_tex(scene, name: str = "SignBeachRulesDE"):
    """Cycle 5: Strandbad Bugasee / DLRG safety rules & beach map board (SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 448, 320
    im = Image.new("RGB", (w, h), (244, 242, 228))
    dr = ImageDraw.Draw(im)
    # Header red/white DLRG-style warning banner
    dr.rectangle([0, 0, w, 64], fill=(184, 36, 28))
    dr.rectangle([0, 64, w, 71], fill=(236, 196, 36))
    _draw_centered(dr, (12, 4, 170, 62), "DLRG", _load_font(46), (250, 250, 246))
    _draw_centered(dr, (176, 6, w - 10, 42), "STRANDBAD BUGASEE", _load_font(27), (250, 250, 246))
    _draw_centered(dr, (176, 38, w - 10, 62), "WASSERRETTUNG WALDAU", _load_font(17), (246, 222, 118))
    # Left pictogram panel: red/yellow flag + swimmer symbol
    dr.rectangle([16, 88, 164, 172], fill=(196, 40, 30), outline=(32, 34, 32), width=3)
    dr.rectangle([16, 164, 164, 182], fill=(238, 196, 36))
    _draw_centered(dr, (20, 96, 160, 156), "BEWACHT", _load_font(30), (250, 248, 242))
    _draw_centered(dr, (20, 144, 160, 168), "BADESTELLE", _load_font(18), (250, 248, 242))
    _draw_centered(dr, (16, 190, 164, 224), "BADEZEITEN 09-19 UHR", _load_font(15), (28, 44, 34))
    _draw_centered(dr, (16, 220, 164, 252), "AUFSICHT DLRG ORTSGRUPPE", _load_font(13), (72, 86, 76))
    # Right rules text block
    rules = [
        "1. Kinder nur in Begleitung Erwachsener",
        "2. Sprung vom Steg & Klippenbereich verboten",
        "3. Glasflaschen & Grillen am Sandstrand untersagt",
        "4. Hunde an der Leine - Freilaufzone Beachvolleyball",
        "5. Rettungsring & Notruf 112 an der Lifeguard-Station",
        "6. Seglerheim Bootssteg - nur fuer Mitglieder",
    ]
    fr = _load_font(16)
    for i, line in enumerate(rules):
        yy = 92 + i * 27
        dr.rectangle([176, yy + 2, 186, yy + 12], fill=(184, 36, 28))
        dr.text((194, yy - 2), line, fill=(24, 34, 28), font=fr)
    # Bottom sand/sun zone strip
    dr.rectangle([0, 268, w, h], fill=(26, 78, 52))
    _draw_centered(dr, (12, 274, w - 12, 310), "SANDFLÄCHE 55 m  |  BEACHVOLLEYBALL  |  STRANDBAR KIOSK", _load_font(17), (246, 248, 236))
    dr.rectangle([2, 2, w - 3, h - 3], outline=(28, 36, 32), width=3)
    # Cycle 12: resize to 376x268 to reclaim ~4 KiB of hill GLB headroom for planter blooms
    im = im.resize((376, 268), Image.Resampling.LANCZOS)
    _save_baseline_jpeg(im, path, quality=74)
    return full


def make_strandbar_menu_tex(scene, name: str = "SignMenuDE"):
    """Cycle 5: Lakeside Strandbar / Kiosk menu & opening hours board (SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 256, 320
    im = Image.new("RGB", (w, h), (24, 30, 32))
    dr = ImageDraw.Draw(im)
    dr.rectangle([6, 6, w - 7, h - 7], outline=(236, 198, 74), width=3)
    dr.rectangle([6, 6, w - 7, 68], fill=(18, 68, 46))
    _draw_centered(dr, (10, 8, w - 10, 40), "STRANDBAR", _load_font(34), (246, 240, 206))
    _draw_centered(dr, (10, 38, w - 10, 66), "BUGASEE KIOSK", _load_font(20), (236, 198, 74))
    items = [
        ("FISCHBROETCHEN", "3,50"),
        ("BRATWURST IM BROETCHEN", "4,00"),
        ("POMMES MIT MAYO", "3,20"),
        ("FRISCHES EIS SORTE", "1,80"),
        ("COLA / APFELSCHORLE", "2,50"),
        ("ISOTONISCHES SPORTGETR.", "2,80"),
        ("KAFFEE TO GO", "2,20"),
        ("BIER VOM FASS 0,4 L", "4,50"),
    ]
    fi = _load_font(15)
    for i, (nm, pr) in enumerate(items):
        yy = 82 + i * 26
        dr.text((16, yy), nm, fill=(240, 234, 204), font=fi)
        dr.text((w - 52, yy), pr, fill=(238, 198, 84), font=fi)
        dr.line([(14, yy + 21), (w - 14, yy + 21)], fill=(64, 74, 68), width=1)
    _draw_centered(dr, (12, 282, w - 12, 312), "TÄGLICH 09:00 - 20:00", _load_font(18), (246, 240, 206))
    # Cycle 12: downscale Strandbar menu board to 224x280 for hill GLB headroom
    im = im.resize((224, 280), Image.Resampling.LANCZOS)
    _save_baseline_jpeg(im, path, quality=74)
    return full


def make_seglerheim_menu_tex(scene, name: str = "SignSeglerheimMenuDE"):
    """Cycle 5: Seglerheim lakeside restaurant A-frame daily menu board (SOF0 JPEG)."""
    full = rmat(name)
    path = os.path.join(scene.mat_bank.cache_dir, f"{full}.jpg")
    scene.mat_bank._proc_files[full] = path
    w, h = 256, 320
    im = Image.new("RGB", (w, h), (28, 48, 66))
    dr = ImageDraw.Draw(im)
    dr.rectangle([6, 6, w - 7, h - 7], outline=(236, 206, 122), width=3)
    dr.rectangle([6, 6, w - 7, 72], fill=(18, 44, 68))
    _draw_centered(dr, (10, 10, w - 10, 42), "TAGESKARTE", _load_font(30), (248, 244, 226))
    _draw_centered(dr, (10, 40, w - 10, 70), "KASSEL PALAST TERRASSE", _load_font(17), (236, 200, 108))
    items = [
        ("FULDA-FORSTELLE", "0,4 L  4,80"),
        ("APFELWEIN SCHORLE", "0,4 L  4,20"),
        ("FRISCHER SEE-RIESLING", "0,2 L  5,50"),
        ("FLAMMKUCHEN KLASSIK", "8,90"),
        ("FISCHSUPPE NORDHESS.", "6,80"),
        ("KAFFEE & HAUSKUCHEN", "5,20"),
        ("EISBECHER BUGASEE", "4,50"),
    ]
    fi = _load_font(15)
    for i, (nm, pr) in enumerate(items):
        yy = 86 + i * 26
        dr.text((16, yy), nm, fill=(242, 238, 214), font=fi)
        dr.text((w - 76, yy), pr, fill=(238, 204, 112), font=fi)
        dr.line([(14, yy + 21), (w - 14, yy + 21)], fill=(76, 96, 114), width=1)
    _draw_centered(dr, (12, 282, w - 12, 312), "TERRASSE TAEGLICH 11:00 - 21:00", _load_font(16), (246, 242, 216))
    im = im.resize((208, 260), Image.Resampling.LANCZOS)
    _save_baseline_jpeg(im, path, quality=76)
    return full


def register_custom_materials(scene):
    mb = scene.mat_bank
    mb.register_solid_mat("TimberDeckDE", (0.42, 0.30, 0.18), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("TimberDarkDE", (0.16, 0.12, 0.08), roughness=0.88, metallic=0.0, spec=0.12)
    mb.register_solid_mat("TimberRailDE", (0.52, 0.39, 0.24), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("PierConcreteDE", (0.48, 0.47, 0.44), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("PavilionRoofDE", (0.16, 0.20, 0.19), roughness=0.55, metallic=0.25, spec=0.32)
    mb.register_solid_mat("PavilionWoodDE", (0.36, 0.23, 0.13), roughness=0.82, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PlaqueMetalDE", (0.14, 0.17, 0.18), roughness=0.45, metallic=0.55, spec=0.38)
    mb.register_solid_mat("SailingHullWhiteDE", (0.86, 0.87, 0.84), roughness=0.45, metallic=0.05, spec=0.35)
    mb.register_solid_mat("SailingCanvasBlueDE", (0.12, 0.28, 0.48), roughness=0.78, metallic=0.0, spec=0.20)
    # Cycle 2 additions
    mb.register_solid_mat("BoatHullRedDE", (0.48, 0.10, 0.08), roughness=0.58, metallic=0.02, spec=0.26)
    mb.register_solid_mat("SailCreamDE", (0.88, 0.84, 0.72), roughness=0.86, metallic=0.0, spec=0.14)
    mb.register_solid_mat("BuoyOrangeDE", (0.88, 0.26, 0.04), roughness=0.42, metallic=0.02, spec=0.34)
    mb.register_solid_mat("MetalCladBlueGreyDE", (0.30, 0.37, 0.43), roughness=0.50, metallic=0.45, spec=0.36)
    mb.register_solid_mat("MetalCladLightDE", (0.66, 0.69, 0.71), roughness=0.46, metallic=0.50, spec=0.38)
    mb.register_solid_mat("SkylightGlassDE", (0.14, 0.21, 0.26), roughness=0.16, metallic=0.10, spec=0.55)
    mb.register_solid_mat("DockDoorDE", (0.24, 0.27, 0.30), roughness=0.55, metallic=0.30, spec=0.30)
    mb.register_solid_mat("ParasolCreamDE", (0.88, 0.84, 0.72), roughness=0.82, metallic=0.0, spec=0.16)
    mb.register_solid_mat("TrailGreenDE", (0.12, 0.38, 0.20), roughness=0.60, metallic=0.0, spec=0.22)
    mb.register_solid_mat("YardConcreteDE", (0.53, 0.52, 0.49), roughness=0.88, metallic=0.0, spec=0.14)
    mb.register_solid_mat("VerandaFloorDE", (0.52, 0.36, 0.21), roughness=0.72, metallic=0.0, spec=0.22)
    # Cycle 3 additions: varied boat hulls/trims/tarps, containers, HVAC, tactile paving
    mb.register_solid_mat("BoatHullCreamDE", (0.84, 0.80, 0.66), roughness=0.48, metallic=0.04, spec=0.32)
    mb.register_solid_mat("BoatHullNavyDE", (0.10, 0.18, 0.32), roughness=0.48, metallic=0.04, spec=0.32)
    mb.register_solid_mat("BoatHullGreenDE", (0.16, 0.34, 0.20), roughness=0.50, metallic=0.04, spec=0.30)
    mb.register_solid_mat("BoatTrimBlueDE", (0.12, 0.26, 0.46), roughness=0.52, metallic=0.05, spec=0.30)
    mb.register_solid_mat("BoatTrimYellowDE", (0.82, 0.62, 0.14), roughness=0.54, metallic=0.04, spec=0.28)
    mb.register_solid_mat("BoatTrimRedDE", (0.52, 0.12, 0.10), roughness=0.54, metallic=0.04, spec=0.28)
    mb.register_solid_mat("BoatTrimGreenDE", (0.14, 0.38, 0.20), roughness=0.54, metallic=0.04, spec=0.28)
    mb.register_solid_mat("TarpYellowDE", (0.80, 0.58, 0.10), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("TarpGreenDE", (0.16, 0.36, 0.24), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("TarpOrangeDE", (0.78, 0.32, 0.08), roughness=0.78, metallic=0.0, spec=0.20)
    mb.register_solid_mat("SailCanvasRedDE", (0.56, 0.14, 0.10), roughness=0.80, metallic=0.0, spec=0.18)
    mb.register_solid_mat("ContainerBlueDE", (0.12, 0.24, 0.38), roughness=0.58, metallic=0.22, spec=0.28)
    mb.register_solid_mat("ContainerRustDE", (0.44, 0.16, 0.10), roughness=0.66, metallic=0.15, spec=0.24)
    mb.register_solid_mat("ContainerGreenDE", (0.14, 0.28, 0.18), roughness=0.62, metallic=0.15, spec=0.24)
    mb.register_solid_mat("ContainerOchreDE", (0.56, 0.40, 0.12), roughness=0.62, metallic=0.15, spec=0.24)
    mb.register_solid_mat("HVACUnitDE", (0.56, 0.58, 0.60), roughness=0.52, metallic=0.42, spec=0.34)
    mb.register_solid_mat("TactilePavingDE", (0.68, 0.63, 0.46), roughness=0.86, metallic=0.0, spec=0.14)
    # Cycle 4 additions: painted bay lines / hatch markings, mooring rope
    mb.register_solid_mat("PaintLineWhiteDE", (0.80, 0.80, 0.76), roughness=0.72, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PaintLineYellowDE", (0.74, 0.55, 0.10), roughness=0.70, metallic=0.0, spec=0.18)
    mb.register_solid_mat("PaintHatchBlueDE", (0.14, 0.30, 0.50), roughness=0.68, metallic=0.0, spec=0.20)
    mb.register_solid_mat("MooringRopeDE", (0.56, 0.48, 0.34), roughness=0.90, metallic=0.0, spec=0.10)
    # Cycle 5 additions: natural beach sand, shoreline boulders, driftwood, DLRG red/yellow, strandbar timber, nav lights
    mb.register_solid_mat("BeachSandWarmDE", (0.78, 0.68, 0.46), roughness=0.92, metallic=0.0, spec=0.10)
    mb.register_solid_mat("BeachSandWetDE", (0.54, 0.46, 0.30), roughness=0.62, metallic=0.0, spec=0.24)
    # Cycle 9: bright warm golden sandcastle sand mat (high albedo so shaded faces facing the south-looking
    # beach camera still read as sunlit golden sand sculptures, not dark silhouettes)
    mb.register_solid_mat("SandCastleDE", (0.88, 0.63, 0.33), roughness=0.92, metallic=0.0, spec=0.10)
    # Cycle 10/11: striped sun-lounger canvas cushions (vivid sun-bleached teal, coral & cream)
    mb.register_solid_mat("LoungeCoralDE", (0.92, 0.36, 0.22), roughness=0.70, metallic=0.0, spec=0.18)
    mb.register_solid_mat("LoungeTealDE", (0.08, 0.52, 0.56), roughness=0.70, metallic=0.0, spec=0.18)
    mb.register_solid_mat("LoungeCreamDE", (0.98, 0.94, 0.80), roughness=0.72, metallic=0.0, spec=0.16)
    mb.register_solid_mat("BeachDeckWoodDE", (0.72, 0.48, 0.26), roughness=0.80, metallic=0.0, spec=0.16)
    # Cycle 12: planter geranium blooms & lakeside wildflower accents
    mb.register_solid_mat("BloomRedDE", (0.88, 0.08, 0.06), roughness=0.58, metallic=0.0, spec=0.22)
    mb.register_solid_mat("BloomPinkDE", (0.90, 0.36, 0.52), roughness=0.60, metallic=0.0, spec=0.18)
    mb.register_solid_mat("BloomYellowDE", (0.96, 0.78, 0.10), roughness=0.58, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BloomWhiteDE", (0.96, 0.95, 0.88), roughness=0.62, metallic=0.0, spec=0.16)
    mb.register_solid_mat("BoulderGreyDE", (0.42, 0.43, 0.41), roughness=0.88, metallic=0.0, spec=0.16)
    mb.register_solid_mat("DriftwoodDE", (0.48, 0.41, 0.32), roughness=0.90, metallic=0.0, spec=0.12)
    mb.register_solid_mat("DlrgRedDE", (0.72, 0.08, 0.06), roughness=0.46, metallic=0.05, spec=0.32)
    mb.register_solid_mat("DlrgYellowDE", (0.88, 0.68, 0.06), roughness=0.46, metallic=0.05, spec=0.32)
    mb.register_solid_mat("StrandBarTealDE", (0.12, 0.36, 0.38), roughness=0.68, metallic=0.08, spec=0.26)
    mb.register_solid_mat("StrandBarWoodDE", (0.62, 0.44, 0.24), roughness=0.76, metallic=0.0, spec=0.20)
    mb.register_solid_mat("BeachBallRedDE", (0.82, 0.16, 0.12), roughness=0.42, metallic=0.0, spec=0.34)
    mb.register_solid_mat("BeachBallYellowDE", (0.88, 0.72, 0.14), roughness=0.42, metallic=0.0, spec=0.34)
    mb.register_solid_mat("BeachBallBlueDE", (0.12, 0.38, 0.72), roughness=0.42, metallic=0.0, spec=0.34)
    mb.register_solid_mat("LifeguardWoodDE", (0.78, 0.72, 0.56), roughness=0.80, metallic=0.0, spec=0.16)
    mb.register_solid_mat("WarmLampGlowDE", (1.00, 0.82, 0.44), roughness=0.28, metallic=0.0, spec=0.20)
    mb.register_solid_mat("NavBuoyRedDE", (0.80, 0.10, 0.07), roughness=0.44, metallic=0.04, spec=0.32)
    mb.register_solid_mat("NavBuoyGreenDE", (0.10, 0.56, 0.24), roughness=0.44, metallic=0.04, spec=0.32)
    # Cycle 7/8: bright sun-catching crimson Markise canvas stripes (warm-lifted so backlit shade side still reads red at noon)
    mb.register_solid_mat("MarkiseRedDE", (1.00, 0.165, 0.095), roughness=0.52, metallic=0.0, spec=0.34)
    mb.register_solid_mat("MarkiseCreamDE", (0.99, 0.94, 0.80), roughness=0.60, metallic=0.0, spec=0.28)
    mb.register_solid_mat("MarkiseTealDE", (0.10, 0.58, 0.60), roughness=0.60, metallic=0.0, spec=0.28)

    make_sign_tex(scene, "SignSeglerheimDE", "SEGLERGASTSTAETTE", (22, 62, 96), (250, 252, 255),
                  "KASSEL PALAST - FULDAAUE", (244, 218, 132), w=1280, h=128)
    make_sign_tex(scene, "SignPlaqueBugaseeDE", "BUGASEE / FULDAAUE", (24, 32, 34), (238, 228, 194),
                  "PANORAMA AUSSICHT - WALDAU", (188, 208, 218), w=448, h=112)
    make_sign_tex(scene, "SignFuldaaueDE", "FULDAAUE", (20, 72, 40), (246, 250, 244),
                  "PARK & ERHOLUNG KASSEL", (228, 234, 198))
    make_timetable_tex(scene, "SignTimetableDE")
    make_route_blade_tex(scene, "SignRouteBladeDE")
    make_hillmap_tex(scene, "SignHillMapDE")
    # Cycle 5 beach / DLRG / Strandbar / Seglerheim gastronomy signs
    make_sign_tex(scene, "SignDlrgDE", "DLRG WASSERRETTUNG", (188, 30, 24), (250, 250, 246),
                  "ORTSGRUPPE KASSEL-WALDAU", (244, 214, 110))
    # Cycle 7: enlarged 5.2 m high-contrast Strandbar roof sign (800px canvas) + side fascia sign
    make_sign_tex(scene, "SignStrandbarDE", "STRANDBAR BUGASEE", (254, 232, 122), (10, 42, 54),
                  "KAFFEE - EIS - FISCHBROETCHEN - SEESICHT", (172, 30, 20), w=800, h=128)
    make_sign_tex(scene, "SignStrandbarSideDE", "STRANDBAR", (254, 232, 122), (10, 42, 54),
                  "KAFFEE - EIS - SEEBLICK", (172, 30, 20), w=560, h=168)
    make_sign_tex(scene, "SignPierBooteDE", "SEGLERHEIM STEG", (22, 54, 78), (248, 250, 248),
                  "BOOTSVERLEIH & GASTLIGEPLATZ", (236, 208, 118), w=448, h=112)
    make_beach_rules_tex(scene, "SignBeachRulesDE")
    make_strandbar_menu_tex(scene, "SignMenuDE")
    make_seglerheim_menu_tex(scene, "SignSeglerheimMenuDE")
    make_chalkboard_tex(scene, "SignChalkboardDE")

    # Cycle 6: Cap global PBR texture max_dim to 256px so KS-038 compact texture cache is used (~0.02-0.05 MiB per map)
    for sp in mb._tex_specs.values():
        if isinstance(sp, dict):
            sp["max_dim"] = min(int(sp.get("max_dim", 512)), 256)

    # Cycle 6: wrap MaterialBank.get to build custom KS-038 rippled sand / gravel / foam PBR materials
    if not getattr(mb, "_ks038_wrapped", False):
        _prev_get = mb.get

        def _ks038_get(mat_name):
            import bpy
            if mat_name in bpy.data.materials:
                return bpy.data.materials[mat_name]
            if mat_name in _KS038_PBR:
                df, nf, ro, me, sp_, ns = _KS038_PBR[mat_name]
                mat = _build_ks_pbr_mat(mat_name, df, nf, ro, me, sp_, ns)
                mb._blender_mats[mat_name] = mat_name
                return mat
            if mat_name == "BeachSwashFoamDE":
                mat = _build_ks_foam_mat(mat_name)
                mb._blender_mats[mat_name] = mat_name
                return mat
            return _prev_get(mat_name)

        mb.get = _ks038_get
        mb._ks038_wrapped = True


# ==============================================================================
# Geometry helpers (world-space -> Blender local, outward normals, terrain-grounded)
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
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=smooth)


def add_sign_quad(scene, p0, p1, p2, p3, mat, expected_n=None, u0=0.0, v0=0.0, u1=1.0, v1=1.0):
    """Cycle 6: Emit a sign poster quad with exact 0..1 UVs (always crisp, never meter-tiled)."""
    mat = rmat(mat)
    pts, flipped = _flip_for_normal(scene, p0, p1, p2, p3, expected_n)
    loc = [scene.to_local(*p) for p in pts]
    uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    if flipped:
        uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
    idxs = [scene.mesh.add_vert(*p) for p in loc]
    scene.mesh.add_face(idxs, mat, uvs=uvs, smooth=False)


def add_tri_world(scene, p0, p1, p2, mat, expected_n=None, uvs=None):
    """Add a true triangular face with optional outward-normal winding correction."""
    mat = rmat(mat)
    pts = [scene.to_local(*p) for p in (p0, p1, p2)]
    if uvs is None:
        uvs = [(0.0, 0.0), (1.0, 0.0), (0.5, 1.0)]
    if expected_n is not None:
        a, b, c = pts
        en = (expected_n[0], -expected_n[2], expected_n[1])
        e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        nx_ = e1[1] * e2[2] - e1[2] * e2[1]
        ny_ = e1[2] * e2[0] - e1[0] * e2[2]
        nz_ = e1[0] * e2[1] - e1[1] * e2[0]
        if nx_ * en[0] + ny_ * en[1] + nz_ * en[2] < 0.0:
            pts = [a, c, b]
            uvs = [uvs[0], uvs[2], uvs[1]]
    scene.mesh.add_tri_world(pts[0], pts[1], pts[2], mat, uvs=uvs)


def add_oriented_box(scene, cx, cz, yaw_deg, u0, u1, wy0, wy1, v0, v1, mat, uv_scale=2.0, skip_bottom=True):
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


def add_cyl_world(scene, wx, wz, y0, y1, r, mat, segs=12, uv_scale=1.5, cap_top=True, cap_bottom=False, r_top=None):
    mat = rmat(mat)
    lx, ly, lz0 = scene.to_local(wx, y0, wz)
    _, _, lz1 = scene.to_local(wx, y1, wz)
    if r_top is None or abs(r_top - r) < 1e-4:
        scene.mesh.add_cylinder_world(lx, ly, lz0, lz1, r, mat, segs=segs, cap_top=cap_top, cap_bottom=cap_bottom,
                                      uv_scale=1.0 / max(0.1, float(uv_scale)))
        return
    # Tapered cone/cylinder with separate top & bottom radii
    inv_uv = 1.0 / max(0.1, float(uv_scale))
    ring_b, ring_t = [], []
    for i in range(segs):
        ang = math.tau * i / segs
        cb, sb = math.cos(ang), math.sin(ang)
        ring_b.append((lx + cb * r, ly + sb * r, lz0))
        ring_t.append((lx + cb * r_top, ly + sb * r_top, lz1))
    bi = [scene.mesh.add_vert(*p) for p in ring_b]
    ti = [scene.mesh.add_vert(*p) for p in ring_t]
    circ = math.tau * max(r, r_top) * inv_uv
    h_uv = abs(lz1 - lz0) * inv_uv
    for i in range(segs):
        jn = (i + 1) % segs
        ua = circ * i / segs
        ub = circ * (i + 1) / segs
        scene.mesh.add_face((bi[i], bi[jn], ti[jn], ti[i]), mat,
                            uvs=[(ua, 0.0), (ub, 0.0), (ub, h_uv), (ua, h_uv)], smooth=True)
    if cap_top:
        ct = scene.mesh.add_vert(lx, ly, lz1)
        for i in range(segs):
            jn = (i + 1) % segs
            scene.mesh.add_face((ct, ti[i], ti[jn]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    if cap_bottom:
        cbv = scene.mesh.add_vert(lx, ly, lz0)
        for i in range(segs):
            jn = (i + 1) % segs
            scene.mesh.add_face((cbv, bi[jn], bi[i]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def add_beam_world(scene, p0_xz, p1_xz, y0, y1, width_m, mat, uv_scale=1.5, cap_ends=True):
    """Oriented rectangular timber/concrete beam between two XZ points."""
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1e-4:
        return
    yaw_deg = math.degrees(math.atan2(z1 - z0, x1 - x0))
    cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * L, 0.5 * L, y0, y1, -0.5 * width_m, 0.5 * width_m,
                     mat, uv_scale=uv_scale, skip_bottom=not cap_ends)


def add_sloped_beam(scene, p0_xz, y0, p1_xz, y1, width_m, thick_m, mat, uv_scale=1.5):
    """Sloped rectangular beam between (p0_xz, y0) and (p1_xz, y1)."""
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 1e-4:
        return
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    vx, vz = -uz, ux
    hw = 0.5 * width_m
    ht = 0.5 * thick_m
    # 8 corners
    def pt(ax, az, ay, sv, st):
        return (ax + vx * sv, ay + st, az + vz * sv)
    p000 = pt(x0, z0, y0, -hw, -ht); p100 = pt(x1, z1, y1, -hw, -ht)
    p110 = pt(x1, z1, y1, hw, -ht); p010 = pt(x0, z0, y0, hw, -ht)
    p001 = pt(x0, z0, y0, -hw, ht); p101 = pt(x1, z1, y1, -hw, ht)
    p111 = pt(x1, z1, y1, hw, ht); p011 = pt(x0, z0, y0, hw, ht)
    add_quad_world(scene, p001, p101, p111, p011, mat, uv_scale, expected_n=(0, 1, 0))
    add_quad_world(scene, p000, p010, p110, p100, mat, uv_scale, expected_n=(0, -1, 0))
    add_quad_world(scene, p000, p100, p101, p001, mat, uv_scale, expected_n=(vx, 0, vz))
    add_quad_world(scene, p110, p010, p011, p111, mat, uv_scale, expected_n=(-vx, 0, -vz))
    add_quad_world(scene, p010, p000, p001, p011, mat, uv_scale, expected_n=(-ux, 0, -uz))
    add_quad_world(scene, p100, p110, p111, p101, mat, uv_scale, expected_n=(ux, 0, uz))


# ==============================================================================
# Safe placement helpers (off GM_ASPHALT, dry land, inside sector bbox)
# ==============================================================================

def _in_bbox(wx, wz, pad=0.8):
    return (BBOX[0] + pad <= wx <= BBOX[1] - pad) and (BBOX[2] + pad <= wz <= BBOX[3] - pad)


def clear_of_asphalt(scene, wx, wz, pad=0.7):
    if not _in_bbox(wx, wz):
        return False
    if scene.is_asphalt(wx, wz):
        return False
    if hasattr(scene.fsb, "has_asphalt_pad") and scene.fsb.has_asphalt_pad(wx, wz, pad=pad):
        return False
    return True


def dry_spot(scene, wx, wz, min_y=138.65, max_y=156.5, pad=0.8, max_r=18.0, block=None):
    """Find nearest dry, non-asphalt spot inside bbox and same sub-block."""
    def ok(x, z):
        if not clear_of_asphalt(scene, x, z, pad=pad):
            return False
        if block is not None and block_of(x, z) != block:
            return False
        y = scene.ground_y(x, z)
        return min_y <= y <= max_y

    if ok(wx, wz):
        return wx, wz
    for r in (1.0, 2.0, 3.2, 4.5, 6.0, 8.0, 11.0, 14.0, max_r):
        for k in range(16):
            a = math.tau * k / 16.0
            tx, tz = wx + r * math.cos(a), wz + r * math.sin(a)
            if ok(tx, tz):
                return tx, tz
    return None


def add_bench_safe(scene, wx, wz, yaw_deg=0.0, block=None, length=1.8, min_y=138.65):
    pt = dry_spot(scene, wx, wz, min_y=min_y, pad=1.1, block=block)
    if pt is None:
        return None
    return furniture_de.add_german_park_bench(scene, pos_xz=pt, yaw=yaw_deg, length=length, base_y=None)


def add_planter_safe(scene, wx, wz, yaw_deg=0.0, block=None, seed=42):
    pt = dry_spot(scene, wx, wz, min_y=138.75, pad=1.2, block=block)
    if pt is None:
        return None
    return furniture_de.add_hex_concrete_planter(scene, pos_xz=pt, yaw=yaw_deg, with_shrub=True, seed=seed, base_y=None)


def add_tree_safe(scene, wx, wz, species="linden", scale=0.92, yaw_deg=None, block=None, min_y=138.75, max_y=156.8):
    pt = dry_spot(scene, wx, wz, min_y=min_y, max_y=max_y, pad=1.2, block=block)
    if pt is None:
        return None
    res = scene.add_tree(pt, species=species, scale=scale, yaw_deg=yaw_deg)
    # Cycle 5 fix: MapScene.register_tree omits the 'species' key that kbk expects;
    # tag the freshly appended tree entry so mixed oak/linden/birch/conifer GLBs register.
    if scene.tree_instances:
        scene.tree_instances[-1]["species"] = str(species)
    return res


def add_hedge_safe(scene, pts_xz, height=1.1, width=0.85, style="privet_trimmed", seed=42, min_y=138.55, block=None):
    # Sub-sample segments (~1.2 m) and drop any polyline vertex whose dense neighbour samples
    # touch asphalt, so no straight chord between control points can cross a road.
    dense = []
    for i in range(len(pts_xz) - 1):
        x0, z0 = pts_xz[i]
        x1, z1 = pts_xz[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(math.ceil(L / 1.2)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            dense.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t))
    good = []
    for (x, z) in dense:
        ok = clear_of_asphalt(scene, x, z, pad=0.95)
        if ok and block is not None and block_of(x, z) != block:
            ok = False
        if ok and scene.ground_y(x, z) < min_y:
            ok = False
        good.append(ok)
    runs = []
    cur = []
    for (x, z), ok in zip(dense, good):
        if ok:
            cur.append((x, z))
        else:
            if len(cur) >= 2:
                runs.append(cur)
            cur = []
    if len(cur) >= 2:
        runs.append(cur)
    for ri, run in enumerate(runs):
        # decimate to control points ~4 m apart while keeping endpoints
        ctrl = [run[0]]
        for pt in run[1:]:
            if math.hypot(pt[0] - ctrl[-1][0], pt[1] - ctrl[-1][1]) >= 3.5:
                ctrl.append(pt)
        if math.hypot(run[-1][0] - ctrl[-1][0], run[-1][1] - ctrl[-1][1]) > 0.8:
            ctrl.append(run[-1])
        if len(ctrl) >= 2:
            scene.add_hedge(ctrl, height=height, width=width, style=style, seed=seed + ri * 13)


def add_reed_belt_safe(scene, pts_xz, height=1.55, width=1.25, style="wild_shrub_slope",
                       seed=400, block=None, min_y=136.40, max_y=139.95, pad=0.9, seg_step=2.35, max_run=3,
                       lower_row=True, ground_offset=0.0):
    """
    Lush organic alphaMode="MASK" wild_shrub_slope reed & willow belt built from
    compact multi-angle BotanicalLeafMaskDE/BotanicalLeafDarkDE foliage card clumps
    (NO opaque core prisms). Stations are spaced >= 2.35 m apart so
    each clump stays a compact self-contained botanical component (span <= 2.4 m,
    height <= 2.35 m, bottom anchored to shoreline water level) that is audit
    levitation-clean while overlapping visually into dense shoreline reed lines.
    Cycle 4: `ground_offset > 0` elevates hillside shrub clumps into the true terrain
    surface (default 0.0 preserves lakeside reed waterline anchoring).
    """
    if len(pts_xz) < 2:
        return 0
    rng = random.Random(int(seed))
    stations = []
    for i in range(len(pts_xz) - 1):
        p0, p1 = pts_xz[i], pts_xz[i + 1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 1e-4:
            continue
        n = max(1, int(math.ceil(L / seg_step)))
        for k in range(n + (1 if i == len(pts_xz) - 2 else 0)):
            t = k / float(n)
            x = p0[0] + dx * t
            z = p0[1] + dz * t
            if block is not None and block_of(x, z) != block:
                continue
            if not clear_of_asphalt(scene, x, z, pad=pad):
                continue
            gy = scene.ground_y(x, z)
            if min_y <= gy <= max_y:
                stations.append((x, z, gy, math.atan2(dz, dx)))
    placed = 0
    for si, (wx, wz, gy, seg_ang) in enumerate(stations):
        h_cur = min(1.68, max(0.90, height * rng.uniform(0.86, 1.12)))
        w_cur = min(1.42, max(0.88, width * rng.uniform(0.90, 1.12)))
        if ground_offset > 0.0:
            # Cycle 4 hillside mode: anchor clump into live hillside terrain elevation
            # Sample surrounding footprint corners to guarantee bottom stays buried below slope
            g_samples = [gy]
            for ox, oz in ((0.75, 0.0), (-0.75, 0.0), (0.0, 0.75), (0.0, -0.75)):
                g_samples.append(scene.ground_y(wx + ox, wz + oz))
            base_g = min(g_samples) - 0.18
            top_y = gy + max(1.55, h_cur * 1.15)
            bottom_y = base_g - 0.22
        else:
            base_g = WATER_Y
            top_y = min(max(gy, WATER_Y) + h_cur, 141.05)
            bottom_y = max(WATER_Y - 0.04, top_y - 2.12)
        dy = max(1.0, top_y - bottom_y)
        mid_y = 0.5 * (bottom_y + top_y)
        base_ang = seg_ang + rng.uniform(-0.32, 0.32)

        def emit(px_w, py_w, pz_w, u_w, v_w, hu, hv, mat):
            # world (dx,dy,dz) -> local Blender vector (dx, -dz, dy)
            cl = scene.to_local(px_w, py_w, pz_w)
            ul = (u_w[0], -u_w[2], u_w[1])
            vl = (v_w[0], -v_w[2], v_w[1])
            scene.add_foliage_card(cl, ul, vl, hu, hv, mat_name=mat)

        # 1) Two crossed vertical cards + one diagonal card (lush 3D reed/willow clump)
        for ci, (a_off, mat, h_frac, hu_frac) in enumerate([
            (0.0, "BotanicalLeafDarkDE", 0.98, 0.50),
            (1.22, "BotanicalLeafMaskDE", 0.94, 0.48),
            (0.52, "BotanicalLeafMaskDE", 0.86, 0.46),
        ]):
            ang = base_ang + a_off + rng.uniform(-0.18, 0.18)
            hx, hz = math.cos(ang), math.sin(ang)
            lat = rng.uniform(-0.10, 0.10) * w_cur
            px = wx - hz * lat
            pz = wz + hx * lat
            emit(px, mid_y, pz, (hx, 0.0, hz), (0.0, 1.0, 0.0),
                 w_cur * hu_frac * rng.uniform(0.94, 1.04), 0.5 * dy * h_frac, mat)
        # 2) Leaning reed card outward along shore normal
        ang_d = base_ang + math.pi * 0.5 + rng.uniform(-0.25, 0.25)
        hx, hz = math.cos(ang_d), math.sin(ang_d)
        emit(wx, mid_y, wz, (hx, 0.0, hz), (0.16 * hx, 0.987, 0.16 * hz),
             0.42 * w_cur, 0.5 * dy, "BotanicalLeafMaskDE")
        # 3) Domed crown card near top (rich silhouette from aerial/45deg views)
        ang_t = rng.uniform(0.0, math.tau)
        tx1, tz1 = math.cos(ang_t), math.sin(ang_t)
        tx2, tz2 = -tz1, tx1
        emit(wx + rng.uniform(-0.06, 0.06), top_y - 0.30, wz + rng.uniform(-0.06, 0.06),
             (tx1, 0.0, tz1), (0.86 * tx2, 0.50, 0.86 * tz2),
             0.40 * w_cur, 0.44 * min(1.2, dy * 0.62), "BotanicalLeafMaskDE")
        placed += 1

    # Cycle 3: lower second row of marsh-grass / reed cards interleaved at half-station offsets
    # to close the 2.35 m station gaps naturally along the waterline (compact botanical cards,
    # height <= 1.40 m, width <= 1.30 m -> audit-exempt & grounded near WATER_Y).
    if lower_row and len(stations) >= 2:
        for si in range(len(stations) - 1):
            x0, z0, gy0, a0 = stations[si]
            x1, z1, gy1, a1 = stations[si + 1]
            dseg = math.hypot(x1 - x0, z1 - z0)
            if dseg > 3.05 or dseg < 0.35:
                continue
            mx, mz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            # Shift slightly downslope toward the waterline so the low fringe sits at the marsh edge
            seg_nx, seg_nz = -(z1 - z0) / dseg, (x1 - x0) / dseg
            best_gy = scene.ground_y(mx, mz)
            best_x, best_z = mx, mz
            for soff in (-0.52, 0.52, -0.26, 0.26):
                sx_, sz_ = mx + seg_nx * soff, mz + seg_nz * soff
                if block is not None and block_of(sx_, sz_) != block:
                    continue
                if not clear_of_asphalt(scene, sx_, sz_, pad=pad):
                    continue
                sgy_ = scene.ground_y(sx_, sz_)
                if (ground_offset > 0.0 and sgy_ > best_gy) or (ground_offset <= 0.0 and sgy_ < best_gy):
                    best_gy = sgy_
                    best_x, best_z = sx_, sz_
            mx, mz, mgy = best_x, best_z, best_gy
            if block is not None and block_of(mx, mz) != block:
                continue
            if not clear_of_asphalt(scene, mx, mz, pad=pad):
                continue
            if not (min_y - 0.65 <= mgy <= max_y):
                continue
            h_low = rng.uniform(0.80, 1.12)
            w_low = rng.uniform(0.96, 1.24)
            if ground_offset > 0.0:
                g_low = [mgy]
                for ox, oz in ((0.55, 0.0), (-0.55, 0.0), (0.0, 0.55), (0.0, -0.55)):
                    g_low.append(scene.ground_y(mx + ox, mz + oz))
                base_l = min(g_low) - 0.14
                top_low = mgy + h_low * 1.15
                bot_low = base_l - 0.18
            else:
                top_low = min(max(mgy, WATER_Y) + h_low, WATER_Y + 1.42)
                bot_low = max(WATER_Y - 0.04, top_low - 1.38)
            dy_low = max(0.55, top_low - bot_low)
            mid_low = 0.5 * (bot_low + top_low)
            base_ang_l = math.atan2(z1 - z0, x1 - x0) + rng.uniform(-0.26, 0.26)
            lat = rng.uniform(-0.22, 0.22)
            for ci, (a_off, mat) in enumerate([(0.0, "BotanicalLeafDarkDE"), (1.24, "BotanicalLeafMaskDE")]):
                ang = base_ang_l + a_off + rng.uniform(-0.16, 0.16)
                hx, hz = math.cos(ang), math.sin(ang)
                px = mx - hz * lat
                pz = mz + hx * lat
                cl = scene.to_local(px, mid_low, pz)
                ul = (hx, 0.0, hz)
                vl = (0.0, 1.0, 0.0)
                scene.add_foliage_card(cl, ul, vl,
                                       w_low * 0.45 * rng.uniform(0.92, 1.04), 0.5 * dy_low, mat_name=mat)
    return placed


def add_bollard_safe(scene, wx, wz, block=None, style="drop_post", yaw_deg=0.0):
    pt = dry_spot(scene, wx, wz, min_y=138.65, pad=0.4, max_r=4.0, block=block)
    if pt is None:
        return None
    return furniture_de.add_stvo_bollard(scene, pos_xz=pt, yaw=yaw_deg, style=style, base_y=None)


# ==============================================================================
# Cycle 2 bespoke boats, buoys, veranda, pergola, bike racks, bins, industrial upgrades
# ==============================================================================

BOAT_PALETTE = [
    # (hull_top, hull_lower, gunwale_trim, tarp/furled_sail, canvas_secondary)
    ("SailingHullWhiteDE", "BoatHullRedDE", "TimberRailDE", "SailCreamDE"),
    ("BoatHullCreamDE", "BoatHullRedDE", "BoatTrimBlueDE", "SailingCanvasBlueDE"),
    ("SailingHullWhiteDE", "BoatHullNavyDE", "TimberRailDE", "BoatTrimYellowDE"),
    ("BoatHullGreenDE", "BoatHullRedDE", "TimberRailDE", "SailCreamDE"),
    ("SailingHullWhiteDE", "BoatHullRedDE", "BoatTrimRedDE", "SailCanvasRedDE"),
    ("BoatHullNavyDE", "BoatHullRedDE", "BoatTrimYellowDE", "SailCreamDE"),
    ("SailingHullWhiteDE", "BoatHullRedDE", "BoatTrimGreenDE", "TarpGreenDE"),
    ("BoatHullCreamDE", "BoatHullNavyDE", "TimberRailDE", "TarpOrangeDE"),
]


def add_moored_boat(scene, cx, cz, yaw_deg, length=4.8, beam=1.75, kind="sail", hull_mat=None,
                    sail_mat=None, trim_mat=None, seed=1):
    """
    Realistic moored sailing dinghy / rowboat with lofted multi-station curved hull,
    varied hull topsides / antifouling / gunwale trim / furled-sail cover (Cycle 3 palette),
    sitting cleanly at WATER_Y=136.78. Includes a submerged weighted keel/mooring chain
    down to lakebed (< 135.9 m) so the connected component is strictly grounded (0 levitation).
    """
    rng = random.Random(seed)
    pal = BOAT_PALETTE[int(seed) % len(BOAT_PALETTE)]
    hull_mat = hull_mat or pal[0]
    bot_mat = pal[1]
    trim_mat = trim_mat or pal[2]
    sail_mat = sail_mat or pal[3]
    gy_lake = min(scene.ground_y(cx, cz) - 0.35, 135.82)
    y_wl = WATER_Y
    y_bot = y_wl - 0.30
    y_gun = y_wl + 0.42
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def pt(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    # Hull stations from stern (-L/2) to pointed bow (+L/2)
    n_st = 5
    half_L = 0.5 * length
    stations = []
    for i in range(n_st + 1):
        t = i / float(n_st)  # 0 = stern, 1 = bow
        u = -half_L + length * t
        # Beam profile: fuller stern/midship, pinched bow
        if t < 0.12:
            wf = 0.78
        elif t < 0.72:
            wf = 0.98 + 0.04 * math.sin(math.pi * (t - 0.12) / 0.60)
        else:
            wf = max(0.06, 0.98 * math.cos(((t - 0.72) / 0.28) * math.pi * 0.48))
        hw_top = 0.5 * beam * wf
        hw_bot = max(0.02, hw_top * 0.58)
        stations.append((u, hw_top, hw_bot))

    def hull_panel(st0, st1, mat_top, mat_bot):
        u0, ht0, hb0 = st0
        u1, ht1, hb1 = st1
        # Starboard (+v) and port (-v) sides
        for sgn in (-1.0, 1.0):
            # Topside (gunwale down to chine/waterline bulge)
            p0 = pt(u0, sgn * ht0, y_gun)
            p1 = pt(u1, sgn * ht1, y_gun)
            p2 = pt(u1, sgn * (ht1 * 0.94), y_bot + 0.16)
            p3 = pt(u0, sgn * (ht0 * 0.94), y_bot + 0.16)
            add_quad_world(scene, p0, p1, p2, p3, mat_top, 1.6, smooth=True, expected_n=(vu * sgn, 0.15, vv * sgn))
            # Lower topside to bilge/bottom
            q0 = p3
            q1 = p2
            q2 = pt(u1, sgn * hb1, y_bot)
            q3 = pt(u0, sgn * hb0, y_bot)
            add_quad_world(scene, q0, q1, q2, q3, mat_bot, 1.6, smooth=True, expected_n=(vu * sgn, -0.45, vv * sgn))
            # Bottom panel to keel centerline
            b0 = pt(u0, sgn * hb0, y_bot)
            b1 = pt(u1, sgn * hb1, y_bot)
            b2 = pt(u1, 0.0, y_bot - 0.06)
            b3 = pt(u0, 0.0, y_bot - 0.06)
            add_quad_world(scene, b0, b1, b2, b3, mat_bot, 1.6, smooth=True, expected_n=(0, -1, 0))

    for i in range(n_st):
        hull_panel(stations[i], stations[i + 1], hull_mat, bot_mat)

    # Transom (stern cap)
    u_s, ht_s, hb_s = stations[0]
    add_quad_world(scene, pt(u_s, -ht_s, y_gun), pt(u_s, ht_s, y_gun),
                   pt(u_s, hb_s, y_bot), pt(u_s, -hb_s, y_bot),
                   hull_mat, 1.6, expected_n=(-cu, 0, -su))
    # Bow stem small cap
    u_b, ht_b, hb_b = stations[-1]
    add_quad_world(scene, pt(u_b, -ht_b, y_gun), pt(u_b, ht_b, y_gun),
                   pt(u_b, hb_b, y_bot), pt(u_b, -hb_b, y_bot),
                   hull_mat, 1.6, expected_n=(cu, 0, su))

    # Gunwale rubbing strake (trim-colored outer rail + top cap, 2 quads/segment/side)
    for i in range(n_st):
        u0, ht0, _ = stations[i]
        u1, ht1, _ = stations[i + 1]
        for sgn in (-1.0, 1.0):
            q0 = pt(u0, sgn * ht0, y_gun + 0.055)
            q1 = pt(u1, sgn * ht1, y_gun + 0.055)
            q2 = pt(u1, sgn * ht1, y_gun - 0.02)
            q3 = pt(u0, sgn * ht0, y_gun - 0.02)
            add_quad_world(scene, q0, q1, q2, q3, trim_mat, 1.5, expected_n=(vu * sgn, 0.1, vv * sgn))
            t0 = pt(u0, sgn * (ht0 - 0.055), y_gun + 0.055)
            t1 = pt(u1, sgn * (ht1 - 0.055), y_gun + 0.055)
            add_quad_world(scene, t0, t1, q1, q0, trim_mat, 1.5, expected_n=(0, 1, 0))

    # Interior floor boards & cockpit benches (thwarts)
    add_oriented_box(scene, cx, cz, yaw_deg, -half_L * 0.78, half_L * 0.55, y_wl + 0.02, y_wl + 0.07,
                     -beam * 0.30, beam * 0.30, "TimberDeckDE", uv_scale=1.5)
    if kind == "sail":
        # Small cuddy/foredeck wedge at bow
        add_oriented_box(scene, cx, cz, yaw_deg, half_L * 0.36, half_L * 0.72, y_gun - 0.06, y_gun + 0.02,
                         -beam * 0.24, beam * 0.24, hull_mat, uv_scale=1.5)
        # Centerboard trunk
        add_oriented_box(scene, cx, cz, yaw_deg, -0.25, 0.85, y_wl + 0.05, y_gun - 0.04,
                         -0.07, 0.07, trim_mat, uv_scale=1.5)
        # Stepped timber/aluminium mast rising from deck (connected into trunk/floor)
        mast_h = 4.6 + rng.uniform(-0.25, 0.35)
        mx = cx + 0.35 * cu
        mz = cz + 0.35 * su
        add_cyl_world(scene, mx, mz, y_wl + 0.02, y_gun + mast_h, 0.055, "GalvSteelDE",
                      segs=6, uv_scale=1.4, r_top=0.036)
        # Boom extending aft along hull axis
        boom_len = 2.05
        bm_end = (mx - boom_len * cu, mz - boom_len * su)
        add_beam_world(scene, (mx, mz), bm_end, y_wl + 1.05, y_wl + 1.13, 0.065, "GalvSteelDE", 1.4)
        # Furled mainsail roll lashed along boom (colored sail cover cylinder)
        add_cyl_world(scene, mx - 0.95 * cu, mz - 0.95 * su, y_wl + 1.12, y_wl + 1.30, 0.095, sail_mat, segs=6)
        # Forestay wire from masthead to bow
        bow_x = cx + (half_L - 0.12) * cu
        bow_z = cz + (half_L - 0.12) * su
        add_beam_world(scene, (mx, mz), (bow_x, bow_z), y_gun + mast_h - 0.15, y_gun + mast_h - 0.08, 0.022, "GalvSteelDE", 1.2)
        # Rudder blade + tiller at stern
        add_oriented_box(scene, cx, cz, yaw_deg, -half_L - 0.16, -half_L + 0.05, y_bot + 0.05, y_gun + 0.10,
                         -0.03, 0.03, trim_mat, uv_scale=1.4)
    else:
        # Rowboat: 2 thwart benches + 2 oars
        for tu in (-length * 0.18, length * 0.16):
            add_oriented_box(scene, cx, cz, yaw_deg, tu - 0.14, tu + 0.14, y_wl + 0.24, y_wl + 0.30,
                             -beam * 0.42, beam * 0.42, "TimberDeckDE", uv_scale=1.4)
        for sgn in (-1.0, 1.0):
            # Oars resting along gunwale
            add_beam_world(scene,
                           (cx - half_L * 0.55 * cu + sgn * beam * 0.36 * vu, cz - half_L * 0.55 * su + sgn * beam * 0.36 * vv),
                           (cx + half_L * 0.65 * cu + sgn * beam * 0.22 * vu, cz + half_L * 0.65 * su + sgn * beam * 0.22 * vv),
                           y_gun + 0.05, y_gun + 0.095, 0.045, "TimberRailDE", 1.4)

    # Submerged weighted mooring chain/keel rod connecting hull cleanly to lakebed
    add_cyl_world(scene, cx, cz, gy_lake, y_bot + 0.05, 0.075, "TimberDarkDE", segs=6, uv_scale=1.2)
    # Weight block at lakebed grounding the chain
    add_oriented_box(scene, cx, cz, yaw_deg, -0.28, 0.28, gy_lake - 0.15, gy_lake + 0.18, -0.28, 0.28,
                     "PierConcreteDE", uv_scale=1.2, skip_bottom=False)


def add_marker_buoy(scene, wx, wz, radius=0.34, height=0.82, mat="BuoyOrangeDE", band_mat="SailingHullWhiteDE"):
    """Cylindrical-topped navigation/mooring marker buoy with submerged weighted chain to lakebed."""
    gy_lake = min(scene.ground_y(wx, wz) - 0.35, 135.82)
    y_wl = WATER_Y
    # Submerged chain + concrete sinker (grounds the buoy component -> 0 levitation)
    add_cyl_world(scene, wx, wz, gy_lake, y_wl + 0.10, 0.065, "TimberDarkDE", segs=6, uv_scale=1.2)
    add_oriented_box(scene, wx, wz, 0.0, -0.26, 0.26, gy_lake - 0.12, gy_lake + 0.16, -0.26, 0.26,
                     "PierConcreteDE", uv_scale=1.2, skip_bottom=False)
    # Floating buoy body (lower skirt slightly submerged, body above waterline)
    add_cyl_world(scene, wx, wz, y_wl - 0.08, y_wl + height * 0.62, radius, mat, segs=7, uv_scale=1.3,
                  cap_top=True, r_top=radius * 0.88)
    # Reflective white band
    add_cyl_world(scene, wx, wz, y_wl + height * 0.30, y_wl + height * 0.46, radius * 0.98, band_mat, segs=7, uv_scale=1.3)
    # Tapered top cap + small mast/marker
    add_cyl_world(scene, wx, wz, y_wl + height * 0.62, y_wl + height * 0.86, radius * 0.88, mat, segs=7,
                  uv_scale=1.3, r_top=radius * 0.35, cap_top=True)
    add_cyl_world(scene, wx, wz, y_wl + height * 0.84, y_wl + height + 0.28, 0.028, "GalvSteelDE", segs=6, uv_scale=1.2)


def add_parasol(scene, cx, cz, base_y, pole_h=2.42, radius=1.35, mat="ParasolCreamDE", segs=6, tilt=0.0):
    """Outdoor terrace parasol with proper octagonal conical canopy & finial."""
    add_cyl_world(scene, cx, cz, base_y, base_y + pole_h, 0.036, "TimberDarkDE", segs=5, uv_scale=1.4)
    # Weighted base
    add_cyl_world(scene, cx, cz, base_y, base_y + 0.11, 0.26, "PavilionRoofDE", segs=6, uv_scale=1.4)
    # Conical fabric canopy (from outer rim at pole_h-0.28 up to apex finial)
    add_cyl_world(scene, cx, cz, base_y + pole_h - 0.30, base_y + pole_h + 0.22, radius, mat, segs=segs,
                  uv_scale=1.5, cap_top=True, r_top=0.07)
    # Outer valance skirt
    add_cyl_world(scene, cx, cz, base_y + pole_h - 0.43, base_y + pole_h - 0.30, radius * 1.01, mat, segs=segs,
                  uv_scale=1.5, cap_top=False)
    # Finial cap
    add_cyl_world(scene, cx, cz, base_y + pole_h + 0.20, base_y + pole_h + 0.33, 0.045, "TimberDarkDE", segs=5)


def add_terrace_table(scene, cx, cz, base_y, radius=0.52, seats=2, seed=3, parasol_mat=None):
    """Outdoor dining table with pedestal, top, chairs & optional parasol."""
    rng = random.Random(seed)
    add_cyl_world(scene, cx, cz, base_y, base_y + 0.07, 0.30, "PavilionRoofDE", segs=7, uv_scale=1.4)
    add_cyl_world(scene, cx, cz, base_y + 0.07, base_y + 0.72, 0.045, "TimberDarkDE", segs=5, uv_scale=1.4)
    add_cyl_world(scene, cx, cz, base_y + 0.70, base_y + 0.76, radius, "TimberRailDE", segs=8, uv_scale=1.5)
    # Chairs around table (simple 4-leg timber/steel chairs)
    for k in range(seats):
        ang = math.tau * k / max(1, seats) + math.radians(20 + seed * 7)
        cxp = cx + (radius + 0.46) * math.cos(ang)
        czp = cz + (radius + 0.46) * math.sin(ang)
        yaw_c = math.degrees(ang) + 180.0
        rr = math.radians(yaw_c)
        cu_c, su_c = math.cos(rr), math.sin(rr)
        add_oriented_box(scene, cxp, czp, yaw_c, -0.22, 0.22, base_y + 0.42, base_y + 0.47, -0.22, 0.22,
                         "TimberRailDE", uv_scale=1.4)
        # Backrest
        add_oriented_box(scene, cxp, czp, yaw_c, 0.18, 0.23, base_y + 0.47, base_y + 0.88, -0.21, 0.21,
                         "TimberRailDE", uv_scale=1.4)
        # 4 legs
        for lu, lv in ((-0.19, -0.19), (-0.19, 0.19), (0.19, -0.19), (0.19, 0.19)):
            lx = cxp + lu * cu_c - lv * su_c
            lz = czp + lu * su_c + lv * cu_c
            add_cyl_world(scene, lx, lz, base_y, base_y + 0.43, 0.022, "TimberDarkDE", segs=4, uv_scale=1.2)
    if parasol_mat:
        add_parasol(scene, cx, cz, base_y, pole_h=2.50, radius=1.38, mat=parasol_mat)


def add_veranda_sill_flower_box(scene, wx, wz, yaw_deg, y_mid, length=1.55, width=0.20, depth=0.26, seed=1):
    """Cycle 13: Timber window-sill flower trough mounted proud of the glazed veranda dado rail,
    filled with green trailing foliage cushions and red/pink/yellow/white geranium-petunia blooms."""
    rng = random.Random(int(seed) * 41 + 23)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v):
        return (wx + u * cu + v * vu, wz + u * su + v * vv)

    # Timber trough (attached back into dado rail)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.5 * length, 0.5 * length, y_mid - 0.11, y_mid + 0.11,
                     -0.5 * depth, 0.5 * depth, "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    y_top = y_mid + 0.11
    # 2 green foliage cushions
    for k in range(2):
        u = (-0.34 if k == 0 else 0.34) * length
        px, pz = P(u, 0.01 * rng.uniform(-1, 1))
        rad = rng.uniform(0.095, 0.115)
        add_cyl_world(scene, px, pz, y_top - 0.03, y_top + rad * 1.25, rad, "TrailGreenDE", segs=4,
                      uv_scale=1.3, cap_top=True, r_top=rad * 0.62)
    # 4 blossom puffs (red / pink / yellow / white)
    bmats = ("BloomRedDE", "BloomPinkDE", "BloomYellowDE", "BloomWhiteDE")
    for k in range(4):
        u = -0.38 * length + 0.76 * length * k / 3.0
        v = (0.07 if k % 2 == 0 else -0.05) + rng.uniform(-0.02, 0.02)
        px, pz = P(u, v)
        rad = rng.uniform(0.055, 0.072)
        yb = y_top + rng.uniform(0.075, 0.13)
        add_cyl_world(scene, px, pz, yb - rad * 0.8, yb + rad * 0.75, rad, bmats[(k + seed) % 4],
                      segs=4, uv_scale=1.2, cap_top=True, r_top=rad * 0.55)


def add_glazed_veranda(scene, fx, fz, ux, uz, nx, nz, u0, u1, v0, v1, floor_y, wall_h=3.05, gable_h=1.18,
                       sign_mat="SignSeglerheimDE", with_sign=True, sign_u_pad=0.25,
                       with_door_step=True):
    """
    Bespoke lakeside glazed veranda / restaurant conservatory attached to Seglerheim west facade.
    Frame: (fx,fz) origin p0 on building's west wall line; (ux,uz) along facade; (nx,nz) outward
    toward lake (WNW). Timber plinth buried into terrain, warm timber posts & fascia, large
    reflective THA7WindowAtlasDE glazed bays with mullions & transoms, shallow pitched glazed roof
    with timber rafters, plus crisp fascia sign facing the lake.
    """
    def W(u, v, y):
        return (fx + u * ux + v * nx, y, fz + u * uz + v * nz)

    yaw_f = math.degrees(math.atan2(uz, ux))
    yaw_v = math.degrees(math.atan2(nz, nx))  # outward direction angle
    y_floor = floor_y
    y_eave = y_floor + wall_h
    y_ridge = y_eave + gable_h
    vc = 0.5 * (v0 + v1)
    half_v = 0.5 * (v1 - v0)

    # 1) Buried stone foundation skirt & raised timber veranda floor slab
    c_u = 0.5 * (u0 + u1)
    c_v = 0.5 * (v0 + v1)
    # Foundation plinth from deep below terrain up to floor_y - 0.16
    add_oriented_box(scene, W(c_u, c_v, 0)[0], W(c_u, c_v, 0)[2], yaw_f,
                     -0.5 * (u1 - u0), 0.5 * (u1 - u0), floor_y - 1.65, y_floor - 0.14,
                     -half_v, half_v, "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
    # Timber deck floor with slight overhang lip
    add_oriented_box(scene, W(c_u, c_v, 0)[0], W(c_u, c_v, 0)[2], yaw_f,
                     -0.5 * (u1 - u0) - 0.12, 0.5 * (u1 - u0) + 0.12, y_floor - 0.15, y_floor,
                     -half_v - 0.12, half_v + 0.12, "VerandaFloorDE", uv_scale=1.7, skip_bottom=False)

    # 2) Corner & intermediate heavy timber posts
    n_bays = max(2, int(round((u1 - u0) / 2.15)))
    post_us = [u0 + (u1 - u0) * k / float(n_bays) for k in range(n_bays + 1)]
    for pu in post_us:
        for pv in (v0 + 0.10, v1 - 0.10):
            wx, _, wz = W(pu, pv, 0)
            add_oriented_box(scene, wx, wz, yaw_f, -0.095, 0.095, y_floor, y_eave, -0.095, 0.095,
                             "PavilionWoodDE", uv_scale=1.4)

    # 3) Glazing: 3 sides facing lake (front v1, north end u0, south end u1)
    def glass_bay(p_a_u, p_a_v, p_b_u, p_b_v, out_n, n_sub=0):
        # Build dado timber sill wall (0..0.62m), large glazed pane (0.62..2.62m), header (2.62..wall_h)
        ax, _, az = W(p_a_u, p_a_v, 0)
        bx, _, bz = W(p_b_u, p_b_v, 0)
        L = math.hypot(bx - ax, bz - az)
        if L < 0.35:
            return
        yaw_s = math.degrees(math.atan2(bz - az, bx - ax))
        mx, mz = 0.5 * (ax + bx), 0.5 * (az + bz)
        # Dado solid timber panel (with warm horizontal boards look)
        add_oriented_box(scene, mx + out_n[0] * 0.02, mz + out_n[1] * 0.02, yaw_s,
                         -0.5 * L, 0.5 * L, y_floor, y_floor + 0.62, -0.07, 0.07,
                         "PavilionWoodDE", uv_scale=1.5)
        # Glass pane recessed slightly inside frame (THA7WindowAtlasDE, reflective dark glass)
        q0 = (ax + out_n[0] * 0.01, y_floor + 0.62, az + out_n[1] * 0.01)
        q1 = (bx + out_n[0] * 0.01, y_floor + 0.62, bz + out_n[1] * 0.01)
        q2 = (bx + out_n[0] * 0.01, y_floor + 2.64, bz + out_n[1] * 0.01)
        q3 = (ax + out_n[0] * 0.01, y_floor + 2.64, az + out_n[1] * 0.01)
        add_quad_world(scene, q0, q1, q2, q3, "THA7WindowAtlasDE", 1.0, expected_n=(out_n[0], 0, out_n[1]),
                       uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Header beam above glazing
        add_oriented_box(scene, mx + out_n[0] * 0.02, mz + out_n[1] * 0.02, yaw_s,
                         -0.5 * L, 0.5 * L, y_floor + 2.64, y_eave, -0.075, 0.075,
                         "PavilionWoodDE", uv_scale=1.5)
        # Vertical timber mullion mid-bay if wide
        if L > 1.96:
            add_oriented_box(scene, mx + out_n[0] * 0.02, mz + out_n[1] * 0.02, yaw_s,
                             -0.045, 0.045, y_floor + 0.62, y_floor + 2.64, -0.075, 0.075,
                             "TimberDarkDE", uv_scale=1.4)
        # Thin transom bar
        add_oriented_box(scene, mx + out_n[0] * 0.02, mz + out_n[1] * 0.02, yaw_s,
                         -0.5 * L, 0.5 * L, y_floor + 2.08, y_floor + 2.13, -0.065, 0.065,
                         "TimberDarkDE", uv_scale=1.4)

    # Front (lake-facing, outward +n)
    for k in range(n_bays):
        ua = post_us[k] + 0.11
        ub = post_us[k + 1] - 0.11
        glass_bay(ua, v1 - 0.02, ub, v1 - 0.02, (nx, nz))
        # Cycle 13: timber sill flower troughs with geranium/petunia blooms along main veranda front
        if with_sign and (k % 2 == 0):
            um_c = 0.5 * (ua + ub)
            # shorten slightly for bay next to the entrance door (bay index 1 is skipped anyway by k%2==0)
            bw = min(1.70, max(1.10, (ub - ua) - 0.55))
            sfx, _, sfz = W(um_c, v1 + 0.09, 0)
            add_veranda_sill_flower_box(scene, sfx, sfz, yaw_v, y_floor + 0.64, length=bw,
                                        width=0.22, depth=0.28, seed=11 + k)
    # North end (u0, outward -u)
    glass_bay(u0 + 0.02, v0 + 0.12, u0 + 0.02, v1 - 0.12, (-ux, -uz))
    # South end (u1, outward +u)
    glass_bay(u1 - 0.02, v0 + 0.12, u1 - 0.02, v1 - 0.12, (ux, uz))
    # Cycle 14: matching timber sill flower troughs on the south (ramp-facing) & north gable ends
    if with_sign:
        end_len = min(1.75, max(1.10, (v1 - v0) - 1.35))
        vm = 0.5 * (v0 + v1)
        sn = W(u1 + 0.13, vm, 0)
        add_veranda_sill_flower_box(scene, sn[0], sn[2], math.degrees(math.atan2(uz, ux)),
                                    y_floor + 0.64, length=end_len, width=0.22, depth=0.26, seed=29)
        nn = W(u0 - 0.11, vm, 0)
        add_veranda_sill_flower_box(scene, nn[0], nn[2], math.degrees(math.atan2(-uz, -ux)),
                                    y_floor + 0.64, length=end_len, width=0.22, depth=0.26, seed=31)

    # 4) Pitched glazed roof: ridge along u at v = vc, sloping down to lakeside v1 and building side v0
    # Timber fascia outriggers & rafters
    n_raf = n_bays * 2
    for k in range(n_raf + 1):
        ur = u0 - 0.15 + (u1 - u0 + 0.30) * k / float(n_raf)
        # Lakeside slope rafter (from eave v1+0.22 to ridge vc)
        p_e = W(ur, v1 + 0.22, y_eave - 0.02)
        p_r = W(ur, vc - 0.5 * (v1 - vc), y_ridge) if False else W(ur, vc, y_ridge)
        # Sloped beam centerline
        add_sloped_beam(scene, (p_e[0], p_e[2]), p_e[1] + 0.04, (p_r[0], p_r[2]), p_r[1], 0.085, 0.11,
                        "PavilionWoodDE", uv_scale=1.5)
        # Building-side slope rafter (from ridge to eave near wall v0-0.05)
        p_e2 = W(ur, v0 - 0.10, y_eave - 0.02)
        add_sloped_beam(scene, (p_r[0], p_r[2]), p_r[1], (p_e2[0], p_e2[2]), p_e2[1] + 0.04, 0.085, 0.11,
                        "PavilionWoodDE", uv_scale=1.5)

    # Roof glazing panels (lakeside slope + building slope)
    # Lakeside slope: split into strips along u for slight curvature/facets
    for k in range(n_bays):
        ua = u0 - 0.16 + (u1 - u0 + 0.32) * k / float(n_bays)
        ub = u0 - 0.16 + (u1 - u0 + 0.32) * (k + 1) / float(n_bays)
        pe_a = W(ua, v1 + 0.24, y_eave - 0.02)
        pe_b = W(ub, v1 + 0.24, y_eave - 0.02)
        pr_b = W(ub, vc, y_ridge + 0.06)
        pr_a = W(ua, vc, y_ridge + 0.06)
        add_quad_world(scene, pe_a, pe_b, pr_b, pr_a, "SkylightGlassDE", 1.6,
                       expected_n=(nx * 0.6, 1.0, nz * 0.6))
        # Slight dark metal ridge cap
        pe2_a = W(ua, v0 - 0.12, y_eave - 0.02)
        pe2_b = W(ub, v0 - 0.12, y_eave - 0.02)
        add_quad_world(scene, pr_a, pr_b, pe2_b, pe2_a, "PavilionRoofDE", 1.8,
                       expected_n=(-nx * 0.6, 1.0, -nz * 0.6))
    # Ridge cap beam
    rp0 = W(u0 - 0.18, vc, y_ridge + 0.07)
    rp1 = W(u1 + 0.18, vc, y_ridge + 0.07)
    add_beam_world(scene, (rp0[0], rp0[2]), (rp1[0], rp1[2]), y_ridge + 0.03, y_ridge + 0.14, 0.20,
                   "PavilionRoofDE", uv_scale=1.5)

    # Gable end glazing triangles (north u0 & south u1) with true triangular transoms,
    # timber bargeboards, king posts & mid transom bars (Cycle 3 upgrade)
    y_gable_apex = y_ridge - 0.10
    for ue, sgn_u, ue_out in ((u0 + 0.02, -1.0, u0 - 0.18), (u1 - 0.02, 1.0, u1 + 0.18)):
        pe_a = W(ue, v1 - 0.04, y_eave)
        pe_b = W(ue, v0 + 0.04, y_eave)
        pr = W(ue, vc, y_gable_apex)
        out_g = (ux * sgn_u, 0.0, uz * sgn_u)
        # True triangular transom glass panel (no degenerate quads)
        add_tri_world(scene, pe_a, pe_b, pr, "THA7WindowAtlasDE", expected_n=out_g,
                      uvs=[(0.05, 0.05), (0.95, 0.05), (0.5, 0.95)])
        # Vertical king-post mullion from base midpoint to gable apex
        pm = W(ue, vc, y_eave)
        add_oriented_box(scene, pm[0], pm[2], yaw_v, -0.035, 0.035, y_eave, y_gable_apex - 0.02,
                         -0.065, 0.065, "TimberDarkDE", uv_scale=1.4)
        # Mid-height horizontal transom bar inside gable triangle
        t_frac = 0.44
        y_tm = y_eave + t_frac * (y_gable_apex - y_eave)
        half_w_tm = 0.5 * (1.0 - t_frac) * ((v1 - v0) - 0.08)
        ptm = W(ue, vc, y_tm)
        add_oriented_box(scene, ptm[0], ptm[2], yaw_v, -half_w_tm, half_w_tm, y_tm - 0.035, y_tm + 0.035,
                         -0.06, 0.06, "TimberDarkDE", uv_scale=1.4)
        # Timber bargeboards along both roof rake edges on this gable end
        pe_f = W(ue_out, v1 + 0.24, y_eave - 0.02)
        pr_g = W(ue_out, vc, y_ridge + 0.07)
        pe_b2 = W(ue_out, v0 - 0.12, y_eave - 0.02)
        add_sloped_beam(scene, (pe_f[0], pe_f[2]), pe_f[1] + 0.13, (pr_g[0], pr_g[2]), pr_g[1] + 0.04,
                        0.16, 0.15, "PavilionWoodDE", uv_scale=1.5)
        add_sloped_beam(scene, (pr_g[0], pr_g[2]), pr_g[1] + 0.04, (pe_b2[0], pe_b2[2]), pe_b2[1] + 0.13,
                        0.16, 0.15, "PavilionWoodDE", uv_scale=1.5)
        # Small apex finial cap block
        add_oriented_box(scene, pr_g[0], pr_g[2], yaw_v, -0.16, 0.16, pr_g[1] + 0.02, pr_g[1] + 0.20,
                         -0.10, 0.10, "TimberDarkDE", uv_scale=1.4)

    # 5) Entrance doorway (glazed double door) on front bay 2 facing lake, with step
    if with_door_step:
        door_u = u0 + (u1 - u0) * 0.50
        p_door = W(door_u, v1 + 0.10, y_floor)
        # Small timber landing step out front door
        add_oriented_box(scene, p_door[0], p_door[2], yaw_v, -0.95, 0.95, y_floor - 0.55, y_floor - 0.14,
                         0.0, 0.62, "TimberDeckDE", uv_scale=1.5, skip_bottom=False)

    # 6) Crisp readable fascia sign mounted along veranda front eave beam, facing lake (outward +n)
    #    Cycle 7: enlarged 10.4 m x 1.04 m double-sided fascia sign raised cleanly above the eave & Markise.
    if with_sign:
        sw = min(10.4, max(3.0, (u1 - u0) - 1.1))
        sh = 1.04
        su_c = 0.5 * (u0 + u1)
        sy_c = y_eave + 0.61
        sv = v1 + 0.22
        # Timber sign backing board
        add_oriented_box(scene, W(su_c, sv - 0.03, 0)[0], W(su_c, sv - 0.03, 0)[2], yaw_f,
                         -0.5 * sw, 0.5 * sw, sy_c - 0.5 * sh - 0.06, sy_c + 0.5 * sh + 0.06,
                         -0.06, 0.06, "PavilionRoofDE", uv_scale=1.5)
        p0 = W(su_c - 0.5 * sw, sv + 0.035, sy_c - 0.5 * sh + 0.02)
        p1 = W(su_c + 0.5 * sw, sv + 0.035, sy_c - 0.5 * sh + 0.02)
        p2 = W(su_c + 0.5 * sw, sv + 0.035, sy_c + 0.5 * sh - 0.02)
        p3 = W(su_c - 0.5 * sw, sv + 0.035, sy_c + 0.5 * sh - 0.02)
        add_sign_quad(scene, p0, p1, p2, p3, sign_mat, expected_n=(nx, 0, nz))
        # Back side of veranda fascia sign (readable from pergola terrace / lakeside)
        p0b = W(su_c + 0.5 * sw, sv - 0.095, sy_c - 0.5 * sh + 0.02)
        p1b = W(su_c - 0.5 * sw, sv - 0.095, sy_c - 0.5 * sh + 0.02)
        p2b = W(su_c - 0.5 * sw, sv - 0.095, sy_c + 0.5 * sh - 0.02)
        p3b = W(su_c + 0.5 * sw, sv - 0.095, sy_c + 0.5 * sh - 0.02)
        add_sign_quad(scene, p0b, p1b, p2b, p3b, sign_mat, expected_n=(-nx, 0, -nz))
        # Small sign brackets / downlight stems up from the eave fascia
        for du in (-0.5 * sw * 0.78, 0.0, 0.5 * sw * 0.78):
            bp = W(su_c + du, sv - 0.08, 0)
            add_cyl_world(scene, bp[0], bp[2], y_eave - 0.02, sy_c - 0.5 * sh - 0.02, 0.032, "GalvSteelDE", segs=6)
            # downward warm sign-washer globe under the sign
            add_cyl_world(scene, bp[0], bp[2], sy_c - 0.5 * sh - 0.09, sy_c - 0.5 * sh - 0.02, 0.055, "WarmLampGlowDE",
                          segs=6, cap_top=True)
        # 6b) Cycle 7: Bright sun-catching crimson-red & cream striped retractable Markise awning over the
        #     veranda front (10 stripes, high-albedo canvas, deeper 0.40 m front valance + rolled cassette).
        au0, au1 = u0 + 0.30, u1 - 0.30
        y_cas = y_eave - 0.02
        add_beam_world(scene, (W(au0, v1 + 0.08, 0)[0], W(au0, v1 + 0.08, 0)[2]),
                       (W(au1, v1 + 0.08, 0)[0], W(au1, v1 + 0.08, 0)[2]),
                       y_cas - 0.07, y_cas + 0.09, 0.15, "MarkiseRedDE", 1.6)
        n_st = 10
        stub = (au1 - au0) / float(n_st)
        v_in, y_in = v1 + 0.17, y_eave + 0.00
        v_out, y_out = v1 + 4.65, y_eave - 0.34
        for k in range(n_st):
            ua = au0 + stub * k
            ub = ua + stub
            fmat = "MarkiseRedDE" if (k % 2 == 0) else "MarkiseCreamDE"
            a0 = W(ua, v_in, y_in); a1 = W(ub, v_in, y_in)
            b0 = W(ua, v_out, y_out); b1 = W(ub, v_out, y_out)
            add_quad_world(scene, a0, a1, b1, b0, fmat, 1.6, expected_n=(nx * 0.30, 1.0, nz * 0.30))
            add_quad_world(scene, (b1[0], y_out - 0.02, b1[2]), (b0[0], y_out - 0.02, b0[2]),
                           (a0[0], y_in - 0.02, a0[2]), (a1[0], y_in - 0.02, a1[2]),
                           fmat, 1.6, expected_n=(-nx * 0.30, -1.0, -nz * 0.30))
            # Bold striped front valance skirt hanging outside & in front of the pergola front beam (0.35 m drop)
            c0 = W(ua, v_out + 0.01, y_out); c1 = W(ub, v_out + 0.01, y_out)
            d0 = W(ua, v_out + 0.01, y_out - 0.35); d1 = W(ub, v_out + 0.01, y_out - 0.35)
            add_quad_world(scene, c0, c1, d1, d0, fmat, 1.6, expected_n=(nx, 0.0, nz))
            add_quad_world(scene, d1, d0, c0, c1, fmat, 1.6, expected_n=(-nx, 0.0, -nz))
        # Front square drop-bar & two slim folding arms under the awning
        fbar_l = W(au0, v_out, y_out - 0.02); fbar_r = W(au1, v_out, y_out - 0.02)
        add_beam_world(scene, (fbar_l[0], fbar_l[2]), (fbar_r[0], fbar_r[2]), y_out - 0.05, y_out - 0.01, 0.05,
                       "GalvSteelDE", 1.3)
        for ua_ in (au0 + 0.42, 0.5 * (au0 + au1), au1 - 0.42):
            pA = W(ua_, v1 + 0.14, 0); pB = W(ua_, v_out - 0.06, 0)
            add_sloped_beam(scene, (pA[0], pA[2]), y_eave - 0.11, (pB[0], pB[2]), y_out - 0.05, 0.045, 0.04,
                            "GalvSteelDE", 1.3)


def add_timber_pergola_deck(scene, fx, fz, ux, uz, nx, nz, u0, u1, v0, v1, deck_y, post_h=2.65,
                            n_bays=3, with_tables=True, parasol_mats=("ParasolCreamDE", "SailingCanvasBlueDE")):
    """Timber pergola & raised lakeside dining deck projecting outward from the veranda."""
    def W(u, v, y):
        return (fx + u * ux + v * nx, y, fz + u * uz + v * nz)

    yaw_f = math.degrees(math.atan2(uz, ux))
    c_u = 0.5 * (u0 + u1)
    c_v = 0.5 * (v0 + v1)
    # Timber deck slab with buried foundation skirt
    add_oriented_box(scene, W(c_u, c_v, 0)[0], W(c_u, c_v, 0)[2], yaw_f,
                     -0.5 * (u1 - u0), 0.5 * (u1 - u0), deck_y - 1.65, deck_y - 0.15,
                     -0.5 * (v1 - v0), 0.5 * (v1 - v0), "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
    add_oriented_box(scene, W(c_u, c_v, 0)[0], W(c_u, c_v, 0)[2], yaw_f,
                     -0.5 * (u1 - u0), 0.5 * (u1 - u0), deck_y - 0.16, deck_y,
                     -0.5 * (v1 - v0), 0.5 * (v1 - v0), "TimberDeckDE", uv_scale=1.7, skip_bottom=False)

    # Pergola posts: 2 rows (at building side v0+0.15 and lakeside edge v1-0.15)
    post_us = [u0 + (u1 - u0) * k / float(n_bays) for k in range(n_bays + 1)]
    for pu in post_us:
        for pv in (v0 + 0.15, v1 - 0.15):
            wx, _, wz = W(pu, pv, 0)
            add_oriented_box(scene, wx, wz, yaw_f, -0.105, 0.105, deck_y, deck_y + post_h, -0.105, 0.105,
                             "PavilionWoodDE", uv_scale=1.4)
        # Cross-beam along v connecting the two posts at top
        pb = W(pu, v0 + 0.05, 0)
        pe = W(pu, v1 + 0.25, 0)
        add_beam_world(scene, (pb[0], pb[2]), (pe[0], pe[2]), deck_y + post_h, deck_y + post_h + 0.20, 0.13,
                       "PavilionWoodDE", uv_scale=1.5)
    # Longitudinal top purlins along u on both post rows
    for pv in (v0 + 0.15, v1 - 0.15):
        pa = W(u0 - 0.25, pv, 0)
        pb = W(u1 + 0.25, pv, 0)
        add_beam_world(scene, (pa[0], pa[2]), (pb[0], pb[2]), deck_y + post_h + 0.20, deck_y + post_h + 0.34, 0.12,
                       "PavilionWoodDE", uv_scale=1.5)
    # Pergola roof slats spanning across u->v bay by bay
    n_slats = max(6, int(round((u1 - u0) / 0.72)))
    for k in range(n_slats + 1):
        us = u0 - 0.15 + (u1 - u0 + 0.30) * k / float(n_slats)
        pa = W(us, v0 - 0.05, 0)
        pb = W(us, v1 + 0.20, 0)
        add_beam_world(scene, (pa[0], pa[2]), (pb[0], pb[2]), deck_y + post_h + 0.34, deck_y + post_h + 0.43,
                       0.075, "TimberRailDE", uv_scale=1.5)

    # Terrace tables, chairs, parasols under pergola
    if with_tables:
        n_tab = 3
        for k in range(n_tab):
            tu = u0 + (u1 - u0) * (k + 0.5) / float(n_tab)
            tv = v0 + (v1 - v0) * (0.52 if k % 2 == 0 else 0.42)
            p = W(tu, tv, 0)
            pm = parasol_mats[k % len(parasol_mats)] if k % 2 == 0 else None
            add_terrace_table(scene, p[0], p[2], deck_y, radius=0.50, seats=3, seed=k + 11, parasol_mat=pm)


def add_perimeter_rail(scene, p0_xz, p1_xz, y0, height=1.02, post_step=2.2, mat="TimberRailDE"):
    """Simple timber post & two-rail handrail along shoreline/terrace edge."""
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.3:
        return
    add_beam_world(scene, p0_xz, p1_xz, y0 + height - 0.07, y0 + height, 0.095, mat, 1.5)
    add_beam_world(scene, p0_xz, p1_xz, y0 + 0.50, y0 + 0.56, 0.07, mat, 1.5)
    n_p = max(1, int(round(L / post_step)))
    for k in range(n_p + 1):
        t = k / float(n_p)
        rx = x0 + (x1 - x0) * t
        rz = z0 + (z1 - z0) * t
        add_cyl_world(scene, rx, rz, y0, y0 + height + 0.02, 0.055, mat, segs=5, uv_scale=1.4)


def add_bike_rack(scene, cx, cz, yaw_deg=0.0, loops=4, spacing=0.72, height=0.86, width=0.66):
    """Galvanized tubular inverted-U bicycle parking rack (German Fahrradbuegel)."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    gy = scene.ground_y(cx, cz)
    # Low concrete/paver base rail buried into ground
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * (loops - 1) * spacing - 0.16, 0.5 * (loops - 1) * spacing + 0.16,
                     gy - 0.35, gy + 0.045, -width * 0.5 - 0.05, width * 0.5 + 0.05,
                     "PierConcreteDE", uv_scale=1.5, skip_bottom=False)
    for k in range(loops):
        u_c = (k - 0.5 * (loops - 1)) * spacing
        # Two vertical legs + top crossbar (built with 3 box segments so corners are clean)
        for sgn_v in (-1.0, 1.0):
            wx = cx + u_c * cu + sgn_v * (width * 0.5) * vu
            wz = cz + u_c * su + sgn_v * (width * 0.5) * vv
            add_cyl_world(scene, wx, wz, gy - 0.10, gy + height, 0.026, "GalvSteelDE", segs=6, uv_scale=1.2)
        # Top bar
        p0 = (cx + u_c * cu - (width * 0.5) * vu, cz + u_c * su - (width * 0.5) * vv)
        p1 = (cx + u_c * cu + (width * 0.5) * vu, cz + u_c * su + (width * 0.5) * vv)
        add_beam_world(scene, p0, p1, gy + height - 0.04, gy + height + 0.03, 0.052, "GalvSteelDE", 1.2)


def add_waste_bin(scene, cx, cz, yaw_deg=0.0):
    """German public street/park waste bin on galvanized post with anthracite steel body & lid."""
    gy = scene.ground_y(cx, cz)
    # Grounded post (buried 0.25m) + mounting collar
    add_cyl_world(scene, cx, cz, gy - 0.25, gy + 0.92, 0.034, "GalvSteelDE", segs=8, uv_scale=1.4)
    # Anthracite steel bin body (octagonal cylinder) offset slightly forward
    r = math.radians(yaw_deg)
    bx = cx + 0.17 * math.cos(r)
    bz = cz + 0.17 * math.sin(r)
    add_cyl_world(scene, bx, bz, gy + 0.46, gy + 0.88, 0.20, "FurnDE_AnthraciteSteel", segs=10, uv_scale=1.5)
    # Sloped hood lid
    add_cyl_world(scene, bx, bz, gy + 0.88, gy + 0.96, 0.215, "FurnDE_AnthraciteSteel", segs=10, uv_scale=1.5,
                  r_top=0.12, cap_top=True)
    # Mounting band to post
    add_oriented_box(scene, cx + 0.08 * math.cos(r), cz + 0.08 * math.sin(r), yaw_deg,
                     -0.04, 0.04, gy + 0.62, gy + 0.72, -0.07, 0.07, "GalvSteelDE", uv_scale=1.3)


def add_trail_marker(scene, cx, cz, yaw_deg=0.0, height=1.12, block=None):
    """Fuldaseen / Fuldaaue park trail bollard + route marker plaque."""
    pt = dry_spot(scene, cx, cz, min_y=138.6, pad=0.65, block=block)
    if pt is None:
        return None
    cx, cz = pt
    gy = scene.ground_y(cx, cz)
    # Heavy timber/dark steel bollard post
    add_cyl_world(scene, cx, cz, gy - 0.35, gy + height, 0.085, "PavilionWoodDE", segs=8, uv_scale=1.4)
    # Domed dark cap
    add_cyl_world(scene, cx, cz, gy + height, gy + height + 0.07, 0.095, "PavilionRoofDE", segs=8, uv_scale=1.4,
                  r_top=0.05, cap_top=True)
    # Green reflective trail band around upper post
    add_cyl_world(scene, cx, cz, gy + height - 0.26, gy + height - 0.12, 0.089, "TrailGreenDE", segs=8, uv_scale=1.4)
    # Small green/white route sign plaque mounted on top facing yaw_deg
    r = math.radians(yaw_deg)
    fx, fz = math.cos(r), math.sin(r)
    px, pz = -fz, fx  # left axis
    sy0, sy1 = gy + height - 0.36, gy + height - 0.02
    # Sign board
    add_oriented_box(scene, cx + fx * 0.11, cz + fz * 0.11, yaw_deg, -0.015, 0.015, sy0, sy1, -0.26, 0.26,
                     "PavilionRoofDE", uv_scale=1.4)
    # Green face panels on both sides
    add_quad_world(scene, (cx + fx * 0.13 - px * 0.23, sy0 + 0.03, cz + fz * 0.13 - pz * 0.23),
                   (cx + fx * 0.13 + px * 0.23, sy0 + 0.03, cz + fz * 0.13 + pz * 0.23),
                   (cx + fx * 0.13 + px * 0.23, sy1 - 0.03, cz + fz * 0.13 + pz * 0.23),
                   (cx + fx * 0.13 - px * 0.23, sy1 - 0.03, cz + fz * 0.13 - pz * 0.23),
                   "TrailGreenDE", 1.4, expected_n=(fx, 0, fz))


def add_waiting_apron(scene, cx, cz, yaw_deg, width=3.2, length=5.2, block=None, with_tactile=True):
    """Thin concrete paver waiting apron for NVV bus stop, buried into ground & clear of asphalt.
    Cycle 3: adds a flush tactile-paving guide strip with 3 raised guide ribs along the road-side edge."""
    pt = dry_spot(scene, cx, cz, min_y=139.5, pad=2.0, block=block)
    if pt is None:
        return None
    cx, cz = pt
    gy_min = min(scene.ground_y(cx - 0.5 * width, cz - 0.5 * length),
                 scene.ground_y(cx + 0.5 * width, cz + 0.5 * length),
                 scene.ground_y(cx, cz))
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * length, 0.5 * length,
                     gy_min - 0.55, gy_min + 0.09, -0.5 * width, 0.5 * width,
                     "YardConcreteDE", uv_scale=2.0, skip_bottom=False)
    # 2 concrete edge kerb strips slightly raised
    for sgn in (-1.0, 1.0):
        add_oriented_box(scene, cx + sgn * 0.5 * width * (-math.sin(math.radians(yaw_deg))),
                         cz + sgn * 0.5 * width * math.cos(math.radians(yaw_deg)),
                         yaw_deg, -0.5 * length, 0.5 * length, gy_min - 0.4, gy_min + 0.11,
                         -0.05, 0.05, "PierConcreteDE", uv_scale=1.6, skip_bottom=False)
    if with_tactile:
        # Tactile paving guidance strip (0.36 m wide) inset along road-side edge (+v side)
        v_tac = 0.5 * width - 0.32
        yr = math.radians(yaw_deg)
        cu_r, su_r = math.cos(yr), math.sin(yr)
        vu_r, vv_r = -su_r, cu_r
        add_oriented_box(scene, cx + v_tac * vu_r, cz + v_tac * vv_r, yaw_deg,
                         -0.5 * length + 0.12, 0.5 * length - 0.12,
                         gy_min - 0.08, gy_min + 0.104, -0.18, 0.18,
                         "TactilePavingDE", uv_scale=1.8, skip_bottom=False)
        # 3 longitudinal raised tactile guide ribs
        for rv in (-0.10, 0.0, 0.10):
            add_oriented_box(scene, cx + (v_tac + rv) * vu_r, cz + (v_tac + rv) * vv_r, yaw_deg,
                             -0.5 * length + 0.20, 0.5 * length - 0.20,
                             gy_min + 0.104, gy_min + 0.118, -0.032, 0.032,
                             "TactilePavingDE", uv_scale=1.6, skip_bottom=False)
    return pt, gy_min + 0.09


def add_timetable_vitrine(scene, cx, cz, yaw_deg):
    """Cycle 3/4: NVV bus-stop timetable display vitrine (framed glass case + poster + hood).
    Cycle 4 additions:
      - Dark steel ribbed rear cladding panel (full height from footing to rain hood)
        so off-road approach directions see a finished back instead of bare frame.
      - Elevated route-number header blade (`SignRouteBladeDE`: NVV 10 | 16 FULDASEEN)
        mounted on top of the roof hood with dark metal backing frame.
    """
    gy = scene.ground_y(cx, cz)
    y_base = gy + 0.05
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu  # road-facing +v normal

    def P(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    # Buried concrete footing plinth
    add_oriented_box(scene, cx, cz, yaw_deg, -0.72, 0.72, gy - 0.45, y_base, -0.13, 0.13,
                     "PierConcreteDE", uv_scale=1.6, skip_bottom=False)
    # Two steel posts (buried into footing)
    for su in (-0.62, 0.62):
        px, _, pz = P(su, 0.0, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg,
                         -0.035, 0.035, y_base, gy + 2.06, -0.035, 0.035,
                         "PlaqueMetalDE", uv_scale=1.4)
    # Case back panel + dark ribbed rear cladding from footing to rain hood (Cycle 4)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.63, 0.63, gy + 0.16, gy + 2.07, -0.075, -0.025,
                     "DockDoorDE", uv_scale=1.8)
    # Horizontal dark-metal cladding ribs on rear face (-v side)
    for ry in (gy + 0.42, gy + 0.86, gy + 1.30, gy + 1.74):
        add_oriented_box(scene, cx, cz, yaw_deg, -0.64, 0.64, ry - 0.035, ry + 0.035,
                         -0.098, -0.062, "PavilionRoofDE", uv_scale=1.5)
    # Vertical rear seam battens
    for ru in (-0.32, 0.0, 0.32):
        px, _, pz = P(ru, -0.090, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.028, 0.028, gy + 0.16, gy + 2.05,
                         -0.022, 0.022, "PlaqueMetalDE", uv_scale=1.4)
    # Bottom/top/side frame rails
    for su in (-0.58, 0.58):
        px, _, pz = P(su, 0.0, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg,
                         -0.032, 0.032, gy + 0.92, gy + 2.05, -0.065, 0.045,
                         "PlaqueMetalDE", uv_scale=1.4)
    for yy in (gy + 0.93, gy + 2.02):
        add_oriented_box(scene, cx, cz, yaw_deg, -0.60, 0.60, yy - 0.03, yy + 0.03, -0.065, 0.045,
                         "PlaqueMetalDE", uv_scale=1.4)
    # Overhanging rain hood
    add_oriented_box(scene, cx, cz, yaw_deg, -0.68, 0.68, gy + 2.09, gy + 2.15, -0.08, 0.22,
                     "PavilionRoofDE", uv_scale=1.5, skip_bottom=False)
    # Timetable poster quad mounted on +v face, slightly recessed inside frame
    vq = 0.036
    p0 = P(-0.53, vq, gy + 1.01)
    p1 = P(0.53, vq, gy + 1.01)
    p2 = P(0.53, vq, gy + 1.96)
    p3 = P(-0.53, vq, gy + 1.96)
    add_sign_quad(scene, p0, p1, p2, p3, "SignTimetableDE", expected_n=(vu, 0, vv))
    # Glass cover pane slightly proud in front of the poster (reflective glazing)
    vg = 0.062
    g0 = P(-0.555, vg, gy + 0.98)
    g1 = P(0.555, vg, gy + 0.98)
    g2 = P(0.555, vg, gy + 1.99)
    g3 = P(-0.555, vg, gy + 1.99)
    add_quad_world(scene, g0, g1, g2, g3, "SkylightGlassDE", 1.0, expected_n=(vu, 0, vv))
    # Cycle 4: Route-number header blade mounted above rain hood (front & back readable)
    blade_y0, blade_y1 = gy + 2.19, gy + 2.54
    # Dark metal blade casing
    add_oriented_box(scene, cx, cz, yaw_deg, -0.64, 0.64, blade_y0, blade_y1, -0.045, 0.045,
                     "PlaqueMetalDE", uv_scale=1.5)
    # Two thin support brackets from rain hood
    for su in (-0.34, 0.34):
        px, _, pz = P(su, 0.0, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.028, 0.028, gy + 2.13, blade_y0 + 0.03,
                         -0.035, 0.035, "PlaqueMetalDE", uv_scale=1.4)
    # Route blade face (+v side) & rear info/route face (-v side)
    bp0 = P(-0.60, 0.049, blade_y0 + 0.025)
    bp1 = P(0.60, 0.049, blade_y0 + 0.025)
    bp2 = P(0.60, 0.049, blade_y1 - 0.025)
    bp3 = P(-0.60, 0.049, blade_y0 + (blade_y1 - blade_y0) - 0.025)
    add_sign_quad(scene, bp0, bp1, bp2, bp3, "SignRouteBladeDE", expected_n=(vu, 0, vv))
    # Rear face (readable when approaching from off-road / park side)
    br0 = P(0.60, -0.049, blade_y0 + 0.025)
    br1 = P(-0.60, -0.049, blade_y0 + 0.025)
    br2 = P(-0.60, -0.049, blade_y1 - 0.025)
    br3 = P(0.60, -0.049, blade_y1 - 0.025)
    add_sign_quad(scene, br0, br1, br2, br3, "SignRouteBladeDE", expected_n=(-vu, 0, -vv))


def add_mooring_bollard(scene, wx, wz, yaw_deg=0.0, top_above_water=1.16):
    """Cycle 4: Heavy timber lake mooring bollard / pile standing off slip-pier edge.
    Driven deep into the Bugasee lakebed (grounds the component -> 0 levitation),
    chamfered dark iron cap, side mooring ring & coiled hemp mooring rope."""
    gy_lake = min(scene.ground_y(wx, wz) - 0.85, 135.55)
    y_wl = WATER_Y
    y_top = y_wl + top_above_water
    # Heavy oak piling (tapered slightly toward top), buried well into lakebed
    add_cyl_world(scene, wx, wz, gy_lake, y_top, 0.155, "PavilionWoodDE", segs=8, uv_scale=1.6,
                  cap_top=True, r_top=0.132)
    # Dark iron top band + chamfered mushroom cap
    add_cyl_world(scene, wx, wz, y_top - 0.12, y_top + 0.005, 0.148, "PlaqueMetalDE", segs=8, uv_scale=1.5)
    add_cyl_world(scene, wx, wz, y_top, y_top + 0.075, 0.150, "PavilionRoofDE", segs=8, uv_scale=1.5,
                  r_top=0.085, cap_top=True)
    # Side iron mooring ring/cleat (oriented by yaw_deg, facing pier/lake)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    rx = wx + 0.16 * cu
    rz = wz + 0.16 * su
    add_oriented_box(scene, rx, rz, yaw_deg, -0.025, 0.025, y_top - 0.48, y_top - 0.26, -0.065, 0.065,
                     "PlaqueMetalDE", uv_scale=1.4)
    # Hanging iron ring loop (octagonal torus approximation using 6 short beams)
    ring_y = y_top - 0.37
    ring_r = 0.11
    ring_cx = rx + 0.055 * cu
    ring_cz = rz + 0.055 * su
    for k in range(6):
        a0 = math.tau * k / 6.0
        a1 = math.tau * (k + 1) / 6.0
        p0 = (ring_cx + ring_r * vu * math.cos(a0), ring_cz + ring_r * vv * math.cos(a0))
        p1 = (ring_cx + ring_r * vu * math.cos(a1), ring_cz + ring_r * vv * math.cos(a1))
        y0 = ring_y + ring_r * math.sin(a0)
        y1 = ring_y + ring_r * math.sin(a1)
        add_sloped_beam(scene, p0, y0, p1, y1, 0.032, 0.032, "DockDoorDE", uv_scale=1.4)
    # Coiled mooring rope lashed around piling near waterline (2 wraps)
    add_cyl_world(scene, wx, wz, y_wl + 0.16, y_wl + 0.24, 0.172, "MooringRopeDE", segs=8, uv_scale=1.4)
    add_cyl_world(scene, wx, wz, y_wl + 0.27, y_wl + 0.34, 0.170, "MooringRopeDE", segs=8, uv_scale=1.4)
    # Loose rope tail draped from wrap toward the water/pier side (+vu)
    tail_p0 = (wx + 0.16 * vu, wz + 0.16 * vv)
    tail_p1 = (wx + 0.52 * vu, wz + 0.52 * vv)
    add_sloped_beam(scene, tail_p0, y_wl + 0.30, tail_p1, y_wl + 0.05, 0.036, 0.036, "MooringRopeDE",
                    uv_scale=1.4)


def add_hill_map_board(scene, cx, cz, yaw_deg=218.5):
    """Cycle 4: Trailside park map & interpretive signboard at East Fuldaaue hill stair landing.
    Two heavy buried timber posts, sloped lectern board framed in dark timber with
    `SignHillMapDE` park map / trail interpretation face, and protective timber rain cap."""
    gy_pts = [scene.ground_y(cx, cz)]
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def W(u, v, y):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    for su_ in (-0.82, 0.82):
        for sv_ in (-0.22, 0.22):
            p = W(su_, sv_, 0)
            gy_pts.append(scene.ground_y(p[0], p[2]))
    gy_min = min(gy_pts)
    gy_c = scene.ground_y(cx, cz)
    # Buried stone/concrete footing pad leveled at lower hillside side
    pad_top = gy_min + 0.10
    add_oriented_box(scene, cx, cz, yaw_deg, -1.06, 1.06, gy_min - 0.85, pad_top, -0.34, 0.34,
                     "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
    # Two heavy timber posts buried into hillside and rising through board
    post_top = gy_c + 1.72
    for su_ in (-0.82, 0.82):
        px, _, pz = W(su_, 0.0, 0.0)
        g_loc = min(gy_min, scene.ground_y(px, pz)) - 0.65
        add_oriented_box(scene, px, pz, yaw_deg, -0.085, 0.085, g_loc, post_top, -0.085, 0.085,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # Horizontal cross-rails connecting posts (front & back of board)
    for y_rail in (gy_c + 0.88, gy_c + 1.58):
        px, _, pz = W(0.0, -0.06, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.94, 0.94, y_rail - 0.05, y_rail + 0.05,
                         -0.045, 0.045, "PavilionWoodDE", uv_scale=1.4)
    # Sloped lectern map board (tilted 14 deg toward viewer +v)
    tilt = math.radians(14.0)
    st, ct = math.sin(tilt), math.cos(tilt)
    bc_y = gy_c + 1.24
    # Board normal, up & right vectors for a flat panel tilted up toward sky
    up_v = (0.0, ct, 0.0)
    n_v = (vu * ct, -st, vv * ct)  # wait: tilt top back (-v) and bottom forward (+v)
    # Let's define board right = (cu,0,su), board up = (-vu*st, ct, -vv*st)? Let's set up vector tilted backward (-v*st, ct)
    up_vec = (-vu * st, ct, -vv * st)
    n_vec = (vu * ct, st, vv * ct)  # normal pointing out of front (+v) and slightly up

    def BP(u, v_along, off_n=0.0):
        px, _, pz = W(u, 0.0, 0.0)
        return (px + up_vec[0] * v_along + n_vec[0] * off_n,
                bc_y + up_vec[1] * v_along + n_vec[1] * off_n,
                pz + up_vec[2] * v_along + n_vec[2] * off_n)

    bw, bh = 0.90, 0.67  # half width & half height
    # Board dark timber casing / backing box (8 mm proud of map face)
    # Build backing quads & perimeter timber frame strips
    corners_back = [BP(-bw - 0.05, -bh - 0.05, -0.055), BP(bw + 0.05, -bh - 0.05, -0.055),
                    BP(bw + 0.05, bh + 0.05, -0.055), BP(-bw - 0.05, bh + 0.05, -0.055)]
    add_quad_world(scene, corners_back[0], corners_back[1], corners_back[2], corners_back[3],
                   "TimberDarkDE", 1.8, expected_n=(-n_vec[0], -n_vec[1], -n_vec[2]))
    # Side/edge thickness of backing panel
    for (ua_, va_), (ub_, vb_) in [((-bw - 0.05, -bh - 0.05), (bw + 0.05, -bh - 0.05)),
                                   ((bw + 0.05, -bh - 0.05), (bw + 0.05, bh + 0.05)),
                                   ((bw + 0.05, bh + 0.05), (-bw - 0.05, bh + 0.05)),
                                   ((-bw - 0.05, bh + 0.05), (-bw - 0.05, -bh - 0.05))]:
        q0 = BP(ua_, va_, -0.055); q1 = BP(ub_, vb_, -0.055)
        q2 = BP(ub_, vb_, 0.01); q3 = BP(ua_, va_, 0.01)
        add_quad_world(scene, q0, q1, q2, q3, "PavilionWoodDE", 1.5)
    # Map face (`SignHillMapDE`) on +n face
    m0 = BP(-bw, -bh, 0.015); m1 = BP(bw, -bh, 0.015); m2 = BP(bw, bh, 0.015); m3 = BP(-bw, bh, 0.015)
    add_sign_quad(scene, m0, m1, m2, m3, "SignHillMapDE",
                  expected_n=(n_vec[0], n_vec[1], n_vec[2]))
    # Perimeter dark timber frame strips around map face
    fw = 0.065
    fl = 0.032
    for va0, va1 in ((-bh - fw, -bh), (bh, bh + fw)):
        q0 = BP(-bw - fw, va0, fl); q1 = BP(bw + fw, va0, fl)
        q2 = BP(bw + fw, va1, fl); q3 = BP(-bw - fw, va1, fl)
        add_quad_world(scene, q0, q1, q2, q3, "PavilionWoodDE", 1.5,
                       expected_n=(n_vec[0], n_vec[1], n_vec[2]))
    for ua0, ua1 in ((-bw - fw, -bw), (bw, bw + fw)):
        q0 = BP(ua0, -bh - fw, fl); q1 = BP(ua1, -bh - fw, fl)
        q2 = BP(ua1, bh + fw, fl); q3 = BP(ua0, bh + fw, fl)
        add_quad_world(scene, q0, q1, q2, q3, "PavilionWoodDE", 1.5,
                       expected_n=(n_vec[0], n_vec[1], n_vec[2]))
    # Small pitched protective timber rain cap above board
    rc0 = BP(-1.04, bh + 0.11, -0.10); rc1 = BP(1.04, bh + 0.11, -0.10)
    rc2 = BP(1.04, bh + 0.09, 0.24); rc3 = BP(-1.04, bh + 0.09, 0.24)
    add_quad_world(scene, rc0, rc1, rc2, rc3, "PavilionRoofDE", 1.8, expected_n=(0.0, 1.0, 0.0))
    # Small top fascia board with 'AUSSICHTSPUNKT' visual header bar (PavilionWoodDE)
    h0 = BP(-0.98, bh + 0.13, 0.22); h1 = BP(0.98, bh + 0.13, 0.22)
    h2 = BP(0.98, bh + 0.19, 0.20); h3 = BP(-0.98, bh + 0.19, 0.20)
    add_quad_world(scene, h0, h1, h2, h3, "PavilionWoodDE", 1.6, expected_n=(n_vec[0], n_vec[1] * 0.5, n_vec[2]))


def add_yard_line_quad(scene, a_xz, b_xz, width, mat, lift=0.016, step=1.6):
    """Emit terrain-hugging painted yard stripe from a_xz to b_xz (subdivided along length)."""
    x0, z0 = a_xz
    x1, z1 = b_xz
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.05:
        return
    px, pz = -dz / L * (0.5 * width), dx / L * (0.5 * width)
    n = max(1, int(math.ceil(L / step)))
    for i in range(n):
        t0, t1 = i / float(n), (i + 1) / float(n)
        ax, az = x0 + dx * t0, z0 + dz * t0
        bx, bz = x0 + dx * t1, z0 + dz * t1
        p00 = (ax - px, scene.ground_y(ax - px, az - pz) + lift, az - pz)
        p10 = (bx - px, scene.ground_y(bx - px, bz - pz) + lift, bz - pz)
        p11 = (bx + px, scene.ground_y(bx + px, bz + pz) + lift, bz + pz)
        p01 = (ax + px, scene.ground_y(ax + px, az + pz) + lift, az + pz)
        add_quad_world(scene, p00, p10, p11, p01, mat, 1.6, expected_n=(0, 1, 0))


def add_yard_bay_zone(scene, cx, cz, yaw_deg, bays=2, bay_w=2.5, bay_d=4.6,
                      hatch_side="-u", hatch_w=0.9, line_mat="PaintLineWhiteDE",
                      edge_mat="PaintLineYellowDE"):
    """Cycle 4: Industrial yard painted parking bays + blue safety-hatch apron strip."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    hd = 0.5 * bay_d
    hw = 0.5 * bays * bay_w
    # Front & back bay boundary lines (along v)
    add_yard_line_quad(scene, P(-hd, -hw - 0.08), P(-hd, hw + 0.08), 0.14, line_mat)
    add_yard_line_quad(scene, P(hd, -hw - 0.08), P(hd, hw + 0.08), 0.14, line_mat)
    # Perpendicular bay divider lines (along u)
    for k in range(bays + 1):
        v_k = -hw + k * bay_w
        add_yard_line_quad(scene, P(-hd, v_k), P(hd, v_k), 0.14, line_mat)
    # Optional yellow safety edge line & blue hatched pedestrian apron along hatch_side
    sgn = -1.0 if hatch_side == "-u" else 1.0
    u_in = sgn * hd
    u_out = sgn * (hd + 1.12)
    if sgn < 0:
        u_a, u_b = u_out, u_in
    else:
        u_a, u_b = u_in, u_out
    # Double boundary lines of the hatched strip
    add_yard_line_quad(scene, P(u_out, -hw - 0.08), P(u_out, hw + 0.08), 0.12, edge_mat)
    add_yard_line_quad(scene, P(u_in, -hw - 0.08), P(u_in, hw + 0.08), 0.12, edge_mat)
    # Diagonal blue hatch strokes across the strip every ~1.05 m
    n_h = max(2, int(round((2.0 * hw) / 1.05)))
    for k in range(n_h):
        v_k = -hw + (k + 0.5) * (2.0 * hw / n_h)
        add_yard_line_quad(scene, P(u_out + 0.12, v_k - 0.38), P(u_in - 0.12, v_k + 0.38),
                           0.18, "PaintHatchBlueDE", lift=0.017, step=1.2)


def add_yard_hatch_corridor(scene, a_xz, b_xz, width=0.9, mat="PaintHatchBlueDE",
                            edge_mat="PaintLineYellowDE"):
    """Cycle 4: Painted blue/white pedestrian safety corridor between yard bays."""
    x0, z0 = a_xz
    x1, z1 = b_xz
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 0.8:
        return
    ux, uz = dx / L, dz / L
    px, pz = -uz * (0.5 * width), ux * (0.5 * width)
    # Yellow/white outer corridor edge lines
    add_yard_line_quad(scene, (x0 - px, z0 - pz), (x1 - px, z1 - pz), 0.10, edge_mat)
    add_yard_line_quad(scene, (x0 + px, z0 + pz), (x1 + px, z1 + pz), 0.10, edge_mat)
    # Diagonal blue hatch stripes along corridor
    n = max(2, int(round(L / 1.25)))
    for k in range(n):
        t0 = (k + 0.18) / n
        t1 = (k + 0.82) / n
        ax, az = x0 + dx * t0 - px * 0.88, z0 + dz * t0 - pz * 0.88
        bx, bz = x0 + dx * t1 + px * 0.88, z0 + dz * t1 + pz * 0.88
        add_yard_line_quad(scene, (ax, az), (bx, bz), 0.17, mat, lift=0.017, step=1.2)


def add_veranda_pergola_stairs_and_ramp(scene, fx, fz, ux, uz, nx, nz,
                                        u0=13.0, u1=24.5, v_seam=3.61,
                                        y_veranda=139.64, y_deck=139.40):
    """Cycle 4: Closed 2-riser timber stair flight bridging the 0.24 m step between
    main veranda floor (139.64 m) and pergola dining deck (139.40 m), plus an
    accessible timber transition ramp along the south edge (opening in south rail)
    landing flush on the dry slope at u=27.42."""
    def W(u, v, y=0.0):
        return (fx + u * ux + v * nx, y, fz + u * uz + v * nz)

    yaw_f = math.degrees(math.atan2(uz, ux))
    cu, su = ux, uz
    vu, vv = nx, nz
    # 1) Closed full-width 2-step timber stair flight across u=u0..u1, projecting from
    #    veranda edge v=3.60 to pergola deck edge v=3.62..4.04 (two 0.12 m risers + 0.22 m treads)
    n_tread = 2
    tread_d = 0.22
    for k in range(n_tread):
        top_y = y_veranda - (k + 1) * 0.12   # 139.52, then 139.40
        v_a = v_seam + k * tread_d
        v_b = v_a + tread_d + (0.02 if k == n_tread - 1 else 0.0)
        # Closed vertical riser board (full flight width)
        riser_x, _, riser_z = W(0.5 * (u0 + u1), v_a - 0.015, 0.0)
        add_oriented_box(scene, riser_x, riser_z, yaw_f,
                         -0.5 * (u1 - u0), 0.5 * (u1 - u0),
                         top_y - 0.14, top_y + 0.005, -0.032, 0.032,
                         "TimberDarkDE", uv_scale=1.6)
        # Solid step tread slab (overhangs riser slightly for crisp shadow line)
        vc = 0.5 * (v_a - 0.02 + v_b)
        hw_v = 0.5 * (v_b - (v_a - 0.02))
        c_x, _, c_z = W(0.5 * (u0 + u1), vc, 0.0)
        add_oriented_box(scene, c_x, c_z, yaw_f,
                         -0.5 * (u1 - u0) - 0.02, 0.5 * (u1 - u0) + 0.02,
                         top_y - 0.075, top_y + 0.02, -hw_v, hw_v,
                         "VerandaFloorDE" if k == 0 else "TimberDeckDE", uv_scale=1.6,
                         skip_bottom=False)
    # Clean dark timber skirt board along bottom of stair flight where it meets pergola deck
    sk_x, _, sk_z = W(0.5 * (u0 + u1), v_seam, 0.0)
    add_oriented_box(scene, sk_x, sk_z, yaw_f, -0.5 * (u1 - u0), 0.5 * (u1 - u0),
                     y_deck - 0.16, y_deck + 0.03, -0.05, 0.05, "TimberDarkDE", uv_scale=1.6)
    # Low timber nosing/edge trim along top of veranda seam
    for k in range(6):
        ua = u0 + (u1 - u0) * k / 6.0 + 0.10
        ub = u0 + (u1 - u0) * (k + 1) / 6.0 - 0.10
        px, _, pz = W(0.5 * (ua + ub), v_seam - 0.03, 0.0)
        add_oriented_box(scene, px, pz, yaw_f, -0.5 * (ub - ua), 0.5 * (ub - ua),
                         y_veranda - 0.025, y_veranda + 0.015, -0.045, 0.045,
                         "TimberRailDE", uv_scale=1.5, skip_bottom=False)
    # 2) South-edge accessible timber transition ramp:
    #    starts flush at pergola deck edge u=24.5, v=5.55..6.85 (width 1.30 m, clear opening 1.7 m
    #    in south perimeter rail at v=5.35..7.05), climbs gently 10% from y_deck=139.40 at u=24.5
    #    to terrain landing 139.69 at u=27.42 (L=2.92 m).
    v_c = 6.20
    ramp_w = 1.30
    ramp_len = 2.90
    n_seg = 5
    for k in range(n_seg):
        u_a = u1 + ramp_len * k / float(n_seg)
        u_b = u1 + ramp_len * (k + 1) / float(n_seg)
        uc_r = 0.5 * (u_a + u_b)
        ya = y_deck + (139.69 - y_deck) * (k / float(n_seg))
        yb = y_deck + (139.69 - y_deck) * ((k + 1) / float(n_seg))
        ym = 0.5 * (ya + yb)
        seg_L = math.hypot(u_b - u_a, yb - ya)
        slope_deg = math.degrees(math.atan2(yb - ya, u_b - u_a))
        # Ramp deck surface (sloped box)
        wa = W(u_a, v_c, 0.0)
        wb = W(u_b, v_c, 0.0)
        add_sloped_beam(scene, (wa[0], wa[2]), ya, (wb[0], wb[2]), yb,
                        ramp_w, 0.09, "TimberDeckDE", uv_scale=1.5)
        # Solid side skirt boards (closed beneath ramp deck down to buried ground)
        for sv in (-0.5 * ramp_w + 0.045, 0.5 * ramp_w - 0.045):
            p_a = W(uc_r, v_c + sv, 0.0)
            # build vertical skirt box along slope using sloped beam rotated? Use vertical side wall box
            add_oriented_box(scene, p_a[0], p_a[2], yaw_f,
                             -0.5 * (u_b - u_a) - 0.02, 0.5 * (u_b - u_a) + 0.02,
                             ym - 0.86, ym + 0.03, -0.035, 0.035,
                             "TimberDarkDE", uv_scale=1.6, skip_bottom=False)
        # Anti-slip transverse timber cleats on ramp deck every segment
        px_c, _, pz_c = W(uc_r, v_c, 0.0)
        add_oriented_box(scene, px_c, pz_c, math.degrees(math.atan2(vv, vu)),
                         -0.5 * ramp_w + 0.06, 0.5 * ramp_w - 0.06,
                         ym + 0.03, ym + 0.055, -0.045, 0.045,
                         "TimberRailDE", uv_scale=1.5, skip_bottom=False)
    # Top landing pad at u=27.42 (buried stone/concrete landing flush with slope at 139.69)
    lx_p, _, lz_p = W(27.42 + 0.55, v_c, 0.0)
    add_oriented_box(scene, lx_p, lz_p, yaw_f, -0.72, 0.72, 138.25, 139.70, -ramp_w * 0.5 - 0.12, ramp_w * 0.5 + 0.12,
                     "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
    add_oriented_box(scene, lx_p, lz_p, yaw_f, -0.68, 0.68, 139.62, 139.72, -ramp_w * 0.5 - 0.06, ramp_w * 0.5 + 0.06,
                     "TimberDeckDE", uv_scale=1.6, skip_bottom=False)
    # Short timber handrail on north side of ramp (v_c - ramp_w/2)
    v_rail = v_c - 0.5 * ramp_w + 0.05
    for k in (0, 2, 4):
        u_r = u1 + ramp_len * k / float(n_seg)
        yr = y_deck + (139.69 - y_deck) * (k / float(n_seg))
        px, _, pz = W(u_r, v_rail, 0.0)
        add_oriented_box(scene, px, pz, yaw_f, -0.055, 0.055, yr - 0.20, yr + 0.92, -0.055, 0.055,
                         "TimberRailDE", uv_scale=1.4, skip_bottom=False)
    rp0 = W(u1, v_rail, 0.0)
    rp1 = W(u1 + ramp_len, v_rail, 0.0)
    add_sloped_beam(scene, (rp0[0], rp0[2]), y_deck + 0.88,
                    (rp1[0], rp1[2]), 139.69 + 0.88, 0.095, 0.095, "TimberRailDE", uv_scale=1.5)
    add_sloped_beam(scene, (rp0[0], rp0[2]), y_deck + 0.46,
                    (rp1[0], rp1[2]), 139.69 + 0.46, 0.075, 0.075, "TimberRailDE", uv_scale=1.5)


def add_lower_terrace_bench(scene, wx, wz, yaw_deg, block=4):
    """Small stone/timber viewing pad + German park bench on hillside mid-slope."""
    pt = dry_spot(scene, wx, wz, min_y=146.0, max_y=152.0, pad=1.4, block=block)
    if pt is None:
        return None
    cx, cz = pt
    gy = scene.ground_y(cx, cz)
    # Stepped stone retaining pad buried uphill, level top
    add_oriented_box(scene, cx, cz, yaw_deg, -1.65, 1.65, gy - 1.5, gy + 0.12, -1.15, 1.15,
                     "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
    # Timber deck surface on pad
    add_oriented_box(scene, cx, cz, yaw_deg, -1.55, 1.55, gy + 0.12, gy + 0.18, -1.05, 1.05,
                     "TimberDeckDE", uv_scale=1.6, skip_bottom=False)
    # Two low timber side edge posts + rails behind bench
    furniture_de.add_german_park_bench(scene, pos_xz=(cx, cz), yaw=yaw_deg, base_y=None, length=1.8)
    return pt


# ==============================================================================
# Custom wooden pier, boardwalk, footbridge, pavilion & viewpoint builders
# ==============================================================================

def add_timber_pier(scene, path_xz, deck_y=DECK_Y, width=2.4, head_len=0.0, head_width=None,
                    with_railings=True, rail_sides=("L", "R"), piling_step=3.6):
    """
    Build a wooden viewing pier strictly above water (deck_y ~138.50) with timber
    pilings driven deep into lakebed/terrain (buried footings), stringers, plank decking,
    and timber railings with posts/handrails.
    """
    if len(path_xz) < 2:
        return
    head_width = head_width or (width * 1.9)
    # 1) Pilings & stringers along segments
    for si in range(len(path_xz) - 1):
        p0, p1 = path_xz[si], path_xz[si + 1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.1:
            continue
        yaw = math.degrees(math.atan2(dz, dx))
        px, pz = -dz / L, dx / L
        mid = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))

        add_oriented_box(scene, mid[0], mid[1], yaw, -0.5 * L, 0.5 * L,
                         deck_y - 0.16, deck_y, -0.5 * width, 0.5 * width,
                         "TimberDeckDE", uv_scale=1.8, skip_bottom=False)
        for sgn in (-0.36, 0.36):
            add_oriented_box(scene, mid[0] + px * sgn * width, mid[1] + pz * sgn * width,
                             yaw, -0.5 * L, 0.5 * L,
                             deck_y - 0.34, deck_y - 0.16,
                             -0.11, 0.11, "TimberDarkDE", uv_scale=1.8, skip_bottom=True)

        n_p = max(1, int(round(L / piling_step)))
        for k in range(n_p + 1):
            t = k / float(n_p)
            wx = p0[0] + (p1[0] - p0[0]) * t
            wz = p0[1] + (p1[1] - p0[1]) * t
            gy = scene.ground_y(wx, wz)
            pile_bot = min(gy - 0.85, 135.55)
            for sgn in (-0.44, 0.44):
                px_w = wx + px * sgn * width
                pz_w = wz + pz * sgn * width
                add_cyl_world(scene, px_w, pz_w, pile_bot, deck_y - 0.10, 0.13, "TimberDarkDE",
                              segs=6, uv_scale=1.6, cap_top=True, cap_bottom=False)
            if k == n_p or (k % 2 == 0):
                bx0 = (wx - px * 0.56 * width, wz - pz * 0.56 * width)
                bx1 = (wx + px * 0.56 * width, wz + pz * 0.56 * width)
                add_beam_world(scene, bx0, bx1, deck_y - 0.42, deck_y - 0.18, 0.14, "TimberDarkDE", uv_scale=1.6)

        if with_railings:
            for side in rail_sides:
                sgn = -1.0 if side == "L" else 1.0
                ox, oz = px * sgn * (0.5 * width - 0.10), pz * sgn * (0.5 * width - 0.10)
                q0 = (p0[0] + ox, p0[1] + oz)
                q1 = (p1[0] + ox, p1[1] + oz)
                add_beam_world(scene, q0, q1, deck_y + 0.96, deck_y + 1.06, 0.10, "TimberRailDE", uv_scale=1.5)
                add_beam_world(scene, q0, q1, deck_y + 0.50, deck_y + 0.56, 0.07, "TimberRailDE", uv_scale=1.5)
                n_rp = max(1, int(round(L / 6.0)))
                for k in range(n_rp + 1):
                    t = k / float(n_rp)
                    rx = q0[0] + (q1[0] - q0[0]) * t
                    rz = q0[1] + (q1[1] - q0[1]) * t
                    add_cyl_world(scene, rx, rz, deck_y - 0.05, deck_y + 1.04, 0.055, "TimberRailDE",
                                  segs=6, uv_scale=1.6, cap_top=True, cap_bottom=False)

    # 2) Widened T-head / end platform
    if head_len > 0.0:
        ex, ez = path_xz[-1]
        px_prev, pz_prev = path_xz[-2]
        dx, dz = ex - px_prev, ez - pz_prev
        L = max(0.01, math.hypot(dx, dz))
        ux, uz = dx / L, dz / L
        vx, vz = -uz, ux
        cx = ex + ux * (0.5 * head_len)
        cz = ez + uz * (0.5 * head_len)
        yaw = math.degrees(math.atan2(uz, ux))
        add_oriented_box(scene, cx, cz, yaw, -0.5 * head_len - 0.4, 0.5 * head_len + 0.4,
                         deck_y - 0.16, deck_y, -0.5 * head_width, 0.5 * head_width,
                         "TimberDeckDE", uv_scale=1.8, skip_bottom=False)
        add_oriented_box(scene, cx, cz, yaw, -0.5 * head_len, 0.5 * head_len,
                         deck_y - 0.34, deck_y - 0.16, -0.42 * head_width, 0.42 * head_width,
                         "TimberDarkDE", uv_scale=1.8, skip_bottom=True)
        for cu in (-0.40, 0.40):
            for cv in (-0.42, 0.42):
                wx = cx + cu * head_len * ux + cv * head_width * vx
                wz = cz + cu * head_len * uz + cv * head_width * vz
                gy = scene.ground_y(wx, wz)
                add_cyl_world(scene, wx, wz, min(gy - 0.85, 135.55), deck_y - 0.08, 0.14, "TimberDarkDE",
                              segs=6, uv_scale=1.6, cap_top=True)
        for sgn, frac in ((-1.0, 0.46), (1.0, 0.46)):
            off = sgn * frac * head_width
            q0 = (ex + vx * off, ez + vz * off)
            q1 = (ex + head_len * ux + vx * off, ez + head_len * uz + vz * off)
            add_beam_world(scene, q0, q1, deck_y + 0.96, deck_y + 1.06, 0.10, "TimberRailDE", 1.5)
            add_beam_world(scene, q0, q1, deck_y + 0.50, deck_y + 0.56, 0.07, "TimberRailDE", 1.5)
            for k in (0.0, 1.0):
                rx = q0[0] + (q1[0] - q0[0]) * k
                rz = q0[1] + (q1[1] - q0[1]) * k
                add_cyl_world(scene, rx, rz, deck_y - 0.05, deck_y + 1.04, 0.055, "TimberRailDE", segs=6)
        fx = ex + head_len * ux
        fz = ez + head_len * uz
        r0 = (fx - vx * 0.46 * head_width, fz - vz * 0.46 * head_width)
        r1 = (fx + vx * 0.46 * head_width, fz + vz * 0.46 * head_width)
        add_beam_world(scene, r0, r1, deck_y + 0.96, deck_y + 1.06, 0.10, "TimberRailDE", 1.5)
        add_beam_world(scene, r0, r1, deck_y + 0.50, deck_y + 0.56, 0.07, "TimberRailDE", 1.5)
        for k in (0.0, 1.0):
            rx = r0[0] + (r1[0] - r0[0]) * k
            rz = r0[1] + (r1[1] - r0[1]) * k
            add_cyl_world(scene, rx, rz, deck_y - 0.05, deck_y + 1.04, 0.055, "TimberRailDE", segs=6)
        for sgn in (-1.0, 1.0):
            bx = r0[0] + (r1[0] - r0[0]) * (0.5 + 0.42 * sgn)
            bz = r0[1] + (r1[1] - r0[1]) * (0.5 + 0.42 * sgn)
            add_cyl_world(scene, bx, bz, deck_y, deck_y + 0.55, 0.11, "TimberDarkDE", segs=8)


def add_shore_ramp(scene, p_shore, p_deck, deck_y=DECK_Y, width=1.9):
    """Timber/stone stepped access ramp connecting dry shore to pier deck."""
    sx, sz = p_shore
    dx_p, dz_p = p_deck
    shore_y = scene.ground_y(sx, sz)
    if shore_y <= deck_y + 0.08:
        add_oriented_box(scene, 0.5 * (sx + dx_p), 0.5 * (sz + dz_p),
                         math.degrees(math.atan2(dz_p - sz, dx_p - sx)),
                         0.0, math.hypot(dx_p - sx, dz_p - sz),
                         min(shore_y, deck_y) - 0.5, max(shore_y, deck_y) + 0.06,
                         -0.5 * width, 0.5 * width, "PierConcreteDE", uv_scale=1.5)
        return
    n_steps = max(2, int(math.ceil((shore_y - deck_y) / 0.18)))
    dx, dz = dx_p - sx, dz_p - sz
    L = max(0.5, math.hypot(dx, dz))
    yaw = math.degrees(math.atan2(dz, dx))
    step_len = L / float(n_steps)
    for i in range(n_steps):
        t = (i + 0.5) / float(n_steps)
        cx = sx + dx * t
        cz = sz + dz * t
        top_y = shore_y + (deck_y - shore_y) * ((i + 1) / float(n_steps)) + 0.12
        bot_y = min(scene.ground_y(cx, cz) - 0.45, deck_y - 0.35)
        add_oriented_box(scene, cx, cz, yaw, -0.5 * step_len - 0.02, 0.5 * step_len + 0.02,
                         bot_y, top_y, -0.5 * width, 0.5 * width, "TimberDeckDE", uv_scale=1.5, skip_bottom=False)


def add_boardwalk_on_land(scene, pts_xz, width=1.7, deck_mat="TimberDeckDE"):
    """Timber boardwalk laid along dry/edge shore paths with buried footings."""
    for i in range(len(pts_xz) - 1):
        p0, p1 = pts_xz[i], pts_xz[i + 1]
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dz)
        if L < 0.2:
            continue
        yaw = math.degrees(math.atan2(dz, dx))
        px, pz = -dz / L, dx / L
        n_sub = max(1, int(round(L / 8.8)))
        for k in range(n_sub):
            t0, t1 = k / float(n_sub), (k + 1) / float(n_sub)
            x0, z0 = p0[0] + dx * t0, p0[1] + dz * t0
            x1, z1 = p0[0] + dx * t1, p0[1] + dz * t1
            cx, cz = 0.5 * (x0 + x1), 0.5 * (z0 + z1)
            gy0 = scene.ground_y(x0, z0)
            gy1 = scene.ground_y(x1, z1)
            gy = max(gy0, gy1)
            if gy < 138.15:
                continue
            seg_L = math.hypot(x1 - x0, z1 - z0)
            top_y = gy + 0.11
            add_oriented_box(scene, cx, cz, yaw, -0.5 * seg_L, 0.5 * seg_L,
                             top_y - 0.10, top_y, -0.5 * width, 0.5 * width, deck_mat, uv_scale=1.6, skip_bottom=False)
            f0 = (x0 - px * 0.4 * width, z0 - pz * 0.4 * width)
            f1 = (x0 + px * 0.4 * width, z0 + pz * 0.4 * width)
            add_beam_world(scene, f0, f1, gy - 0.55, top_y - 0.10, 0.14, "TimberDarkDE", uv_scale=1.5)


def add_arched_footbridge(scene, p_start, p_end, deck_y_start=139.65, deck_y_end=139.45,
                          arch_peak=140.95, width=2.6, n_spans=6):
    """Timber arched park footbridge across south Bugasee inlet with buried trestle pilings."""
    x0, z0 = p_start
    x1, z1 = p_end
    dx, dz = x1 - x0, z1 - z0
    L = math.hypot(dx, dz)
    if L < 2.0:
        return
    ux, uz = dx / L, dz / L
    vx, vz = -uz, ux
    yaw = math.degrees(math.atan2(uz, ux))

    def deck_y_at(t):
        base = deck_y_start + (deck_y_end - deck_y_start) * t
        return base + (arch_peak - 0.5 * (deck_y_start + deck_y_end)) * 4.0 * t * (1.0 - t)

    for i in range(n_spans):
        t0, t1 = i / float(n_spans), (i + 1) / float(n_spans)
        tm = 0.5 * (t0 + t1)
        cx = x0 + dx * tm
        cz = z0 + dz * tm
        ym = deck_y_at(tm)
        seg_L = L / float(n_spans)
        add_oriented_box(scene, cx, cz, yaw, -0.5 * seg_L - 0.02, 0.5 * seg_L + 0.02,
                         ym - 0.17, ym, -0.5 * width, 0.5 * width, "TimberDeckDE", uv_scale=1.5, skip_bottom=False)
        for sgn in (-0.40, 0.40):
            add_oriented_box(scene, cx + vx * sgn * width, cz + vz * sgn * width, yaw,
                             -0.5 * seg_L, 0.5 * seg_L,
                             ym - 0.52, ym - 0.17, -0.12, 0.12, "TimberDarkDE", uv_scale=1.5, skip_bottom=True)
        for side in (-1.0, 1.0):
            ox, oz = vx * side * (0.5 * width - 0.10), vz * side * (0.5 * width - 0.10)
            q0 = (x0 + dx * t0 + ox, z0 + dz * t0 + oz)
            q1 = (x0 + dx * t1 + ox, z0 + dz * t1 + oz)
            y_l0, y_l1 = deck_y_at(t0), deck_y_at(t1)
            add_quad_world(scene, (q0[0], y_l0 + 0.92, q0[1]), (q1[0], y_l1 + 0.92, q1[1]),
                           (q1[0], y_l1 + 1.02, q1[1]), (q0[0], y_l0 + 1.02, q0[1]),
                           "TimberRailDE", 1.5, expected_n=(0, 1, 0))
            add_quad_world(scene, (q0[0], y_l0 + 0.46, q0[1]), (q1[0], y_l1 + 0.46, q1[1]),
                           (q1[0], y_l1 + 0.52, q1[1]), (q0[0], y_l0 + 0.52, q0[1]),
                           "TimberRailDE", 1.5, expected_n=(0, 1, 0))
            for dy in (0.92, 0.46):
                add_quad_world(scene, (q0[0], y_l0 + dy, q0[1]), (q1[0], y_l1 + dy, q1[1]),
                               (q1[0], y_l1 + dy + 0.10, q1[1]), (q0[0], y_l0 + dy + 0.10, q0[1]),
                               "TimberRailDE", 1.5, expected_n=(vx * side, 0, vz * side))
            if i % 2 == 0:
                add_cyl_world(scene, q0[0], q0[1], y_l0 - 0.10, y_l0 + 1.04, 0.055, "TimberRailDE", segs=6)
                if i == n_spans - 1:
                    add_cyl_world(scene, q1[0], q1[1], y_l1 - 0.10, y_l1 + 1.04, 0.055, "TimberRailDE", segs=6)

    for k in range(1, n_spans):
        t = k / float(n_spans)
        cx = x0 + dx * t
        cz = z0 + dz * t
        ym = deck_y_at(t)
        gy = scene.ground_y(cx, cz)
        pile_bot = min(gy - 0.95, 135.45)
        for sgn in (-0.42, 0.42):
            wx = cx + vx * sgn * width
            wz = cz + vz * sgn * width
            add_cyl_world(scene, wx, wz, pile_bot, ym - 0.18, 0.16, "TimberDarkDE", segs=7)
        if k % 2 == 1:
            b0 = (cx - vx * 0.55 * width, cz - vz * 0.55 * width)
            b1 = (cx + vx * 0.55 * width, cz + vz * 0.55 * width)
            add_beam_world(scene, b0, b1, ym - 0.55, ym - 0.30, 0.16, "TimberDarkDE", 1.5)

    for pt, dy_end, sgn in ((p_start, deck_y_start, -1.0), (p_end, deck_y_end, 1.0)):
        gy = scene.ground_y(*pt)
        add_oriented_box(scene, pt[0] - sgn * ux * 0.8, pt[1] - sgn * uz * 0.8,
                         yaw, -0.9, 0.9, gy - 1.2, max(gy + 0.10, dy_end - 0.2),
                         -0.65 * width, 0.65 * width, "PierConcreteDE", uv_scale=1.4, skip_bottom=False)


def add_viewing_gazebo(scene, cx, cz, base_y, radius=2.6, post_h=2.65, roof_h=1.55, yaw_offset_deg=22.5):
    """Open hexagonal timber gazebo / birdwatching lookout with buried foundation posts."""
    n_sides = 6
    add_cyl_world(scene, cx, cz, min(base_y - 1.4, scene.ground_y(cx, cz) - 1.2), base_y,
                  radius + 0.35, "PierConcreteDE", segs=6, uv_scale=1.5, cap_top=True)
    add_cyl_world(scene, cx, cz, base_y, base_y + 0.14, radius + 0.15, "TimberDeckDE", segs=6, uv_scale=1.5, cap_top=True)
    floor_y = base_y + 0.14
    top_y = floor_y + post_h
    apex_y = top_y + roof_h

    for i in range(n_sides):
        ang = math.radians(yaw_offset_deg + i * 360.0 / n_sides)
        px = cx + (radius - 0.12) * math.cos(ang)
        pz = cz + (radius - 0.12) * math.sin(ang)
        add_cyl_world(scene, px, pz, floor_y, top_y, 0.11, "PavilionWoodDE", segs=8, uv_scale=1.5)
        ang2 = math.radians(yaw_offset_deg + (i + 1) * 360.0 / n_sides)
        qx = cx + (radius - 0.12) * math.cos(ang2)
        qz = cz + (radius - 0.12) * math.sin(ang2)
        add_beam_world(scene, (px, pz), (qx, qz), floor_y + 0.52, floor_y + 0.60, 0.08, "TimberRailDE", 1.4)
        add_beam_world(scene, (px, pz), (qx, qz), floor_y + 0.92, floor_y + 1.00, 0.09, "TimberRailDE", 1.4)
        add_beam_world(scene, (px, pz), (qx, qz), top_y - 0.12, top_y + 0.04, 0.14, "TimberDarkDE", 1.4)
        ex, ez = (px + qx) * 0.5, (pz + qz) * 0.5
        nx, nz = (ex - cx), (ez - cz)
        nl = max(0.01, math.hypot(nx, nz))
        nx, nz = nx / nl, nz / nl
        add_quad_world(scene, (px, top_y + 0.04, pz), (qx, top_y + 0.04, qz),
                       (cx, apex_y, cz), (cx, apex_y, cz),
                       "PavilionRoofDE", 1.8, expected_n=(nx * 0.55, 1.0, nz * 0.55))
    piling_bot = min(scene.ground_y(cx, cz) - 0.85, 135.55)
    add_cyl_world(scene, cx, cz, piling_bot, apex_y + 0.20, 0.14, "PavilionWoodDE", segs=8, uv_scale=1.5)
    add_cyl_world(scene, cx, cz, apex_y - 0.45, apex_y + 0.40, 0.08, "PlaqueMetalDE", segs=6)


def add_hill_viewpoint_pavilion(scene, cx, cz):
    """Bespoke East Fuldaaue hill viewpoint pavilion + timber viewing tower & plaque."""
    gy = scene.ground_y(cx, cz)
    base_y = gy + 0.15

    add_cyl_world(scene, cx, cz, gy - 1.6, base_y, 5.0, "PierConcreteDE", segs=10, uv_scale=1.8, cap_top=True)
    add_cyl_world(scene, cx, cz, base_y, base_y + 0.14, 4.7, "TimberDeckDE", segs=10, uv_scale=1.8, cap_top=True)
    floor_y = base_y + 0.14

    n_sides = 8
    r_col = 4.0
    post_h = 3.15
    roof_h = 2.35
    top_y = floor_y + post_h
    apex_y = top_y + roof_h
    yaw0 = 22.5

    for i in range(n_sides):
        ang = math.radians(yaw0 + i * 45.0)
        ang2 = math.radians(yaw0 + (i + 1) * 45.0)
        px, pz = cx + r_col * math.cos(ang), cz + r_col * math.sin(ang)
        qx, qz = cx + r_col * math.cos(ang2), cz + r_col * math.sin(ang2)
        add_oriented_box(scene, px, pz, math.degrees(ang), -0.14, 0.14, floor_y, top_y, -0.14, 0.14,
                         "PavilionWoodDE", uv_scale=1.5)
        add_beam_world(scene, (px, pz), (qx, qz), top_y - 0.18, top_y + 0.04, 0.20, "TimberDarkDE", 1.5)
        if i != 4:
            add_beam_world(scene, (px, pz), (qx, qz), floor_y + 0.90, floor_y + 1.02, 0.11, "TimberRailDE", 1.4)
            add_beam_world(scene, (px, pz), (qx, qz), floor_y + 0.46, floor_y + 0.54, 0.07, "TimberRailDE", 1.4)
            bx = 0.5 * (px + qx); bz = 0.5 * (pz + qz)
            add_cyl_world(scene, bx, bz, floor_y, floor_y + 0.94, 0.045, "TimberRailDE", segs=6)
        mx, mz = 0.5 * (px + qx), 0.5 * (pz + qz)
        nx, nz = mx - cx, mz - cz
        nl = max(0.01, math.hypot(nx, nz))
        nx, nz = nx / nl, nz / nl
        add_quad_world(scene, (px, top_y + 0.04, pz), (qx, top_y + 0.04, qz),
                       (cx, apex_y, cz), (cx, apex_y, cz),
                       "PavilionRoofDE", 1.8, expected_n=(nx * 0.5, 1.0, nz * 0.5))

    add_cyl_world(scene, cx, cz, floor_y, apex_y + 0.50, 0.22, "PavilionWoodDE", segs=8, uv_scale=1.5)
    add_cyl_world(scene, cx, cz, apex_y - 0.55, apex_y + 0.45, 0.75, "PavilionWoodDE", segs=10)
    add_cyl_world(scene, cx, cz, apex_y + 0.25, apex_y + 1.25, 0.95, "PavilionRoofDE", segs=10)
    add_cyl_world(scene, cx, cz, apex_y + 0.85, apex_y + 2.10, 0.07, "PlaqueMetalDE", segs=8)

    sy = floor_y + 1.55
    px0, pz0 = cx + 2.2, cz + 0.2
    add_oriented_box(scene, px0, pz0, 90.0, -0.95, 0.95, sy - 0.55, sy + 0.55, -0.6, 0.6,
                     "PavilionWoodDE", uv_scale=1.4)
    fx = px0 + 0.62
    add_sign_quad(scene, (fx, sy - 0.50, pz0 + 0.85), (fx, sy - 0.50, pz0 - 0.85),
                  (fx, sy + 0.50, pz0 - 0.85), (fx, sy + 0.50, pz0 + 0.85),
                  "SignPlaqueBugaseeDE", expected_n=(1, 0, 0))
    for dz_p in (-0.7, 0.7):
        add_cyl_world(scene, px0, pz0 + dz_p, floor_y, sy + 0.45, 0.05, "TimberDarkDE", segs=8)


def add_hillside_stairs(scene, pts_xz, width=2.1, n_steps=22):
    """Stepped timber hillside path climbing from park road up to viewpoint with buried posts & rails."""
    if len(pts_xz) < 2:
        return
    segs = []
    total_L = 0.0
    for i in range(len(pts_xz) - 1):
        p0, p1 = pts_xz[i], pts_xz[i + 1]
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        segs.append((p0, p1, L))
        total_L += L
    if total_L < 2.0:
        return

    def sample_at(dist):
        acc = 0.0
        p0 = p1 = segs[-1][1]
        for a, b, L in segs:
            if acc + L >= dist or (a, b, L) == segs[-1]:
                u = min(1.0, max(0.0, (dist - acc) / max(0.01, L)))
                p0, p1 = a, b
                return p0, p1, (dist - acc) / max(0.01, L)
            acc += L
        return segs[-1][0], segs[-1][1], 1.0

    for step in range(n_steps):
        t_global = (step + 0.5) / float(n_steps)
        dist = t_global * total_L
        p0, p1, u = sample_at(dist)
        dx, dz = p1[0] - p0[0], p1[1] - p0[1]
        seg_L = max(0.01, math.hypot(dx, dz))
        ux, uz = dx / seg_L, dz / seg_L
        cx = p0[0] + dx * u
        cz = p0[1] + dz * u
        gy = scene.ground_y(cx, cz)
        step_len = max(0.65, total_L / float(n_steps) * 0.94)
        yaw = math.degrees(math.atan2(uz, ux))
        add_oriented_box(scene, cx, cz, yaw, -0.5 * step_len, 0.5 * step_len,
                         gy - 0.55, gy + 0.15, -0.5 * width, 0.5 * width,
                         "TimberDeckDE", uv_scale=1.5, skip_bottom=False)
        if step % 5 == 0:
            px, pz = -uz, ux
            for sgn in (-1.0, 1.0):
                hx = cx + px * sgn * (0.5 * width - 0.08)
                hz = cz + pz * sgn * (0.5 * width - 0.08)
                add_cyl_world(scene, hx, hz, gy - 0.65, gy + 1.05, 0.055, "TimberRailDE", segs=6)

    for side in (-1.0, 1.0):
        prev_pt = None
        for k in range(0, n_steps + 1, 4):
            t_global = min(1.0, k / float(n_steps))
            dist = t_global * total_L
            p0, p1, u = sample_at(dist)
            dx, dz = p1[0] - p0[0], p1[1] - p0[1]
            seg_L = max(0.01, math.hypot(dx, dz))
            ux, uz = dx / seg_L, dz / seg_L
            px, pz = -uz, ux
            cx = p0[0] + dx * u
            cz = p0[1] + dz * u
            gy = scene.ground_y(cx, cz)
            hx = cx + px * side * (0.5 * width - 0.08)
            hz = cz + pz * side * (0.5 * width - 0.08)
            cur_pt = (hx, gy + 0.98, hz)
            if prev_pt is not None:
                add_quad_world(scene, prev_pt, cur_pt, (cur_pt[0], cur_pt[1] + 0.09, cur_pt[2]),
                               (prev_pt[0], prev_pt[1] + 0.09, prev_pt[2]),
                               "TimberRailDE", 1.4, expected_n=(0, 1, 0))
            prev_pt = cur_pt


# ==============================================================================
# kbk matched building wrapper & NE Waldau industrial upgrades
# ==============================================================================

def add_kbk_bld(scene, b, bbox, idx, height_override=None, wall_mat=None, roof=None,
                roof_mat=None, win_style=None, with_shopfront=None, with_balconies=False,
                detail_tier="standard", compact_windows=False):
    """Add matched LoD2/OSM building, fixing OSM multipolygon outer-ring duplicates.
    Cycle 4: `compact_windows=True` forces low-tri 6-tri/window framed THA7 facades
    with 3D sills on all 4 faces (guarantees generous GLB headroom).
    Cycle 6: prunes BuildingHandle.faces alias keys (16 aliases -> 4 canonical '0'..'3')
    so kbk.add_lod2_building emits facade windows/shopfronts ONCE per face instead of 4x
    duplicates (reclaims ~11k tris / ~0.4-0.6 MiB across the sector and removes doubled glass)."""
    b_mod = dict(b)
    pw = b.get("polygon_world") or []
    hw = b.get("hull_world") or []
    if len(pw) > 40 and len(hw) >= 5:
        b_mod["polygon_world"] = hw
    if height_override is not None:
        b_mod["height_m"] = float(height_override)

    orig_add_building = scene.add_building

    def _dedup_add_building(*args, **kwargs):
        bh = orig_add_building(*args, **kwargs)
        try:
            ne = int(getattr(bh, "n_edges", 0) or 0)
            if bh is not None and ne > 0 and isinstance(getattr(bh, "faces", None), dict):
                canon = {str(i): bh.faces[str(i)] for i in range(ne)}
                bh.faces = canon
                bh.face_aliases = dict(canon)
        except Exception:
            pass
        return bh

    scene.add_building = _dedup_add_building
    try:
        if compact_windows:
            orig_tc = scene.mesh.triangle_count
            scene.mesh.triangle_count = lambda: 99999
            try:
                return kbk.add_lod2_building(
                    scene, b_mod, bbox, idx=idx,
                    wall_mat=wall_mat, roof=roof, roof_mat=roof_mat, win_style=win_style,
                    with_shopfront=with_shopfront, with_balconies=with_balconies,
                    detail_tier=detail_tier,
                )
            finally:
                scene.mesh.triangle_count = orig_tc
        return kbk.add_lod2_building(
            scene, b_mod, bbox, idx=idx,
            wall_mat=wall_mat, roof=roof, roof_mat=roof_mat, win_style=win_style,
            with_shopfront=with_shopfront, with_balconies=with_balconies,
            detail_tier=detail_tier,
        )
    finally:
        scene.add_building = orig_add_building


def _building_obb(b, bbox, scene):
    b_mod = dict(b)
    pw = b.get("polygon_world") or []
    hw = b.get("hull_world") or []
    if len(pw) > 40 and len(hw) >= 5:
        b_mod["polygon_world"] = hw
    corners_raw, _ = kbk.oriented_rect_from_poly(b_mod["polygon_world"])
    corners = kbk.shrink_rect_clear_of_asphalt(scene, corners_raw, bbox, margin_m=0.8)
    return corners or corners_raw


def add_hall_upgrades(scene, b, bbox, idx, bh, cladding_mat="MetalCladBlueGreyDE", dock_side=0,
                      monitor_len_frac=0.68):
    """
    Cycle 2 NE Waldau industrial hall upgrades:
      - contrasting metal/brick cladding bands & steel corner/end piers around the matched shell
      - longitudinal raised roof monitor with glazed clerestory skylights + metal cap
      - loading dock concrete apron/ramp + steel roller dock door + canopy on yard side
    """
    if bh is None:
        return
    corners = _building_obb(b, bbox, scene)
    if not corners or len(corners) < 4:
        return
    # Build edge frame list (p0,p1,ux,uz,L,nx,nz)
    edges = []
    for i in range(4):
        p0 = corners[i]
        p1 = corners[(i + 1) % 4]
        dx, dz = float(p1[0] - p0[0]), float(p1[1] - p0[1])
        L = math.hypot(dx, dz)
        if L < 1.0:
            continue
        ux, uz = dx / L, dz / L
        nx, nz = -uz, ux
        edges.append({"i": i, "p0": (float(p0[0]), float(p0[1])), "p1": (float(p1[0]), float(p1[1])),
                      "ux": ux, "uz": uz, "L": L, "nx": nx, "nz": nz})
    if len(edges) < 4:
        return
    # Sort edges by length to identify long sides (0,2) and short ends (1,3)
    edges_sorted = sorted(edges, key=lambda e: e["L"], reverse=True)
    long_e = sorted(edges_sorted[:2], key=lambda e: e["i"])
    short_e = sorted(edges_sorted[2:], key=lambda e: e["i"])

    y_eave = bh.eave_y
    y_plinth = bh.plinth_top_y
    # 1) Contrasting metal cladding bands & vertical pilasters on long & short facades
    for e in edges:
        L = e["L"]
        p0, p1 = e["p0"], e["p1"]
        nx, nz = e["nx"], e["nz"]
        # Horizontal contrasting cladding band across upper facade (0.55 m tall) just under eave
        off = 0.045
        q0 = (p0[0] + nx * off, y_eave - 1.05, p0[1] + nz * off)
        q1 = (p1[0] + nx * off, y_eave - 1.05, p1[1] + nz * off)
        q2 = (p1[0] + nx * off, y_eave - 0.22, p1[1] + nz * off)
        q3 = (p0[0] + nx * off, y_eave - 0.22, p0[1] + nz * off)
        add_quad_world(scene, q0, q1, q2, q3, cladding_mat, 2.2, expected_n=(nx, 0, nz))
        # Plinth band fascia (dark base stripe)
        q0b = (p0[0] + nx * 0.055, y_plinth - 0.04, p0[1] + nz * 0.055)
        q1b = (p1[0] + nx * 0.055, y_plinth - 0.04, p1[1] + nz * 0.055)
        q2b = (p1[0] + nx * 0.055, y_plinth + 0.62, p1[1] + nz * 0.055)
        q3b = (p0[0] + nx * 0.055, y_plinth + 0.62, p0[1] + nz * 0.055)
        # Vertical steel pilasters every ~6 m
        n_pil = max(2, int(round(L / 6.2)))
        for k in range(n_pil + 1):
            t = k / float(n_pil)
            px = p0[0] + (p1[0] - p0[0]) * t
            pz = p0[1] + (p1[1] - p0[1]) * t
            yaw_e = math.degrees(math.atan2(e["uz"], e["ux"]))
            add_oriented_box(scene, px + nx * 0.08, pz + nz * 0.08, yaw_e, -0.13, 0.13,
                             y_plinth, y_eave - 0.02, -0.09, 0.09, cladding_mat, uv_scale=1.8)

    # 2) Longitudinal raised roof monitor / clerestory with glazed skylights along ridge
    # Compute hall center, long-axis & short-axis from long edges
    e_long = long_e[0]
    ux, uz = e_long["ux"], e_long["uz"]              # along long side
    nx, nz = e_long["nx"], e_long["nz"]              # outward toward front long side
    # Hall center & spans
    cxs = [float(c[0]) for c in corners]
    czs = [float(c[1]) for c in corners]
    cx = sum(cxs) / 4.0
    cz = sum(czs) / 4.0
    # Project corners onto u and n
    us = [(c[0] - cx) * ux + (c[1] - cz) * uz for c in corners]
    vs = [(c[0] - cx) * nx + (c[1] - cz) * nz for c in corners]
    u_half = 0.5 * (max(us) - min(us))
    v_half = 0.5 * (max(vs) - min(vs))
    u_c = 0.5 * (max(us) + min(us))
    v_c = 0.5 * (max(vs) + min(vs))
    # Roof peak is at bh.eave_y + bh.roof_h at centerline; place monitor box rising above ridge
    y_ridge = y_eave + bh.roof_h
    mon_len = max(3.5, 2.0 * u_half * monitor_len_frac)
    mon_w = max(1.05, min(1.65, v_half * 0.34))
    y_mon_bot = y_ridge - 0.75
    y_mon_eave = y_ridge + 0.55
    y_mon_top = y_ridge + 0.88
    yaw_u = math.degrees(math.atan2(uz, ux))
    # Monitor central coordinates
    mcx = cx + u_c * ux + v_c * nx
    mcz = cz + u_c * uz + v_c * nz
    # Solid base curb + glazed clerestory sides + metal cap roof
    add_oriented_box(scene, mcx, mcz, yaw_u, -0.5 * mon_len, 0.5 * mon_len,
                     y_mon_bot, y_mon_eave, -0.5 * mon_w, 0.5 * mon_w, cladding_mat, uv_scale=2.0)
    # Glazed skylight strip along both long sides of monitor (facing +/- n)
    for sgn_v in (-1.0, 1.0):
        vo = sgn_v * (0.5 * mon_w + 0.035)
        q0 = (mcx - 0.45 * mon_len * ux + vo * nx, y_mon_eave - 0.42, mcz - 0.45 * mon_len * uz + vo * nz)
        q1 = (mcx + 0.45 * mon_len * ux + vo * nx, y_mon_eave - 0.42, mcz + 0.45 * mon_len * uz + vo * nz)
        q2 = (mcx + 0.45 * mon_len * ux + vo * nx, y_mon_eave + 0.02, mcz + 0.45 * mon_len * uz + vo * nz)
        q3 = (mcx - 0.45 * mon_len * ux + vo * nx, y_mon_eave + 0.02, mcz - 0.45 * mon_len * uz + vo * nz)
        add_quad_world(scene, q0, q1, q2, q3, "SkylightGlassDE", 1.8, expected_n=(nx * sgn_v, 0.25, nz * sgn_v))
        # Monitor mullions
        for k in range(0, 5):
            tk = -0.45 + 0.9 * k / 4.0
            px = mcx + tk * mon_len * ux + vo * nx
            pz = mcz + tk * mon_len * uz + vo * nz
            add_oriented_box(scene, px, pz, yaw_u, -0.045, 0.045, y_mon_eave - 0.45, y_mon_eave + 0.04,
                             -0.045, 0.045, "PavilionRoofDE", uv_scale=1.6)
    # Monitor cap: shallow mon-pitched / flat metal cap slightly overhanging
    add_oriented_box(scene, mcx, mcz, yaw_u, -0.5 * mon_len - 0.18, 0.5 * mon_len + 0.18,
                     y_mon_eave + 0.02, y_mon_top, -0.5 * mon_w - 0.16, 0.5 * mon_w + 0.16,
                     "PavilionRoofDE", uv_scale=2.2)
    # Monitor roof skylight top panels
    add_oriented_box(scene, mcx, mcz, yaw_u, -0.44 * mon_len, 0.44 * mon_len,
                     y_mon_top, y_mon_top + 0.045, -0.38 * mon_w, 0.38 * mon_w,
                     "SkylightGlassDE", uv_scale=2.0, skip_bottom=True)
    # End ridge ventilator cowls (simple dark metal louver boxes)
    for sgn_u in (-1.0, 1.0):
        vc_x = mcx + sgn_u * 0.5 * mon_len * ux
        vc_z = mcz + sgn_u * 0.5 * mon_len * uz
        add_oriented_box(scene, vc_x, vc_z, yaw_u, -0.28, 0.28, y_mon_eave - 0.10, y_mon_top + 0.22,
                         -0.42 * mon_w, 0.42 * mon_w, "PavilionRoofDE", uv_scale=1.8)

    # 3) Loading dock door(s) + concrete ramp/apron + steel canopy on a yard-facing edge clear of asphalt
    edge_choices = []
    if len(edges) >= 4:
        edge_choices.append(edges[int(dock_side) % len(edges)])
        edge_choices.extend(edges_sorted)
    placed_dock = False
    for de in edge_choices:
        if placed_dock:
            break
        L = de["L"]
        if L < 4.5:
            continue
        p0, p1 = de["p0"], de["p1"]
        ux_d, uz_d = de["ux"], de["uz"]
        nx_d, nz_d = de["nx"], de["nz"]
        yaw_d = math.degrees(math.atan2(uz_d, ux_d))
        door_w = min(3.3, max(2.2, L * 0.30))
        door_h = min(3.1, max(2.4, bh.floor_h * 0.92))
        du = 0.5 * L
        dx_c = p0[0] + ux_d * du
        dz_c = p0[1] + uz_d * du
        probe_x = dx_c + nx_d * 2.6
        probe_z = dz_c + nz_d * 2.6
        probe2_x = dx_c + nx_d * 4.0
        probe2_z = dz_c + nz_d * 4.0
        if clear_of_asphalt(scene, probe_x, probe_z, pad=1.8) and clear_of_asphalt(scene, probe2_x, probe2_z, pad=2.3):
            placed_dock = True
            gy_out = scene.ground_y(probe_x, probe_z)
            # Steel roller dock door (GarageDoorSteelDE) surface slightly proud of wall
            q0 = (dx_c - 0.5 * door_w * ux_d + nx_d * 0.06, y_plinth + 0.02, dz_c - 0.5 * door_w * uz_d + nz_d * 0.06)
            q1 = (dx_c + 0.5 * door_w * ux_d + nx_d * 0.06, y_plinth + 0.02, dz_c + 0.5 * door_w * uz_d + nz_d * 0.06)
            q2 = (dx_c + 0.5 * door_w * ux_d + nx_d * 0.06, y_plinth + door_h, dz_c + 0.5 * door_w * uz_d + nz_d * 0.06)
            q3 = (dx_c - 0.5 * door_w * ux_d + nx_d * 0.06, y_plinth + door_h, dz_c - 0.5 * door_w * uz_d + nz_d * 0.06)
            add_quad_world(scene, q0, q1, q2, q3, "GarageDoorSteelDE", 1.0, expected_n=(nx_d, 0, nz_d))
            # Dark steel door surround frame
            add_oriented_box(scene, dx_c + nx_d * 0.10, dz_c + nz_d * 0.10, yaw_d,
                             -0.5 * door_w - 0.14, 0.5 * door_w + 0.14, y_plinth + door_h, y_plinth + door_h + 0.18,
                             -0.05, 0.10, "DockDoorDE", uv_scale=1.6)
            # Concrete loading dock apron/ramp extending outward
            ramp_top = y_plinth + 0.06
            add_oriented_box(scene, dx_c + nx_d * 0.95, dz_c + nz_d * 0.95, yaw_d,
                             -0.5 * door_w - 0.55, 0.5 * door_w + 0.55, min(gy_out - 0.5, ramp_top - 1.2), ramp_top,
                             -0.95, 0.95, "YardConcreteDE", uv_scale=2.0, skip_bottom=False)
            pa = (dx_c + nx_d * 1.85, dz_c + nz_d * 1.85)
            pb = (dx_c + nx_d * 3.65, dz_c + nz_d * 3.65)
            add_sloped_beam(scene, pa, ramp_top - 0.02, pb, gy_out + 0.04,
                            door_w + 1.0, 0.22, "YardConcreteDE", uv_scale=2.0)
            # Dock canopy overhead (steel frame + metal roof)
            can_y = y_plinth + door_h + 0.55
            add_oriented_box(scene, dx_c + nx_d * 0.95, dz_c + nz_d * 0.95, yaw_d,
                             -0.5 * door_w - 0.35, 0.5 * door_w + 0.35, can_y, can_y + 0.14,
                             -0.08, 1.55, "PavilionRoofDE", uv_scale=2.0, skip_bottom=False)
            for su in (-0.5 * door_w - 0.15, 0.5 * door_w + 0.15):
                cx_p = dx_c + su * ux_d + nx_d * 2.35
                cz_p = dz_c + su * uz_d + nz_d * 2.35
                add_cyl_world(scene, cx_p, cz_p, gy_out - 0.35, can_y + 0.02, 0.075, "GalvSteelDE", segs=8)
            for su in (-0.5 * door_w - 0.45, 0.5 * door_w + 0.45):
                bx_p = dx_c + su * ux_d + nx_d * 1.75
                bz_p = dz_c + su * uz_d + nz_d * 1.75
                add_cyl_world(scene, bx_p, bz_p, gy_out - 0.25, ramp_top + 0.55, 0.095, "DockDoorDE", segs=8)


# ==============================================================================
# Cycle 3 bespoke upgrades: Seglerheim roof dormers/skylights/chimneys, dinghy rack,
# Waldau rooftop HVAC & yard clutter
# ==============================================================================

def add_seglerheim_roof_features(scene, fx, fz, ux, uz, nx, nz, eave_y, roof_h,
                                 u_min, u_max, v_eave_west, v_ridge, v_eave_east, yaw_f):
    """Cycle 3: Adds hip-roof features to the Seglerheim main clubhouse (idx 28):
    two timber-and-plaster shed dormers + three framed skylights on the lake-facing
    west slope, and two brick chimneys with stone caps & terracotta flue pots at the ridge."""
    def W(u, v, y):
        return (fx + u * ux + v * nx, y, fz + u * uz + v * nz)

    y_e = eave_y - 0.08
    y_r = eave_y + roof_h
    slope_dv = max(0.5, v_eave_west - v_ridge)

    def y_w(v):
        return y_e + (y_r - y_e) * max(0.0, min(1.0, (v_eave_west - v) / slope_dv))

    # 1) Two shed dormers on the lake-facing west slope (u=12.0 & u=26.5)
    for dui, uc in enumerate((12.0, 26.5)):
        du = 1.10
        v_df = -2.15
        v_bk = -4.45
        y_fr = y_w(v_df)
        y_bk = y_w(v_bk)
        y_corn = y_fr + 1.08
        y_rf = y_corn + 0.34
        y_rb = y_bk + 0.30
        out_n = (nx, 0.0, nz)
        # Front spandrel / base skirt buried into roof slope
        y_sill = y_fr + 0.24
        add_oriented_box(scene, W(uc, v_df + 0.04, 0)[0], W(uc, v_df + 0.04, 0)[2], yaw_f,
                         -du, du, y_fr - 0.65, y_sill, -0.08, 0.08, "plaster_warm_de", uv_scale=1.8)
        # Front head/header beam above glazing
        add_oriented_box(scene, W(uc, v_df + 0.04, 0)[0], W(uc, v_df + 0.04, 0)[2], yaw_f,
                         -du, du, y_corn - 0.12, y_corn, -0.09, 0.09, "plaster_warm_de", uv_scale=1.8)
        # Glazed dormer front (reflective THA7WindowAtlasDE)
        y_head = y_corn - 0.12
        q0 = W(uc - du + 0.14, v_df + 0.115, y_sill)
        q1 = W(uc + du - 0.14, v_df + 0.115, y_sill)
        q2 = W(uc + du - 0.14, v_df + 0.115, y_head)
        q3 = W(uc - du + 0.14, v_df + 0.115, y_head)
        add_quad_world(scene, q0, q1, q2, q3, "THA7WindowAtlasDE", 1.0, expected_n=out_n,
                       uv_rect=(0.05, 0.05, 0.45, 0.95))
        # Timber jambs, center mullion and transom bar
        for su in (-du + 0.07, 0.0, du - 0.07):
            px, _, pz = W(uc + su, v_df + 0.13, 0)
            add_oriented_box(scene, px, pz, yaw_f, -0.055, 0.055, y_sill, y_head, -0.055, 0.045,
                             "TimberDarkDE", uv_scale=1.4)
        tm = W(uc, v_df + 0.13, 0)
        add_oriented_box(scene, tm[0], tm[2], yaw_f, -du + 0.07, du - 0.07, y_sill + 0.82, y_sill + 0.90,
                         -0.05, 0.04, "TimberDarkDE", uv_scale=1.4)
        # Side cheek walls (triangular/trapezoid timber-clad dormer cheeks)
        for sgn_u in (-1.0, 1.0):
            ue = uc + sgn_u * du
            c0 = W(ue, v_df, y_fr - 0.50)
            c1 = W(ue, v_df, y_corn)
            c2 = W(ue, v_bk, y_rb - 0.08)
            c3 = W(ue, v_bk, y_bk - 0.50)
            add_quad_world(scene, c0, c1, c2, c3, "plaster_warm_de", 1.8,
                           expected_n=(ux * sgn_u, 0.0, uz * sgn_u))
        # Dormer shallow-pitched roof panel with eaves overhang
        ro0 = W(uc - du - 0.20, v_df + 0.26, y_rf)
        ro1 = W(uc + du + 0.20, v_df + 0.26, y_rf)
        ro2 = W(uc + du + 0.10, v_bk - 0.12, y_rb)
        ro3 = W(uc - du - 0.10, v_bk - 0.12, y_rb)
        add_quad_world(scene, ro0, ro1, ro2, ro3, "PavilionRoofDE", 1.8,
                       expected_n=(nx * 0.42, 1.0, nz * 0.42))
        # Dormer front fascia + side timber bargeboards
        fp = W(uc, v_df + 0.26, 0)
        add_oriented_box(scene, fp[0], fp[2], yaw_f, -du - 0.22, du + 0.22, y_rf - 0.16, y_rf + 0.02,
                         -0.055, 0.055, "PavilionWoodDE", uv_scale=1.5)
        for sgn_u in (-1.0, 1.0):
            b0 = W(uc + sgn_u * (du + 0.20), v_df + 0.26, y_rf - 0.03)
            b1 = W(uc + sgn_u * (du + 0.10), v_bk - 0.12, y_rb - 0.03)
            add_sloped_beam(scene, (b0[0], b0[2]), b0[1], (b1[0], b1[2]), b1[1], 0.11, 0.14,
                            "PavilionWoodDE", uv_scale=1.5)

    # 2) Three framed skylights along the west roof slope between the dormers
    import math as _m
    theta = _m.atan2(y_r - y_e, slope_dv)
    sn_t, cs_t = _m.sin(theta), _m.cos(theta)
    n_sl = (nx * sn_t, cs_t, nz * sn_t)

    def P_sl(u, v, lift=0.0):
        xx, _, zz = W(u, v, y_w(v))
        return (xx + n_sl[0] * lift, y_w(v) + n_sl[1] * lift, zz + n_sl[2] * lift)

    for us, vs in ((17.6, -3.9), (20.7, -3.9), (23.8, -3.9)):
        hu, hv = 0.58, 0.76
        g0 = P_sl(us - hu, vs + hv, 0.055)
        g1 = P_sl(us + hu, vs + hv, 0.055)
        g2 = P_sl(us + hu, vs - hv, 0.055)
        g3 = P_sl(us - hu, vs - hv, 0.055)
        add_quad_world(scene, g0, g1, g2, g3, "SkylightGlassDE", 1.4, expected_n=n_sl)
        # Thin dark metal frame strips around skylight
        fw = 0.075
        f_lift = 0.078
        # Eave-side and ridge-side frame strips (along u)
        for sv, dv0, dv1 in ((vs + hv, -fw, fw), (vs - hv, -fw, fw)):
            fa = P_sl(us - hu - fw, sv + dv0, f_lift)
            fb = P_sl(us + hu + fw, sv + dv0, f_lift)
            fc = P_sl(us + hu + fw, sv + dv1, f_lift)
            fd = P_sl(us - hu - fw, sv + dv1, f_lift)
            add_quad_world(scene, fa, fb, fc, fd, "PavilionRoofDE", 1.6, expected_n=n_sl)
        # Side frame strips (along slope)
        for su_ in (us - hu, us + hu):
            fa = P_sl(su_ - fw, vs + hv + fw, f_lift)
            fb = P_sl(su_ + fw, vs + hv + fw, f_lift)
            fc = P_sl(su_ + fw, vs - hv - fw, f_lift)
            fd = P_sl(su_ - fw, vs - hv - fw, f_lift)
            add_quad_world(scene, fa, fb, fc, fd, "PavilionRoofDE", 1.6, expected_n=n_sl)

    # 3) Two brick chimneys near ridge with stone cap & terracotta flue pots
    for uc, vc_ch in ((14.6, -7.75), (27.6, -7.95)):
        px, _, pz = W(uc, vc_ch, 0)
        y_bot = y_r - 1.35
        y_top = y_r + 1.52
        add_oriented_box(scene, px, pz, yaw_f, -0.42, 0.42, y_bot, y_top, -0.42, 0.42,
                         "brick_red_de", uv_scale=1.8, skip_bottom=False)
        # Stone string course & overhanging cap slab
        add_oriented_box(scene, px, pz, yaw_f, -0.50, 0.50, y_top - 0.40, y_top - 0.24, -0.50, 0.50,
                         "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
        add_oriented_box(scene, px, pz, yaw_f, -0.56, 0.56, y_top - 0.02, y_top + 0.10, -0.56, 0.56,
                         "PierConcreteDE", uv_scale=1.8, skip_bottom=False)
        # Two terracotta flue pots per chimney
        for du_p in (-0.20, 0.20):
            qx, _, qz = W(uc + du_p, vc_ch, 0)
            add_cyl_world(scene, qx, qz, y_top + 0.08, y_top + 0.46, 0.115, "BoatTrimRedDE",
                          segs=7, uv_scale=1.4, cap_top=True)


def add_dinghy_launch_rack(scene, cx, cz, yaw_deg, length=4.4, width=1.9):
    """Cycle 3: Timber dinghy launch rack near the south boathouse slip-pier.
    Heavy timber posts buried into the sloping shore, 3 tiers of longitudinal rails,
    transverse cradle arms with chocks, cross-bracing, one dinghy resting on the top
    cradle tier + one launch-ready dinghy on timber skids beside it + leaning oars."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def R(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    # Sample ground under the rack corners & set level top reference
    gys = []
    for u in (-0.5 * length, 0.0, 0.5 * length):
        for v in (-0.5 * width, 0.5 * width):
            px, _, pz = R(u, v)
            gys.append(scene.ground_y(px, pz))
    gy_max = max(gys)
    y_ref = gy_max + 0.22

    # Posts: 2 rows x 4 posts
    post_us = [-0.42 * length, -0.14 * length, 0.14 * length, 0.42 * length]
    pv = 0.5 * width - 0.15
    for pu in post_us:
        for sv in (-1.0, 1.0):
            px, _, pz = R(pu, sv * pv)
            g_loc = scene.ground_y(px, pz)
            add_oriented_box(scene, px, pz, yaw_deg, -0.075, 0.075,
                             min(g_loc - 1.25, y_ref - 1.2), y_ref + 1.62, -0.075, 0.075,
                             "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
        # Transverse cradle arms on 2 tiers (extending out as dinghy cradles)
        for tier_y in (0.56, 1.00):
            a0 = R(pu, -(0.5 * width + 0.20))
            a1 = R(pu, +(0.5 * width + 0.20))
            add_beam_world(scene, (a0[0], a0[2]), (a1[0], a1[2]),
                           y_ref + tier_y, y_ref + tier_y + 0.095, 0.095, "TimberRailDE", 1.5)
            # Small chock blocks on cradle arms
            for sv in (-0.34, 0.34):
                chx, _, chz = R(pu, sv)
                add_oriented_box(scene, chx, chz, yaw_deg, -0.065, 0.065,
                                 y_ref + tier_y + 0.095, y_ref + tier_y + 0.21, -0.06, 0.06,
                                 "TimberDarkDE", uv_scale=1.4)

    # Longitudinal side rails at 3 levels on both post rows
    for sv in (-1.0, 1.0):
        p0 = R(-0.5 * length, sv * (pv + 0.075))
        p1 = R(0.5 * length, sv * (pv + 0.075))
        for tier_y in (0.52, 0.96, 1.48):
            add_beam_world(scene, (p0[0], p0[2]), (p1[0], p1[2]),
                           y_ref + tier_y, y_ref + tier_y + 0.11, 0.085, "TimberRailDE", 1.5)
        # Diagonal knee braces on back row
        if sv < 0:
            for k in range(len(post_us) - 1):
                if k % 2 == 0:
                    b0 = R(post_us[k], sv * pv)
                    b1 = R(post_us[k + 1], sv * pv)
                    add_sloped_beam(scene, (b0[0], b0[2]), y_ref + 0.30, (b1[0], b1[2]), y_ref + 1.44,
                                    0.065, 0.075, "TimberDarkDE", uv_scale=1.5)

    # Gravel/concrete sleeper skids under rack footprint (buried footings)
    for pu in (-0.42 * length, 0.42 * length):
        skx, _, skz = R(pu, 0.0)
        add_oriented_box(scene, skx, skz, math.degrees(math.atan2(vv, vu)), -0.5 * width - 0.2, 0.5 * width + 0.2,
                         min(gys) - 0.85, y_ref - 0.45, -0.10, 0.10, "PierConcreteDE", uv_scale=1.6,
                         skip_bottom=False)

    def rack_dinghy(uc_l, vc_l, y_base_l, yaw_off_deg, hull_mat, trim_mat, seed_d):
        rd = math.radians(yaw_deg + yaw_off_deg)
        c_d, s_d = math.cos(rd), math.sin(rd)
        v_dx, v_dz = -s_d, c_d
        cxl, _, czl = R(uc_l, vc_l)
        hL, hw_max, hh = 1.48, 0.54, 0.40

        def DP(u, v, yy):
            return (cxl + u * c_d + v * v_dx, yy, czl + u * s_d + v * v_dz)

        # Stations stern (-hL) to bow (+hL)
        sts = [(-hL, 0.42), (-0.55, 0.53), (0.55, 0.48), (hL, 0.10)]
        yb = y_base_l + 0.03
        yt = y_base_l + hh
        for i in range(len(sts) - 1):
            u0, w0 = sts[i]
            u1, w1 = sts[i + 1]
            for sgn in (-1.0, 1.0):
                g0 = DP(u0, sgn * w0, yt)
                g1 = DP(u1, sgn * w1, yt)
                k1 = DP(u1, 0.0, yb)
                k0 = DP(u0, 0.0, yb)
                add_quad_world(scene, g0, g1, k1, k0, hull_mat, 1.5,
                               expected_n=(v_dx * sgn, 0.35, v_dz * sgn))
                # Gunwale trim strip
                t0 = DP(u0, sgn * w0, yt + 0.045)
                t1 = DP(u1, sgn * w1, yt + 0.045)
                add_quad_world(scene, t0, t1, g1, g0, trim_mat, 1.4,
                               expected_n=(v_dx * sgn, 0.2, v_dz * sgn))
        # Transom (triangular stern cap)
        add_tri_world(scene, DP(-hL, -0.42, yt), DP(-hL, 0.42, yt), DP(-hL, 0.0, yb),
                      hull_mat, expected_n=(-c_d, 0.0, -s_d))
        # Interior thwart board
        add_oriented_box(scene, cxl, czl, yaw_deg + yaw_off_deg, -0.12, 0.12, yt - 0.16, yt - 0.11,
                         -0.46, 0.46, "TimberDeckDE", uv_scale=1.4)

    # Dinghy 1 resting on the upper cradle tier
    rack_dinghy(0.0, 0.0, y_ref + 1.095, 0.0, "SailingHullWhiteDE", "BoatTrimBlueDE", 71)
    # Dinghy 2 on ground skids beside rack (+v side), launch-ready toward the slip ramp
    g_side = scene.ground_y(*R(0.25, 1.95)[0:3:2])
    rack_dinghy(0.25, 1.95, g_side + 0.16, -6.0, "BoatHullCreamDE", "BoatTrimRedDE", 72)
    # Two small timber skid blocks under dinghy 2
    for su_s in (-0.85, 0.85):
        sx_, _, sz_ = R(0.25 + su_s, 1.95)
        gy_s = scene.ground_y(sx_, sz_)
        add_oriented_box(scene, sx_, sz_, yaw_deg - 6.0, -0.14, 0.14, gy_s - 0.45, gy_s + 0.16,
                         -0.42, 0.42, "TimberDarkDE", uv_scale=1.4, skip_bottom=False)

    # Two timber oars leaning against the rack back rail
    for oi, ou in enumerate((-0.55, 0.62)):
        g0x, _, g0z = R(ou, -(pv + 0.38))
        g1x, _, g1z = R(ou + 0.22, -(pv + 0.06))
        g_y = scene.ground_y(g0x, g0z)
        add_sloped_beam(scene, (g0x, g0z), g_y + 0.05, (g1x, g1z), y_ref + 1.42, 0.045, 0.045,
                        "TimberRailDE", uv_scale=1.4)
        # Oar blade
        bx, _, bz = R(ou - 0.08, -(pv + 0.47))
        add_oriented_box(scene, bx, bz, math.degrees(math.atan2(-(pv + 0.38) + (pv + 0.06), 0.22)),
                         -0.28, 0.28, g_y + 0.02, g_y + 0.075, -0.075, 0.075,
                         "PavilionWoodDE", uv_scale=1.4)


def add_waldau_rooftop_hvac(scene, b, bbox, idx, bh, variant=0):
    """Cycle 3: Rooftop HVAC air-handling units, fan shrouds, louver vents & galvanized
    exhaust vent stacks with conical cowls on NE Waldau industrial hall gable roofs."""
    corners = _building_obb(b, bbox, scene)
    if not corners or len(corners) < 4:
        return
    cxs = [float(c[0]) for c in corners]
    czs = [float(c[1]) for c in corners]
    cx = sum(cxs) / 4.0
    cz = sum(czs) / 4.0
    # Long axis from longest edge
    best_L = 0.0
    ux, uz = 1.0, 0.0
    for i in range(4):
        p0, p1 = corners[i], corners[(i + 1) % 4]
        dx, dz = float(p1[0] - p0[0]), float(p1[1] - p0[1])
        LL = math.hypot(dx, dz)
        if LL > best_L:
            best_L = LL
            ux, uz = dx / LL, dz / LL
    # Orient u along long side; choose short axis n so both sides symmetrical
    nx, nz = -uz, ux
    yaw_u = math.degrees(math.atan2(uz, ux))
    us = [(float(c[0]) - cx) * ux + (float(c[1]) - cz) * uz for c in corners]
    vs = [(float(c[0]) - cx) * nx + (float(c[1]) - cz) * nz for c in corners]
    u_half = 0.5 * (max(us) - min(us))
    v_half = 0.5 * (max(vs) - min(vs))
    y_e = bh.eave_y - 0.08
    y_r = bh.eave_y + bh.roof_h
    v_eave = v_half + 0.32

    def y_roof(v):
        return y_r - (y_r - y_e) * min(1.0, abs(v) / max(0.5, v_eave))

    def W(u, v):
        return (cx + u * ux + v * nx, cz + u * uz + v * nz)

    # 1) Two HVAC air-handling units on opposite roof slopes beside the central monitor
    hvac_specs = [
        (-0.52 * u_half, +0.42 * v_half, 2.35, 1.55, 1.12),
        (+0.50 * u_half, -0.44 * v_half, 2.10, 1.40, 1.02),
    ]
    for hu, hv, hlen, hwid, hh in hvac_specs:
        px, pz = W(hu, hv)
        # Sink base below lowest roof edge of the footprint -> grounded into roof slope
        y_low = min(y_roof(hv - 0.5 * hwid), y_roof(hv + 0.5 * hwid))
        y_high = max(y_roof(hv - 0.5 * hwid), y_roof(hv + 0.5 * hwid))
        y_b0 = y_low - 0.22
        y_t0 = y_high + hh
        # Steel mounting skid rails
        for su_m in (-0.36 * hlen, 0.36 * hlen):
            mx, mz = W(hu + su_m, hv)
            add_oriented_box(scene, mx, mz, yaw_u, -0.09, 0.09, y_b0 - 0.04, y_b0 + 0.14,
                             -0.5 * hwid - 0.12, 0.5 * hwid + 0.12, "DockDoorDE", uv_scale=1.6)
        # Main HVAC casing
        add_oriented_box(scene, px, pz, yaw_u, -0.5 * hlen, 0.5 * hlen, y_b0 + 0.08, y_t0,
                         -0.5 * hwid, 0.5 * hwid, "HVACUnitDE", uv_scale=2.0, skip_bottom=False)
        # Condenser fan shroud on top + circular fan grille
        fx_, fz_ = W(hu - 0.18 * hlen, hv)
        add_oriented_box(scene, fx_, fz_, yaw_u, -0.44, 0.44, y_t0, y_t0 + 0.20, -0.44, 0.44,
                         "PavilionRoofDE", uv_scale=1.8, skip_bottom=False)
        add_cyl_world(scene, fx_, fz_, y_t0 + 0.20, y_t0 + 0.29, 0.36, "DockDoorDE", segs=10, uv_scale=1.4)
        add_cyl_world(scene, fx_, fz_, y_t0 + 0.29, y_t0 + 0.34, 0.10, "HVACUnitDE", segs=8, uv_scale=1.4)
        # Horizontal louver intake slats on both long sides
        for sgn_v in (-1.0, 1.0):
            for li in range(3):
                ly = y_high + 0.18 + li * 0.18
                lx, lz = W(hu + 0.08 * hlen, hv + sgn_v * (0.5 * hwid + 0.022))
                add_oriented_box(scene, lx, lz, yaw_u, -0.38 * hlen, 0.38 * hlen, ly, ly + 0.085,
                                 -0.028, 0.028, "DockDoorDE", uv_scale=1.6)
        # Small side electrical box / duct
        bx_, bz_ = W(hu + 0.5 * hlen + 0.22, hv + 0.12)
        add_oriented_box(scene, bx_, bz_, yaw_u, -0.16, 0.16, y_high - 0.12, y_high + 0.55,
                         -0.24, 0.24, "DockDoorDE", uv_scale=1.6, skip_bottom=False)

    # 2) Galvanized exhaust vent stacks with conical rain cowls at varied roof positions
    vent_specs = [
        (-0.10 * u_half, +0.56 * v_half, 0.22, 1.85),
        (+0.24 * u_half, -0.60 * v_half, 0.18, 1.55),
        (-0.66 * u_half, -0.50 * v_half, 0.25, 2.10),
    ]
    if variant % 2 == 1:
        vent_specs = vent_specs[:2]
    for vu_, vv_, r_st, h_st in vent_specs:
        px, pz = W(vu_, vv_)
        y_rf = y_roof(vv_)
        y_b = y_rf - 0.75
        y_t = y_rf + h_st
        # Slight metal flashing curb at base
        add_oriented_box(scene, px, pz, yaw_u, -r_st - 0.14, r_st + 0.14, y_rf - 0.10, y_rf + 0.22,
                         -r_st - 0.14, r_st + 0.14, "PavilionRoofDE", uv_scale=1.6, skip_bottom=False)
        # Exhaust stack pipe
        add_cyl_world(scene, px, pz, y_b, y_t, r_st, "GalvSteelDE", segs=8, uv_scale=1.4, cap_top=True)
        # Conical rain cowl + small top vent cap
        add_cyl_world(scene, px, pz, y_t, y_t + 0.34, r_st * 1.85, "PavilionRoofDE", segs=8,
                      uv_scale=1.5, cap_top=False, r_top=r_st * 0.42)
        add_cyl_world(scene, px, pz, y_t + 0.20, y_t + 0.32, r_st * 0.46, "DockDoorDE", segs=7,
                      uv_scale=1.4, cap_top=True)


def add_shipping_container(scene, cx, cz, yaw_deg, mat="ContainerBlueDE", gy=None):
    """Cycle 3: 20-ft corrugated steel shipping container (6.05 x 2.44 x 2.60 m) on
    buried concrete sleeper pads with corrugation ribs, corner castings & end lock bars."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def C(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    if gy is None:
        gy = min(scene.ground_y(*C(u, v)) for u in (-2.8, 2.8) for v in (-1.1, 1.1))
    hL, hW, hH = 3.025, 1.22, 2.58
    y0 = gy + 0.14
    y1 = y0 + hH
    # 4 concrete/timber sleeper pads buried into yard
    for su_p in (-2.55, 2.55):
        for sv_p in (-0.85, 0.85):
            px, pz = C(su_p, sv_p)
            add_oriented_box(scene, px, pz, yaw_deg, -0.24, 0.24, gy - 0.45, y0 + 0.02,
                             -0.22, 0.22, "PierConcreteDE", uv_scale=1.6, skip_bottom=False)
    # Main container shell
    add_oriented_box(scene, cx, cz, yaw_deg, -hL, hL, y0, y1, -hW, hW, mat, uv_scale=2.2)
    # Vertical corrugation ribs on both long sides (8 ribs per side)
    for sgn_v in (-1.0, 1.0):
        for ri in range(8):
            ru = -hL + 0.55 + ri * 0.70
            rx, rz = C(ru, sgn_v * (hW + 0.028))
            add_oriented_box(scene, rx, rz, yaw_deg, -0.055, 0.055, y0 + 0.16, y1 - 0.16,
                             -0.028, 0.028, mat, uv_scale=1.8, skip_bottom=False)
    # End door(s) on -u end with steel lock bars
    ex, ez = C(-hL - 0.02, 0.0)
    add_oriented_box(scene, ex, ez, yaw_deg, -0.03, 0.03, y0 + 0.10, y1 - 0.10, -hW + 0.10, hW - 0.10,
                     "DockDoorDE", uv_scale=2.0, skip_bottom=False)
    for sv_l in (-0.82, -0.28, 0.28, 0.82):
        bx, bz = C(-hL - 0.08, sv_l)
        add_oriented_box(scene, bx, bz, yaw_deg, -0.025, 0.025, y0 + 0.08, y1 - 0.06, -0.025, 0.025,
                         "GalvSteelDE", uv_scale=1.4, skip_bottom=False)
    # Top & bottom corner castings at the 4 visible corners (8 blocks, dark steel)
    for su_c in (-hL + 0.12, hL - 0.12):
        for sv_c in (-hW + 0.10, hW - 0.10):
            for yy_c in (y0 + 0.07, y1 - 0.07):
                px, pz = C(su_c, sv_c)
                add_oriented_box(scene, px, pz, yaw_deg, -0.14, 0.14, yy_c - 0.075, yy_c + 0.075,
                                 -0.11, 0.11, "DockDoorDE", uv_scale=1.5, skip_bottom=False)


def add_pallet_stack(scene, cx, cz, yaw_deg, layers=3, wrap_mat=None, gy=None):
    """Cycle 3: Stack of Euro timber pallets (1.20 x 0.80 m) with deck slats, runner
    blocks, optional strapped shrink-wrap cargo or sacks on top."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    if gy is None:
        gy = min(scene.ground_y(*P(u, v)) for u in (-0.55, 0.55) for v in (-0.38, 0.38))
    # Buried concrete pad
    add_oriented_box(scene, cx, cz, yaw_deg, -0.62, 0.62, gy - 0.35, gy + 0.06, -0.43, 0.43,
                     "PierConcreteDE", uv_scale=1.5, skip_bottom=False)
    y_cur = gy + 0.06
    ph = 0.145
    for li in range(layers):
        # slight random-ish yaw jitter per layer
        jy = ((li * 37) % 7 - 3) * 0.7
        yaw_l = yaw_deg + jy
        # 3 bottom runner blocks (along v)
        for ru in (-0.46, 0.0, 0.46):
            bx, bz = P(ru, 0.0)
            add_oriented_box(scene, bx, bz, yaw_l, -0.06, 0.06, y_cur, y_cur + 0.085, -0.36, 0.36,
                             "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
        # 5 top deck slats (along v, spread across u)
        for si_ in range(5):
            su_d = -0.50 + si_ * 0.25
            bx, bz = P(su_d, 0.0)
            add_oriented_box(scene, bx, bz, yaw_l, -0.075, 0.075, y_cur + 0.085, y_cur + ph, -0.40, 0.40,
                             "TimberRailDE", uv_scale=1.5, skip_bottom=False)
        y_cur += ph
    # Optional wrapped cargo block on top of pallet stack
    if wrap_mat:
        cw, cl, chh = 0.48, 0.36, 0.92
        add_oriented_box(scene, cx, cz, yaw_deg, -cl, cl, y_cur, y_cur + chh, -cw, cw, wrap_mat,
                         uv_scale=1.8, skip_bottom=False)
        # 2 dark strapping bands
        for su_b in (-0.22, 0.22):
            bx, bz = P(su_b, 0.0)
            add_oriented_box(scene, bx, bz, yaw_deg, -0.035, 0.035, y_cur, y_cur + chh + 0.015,
                             -cw - 0.02, cw + 0.02, "DockDoorDE", uv_scale=1.4, skip_bottom=False)
        # Second smaller sack/box beside it on the stack
        bx2, bz2 = P(0.36, 0.02)
        add_oriented_box(scene, bx2, bz2, yaw_deg + 12.0, -0.18, 0.18, y_cur, y_cur + 0.52,
                         -0.33, 0.33, "SailCreamDE", uv_scale=1.6, skip_bottom=False)


def _beach_xw_table(scene, z_min=-4854.0, z_max=-4748.0, step=0.75):
    """Scan live FSB shoreline x_water(z) where gy >= 136.785 and return smoothed table."""
    zs = []
    z = z_min
    while z <= z_max + 1e-6:
        zs.append(z)
        z += step
    xw = []
    for z in zs:
        fx = 7400.0
        for k in range(200):
            x = 7320.0 + 0.5 * k
            if scene.ground_y(x, z) >= 136.785:
                fx = x
                break
        xw.append(fx)
    sm = []
    for i in range(len(xw)):
        lo = max(0, i - 3)
        hi = min(len(xw), i + 4)
        sm.append(sum(xw[lo:hi]) / float(hi - lo))
    return zs, sm


_APRON_GRID = {"data": None}


def _beach_cov_xw_table(z_min=-4859.0, z_max=-4747.0, step=0.75):
    """Cycle 8: Scan the live FSB tile `cov` raster (2 m cells) to find the exact rendered water-cover
    boundary x_cov(z) (last COVER_WATER=17 cell -> first land cell). Returns (zs, x_smoothed, step) or None."""
    try:
        from baunatal_core_fsb_utils import _read_fsb, FSB_CACHE
        tiles = []
        for ix, iz in TILES:
            pth = os.path.join(FSB_CACHE, f"{ix}_{iz}.fsb")
            if not os.path.exists(pth):
                return None
            hdr, payload = _read_fsb(pth)
            sec = hdr["sections"]["cov"]
            n = int(hdr.get("coverN", 250))
            size = float(hdr.get("size", 500.0))
            cell = size / float(n)
            cx, cz = float(hdr["cx"]), float(hdr["cz"])
            tiles.append((cx - size * 0.5, cz - size * 0.5, cell, n, payload[sec["off"]:sec["off"] + sec["n"]]))

        def cov_at(x, z):
            for (tx0, tz0, cell, n, arr) in tiles:
                gx = int((x - tx0) / cell)
                gz = int((z - tz0) / cell)
                if 0 <= gx < n and 0 <= gz < n:
                    return arr[gz * n + gx]
            return -1

        zs = []
        z = z_min
        while z <= z_max + 1e-6:
            zs.append(round(z, 3))
            z += step
        raw = []
        for z in zs:
            last_w = None
            found = None
            for k in range(520):
                x = 7344.0 + 0.08 * k
                if cov_at(x, z) == 17:
                    last_w = x
                elif last_w is not None:
                    found = x
                    break
            raw.append(found)
        if sum(1 for v in raw if v is not None) < len(raw) * 0.8:
            return None
        sm = []
        for i in range(len(raw)):
            num = 0.0
            den = 0.0
            for dk, wt in ((-2, 1), (-1, 2), (0, 3), (1, 2), (2, 1)):
                j = i + dk
                if 0 <= j < len(raw) and raw[j] is not None:
                    num += raw[j] * wt
                    den += wt
            sm.append(num / den if den > 0 else None)
        for i in range(len(sm)):
            if sm[i] is None:
                for d in range(1, 14):
                    if i - d >= 0 and sm[i - d] is not None:
                        sm[i] = sm[i - d]
                        break
                    if i + d < len(sm) and sm[i + d] is not None:
                        sm[i] = sm[i + d]
                        break
        return zs, sm, step
    except Exception:
        return None


def apron_height_at(x, z):
    """Return the built Sandstrand apron surface elevation at (x, z), or None if outside the apron."""
    g = _APRON_GRID.get("data")
    if not g:
        return None
    z_lo, z_hi, z_step, x_cols, P, H = g
    if not (z_lo <= z <= z_hi):
        return None
    fi = (z - z_lo) / z_step
    i = max(0, min(len(P) - 2, int(fi)))
    for j in range(x_cols):
        A = P[i][j]; B = P[i][j + 1]; C = P[i + 1][j + 1]; D = P[i + 1][j]
        tris = ((A, B, C, H[i][j], H[i][j + 1], H[i + 1][j + 1]),
                (A, C, D, H[i][j], H[i + 1][j + 1], H[i + 1][j]))
        for (p0, p1, p2, h0, h1, h2) in tris:
            ax, az = p0; bx, bz = p1; cx, cz = p2
            d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
            if abs(d) < 1e-12:
                continue
            l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d
            l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d
            l3 = 1.0 - l1 - l2
            if l1 >= -1e-6 and l2 >= -1e-6 and l3 >= -1e-6:
                return l1 * h0 + l2 * h1 + l3 * h2
    return None


def beach_surf_y(scene, x, z):
    """Cycle 8: Surface height for beach fixtures = max(live FSB ground, built terrain-draped sand apron)."""
    g = scene.ground_y(x, z)
    a = apron_height_at(x, z)
    return a if (a is not None and a > g) else g


def add_terrain_draped_beach_apron(scene, lift=0.022, z_step=1.25, x_cols=16):
    """Cycle 6/7/8: Organic smooth curved Bugasee SE Sandstrand apron with layered PBR rippled sand:
    - warm golden dry rippled sand (BeachSandWarmTexDE)
    - intermediate damp-sand swash gradient band (BeachSandDampTexDE)
    - dark glossy wet swash band toward live FSB water (BeachSandWetTexDE)
    - thin organic alpha-MASK shoreline swash foam ribbon (BeachSwashFoamDE)
    - pebble / dune-grass outer fringe (BeachSandEdgeDE)
    Cycle 8: the inner (water) edge is aligned to the live FSB cover-raster waterline (last COVER_WATER
    cell) with a small local terrain-poke relaxation pass, so the wet sand meets the rendered Sierra
    Water cleanly along the true shoreline with ZERO grass poke-through and minimal surface inflation."""
    cov_tbl = _beach_cov_xw_table()
    if cov_tbl is not None:
        zs, xw_sm, stp = cov_tbl
    else:
        zs, xw_sm = _beach_xw_table(scene, -4854.0, -4748.0, 0.75)
        stp = 0.75

    def interp_xw(z):
        if z <= zs[0]:
            return xw_sm[0]
        if z >= zs[-1]:
            return xw_sm[-1]
        idx = max(0, min(len(zs) - 2, int((z - zs[0]) / stp)))
        t = (z - zs[idx]) / stp
        return xw_sm[idx] * (1.0 - t) + xw_sm[idx + 1] * t

    # Smooth organic almond-shaped outer dry-sand boundary extending into the SW cove corner (Cycle 7/8)
    ctrl = [
        (-4860.0, 7384.0), (-4853.0, 7402.0), (-4846.0, 7410.0), (-4839.0, 7414.8),
        (-4832.0, 7417.4), (-4825.0, 7419.2), (-4817.0, 7421.0), (-4809.0, 7418.4),
        (-4801.0, 7416.0), (-4793.0, 7415.0), (-4786.0, 7416.0), (-4780.0, 7414.2),
        (-4774.0, 7412.0), (-4768.0, 7407.5), (-4762.0, 7401.5), (-4755.0, 7393.5),
        (-4748.0, 7384.0),
    ]

    def xout_of(z):
        if z <= ctrl[0][0]:
            return ctrl[0][1]
        if z >= ctrl[-1][0]:
            return ctrl[-1][1]
        for ci in range(len(ctrl) - 1):
            za, xa = ctrl[ci]
            zb, xb = ctrl[ci + 1]
            if za <= z <= zb:
                t = (z - za) / (zb - za)
                ts = 0.5 * (1.0 - math.cos(math.pi * t))
                return xa + (xb - xa) * ts + 0.45 * math.sin(z * 0.37 + 0.6) + 0.25 * math.sin(z * 0.83 + 2.1)
        return ctrl[-1][1]

    z_lo, z_hi = -4860.0, -4748.0
    n_z = max(8, int(round((z_hi - z_lo) / z_step)))
    zs_grid = [z_lo + (z_hi - z_lo) * i / float(n_z) for i in range(n_z + 1)]
    xo_grid = [xout_of(z) for z in zs_grid]
    xo_sm = []
    for i in range(len(xo_grid)):
        lo = max(0, i - 2)
        hi = min(len(xo_grid), i + 3)
        xo_sm.append(sum(xo_grid[lo:hi]) / float(hi - lo))
    xo_grid = xo_sm
    # Cycle 8: inner edge 4 cm inside the first dry cover cell so the wet band hugs the rendered waterline
    xw_edge = [interp_xw(z) + 0.04 for z in zs_grid]

    # Vertex grid (world XZ + height), then a local poke-relaxation pass raising only vertices whose
    # incident triangles would otherwise dip below the live FSB terrain.
    P = []
    H = []
    for i in range(n_z + 1):
        z = zs_grid[i]
        xw0 = xw_edge[i]
        xo0 = xo_grid[i]
        row_p = []
        row_h = []
        for j in range(x_cols + 1):
            t = j / float(x_cols)
            x = xw0 + (xo0 - xw0) * t
            row_p.append((x, z))
            row_h.append(scene.ground_y(x, z) + lift)
        P.append(row_p)
        H.append(row_h)

    def _tri_w(A, B, C, x, z):
        ax, az = A; bx, bz = B; cx, cz = C
        d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
        if abs(d) < 1e-12:
            return None
        l1 = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d
        l2 = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d
        l3 = 1.0 - l1 - l2
        if l1 < -1e-6 or l2 < -1e-6 or l3 < -1e-6:
            return None
        return (l1, l2, l3)

    def _mesh_h(x, z):
        fi = (z - z_lo) / z_step
        i = max(0, min(n_z - 1, int(fi)))
        for j in range(x_cols):
            A = P[i][j]; B = P[i][j + 1]; C = P[i + 1][j + 1]; D = P[i + 1][j]
            hA = H[i][j]; hB = H[i][j + 1]; hC = H[i + 1][j + 1]; hD = H[i + 1][j]
            # evaluate BOTH quad triangulations (runtime/exporter may pick either diagonal) -> worst (lowest)
            vals = []
            w = _tri_w(A, B, C, x, z)
            if w:
                vals.append(w[0] * hA + w[1] * hB + w[2] * hC)
            w = _tri_w(A, C, D, x, z)
            if w:
                vals.append(w[0] * hA + w[1] * hC + w[2] * hD)
            if vals:
                return min(vals)
            w = _tri_w(A, B, D, x, z)
            if w:
                vals.append(w[0] * hA + w[1] * hB + w[2] * hD)
            w = _tri_w(B, C, D, x, z)
            if w:
                vals.append(w[0] * hB + w[1] * hC + w[2] * hD)
            if vals:
                return min(vals)
        return None

    samples = ((0.10, 0.10), (0.33, 0.10), (0.67, 0.10), (0.90, 0.10),
               (0.10, 0.33), (0.33, 0.33), (0.67, 0.33), (0.90, 0.33),
               (0.10, 0.67), (0.33, 0.67), (0.67, 0.67), (0.90, 0.67),
               (0.10, 0.90), (0.33, 0.90), (0.67, 0.90), (0.90, 0.90),
               (0.25, 0.50), (0.50, 0.25), (0.75, 0.50), (0.50, 0.75))
    for _it in range(28):
        req = [[0.0] * (x_cols + 1) for _ in range(n_z + 1)]
        any_p = False
        for i in range(n_z):
            for j in range(x_cols):
                A = P[i][j]; B = P[i][j + 1]; C = P[i + 1][j + 1]; D = P[i + 1][j]
                for (s, t) in samples:
                    x = (A[0] * (1 - s) + B[0] * s) * (1 - t) + (D[0] * (1 - s) + C[0] * s) * t
                    z = (A[1] * (1 - s) + B[1] * s) * (1 - t) + (D[1] * (1 - s) + C[1] * s) * t
                    # enforce the terrain envelope against BOTH quad triangulations and the chosen ABC/ACD mesh
                    g_here = scene.ground_y(x, z)
                    vals = []
                    w_a = _tri_w(A, B, C, x, z)
                    if w_a:
                        vals.append(w_a[0] * H[i][j] + w_a[1] * H[i][j + 1] + w_a[2] * H[i + 1][j + 1])
                    w_b = _tri_w(A, C, D, x, z)
                    if w_b:
                        vals.append(w_b[0] * H[i][j] + w_b[1] * H[i + 1][j + 1] + w_b[2] * H[i + 1][j])
                    if vals:
                        poke = g_here + 0.004 - min(vals)
                        if poke > 1e-4:
                            any_p = True
                            if w_a:
                                for (ii, jj), ww in zip(((i, j), (i, j + 1), (i + 1, j + 1)), w_a):
                                    req[ii][jj] = max(req[ii][jj], poke * max(ww, 0.34))
                            if w_b:
                                for (ii, jj), ww in zip(((i, j), (i + 1, j + 1), (i + 1, j)), w_b):
                                    req[ii][jj] = max(req[ii][jj], poke * max(ww, 0.34))
                    else:
                        # point lies only in alternate-diagonal triangles (ABD/BCD): use the lower bridge edge
                        w_c = _tri_w(A, B, D, x, z)
                        if w_c:
                            h_here = w_c[0] * H[i][j] + w_c[1] * H[i][j + 1] + w_c[2] * H[i + 1][j]
                            poke = g_here + 0.004 - h_here
                            if poke > 1e-4:
                                any_p = True
                                for (ii, jj), ww in zip(((i, j), (i, j + 1), (i + 1, j)), w_c):
                                    req[ii][jj] = max(req[ii][jj], poke * max(ww, 0.45))
                        w_d = _tri_w(B, C, D, x, z)
                        if w_d:
                            h_here = w_d[0] * H[i][j + 1] + w_d[1] * H[i + 1][j + 1] + w_d[2] * H[i + 1][j]
                            poke = g_here + 0.004 - h_here
                            if poke > 1e-4:
                                any_p = True
                                for (ii, jj), ww in zip(((i, j + 1), (i + 1, j + 1), (i + 1, j)), w_d):
                                    req[ii][jj] = max(req[ii][jj], poke * max(ww, 0.45))
        if not any_p:
            break
        for i in range(n_z + 1):
            for j in range(x_cols + 1):
                if req[i][j] > 0.0:
                    H[i][j] += req[i][j]

    V = []
    for i in range(n_z + 1):
        V.append([(P[i][j][0], H[i][j], P[i][j][1]) for j in range(x_cols + 1)])
    _APRON_GRID["data"] = (z_lo, z_hi, z_step, x_cols, P, H)

    # Build terrain-draped quads with smooth material bands by normalized distance across beach width
    for i in range(n_z):
        for j in range(x_cols):
            t0, t1 = j / float(x_cols), (j + 1) / float(x_cols)
            rm = 0.5 * (t0 + t1)
            p00 = V[i][j]
            p10 = V[i][j + 1]
            p11 = V[i + 1][j + 1]
            p01 = V[i + 1][j]
            if rm < 0.115:
                mat = "BeachSandWetTexDE"
            elif rm < 0.255:
                mat = "BeachSandDampTexDE"
            elif rm < 0.900:
                mat = "BeachSandWarmTexDE"
            else:
                mat = "BeachSandEdgeDE"
            add_quad_world(scene, p00, p10, p11, p01, mat, 3.4, smooth=True, expected_n=(0.0, 1.0, 0.0))

    # Lush alpha-MASK dune-grass tufts scattered organically along the outer dry fringe (Cycle 8: 40 tufts)
    rng = random.Random(6415)
    for tg in range(40):
        zt = -4846.0 + 90.0 * (tg / 25.0) + rng.uniform(-1.2, 1.2)
        xo_t = xout_of(zt)
        off = rng.uniform(-0.35, 0.55) if tg % 2 == 0 else rng.uniform(0.35, 1.5)
        xt = xo_t + off
        skip = False
        for ox_, oz_, rad_ in (
            (7413.5, -4816.0, 5.4), (7403.2, -4801.5, 3.2), (7404.5, -4774.0, 5.0),
            (7426.5, -4795.0, 11.5), (7420.8, -4819.5, 2.2), (7420.8, -4812.5, 2.2),
            (7404.8, -4832.0, 2.4), (7407.4, -4839.0, 2.4), (7399.0, -4838.5, 2.8),
            (7412.5, -4779.5, 2.8), (7395.0, -4806.0, 1.0), (7395.0, -4816.5, 1.0),
            (7395.0, -4827.0, 1.0), (7399.5, -4773.0, 1.0), (7403.5, -4822.5, 1.6),
        ):
            if math.hypot(xt - ox_, zt - oz_) < rad_:
                skip = True
                break
        if skip or not clear_of_asphalt(scene, xt, zt, pad=0.8):
            continue
        gy_t = scene.ground_y(xt, zt)
        if gy_t < 138.4:
            continue
        h_t = rng.uniform(0.42, 0.72)
        w_t = rng.uniform(0.55, 0.85)
        ang = rng.uniform(0.0, math.tau)
        hx, hz = math.cos(ang), math.sin(ang)
        # Cycle 8: root the grass tufts on the draped apron surface (never buried inside sand)
        surf_t = beach_surf_y(scene, xt, zt)
        mid_y = surf_t + h_t * 0.50
        for a_off, mat_c in ((0.0, "BotanicalLeafDarkDE"), (1.35, "BotanicalLeafMaskDE")):
            aa = ang + a_off
            ux_c, uz_c = math.cos(aa), math.sin(aa)
            cl = scene.to_local(xt, mid_y, zt)
            scene.add_foliage_card(cl, (ux_c, 0.0, uz_c), (0.0, 1.0, 0.0), w_t * 0.5, h_t * 0.52, mat_name=mat_c)


def add_beach_towel(scene, cx, cz, yaw_deg=0.0, length=1.75, width=0.78, mat="BeachBallRedDE", stripe_mat=None):
    """Cycle 6: Terrain-draped sunbathing beach towel with optional contrasting center stripe."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    nh, nw = 5, 3

    def P(u, v, lift=0.014):
        wx = cx + u * cu + v * vu
        wz = cz + u * su + v * vv
        return (wx, beach_surf_y(scene, wx, wz) + lift, wz)

    for i in range(nh):
        u0 = -0.5 * length + length * i / float(nh)
        u1 = -0.5 * length + length * (i + 1) / float(nh)
        for j in range(nw):
            v0 = -0.5 * width + width * j / float(nw)
            v1 = -0.5 * width + width * (j + 1) / float(nw)
            q00 = P(u0, v0)
            q10 = P(u1, v0)
            q11 = P(u1, v1)
            q01 = P(u0, v1)
            use_mat = mat
            if stripe_mat and j == 1:
                use_mat = stripe_mat
            add_quad_world(scene, q00, q10, q11, q01, use_mat, 1.8, smooth=True, expected_n=(0.0, 1.0, 0.0))


def add_beach_ball(scene, cx, cz, radius=0.17, seed=1):
    """Cycle 8: Colorful striped inflatable beach ball resting on the sand apron."""
    gy = beach_surf_y(scene, cx, cz)
    yc = gy + radius - 0.015
    mats_b = ("BeachBallRedDE", "BeachBallYellowDE", "BeachBallBlueDE", "SailCreamDE")
    for li, (lat0, lat1) in enumerate(((-math.pi * 0.38, math.pi * 0.12), (math.pi * 0.12, math.pi * 0.5))):
        for si in range(8):
            a0 = math.tau * si / 8.0; a1 = math.tau * (si + 1) / 8.0
            q0 = (cx + radius * math.cos(lat0) * math.cos(a0), yc + radius * math.sin(lat0), cz + radius * math.cos(lat0) * math.sin(a0))
            q1 = (cx + radius * math.cos(lat0) * math.cos(a1), yc + radius * math.sin(lat0), cz + radius * math.cos(lat0) * math.sin(a1))
            q2 = (cx + radius * math.cos(lat1) * math.cos(a1), yc + radius * math.sin(lat1), cz + radius * math.cos(lat1) * math.sin(a1))
            q3 = (cx + radius * math.cos(lat1) * math.cos(a0), yc + radius * math.sin(lat1), cz + radius * math.cos(lat1) * math.sin(a0))
            mcol = mats_b[(si + seed) % len(mats_b)]
            if li == 1:
                apex = (cx, yc + radius, cz)
                add_tri_world(scene, q0, q1, apex, mcol, expected_n=(math.cos(a0), 0.7, math.sin(a0)))
            else:
                add_quad_world(scene, q0, q1, q2, q3, mcol, 1.2, smooth=False,
                               expected_n=(math.cos(0.5 * (a0 + a1)), 0.35, math.sin(0.5 * (a0 + a1))))
    # white polar caps
    for sgn, yy in ((1.0, yc + radius * 0.94), (-1.0, yc - radius * 0.30)):
        pass


def add_beach_rescue_ring_stand(scene, wx, wz, yaw_deg=0.0, height=1.80):
    """Cycle 9: Free-standing DLRG rescue-ring stand on the wet Sandstrand edge.
    Deeply buried concrete footing + galvanized post, red-bordered white board,
    orange/white lifebuoy torus mounted proud of the board, red warning finial."""
    gy = beach_surf_y(scene, wx, wz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    # Concrete footing collar buried 0.65 m into wet sand (top 4.5 cm proud)
    add_oriented_box(scene, wx, wz, yaw_deg, -0.23, 0.23, gy - 0.65, gy + 0.045, -0.23, 0.23,
                     "PierConcreteDE", uv_scale=1.5, skip_bottom=False)
    # Galvanized post buried 0.62 m, rising past board to finial
    add_cyl_world(scene, wx, wz, gy - 0.62, gy + height + 0.12, 0.058, "GalvSteelDE", segs=8, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, wx, wz, gy + height + 0.12, gy + height + 0.25, 0.078, "DlrgRedDE", segs=8,
                  uv_scale=1.4, r_top=0.028, cap_top=True)
    # Bright DLRG yellow rescue board facing +v so the orange/white lifebuoy & red frame read from afar
    y_board_c = gy + 1.08
    bx, bz = wx + 0.075 * vu, wz + 0.075 * vv
    add_oriented_box(scene, bx, bz, yaw_deg, -0.42, 0.42, y_board_c - 0.50, y_board_c + 0.50, -0.025, 0.025,
                     "DlrgYellowDE", uv_scale=1.4, skip_bottom=False)
    # Red border frame (top, bottom, left, right)
    for dyf in (-0.53, 0.505):
        add_oriented_box(scene, bx + 0.026 * vu, bz + 0.026 * vv, yaw_deg, -0.46, 0.46,
                         y_board_c + dyf, y_board_c + dyf + 0.065, -0.022, 0.022, "DlrgRedDE", uv_scale=1.3)
    for duf in (-0.46, 0.40):
        add_oriented_box(scene, bx + 0.026 * vu, bz + 0.026 * vv, yaw_deg, duf, duf + 0.06,
                         y_board_c - 0.50, y_board_c + 0.50, -0.022, 0.022, "DlrgRedDE", uv_scale=1.3)
    # Orange/white lifebuoy ring mounted proud of board front (+v)
    ring_y = y_board_c
    ring_r = 0.30
    rcx, rcz = bx + 0.095 * vu, bz + 0.095 * vv
    for k in range(10):
        a0 = math.tau * k / 10.0
        a1 = math.tau * (k + 1) / 10.0
        p0 = (rcx + ring_r * cu * math.cos(a0), rcz + ring_r * su * math.cos(a0))
        p1 = (rcx + ring_r * cu * math.cos(a1), rcz + ring_r * su * math.cos(a1))
        y0 = ring_y + ring_r * math.sin(a0)
        y1 = ring_y + ring_r * math.sin(a1)
        mat_r = "SailingHullWhiteDE" if k in (1, 2, 6, 7) else "BuoyOrangeDE"
        add_sloped_beam(scene, p0, y0, p1, y1, 0.115, 0.085, mat_r, uv_scale=1.4)


def add_sandcastle(scene, cx, cz, yaw_deg=0.0, scale=1.0, seed=1, flag=True, with_toys=True):
    """Cycle 9: Hand-sculpted Sandstrand sandcastle — stepped sand plinth, curtain ring,
    4 conical-roofed corner bastions, central keep with pyramid roof, red pennant flag,
    inverted red beach bucket and yellow spade. Warm golden sand material."""
    rng = random.Random(int(seed) * 71 + 3)
    gy = beach_surf_y(scene, cx, cz)
    sc = float(scale)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    m = "SandCastleDE"

    def P(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    # Stepped sand plinth (sunken 5 cm into apron)
    add_cyl_world(scene, cx, cz, gy - 0.06, gy + 0.14 * sc, 0.46 * sc, m, segs=6, uv_scale=1.6,
                  cap_top=True, r_top=0.39 * sc)
    # Low curtain ring
    add_cyl_world(scene, cx, cz, gy + 0.12 * sc, gy + 0.32 * sc, 0.33 * sc, m, segs=6, uv_scale=1.6,
                  cap_top=True, r_top=0.32 * sc)
    # 4 corner bastion towers + conical roofs
    for k in range(4):
        ang = math.radians(45.0 + 90.0 * k + 8.0 * rng.uniform(-1, 1))
        tx = cx + 0.33 * sc * math.cos(ang)
        tz = cz + 0.33 * sc * math.sin(ang)
        add_cyl_world(scene, tx, tz, gy + 0.10 * sc, gy + 0.44 * sc, 0.105 * sc, m, segs=4,
                      uv_scale=1.5, cap_top=True, r_top=0.092 * sc)
        add_cyl_world(scene, tx, tz, gy + 0.44 * sc, gy + 0.60 * sc, 0.118 * sc, m, segs=4,
                      uv_scale=1.5, cap_top=True, r_top=0.012 * sc)
    # Central keep drum + pyramid roof
    add_cyl_world(scene, cx, cz, gy + 0.30 * sc, gy + 0.70 * sc, 0.175 * sc, m, segs=5,
                  uv_scale=1.5, cap_top=True, r_top=0.16 * sc)
    add_cyl_world(scene, cx, cz, gy + 0.70 * sc, gy + 0.96 * sc, 0.21 * sc, m, segs=5,
                  uv_scale=1.5, cap_top=True, r_top=0.012 * sc)
    # Pennant stick + red triangular flag
    if flag:
        add_cyl_world(scene, cx, cz, gy + 0.92 * sc, gy + 1.22 * sc, 0.009, "TimberRailDE", segs=3, uv_scale=1.2)
        p_base = (cx, gy + 1.21 * sc, cz)
        p_tip = (cx, gy + 1.14 * sc, cz)
        p_fly = (cx + 0.18 * cu, gy + 1.175 * sc, cz + 0.18 * su)
        add_tri_world(scene, p_base, p_tip, p_fly, "DlrgRedDE", expected_n=(0.0, 0.0, 1.0))
        add_tri_world(scene, p_tip, p_base, p_fly, "DlrgRedDE", expected_n=(0.0, 0.0, -1.0))
    if with_toys:
        # Inverted red plastic beach bucket next to plinth (+u side)
        bx, bz = P(0.58 * sc, 0.16 * sc)
        add_cyl_world(scene, bx, bz, gy - 0.03, gy + 0.19 * sc, 0.105 * sc, "DlrgRedDE", segs=5,
                      uv_scale=1.4, cap_top=True, r_top=0.086 * sc)
        # Yellow spade lying beside the plinth (-u side)
        add_oriented_box(scene, cx, cz, yaw_deg, -0.72 * sc, -0.40 * sc, gy + 0.005, gy + 0.032,
                         -0.075 * sc, 0.075 * sc, "DlrgYellowDE", uv_scale=1.3)
        add_oriented_box(scene, cx, cz, yaw_deg, -0.40 * sc, -0.18 * sc, gy + 0.015, gy + 0.048,
                         -0.022 * sc, 0.022 * sc, "TimberRailDE", uv_scale=1.2)


def add_beach_sunlounger(scene, cx, cz, yaw_deg=0.0, fabric_mat="LoungeTealDE", stripe_mat="LoungeCreamDE",
                         frame_mat="BeachDeckWoodDE", with_headrest=True, towel_mats=None, hat=False):
    """Cycle 10/11: Open-frame wooden Sandstrand sun-lounger / deck chair — light sun-bleached timber
    rails & 3 leg pairs planted in the sand, 5-stripe high-contrast fabric bed deck, inclined backrest
    with double cream stripe + pillow, timber prop strut, optional folded towel & straw sunhat.
    Local +u points toward the foot/lake side; headrest at -u."""
    gy = beach_surf_y(scene, cx, cz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    # Slim timber bed side rails (open underneath — no solid walls)
    for sv in (-0.35, 0.35):
        px, pz = P(0.02, sv)
        add_oriented_box(scene, px, pz, yaw_deg, -0.98, 1.02, gy + 0.245, gy + 0.325, -0.032, 0.032,
                         frame_mat, uv_scale=1.4, skip_bottom=False)
    # 3 pairs of timber legs planted 0.14 m into sand
    for u_c in (-0.86, -0.08, 0.88):
        for sv in (-0.35, 0.35):
            px, pz = P(u_c, sv)
            add_oriented_box(scene, px, pz, yaw_deg, -0.035, 0.035, gy - 0.14, gy + 0.26, -0.035, 0.035,
                             frame_mat, uv_scale=1.4, skip_bottom=False)
    # Foot & hip transverse stretchers joining left/right rails
    for u_c in (0.88, -0.08):
        px, pz = P(u_c, 0.0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.03, 0.03, gy + 0.20, gy + 0.26, -0.34, 0.34,
                         frame_mat, uv_scale=1.4, skip_bottom=False)
    # Horizontal fabric bed deck: 5 alternating stripes (fabric / cream / fabric / cream / fabric)
    for (u0, u1, m_d) in ((-0.64, -0.44, fabric_mat), (-0.44, -0.22, stripe_mat), (-0.22, 0.30, fabric_mat),
                          (0.30, 0.50, stripe_mat), (0.50, 0.98, fabric_mat)):
        px, pz = P(0.5 * (u0 + u1), 0.0)
        add_oriented_box(scene, px, pz, yaw_deg, 0.5 * (u0 - u1), 0.5 * (u1 - u0), gy + 0.295, gy + 0.365,
                         -0.30, 0.30, m_d, uv_scale=1.4, skip_bottom=False)
    # Inclined backrest rising from hip (u=-0.64) to head (u=-1.02, +0.76 m)
    p0 = P(-0.64, 0.0)
    p1 = P(-1.02, 0.0)
    add_sloped_beam(scene, (p0[0], p0[1]), gy + 0.34, (p1[0], p1[1]), gy + 0.76, 0.64, 0.055, fabric_mat, uv_scale=1.4)
    # Two crisp cream stripes across backrest + small cream pillow at head
    for (ua, ub) in ((-0.70, -0.79), (-0.87, -0.96)):
        h0 = P(ua, 0.0); h1 = P(ub, 0.0)
        t0, t1 = (ua + 0.64) / (-0.38), (ub + 0.64) / (-0.38)
        add_sloped_beam(scene, (h0[0], h0[1]), gy + 0.34 + 0.42 * t0, (h1[0], h1[1]), gy + 0.34 + 0.42 * t1,
                        0.645, 0.066, stripe_mat, uv_scale=1.4)
    if with_headrest:
        hp = P(-0.93, 0.0)
        add_sloped_beam(scene, (hp[0], hp[1]), gy + 0.71, (P(-1.03, 0.0)[0], P(-1.03, 0.0)[1]), gy + 0.805,
                        0.39, 0.085, stripe_mat, uv_scale=1.4)
    # Timber prop strut bracing the backrest to the middle leg pair
    s0 = P(-0.22, 0.0); s1 = P(-0.78, 0.0)
    add_sloped_beam(scene, (s0[0], s0[1]), gy + 0.21, (s1[0], s1[1]), gy + 0.54, 0.040, 0.052, frame_mat, uv_scale=1.3)
    # Optional folded colorful beach towel draped over the foot end
    if towel_mats:
        tm0, tm1 = towel_mats[0], towel_mats[1]
        for (va, vb, m_t) in ((-0.28, -0.06, tm0), (-0.06, 0.16, tm1), (0.16, 0.28, tm0)):
            px, pz = P(0.72, 0.5 * (va + vb))
            add_oriented_box(scene, px, pz, yaw_deg, -0.19, 0.19, gy + 0.36, gy + 0.405,
                             -0.5 * (vb - va), 0.5 * (vb - va), m_t, uv_scale=1.3, skip_bottom=False)
        # Hanging drape flap over the side rail (+v side)
        px, pz = P(0.72, 0.325)
        add_oriented_box(scene, px, pz, yaw_deg, -0.19, 0.19, gy + 0.04, gy + 0.37, -0.018, 0.018,
                         tm1, uv_scale=1.3, skip_bottom=False)
    # Optional straw sunhat resting on the seat
    if hat:
        hx, hz = P(-0.30, 0.08)
        add_cyl_world(scene, hx, hz, gy + 0.365, gy + 0.392, 0.215, "LifeguardWoodDE", segs=8, uv_scale=1.4, cap_top=True)
        add_cyl_world(scene, hx, hz, gy + 0.392, gy + 0.515, 0.125, "LifeguardWoodDE", segs=7, uv_scale=1.4,
                      cap_top=True, r_top=0.095)
        add_cyl_world(scene, hx, hz, gy + 0.392, gy + 0.435, 0.13, "LoungeTealDE", segs=7, uv_scale=1.3)


def add_beach_side_table(scene, cx, cz, yaw_deg=0.0, top_mat="StrandBarWoodDE"):
    """Cycle 10: Compact weathered timber beach side table with two cold drinks."""
    gy = beach_surf_y(scene, cx, cz)
    add_cyl_world(scene, cx, cz, gy - 0.12, gy + 0.40, 0.055, "TimberDarkDE", segs=5, uv_scale=1.3)
    add_cyl_world(scene, cx, cz, gy - 0.16, gy + 0.04, 0.18, "TimberDarkDE", segs=6, uv_scale=1.3, r_top=0.14)
    # Octagonal slatted table top
    add_cyl_world(scene, cx, cz, gy + 0.39, gy + 0.445, 0.28, top_mat, segs=8, uv_scale=1.4, cap_top=True)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    # Two drinks: amber bottle & teal soda glass
    bx, bz = cx + 0.10 * cu - 0.06 * su, cz + 0.10 * su + 0.06 * cu
    add_cyl_world(scene, bx, bz, gy + 0.43, gy + 0.66, 0.032, "BoatHullGreenDE", segs=5, uv_scale=1.2, cap_top=True, r_top=0.018)
    gx, gz = cx - 0.09 * cu + 0.07 * su, cz - 0.09 * su + 0.07 * cu
    add_cyl_world(scene, gx, gz, gy + 0.43, gy + 0.585, 0.040, "StrandBarTealDE", segs=6, uv_scale=1.2, cap_top=True)


def add_planter_blooms(scene, cx, cz, yaw_deg=0.0, length=1.55, width=0.36, top_y=0.56, seed=1):
    """Cycle 12: Compact geranium/petunia bloom dressing on a timber deck planter box.
    Low-poly 4-seg green foliage cushions + colorful 4-seg blossom puffs (tri-budget friendly)."""
    rng = random.Random(int(seed) * 37 + 11)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v):
        return (cx + u * cu + v * vu, cz + u * su + v * vv)

    # 3 trailing green foliage cushions along the box rim
    for k in range(3):
        u = -0.48 + 0.48 * k * 1.05 + 0.05
        px, pz = P(u, rng.uniform(-0.05, 0.05))
        rad = rng.uniform(0.17, 0.21)
        add_cyl_world(scene, px, pz, top_y - 0.03, top_y + rad * 1.15, rad, "TrailGreenDE", segs=4,
                      uv_scale=1.3, cap_top=True, r_top=rad * 0.62)
    # 6 colorful blossom puffs sitting proud of the foliage (red/pink/yellow/white)
    bmats = ("BloomRedDE", "BloomPinkDE", "BloomYellowDE", "BloomWhiteDE")
    for k in range(8):
        u = -0.64 + 1.28 * k / 7.0
        v = (-1 if k % 2 == 0 else 1) * 0.085 + rng.uniform(-0.03, 0.03)
        px, pz = P(u, v)
        rad = rng.uniform(0.068, 0.090)
        yb = top_y + rng.uniform(0.12, 0.20)
        mat_b = bmats[k % 2] if k not in (3, 6) else bmats[2 if k == 3 else 3]
        add_cyl_world(scene, px, pz, yb - rad * 0.8, yb + rad * 0.8, rad, mat_b, segs=4,
                      uv_scale=1.2, cap_top=True, r_top=rad * 0.55)


def add_lakeside_wildflower_bed(scene, cx, cz, length=7.5, width=2.4, yaw_deg=0.0, seed=1, block=None):
    """Cycle 12: Low lakeside lawn wildflower & ornamental-grass bed (max ~45 cm, buried into terrain)."""
    rng = random.Random(int(seed) * 53 + 19)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    bmats = ("BloomRedDE", "BloomPinkDE", "BloomYellowDE", "BloomWhiteDE")
    for k in range(5):
        u = rng.uniform(-0.46 * length, 0.46 * length)
        v = rng.uniform(-0.46 * width, 0.46 * width)
        wx = cx + u * cu + v * vu
        wz = cz + u * su + v * vv
        if block is not None and block_of(wx, wz) != block:
            continue
        if not clear_of_asphalt(scene, wx, wz, pad=0.9):
            continue
        gy = scene.ground_y(wx, wz)
        if gy < 138.6:
            continue
        rad = rng.uniform(0.18, 0.25)
        h_t = rng.uniform(0.28, 0.40)
        add_cyl_world(scene, wx, wz, gy - 0.10, gy + h_t, rad, "TrailGreenDE", segs=4,
                      uv_scale=1.3, cap_top=True, r_top=rad * 0.42)
        # 2 blossom puffs per tuft
        for j in range(2):
            ax = wx + rng.uniform(-rad * 0.62, rad * 0.62)
            az = wz + rng.uniform(-rad * 0.62, rad * 0.62)
            br = rng.uniform(0.055, 0.078)
            yb = gy + h_t + rng.uniform(-0.02, 0.07)
            add_cyl_world(scene, ax, az, yb - br * 0.8, yb + br * 0.8, br, bmats[(k + j) % 4],
                          segs=4, uv_scale=1.2, cap_top=True, r_top=br * 0.55)


def add_beach_sunshade(scene, cx, cz, yaw_deg=0.0, mat="ParasolCreamDE", height=1.62):
    """Cycle 6: Compact wind-rated beach sunshade / weekend parasol with sand-screwed pole & canopy."""
    gy = beach_surf_y(scene, cx, cz)
    add_parasol(scene, cx, cz, gy + 0.015, pole_h=height, radius=1.08, mat=mat, segs=6, tilt=0.0)


def add_watersports_rack(scene, cx, cz, yaw_deg=66.0, length=3.3, width=1.35):
    """Cycle 6: Timber lakeside windsurf / SUP & kayak storage rack near DLRG hut.
    Heavy timber A-frame rack posts buried into terrain, longitudinal rails, cradles,
    colorful SUP boards (navy/teal/orange), two windsurf boards with furled sails & a kayak."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu

    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)

    gys = [scene.ground_y(*P(u, v)[0:3:2]) for u in (-0.5 * length, 0.0, 0.5 * length) for v in (-0.5 * width, 0.5 * width)]
    gy_max = max(gys)
    gy_min = min(gys)
    y_ref = gy_max + 0.28
    # Buried timber sleepers/skids under rack footprint
    for pv in (-0.5 * width, 0.5 * width):
        a = P(-0.55 * length, pv, 0)
        b = P(0.55 * length, pv, 0)
        add_beam_world(scene, (a[0], a[2]), (b[0], b[2]), gy_min - 0.28, gy_max + 0.14, 0.14, "PavilionWoodDE", 1.5)
    # 3 post pairs
    post_us = (-0.46 * length, 0.0, 0.46 * length)
    for pu in post_us:
        for sv in (-1.0, 1.0):
            px, _, pz = P(pu, sv * (0.5 * width - 0.08))
            gl = scene.ground_y(px, pz)
            add_oriented_box(scene, px, pz, yaw_deg, -0.065, 0.065, gl - 1.0, y_ref + 1.12, -0.065, 0.065,
                             "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
        # Transverse cradle arms (3 tiers)
        for tier_y, aw in ((0.10, 0.5 * width + 0.18), (0.52, 0.5 * width + 0.16), (0.86, 0.5 * width + 0.12)):
            a0 = P(pu, -aw, 0)
            a1 = P(pu, aw, 0)
            add_beam_world(scene, (a0[0], a0[2]), (a1[0], a1[2]), y_ref + tier_y, y_ref + tier_y + 0.075, 0.075,
                           "TimberRailDE", 1.5)
    # Longitudinal side rails (3 levels)
    for sv in (-1.0, 1.0):
        p0 = P(-0.5 * length, sv * (0.5 * width - 0.02))
        p1 = P(0.5 * length, sv * (0.5 * width - 0.02))
        for ty in (0.14, 0.56, 0.90):
            add_beam_world(scene, (p0[0], p0[2]), (p1[0], p1[2]), y_ref + ty, y_ref + ty + 0.09, 0.075, "TimberRailDE", 1.5)
    # Diagonal back X-braces
    for k in range(2):
        ua, ub = post_us[k], post_us[k + 1]
        b0 = P(ua, -(0.5 * width - 0.08))
        b1 = P(ub, -(0.5 * width - 0.08))
        add_sloped_beam(scene, (b0[0], b0[2]), y_ref + 0.18, (b1[0], b1[2]), y_ref + 0.98, 0.05, 0.06, "TimberDarkDE", 1.4)

    def board_on_cradle(uc_l, y_base_l, board_len, board_w, mat_body, mat_accent, tilt_deg=7.0, fin=True, is_sup=True):
        """Paddleboard / windsurf board resting tilted in cradle (curved nose)."""
        r_b = math.radians(yaw_deg)
        c_b, s_b = math.cos(r_b), math.sin(r_b)
        v_bx, v_bz = -s_b, c_b

        def B(u, v, yy):
            return (cx + u * c_b + v * v_bx, yy, cz + u * s_b + v * v_bz)

        # Tilt around u axis: +v side lifted slightly
        st = math.sin(math.radians(tilt_deg))
        ct = math.cos(math.radians(tilt_deg))
        hl = 0.5 * board_len
        hw = 0.5 * board_w
        th = 0.045 if is_sup else 0.032
        # 5-station hull profile: tail, mid, mid2, shoulder, pointed nose
        sts = [(-hl, 0.62 * hw), (-0.62 * hl, 0.96 * hw), (0.25 * hl, 1.0 * hw), (0.72 * hl, 0.74 * hw), (hl, 0.16 * hw)]
        # Build bottom & top skin quads along stations
        for i in range(len(sts) - 1):
            u0, w0 = sts[i][0] + uc_l, sts[i][1]
            u1, w1 = sts[i + 1][0] + uc_l, sts[i + 1][1]
            for sgn in (-1.0, 1.0):
                # Top & side rounded deck strip
                p_t0 = B(u0, sgn * w0 * ct, y_base_l + (w0 * st * sgn) + th)
                p_t1 = B(u1, sgn * w1 * ct, y_base_l + (w1 * st * sgn) + th)
                p_m0 = B(u0, sgn * (w0 + 0.018), y_base_l + (w0 * st * sgn))
                p_m1 = B(u1, sgn * (w1 + 0.018), y_base_l + (w1 * st * sgn))
                add_quad_world(scene, p_t0, p_t1, p_m1, p_m0, mat_body, 1.4, expected_n=(v_bx * sgn, 0.8, v_bz * sgn))
                # bright deck stripe / footpad accent on center top
                if sgn > 0:
                    q0 = B(u0, 0.05 * w0, y_base_l + th + 0.014)
                    q1 = B(u1, 0.05 * w1, y_base_l + th + 0.014)
                    q2 = B(u1, -0.65 * w1 * ct, y_base_l - 0.65 * w1 * st + th + 0.014)
                    q3 = B(u0, -0.65 * w0 * ct, y_base_l - 0.65 * w0 * st + th + 0.014)
                    add_quad_world(scene, q0, q1, q2, q3, mat_accent, 1.4, expected_n=(0.0, 1.0, 0.0))
        # tail cap
        u_t = sts[0][0] + uc_l
        w_t = sts[0][1]
        add_quad_world(scene,
                       B(u_t, -w_t * ct, y_base_l - w_t * st),
                       B(u_t, w_t * ct, y_base_l + w_t * st),
                       B(u_t, w_t * ct, y_base_l + w_t * st + th),
                       B(u_t, -w_t * ct, y_base_l - w_t * st + th),
                       mat_body, 1.4, expected_n=(-c_b, 0.0, -s_b))
        if fin:
            fx, _, fz = B(u_t + 0.12, 0.0, y_base_l)
            add_oriented_box(scene, fx, fz, yaw_deg, -0.11, 0.11, y_base_l - 0.22, y_base_l - 0.01, -0.018, 0.018,
                             "TimberDarkDE", uv_scale=1.3, skip_bottom=False)

    # 1) Top tier: 3 colorful SUP paddleboards with deck pads
    board_on_cradle(-0.28 * length, y_ref + 0.965, 2.85, 0.76, "BoatHullNavyDE", "BoatTrimYellowDE", tilt_deg=7.0, is_sup=True)
    board_on_cradle(0.26 * length, y_ref + 0.965, 2.55, 0.72, "StrandBarTealDE", "BoatHullCreamDE", tilt_deg=6.0, is_sup=True)
    # middle tier: windsurf boards (slimmer, with mast foot & furled sail sleeve)
    board_on_cradle(-0.24 * length, y_ref + 0.625, 2.65, 0.64, "SailingHullWhiteDE", "BoatTrimBlueDE", tilt_deg=8.0, fin=False, is_sup=False)
    board_on_cradle(0.24 * length, y_ref + 0.625, 2.55, 0.62, "BoatHullRedDE", "SailCreamDE", tilt_deg=8.0, fin=False, is_sup=False)
    # Furled windsurf sails strapped to mid tier (long vertical sail bag rolls)
    for k, (su_l, s_mat) in enumerate(((-0.22 * length, "SailCreamDE"), (0.26 * length, "SailingCanvasBlueDE"))):
        p0 = P(su_l, 0.0)
        p1 = P(su_l + 0.08, 0.0)
        add_sloped_beam(scene, (p0[0], p0[2]), y_ref + 1.05, (p1[0], p1[2]), y_ref + 1.38, 0.13, 0.12, s_mat, 1.4)
    # Bottom tier: 2 bright sit-on-top kayaks in cradles
    board_on_cradle(-0.18 * length, y_ref + 0.235, 3.05, 0.66, "BeachBallBlueDE", "BeachBallYellowDE", tilt_deg=5.0, fin=False, is_sup=True)
    board_on_cradle(0.28 * length, y_ref + 0.235, 2.85, 0.64, "BeachBallRedDE", "SailingHullWhiteDE", tilt_deg=5.0, fin=False, is_sup=True)
    # Pair of timber paddles leaning on rack end (+u end)
    for pi, pv_ in enumerate((-0.25, 0.18)):
        a = P(0.50 * length + 0.32, pv_)
        b = P(0.50 * length - 0.05, pv_ + 0.08)
        ga = scene.ground_y(a[0], a[2])
        add_sloped_beam(scene, (a[0], a[2]), ga + 0.04, (b[0], b[2]), y_ref + 1.02, 0.038, 0.022, "StrandBarWoodDE", 1.3)


def add_foam_strip_quads(scene, mat="BeachSwashFoamDE"):
    """Cycle 8: Crisp low-tri alpha-MASK shoreline swash foam ribbon hugging the live FSB cover-raster
    waterline (first dry cover cell) and the wet beach edge. 3 columns across the swash (water crest ->
    lacy mid wash -> trailing sand fringe) so the foam hugs the curved bank and sits ABOVE the wet-sand
    apron and just above the rendered Sierra Water surface."""
    cov_tbl = _beach_cov_xw_table()
    if cov_tbl is not None:
        zs, xw_sm, stp = cov_tbl
    else:
        zs, xw_sm = _beach_xw_table(scene, -4854.0, -4748.0, 0.75)
        stp = 0.75

    def interp_xw(z):
        if z <= zs[0]:
            return xw_sm[0]
        if z >= zs[-1]:
            return xw_sm[-1]
        idx = max(0, min(len(zs) - 2, int((z - zs[0]) / stp)))
        t = (z - zs[idx]) / stp
        return xw_sm[idx] * (1.0 - t) + xw_sm[idx + 1] * t

    foam_z0, foam_z1 = -4856.0, -4753.0
    n_f = int(round((foam_z1 - foam_z0) / 1.8))
    prev_cols = None
    prev_u = 0.0
    cum_len = 0.0
    for k in range(n_f + 1):
        zf = foam_z0 + (foam_z1 - foam_z0) * k / float(n_f)
        xc = interp_xw(zf)
        wob = 0.26 * math.sin(zf * 0.62 + 0.5) + 0.14 * math.sin(zf * 1.35 + 1.7)
        x_w = xc + wob - 0.95      # outer water crest
        x_m = xc + wob + 0.35      # mid wash on damp/wet sand
        x_s = xc + wob + 1.70      # trailing inner wash on warm sand
        gy_w = scene.ground_y(xc - 0.45, zf)
        y_w = max(WATER_Y - 0.17, gy_w - 0.135) + 0.012
        a_m = apron_height_at(x_m, zf)
        g_m = a_m if a_m is not None else scene.ground_y(x_m, zf) + 0.03
        y_m = max(y_w + 0.035, g_m + 0.022)
        a_s = apron_height_at(x_s, zf)
        g_s = a_s if a_s is not None else scene.ground_y(x_s, zf) + 0.03
        y_s = max(y_m + 0.01, g_s + 0.026)
        cols = ((x_w, y_w, zf), (x_m, y_m, zf), (x_s, y_s, zf))
        if prev_cols is not None:
            cum_len += math.hypot(zf - prev_cols[0][2], 0.5 * ((cols[0][0] - prev_cols[0][0]) + (cols[2][0] - prev_cols[2][0])))
            cur_u = cum_len / 5.0
            vs = (0.0, 0.55, 1.0)
            for ci in range(2):
                pA = prev_cols[ci]; pB = cols[ci]; pC = cols[ci + 1]; pD = prev_cols[ci + 1]
                vA, vB = vs[ci], vs[ci + 1]
                # order along U (prev->cur) x V (water->sand)
                pts = [pA, pB, pC, pD]
                uvs = [(prev_u, vA), (cur_u, vA), (cur_u, vB), (prev_u, vB)]
                pts, flipped = _flip_for_normal(scene, pts[0], pts[1], pts[2], pts[3], (0.0, 1.0, 0.0))
                if flipped:
                    uvs = [uvs[0], uvs[3], uvs[2], uvs[1]]
                loc = [scene.to_local(*p) for p in pts]
                idxs = [scene.mesh.add_vert(*p) for p in loc]
                scene.mesh.add_face(idxs, rmat(mat), uvs=uvs, smooth=True)
            prev_u = cur_u
        prev_cols = cols


def add_boulder_cluster(scene, cx, cz, scale=1.0, seed=1, n_rocks=2, mat="BoulderGreyDE"):
    """Cycle 5: Naturalistic faceted shoreline boulder(s) buried into beach/water terrain."""
    rng = random.Random(int(seed) * 97 + 13)
    for k in range(n_rocks):
        ox = 0.0 if k == 0 else rng.uniform(-0.9, 0.9) * scale
        oz = 0.0 if k == 0 else rng.uniform(-0.9, 0.9) * scale
        wx, wz = cx + ox, cz + oz
        sc_k = scale * (1.0 if k == 0 else rng.uniform(0.48, 0.72))
        gy = beach_surf_y(scene, wx, wz)
        base_y = min(gy, WATER_Y + 0.02) - 0.26 * sc_k
        h_tot = rng.uniform(0.42, 0.68) * sc_k
        r_base = rng.uniform(0.52, 0.78) * sc_k
        n_seg = 6
        ang0 = rng.uniform(0, math.tau)
        bot_ring = []
        mid_ring = []
        top_ring = []
        for s in range(n_seg):
            a = ang0 + math.tau * s / n_seg + rng.uniform(-0.14, 0.14)
            rb = r_base * rng.uniform(0.86, 1.10)
            rm = r_base * rng.uniform(0.74, 0.96)
            rt = r_base * rng.uniform(0.28, 0.46)
            bot_ring.append((wx + rb * math.cos(a), base_y, wz + rb * math.sin(a)))
            mid_ring.append((wx + rm * math.cos(a + 0.12), base_y + h_tot * 0.56, wz + rm * math.sin(a + 0.12)))
            top_ring.append((wx + rt * math.cos(a - 0.08), base_y + h_tot * rng.uniform(0.86, 1.02), wz + rt * math.sin(a - 0.08)))
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            b0, b1 = bot_ring[s], bot_ring[sn]
            m0, m1 = mid_ring[s], mid_ring[sn]
            t0, t1 = top_ring[s], top_ring[sn]
            ex = math.cos(ang0 + math.tau * (s + 0.5) / n_seg)
            ez = math.sin(ang0 + math.tau * (s + 0.5) / n_seg)
            add_quad_world(scene, b0, b1, m1, m0, mat, 1.2, smooth=False, expected_n=(ex, -0.2, ez))
            add_quad_world(scene, m0, m1, t1, t0, mat, 1.2, smooth=False, expected_n=(ex * 0.85, 0.65, ez * 0.85))
        add_quad_world(scene, top_ring[0], top_ring[2], top_ring[4], top_ring[5], mat, 1.2, smooth=False, expected_n=(0, 1, 0))
        add_quad_world(scene, top_ring[0], top_ring[4], top_ring[2], top_ring[1], mat, 1.2, smooth=False, expected_n=(0, 1, 0))


def add_tube_world(scene, a, b, r0, r1, mat, segs=7, uv_scale=1.4, cap_a=True, cap_b=True):
    """Cycle 6: Smooth tapered rounded tube between arbitrary 3D world points a=(x,y,z) -> b=(x,y,z)."""
    mat = rmat(mat)
    la = scene.to_local(*a)
    lb = scene.to_local(*b)
    dx, dy, dz = lb[0] - la[0], lb[1] - la[1], lb[2] - la[2]
    L = math.sqrt(dx * dx + dy * dy + dz * dz)
    if L < 1e-4:
        return
    ax, ay, az = dx / L, dy / L, dz / L
    # Orthonormal frame perpendicular to axis
    up_ref = (0.0, 1.0, 0.0) if abs(ay) < 0.92 else (1.0, 0.0, 0.0)
    ux = ay * up_ref[2] - az * up_ref[1]
    uy = az * up_ref[0] - ax * up_ref[2]
    uz = ax * up_ref[1] - ay * up_ref[0]
    ul = max(1e-6, math.sqrt(ux * ux + uy * uy + uz * uz))
    ux, uy, uz = ux / ul, uy / ul, uz / ul
    vx = ay * uz - az * uy
    vy = az * ux - ax * uz
    vz = ax * uy - ay * ux
    inv_uv = 1.0 / max(0.1, float(uv_scale))
    ra, rb = [], []
    for i in range(segs):
        ang = math.tau * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ox = ux * ca + vx * sa
        oy = uy * ca + vy * sa
        oz = uz * ca + vz * sa
        ra.append(scene.mesh.add_vert(la[0] + ox * r0, la[1] + oy * r0, la[2] + oz * r0))
        rb.append(scene.mesh.add_vert(lb[0] + ox * r1, lb[1] + oy * r1, lb[2] + oz * r1))
    circ = math.tau * max(r0, r1) * inv_uv
    h_uv = L * inv_uv
    for i in range(segs):
        jn = (i + 1) % segs
        ua = circ * i / segs
        ub = circ * (i + 1) / segs
        scene.mesh.add_face((ra[i], ra[jn], rb[jn], rb[i]), mat,
                            uvs=[(ua, 0.0), (ub, 0.0), (ub, h_uv), (ua, h_uv)], smooth=True)
    if cap_a:
        c = scene.mesh.add_vert(la[0], la[1], la[2])
        for i in range(segs):
            scene.mesh.add_face((c, ra[(i + 1) % segs], ra[i]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])
    if cap_b:
        c = scene.mesh.add_vert(lb[0], lb[1], lb[2])
        for i in range(segs):
            scene.mesh.add_face((c, rb[i], rb[(i + 1) % segs]), mat, uvs=[(0.5, 0.5), (0.0, 0.0), (1.0, 0.0)])


def add_driftwood_log(scene, p0_xz, p1_xz, radius=0.16, seed=1):
    """Cycle 6: Natural weathered beached driftwood log — rounded curved multi-segment tapered
    trunk (8-seg smooth tubes), flared root crown with 2 root lobes & 2 short curved broken branch
    stubs, draped along the sand swash zone (buried slightly -> 0 levitation)."""
    rng = random.Random(int(seed) * 53 + 7)
    x0, z0 = p0_xz
    x1, z1 = p1_xz
    L = math.hypot(x1 - x0, z1 - z0)
    if L < 0.8:
        return
    ux, uz = (x1 - x0) / L, (z1 - z0) / L
    vx, vz = -uz, ux
    n_seg = 7
    # curved spine stations (x, y_center, z, r)
    stations = []
    bend_amp = rng.uniform(0.14, 0.24) * L * 0.22
    bend_sign = 1.0 if rng.random() < 0.5 else -1.0
    for k in range(n_seg + 1):
        t = k / float(n_seg)
        bend = bend_sign * math.sin(math.pi * t) * bend_amp + 0.05 * math.sin(math.pi * 3.0 * t + seed)
        wx = x0 + (x1 - x0) * t + vx * bend
        wz = z0 + (z1 - z0) * t + vz * bend
        gy = beach_surf_y(scene, wx, wz)
        # thick gnarly root end tapering to broken thin tip; slight waist irregularity
        r = radius * (1.24 - 0.62 * t) * (0.94 + 0.12 * math.sin(t * 9.0 + seed))
        cy = gy + r * 0.60
        stations.append((wx, cy, wz, r))
    for k in range(n_seg):
        ax, ay, az, ar = stations[k]
        bx, by, bz, br = stations[k + 1]
        add_tube_world(scene, (ax, ay, az), (bx, by, bz), ar, br, "DriftwoodDE", segs=8, uv_scale=1.5,
                       cap_a=(k == 0), cap_b=(k == n_seg - 1))
    # Flared root crown at thick end (3 short rounded root lobes splaying out into sand)
    rx0, ry0, rz0, rr0 = stations[0]
    for ri, ang in enumerate((0.55 + rng.uniform(-0.2, 0.2), 3.55 + rng.uniform(-0.25, 0.25), 5.3 + rng.uniform(-0.2, 0.2))):
        ca, sa = math.cos(ang), math.sin(ang)
        l_len = rr0 * (1.55 + 0.35 * (ri % 2))
        ex = rx0 + (ux * ca + vx * sa) * l_len
        ez = rz0 + (uz * ca + vz * sa) * l_len
        gy_e = beach_surf_y(scene, ex, ez)
        add_tube_world(scene, (rx0 + (ex - rx0) * 0.05, ry0 + rr0 * 0.10, rz0 + (ez - rz0) * 0.05),
                       (ex, gy_e + rr0 * 0.38, ez), rr0 * 0.62, rr0 * 0.26, "DriftwoodDE", segs=7, uv_scale=1.4,
                       cap_a=False, cap_b=True)
    # Two short curved broken branch stubs (2-segment bent round limbs)
    for bi, tb in enumerate((0.24, 0.58)):
        tb_ = tb + rng.uniform(-0.04, 0.04)
        kk = min(n_seg - 1, int(tb_ * n_seg))
        ft = tb_ * n_seg - kk
        sx = stations[kk][0] + (stations[kk + 1][0] - stations[kk][0]) * ft
        sy = stations[kk][1] + (stations[kk + 1][1] - stations[kk][1]) * ft
        sz = stations[kk][2] + (stations[kk + 1][2] - stations[kk][2]) * ft
        sr = stations[kk][3]
        sgn = 1.0 if bi == 0 else -1.0
        out_d = (sr * 1.05, sr * 0.85, sr * 0.42)
        jx = sx + vx * sgn * out_d[0] + ux * 0.22 * sr
        jz = sz + vz * sgn * out_d[0] + uz * 0.22 * sr
        jy = sy + out_d[1]
        # second bent tip segment
        tx = jx + (vx * sgn * 0.42 + ux * 0.45) * sr
        tz = jz + (vz * sgn * 0.42 + uz * 0.45) * sr
        ty = jy + out_d[2] * 1.15
        add_tube_world(scene, (sx, sy + sr * 0.25, sz), (jx, jy, jz), sr * 0.46, sr * 0.32, "DriftwoodDE",
                       segs=7, uv_scale=1.3, cap_a=False, cap_b=False)
        add_tube_world(scene, (jx, jy, jz), (tx, ty, tz), sr * 0.32, sr * 0.17, "DriftwoodDE",
                       segs=7, uv_scale=1.3, cap_a=False, cap_b=True)


def add_channel_buoy(scene, wx, wz, kind="red"):
    """Cycle 5: Red/green channel navigation buoy with topmark, radar mast & warm beacon
    for the West T-pier and south slip-pier bay mouths. Grounded by submerged chain + sinker."""
    gy_lake = min(scene.ground_y(wx, wz) - 0.35, 135.82)
    y_wl = WATER_Y
    body_mat = "NavBuoyRedDE" if kind == "red" else "NavBuoyGreenDE"
    # Submerged anchor chain + concrete sinker
    add_cyl_world(scene, wx, wz, gy_lake, y_wl + 0.10, 0.07, "TimberDarkDE", segs=6, uv_scale=1.2)
    add_oriented_box(scene, wx, wz, 0.0, -0.30, 0.30, gy_lake - 0.14, gy_lake + 0.20, -0.30, 0.30,
                     "PierConcreteDE", uv_scale=1.2, skip_bottom=False)
    # Main buoyant float drum (skirt sunk below terrain to guarantee 0 levitation)
    add_cyl_world(scene, wx, wz, y_wl - 0.28, y_wl + 0.54, 0.44, body_mat, segs=8, uv_scale=1.4,
                  cap_top=True, r_top=0.38)
    # Reflective white band
    add_cyl_world(scene, wx, wz, y_wl + 0.16, y_wl + 0.32, 0.448, "SailingHullWhiteDE", segs=8, uv_scale=1.4)
    # Tapered neck
    add_cyl_world(scene, wx, wz, y_wl + 0.54, y_wl + 0.76, 0.38, body_mat, segs=8, uv_scale=1.4,
                  r_top=0.18)
    # Topmark: red = flat drum (cylinder), green = cone pointing up
    if kind == "red":
        add_cyl_world(scene, wx, wz, y_wl + 0.86, y_wl + 1.16, 0.22, body_mat, segs=8, uv_scale=1.4, cap_top=True)
    else:
        add_cyl_world(scene, wx, wz, y_wl + 0.86, y_wl + 1.22, 0.23, body_mat, segs=8, uv_scale=1.4, cap_top=True, r_top=0.04)
    # Radar reflector cross + beacon mast with warm light globe
    add_cyl_world(scene, wx, wz, y_wl + 0.55, y_wl + 1.48, 0.028, "GalvSteelDE", segs=6, uv_scale=1.2)
    add_oriented_box(scene, wx, wz, 38.0, -0.16, 0.16, y_wl + 1.26, y_wl + 1.42, -0.02, 0.02, "PlaqueMetalDE", uv_scale=1.2)
    add_cyl_world(scene, wx, wz, y_wl + 1.46, y_wl + 1.66, 0.095, "WarmLampGlowDE", segs=6, uv_scale=1.3, cap_top=True)
    add_cyl_world(scene, wx, wz, y_wl + 1.64, y_wl + 1.74, 0.115, "PavilionRoofDE", segs=6, uv_scale=1.3, r_top=0.03, cap_top=True)


def add_floating_berth_light(scene, wx, wz, yaw_deg=0.0):
    """Cycle 5: Low-level floating harbour berth lantern anchored in the slip/T-pier bay,
    creating warm dusk reflections on Sierra Water. Strictly grounded via submerged chain+sinker."""
    gy_lake = min(scene.ground_y(wx, wz) - 0.35, 135.82)
    y_wl = WATER_Y
    add_cyl_world(scene, wx, wz, gy_lake, y_wl + 0.10, 0.055, "TimberDarkDE", segs=6, uv_scale=1.2)
    add_oriented_box(scene, wx, wz, 0.0, -0.24, 0.24, gy_lake - 0.12, gy_lake + 0.16, -0.24, 0.24,
                     "PierConcreteDE", uv_scale=1.2, skip_bottom=False)
    # Low dark float collar (bottom skirt below lakebed terrain -> grounded)
    add_cyl_world(scene, wx, wz, y_wl - 0.24, y_wl + 0.14, 0.28, "PavilionRoofDE", segs=8, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, wx, wz, y_wl + 0.04, y_wl + 0.16, 0.295, "StrandBarWoodDE", segs=8, uv_scale=1.4)
    # Slim lantern pole + cross bracket + warm globe
    add_cyl_world(scene, wx, wz, y_wl + 0.12, y_wl + 0.64, 0.032, "PlaqueMetalDE", segs=6, uv_scale=1.2)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    add_beam_world(scene, (wx - 0.16 * cu, wz - 0.16 * su), (wx + 0.16 * cu, wz + 0.16 * su),
                   y_wl + 0.60, y_wl + 0.65, 0.04, "PlaqueMetalDE", 1.2)
    add_cyl_world(scene, wx, wz, y_wl + 0.65, y_wl + 0.87, 0.115, "WarmLampGlowDE", segs=6, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, wx, wz, y_wl + 0.86, y_wl + 0.97, 0.14, "PavilionRoofDE", segs=6, uv_scale=1.4, r_top=0.035, cap_top=True)


def add_pier_cleat(scene, wx, wz, deck_y=DECK_Y, yaw_deg=0.0, with_rope=True):
    """Cycle 5: Cast-iron twin-horn mooring cleat bolted to timber pier deck with optional coiled line."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    # Base plate
    add_oriented_box(scene, wx, wz, yaw_deg, -0.22, 0.22, deck_y, deck_y + 0.022, -0.085, 0.085,
                     "PlaqueMetalDE", uv_scale=1.4, skip_bottom=False)
    # Two posts & horn bar
    for su_ in (-0.13, 0.13):
        px, pz = wx + su_ * cu, wz + su_ * su
        add_cyl_world(scene, px, pz, deck_y + 0.02, deck_y + 0.115, 0.032, "PlaqueMetalDE", segs=6, uv_scale=1.2)
    add_beam_world(scene, (wx - 0.23 * cu, wz - 0.23 * su), (wx + 0.23 * cu, wz + 0.23 * su),
                   deck_y + 0.10, deck_y + 0.17, 0.068, "DockDoorDE", 1.2)
    if with_rope:
        rx, rz = wx + 0.26 * vu, wz + 0.26 * vv
        add_cyl_world(scene, rx, rz, deck_y, deck_y + 0.045, 0.165, "MooringRopeDE", segs=8, uv_scale=1.4)
        add_cyl_world(scene, rx, rz, deck_y + 0.04, deck_y + 0.085, 0.155, "MooringRopeDE", segs=8, uv_scale=1.4)


def add_pier_lantern_post(scene, wx, wz, base_y=DECK_Y, arm_dir=(1.0, 0.0), height=1.58):
    """Cycle 5: Compact timber/metal berth lamp post mounted on pier rail with hanging warm globe lantern."""
    ax, az = arm_dir
    al = max(0.01, math.hypot(ax, az))
    ax, az = ax / al, az / al
    y_top = base_y + height
    # Post buried 0.18 m into pier deck
    add_cyl_world(scene, wx, wz, base_y - 0.18, y_top, 0.052, "TimberDarkDE", segs=6, uv_scale=1.4)
    add_cyl_world(scene, wx, wz, base_y, base_y + 0.55, 0.068, "TimberRailDE", segs=6, uv_scale=1.4)
    # Curved-style bracket arm outward
    p_arm = (wx + ax * 0.42, wz + az * 0.42)
    add_beam_world(scene, (wx, wz), p_arm, y_top - 0.07, y_top, 0.045, "PlaqueMetalDE", 1.3)
    add_sloped_beam(scene, (wx + ax * 0.03, wz + az * 0.03), y_top - 0.36, p_arm, y_top - 0.08, 0.028, 0.028,
                    "PlaqueMetalDE", 1.2)
    # Hanging warm globe lantern + dark hood
    add_cyl_world(scene, p_arm[0], p_arm[1], y_top - 0.10, y_top - 0.02, 0.02, "PlaqueMetalDE", segs=5, uv_scale=1.2)
    add_cyl_world(scene, p_arm[0], p_arm[1], y_top - 0.14, y_top - 0.04, 0.14, "PavilionRoofDE", segs=6, uv_scale=1.4,
                  r_top=0.045, cap_top=True)
    add_cyl_world(scene, p_arm[0], p_arm[1], y_top - 0.36, y_top - 0.13, 0.105, "WarmLampGlowDE", segs=6, uv_scale=1.4,
                  cap_top=True)


def add_ground_lantern_post(scene, cx, cz, height=2.25, double=False):
    """Cycle 5: Outdoor terrace/pathway lantern post with buried concrete foot & warm glass globe."""
    gy = scene.ground_y(cx, cz)
    add_cyl_world(scene, cx, cz, gy - 0.45, gy + 0.09, 0.14, "PierConcreteDE", segs=6, uv_scale=1.4)
    add_cyl_world(scene, cx, cz, gy + 0.05, gy + 0.28, 0.085, "PlaqueMetalDE", segs=6, uv_scale=1.3, r_top=0.055)
    add_cyl_world(scene, cx, cz, gy + 0.25, gy + height, 0.042, "TimberDarkDE", segs=6, uv_scale=1.4)
    y_l = gy + height
    add_cyl_world(scene, cx, cz, y_l - 0.02, y_l + 0.08, 0.105, "PlaqueMetalDE", segs=6, uv_scale=1.4)
    add_cyl_world(scene, cx, cz, y_l + 0.07, y_l + 0.30, 0.105, "WarmLampGlowDE", segs=6, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, cx, cz, y_l + 0.29, y_l + 0.41, 0.145, "PavilionRoofDE", segs=6, uv_scale=1.4, r_top=0.035, cap_top=True)
    if double:
        for sgn in (-1.0, 1.0):
            add_beam_world(scene, (cx, cz), (cx + sgn * 0.32, cz), y_l - 0.05, y_l + 0.01, 0.04, "PlaqueMetalDE", 1.2)
            add_cyl_world(scene, cx + sgn * 0.32, cz, y_l - 0.22, y_l + 0.02, 0.085, "WarmLampGlowDE", segs=6, uv_scale=1.4, cap_top=True)
            add_cyl_world(scene, cx + sgn * 0.32, cz, y_l + 0.01, y_l + 0.09, 0.11, "PavilionRoofDE", segs=6, uv_scale=1.4, r_top=0.03, cap_top=True)


def add_bollard_light(scene, wx, wz, height=0.86):
    """Cycle 5: Low pathway bollard lantern with warm glow band."""
    gy = scene.ground_y(wx, wz)
    add_cyl_world(scene, wx, wz, gy - 0.35, gy + 0.06, 0.10, "PierConcreteDE", segs=6, uv_scale=1.3)
    add_cyl_world(scene, wx, wz, gy + 0.03, gy + height - 0.24, 0.068, "TimberDarkDE", segs=6, uv_scale=1.4)
    add_cyl_world(scene, wx, wz, gy + height - 0.25, gy + height - 0.04, 0.074, "WarmLampGlowDE", segs=6, uv_scale=1.4)
    add_cyl_world(scene, wx, wz, gy + height - 0.05, gy + height + 0.05, 0.085, "PavilionRoofDE", segs=6, uv_scale=1.4, r_top=0.03, cap_top=True)


def add_life_ring_station(scene, wx, wz, base_y, yaw_deg=0.0):
    """Cycle 5: Lakeside lifebuoy / rescue ring station on white board & orange torus."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    add_cyl_world(scene, wx, wz, base_y - 0.22, base_y + 1.55, 0.058, "GalvSteelDE", segs=6, uv_scale=1.4)
    # Board mounted facing +v
    bx, bz = wx + 0.075 * vu, wz + 0.075 * vv
    add_oriented_box(scene, bx, bz, yaw_deg, -0.40, 0.40, base_y + 0.62, base_y + 1.52, -0.025, 0.025,
                     "SailingHullWhiteDE", uv_scale=1.4, skip_bottom=False)
    # Red border frame
    add_oriented_box(scene, bx + 0.03 * vu, bz + 0.03 * vv, yaw_deg, -0.44, 0.44, base_y + 0.58, base_y + 0.65,
                     -0.02, 0.02, "DlrgRedDE", uv_scale=1.3)
    add_oriented_box(scene, bx + 0.03 * vu, bz + 0.03 * vv, yaw_deg, -0.44, 0.44, base_y + 1.49, base_y + 1.56,
                     -0.02, 0.02, "DlrgRedDE", uv_scale=1.3)
    # Lifebuoy ring: 8-segment ring around board center
    ring_y = base_y + 1.07
    ring_r = 0.29
    rcx, rcz = bx + 0.085 * vu, bz + 0.085 * vv
    for k in range(8):
        a0 = math.tau * k / 8.0
        a1 = math.tau * (k + 1) / 8.0
        p0 = (rcx + ring_r * cu * math.cos(a0), rcz + ring_r * su * math.cos(a0))
        p1 = (rcx + ring_r * cu * math.cos(a1), rcz + ring_r * su * math.cos(a1))
        y0 = ring_y + ring_r * math.sin(a0)
        y1 = ring_y + ring_r * math.sin(a1)
        mat_r = "SailingHullWhiteDE" if k in (1, 5) else "BuoyOrangeDE"
        add_sloped_beam(scene, p0, y0, p1, y1, 0.11, 0.075, mat_r, uv_scale=1.4)


def add_ramp_gateway_portal(scene, pL_xz, pR_xz, sign_mat="SignSeglerheimDE"):
    """Cycle 5: Hero timber & lantern entrance gateway portal framing the Seglerheim
    accessible ramp landing (two heavy oak posts, crossbeam, mini roof, double-sided
    'SEGLERGASTSTAETTE' sign & warm hanging lantern)."""
    xL, zL = pL_xz
    xR, zR = pR_xz
    dx, dz = xR - xL, zR - zL
    span = math.hypot(dx, dz)
    if span < 1.2:
        return
    ux, uz = dx / span, dz / span        # across gateway (from L to R)
    nx, nz = -uz, ux                     # along ramp axis
    yaw_u = math.degrees(math.atan2(uz, ux))
    gyL = scene.ground_y(xL, zL)
    gyR = scene.ground_y(xR, zR)
    gy_hi = max(gyL, gyR)
    y_beam_bot = gy_hi + 2.42
    y_beam_top = y_beam_bot + 0.24
    for (px, pz, gy_p) in ((xL, zL, gyL), (xR, zR, gyR)):
        # Heavy 0.15 m oak posts buried 0.95 m into slope
        add_oriented_box(scene, px, pz, yaw_u, -0.085, 0.085, gy_p - 0.95, y_beam_top + 0.04, -0.085, 0.085,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
        # Foot collar stone
        add_oriented_box(scene, px, pz, yaw_u, -0.16, 0.16, gy_p - 0.35, gy_p + 0.12, -0.16, 0.16,
                         "PierConcreteDE", uv_scale=1.5, skip_bottom=False)
        # Diagonal knee brace
        add_sloped_beam(scene, (px + 0.10 * ux * (1 if px == xL else -1), pz + 0.10 * uz * (1 if pz == zL else -1)),
                        y_beam_bot - 0.55,
                        (px + 0.45 * ux * (1 if px == xL else -1), pz + 0.45 * uz * (1 if pz == zL else -1)),
                        y_beam_bot, 0.075, 0.085, "TimberDarkDE", uv_scale=1.4)
    # Crossbeam & cap roof
    add_beam_world(scene, (xL - 0.38 * ux, zL - 0.38 * uz), (xR + 0.38 * ux, zR + 0.38 * uz),
                   y_beam_bot, y_beam_top, 0.20, "PavilionWoodDE", 1.5)
    add_beam_world(scene, (xL - 0.48 * ux, zL - 0.48 * uz), (xR + 0.48 * ux, zR + 0.48 * uz),
                   y_beam_top + 0.01, y_beam_top + 0.085, 0.56, "PavilionRoofDE", 1.8)
    # Double-sided sign board hanging under beam
    mx, mz = 0.5 * (xL + xR), 0.5 * (zL + zR)
    sw = min(2.45, span - 1.1)
    sy_c = y_beam_bot - 0.38
    sh = 0.58
    add_oriented_box(scene, mx, mz, yaw_u, -0.5 * sw - 0.07, 0.5 * sw + 0.07, sy_c - 0.5 * sh - 0.07, sy_c + 0.5 * sh + 0.07,
                     -0.055, 0.055, "PlaqueMetalDE", uv_scale=1.5)
    # Hanger rods
    for su_ in (-0.5 * sw + 0.22, 0.5 * sw - 0.22):
        hx, hz = mx + su_ * ux, mz + su_ * uz
        add_cyl_world(scene, hx, hz, sy_c + 0.5 * sh + 0.05, y_beam_bot + 0.02, 0.02, "GalvSteelDE", segs=5)
    # Screen-right normal: when looking along -nx toward building, right = (-nz, nx)? We'll just make both faces correctly oriented.
    for sgn_n, fn in ((1.0, (nx, nz)), (-1.0, (-nx, -nz))):
        p0 = (mx - 0.5 * sw * ux * sgn_n + 0.062 * nx * sgn_n, sy_c - 0.5 * sh + 0.02, mz - 0.5 * sw * uz * sgn_n + 0.062 * nz * sgn_n)
        p1 = (mx + 0.5 * sw * ux * sgn_n + 0.062 * nx * sgn_n, sy_c - 0.5 * sh + 0.02, mz + 0.5 * sw * uz * sgn_n + 0.062 * nz * sgn_n)
        p2 = (mx + 0.5 * sw * ux * sgn_n + 0.062 * nx * sgn_n, sy_c + 0.5 * sh - 0.02, mz + 0.5 * sw * uz * sgn_n + 0.062 * nz * sgn_n)
        p3 = (mx - 0.5 * sw * ux * sgn_n + 0.062 * nx * sgn_n, sy_c + 0.5 * sh - 0.02, mz - 0.5 * sw * uz * sgn_n + 0.062 * nz * sgn_n)
        add_sign_quad(scene, p0, p1, p2, p3, sign_mat, expected_n=(fn[0], 0.0, fn[1]))
    # Warm lantern hanging from crossbeam center
    add_cyl_world(scene, mx, mz, y_beam_bot - 0.22, y_beam_bot + 0.02, 0.022, "PlaqueMetalDE", segs=5)
    add_cyl_world(scene, mx, mz, y_beam_bot - 0.38, y_beam_bot - 0.24, 0.12, "WarmLampGlowDE", segs=6, uv_scale=1.4, cap_top=True)
    add_cyl_world(scene, mx, mz, y_beam_bot - 0.24, y_beam_bot - 0.16, 0.15, "PavilionRoofDE", segs=6, uv_scale=1.4, r_top=0.04, cap_top=True)


def add_aframe_sign(scene, cx, cz, yaw_deg, sign_mat, w=0.66, h=0.96):
    """Cycle 5: Timber A-frame sidewalk/gastronomy menu board with double-sided poster & buried feet."""
    gy = beach_surf_y(scene, cx, cz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    tilt_f = math.radians(16.0)
    st, ct = math.sin(tilt_f), math.cos(tilt_f)
    # Hinge top bar
    add_beam_world(scene, (cx - 0.5 * w * cu, cz - 0.5 * w * su), (cx + 0.5 * w * cu, cz + 0.5 * w * su),
                   gy + h + 0.02, gy + h + 0.08, 0.065, "PavilionWoodDE", 1.4)
    for sgn in (1.0, -1.0):
        # Leaning panel: top at center v=0, bottom at v = sgn * 0.34 (slightly into sand for 0 levitation)
        y_b = gy - 0.04
        pt_tl = (cx - 0.5 * w * cu, gy + h, cz - 0.5 * w * su)
        pt_tr = (cx + 0.5 * w * cu, gy + h, cz + 0.5 * w * su)
        pt_bl = (cx - 0.5 * w * cu + sgn * 0.36 * vu, y_b, cz - 0.5 * w * su + sgn * 0.36 * vv)
        pt_br = (cx + 0.5 * w * cu + sgn * 0.36 * vu, y_b, cz + 0.5 * w * su + sgn * 0.36 * vv)
        nrm_f = (vu * sgn * ct, st, vv * sgn * ct)
        # Wooden backing slab (thin oriented tilted quads + edges)
        inset_t = 0.07
        def LP(u_, vfrac):
            # u_ along gateway [-w/2, w/2], vfrac 0=bottom..1=top
            return (
                cx + u_ * cu + sgn * 0.36 * (1.0 - vfrac) * vu,
                y_b + (h - 0.06) * vfrac,
                cz + u_ * su + sgn * 0.36 * (1.0 - vfrac) * vv,
            )
        # Backside wood panel
        back_y = -0.045
        def BP(u_, vfrac, off=0.0):
            px, py, pz = LP(u_, vfrac)
            return (px + nrm_f[0] * off, py + nrm_f[1] * off, pz + nrm_f[2] * off)
        add_quad_world(scene, BP(-0.5 * w + 0.04, 0.03, -0.03), BP(0.5 * w - 0.04, 0.03, -0.03),
                       BP(0.5 * w - 0.04, 0.96, -0.03), BP(-0.5 * w + 0.04, 0.96, -0.03),
                       "PavilionWoodDE", 1.4, expected_n=(-nrm_f[0], -nrm_f[1], -nrm_f[2]))
        # Poster face on outward normal
        pw, ph = 0.44 * w, 0.88
        add_sign_quad(scene, BP(-pw, 0.06, 0.012), BP(pw, 0.06, 0.012),
                      BP(pw, 0.92, 0.012), BP(-pw, 0.92, 0.012),
                      sign_mat, expected_n=nrm_f)
        # Side wood rails framing poster
        for su_ in (-0.5 * w + 0.035, 0.5 * w - 0.035):
            add_quad_world(scene, BP(su_ - 0.03, 0.02, 0.016), BP(su_ + 0.03, 0.02, 0.016),
                           BP(su_ + 0.03, 0.97, 0.016), BP(su_ - 0.03, 0.97, 0.016),
                           "TimberDarkDE", 1.4, expected_n=nrm_f)
        for vf0, vf1 in ((0.02, 0.075), (0.91, 0.97)):
            add_quad_world(scene, BP(-0.5 * w + 0.03, vf0, 0.016), BP(0.5 * w - 0.03, vf0, 0.016),
                           BP(0.5 * w - 0.03, vf1, 0.016), BP(-0.5 * w + 0.03, vf1, 0.016),
                           "TimberDarkDE", 1.4, expected_n=nrm_f)


def add_terrace_table_extra(scene, cx, cz, base_y, radius=0.50, seats=3, seed=31, parasol_mat=None):
    """Wrapper for extra terrace tables (reuses add_terrace_table)."""
    add_terrace_table(scene, cx, cz, base_y, radius=radius, seats=seats, seed=seed, parasol_mat=parasol_mat)


def add_hero_berth_cleats_and_lights(scene):
    """Cycle 5: Berthing cleats, pier lantern posts, festoon/pendant warm globes and
    floating berth lights along Seglerheim's West T-pier & lower terrace."""
    # 1) Berthing cleats along West T-pier (dk=138.50) & head
    for cx_, cz_, yaw_c in (
        (7057.0, -4464.6, 82.0),
        (7057.0, -4468.0, 82.0),
        (7075.0, -4464.2, 85.0),
        (7095.0, -4463.5, 85.0),
        (7115.0, -4463.1, 86.0),
    ):
        add_pier_cleat(scene, cx_, cz_, deck_y=DECK_Y, yaw_deg=yaw_c, with_rope=True)
    # 2) Low-level pier lantern posts at West T-pier head & mid pier (warm globe lanterns)
    add_pier_lantern_post(scene, 7057.0, -4464.3, base_y=DECK_Y, arm_dir=(-0.2, -1.0), height=1.62)
    add_pier_lantern_post(scene, 7057.0, -4468.4, base_y=DECK_Y, arm_dir=(-0.2, 1.0), height=1.62)
    add_pier_lantern_post(scene, 7100.0, -4463.9, base_y=DECK_Y, arm_dir=(-0.1, -1.0), height=1.52)
    # 3) Floating low-level berth lights anchored in west bay (warm dusk reflections on Sierra Water)
    for fx, fz, fyaw in ((7058.0, -4444.5, 12.0), (7072.0, -4438.0, 44.0), (7066.0, -4476.5, 78.0)):
        add_floating_berth_light(scene, fx, fz, yaw_deg=fyaw)
    # 4) Red / green channel navigation buoys at west bay mouth
    add_channel_buoy(scene, 7042.0, -4457.5, kind="red")
    add_channel_buoy(scene, 7042.0, -4472.0, kind="green")


def add_tender_boat_with_lines(scene, cx, cz, yaw_deg, length=3.8, beam=1.42,
                               pier_pts=(), hull_mat=None, trim_mat=None, seed=91, with_motor=True):
    """Cycle 5: Small moored sailing-club tender dinghy along the Seglerheim West T-pier
    with two mooring lines tied to pier cleats, hanging fenders and optional compact outboard."""
    add_moored_boat(scene, cx, cz, yaw_deg, length=length, beam=beam, kind="row", hull_mat=hull_mat,
                    trim_mat=trim_mat, seed=seed)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    half_L = 0.5 * length
    y_gun = WATER_Y + 0.44
    # Bow & stern cleats + mooring lines rising to pier deck edge points
    for sgn_u, pier_pt in ((-1.0, pier_pts[0] if len(pier_pts) > 0 else None),
                           (1.0, pier_pts[1] if len(pier_pts) > 1 else None)):
        bx = cx + sgn_u * half_L * 0.86 * cu
        bz = cz + sgn_u * half_L * 0.86 * su
        if pier_pt is not None:
            px, pz = pier_pt
            add_sloped_beam(scene, (bx, bz), y_gun + 0.03, (px, pz), DECK_Y + 0.16, 0.034, 0.034, "MooringRopeDE", 1.3)
    # Compact outboard motor at stern if requested
    if with_motor:
        mx = cx - half_L * 1.02 * cu
        mz = cz - half_L * 1.02 * su
        add_oriented_box(scene, mx, mz, yaw_deg, -0.14, 0.14, y_gun - 0.12, y_gun + 0.34, -0.16, 0.16,
                         "PavilionRoofDE", uv_scale=1.3, skip_bottom=False)
        add_cyl_world(scene, mx - 0.02 * cu, mz - 0.02 * su, WATER_Y - 0.34, y_gun - 0.08, 0.038, "DockDoorDE", segs=6, uv_scale=1.2)
        add_oriented_box(scene, mx - 0.04 * cu, mz - 0.04 * su, yaw_deg, -0.04, 0.04, WATER_Y - 0.36, WATER_Y - 0.10,
                         -0.17, 0.17, "DockDoorDE", uv_scale=1.2, skip_bottom=False)
    # Two cylindrical fenders hanging on the gunwale side facing the pier (+v)
    for sgn_u in (-0.42, 0.42):
        fx = cx + sgn_u * half_L * cu + (beam * 0.50) * vu
        fz = cz + sgn_u * half_L * su + (beam * 0.50) * vv
        add_cyl_world(scene, fx, fz, y_gun - 0.36, y_gun + 0.04, 0.095, "SailingHullWhiteDE", segs=6, uv_scale=1.3, cap_top=True)
        add_cyl_world(scene, fx, fz, y_gun - 0.14, y_gun - 0.08, 0.098, "BoatTrimBlueDE", segs=6, uv_scale=1.3)


def add_lifeguard_watchtower(scene, cx, cz, yaw_deg=115.0):
    """Cycle 5: Iconic German DLRG wooden beach lifeguard watchtower with raised deck,
    timber ladder, sloped sun canopy, rescue ring, patrol flag & buried splayed legs."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    gys = [beach_surf_y(scene, P(u, v)[0], P(u, v)[2]) for u in (-0.95, 0.95) for v in (-0.82, 0.82)]
    gy_max = max(gys)
    gy_min = min(gys)
    y_plat = gy_max + 2.05
    # 4 legs buried deep into beach sand with stone footing blocks
    leg_u = (-0.88, 0.88)
    leg_v = (-0.76, 0.76)
    for lu in leg_u:
        for lv in leg_v:
            px, _, pz = P(lu, lv, 0)
            g_loc = beach_surf_y(scene, px, pz)
            add_oriented_box(scene, px, pz, yaw_deg, -0.075, 0.075, g_loc - 1.05, y_plat + 2.22, -0.075, 0.075,
                             "LifeguardWoodDE", uv_scale=1.4, skip_bottom=False)
            add_oriented_box(scene, px, pz, yaw_deg, -0.17, 0.17, g_loc - 0.35, g_loc + 0.10, -0.17, 0.17,
                             "PierConcreteDE", uv_scale=1.5, skip_bottom=False)
    # Cross braces on sides & back
    for lv in leg_v:
        for sgn in (-1.0, 1.0):
            a = P(-0.88, lv)[0], P(-0.88, lv)[2]
            b = P(0.88, lv)[0], P(0.88, lv)[2]
            add_sloped_beam(scene, a, gy_max + 0.30, b, y_plat - 0.18, 0.065, 0.075, "TimberDarkDE", 1.4)
    # Raised platform deck + joists
    add_oriented_box(scene, cx, cz, yaw_deg, -1.18, 1.18, y_plat - 0.18, y_plat, -0.98, 0.98,
                     "TimberDeckDE", uv_scale=1.6, skip_bottom=False)
    # Safety rails on 3 sides (left/right & front), leaving back open for ladder
    y_rail = y_plat + 0.92
    for lv in leg_v:
        p0, p1 = P(-0.88, lv, 0), P(0.88, lv, 0)
        add_beam_world(scene, (p0[0], p0[2]), (p1[0], p1[2]), y_rail - 0.07, y_rail, 0.095, "TimberRailDE", 1.4)
        add_beam_world(scene, (p0[0], p0[2]), (p1[0], p1[2]), y_plat + 0.46, y_plat + 0.53, 0.065, "TimberRailDE", 1.4)
    # Ladder on back (-v side): two stringers + 5 rungs
    for lu in (-0.28, 0.28):
        p_top = P(lu, -0.76, 0)
        p_bot = P(lu, -1.38, 0)
        add_sloped_beam(scene, (p_bot[0], p_bot[2]), gy_min + 0.08, (p_top[0], p_top[2]), y_plat, 0.065, 0.075,
                        "TimberDarkDE", 1.4)
    for k in range(5):
        t = (k + 0.7) / 5.6
        yy = gy_min + 0.16 + (y_plat - gy_min - 0.16) * t
        vv_l = -1.36 + (1.38 - 0.76) * t
        q0 = P(-0.30, vv_l, 0)
        q1 = P(0.30, vv_l, 0)
        add_beam_world(scene, (q0[0], q0[2]), (q1[0], q1[2]), yy, yy + 0.055, 0.11, "TimberRailDE", 1.4)
    # Sun canopy roof (4 slim posts + sloped corrugated roof with red/white DLRG stripes)
    y_can = y_plat + 2.18
    for cu_ in (-0.92, 0.92):
        for cv_ in (-0.78, 0.78):
            px, _, pz = P(cu_, cv_, 0)
            add_cyl_world(scene, px, pz, y_plat, y_can + 0.08, 0.036, "GalvSteelDE", segs=6, uv_scale=1.3)
    # Sloped roof slab (higher at front +v)
    p_fL = P(-1.32, 1.18, 0); p_fR = P(1.32, 1.18, 0)
    p_bL = P(-1.32, -0.98, 0); p_bR = P(1.32, -0.98, 0)
    y_rf_f, y_rf_b = y_can + 0.36, y_can + 0.06
    add_quad_world(scene, (p_fL[0], y_rf_f, p_fL[2]), (p_fR[0], y_rf_f, p_fR[2]),
                   (p_bR[0], y_rf_b, p_bR[2]), (p_bL[0], y_rf_b, p_bL[2]),
                   "PavilionRoofDE", 1.8, expected_n=(vu * 0.45, 1.0, vv * 0.45))
    # Underside soffit + red/yellow chevron roof fascia strips
    add_quad_world(scene, (p_fL[0], y_rf_f - 0.06, p_fL[2]), (p_bL[0], y_rf_b - 0.06, p_bL[2]),
                   (p_bR[0], y_rf_b - 0.06, p_bR[2]), (p_fR[0], y_rf_f - 0.06, p_fR[2]),
                   "PavilionWoodDE", 1.5, expected_n=(-vu * 0.45, -1.0, -vv * 0.45))
    add_oriented_box(scene, cx + 0.42 * vu, cz + 0.42 * vv, yaw_deg,
                     -1.30, -0.50, y_rf_f - 0.02, y_rf_f + 0.13, -0.02, 0.02, "DlrgRedDE", uv_scale=1.4)
    add_oriented_box(scene, cx + 0.42 * vu, cz + 0.42 * vv, yaw_deg,
                     0.50, 1.30, y_rf_f - 0.02, y_rf_f + 0.13, -0.02, 0.02, "DlrgYellowDE", uv_scale=1.4)
    # Liferbuoy ring hung on front rail (+v)
    ring_cx, _, ring_cz = P(0.0, 0.90, 0)
    ring_y = y_plat + 0.68
    ring_r = 0.26
    for k in range(6):
        a0 = math.tau * k / 6.0
        a1 = math.tau * (k + 1) / 6.0
        q0 = (ring_cx - ring_r * cu * math.cos(a0), ring_cz - ring_r * su * math.cos(a0))
        q1 = (ring_cx - ring_r * cu * math.cos(a1), ring_cz - ring_r * su * math.cos(a1))
        y0 = ring_y + ring_r * math.sin(a0)
        y1 = ring_y + ring_r * math.sin(a1)
        add_sloped_beam(scene, q0, y0, q1, y1, 0.095, 0.065,
                        "SailingHullWhiteDE" if k in (0, 3) else "BuoyOrangeDE", uv_scale=1.3)
    # Patrol flagpole mounted to front-left canopy post with red/yellow lifeguard flag
    fp_p = P(-0.92, 0.78, 0)
    fp_top = y_can + 1.45
    add_cyl_world(scene, fp_p[0], fp_p[2], y_plat, fp_top, 0.028, "GalvSteelDE", segs=6, uv_scale=1.2)
    for k in range(3):
        ya = fp_top - 0.14 - k * 0.22
        yb = ya - 0.20
        off0 = 0.05 + k * 0.03
        c0 = (fp_p[0] + off0 * cu, fp_p[2] + off0 * su)
        c1 = (fp_p[0] + (0.65 + off0) * cu, fp_p[2] + (0.65 + off0) * su)
        add_quad_world(scene, (c0[0], yb, c0[1]), (c1[0], yb, c1[1]), (c1[0], ya, c1[1]), (c0[0], ya, c0[1]),
                       "DlrgRedDE" if k == 1 else "DlrgYellowDE", 1.2, expected_n=(0, 0.2, 1))
        add_quad_world(scene, (c1[0], yb, c1[1]), (c0[0], yb, c0[1]), (c0[0], ya, c0[1]), (c1[0], ya, c1[1]),
                       "DlrgRedDE" if k == 1 else "DlrgYellowDE", 1.2, expected_n=(0, 0.2, -1))


def add_beach_flagpole(scene, cx, cz, primary_mat="DlrgRedDE", secondary_mat="DlrgYellowDE", height=4.4, flag_yaw=32.0):
    """Cycle 5: Beach safety / DLRG flagpole with two-tone red-yellow flag & weighted ground sleeve."""
    gy = beach_surf_y(scene, cx, cz)
    add_cyl_world(scene, cx, cz, gy - 0.45, gy + 0.11, 0.15, "PierConcreteDE", segs=6, uv_scale=1.4)
    add_cyl_world(scene, cx, cz, gy + 0.06, gy + height, 0.046, "GalvSteelDE", segs=6, uv_scale=1.3, r_top=0.028)
    add_cyl_world(scene, cx, cz, gy + height, gy + height + 0.09, 0.058, "DlrgYellowDE", segs=6, uv_scale=1.3, cap_top=True)
    r = math.radians(flag_yaw)
    cu, su = math.cos(r), math.sin(r)
    # Two stacked / split flag colors (red/yellow lifeguard zone flag) with gentle wind curve
    y_top = gy + height - 0.08
    fL, fH = 0.86, 0.58
    # Top half red, bottom half yellow (classic German Rettungsschwimmer red-yellow flag)
    for k, (ymat, y0f, y1f) in enumerate(((primary_mat, y_top - 0.5 * fH, y_top),
                                          (secondary_mat, y_top - fH, y_top - 0.5 * fH))):
        segs_f = 2
        for si in range(segs_f):
            u0, u1 = si * fL / segs_f, (si + 1) * fL / segs_f
            wave0 = 0.05 * si
            wave1 = 0.11 * (si + 1) - 0.05
            p0 = (cx + u0 * cu, y0f, cz + u0 * su + wave0)
            p1 = (cx + u1 * cu, y0f + 0.02 * si, cz + u1 * su + wave1)
            p2 = (cx + u1 * cu, y1f + 0.02 * si, cz + u1 * su + wave1)
            p3 = (cx + u0 * cu, y1f, cz + u0 * su + wave0)
            add_quad_world(scene, p0, p1, p2, p3, ymat, 1.3, expected_n=(0, 0, 1))
            add_quad_world(scene, p1, p0, p3, p2, ymat, 1.3, expected_n=(0, 0, -1))


def add_beach_rules_board(scene, cx, cz, yaw_deg, sign_mat="SignBeachRulesDE", w=1.85, h=1.34):
    """Cycle 5: Strandbad Bugasee / DLRG rules & beach info signboard on twin buried timber posts."""
    gy = beach_surf_y(scene, cx, cz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    gys = [gy] + [beach_surf_y(scene, P(u, 0)[0], P(u, 0)[2]) for u in (-0.72, 0.72)]
    gy_min = min(gys)
    y_top = gy + 2.15
    # Two timber posts
    for su_ in (-0.72, 0.72):
        px, _, pz = P(su_, 0.0, 0)
        gl = beach_surf_y(scene, px, pz)
        add_oriented_box(scene, px, pz, yaw_deg, -0.065, 0.065, gl - 0.75, y_top, -0.065, 0.065,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # Board casing
    bc_y = gy + 1.38
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * w - 0.09, 0.5 * w + 0.09, bc_y - 0.5 * h - 0.09, bc_y + 0.5 * h + 0.09,
                     -0.055, 0.025, "PavilionWoodDE", uv_scale=1.5, skip_bottom=False)
    # Back panel
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * w - 0.09, 0.5 * w + 0.09, bc_y - 0.5 * h - 0.09, bc_y + 0.5 * h + 0.09,
                     -0.06, -0.02, "PavilionRoofDE", uv_scale=1.5, skip_bottom=False)
    # Poster face (+v)
    vq = 0.056
    add_sign_quad(scene, P(-0.5 * w, vq, bc_y - 0.5 * h), P(0.5 * w, vq, bc_y - 0.5 * h),
                  P(0.5 * w, vq, bc_y + 0.5 * h), P(-0.5 * w, vq, bc_y + 0.5 * h),
                  sign_mat, expected_n=(vu, 0, vv))
    # Protective sloped mini roof cap
    add_oriented_box(scene, cx + 0.06 * vu, cz + 0.06 * vv, yaw_deg, -0.5 * w - 0.18, 0.5 * w + 0.18,
                     bc_y + 0.5 * h + 0.09, bc_y + 0.5 * h + 0.16, -0.10, 0.36, "PavilionRoofDE", uv_scale=1.6, skip_bottom=False)


def add_dlrg_lifeguard_hut(scene, cx, cz, yaw_deg=66.0):
    """Cycle 5: Bespoke DLRG lakeside lifeguard hut at SE Sandstrand (Bugasee).
    White plaster + red/yellow DLRG livery, glazed service hatch with timber counter,
    teal personnel door, cool-tone metal mono-pitch roof with deep front overhang,
    crisp 'DLRG WASSERRETTUNG' fascia signage, timber front veranda & steps,
    roof patrol flagpole and wall-mounted lifebuoy."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    # Footprint u +/-1.95, main depth v -1.40..1.40 + front deck v 1.40..2.45
    gys = []
    for u in (-1.95, 0.0, 1.95):
        for v in (-1.40, 1.40, 2.45):
            gys.append(beach_surf_y(scene, P(u, v)[0], P(u, v)[2]))
    gy_min = min(gys)
    gy_max = max(gys)
    y_floor = gy_max + 0.10
    y_wall0 = y_floor + 0.08
    y_eave_f = y_wall0 + 2.52
    y_eave_b = y_wall0 + 2.06
    # 1) Concrete plinth and timber cabin floor
    add_oriented_box(scene, cx, cz, yaw_deg, -2.15, 2.15, gy_min - 0.95, y_floor - 0.08, -1.60, 1.60,
                     "PierConcreteDE", uv_scale=2.0, skip_bottom=False)
    add_oriented_box(scene, cx, cz, yaw_deg, -2.02, 2.02, y_floor - 0.10, y_floor, -1.46, 1.46,
                     "TimberDeckDE", uv_scale=1.8, skip_bottom=False)
    # 2) Main lower red DLRG wainscot & white upper walls (4 sides as solid boxes with openings)
    wall_h_low = 0.88
    y_band = y_wall0 + wall_h_low
    # Core wall block (plaster_cream_de) from y_wall0 to y_wall0+2.28 (mono-pitch roof masks top)
    add_oriented_box(scene, cx, cz, yaw_deg, -1.95, 1.95, y_wall0, y_eave_f - 0.16, -1.40, 1.40,
                     "plaster_cream_de", uv_scale=2.0, skip_bottom=False)
    # Red DLRG wainscot cladding bands on 4 outer faces (proud 0.025m)
    for sgn_v in (-1.0, 1.0):
        off = sgn_v * 1.425
        add_oriented_box(scene, cx + off * vu, cz + off * vv, yaw_deg, -1.98, 1.98, y_wall0, y_band,
                         0.0 if sgn_v > 0 else -0.025, 0.025 if sgn_v > 0 else 0.0,
                         "DlrgRedDE", uv_scale=1.8, skip_bottom=False)
        # Yellow thin stripe above wainscot
        add_oriented_box(scene, cx + off * vu, cz + off * vv, yaw_deg, -1.98, 1.98, y_band, y_band + 0.075,
                         0.0 if sgn_v > 0 else -0.025, 0.025 if sgn_v > 0 else 0.0,
                         "DlrgYellowDE", uv_scale=1.8, skip_bottom=False)
    for sgn_u in (-1.0, 1.0):
        off = sgn_u * 1.975
        add_oriented_box(scene, cx + off * cu, cz + off * su, yaw_deg, 0.0 if sgn_u > 0 else -0.025, 0.025 if sgn_u > 0 else 0.0,
                         y_wall0, y_band, -1.43, 1.43,
                         "DlrgRedDE", uv_scale=1.8, skip_bottom=False)
        add_oriented_box(scene, cx + off * cu, cz + off * su, yaw_deg, 0.0 if sgn_u > 0 else -0.025, 0.025 if sgn_u > 0 else 0.0,
                         y_band, y_band + 0.075, -1.43, 1.43,
                         "DlrgYellowDE", uv_scale=1.8, skip_bottom=False)
    # 3) Front (+v) glazed service hatch / window bay (u -1.25..0.45, sill y_wall0+0.98..header y_wall0+2.02)
    v_f = 1.43
    y_sill = y_wall0 + 0.98
    y_head = y_wall0 + 2.02
    wu0, wu1 = -1.22, 0.42
    # Window glass recessed pane
    add_quad_world(scene, P(wu0, v_f - 0.06, y_sill), P(wu1, v_f - 0.06, y_sill),
                   P(wu1, v_f - 0.06, y_head), P(wu0, v_f - 0.06, y_head),
                   "THA7WindowAtlasDE", 1.0, expected_n=(vu, 0, vv), uv_rect=(0.05, 0.05, 0.45, 0.95))
    # White/timber mullions, sill & header surround
    for ym0, ym1 in ((y_sill - 0.09, y_sill), (y_head, y_head + 0.09)):
        add_oriented_box(scene, cx + v_f * vu, cz + v_f * vv, yaw_deg, wu0 - 0.10, wu1 + 0.10, ym0, ym1, -0.02, 0.07,
                         "WhiteFrameDE", uv_scale=1.5, skip_bottom=False)
    for su_ in (wu0 - 0.05, 0.5 * (wu0 + wu1), wu1 + 0.05):
        px, _, pz = P(su_, v_f + 0.025, 0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.05, 0.05, y_sill, y_head, -0.025, 0.05,
                         "WhiteFrameDE", uv_scale=1.5, skip_bottom=False)
    # Projecting timber service counter shelf below window
    add_oriented_box(scene, cx + (v_f + 0.28) * vu, cz + (v_f + 0.28) * vv, yaw_deg, wu0 - 0.12, wu1 + 0.12,
                     y_sill - 0.055, y_sill + 0.03, -0.28, 0.28, "StrandBarWoodDE", uv_scale=1.6, skip_bottom=False)
    # Personnel door on right (+u) side of front wall (u 0.88..1.68)
    du0, du1 = 0.86, 1.68
    y_door_top = y_wall0 + 1.98
    add_oriented_box(scene, cx + (v_f + 0.015) * vu, cz + (v_f + 0.015) * vv, yaw_deg,
                     du0, du1, y_wall0, y_door_top, -0.025, 0.025, "StrandBarTealDE", uv_scale=1.6, skip_bottom=False)
    # Door frame + small upper glazed panel + handle
    for su_ in (du0 - 0.04, du1 + 0.04):
        px, _, pz = P(su_, v_f + 0.045, 0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.04, 0.04, y_wall0, y_door_top + 0.08, -0.03, 0.045,
                         "WhiteFrameDE", uv_scale=1.5, skip_bottom=False)
    add_oriented_box(scene, cx + (v_f + 0.045) * vu, cz + (v_f + 0.045) * vv, yaw_deg,
                     du0 - 0.04, du1 + 0.04, y_door_top, y_door_top + 0.08, -0.03, 0.045,
                     "WhiteFrameDE", uv_scale=1.5, skip_bottom=False)
    add_oriented_box(scene, cx + (v_f + 0.048) * vu, cz + (v_f + 0.048) * vv, yaw_deg,
                     du0 + 0.22, du1 - 0.22, y_wall0 + 1.20, y_door_top - 0.14, 0.01, 0.03,
                     "SkylightGlassDE", uv_scale=1.4, skip_bottom=False)
    add_oriented_box(scene, cx + (v_f + 0.07) * vu, cz + (v_f + 0.07) * vv, yaw_deg,
                     du0 + 0.13, du0 + 0.19, y_wall0 + 0.92, y_wall0 + 1.06, -0.02, 0.02,
                     "GalvSteelDE", uv_scale=1.3)
    # 4) Mono-pitch metal roof with deep front eave overhang & timber soffit rafters
    y_ridge_b = y_eave_b + 0.12
    y_ridge_f = y_eave_f + 0.12
    # Roof slab as tilted thick quad? Use add_oriented_box rotated? Easier: quad top + soffit + fascia beams.
    p_bL = P(-2.28, -1.78, 0); p_bR = P(2.28, -1.78, 0)
    p_fL = P(-2.28, 2.62, 0); p_fR = P(2.28, 2.62, 0)
    n_roof = (-vu * 0.18, 1.0, -vv * 0.18)
    for lift, mat_r, exp in ((0.16, "PavilionRoofDE", n_roof), (0.0, "PavilionWoodDE", (-n_roof[0], -1.0, -n_roof[2]))):
        add_quad_world(scene, (p_bL[0], y_ridge_b + lift, p_bL[2]), (p_bR[0], y_ridge_b + lift, p_bR[2]),
                       (p_fR[0], y_ridge_f + lift, p_fR[2]), (p_fL[0], y_ridge_f + lift, p_fL[2]),
                       mat_r, 2.0, expected_n=exp)
    # Front fascia board + red/yellow DLRG trim along front eave
    add_beam_world(scene, (p_fL[0], p_fL[2]), (p_fR[0], p_fR[2]), y_ridge_f - 0.08, y_ridge_f + 0.20, 0.11, "PavilionRoofDE", 1.8)
    add_beam_world(scene, (p_bL[0], p_bL[2]), (p_fL[0], p_fL[2]), y_ridge_b - 0.02, y_ridge_f + 0.16, 0.09, "PavilionRoofDE", 1.6)
    # Front DLRG fascia sign board: mounted along front eave facing beach (+v)
    sy_c = y_ridge_f + 0.60
    sw = 3.25
    sh = 0.56
    sf_x, _, sf_z = P(0.0, 1.48, 0)
    add_oriented_box(scene, sf_x, sf_z, yaw_deg, -0.5 * sw - 0.07, 0.5 * sw + 0.07, sy_c - 0.5 * sh - 0.06, sy_c + 0.5 * sh + 0.06,
                     -0.065, 0.065, "PlaqueMetalDE", uv_scale=1.5)
    # Support brackets down to roof eave
    for su_ in (-1.25, 1.25):
        px, _, pz = P(su_, 1.48, 0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.035, 0.035, y_eave_f - 0.04, sy_c - 0.5 * sh + 0.04, -0.04, 0.04,
                         "GalvSteelDE", uv_scale=1.3)
    p0 = P(-0.5 * sw, 1.555, sy_c - 0.5 * sh + 0.02)
    p1 = P(0.5 * sw, 1.555, sy_c - 0.5 * sh + 0.02)
    p2 = P(0.5 * sw, 1.555, sy_c + 0.5 * sh - 0.02)
    p3 = P(-0.5 * sw, 1.555, sy_c + 0.5 * sh - 0.02)
    add_sign_quad(scene, p0, p1, p2, p3, "SignDlrgDE", expected_n=(vu, 0.0, vv))
    # 5) Front timber veranda deck + steps down to sand
    add_oriented_box(scene, cx + 1.88 * vu, cz + 1.88 * vv, yaw_deg, -1.88, 1.88, y_floor - 0.18, y_floor + 0.02,
                     -0.55, 0.55, "TimberDeckDE", uv_scale=1.7, skip_bottom=False)
    # Support skirt + posts down to terrain
    for su_ in (-1.72, 1.72):
        px, _, pz = P(su_, 2.32, 0)
        gl = scene.ground_y(px, pz)
        add_oriented_box(scene, px, pz, yaw_deg, -0.075, 0.075, gl - 0.55, y_floor + 0.02, -0.075, 0.075,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    add_oriented_box(scene, cx + 2.28 * vu, cz + 2.28 * vv, yaw_deg, -1.82, 1.82, gy_min - 0.30, y_floor - 0.06,
                     -0.08, 0.08, "TimberDarkDE", uv_scale=1.6, skip_bottom=False)
    # Two centered entry steps descending from front deck (+v) to beach sand
    for st_i, (dv0, dv1, dy_top) in enumerate(((0.55, 0.92, y_floor - 0.16), (0.92, 1.28, y_floor - 0.34))):
        scx, _, scz = P(0.0, 1.88 + 0.5 * (dv0 + dv1), 0)
        add_oriented_box(scene, scx, scz, yaw_deg, -0.92, 0.92, gy_min - 0.45, dy_top, -0.5 * (dv1 - dv0), 0.5 * (dv1 - dv0),
                         "TimberDeckDE", uv_scale=1.6, skip_bottom=False)
    # Side veranda rails
    for su_ in (-1.84, 1.84):
        p_r0 = P(su_, 1.42, 0); p_r1 = P(su_, 2.32, 0)
        add_beam_world(scene, (p_r0[0], p_r0[2]), (p_r1[0], p_r1[2]), y_floor + 0.84, y_floor + 0.92, 0.07, "TimberRailDE", 1.4)
    # 6) Roof-mounted DLRG patrol flagpole + small VHF whip
    fp_x, _, fp_z = P(-1.55, -0.55, 0)
    y_fp_top = y_ridge_b + 2.15
    add_cyl_world(scene, fp_x, fp_z, y_ridge_b - 0.05, y_fp_top, 0.032, "GalvSteelDE", segs=6, uv_scale=1.2)
    for k in range(3):
        ya = y_fp_top - 0.10 - k * 0.19
        yb = ya - 0.18
        off0 = 0.05
        c0 = (fp_x + off0 * cu, fp_z + off0 * su)
        c1 = (fp_x + (0.58 + off0) * cu, fp_z + (0.58 + off0) * su)
        add_quad_world(scene, (c0[0], yb, c0[1]), (c1[0], yb, c1[1]), (c1[0], ya, c1[1]), (c0[0], ya, c0[1]),
                       "DlrgRedDE", 1.2, expected_n=(0, 0.2, 1))
        add_quad_world(scene, (c1[0], yb, c1[1]), (c0[0], yb, c0[1]), (c0[0], ya, c0[1]), (c1[0], ya, c1[1]),
                       "DlrgRedDE", 1.2, expected_n=(0, 0.2, -1))
    # VHF radio antenna whip & roof vent box
    add_cyl_world(scene, cx + 0.35 * cu, cz + 0.35 * su, y_ridge_b, y_ridge_b + 2.35, 0.015, "GalvSteelDE", segs=5)
    add_oriented_box(scene, cx - 0.4 * cu, cz - 0.4 * su, yaw_deg, -0.32, 0.32, y_ridge_b, y_ridge_b + 0.28, -0.26, 0.26,
                     "HVACUnitDE", uv_scale=1.5, skip_bottom=False)
    # 7) Side wall Strandbad plaque facing arriving beachgoers (+u side) & wall lifebuoy
    vx_pl, _, vz_pl = P(1.99, 0.25, 0)
    add_oriented_box(scene, vx_pl, vz_pl, yaw_deg, -1.15, 1.15, y_wall0 + 1.32, y_wall0 + 1.98, -0.03, 0.03,
                     "PlaqueMetalDE", uv_scale=1.5)
    hp0 = P(1.995, -0.82, y_wall0 + 1.38); hp1 = P(1.995, 1.32, y_wall0 + 1.38)
    hp2 = P(1.995, 1.32, y_wall0 + 1.92); hp3 = P(1.995, -0.82, y_wall0 + 1.92)
    add_sign_quad(scene, hp0, hp1, hp2, hp3, "SignDlrgDE", expected_n=(cu, 0.0, su))


def add_strandbar_kiosk(scene, cx, cz, yaw_deg=66.0):
    """Cycle 5: Bugasee Strandbar / beach kiosk at SE Sandstrand.
    Warm horizontal timber cladding, teal trim & roof fascia, serving hatch with roller
    shutter, projecting bar counter & timber terrace deck, striped sun sails, warm
    festoon lanterns, 'STRANDBAR BUGASEE' roof sign and menu A-frames."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    gys = [scene.ground_y(*P(u, v)[0:3:2]) for u in (-2.55, 0.0, 2.55) for v in (-1.55, 3.45)]
    gy_min = min(gys)
    gy_max = max(gys)
    y_floor = gy_max + 0.20
    add_dep = y_floor - 0.02
    # 1) Buried stone plinth & timber floor under cabin
    add_oriented_box(scene, cx, cz, yaw_deg, -2.45, 2.45, gy_min - 0.95, y_floor - 0.10, -1.55, 1.55,
                     "PierConcreteDE", uv_scale=2.0, skip_bottom=False)
    add_oriented_box(scene, cx, cz, yaw_deg, -2.35, 2.35, y_floor - 0.12, y_floor, -1.45, 1.45,
                     "StrandBarWoodDE", uv_scale=1.8, skip_bottom=False)
    # 2) Cabin body (u +/-2.25, v -1.35..+1.35), height 2.42 m
    y_wall0 = y_floor + 0.06
    w_h = 2.38
    add_oriented_box(scene, cx, cz, yaw_deg, -2.25, 2.25, y_wall0, y_wall0 + w_h, -1.35, 1.35,
                     "StrandBarWoodDE", uv_scale=1.8, skip_bottom=False)
    # Horizontal dark joint bands on outer faces
    for yy in (y_wall0 + 0.62, y_wall0 + 1.24, y_wall0 + 1.86):
        add_oriented_box(scene, cx, cz, yaw_deg, -2.27, 2.27, yy - 0.028, yy + 0.028, -1.37, 1.37,
                         "PavilionWoodDE", uv_scale=1.7)
    # Teal corner pilasters + upper fascia band
    for su_ in (-2.27, 2.27):
        for sv_ in (-1.37, 1.37):
            px, _, pz = P(su_, sv_, 0)
            add_oriented_box(scene, px, pz, yaw_deg, -0.065, 0.065, y_wall0, y_wall0 + w_h + 0.06, -0.065, 0.065,
                             "StrandBarTealDE", uv_scale=1.5)
    # 3) Front serving hatch (+v face): dark interior recess + open roller shutter + timber bar counter
    v_f = 1.37
    hu0, hu1 = -1.78, 1.78
    y_ct = y_wall0 + 0.90
    y_ht = y_wall0 + 2.04
    # Dark interior panel set slightly recessed
    add_oriented_box(scene, cx + (v_f - 0.18) * vu, cz + (v_f - 0.18) * vv, yaw_deg, hu0 + 0.05, hu1 - 0.05,
                     y_ct, y_ht - 0.28, -0.04, 0.04, "DockDoorDE", uv_scale=1.8, skip_bottom=False)
    # Half-rolled shutter box above opening
    add_oriented_box(scene, cx + (v_f + 0.04) * vu, cz + (v_f + 0.04) * vv, yaw_deg, hu0 - 0.08, hu1 + 0.08,
                     y_ht - 0.30, y_ht + 0.04, -0.03, 0.07, "DockDoorDE", uv_scale=1.7, skip_bottom=False)
    # Sneeze-guard glass pane & teal frame posts
    add_oriented_box(scene, cx + (v_f + 0.035) * vu, cz + (v_f + 0.035) * vv, yaw_deg, hu0, hu1,
                     y_ht - 0.24, y_ht - 0.17, -0.03, 0.03, "StrandBarTealDE", uv_scale=1.5, skip_bottom=False)
    for su_ in (hu0 - 0.06, 0.0, hu1 + 0.06):
        px, _, pz = P(su_, v_f + 0.04, 0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.055, 0.055, y_ct, y_ht + 0.03, -0.04, 0.07,
                         "StrandBarTealDE", uv_scale=1.5, skip_bottom=False)
    # Projecting timber serving bar counter (out over deck)
    add_oriented_box(scene, cx + (v_f + 0.26) * vu, cz + (v_f + 0.26) * vv, yaw_deg, hu0 - 0.16, hu1 + 0.16,
                     y_ct - 0.07, y_ct + 0.025, -0.30, 0.30, "TimberRailDE", uv_scale=1.6, skip_bottom=False)
    # 3 counter brackets
    for su_ in (-1.5, 0.0, 1.5):
        px, _, pz = P(su_, v_f + 0.30, 0)
        add_sloped_beam(scene, (px, pz), y_ct - 0.06, (px + 0.45 * vu, pz + 0.45 * vv), y_ct - 0.42, 0.055, 0.065,
                        "TimberDarkDE", 1.4)
    # 4) Shallow gable/mono-pitch roof with overhanging eaves & teal fascia
    y_rf_f = y_wall0 + w_h + 0.36
    y_rf_b = y_wall0 + w_h + 0.12
    r_L0 = P(-2.62, -1.85, 0); r_R0 = P(2.62, -1.85, 0)
    r_L1 = P(-2.62, 2.35, 0); r_R1 = P(2.62, 2.35, 0)
    n_rf = (vu * 0.22, 1.0, vv * 0.22)
    for lift, mat_r, exp in ((0.14, "PavilionRoofDE", n_rf), (0.0, "TimberDarkDE", (-n_rf[0], -1.0, -n_rf[2]))):
        add_quad_world(scene, (r_L0[0], y_rf_b + lift, r_L0[2]), (r_R0[0], y_rf_b + lift, r_R0[2]),
                       (r_R1[0], y_rf_f + lift, r_R1[2]), (r_L1[0], y_rf_f + lift, r_L1[2]),
                       mat_r, 2.0, expected_n=exp)
    # Roof front fascia beam & sign board "STRANDBAR BUGASEE" facing beach (+v)
    add_beam_world(scene, (r_L1[0], r_L1[2]), (r_R1[0], r_R1[2]), y_rf_f - 0.04, y_rf_f + 0.26, 0.14, "StrandBarTealDE", 1.8)
    add_beam_world(scene, (r_L0[0], r_L0[2]), (r_L1[0], r_L1[2]), y_rf_b - 0.04, y_rf_f + 0.22, 0.11, "StrandBarTealDE", 1.6)
    add_beam_world(scene, (r_R0[0], r_R0[2]), (r_R1[0], r_R1[2]), y_rf_b - 0.04, y_rf_f + 0.22, 0.11, "StrandBarTealDE", 1.6)
    # Sign board mounted proud on roof front fascia (Cycle 7: widened 5.2 m x 0.82 m high-contrast double-sided sign)
    sy_c = y_rf_f + 0.62
    sw, sh = 5.2, 0.82
    sbx, _, sbz = P(0.0, 2.30, 0)
    add_oriented_box(scene, sbx, sbz, yaw_deg, -0.5 * sw - 0.07, 0.5 * sw + 0.07, sy_c - 0.5 * sh - 0.06, sy_c + 0.5 * sh + 0.06,
                     -0.065, 0.065, "PlaqueMetalDE", uv_scale=1.5)
    for su_ in (-2.35, 2.35):
        px, _, pz = P(su_, 2.30, 0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.03, 0.03, y_rf_f + 0.16, sy_c - 0.5 * sh + 0.04, -0.04, 0.04,
                         "GalvSteelDE", uv_scale=1.3)
    p0 = P(-0.5 * sw, 2.38, sy_c - 0.5 * sh + 0.02); p1 = P(0.5 * sw, 2.38, sy_c - 0.5 * sh + 0.02)
    p2 = P(0.5 * sw, 2.38, sy_c + 0.5 * sh - 0.02); p3 = P(-0.5 * sw, 2.38, sy_c + 0.5 * sh - 0.02)
    add_sign_quad(scene, p0, p1, p2, p3, "SignStrandbarDE", expected_n=(vu, 0.0, vv))
    # Double-sided rear face (readable from lake / pergola side looking back toward beach)
    q0 = P(0.5 * sw, 2.22, sy_c - 0.5 * sh + 0.02); q1 = P(-0.5 * sw, 2.22, sy_c - 0.5 * sh + 0.02)
    q2 = P(-0.5 * sw, 2.22, sy_c + 0.5 * sh - 0.02); q3 = P(0.5 * sw, 2.22, sy_c + 0.5 * sh - 0.02)
    add_sign_quad(scene, q0, q1, q2, q3, "SignStrandbarDE", expected_n=(-vu, 0.0, -vv))
    # Three compact warm sign gooseneck lamps on top edge of sign board
    for su_ in (-1.75, 0.0, 1.75):
        px, _, pz = P(su_, 2.30, 0)
        add_cyl_world(scene, px, pz, sy_c + 0.5 * sh + 0.05, sy_c + 0.5 * sh + 0.20, 0.026, "GalvSteelDE", segs=5)
        ax, _, az = P(su_, 2.56, 0)
        add_cyl_world(scene, ax, az, sy_c + 0.5 * sh + 0.15, sy_c + 0.5 * sh + 0.21, 0.055, "WarmLampGlowDE", segs=6, cap_top=True)
    # Cycle 7: Side fascia sign facing the approach path (-u side, teal board mounted on end wall + poster)
    ss_hw, ss_hh = 1.22, 0.40
    ss_yc = y_wall0 + 1.97
    ss_u = -2.36
    bsx, _, bsz = P(ss_u, 0.0, 0)
    add_oriented_box(scene, bsx, bsz, yaw_deg, -0.035, 0.035, ss_yc - ss_hh - 0.06, ss_yc + ss_hh + 0.06, -ss_hw - 0.06, ss_hw + 0.06,
                     "StrandBarTealDE", uv_scale=1.5)
    # Cycle 8: twin galvanized mounting rails + 4 standoff brackets fixing the side fascia board to the end wall
    for sv_b in (-ss_hw - 0.02, ss_hw + 0.02):
        pxb, _, pzb = P(ss_u, sv_b, 0)
        add_oriented_box(scene, pxb, pzb, yaw_deg, -0.075, 0.050, ss_yc - 0.055, ss_yc + 0.055, -0.035, 0.035,
                         "GalvSteelDE", uv_scale=1.3)
    for sv_b in (-ss_hw * 0.62, ss_hw * 0.62):
        for dy_b in (-ss_hh + 0.06, ss_hh - 0.06):
            pxb, _, pzb = P(ss_u + 0.03, sv_b, 0)
            add_oriented_box(scene, pxb, pzb, yaw_deg, -0.07, 0.06, ss_yc + dy_b - 0.028, ss_yc + dy_b + 0.028, -0.05, 0.05,
                             "GalvSteelDE", uv_scale=1.2)
    # small warm gooseneck wash lamp above the side sign
    lpx, _, lpz = P(ss_u - 0.02, 0.0, 0)
    add_cyl_world(scene, lpx, lpz, ss_yc + ss_hh + 0.14, ss_yc + ss_hh + 0.19, 0.05, "WarmLampGlowDE", segs=6, cap_top=True)
    add_cyl_world(scene, lpx, lpz, ss_yc + ss_hh + 0.19, ss_yc + ss_hh + 0.36, 0.022, "GalvSteelDE", segs=5)
    q0 = P(ss_u - 0.045, -ss_hw, ss_yc - ss_hh); q1 = P(ss_u - 0.045, ss_hw, ss_yc - ss_hh)
    q2 = P(ss_u - 0.045, ss_hw, ss_yc + ss_hh); q3 = P(ss_u - 0.045, -ss_hw, ss_yc + ss_hh)
    add_sign_quad(scene, q0, q1, q2, q3, "SignStrandbarSideDE", expected_n=(-cu, 0.0, -su))
    # 5) Projecting timber terrace deck in front (v 1.45..3.35, u +/-2.32) on buried footings
    add_oriented_box(scene, cx + 2.40 * vu, cz + 2.40 * vv, yaw_deg, -2.32, 2.32, add_dep - 0.14, add_dep,
                     -0.95, 0.95, "TimberDeckDE", uv_scale=1.7, skip_bottom=False)
    # Perimeter beam skirt down into slope
    add_oriented_box(scene, cx + 3.22 * vu, cz + 3.22 * vv, yaw_deg, -2.32, 2.32, gy_min - 0.35, add_dep - 0.08,
                     -0.08, 0.08, "TimberDarkDE", uv_scale=1.6, skip_bottom=False)
    for su_ in (-2.24, 2.24):
        px, _, pz = P(su_, 3.24, 0)
        gl = scene.ground_y(px, pz)
        add_oriented_box(scene, px, pz, yaw_deg, -0.075, 0.075, gl - 0.55, add_dep + 0.01, -0.075, 0.075,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # 3 timber bar stools on deck in front of counter (v ~1.95)
    for su_ in (-1.05, 0.0, 1.05):
        sx, _, sz = P(su_, 1.96, 0)
        add_cyl_world(scene, sx, sz, add_dep, add_dep + 0.66, 0.17, "StrandBarWoodDE", segs=8, uv_scale=1.4, cap_top=True)
        add_cyl_world(scene, sx, sz, add_dep, add_dep + 0.63, 0.035, "PlaqueMetalDE", segs=5, uv_scale=1.2)
        add_cyl_world(scene, sx, sz, add_dep, add_dep + 0.025, 0.19, "PlaqueMetalDE", segs=6, uv_scale=1.3)
    # 6) Sunshade posts & striped canvas sun sails over the deck
    for su_ in (-2.15, 2.15):
        px, _, pz = P(su_, 3.18, 0)
        add_oriented_box(scene, px, pz, yaw_deg, -0.065, 0.065, add_dep, y_rf_f + 0.45, -0.065, 0.065,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # Crossbeam at front of deck shade + two sloped sun sails (cream / teal)
    cL = P(-2.20, 3.18, 0); cR = P(2.20, 3.18, 0)
    add_beam_world(scene, (cL[0], cL[2]), (cR[0], cR[2]), y_rf_f + 0.40, y_rf_f + 0.50, 0.10, "PavilionWoodDE", 1.5)
    # Two angled canvas sails from cabin front roof to deck crossbeam
    for su0, su1, mat_s in ((-1.95, -0.12, "ParasolCreamDE"), (0.12, 1.95, "StrandBarTealDE")):
        a0 = P(su0, 1.42, 0); a1 = P(su1, 1.42, 0)
        b0 = P(su0 * 1.06, 3.14, 0); b1 = P(su1 * 1.06, 3.14, 0)
        ya, yb = y_rf_f + 0.02, y_rf_f + 0.52
        add_quad_world(scene, (a0[0], ya, a0[2]), (a1[0], ya, a1[2]), (b1[0], yb - 0.06, b1[2]), (b0[0], yb - 0.06, b0[2]),
                       mat_s, 1.8, expected_n=(-cu * 0.2, 0.95, -su * 0.2))
        add_quad_world(scene, (a1[0], ya - 0.025, a1[2]), (a0[0], ya - 0.025, a0[2]),
                       (b0[0], yb - 0.085, b0[2]), (b1[0], yb - 0.085, b1[2]),
                       mat_s, 1.8, expected_n=(cu * 0.2, -0.95, su * 0.2))
    # Warm festoon & pendant globes under the deck crossbeam
    for su_ in (-1.6, -0.8, 0.0, 0.8, 1.6):
        px, _, pz = P(su_, 3.05, 0)
        y_hang = y_rf_f + 0.34 - abs(su_) * 0.055
        add_cyl_world(scene, px, pz, y_hang, y_rf_f + 0.41, 0.012, "PlaqueMetalDE", segs=4, uv_scale=1.1)
        add_cyl_world(scene, px, pz, y_hang - 0.17, y_hang, 0.072, "WarmLampGlowDE", segs=6, uv_scale=1.3, cap_top=True)
    # 7) Cycle 6: Terrain-draped warm gravel terrace pad beneath picnic tables, parasols & pergola
    nu_p, nv_p = 8, 8
    pu0, pu1, pv0, pv1 = -10.6, 10.6, -10.0, 10.0
    grid_pad = []
    for iv in range(nv_p + 1):
        tv = iv / float(nv_p)
        v = pv0 + (pv1 - pv0) * tv
        row_pad = []
        for iu in range(nu_p + 1):
            tu = iu / float(nu_p)
            u = pu0 + (pu1 - pu0) * tu
            # Organic softly-scalloped outer boundary (no hard rectangle look)
            if iu == 0 or iu == nu_p:
                v += 0.22 * math.sin(u * 0.72 + 0.4) + 0.10 * math.sin(u * 1.51 + 1.3)
            if iv == 0 or iv == nv_p:
                u += 0.26 * math.sin(v * 0.61 + 1.1) + 0.11 * math.sin(v * 1.37 + 0.2)
            wx_p, _, wz_p = P(u, v, 0)
            gy_p = scene.ground_y(wx_p, wz_p)
            row_pad.append((wx_p, gy_p + 0.028, wz_p))
        grid_pad.append(row_pad)
    for iv in range(nv_p):
        for iu in range(nu_p):
            q00 = grid_pad[iv][iu]; q10 = grid_pad[iv][iu + 1]
            q01 = grid_pad[iv + 1][iu]; q11 = grid_pad[iv + 1][iu + 1]
            add_quad_world(scene, q00, q10, q11, q01, "TerraceGravelTexDE", 3.0, smooth=True, expected_n=(0.0, 1.0, 0.0))

    # 8) Cycle 6: 6 weathered timber pergola posts, perimeter beams & warm festoon string lights
    post_uv = [(-9.6, 8.2), (-3.4, 9.2), (9.6, 9.2), (-9.6, -9.2), (-3.8, -9.2), (9.6, -9.2)]
    tops = {}
    for (up_, vp_) in post_uv:
        px, _, pz = P(up_, vp_, 0)
        gl = scene.ground_y(px, pz)
        y_tp = gl + 2.72
        # concrete footing collar + buried timber post
        add_oriented_box(scene, px, pz, yaw_deg, -0.15, 0.15, gl - 0.30, gl + 0.10, -0.15, 0.15,
                         "PierConcreteDE", uv_scale=1.5, skip_bottom=False)
        add_oriented_box(scene, px, pz, yaw_deg, -0.085, 0.085, gl - 0.85, y_tp + 0.12, -0.085, 0.085,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
        # small warm cap lantern atop each corner post
        add_cyl_world(scene, px, pz, y_tp + 0.12, y_tp + 0.15, 0.095, "PavilionRoofDE", segs=6, uv_scale=1.4)
        add_cyl_world(scene, px, pz, y_tp + 0.15, y_tp + 0.30, 0.075, "WarmLampGlowDE", segs=6, uv_scale=1.4, cap_top=True)
        add_cyl_world(scene, px, pz, y_tp + 0.29, y_tp + 0.37, 0.105, "PavilionRoofDE", segs=6, uv_scale=1.4, r_top=0.025, cap_top=True)
        tops[(up_, vp_)] = (px, y_tp, pz)
    # perimeter beams joining post heads (sloped to follow terrain)
    fence_links = [((-9.6, 8.2), (-3.4, 9.2)), ((-3.4, 9.2), (9.6, 9.2)), ((9.6, 9.2), (9.6, -9.2)),
                   ((9.6, -9.2), (-3.8, -9.2)), ((-3.8, -9.2), (-9.6, -9.2)), ((-9.6, -9.2), (-9.6, 8.2))]
    for pa_, pb_ in fence_links:
        ax, ay, az = tops[pa_]
        bx, by, bz = tops[pb_]
        add_sloped_beam(scene, (ax, az), ay + 0.05, (bx, bz), by + 0.05, 0.085, 0.115, "TimberRailDE", 1.5)

    def _festoon(pA, yA, pB, yB, n_bulbs, sag):
        n_seg = 6
        for si in range(n_seg):
            t0 = si / float(n_seg)
            t1 = (si + 1) / float(n_seg)
            q0x = pA[0] + (pB[0] - pA[0]) * t0
            q0z = pA[1] + (pB[1] - pA[1]) * t0
            q1x = pA[0] + (pB[0] - pA[0]) * t1
            q1z = pA[1] + (pB[1] - pA[1]) * t1
            y0 = yA + (yB - yA) * t0 - sag * 4.0 * t0 * (1.0 - t0)
            y1 = yA + (yB - yA) * t1 - sag * 4.0 * t1 * (1.0 - t1)
            add_sloped_beam(scene, (q0x, q0z), y0, (q1x, q1z), y1, 0.020, 0.020, "DockDoorDE", 1.2)
        for bi in range(n_bulbs):
            tb = (bi + 0.5) / float(n_bulbs)
            bx_ = pA[0] + (pB[0] - pA[0]) * tb
            bz_ = pA[1] + (pB[1] - pA[1]) * tb
            yb_ = yA + (yB - yA) * tb - sag * 4.0 * tb * (1.0 - tb) - 0.13
            add_cyl_world(scene, bx_, bz_, yb_, yb_ + 0.13, 0.014, "PlaqueMetalDE", segs=4, uv_scale=1.1, cap_top=False)
            add_cyl_world(scene, bx_, bz_, yb_ - 0.13, yb_, 0.062, "WarmLampGlowDE", segs=6, uv_scale=1.3, cap_top=True)

    # sagging festoon string-light swags between post heads & kiosk roof eave
    f1 = tops[(-9.6, 8.2)]; f2 = tops[(-3.4, 9.2)]; f3 = tops[(9.6, 9.2)]
    b1 = tops[(-9.6, -9.2)]; b2 = tops[(-3.8, -9.2)]; b3 = tops[(9.6, -9.2)]
    _festoon((f1[0], f1[2]), f1[1] - 0.04, (f2[0], f2[2]), f2[1] - 0.04, 3, 0.14)
    _festoon((f2[0], f2[2]), f2[1] - 0.04, (f3[0], f3[2]), f3[1] - 0.04, 5, 0.30)
    _festoon((f1[0], f1[2]), f1[1] - 0.04, (b1[0], b1[2]), b1[1] - 0.04, 5, 0.42)
    _festoon((b1[0], b1[2]), b1[1] - 0.04, (b2[0], b2[2]), b2[1] - 0.04, 4, 0.32)
    _festoon((b2[0], b2[2]), b2[1] - 0.04, (b3[0], b3[2]), b3[1] - 0.04, 5, 0.36)
    # diagonal swag from front-left post to kiosk front roof corner
    rk = P(-2.45, 1.65, y_rf_f + 0.06)
    _festoon((f2[0], f2[2]), f2[1] - 0.04, (rk[0], rk[2]), rk[1], 3, 0.18)
    # Cycle 8: 3 roof-eave-to-pergola-beam festoon string spans connecting the kiosk roof eave
    #          over the terrace deck to the front pergola beam (f2-f3), with sagging warm bulbs
    for su_f in (-2.1, 0.0, 2.1):
        rx_, _, rz_ = P(su_f, 2.35, 0)
        ry_ = y_rf_f + 0.05
        tb = (su_f + 3.4) / 13.0
        bx_ = f2[0] + (f3[0] - f2[0]) * tb
        bz_ = f2[2] + (f3[2] - f2[2]) * tb
        by_ = (f2[1] + (f3[1] - f2[1]) * tb) - 0.06
        _festoon((rx_, rz_), ry_, (bx_, bz_), by_, 4, 0.50)
        # small galvanized eye-bolt bracket where the span hooks onto the roof eave
        add_cyl_world(scene, rx_, rz_, ry_ - 0.05, ry_ + 0.10, 0.022, "GalvSteelDE", segs=5)


def add_beach_picnic_table(scene, cx, cz, yaw_deg, parasol_mat=None):
    """Cycle 5: German beer-garden timber picnic table with two benches & grounded footings."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    gys = [scene.ground_y(P(u, v)[0], P(u, v)[2]) for u in (-0.85, 0.85) for v in (-0.68, 0.68)]
    gy = max(gys)
    # Two A-frame trestle legs
    for su_ in (-0.72, 0.72):
        px, _, pz = P(su_, 0.0)
        for sv_ in (-0.62, 0.62):
            lx, _, lz = P(su_, sv_)
            add_oriented_box(scene, lx, lz, yaw_deg, -0.055, 0.055, gy - 0.45, gy + 0.44, -0.055, 0.055,
                             "TimberDarkDE", uv_scale=1.4, skip_bottom=False)
        add_oriented_box(scene, px, pz, math.degrees(math.atan2(vv, vu)), -0.74, 0.74, gy + 0.62, gy + 0.72, -0.055, 0.055,
                         "PavilionWoodDE", uv_scale=1.5)
    # Tabletop planks (length 1.90 m along u, width 0.76 m along v)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.96, 0.96, gy + 0.71, gy + 0.79, -0.38, 0.38,
                     "StrandBarWoodDE", uv_scale=1.6, skip_bottom=False)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.96, 0.96, gy + 0.66, gy + 0.71, -0.05, 0.05,
                     "TimberDarkDE", uv_scale=1.5)
    # Two bench planks at v = +/-0.68
    for sgn_v in (-1.0, 1.0):
        add_oriented_box(scene, cx + sgn_v * 0.68 * vu, cz + sgn_v * 0.68 * vv, yaw_deg,
                         -0.96, 0.96, gy + 0.42, gy + 0.49, -0.17, 0.17, "StrandBarWoodDE", uv_scale=1.6, skip_bottom=False)
        for su_ in (-0.72, 0.72):
            px, _, pz = P(su_, sgn_v * 0.62)
            add_oriented_box(scene, px, pz, yaw_deg, -0.055, 0.055, gy - 0.25, gy + 0.43, -0.05, 0.05,
                             "TimberDarkDE", uv_scale=1.4, skip_bottom=False)
    if parasol_mat:
        add_parasol(scene, cx, cz, gy + 0.04, pole_h=2.38, radius=1.35, mat=parasol_mat)


def add_freestanding_screen(scene, cx, cz, yaw_deg, length=3.4, height=1.92):
    """Cycle 5: Timber slatted beach windbreak / changing screen with buried posts & side wings."""
    gy = beach_surf_y(scene, cx, cz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    n_bays = 3
    post_us = [-0.5 * length + length * k / n_bays for k in range(n_bays + 1)]
    for pu in post_us:
        px, _, pz = P(pu, 0.0)
        gl = beach_surf_y(scene, px, pz)
        add_oriented_box(scene, px, pz, yaw_deg, -0.07, 0.07, gl - 0.60, gy + height + 0.08, -0.07, 0.07,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # Horizontal timber slats across 3 bays
    n_slats = 7
    for si in range(n_slats):
        yy = gy + 0.28 + si * ((height - 0.36) / (n_slats - 1))
        for bi in range(n_bays):
            u0, u1 = post_us[bi] + 0.075, post_us[bi + 1] - 0.075
            x0, _, z0 = P(u0, 0.0); x1, _, z1 = P(u1, 0.0)
            add_beam_world(scene, (x0, z0), (x1, z1), yy, yy + 0.155, 0.05, "TimberRailDE", 1.5)
    # Side return wings at both ends
    for sgn_u, v_dir in ((-1.0, 1.0), (1.0, -1.0)):
        px, _, pz = P(sgn_u * 0.5 * length, 0.0)
        wx, _, wz = P(sgn_u * 0.5 * length, v_dir * 0.78)
        add_beam_world(scene, (px, pz), (wx, wz), gy + height - 0.10, gy + height + 0.02, 0.09, "PavilionWoodDE", 1.5)
        # Wing posts + 3 slats
        gl = beach_surf_y(scene, wx, wz)
        add_oriented_box(scene, wx, wz, yaw_deg + 90.0, -0.06, 0.06, gl - 0.55, gy + height, -0.06, 0.06,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
        for wy in (0.42, 0.94, 1.46):
            add_beam_world(scene, (px, pz), (wx, wz), gy + wy, gy + wy + 0.15, 0.05, "TimberRailDE", 1.5)


def add_changing_cabin(scene, cx, cz, yaw_deg, w=1.28, d=1.28, h=2.12):
    """Cycle 5: Timber beach changing stall (Umkleidekabine) with slatted walls, open door,
    sloped roof and interior bench, grounded on buried stone plinth."""
    gy = beach_surf_y(scene, cx, cz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    y_fl = gy + 0.12
    y_ev = y_fl + h
    y_rf_f, y_rf_b = y_ev + 0.28, y_ev + 0.08
    # Plinth
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * w - 0.10, 0.5 * w + 0.10, gy - 0.55, y_fl - 0.06, -0.5 * d - 0.10, 0.5 * d + 0.10,
                     "PierConcreteDE", uv_scale=1.6, skip_bottom=False)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.5 * w, 0.5 * w, y_fl - 0.08, y_fl, -0.5 * d, 0.5 * d,
                     "TimberDeckDE", uv_scale=1.5, skip_bottom=False)
    # 4 corner posts
    for su_ in (-0.5 * w + 0.05, 0.5 * w - 0.05):
        for sv_ in (-0.5 * d + 0.05, 0.5 * d - 0.05):
            px, _, pz = P(su_, sv_, 0)
            add_oriented_box(scene, px, pz, yaw_deg, -0.055, 0.055, y_fl - 0.05, y_ev, -0.055, 0.055,
                             "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # Horizontal slatted walls: back (-v), left (-u), right (+u), and partial front slats beside door
    n_slats = 7
    for si in range(n_slats):
        yy = y_fl + 0.16 + si * ((h - 0.26) / (n_slats - 1))
        # Back wall full width
        b0, b1 = P(-0.5 * w, -0.5 * d, 0), P(0.5 * w, -0.5 * d, 0)
        add_beam_world(scene, (b0[0], b0[2]), (b1[0], b1[2]), yy, yy + 0.155, 0.055, "TimberDarkDE", 1.5)
        # Side walls full depth
        for su_ in (-0.5 * w, 0.5 * w):
            s0, s1 = P(su_, -0.5 * d, 0), P(su_, 0.5 * d, 0)
            add_beam_world(scene, (s0[0], s0[2]), (s1[0], s1[2]), yy, yy + 0.155, 0.055, "PavilionWoodDE", 1.5)
        # Front wall short return panels on left/right (door centred on +v)
        for f0u, f1u in ((-0.5 * w, -0.30 * w), (0.30 * w, 0.5 * w)):
            f0, f1 = P(f0u, 0.5 * d, 0), P(f1u, 0.5 * d, 0)
            add_beam_world(scene, (f0[0], f0[2]), (f1[0], f1[2]), yy, yy + 0.155, 0.055, "TimberRailDE", 1.5)
    # Front top lintel
    l0, l1 = P(-0.5 * w - 0.06, 0.5 * d + 0.04, 0), P(0.5 * w + 0.06, 0.5 * d + 0.04, 0)
    add_beam_world(scene, (l0[0], l0[2]), (l1[0], l1[2]), y_ev - 0.06, y_ev + 0.10, 0.09, "PavilionWoodDE", 1.5)
    # Sloped mono-pitch roof with overhang
    r0 = P(-0.5 * w - 0.24, -0.5 * d - 0.20, 0); r1 = P(0.5 * w + 0.24, -0.5 * d - 0.20, 0)
    r2 = P(0.5 * w + 0.24, 0.5 * d + 0.24, 0); r3 = P(-0.5 * w - 0.24, 0.5 * d + 0.24, 0)
    add_quad_world(scene, (r0[0], y_rf_b + 0.10, r0[2]), (r1[0], y_rf_b + 0.10, r1[2]),
                   (r2[0], y_rf_f + 0.10, r2[2]), (r3[0], y_rf_f + 0.10, r3[2]),
                   "PavilionRoofDE", 1.7, expected_n=(-vu * 0.15, 1.0, -vv * 0.15))
    add_quad_world(scene, (r0[0], y_rf_b, r0[2]), (r3[0], y_rf_f, r3[2]),
                   (r2[0], y_rf_f, r2[2]), (r1[0], y_rf_b, r1[2]),
                   "PavilionWoodDE", 1.5, expected_n=(vu * 0.15, -1.0, vv * 0.15))
    # Interior timber bench
    add_oriented_box(scene, cx - 0.2 * vu, cz - 0.2 * vv, yaw_deg, -0.42, 0.42, y_fl + 0.42, y_fl + 0.48, -0.5, -0.1,
                     "TimberRailDE", uv_scale=1.4)


def add_beach_volleyball_court(scene, cx, cz, yaw_deg=90.0, length=8.2, width=4.2):
    """Cycle 5: Regulation beach volleyball court with tamped sand pad, painted white
    boundary lines, galvanized net posts, corded dark net, white top tape, red/white
    antennas, guy anchor stakes & spare match balls."""
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    n_g = 6
    gys = [beach_surf_y(scene, *P(u, v)[0:3:2]) for u in (-0.5 * length, 0, 0.5 * length) for v in (-0.5 * width, 0, 0.5 * width)]
    gy_mid = 0.5 * (min(gys) + max(gys))
    # Draped court sand pad (2.6 cm above terrain)
    for i in range(8):
        u0 = -0.5 * length + length * i / 8.0
        u1 = -0.5 * length + length * (i + 1) / 8.0
        for j in range(4):
            v0 = -0.5 * width + width * j / 4.0
            v1 = -0.5 * width + width * (j + 1) / 4.0
            q00 = P(u0, v0, 0); q10 = P(u1, v0, 0); q11 = P(u1, v1, 0); q01 = P(u0, v1, 0)
            add_quad_world(scene,
                           (q00[0], beach_surf_y(scene, q00[0], q00[2]) + 0.010, q00[2]),
                           (q10[0], beach_surf_y(scene, q10[0], q10[2]) + 0.010, q10[2]),
                           (q11[0], beach_surf_y(scene, q11[0], q11[2]) + 0.010, q11[2]),
                           (q01[0], beach_surf_y(scene, q01[0], q01[2]) + 0.010, q01[2]),
                           "BeachSandWarmDE", 1.8, smooth=True, expected_n=(0, 1, 0))
    # Painted white boundary lines (0.085 m wide, +0.040 m above terrain, traced along 4 edges)
    def paint_line(a_xz, b_xz, width_=0.085, lift=0.024, segs=6):
        ax, az = a_xz; bx, bz = b_xz
        dx, dz = bx - ax, bz - az
        L = math.hypot(dx, dz)
        px, pz = -dz / L * 0.5 * width_, dx / L * 0.5 * width_
        for k in range(segs):
            t0, t1 = k / segs, (k + 1) / segs
            x0, z0 = ax + dx * t0, az + dz * t0
            x1, z1 = ax + dx * t1, az + dz * t1
            p00 = (x0 - px, beach_surf_y(scene, x0 - px, z0 - pz) + lift, z0 - pz)
            p10 = (x1 - px, beach_surf_y(scene, x1 - px, z1 - pz) + lift, z1 - pz)
            p11 = (x1 + px, beach_surf_y(scene, x1 + px, z1 + pz) + lift, z1 + pz)
            p01 = (x0 + px, beach_surf_y(scene, x0 + px, z0 + pz) + lift, z0 + pz)
            add_quad_world(scene, p00, p10, p11, p01, "PaintLineWhiteDE", 1.6, expected_n=(0, 1, 0))
    hl, hw = 0.5 * length, 0.5 * width
    c00 = P(-hl, -hw, 0)[0:3:2]; c10 = P(hl, -hw, 0)[0:3:2]; c11 = P(hl, hw, 0)[0:3:2]; c01 = P(-hl, hw, 0)[0:3:2]
    paint_line(c00, c10); paint_line(c10, c11); paint_line(c11, c01); paint_line(c01, c00)
    # Net posts at u = +/- (hl + 0.55)
    post_u = hl + 0.55
    y_net_top = gy_mid + 2.44
    y_net_bot = gy_mid + 1.54
    for sgn in (-1.0, 1.0):
        px, _, pz = P(sgn * post_u, 0.0, 0)
        gl = beach_surf_y(scene, px, pz)
        add_cyl_world(scene, px, pz, gl - 0.85, y_net_top + 0.20, 0.068, "GalvSteelDE", segs=8, uv_scale=1.4, cap_top=True)
        add_cyl_world(scene, px, pz, y_net_top + 0.20, y_net_top + 0.27, 0.082, "PavilionRoofDE", segs=8, uv_scale=1.4, cap_top=True)
        # Red/white net antenna rod clipped to post
        ax, _, az = P(sgn * (post_u - 0.09), 0.0, 0)
        add_cyl_world(scene, ax, az, y_net_top - 0.04, y_net_top + 1.12, 0.014, "SailingHullWhiteDE", segs=5)
        add_cyl_world(scene, ax, az, y_net_top + 0.32, y_net_top + 0.56, 0.018, "DlrgRedDE", segs=5)
        add_cyl_world(scene, ax, az, y_net_top + 0.80, y_net_top + 1.04, 0.018, "DlrgRedDE", segs=5)
        # Cable anchor stake outside post
        sx, _, sz = P(sgn * (post_u + 1.15), 0.0, 0)
        sl_g = beach_surf_y(scene, sx, sz)
        add_oriented_box(scene, sx, sz, yaw_deg, -0.055, 0.055, sl_g - 0.35, sl_g + 0.18, -0.055, 0.055,
                         "TimberDarkDE", uv_scale=1.3, skip_bottom=False)
        add_sloped_beam(scene, (px, pz), y_net_top - 0.02, (sx, sz), sl_g + 0.14, 0.022, 0.022, "DockDoorDE", 1.2)
    # Net structure from u -post_u..+post_u at v=0 built as ONE connected welded chain of
    # thin vertical mesh strips (guaranteed supported by both grounded posts -> 0 levitation).
    n_a_x, _, n_a_z = P(-(post_u - 0.08), 0.0, 0)
    n_b_x, _, n_b_z = P(post_u - 0.08, 0.0, 0)
    # White top tape 8cm tall & dark bottom tape (attached to net strip ends)
    add_beam_world(scene, (n_a_x, n_a_z), (n_b_x, n_b_z), y_net_top - 0.085, y_net_top, 0.042, "SailingHullWhiteDE", 1.4)
    add_beam_world(scene, (n_a_x, n_a_z), (n_b_x, n_b_z), y_net_bot, y_net_bot + 0.045, 0.036, "PavilionRoofDE", 1.4)
    n_str = 18
    y_lo, y_hi = y_net_bot + 0.045, y_net_top - 0.085
    for k in range(n_str):
        t0, t1 = k / float(n_str - 1), (k + 1) / float(n_str - 1)
        x0 = n_a_x + (n_b_x - n_a_x) * t0; z0 = n_a_z + (n_b_z - n_a_z) * t0
        x1 = n_a_x + (n_b_x - n_a_x) * t1; z1 = n_a_z + (n_b_z - n_a_z) * t1
        # Vertical cord strips (welded at shared knot coordinates along top/bottom)
        add_quad_world(scene, (x0, y_lo, z0), (x0 + 0.016, y_lo, z0 + 0.016),
                       (x0 + 0.016, y_hi, z0 + 0.016), (x0, y_hi, z0), "PavilionRoofDE", 1.2,
                       expected_n=(1, 0, 0.3))
        # Horizontal net ribbon connecting knot k to knot k+1 (spans 2 horizontal bands)
        for yy in (y_lo + (y_hi - y_lo) * 0.33, y_lo + (y_hi - y_lo) * 0.67):
            add_quad_world(scene, (x0, yy - 0.011, z0), (x1, yy - 0.011, z1),
                           (x1, yy + 0.011, z1), (x0, yy + 0.011, z0), "PavilionRoofDE", 1.2,
                           expected_n=(0, 1, 0))
        add_quad_world(scene, (x0, yy - 0.011, z0), (x0, yy + 0.011, z0),
                       (x1, yy + 0.011, z1), (x1, yy - 0.011, z1), "PavilionRoofDE", 1.2,
                       expected_n=(0, -1, 0))
    # 2 active match beach volleyballs resting on the sand court
    for bi, (bu, bv, bseed) in enumerate(((-1.4, 0.85, 1), (0.9, -1.05, 2))):
        bx, _, bz = P(bu, bv, 0)
        g_b = beach_surf_y(scene, bx, bz)
        rad = 0.115
        yc = g_b + rad - 0.012
        # Low-poly 6-seg sphere with colored panels
        mats_b = ("BeachBallYellowDE", "BeachBallBlueDE", "BeachBallRedDE")
        for li, (lat0, lat1) in enumerate(((-math.pi * 0.36, math.pi * 0.18), (math.pi * 0.18, math.pi * 0.5))):
            for si in range(6):
                a0 = math.tau * si / 6.0; a1 = math.tau * (si + 1) / 6.0
                q0 = (bx + rad * math.cos(lat0) * math.cos(a0), yc + rad * math.sin(lat0), bz + rad * math.cos(lat0) * math.sin(a0))
                q1 = (bx + rad * math.cos(lat0) * math.cos(a1), yc + rad * math.sin(lat0), bz + rad * math.cos(lat0) * math.sin(a1))
                q2 = (bx + rad * math.cos(lat1) * math.cos(a1 * 0.85 + 0.2), yc + rad * math.sin(lat1), bz + rad * math.cos(lat1) * math.sin(a1 * 0.85 + 0.2))
                q3 = (bx + rad * math.cos(lat1) * math.cos(a0 * 0.85 + 0.2), yc + rad * math.sin(lat1), bz + rad * math.cos(lat1) * math.sin(a0 * 0.85 + 0.2))
                if li == 1:
                    # top cap triangles via small apex
                    apex = (bx, yc + rad, bz)
                    add_tri_world(scene, q0, q1, apex, mats_b[(si + bseed) % 3],
                                  expected_n=(math.cos(a0), 0.7, math.sin(a0)))
                else:
                    add_quad_world(scene, q0, q1, q2, q3, mats_b[(si + bseed) % 3], 1.2, smooth=False,
                                   expected_n=(math.cos(0.5 * (a0 + a1)), 0.4, math.sin(0.5 * (a0 + a1))))


def add_volleyball_scoreboard(scene, cx, cz, yaw_deg=115.0):
    """Cycle 5: Small timber-framed beach volleyball score/referee stand by the court."""
    gy = beach_surf_y(scene, cx, cz)
    r = math.radians(yaw_deg)
    cu, su = math.cos(r), math.sin(r)
    vu, vv = -su, cu
    def P(u, v, y=0.0):
        return (cx + u * cu + v * vu, y, cz + u * su + v * vv)
    for su_ in (-0.42, 0.42):
        px, _, pz = P(su_, 0.0, 0)
        gl = beach_surf_y(scene, px, pz)
        add_oriented_box(scene, px, pz, yaw_deg, -0.06, 0.06, gl - 0.65, gy + 1.96, -0.06, 0.06,
                         "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    # Board white face with dark score strip
    add_oriented_box(scene, cx, cz, yaw_deg, -0.48, 0.48, gy + 1.12, gy + 1.84, -0.04, 0.04,
                     "SailingHullWhiteDE", uv_scale=1.5, skip_bottom=False)
    add_oriented_box(scene, cx + 0.045 * vu, cz + 0.045 * vv, yaw_deg, -0.40, 0.40, gy + 1.24, gy + 1.72,
                     -0.015, 0.015, "PavilionRoofDE", uv_scale=1.4)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.56, 0.56, gy + 1.86, gy + 1.94, -0.12, 0.12,
                     "PavilionRoofDE", uv_scale=1.5, skip_bottom=False)
    add_oriented_box(scene, cx, cz, yaw_deg, -0.54, 0.54, gy + 1.04, gy + 1.12, -0.06, 0.06,
                     "DlrgRedDE", uv_scale=1.4)


def add_beach_accent_bundle(scene):
    """Cycle 5: Bugasee SE Sandstrand hero complex: terrain-draped sand apron, volleyball
    court, lifeguard watchtower, DLRG hut, Strandbar kiosk, changing cabins/screens,
    flagpoles, rules board, boulders, driftwood, reed tufts and picnic terrace."""
    # 1) Cycle 6/7: Terrain-draped organic warm golden sand apron with wet/damp swash bands,
    #    shoreline foam scallop ribbon, pebble/dune-grass fringe & dune tufts (envelope-draped grid)
    add_terrain_draped_beach_apron(scene, lift=0.022, z_step=1.25, x_cols=16)
    add_foam_strip_quads(scene)

    # 2) Beach volleyball court + match balls + scoreboard
    add_beach_volleyball_court(scene, 7413.5, -4816.0, yaw_deg=90.0, length=8.0, width=4.1)
    add_volleyball_scoreboard(scene, 7407.2, -4826.5, yaw_deg=112.0)

    # 3) Lifeguard watchtower + DLRG hut + rules board + flag poles
    add_lifeguard_watchtower(scene, 7403.2, -4801.5, yaw_deg=66.0)
    add_dlrg_lifeguard_hut(scene, 7404.5, -4774.0, yaw_deg=66.0)
    add_beach_rules_board(scene, 7404.6, -4799.5, yaw_deg=122.0, sign_mat="SignBeachRulesDE")
    add_beach_flagpole(scene, 7395.0, -4806.0, height=4.3, flag_yaw=25.0)
    add_beach_flagpole(scene, 7395.0, -4816.5, height=4.3, flag_yaw=25.0)
    add_beach_flagpole(scene, 7395.0, -4827.0, height=4.3, flag_yaw=25.0)
    add_beach_flagpole(scene, 7399.5, -4773.0, height=5.2, flag_yaw=40.0)

    # 4) Strandbar kiosk + deck/bar/menu A-frames + gravel terrace + pergola/festoons + picnic sets
    add_strandbar_kiosk(scene, 7426.5, -4795.0, yaw_deg=66.0)
    # Menu A-frames & colorful chalkboard daily-specials easel beside Strandbar deck
    add_aframe_sign(scene, 7420.0, -4798.9, yaw_deg=245.0, sign_mat="SignMenuDE")
    add_aframe_sign(scene, 7419.6, -4791.8, yaw_deg=245.0, sign_mat="SignMenuDE")
    add_aframe_sign(scene, 7418.94, -4796.23, yaw_deg=245.0, sign_mat="SignChalkboardDE", w=0.72, h=1.04)
    # 4 beer-garden picnic sets with parasols (2 with cream/teal parasols)
    add_beach_picnic_table(scene, 7420.6, -4801.6, yaw_deg=66.0, parasol_mat="ParasolCreamDE")
    add_beach_picnic_table(scene, 7420.8, -4787.6, yaw_deg=66.0, parasol_mat="ParasolCreamDE")
    add_beach_picnic_table(scene, 7432.8, -4800.8, yaw_deg=66.0, parasol_mat="StrandBarTealDE")
    add_beach_picnic_table(scene, 7433.0, -4789.0, yaw_deg=66.0, parasol_mat=None)

    # 4b) Cycle 6/7/8: Beach life dressing on the golden sand — colorful sunbathing towels, compact
    #     sunshades, striped beach balls and a timber windsurf / SUP & kayak storage rack.
    #     (Cycle 8: fixture bases follow the terrain-draped apron surface; 2 towels relocated to
    #      low-inflation spots; 5 new towels, 3 new sunshades, 6 beach balls added across mid-beach.)
    add_beach_towel(scene, 7384.0, -4829.0, yaw_deg=48.0, length=1.85, width=0.82,
                    mat="BeachBallRedDE", stripe_mat="SailCreamDE")
    add_beach_towel(scene, 7393.6, -4835.6, yaw_deg=118.0, length=1.80, width=0.80,
                    mat="BeachBallBlueDE", stripe_mat="BeachBallYellowDE")
    add_beach_towel(scene, 7396.8, -4829.6, yaw_deg=72.0, length=1.85, width=0.82,
                    mat="BeachBallYellowDE", stripe_mat="BeachBallRedDE")
    add_beach_towel(scene, 7399.2, -4820.2, yaw_deg=95.0, length=1.80, width=0.80,
                    mat="StrandBarTealDE", stripe_mat="SailCreamDE")
    add_beach_towel(scene, 7401.0, -4808.0, yaw_deg=64.0, length=1.85, width=0.82,
                    mat="BeachBallRedDE", stripe_mat="SailCreamDE")
    add_beach_towel(scene, 7391.8, -4824.2, yaw_deg=24.0, length=1.78, width=0.80,
                    mat="BeachBallBlueDE", stripe_mat="SailCreamDE")
    add_beach_towel(scene, 7387.8, -4815.2, yaw_deg=135.0, length=1.82, width=0.82,
                    mat="BeachBallYellowDE", stripe_mat="StrandBarTealDE")
    add_beach_towel(scene, 7389.4, -4811.5, yaw_deg=58.0, length=1.80, width=0.80,
                    mat="BeachBallRedDE", stripe_mat="BeachBallYellowDE")
    add_beach_towel(scene, 7394.8, -4820.0, yaw_deg=104.0, length=1.78, width=0.80,
                    mat="StrandBarTealDE", stripe_mat="BeachBallYellowDE")
    add_beach_towel(scene, 7382.5, -4834.0, yaw_deg=150.0, length=1.82, width=0.80,
                    mat="BeachBallBlueDE", stripe_mat="BeachBallRedDE")
    add_beach_towel(scene, 7398.0, -4824.5, yaw_deg=82.0, length=1.80, width=0.80,
                    mat="BeachBallRedDE", stripe_mat="SailCreamDE")
    add_beach_sunshade(scene, 7387.2, -4839.8, yaw_deg=20.0, mat="ParasolCreamDE", height=1.64)
    add_beach_sunshade(scene, 7392.8, -4831.2, yaw_deg=140.0, mat="StrandBarTealDE", height=1.58)
    add_beach_sunshade(scene, 7398.4, -4814.6, yaw_deg=75.0, mat="ParasolCreamDE", height=1.62)
    add_beach_sunshade(scene, 7399.8, -4785.2, yaw_deg=10.0, mat="SailingCanvasBlueDE", height=1.60)
    add_beach_sunshade(scene, 7385.2, -4827.0, yaw_deg=35.0, mat="StrandBarTealDE", height=1.60)
    add_beach_sunshade(scene, 7398.6, -4826.6, yaw_deg=120.0, mat="ParasolCreamDE", height=1.58)
    add_beach_sunshade(scene, 7383.0, -4819.6, yaw_deg=70.0, mat="SailingCanvasBlueDE", height=1.62)
    for bi, (bx_, bz_, br_) in enumerate((
        (7383.0, -4833.2, 0.17), (7391.6, -4837.8, 0.16), (7394.6, -4824.6, 0.18),
        (7387.4, -4818.4, 0.16), (7388.4, -4829.2, 0.17), (7382.0, -4829.8, 0.16),
    )):
        add_beach_ball(scene, bx_, bz_, radius=br_, seed=bi + 1)
    add_watersports_rack(scene, 7412.5, -4782.0, yaw_deg=66.0, length=3.3, width=1.35)
    # 4c) Cycle 9: free-standing DLRG rescue-ring stand on the wet sand edge + pair of
    #     hand-sculpted sandcastles & sand toys in the mid-beach foreground
    add_beach_rescue_ring_stand(scene, 7381.6, -4809.0, yaw_deg=191.0)
    add_sandcastle(scene, 7387.8, -4834.2, yaw_deg=38.0, scale=1.0, seed=11)
    add_sandcastle(scene, 7388.9, -4833.3, yaw_deg=118.0, scale=0.70, seed=12, flag=False, with_toys=False)
    # 4d) Cycle 10: timber sun-loungers with striped cushions & side table near the DLRG hut terrace lawn
    add_beach_sunlounger(scene, 7397.8, -4783.4, yaw_deg=183.0, fabric_mat="LoungeTealDE", stripe_mat="LoungeCreamDE",
                         towel_mats=("BeachBallYellowDE", "BeachBallRedDE"))
    add_beach_sunlounger(scene, 7398.4, -4781.2, yaw_deg=174.0, fabric_mat="LoungeCoralDE", stripe_mat="LoungeCreamDE",
                         towel_mats=("LoungeTealDE", "LoungeCreamDE"), hat=True)
    add_beach_side_table(scene, 7399.7, -4782.4, yaw_deg=25.0)

    # 5) Timber changing cabins & freestanding slatted windbreak screens
    add_changing_cabin(scene, 7404.8, -4832.0, yaw_deg=78.0)
    add_changing_cabin(scene, 7407.4, -4839.0, yaw_deg=78.0)
    add_freestanding_screen(scene, 7399.0, -4838.5, yaw_deg=15.0, length=3.3, height=1.90)
    add_freestanding_screen(scene, 7400.5, -4765.0, yaw_deg=85.0, length=3.3, height=1.90)

    # 6) Timber outdoor beach shower post on small stone pad (freshwater shower)
    sh_x, sh_z = 7403.5, -4822.5
    gy_sh = beach_surf_y(scene, sh_x, sh_z)
    add_oriented_box(scene, sh_x, sh_z, 82.0, -0.68, 0.68, gy_sh - 0.40, gy_sh + 0.06, -0.55, 0.55,
                     "PierConcreteDE", uv_scale=1.6, skip_bottom=False)
    add_cyl_world(scene, sh_x, sh_z, gy_sh - 0.15, gy_sh + 2.35, 0.058, "GalvSteelDE", segs=8, uv_scale=1.4, cap_top=True)
    add_beam_world(scene, (sh_x, sh_z), (sh_x - 0.55, sh_z - 0.12), gy_sh + 2.20, gy_sh + 2.27, 0.06, "GalvSteelDE", 1.3)
    add_cyl_world(scene, sh_x - 0.55, sh_z - 0.12, gy_sh + 2.07, gy_sh + 2.21, 0.075, "GalvSteelDE", segs=8, uv_scale=1.3, r_top=0.035)
    # Red/white foot-wash tap pedestal
    add_cyl_world(scene, sh_x + 0.36, sh_z - 0.12, gy_sh - 0.10, gy_sh + 1.05, 0.045, "BoatTrimRedDE", segs=6, uv_scale=1.3)
    add_cyl_world(scene, sh_x + 0.36, sh_z - 0.12, gy_sh + 1.05, gy_sh + 1.12, 0.062, "GalvSteelDE", segs=6, uv_scale=1.3, cap_top=True)

    # 7) Waste bin near DLRG / beach
    add_waste_bin(scene, 7403.4, -4795.2, yaw_deg=110.0)

    # 8) Natural shoreline boulders & reed tufts along SE cove & flanking shores
    for bi, (bx, bz, bsc, bn) in enumerate((
        (7374.0, -4840.5, 0.88, 2), (7380.0, -4824.0, 0.78, 2), (7380.0, -4800.0, 0.95, 2),
        (7376.0, -4778.0, 0.86, 2), (7364.0, -4762.0, 0.92, 3), (7350.0, -4744.0, 0.82, 2),
        (7338.0, -4732.0, 0.72, 2), (7388.5, -4842.5, 0.74, 2), (7386.5, -4768.5, 0.68, 1),
        (7366.0, -4846.0, 0.64, 2),
    )):
        add_boulder_cluster(scene, bx, bz, scale=bsc, seed=610 + bi, n_rocks=bn)
    # Cycle 6: weathered rounded driftwood logs resting along the swash line (foreground + north/south cove)
    add_driftwood_log(scene, (7377.5, -4842.0), (7382.2, -4839.6), radius=0.155, seed=1)
    add_driftwood_log(scene, (7382.8, -4824.0), (7387.4, -4821.6), radius=0.145, seed=2)
    add_driftwood_log(scene, (7381.2, -4806.0), (7385.8, -4803.6), radius=0.16, seed=3)
    add_driftwood_log(scene, (7380.2, -4788.5), (7384.6, -4786.0), radius=0.15, seed=4)
    add_driftwood_log(scene, (7374.0, -4771.5), (7378.6, -4769.2), radius=0.14, seed=5)
    # Reed tufts on north & south flanks of SE cove (keeping central sand beach & lake clear)
    add_reed_belt_safe(scene, [(7362.0, -4755.0), (7355.0, -4746.0), (7346.0, -4736.0), (7336.0, -4728.0), (7326.0, -4722.0)],
                       height=1.50, width=1.20, seed=540, block=4, min_y=136.45, max_y=139.4, pad=0.85,
                       lower_row=True)
    add_reed_belt_safe(scene, [(7336.0, -4849.0), (7348.0, -4848.0), (7358.0, -4847.0), (7366.0, -4847.0)],
                       height=1.40, width=1.15, seed=545, block=4, min_y=136.45, max_y=139.2, pad=0.85,
                       lower_row=True)
    # Small park bench & planter overlooking the sand beach from upper lawn
    add_bench_safe(scene, 7420.8, -4819.5, yaw_deg=258.0, block=4, min_y=138.75)
    add_bench_safe(scene, 7420.8, -4812.5, yaw_deg=258.0, block=4, min_y=138.75)
    add_bench_safe(scene, 7421.2, -4768.0, yaw_deg=250.0, block=4, min_y=138.75)


# ==============================================================================
# BLOCK 1: NW Bugasee North Shore
# ==============================================================================
# ==============================================================================
# BLOCK 1: NW Bugasee North Shore
# ==============================================================================

def build_block_north_shore(gt):
    sc = MapScene(GLB_NORTH, tiles=TILES, anchor_xz=(6800.0, -4550.0), radius=420.0)
    register_custom_materials(sc)
    rng = random.Random(3801)

    # 1) Matched OSM/LoD2 toilets building on NW shore (idx 36: 6772.1, -4745.1)
    for idx, b in enumerate(gt["buildings"]):
        if block_of(b["cx"], b["cz"]) != 1:
            continue
        add_kbk_bld(sc, b, gt["bbox"], idx, height_override=4.2,
                    wall_mat="plaster_cream_de", roof="hip", roof_mat="roof_slate_de",
                    win_style="casement_de", with_shopfront=False, with_balconies=False)

    # 2) Bespoke NW Bugasee open timber weather shelter at (6763.5, -4759.0)
    sh_x, sh_z = dry_spot(sc, 6763.5, -4759.0, min_y=138.25, pad=0.8, block=1) or (6763.5, -4759.0)
    sh_y = sc.ground_y(sh_x, sh_z)
    add_oriented_box(sc, sh_x, sh_z, 28.0, -4.2, 4.2, sh_y - 1.2, sh_y + 0.12, -2.6, 2.6,
                     "PierConcreteDE", uv_scale=2.0, skip_bottom=False)
    fy = sh_y + 0.12
    for u in (-3.5, 0.0, 3.5):
        for v in (-2.0, 2.0):
            ang = math.radians(28.0)
            wx = sh_x + u * math.cos(ang) - v * math.sin(ang)
            wz = sh_z + u * math.sin(ang) + v * math.cos(ang)
            add_oriented_box(sc, wx, wz, 28.0, -0.13, 0.13, fy, fy + 2.85, -0.13, 0.13,
                             "PavilionWoodDE", uv_scale=1.4)
    r_ang = math.radians(28.0)
    cu, su = math.cos(r_ang), math.sin(r_ang)
    vu, vv = -su, cu

    def spt(u, v, y):
        return (sh_x + u * cu + v * vu, y, sh_z + u * su + v * vv)

    for slat_i in range(9):
        yy = fy + 0.35 + slat_i * 0.27
        add_quad_world(sc, spt(-3.5, 2.04, yy), spt(3.5, 2.04, yy),
                       spt(3.5, 2.04, yy + 0.20), spt(-3.5, 2.04, yy + 0.20),
                       "TimberRailDE", 1.5, expected_n=(-vu, 0, -vv))
        add_quad_world(sc, spt(-3.5, 1.98, yy + 0.20), spt(3.5, 1.98, yy + 0.20),
                       spt(3.5, 1.98, yy), spt(-3.5, 1.98, yy),
                       "PavilionWoodDE", 1.5, expected_n=(vu, 0, vv))
    for sgn_u in (-3.5, 3.5):
        for slat_i in range(6):
            yy = fy + 0.35 + slat_i * 0.27
            add_quad_world(sc, spt(sgn_u, -2.0, yy), spt(sgn_u, 2.0, yy),
                           spt(sgn_u, 2.0, yy + 0.20), spt(sgn_u, -2.0, yy + 0.20),
                           "TimberRailDE", 1.5, expected_n=(cu * (1 if sgn_u > 0 else -1), 0, su * (1 if sgn_u > 0 else -1)))
    for sgn_v in (-1.0, 1.0):
        p0 = spt(-4.3, sgn_v * 3.0, fy + 2.85)
        p1 = spt(4.3, sgn_v * 3.0, fy + 2.85)
        p2 = spt(4.3, 0.0, fy + 4.35)
        p3 = spt(-4.3, 0.0, fy + 4.35)
        add_quad_world(sc, p0, p1, p2, p3, "PavilionRoofDE", 2.0,
                       expected_n=(vu * sgn_v * 0.75, 1.0, vv * sgn_v * 0.75))
        add_quad_world(sc, spt(-4.3, sgn_v * 3.0, fy + 2.70), spt(-4.3, 0.0, fy + 4.20),
                       spt(-4.3, 0.0, fy + 4.35), spt(-4.3, sgn_v * 3.0, fy + 2.85),
                       "TimberDarkDE", 1.5, expected_n=(-cu, 0, -su))
    add_bench_safe(sc, sh_x + 0.8, sh_z - 0.4, yaw_deg=28.0, block=1, min_y=138.0)

    # 3) Hero NW Bugasee Viewing Pier (T-head)
    pier1_path = [(6804.0, -4750.5), (6775.0, -4753.0), (6748.0, -4755.6)]
    add_timber_pier(sc, pier1_path, deck_y=DECK_Y, width=2.2, head_len=7.8, head_width=4.6,
                    with_railings=True, rail_sides=("L", "R"), piling_step=4.8)
    add_shore_ramp(sc, (6809.5, -4750.0), (6803.0, -4750.6), deck_y=DECK_Y, width=2.1)

    # 4) NW Reed Bay Pier / Moored Dinghy Dock at (6838,-4668) -> (6794,-4655)
    pier2_path = [(6841.0, -4669.0), (6816.0, -4662.0), (6794.0, -4655.5)]
    add_timber_pier(sc, pier2_path, deck_y=DECK_Y, width=2.0, head_len=4.5, head_width=3.6,
                    with_railings=True, rail_sides=("L",), piling_step=4.8)
    add_shore_ramp(sc, (6846.0, -4670.5), (6840.0, -4668.8), deck_y=DECK_Y, width=1.9)

    # 4b) NEW Cycle 2: Moored curved-hull sailing dinghies & rowboats + marker buoys in NW reed bay
    # All coordinates verified lake water (~136.6-136.7 m) clear of piers/boardwalk
    nw_boats = [
        (6791.0, -4673.0, 24.0, 4.7, "sail"), (6772.0, -4681.0, -32.0, 4.4, "sail"),
        (6805.0, -4688.0, 64.0, 4.9, "sail"), (6758.0, -4667.0, 12.0, 3.9, "row"),
        (6783.0, -4695.0, -58.0, 4.2, "row"), (6768.0, -4654.0, 150.0, 4.6, "sail"),
        (6800.0, -4680.0, 92.0, 3.8, "row"),
    ]
    for bi, (bx, bz, byaw, blen, bkind) in enumerate(nw_boats):
        add_moored_boat(sc, bx, bz, byaw, length=blen, beam=blen * 0.36, kind=bkind,
                        seed=fixture_seed(bi, 3810))
    nw_buoys = [
        (6801.0, -4667.0), (6778.0, -4670.0), (6748.0, -4668.0), (6762.0, -4692.0),
        (6790.0, -4708.0), (6790.0, -4688.0), (6824.0, -4684.0), (6738.0, -4678.0),
        (6750.0, -4652.0), (6798.0, -4644.0), (6766.0, -4712.0), (6802.0, -4700.0),
    ]
    for i, (bx, bz) in enumerate(nw_buoys):
        add_marker_buoy(sc, bx, bz, radius=0.34 if i % 3 else 0.40, height=0.82 if i % 2 == 0 else 0.72,
                        mat="BuoyOrangeDE" if i % 4 != 3 else "SailingHullWhiteDE")
    # 4b2) Cycle 7: Two tiny distant sailboats at the far-west open lake bay (x~6670-6680, z~-4806..-4822;
    #      verified contiguous open water gy 136.24-136.35 m, ~78 m W of north pier head).
    #      Keeps the central Bugasee reflection window (x=6820..7120, z=-4780..-4450) 100% open.
    west_boats = [
        (6680.0, -4822.0, 28.0, 3.8, 1.35, 21),
        (6668.0, -4806.0, -22.0, 3.4, 1.25, 22),
    ]
    for bx, bz, byaw, blen, bbeam, bseed in west_boats:
        add_moored_boat(sc, bx, bz, byaw, length=blen, beam=bbeam, kind="sail",
                        seed=fixture_seed(bseed, 3811))

    # 4c) NEW Cycle 2: Lush wild_shrub_slope reed & willow belts along NW bay and north shore margins
    # NW Bay east/NE shoreline (x~6812..6826, z -4700..-4640)
    add_reed_belt_safe(sc, [(6813.0, -4702.0), (6815.5, -4688.0), (6818.0, -4672.0), (6820.5, -4658.0), (6822.0, -4642.0)],
                       height=1.55, width=1.25, seed=420, block=1, min_y=136.45, max_y=139.4, pad=0.85)
    # second inner reed fringe deeper over water edge
    add_reed_belt_safe(sc, [(6808.0, -4696.0), (6810.0, -4680.0), (6812.0, -4664.0), (6814.0, -4648.0)],
                       height=1.25, width=1.05, seed=425, block=1, min_y=136.45, max_y=138.2, pad=0.85)
    # NW bay north bank (z~-4736..-4728, x 6818..6846)
    add_reed_belt_safe(sc, [(6812.0, -4734.0), (6824.0, -4730.0), (6836.0, -4733.0), (6848.0, -4738.0)],
                       height=1.50, width=1.20, seed=430, block=1, min_y=136.45, max_y=139.5, pad=0.85)
    # North shore west of T-pier & around weather shelter reeds (dry margin 138.5-139.8)
    add_reed_belt_safe(sc, [(6720.0, -4742.0), (6738.0, -4746.0), (6752.0, -4752.0), (6762.0, -4764.0)],
                       height=1.45, width=1.15, seed=435, block=1, min_y=137.0, max_y=139.6, pad=0.85)
    add_reed_belt_safe(sc, [(6772.0, -4770.0), (6790.0, -4766.0), (6804.0, -4758.0)],
                       height=1.35, width=1.10, seed=440, block=1, min_y=138.0, max_y=139.8, pad=0.85)
    # West far-shore reed fringe of the lake margin (x~6715..6755, z -4700..-4790)
    add_reed_belt_safe(sc, [(6712.0, -4700.0), (6718.0, -4720.0), (6722.0, -4744.0), (6726.0, -4770.0),
                            (6736.0, -4792.0), (6756.0, -4806.0)],
                       height=1.60, width=1.30, seed=445, block=1, min_y=136.45, max_y=139.4, pad=0.85)
    # South-west shore of Bugasee (x~6978..6998 along whole west/southwest bank z -4835..-4670)
    add_reed_belt_safe(sc, [(6988.0, -4842.0), (6981.0, -4828.0), (6978.0, -4808.0), (6976.0, -4784.0),
                            (6978.0, -4756.0), (6979.0, -4728.0), (6978.0, -4700.0), (6974.0, -4678.0),
                            (6970.0, -4658.0)],
                       height=1.65, width=1.35, seed=450, block=1, min_y=136.45, max_y=139.4, pad=0.85)
    add_reed_belt_safe(sc, [(6994.0, -4832.0), (6990.0, -4796.0), (6988.0, -4758.0), (6988.0, -4718.0),
                            (6985.0, -4680.0), (6980.0, -4648.0)],
                       height=1.35, width=1.10, seed=455, block=1, min_y=137.6, max_y=139.6, pad=0.85)

    # 5) South-west shore boardwalk edge & park promenade (dry contour)
    bw1 = [(6755.0, -4772.0), (6782.0, -4767.0), (6802.0, -4759.0), (6818.0, -4742.0),
           (6826.0, -4718.0), (6838.0, -4692.0), (6852.0, -4666.0)]
    add_boardwalk_on_land(sc, bw1, width=1.7)

    # 6) Organic park hedges (trimmed, strictly dry land)
    add_hedge_safe(sc, [(6758.0, -4780.0), (6796.0, -4770.0), (6812.0, -4752.0)],
                   height=1.15, width=0.90, style="privet_trimmed", seed=381, min_y=138.45, block=1)
    add_hedge_safe(sc, [(6834.0, -4710.0), (6862.0, -4662.0)],
                   height=1.05, width=0.88, style="privet_trimmed", seed=382, min_y=138.45, block=1)
    add_hedge_safe(sc, [(6870.0, -4788.0), (6914.0, -4752.0)],
                   height=1.15, width=0.85, style="privet_trimmed", seed=383, min_y=138.5, block=1)
    add_hedge_safe(sc, [(6712.0, -4572.0), (6722.0, -4636.0)],
                   height=1.05, width=0.85, style="privet_trimmed", seed=384, min_y=138.6, block=1)

    # 7) Park benches, planters & bollards along NW shore walk
    for bx, bz, yaw in [(6770.0, -4766.0, 195.0), (6800.0, -4755.0, 215.0), (6824.0, -4738.0, 235.0),
                        (6832.0, -4712.0, 210.0), (6848.0, -4678.0, 250.0), (6862.0, -4758.0, 160.0)]:
        add_bench_safe(sc, bx, bz, yaw_deg=yaw, block=1, min_y=138.55)
    for px, pz in [(6785.0, -4768.0), (6822.0, -4744.0), (6845.0, -4686.0), (6756.0, -4776.0)]:
        add_planter_safe(sc, px, pz, yaw_deg=rng.uniform(0, 360), block=1, seed=int(px + pz) & 0xFFFF)
    for bx, bz in [(6802.0, -4758.0), (6814.0, -4744.0), (6826.0, -4718.0)]:
        add_bollard_safe(sc, bx, bz, block=1, style="drop_post")

    # 8) Cycle 5: 50 mixed native tree_*_lod1 woodland/parkland trees across NW park & northern ridge
    for i, (tx, tz, sp, scv) in enumerate(TREES_B1):
        add_tree_safe(sc, tx, tz, species=sp, scale=scv, yaw_deg=rng.uniform(0, 360),
                      block=1, min_y=138.60)

    # 8b) Cycle 5: NW bay floating berth lights, channel nav buoys, pier cleats & shoreline boulders
    for fx, fz, fyaw in ((6802.0, -4658.0, 18.0), (6812.0, -4676.0, 62.0)):
        add_floating_berth_light(sc, fx, fz, yaw_deg=fyaw)
    add_channel_buoy(sc, 6750.0, -4638.0, kind="red")
    add_channel_buoy(sc, 6760.0, -4634.0, kind="green")
    add_pier_cleat(sc, 6760.3, -4754.9, deck_y=DECK_Y, yaw_deg=4.0, with_rope=True)
    add_pier_cleat(sc, 6777.1, -4753.2, deck_y=DECK_Y, yaw_deg=4.0, with_rope=True)
    add_pier_cleat(sc, 6793.9, -4751.6, deck_y=DECK_Y, yaw_deg=4.0, with_rope=True)
    add_pier_cleat(sc, 6810.4, -4660.4, deck_y=DECK_Y, yaw_deg=14.0, with_rope=True)
    add_pier_cleat(sc, 6829.2, -4665.7, deck_y=DECK_Y, yaw_deg=14.0, with_rope=True)
    for bi, (bx, bz, bsc, bn) in enumerate((
        (6820.0, -4696.0, 0.82, 2), (6812.0, -4718.0, 0.72, 2), (6746.0, -4782.0, 0.78, 2),
        (6726.0, -4764.0, 0.68, 2), (6752.0, -4716.0, 0.75, 1),
    )):
        add_boulder_cluster(sc, bx, bz, scale=bsc, seed=350 + bi, n_rocks=bn)
    add_driftwood_log(sc, (6806.0, -4686.0), (6811.0, -4684.0), radius=0.15, seed=11)
    add_driftwood_log(sc, (6752.0, -4774.0), (6756.5, -4772.0), radius=0.15, seed=12)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_NORTH}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_NORTH}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')}")
    return {
        "scene": sc, "id": GLB_NORTH,
        "name": "KS-038 Bugasee North Shore, Reed Bays, Boats & Viewing Piers",
        "glb": glb_path, "report": rep, "extra_masks": [dict(BLOCK_MASKS[1])],
    }


def fixture_seed(a, b):
    return int(a) * 131 + int(b) * 17 + 7


# ==============================================================================
# BLOCK 2: Seglerheim Hero Complex, Veranda, Pergola & West Bay
# ==============================================================================

def build_block_seglerheim_hero(gt):
    sc = MapScene(GLB_HERO, tiles=TILES, anchor_xz=(7140.0, -4450.0), radius=360.0)
    register_custom_materials(sc)
    rng = random.Random(3802)

    # 1) Matched LoD2/OSM buildings north of z=-4478.7 (clubhouse idx28 + annexes)
    blds = [(idx, b) for idx, b in enumerate(gt["buildings"]) if block_of(b["cx"], b["cz"]) == 2]
    for idx, b in blds:
        area = float(b.get("area_m2") or 0.0)
        h = float(b.get("height_m") or 6.0)
        if idx == 28:
            # Cycle 6: lake-facing restaurant clubhouse — deep 3D windows on all faces; no generic
            # shopfront awning (the bespoke glazed veranda + striped Markise fascia frontage the lake)
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_warm_de", roof="hip", roof_mat="roof_slate_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)
        elif idx in (32, 17, 10, 9):
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_slate_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)
        elif area < 10.0 or h <= 4.5:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="PavilionWoodDE", roof="gable", roof_mat="roof_slate_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)
        else:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)

    # 2) Cycle 3: Bespoke glazed lakeside veranda / restaurant conservatory + timber pergola
    #    terrace on the true lake-facing (west/southwest) facade of the Seglerheim lakeside wing
    #    idx 32 (26.3 m x 5.5 m wing stretching west toward the lake, eave 148.66 m, ridge 150.30 m).
    #    Facade frame = bh32 face 2: p0=(7150.5573,-4454.3422), u=(-0.7923,0.6101), n=(-0.6101,-0.7923)
    #    Clear unobstructed 11.5 m bay u=13.0..24.5 (verified 0 building/asphalt/terrace overlaps,
    #    terrain 138.49-139.62 m sloping gently down to the lakeside lawn).
    fx, fz = 7150.5573, -4454.3422
    ux, uz = -0.7923, 0.6101
    nx, nz = -0.6101, -0.7923
    ver_g1 = (13.0, 24.5)
    # Raised veranda floor at 139.64 (above max terrain 139.62 under footprint) with deep plinth
    floor_v1 = 139.64
    add_glazed_veranda(sc, fx, fz, ux, uz, nx, nz, ver_g1[0], ver_g1[1], 0.05, 3.60, floor_v1,
                       wall_h=3.05, gable_h=1.12, sign_mat="SignSeglerheimDE", with_sign=True,
                       sign_u_pad=0.30, with_door_step=False)

    # 2b) Cycle 3/4: Timber pergola & lakeside dining deck projecting outward from the main veranda
    #     u=13.0..24.5, v=3.60..7.90 (4.3 m deep), deck_y=139.40 over gently sloping lakeside lawn
    add_timber_pergola_deck(sc, fx, fz, ux, uz, nx, nz, 13.0, 24.5, 3.62, 7.90, deck_y=139.40,
                            post_h=2.62, n_bays=5, with_tables=True,
                            parasol_mats=("ParasolCreamDE", "SailingCanvasBlueDE"))
    # Cycle 4: Closed 2-riser timber stair flight bridging the 0.24 m veranda-to-pergola step
    #          + south-edge accessible timber transition ramp landing flush on dry slope at u=27.42
    add_veranda_pergola_stairs_and_ramp(sc, fx, fz, ux, uz, nx, nz, 13.0, 24.5, 3.61,
                                        y_veranda=139.64, y_deck=139.40)
    # Timber perimeter railing on lakeside edge of pergola deck
    def W(u, v):
        return (fx + u * ux + v * nx, fz + u * uz + v * nz)
    add_perimeter_rail(sc, W(13.0, 7.86), W(24.5, 7.86), 139.40, height=1.02, post_step=3.2)
    add_perimeter_rail(sc, W(13.0, 3.62), W(13.0, 7.86), 139.40, height=1.02, post_step=3.2)
    # South rail split to leave clear 1.7 m opening (v=5.35..7.05) for the accessible ramp
    add_perimeter_rail(sc, W(24.5, 3.62), W(24.5, 5.35), 139.40, height=1.02, post_step=1.7)
    add_perimeter_rail(sc, W(24.5, 7.05), W(24.5, 7.86), 139.40, height=1.02, post_step=0.9)

    # 2c) Cycle 3: Compact secondary glazed bay on the true north-west lakeside facade of main
    #     clubhouse idx 28 (A-frame clear bay u=35.6..39.25, flat dry terrain 140.27-140.31 m)
    A28 = (7142.115235092439, -4472.062661828073)
    u28x, u28z = 0.406432596657414, 0.9136807672126583
    n28x, n28z = -0.9136807672126583, 0.406432596657414
    add_glazed_veranda(sc, A28[0], A28[1], u28x, u28z, n28x, n28z, 35.6, 39.25, 0.05, 3.30, 140.36,
                       wall_h=2.85, gable_h=0.95, sign_mat="SignSeglerheimDE", with_sign=False,
                       sign_u_pad=0.20, with_door_step=True)

    # 2d) Cycle 3: Main clubhouse idx 28 hip-roof dormers, framed skylights & brick chimneys
    add_seglerheim_roof_features(sc, A28[0], A28[1], u28x, u28z, n28x, n28z,
                                 eave_y=148.7157, roof_h=3.40,
                                 u_min=0.0, u_max=39.54, v_eave_west=0.32, v_ridge=-7.825,
                                 v_eave_east=-15.97, yaw_f=math.degrees(math.atan2(u28z, u28x)))
    # Glazed veranda second bay small outdoor tables on deck step landing
    # Outdoor bistro tables on the lower lakeside timber terrace (7136,-4458) - upgrade
    ter_cx, ter_cz, ter_yaw = 7136.0, -4458.0, 12.0
    add_oriented_box(sc, ter_cx, ter_cz, ter_yaw, -6.2, 6.2, DECK_Y - 0.20, DECK_Y + 0.04,
                     -4.2, 4.2, "TimberDeckDE", uv_scale=1.8, skip_bottom=False)
    ta = math.radians(ter_yaw)
    cu_t, su_t = math.cos(ta), math.sin(ta)
    vu_t, vv_t = -su_t, cu_t
    for tu in (-5.4, 0.0, 5.4):
        for tv in (-3.7, 3.7):
            wx = ter_cx + tu * cu_t + tv * vu_t
            wz = ter_cz + tu * su_t + tv * vv_t
            gy = sc.ground_y(wx, wz)
            add_cyl_world(sc, wx, wz, min(gy - 0.85, 135.55), DECK_Y, 0.14, "TimberDarkDE", segs=8)
    # Terrace river-side railing (west edge tv=-4.1)
    for sgn_v in (-1.0,):
        p0 = (ter_cx - 6.1 * cu_t + sgn_v * 4.1 * vu_t, ter_cz - 6.1 * su_t + sgn_v * 4.1 * vv_t)
        p1 = (ter_cx + 6.1 * cu_t + sgn_v * 4.1 * vu_t, ter_cz + 6.1 * su_t + sgn_v * 4.1 * vv_t)
        add_perimeter_rail(sc, p0, p1, DECK_Y + 0.04, height=1.02, post_step=2.05)
    add_shore_ramp(sc, (7132.0, -4468.5), (7134.0, -4462.0), deck_y=DECK_Y + 0.04, width=2.2)
    # Cycle 5: Six terrace dining tables & conical parasols on the lower lakeside terrace
    for ti, (tu, tv) in enumerate([(-3.4, 1.4), (-1.8, -2.1), (0.4, -1.0), (2.2, -2.1), (3.6, 1.6), (-0.6, 2.4)]):
        tx = ter_cx + tu * cu_t + tv * vu_t
        tz = ter_cz + tu * su_t + tv * vv_t
        add_terrace_table(sc, tx, tz, DECK_Y + 0.04, radius=0.48, seats=2, seed=30 + ti,
                          parasol_mat="SailingCanvasBlueDE" if ti % 2 == 0 else "ParasolCreamDE")
    # Cycle 5: Four outdoor terrace lantern posts at deck corners (warm glow)
    for lu, lv in ((-5.5, -3.5), (5.5, -3.5), (-5.5, 3.5), (5.5, 3.5)):
        lx = ter_cx + lu * cu_t + lv * vu_t
        lz = ter_cz + lu * su_t + lv * vv_t
        add_cyl_world(sc, lx, lz, DECK_Y + 0.04, DECK_Y + 1.66, 0.042, "TimberDarkDE", segs=6, uv_scale=1.3)
        add_cyl_world(sc, lx, lz, DECK_Y + 1.65, DECK_Y + 1.90, 0.10, "WarmLampGlowDE", segs=6, uv_scale=1.3, cap_top=True)
        add_cyl_world(sc, lx, lz, DECK_Y + 1.89, DECK_Y + 2.00, 0.135, "PavilionRoofDE", segs=6, uv_scale=1.3, r_top=0.035, cap_top=True)
    # Planter rail boxes along terrace north edge (Cycle 12: lush summer geranium/petunia blooms)
    for pi_, tu in enumerate((-3.8, -1.2, 1.4, 4.0)):
        tx = ter_cx + tu * cu_t + 3.9 * vu_t
        tz = ter_cz + tu * su_t + 3.9 * vv_t
        add_oriented_box(sc, tx, tz, ter_yaw, -0.85, 0.85, DECK_Y + 0.04, DECK_Y + 0.56, -0.22, 0.22,
                         "PavilionWoodDE", uv_scale=1.5, skip_bottom=False)
        add_planter_blooms(sc, tx, tz, yaw_deg=ter_yaw, length=1.55, width=0.36,
                           top_y=DECK_Y + 0.56, seed=610 + pi_)

    # Cycle 12: Lush lakeside wildflower & ornamental-grass beds along the Seglerheim lakefront lawn
    # (foreground of diag_seglerheim_01 / diag_seglerheim_veranda_01, clear of terrace ramp & W pier)
    add_lakeside_wildflower_bed(sc, 7138.5, -4471.0, length=5.5, width=1.8, yaw_deg=25.0, seed=631, block=2)
    add_lakeside_wildflower_bed(sc, 7133.5, -4473.5, length=5.0, width=1.8, yaw_deg=20.0, seed=632, block=2)
    add_lakeside_wildflower_bed(sc, 7142.5, -4474.5, length=4.5, width=1.6, yaw_deg=160.0, seed=633, block=2)

    # 3) Hero Seglerheim West T-Pier
    pier_w = [(7124.0, -4464.0), (7092.0, -4465.2), (7064.0, -4466.2)]
    add_timber_pier(sc, pier_w, deck_y=DECK_Y, width=2.5, head_len=9.0, head_width=5.2,
                    with_railings=True, rail_sides=("L", "R"), piling_step=4.8)
    add_shore_ramp(sc, (7130.0, -4463.6), (7123.0, -4464.2), deck_y=DECK_Y, width=2.2)

    # 3b) NEW Cycle 2: Moored curved-hull sailing dinghies / rowboats & marker buoys in west bay
    #     North side of T-pier (z ~ -4469.5..-4472), south side near head (7082,-4461.2)
    west_boats = [
        (7097.0, -4469.0, 2.0, 4.8, "sail"),
        (7081.0, -4469.7, -4.0, 4.5, "sail"),
        (7064.0, -4471.5, 86.0, 4.1, "row"),
        (7094.0, -4477.0, 175.0, 4.4, "row"),
        (7082.0, -4461.2, 178.0, 4.6, "sail"),
        (7113.0, -4476.0, 14.0, 4.7, "sail"),
    ]
    for bi, (bx, bz, byaw, blen, bkind) in enumerate(west_boats):
        add_moored_boat(sc, bx, bz, byaw, length=blen, beam=blen * 0.36, kind=bkind,
                        seed=fixture_seed(bi, 3820))
    west_buoys = [
        (7107.0, -4470.5), (7073.0, -4472.0), (7090.0, -4463.0), (7128.0, -4487.0),
        (7052.0, -4474.5), (7058.0, -4458.0), (7072.0, -4454.0), (7104.0, -4481.0),
    ]
    for i, (bx, bz) in enumerate(west_buoys):
        add_marker_buoy(sc, bx, bz, radius=0.33 if i % 2 == 0 else 0.38, height=0.80,
                        mat="BuoyOrangeDE" if i % 3 != 2 else "SailingHullWhiteDE")

    # 4) Fuldaaue Park Entrance sign & column near (7232,-4422) (belongs to block 2 in Cycle 2 grid)
    pe_pt = dry_spot(sc, 7232.0, -4422.0, min_y=140.2, pad=1.1, block=2)
    if pe_pt is not None:
        pe_y = sc.ground_y(*pe_pt)
        add_oriented_box(sc, pe_pt[0], pe_pt[1], 25.0, -0.14, 0.14, pe_y - 0.7, pe_y + 2.45, -0.14, 0.14,
                         "TimberDarkDE", uv_scale=1.4)
        add_oriented_box(sc, pe_pt[0], pe_pt[1] + 0.1, 25.0, -1.7, 1.7, pe_y + 2.15, pe_y + 2.95, -0.10, 0.10,
                         "PavilionWoodDE", uv_scale=1.4)
        ar = math.radians(25.0)
        ac, as_ = math.cos(ar), math.sin(ar)
        av = (-as_, ac)
        p0 = (pe_pt[0] - 1.55 * ac - 0.12 * av[0], pe_y + 2.22, pe_pt[1] - 1.55 * as_ - 0.12 * av[1])
        p1 = (pe_pt[0] + 1.55 * ac - 0.12 * av[0], pe_y + 2.22, pe_pt[1] + 1.55 * as_ - 0.12 * av[1])
        p2 = (pe_pt[0] + 1.55 * ac - 0.12 * av[0], pe_y + 2.88, pe_pt[1] + 1.55 * as_ - 0.12 * av[1])
        p3 = (pe_pt[0] - 1.55 * ac - 0.12 * av[0], pe_y + 2.88, pe_pt[1] - 1.55 * as_ - 0.12 * av[1])
        add_sign_quad(sc, p0, p1, p2, p3, "SignFuldaaueDE", expected_n=(-av[0], 0, -av[1]))
    # Bench, planter & bollards at park entrance
    for bx, bz, yaw in [(7244.0, -4416.0, 210.0)]:
        add_bench_safe(sc, bx, bz, yaw_deg=yaw, block=2, min_y=139.0)
    for px, pz in [(7242.0, -4428.0)]:
        add_planter_safe(sc, px, pz, yaw_deg=rng.uniform(0, 360), block=2, seed=int(px - pz) & 0xFFFF)
    for bx, bz in [(7246.0, -4420.0), (7242.0, -4446.0)]:
        add_bollard_safe(sc, bx, bz, block=2, style="drop_post")

    # 5) Organic park hedges in hero block
    add_hedge_safe(sc, [(7222.0, -4440.0), (7232.0, -4474.0)],
                   height=1.15, width=0.85, style="privet_trimmed", seed=385, min_y=138.6, block=2)
    add_hedge_safe(sc, [(7242.0, -4416.0), (7264.0, -4446.0)],
                   height=1.12, width=0.82, style="privet_trimmed", seed=389, min_y=139.5, block=2)

    # 6) NEW Cycle 2: East-shore reed / willow belts along shoreline adjacent to Seglerheim
    #    Water edge runs near x~7192..7202 at z -4600..-4560, and shoreline x~7190..7205 at z -4550..-4435
    #    (west of Seglerheim is the lake; place reed belts along the bank x~7192..7202)
    add_reed_belt_safe(sc, [(7204.0, -4556.0), (7202.0, -4548.0), (7200.0, -4538.0), (7201.0, -4528.0),
                            (7205.0, -4520.0), (7210.0, -4512.0)],
                       height=1.55, width=1.25, seed=460, block=2, min_y=137.0, max_y=140.6, pad=0.85)
    add_reed_belt_safe(sc, [(7212.0, -4506.0), (7218.0, -4498.0), (7224.0, -4488.0), (7228.0, -4478.0)],
                       height=1.45, width=1.20, seed=465, block=2, min_y=137.6, max_y=140.8, pad=0.85)
    add_reed_belt_safe(sc, [(7232.0, -4464.0), (7238.0, -4452.0), (7246.0, -4442.0)],
                       height=1.35, width=1.10, seed=470, block=2, min_y=138.6, max_y=141.2, pad=0.85)

    # 7) Benches, planters along Seglerheim terrace & lakeside promenade
    for bx, bz, yaw in [(7122.0, -4451.0, 250.0), (7115.0, -4472.0, 265.0)]:
        add_bench_safe(sc, bx, bz, yaw_deg=yaw, block=2, min_y=138.45)
    for px, pz in [(7128.0, -4470.0)]:
        add_planter_safe(sc, px, pz, yaw_deg=rng.uniform(0, 360), block=2, seed=int(px - pz) & 0xFFFF)

    # 7b) Cycle 5: Seglerheim Hero gastronomy polish -> ramp gateway portal, A-frame daily menu boards,
    #     pier entry 'SEGLERHEIM STEG' sign, moored sailing-club tender boats with mooring lines & fenders,
    #     berth cleats, pier lantern posts, floating berth lights & red/green channel nav buoys.
    add_ramp_gateway_portal(sc, (7124.60, -4439.53), (7122.04, -4442.86), sign_mat="SignSeglerheimDE")
    add_aframe_sign(sc, 7126.22, -4441.03, yaw_deg=245.0, sign_mat="SignSeglerheimMenuDE")
    add_aframe_sign(sc, 7123.26, -4446.20, yaw_deg=245.0, sign_mat="SignSeglerheimMenuDE")
    # Ground lanterns / bollard lights around ramp landing & promenade
    add_bollard_light(sc, 7127.9, -4440.4, height=0.92)
    add_bollard_light(sc, 7131.5, -4459.2, height=0.92)
    # Moored sailing-club tenders along the west T-pier (north & south faces)
    add_tender_boat_with_lines(sc, 7090.5, -4468.4, yaw_deg=2.0, length=3.8, beam=1.42,
                               pier_pts=((7093.5, -4465.2), (7087.5, -4465.4)),
                               hull_mat="SailingHullWhiteDE", trim_mat="BoatTrimBlueDE", seed=91, with_motor=True)
    add_tender_boat_with_lines(sc, 7074.5, -4462.4, yaw_deg=182.0, length=3.8, beam=1.42,
                               pier_pts=((7077.5, -4465.9), (7071.5, -4466.1)),
                               hull_mat="BoatHullCreamDE", trim_mat="BoatTrimRedDE", seed=92, with_motor=False)
    add_tender_boat_with_lines(sc, 7074.5, -4468.8, yaw_deg=180.0, length=3.6, beam=1.36,
                               pier_pts=((7077.5, -4465.9), (7071.5, -4466.1)),
                               hull_mat="SailingHullWhiteDE", trim_mat="BoatTrimYellowDE", seed=93, with_motor=True)
    # Pier entry 'SEGLERHEIM STEG' sign facing promenade/lake walkers
    psx, psz = 7128.2, -4460.5
    ps_gy = sc.ground_y(psx, psz)
    add_cyl_world(sc, psx, psz, ps_gy - 0.45, ps_gy + 2.28, 0.055, "TimberDarkDE", segs=6, uv_scale=1.4)
    add_oriented_box(sc, psx, psz, 18.0, -0.62, 0.62, ps_gy + 1.82, ps_gy + 2.30, -0.05, 0.05,
                     "PavilionWoodDE", uv_scale=1.4, skip_bottom=False)
    pa0 = (psx + 0.60 * math.cos(math.radians(18.0)) - 0.065 * (-math.sin(math.radians(18.0))),
           ps_gy + 1.85, psz + 0.60 * math.sin(math.radians(18.0)) - 0.065 * math.cos(math.radians(18.0)))
    pa1 = (psx - 0.60 * math.cos(math.radians(18.0)) - 0.065 * (-math.sin(math.radians(18.0))),
           ps_gy + 1.85, psz - 0.60 * math.sin(math.radians(18.0)) - 0.065 * math.cos(math.radians(18.0)))
    pa2 = (pa1[0], ps_gy + 2.27, pa1[2])
    pa3 = (pa0[0], ps_gy + 2.27, pa0[2])
    add_sign_quad(sc, pa0, pa1, pa2, pa3, "SignPierBooteDE", expected_n=(-0.951, 0.0, 0.309))
    pb0 = (psx - 0.60 * math.cos(math.radians(18.0)) + 0.065 * (-math.sin(math.radians(18.0))),
           ps_gy + 1.85, psz - 0.60 * math.sin(math.radians(18.0)) + 0.065 * math.cos(math.radians(18.0)))
    pb1 = (psx + 0.60 * math.cos(math.radians(18.0)) + 0.065 * (-math.sin(math.radians(18.0))),
           ps_gy + 1.85, psz + 0.60 * math.sin(math.radians(18.0)) + 0.065 * math.cos(math.radians(18.0)))
    pb2 = (pb1[0], ps_gy + 2.27, pb1[2])
    pb3 = (pb0[0], ps_gy + 2.27, pb0[2])
    add_sign_quad(sc, pb0, pb1, pb2, pb3, "SignPierBooteDE", expected_n=(0.951, 0.0, -0.309))
    # Berth cleats, lantern posts, floating berth lights & red/green channel navigation buoys
    add_hero_berth_cleats_and_lights(sc)
    # Cycle 6: Realistic 11.7 m navigable channel gate in open bay water (was 5.2 m tight pair):
    #   port/red (7120,-4484) & starboard/green (7109,-4480), both strictly open water (gy 136.61-136.64)
    #   and framing the veranda & West T-pier approach cleanly.
    add_channel_buoy(sc, 7120.0, -4484.0, kind="red")
    add_channel_buoy(sc, 7109.0, -4480.0, kind="green")

    # 8) Cycle 5: 23 mixed native tree_*_lod1 woodland trees across north Seglerheim parkland
    for i, (tx, tz, sp, scv) in enumerate(TREES_B2):
        add_tree_safe(sc, tx, tz, species=sp, scale=scv, yaw_deg=rng.uniform(0, 360),
                      block=2, min_y=139.25)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_HERO}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_HERO}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')}")
    return {
        "scene": sc, "id": GLB_HERO,
        "name": "KS-038 Seglerheim Hero Clubhouse, Glazed Veranda, Pergola & West Pier",
        "glb": glb_path, "report": rep, "extra_masks": [dict(BLOCK_MASKS[2])],
    }


# ==============================================================================
# BLOCK 3: Seglerheim South Boathouses, Slip-Pier, South Bay & Footbridge
# ==============================================================================

def build_block_south_bay(gt):
    sc = MapScene(GLB_SOUTH, tiles=TILES, anchor_xz=(7160.0, -4580.0), radius=270.0)
    register_custom_materials(sc)
    rng = random.Random(3803)

    # 1) Matched LoD2/OSM south boathouses & club halls (south of z=-4478.7)
    #    Cycle 4: compact 6-tri/window framed THA7 facades + 3D sills on all 4 faces
    #    for guaranteed safe GLB headroom (< 2.12 MiB).
    blds = [(idx, b) for idx, b in enumerate(gt["buildings"]) if block_of(b["cx"], b["cz"]) == 3]
    for idx, b in blds:
        area = float(b.get("area_m2") or 0.0)
        h = float(b.get("height_m") or 6.0)
        if idx in (4, 27, 31):
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_slate_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False,
                        compact_windows=True)
        elif area < 10.0 or h <= 4.5:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="PavilionWoodDE", roof="gable", roof_mat="roof_slate_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False,
                        compact_windows=True)
        else:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_cream_de", roof="gable", roof_mat="roof_clay_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False,
                        compact_windows=True)

    # 2) Boathouse Slip-Pier extending south from boathouses
    pier_slip = [(7142.0, -4491.0), (7131.0, -4505.0), (7121.0, -4518.0)]
    add_timber_pier(sc, pier_slip, deck_y=DECK_Y, width=2.2, head_len=3.2, head_width=5.8,
                    with_railings=True, rail_sides=("L",), piling_step=4.8)
    add_shore_ramp(sc, (7143.2, -4489.0), (7142.0, -4491.8), deck_y=DECK_Y, width=2.0)

    # 2a) Cycle 3: Timber dinghy launch rack near the slip-pier (clear of ramp, pier & boathouses)
    add_dinghy_launch_rack(sc, 7146.6, -4492.3, -37.7, length=4.4, width=1.85)

    # 2a2) Cycle 4: 6 heavy timber mooring bollards along Seglerheim slip-pier edge
    #      (buried to lakebed -> 0 levitation; clear of pier strip/head, rack, boats & buoys)
    slip_bollards = [
        (7138.66, -4498.08, 38.0),
        (7136.30, -4501.08, 38.0),
        (7133.95, -4504.08, 38.5),
        (7128.84, -4504.93, -35.0),
        (7124.23, -4510.93, -40.0),
        (7121.92, -4513.93, -40.0),
    ]
    for bx, bz, byaw in slip_bollards:
        add_mooring_bollard(sc, bx, bz, yaw_deg=byaw)

    # 2b) NEW Cycle 2: Moored sailing dinghies & rowboats + marker buoys inside south slip bay
    slip_boats = [
        (7134.5, -4512.5, 42.0, 4.8, "sail"),
        (7111.0, -4522.5, 32.0, 4.6, "sail"),
        (7105.0, -4507.5, 18.0, 4.0, "row"),
        (7124.0, -4525.0, -68.0, 4.4, "sail"),
        (7109.0, -4515.5, 85.0, 4.7, "sail"),
        (7118.0, -4535.0, 105.0, 4.2, "row"),
    ]
    for bi, (bx, bz, byaw, blen, bkind) in enumerate(slip_boats):
        add_moored_boat(sc, bx, bz, byaw, length=blen, beam=blen * 0.36, kind=bkind,
                        seed=fixture_seed(bi, 3830))
    slip_buoys = [
        (7138.0, -4520.0), (7102.0, -4529.0), (7116.0, -4541.0), (7128.0, -4538.0),
        (7098.0, -4514.0), (7096.0, -4504.0), (7128.0, -4500.0), (7144.0, -4515.0),
        (7106.0, -4546.0), (7142.0, -4540.0),
    ]
    for i, (bx, bz) in enumerate(slip_buoys):
        add_marker_buoy(sc, bx, bz, radius=0.33 if i % 2 == 0 else 0.38, height=0.82,
                        mat="BuoyOrangeDE" if i % 3 != 2 else "SailingHullWhiteDE")

    # 2c) Cycle 9: Two moored wooden rowboats + orange rowboat-zone marker buoy in the open
    #     far-east cove water (x=7296..7307, z=-4788..-4779; contiguous FSB COVER_WATER=17,
    #     well clear of the central Bugasee reflection window x=6820..7120, z=-4780..-4450).
    east_cove_boats = [
        (7296.0, -4788.0, 64.0, 3.9, 1.45, 33),
        (7307.5, -4779.5, 18.0, 3.5, 1.32, 34),
    ]
    for bx, bz, byaw, blen, bbeam, bseed in east_cove_boats:
        add_moored_boat(sc, bx, bz, byaw, length=blen, beam=bbeam, kind="row",
                        seed=fixture_seed(bseed, 3841))
    # Cycle 10: small orange mooring floats + bow painter ropes tethering each rowboat (closer detail)
    for (fx_, fz_, bx_, bz_, byaw_, blen_) in ((7297.8, -4785.2, 7296.0, -4788.0, 64.0, 3.9),
                                               (7310.6, -4778.6, 7307.5, -4779.5, 18.0, 3.5)):
        add_marker_buoy(sc, fx_, fz_, radius=0.22, height=0.52, mat="BuoyOrangeDE")
        yr = math.radians(byaw_)
        bow_x = bx_ + 0.44 * blen_ * math.cos(yr)
        bow_z = bz_ + 0.44 * blen_ * math.sin(yr)
        add_sloped_beam(sc, (fx_, fz_), WATER_Y + 0.22, (bow_x, bow_z), WATER_Y + 0.40, 0.032, 0.032,
                        "MooringRopeDE", 1.3)
    add_marker_buoy(sc, 7301.8, -4784.2, radius=0.34, height=0.80, mat="BuoyOrangeDE")

    # 3) South Bugasee Observation Pier with roofed gazebo lookout at (7149,-4575.5)
    pier_obs = [(7226.0, -4568.0), (7200.0, -4571.5), (7175.0, -4574.8), (7153.0, -4576.0)]
    add_timber_pier(sc, pier_obs, deck_y=DECK_Y, width=2.4, head_len=6.2, head_width=6.8,
                    with_railings=True, rail_sides=("L", "R"), piling_step=4.8)
    add_shore_ramp(sc, (7232.0, -4566.5), (7225.0, -4568.2), deck_y=DECK_Y, width=2.2)
    add_viewing_gazebo(sc, 7149.0, -4575.5, base_y=DECK_Y, radius=2.6, post_h=2.65, roof_h=1.55)

    # 4) Arched South-Bay Timber Footbridge crossing inlet from (7247,-4618) to (7235,-4672)
    fb_s = (7247.0, -4618.0)
    fb_e = (7235.0, -4672.0)
    add_arched_footbridge(sc, fb_s, fb_e, deck_y_start=139.70, deck_y_end=139.55,
                          arch_peak=140.95, width=2.6, n_spans=6)
    add_shore_ramp(sc, (7254.0, -4612.5), (7248.2, -4617.2), deck_y=139.70, width=2.2)
    add_shore_ramp(sc, (7229.5, -4678.0), (7234.5, -4672.2), deck_y=139.55, width=2.2)

    # 5) NEW Cycle 2: Lush wild_shrub_slope reed & willow belts along South/East Bugasee shorelines
    #    SE bay peninsula & east bank: shoreline runs roughly (7224,-4825)->(7218,-4760)->(7228,-4740)
    #    then NE along (7272,-4705)->(7273,-4680)->(7256,-4655)->(7232,-4610)->(7216,-4580)->(7204,-4550)
    add_reed_belt_safe(sc, [(7226.0, -4835.0), (7222.0, -4800.0), (7216.0, -4765.0), (7222.0, -4740.0),
                            (7240.0, -4722.0), (7258.0, -4708.0), (7272.0, -4694.0), (7278.0, -4678.0)],
                       height=1.60, width=1.30, seed=480, block=3, min_y=136.45, max_y=139.4, pad=0.85)
    add_reed_belt_safe(sc, [(7276.0, -4672.0), (7268.0, -4658.0), (7254.0, -4648.0), (7238.0, -4632.0),
                            (7226.0, -4616.0), (7216.0, -4598.0), (7208.0, -4580.0), (7202.0, -4558.0)],
                       height=1.55, width=1.25, seed=485, block=3, min_y=136.45, max_y=139.4, pad=0.85)
    # Inner reed-flank over the water margin for fuller 3D belt
    add_reed_belt_safe(sc, [(7212.0, -4820.0), (7208.0, -4775.0), (7216.0, -4742.0), (7236.0, -4718.0),
                            (7256.0, -4698.0), (7268.0, -4676.0)],
                       height=1.30, width=1.10, seed=490, block=3, min_y=136.45, max_y=138.0, pad=0.85)
    add_reed_belt_safe(sc, [(7260.0, -4652.0), (7244.0, -4636.0), (7228.0, -4610.0), (7212.0, -4578.0)],
                       height=1.28, width=1.08, seed=495, block=3, min_y=136.45, max_y=138.2, pad=0.85)
    # South-west bay shore reeds inside block 3
    add_reed_belt_safe(sc, [(7006.0, -4838.0), (7012.0, -4800.0), (7014.0, -4758.0), (7014.0, -4718.0)],
                       height=1.50, width=1.20, seed=498, block=3, min_y=136.45, max_y=139.4, pad=0.85)

    # 6) Organic hedges along south bay & meadow margins
    add_hedge_safe(sc, [(7230.0, -4480.0), (7238.0, -4486.0)],
                   height=1.10, width=0.85, style="privet_trimmed", seed=386, min_y=138.6, block=3)
    add_hedge_safe(sc, [(7264.0, -4492.0), (7282.0, -4530.0)],
                   height=1.15, width=0.88, style="privet_trimmed", seed=387, min_y=138.6, block=3)
    add_hedge_safe(sc, [(7228.0, -4662.0), (7242.0, -4692.0)],
                   height=1.05, width=0.84, style="privet_trimmed", seed=388, min_y=138.55, block=3)

    # 7) Benches, planters along south bay & observation pier approach
    for bx, bz, yaw in [(7210.0, -4502.0, 195.0), (7220.0, -4536.0, 190.0), (7234.0, -4570.0, 185.0),
                        (7200.0, -4578.0, 330.0), (7160.0, -4580.0, 340.0), (7218.0, -4604.0, 200.0),
                        (7224.0, -4678.0, 30.0)]:
        add_bench_safe(sc, bx, bz, yaw_deg=yaw, block=3, min_y=138.45)
    for px, pz in [(7206.0, -4512.0), (7218.0, -4548.0), (7242.0, -4648.0)]:
        add_planter_safe(sc, px, pz, yaw_deg=rng.uniform(0, 360), block=3, seed=int(px - pz) & 0xFFFF)

    # 7b) Cycle 5: South bay channel nav buoys, floating berth lights, slip cleats,
    #     observation gazebo life-ring station & shoreline boulders/driftwood
    add_channel_buoy(sc, 7128.0, -4552.0, kind="red")
    add_channel_buoy(sc, 7142.0, -4551.0, kind="green")
    for fx, fz, fyaw in ((7124.0, -4504.5, 24.0), (7104.0, -4494.0, 58.0), (7142.5, -4575.5, 82.0)):
        add_floating_berth_light(sc, fx, fz, yaw_deg=fyaw)
    add_pier_cleat(sc, 7127.0, -4499.2, deck_y=DECK_Y, yaw_deg=40.0, with_rope=True)
    add_pier_cleat(sc, 7120.0, -4513.2, deck_y=DECK_Y, yaw_deg=40.0, with_rope=True)
    add_pier_cleat(sc, 7131.6, -4504.4, deck_y=DECK_Y, yaw_deg=40.0, with_rope=True)
    # Lifebuoy station on the south observation pier deck beside the gazebo (7147.6,-4573.2)
    add_life_ring_station(sc, 7147.6, -4573.2, base_y=DECK_Y, yaw_deg=12.0)
    for bi, (bx, bz, bsc, bn) in enumerate((
        (7206.0, -4750.0, 0.76, 2), (7214.0, -4734.0, 0.68, 2), (7236.0, -4712.0, 0.78, 2),
        (7256.0, -4692.0, 0.72, 2), (7214.0, -4650.0, 0.74, 2),
    )):
        add_boulder_cluster(sc, bx, bz, scale=bsc, seed=410 + bi, n_rocks=bn)
    add_driftwood_log(sc, (7220.0, -4737.5), (7225.5, -4735.0), radius=0.16, seed=21)
    add_driftwood_log(sc, (7202.0, -4585.5), (7206.5, -4583.5), radius=0.15, seed=22)

    # 8) Cycle 5: 36 mixed native tree_*_lod1 woodland trees across south parkland & east slope
    for i, (tx, tz, sp, scv) in enumerate(TREES_B3):
        add_tree_safe(sc, tx, tz, species=sp, scale=scv, yaw_deg=rng.uniform(0, 360),
                      block=3, min_y=138.80)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_SOUTH}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_SOUTH}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')}")
    return {
        "scene": sc, "id": GLB_SOUTH,
        "name": "KS-038 Bugasee South Bay, Slip-Pier Boats, Lookout & Footbridge",
        "glb": glb_path, "report": rep, "extra_masks": [dict(BLOCK_MASKS[3])],
    }


# ==============================================================================
# BLOCK 4: East Fuldaaue Hill, Viewpoint Pavilion & Hillside Trail
# ==============================================================================

def build_block_fuldaaue_hill(gt):
    sc = MapScene(GLB_HILL, tiles=TILES, anchor_xz=(7380.0, -4600.0), radius=380.0)
    register_custom_materials(sc)
    rng = random.Random(3804)

    # 1) Hero East Fuldaaue Hill Viewpoint Pavilion at OSM viewpoint (7385.3, -4589.6)
    obs_pt = dry_spot(sc, 7380.0, -4588.0, min_y=148.0, max_y=156.8, pad=1.5, block=4) or (7380.0, -4588.0)
    add_hill_viewpoint_pavilion(sc, obs_pt[0], obs_pt[1])

    # 2) Hillside timber stairway climbing from park road (7332,-4562) up to hill viewpoint
    stair_pts = [(7332.0, -4562.0), (7352.0, -4572.0), (7372.0, -4583.0), (obs_pt[0] - 4.8, obs_pt[1] + 0.8)]
    add_hillside_stairs(sc, stair_pts, width=2.1, n_steps=14)

    # 3) Cycle 2/4: Organic wild_shrub_slope hillside shrub clusters flanking the timber stairs.
    #    Cycle 4: elevation-grounded via `ground_offset=1.0` (shrub clumps lifted from lake
    #    datum into true 145-156 m hillside terrain), plus H01 relocated clear of the lower
    #    terrace bench pad, and 20 additional woodland-edge thickets ringing summit pavilion.
    hill_shrubs = [
        ([(7338.0, -4558.0), (7348.0, -4562.5)], 1.55, 1.25, 1.25),
        ([(7343.0, -4574.5), (7349.0, -4577.0)], 1.65, 1.35, 1.15),
        ([(7354.0, -4560.0), (7364.0, -4566.0)], 1.50, 1.20, 1.35),
        ([(7360.0, -4589.0), (7370.0, -4594.0)], 1.60, 1.30, 1.10),
        ([(7368.0, -4568.0), (7374.0, -4574.0)], 1.45, 1.15, 1.40),
        ([(7332.0, -4572.0), (7340.0, -4580.0)], 1.55, 1.25, 1.20),
        ([(7350.0, -4594.0), (7360.0, -4602.0)], 1.65, 1.35, 1.10),
        ([(7376.0, -4600.0), (7388.0, -4602.0)], 1.50, 1.20, 1.30),
        ([(7394.0, -4576.0), (7402.0, -4582.0)], 1.60, 1.30, 1.15),
        ([(7400.0, -4600.0), (7410.0, -4608.0)], 1.55, 1.25, 1.35),
        ([(7384.0, -4566.0), (7392.0, -4560.0)], 1.45, 1.18, 1.25),
        ([(7414.0, -4590.0), (7422.0, -4598.0)], 1.50, 1.22, 1.40),
        ([(7364.0, -4616.0), (7374.0, -4624.0)], 1.60, 1.30, 1.20),
        ([(7396.0, -4632.0), (7408.0, -4638.0)], 1.55, 1.28, 1.10),
        ([(7342.0, -4598.0), (7350.0, -4610.0)], 1.50, 1.20, 1.35),
        # Cycle 4: 20 dense summit-ring & stairhead woodland-edge thickets
        ([(7375.8, -4596.0), (7381.0, -4596.2)], 1.62, 1.34, 1.10),
        ([(7386.0, -4596.2), (7391.5, -4593.5)], 1.68, 1.38, 1.10),
        ([(7392.5, -4589.0), (7392.5, -4583.5)], 1.60, 1.30, 1.10),
        ([(7389.0, -4580.5), (7384.2, -4578.8)], 1.64, 1.34, 1.10),
        ([(7377.5, -4580.8), (7375.5, -4578.0)], 1.55, 1.22, 1.10),
        ([(7385.5, -4574.2), (7391.0, -4575.5)], 1.58, 1.26, 1.10),
        ([(7397.0, -4579.5), (7402.0, -4584.0)], 1.60, 1.28, 1.10),
        ([(7399.0, -4593.0), (7403.5, -4598.0)], 1.66, 1.36, 1.10),
        ([(7391.0, -4602.5), (7395.0, -4607.0)], 1.58, 1.28, 1.10),
        ([(7380.5, -4604.0), (7385.0, -4608.0)], 1.64, 1.32, 1.10),
        ([(7369.5, -4601.0), (7372.5, -4606.0)], 1.60, 1.26, 1.10),
        ([(7364.0, -4592.0), (7365.5, -4597.5)], 1.55, 1.24, 1.10),
        ([(7374.5, -4568.0), (7380.5, -4569.5)], 1.54, 1.26, 1.40),
        ([(7382.0, -4567.8), (7388.5, -4567.5)], 1.52, 1.24, 1.40),
        ([(7390.0, -4567.5), (7396.0, -4569.0)], 1.56, 1.26, 1.40),
        ([(7403.5, -4573.0), (7408.0, -4578.0)], 1.58, 1.28, 1.15),
        ([(7411.0, -4584.5), (7414.0, -4590.5)], 1.60, 1.30, 1.15),
        ([(7408.0, -4601.0), (7413.5, -4606.5)], 1.56, 1.26, 1.35),
        ([(7347.5, -4589.5), (7352.5, -4593.0)], 1.52, 1.22, 1.20),
        ([(7354.0, -4604.0), (7359.0, -4607.5)], 1.58, 1.28, 1.10),
    ]
    for si, (pts, sh, sw, miny) in enumerate(hill_shrubs):
        add_reed_belt_safe(sc, pts, height=sh, width=sw, style="wild_shrub_slope", seed=520 + si,
                           block=4, min_y=miny, max_y=155.75, pad=0.8, seg_step=1.55,
                           lower_row=True, ground_offset=1.0)

    # 3b) Cycle 4: Trailside park-map & interpretive signboard at lower hill stair landing
    #     (dry gentle slope 145.0-145.2 m, 5.6 m NW of timber stairway, facing arriving hikers)
    add_hill_map_board(sc, 7328.8, -4558.0, yaw_deg=63.3)

    # 4) NEW Cycle 2: Lower terrace viewing bench mid-slope beside the stairway
    #    Choose flat-ish terrace spot facing west toward Bugasee, south of stairs at ~ (7352,-4580) y~150.7
    lt_pt = add_lower_terrace_bench(sc, 7351.0, -4582.0, yaw_deg=250.0, block=4)
    if lt_pt is None:
        lt_pt = add_lower_terrace_bench(sc, 7345.0, -4572.0, yaw_deg=245.0, block=4)

    # 5) Park benches & bollards
    for bx, bz, yaw in [(obs_pt[0] - 5.6, obs_pt[1] - 2.4, 85.0), (7320.0, -4576.0, 110.0),
                        (7404.0, -4624.0, 250.0)]:
        add_bench_safe(sc, bx, bz, yaw_deg=yaw, block=4, min_y=139.0)
    for bx, bz in [(7336.0, -4556.0), (7400.0, -4560.0), (7416.0, -4612.0)]:
        add_bollard_safe(sc, bx, bz, block=4, style="drop_post")

    # 5b) Cycle 5: Real-world Bugasee SE Sandstrand & DLRG / Strandbar hero complex
    add_beach_accent_bundle(sc)

    # 6) Cycle 5: 92 mixed native tree_*_lod1 woodland/parkland canopy trees across east hill & SE park
    for i, (tx, tz, sp, scv) in enumerate(TREES_B4):
        add_tree_safe(sc, tx, tz, species=sp, scale=scv, yaw_deg=rng.uniform(0, 360),
                      block=4, min_y=138.75, max_y=156.8)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_HILL}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_HILL}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')}")
    return {
        "scene": sc, "id": GLB_HILL,
        "name": "KS-038 East Fuldaaue Hill Viewpoint, Bugasee SE Sandstrand, DLRG & Strandbar",
        "glb": glb_path, "report": rep, "extra_masks": [dict(BLOCK_MASKS[4])],
    }


# ==============================================================================
# BLOCK 5: Fuldaseen Stops, Park Furniture & Fuldaaue South-West
# ==============================================================================

def build_block_fuldaaue_stops(gt):
    sc = MapScene(GLB_STOPS, tiles=TILES, anchor_xz=(7315.0, -4350.0), radius=240.0)
    register_custom_materials(sc)
    rng = random.Random(3805)

    # 1) Matched LoD2/OSM buildings in Block 5 (Fuldaseen toilets pavilion idx 18, yard shed idx 35)
    blds = [(idx, b) for idx, b in enumerate(gt["buildings"]) if block_of(b["cx"], b["cz"]) == 5]
    for idx, b in blds:
        area = float(b.get("area_m2") or 0.0)
        h = float(b.get("height_m") or 6.0)
        if idx == 18:
            add_kbk_bld(sc, b, gt["bbox"], idx, height_override=3.8,
                        wall_mat="plaster_cream_de", roof="flat", roof_mat="roof_metal_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)
        elif area < 8.0:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)
        else:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_warm_de" if idx % 2 == 0 else "plaster_cream_de",
                        roof="gable", roof_mat="roof_slate_de" if idx % 2 == 0 else "roof_clay_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)

    # 2) Fuldaseen NVV Bus Stops (OSM: 7322.84,-4395.36 and 7297.99,-4351.94)
    stops = [
        (7322.84, -4395.36, 120.0),
        (7297.99, -4351.94, 115.0),
    ]
    for si, (sx, sz, syaw) in enumerate(stops):
        pt = dry_spot(sc, sx, sz, min_y=140.0, max_y=146.5, pad=0.55, max_r=6.0, block=5)
        if pt is not None:
            furniture_de.add_nvv_stop_pylon(sc, pos_xz=pt, yaw=syaw, base_y=None, with_timetable=True, with_bin=True)
        pt_sign = dry_spot(sc, sx + 2.0, sz + 2.4, min_y=140.0, max_y=146.5, pad=0.35, max_r=5.0, block=5)
        if pt_sign is not None:
            sc.add_stvo_sign(pt_sign, yaw=syaw, code="H", height=2.3)
        add_bench_safe(sc, sx - 2.6, sz + 1.8, yaw_deg=syaw, block=5, min_y=140.0)
        # Road-parallel waiting apron, NVV glass bus shelter, bike rack, waste bin & trail bollard
        # Cycle 4: apron yaw aligned parallel to curbside (Stop0 96 deg, Stop1 114 deg around
        #           7308.2,-4350.2), and shelter open front faces the roadway (180 - yaw).
        apron_yaw = 96.0 if si == 0 else 114.0
        if si == 0:
            apron_xy = (7327.24, -4394.40)
        else:
            apron_xy = (7308.20, -4350.20)
        apron_res = add_waiting_apron(sc, apron_xy[0], apron_xy[1], apron_yaw,
                                      width=2.8, length=4.8, block=5, with_tactile=True)
        # Cycle 4: NVV dark-burgundy & glass bus shelter centered on waiting apron
        shelter_base_y = apron_res[1] if apron_res is not None else None
        if apron_res is not None and apron_res[0] is not None:
            ax_s, az_s = apron_res[0]
            furniture_de.add_baunatal_bus_shelter(
                sc, pos_xz=(ax_s, az_s), yaw=180.0 - apron_yaw, base_y=shelter_base_y,
                bays=2, with_vitrine=True, with_bin=True)
        # Cycle 3/4: timetable vitrine near waiting apron (verified dry, clear of asphalt)
        if si == 0:
            add_timetable_vitrine(sc, 7330.8, -4397.2, yaw_deg=syaw)
        else:
            add_timetable_vitrine(sc, 7305.0, -4346.6, yaw_deg=syaw)
        if si == 0:
            br_cand = (7326.44, -4398.36)
        else:
            br_cand = (7311.0, -4347.0)
        br_pt = dry_spot(sc, br_cand[0], br_cand[1], min_y=140.0, pad=1.15, block=5)
        if br_pt is not None:
            add_bike_rack(sc, br_pt[0], br_pt[1], yaw_deg=syaw, loops=4, spacing=0.70)
        wb_pt = dry_spot(sc, sx + 1.4, sz - 2.0, min_y=140.0, pad=0.65, block=5)
        if wb_pt is not None:
            add_waste_bin(sc, wb_pt[0], wb_pt[1], yaw_deg=syaw)
        add_trail_marker(sc, sx - 3.4, sz - 0.6, yaw_deg=syaw, height=1.10, block=5)

    # 3) Park benches, recycling bank & lamp rows
    for bx, bz, yaw in [(7260.0, -4370.0, 300.0), (7252.0, -4332.0, 280.0)]:
        add_bench_safe(sc, bx, bz, yaw_deg=yaw, block=5, min_y=139.0)
    rec_pt = dry_spot(sc, 7330.0, -4258.0, min_y=140.0, pad=1.2, max_r=8.0, block=5)
    if rec_pt is not None:
        furniture_de.add_glass_recycling_bank(sc, pos_xz=rec_pt, yaw=15.0, base_y=None)

    lamp_pts_1 = []
    for x, z in [(7276.0, -4386.0), (7288.0, -4350.0), (7296.0, -4318.0)]:
        pt = dry_spot(sc, x, z, min_y=140.0, pad=0.6, block=5)
        if pt:
            lamp_pts_1.append(pt)
    if len(lamp_pts_1) >= 2:
        sc.add_lamp_row(lamp_pts_1, spacing=26.0, style="de_galv_led", min_dedup_m=12.0, height=5.6)

    lamp_pts_2 = []
    for x, z in [(7320.0, -4364.0), (7304.0, -4324.0)]:
        pt = dry_spot(sc, x, z, min_y=140.5, pad=0.6, block=5)
        if pt:
            lamp_pts_2.append(pt)
    if len(lamp_pts_2) >= 2:
        sc.add_lamp_row(lamp_pts_2, spacing=28.0, style="de_galv_led", min_dedup_m=12.0, height=6.2)

    # 4) Park hedge fragment on Fuldaseen border
    add_hedge_safe(sc, [(7222.0, -4344.0), (7246.0, -4336.0)],
                   height=1.15, width=0.88, style="privet_trimmed", seed=390, min_y=140.0, block=5)

    # 4b) Cycle 5: Extra park benches, planters, waste bin & trail markers around Fuldaseen park edge
    for bx, bz, byaw in ((7256.0, -4400.0, 150.0), (7322.0, -4310.0, 120.0), (7358.0, -4308.0, 95.0)):
        add_bench_safe(sc, bx, bz, yaw_deg=byaw, block=5, min_y=140.0)
    for px, pz in ((7262.0, -4388.0), (7296.0, -4310.0), (7338.0, -4302.0)):
        add_planter_safe(sc, px, pz, yaw_deg=rng.uniform(0, 360), block=5, seed=int(px - pz) & 0xFFFF)
    add_waste_bin(sc, 7306.0, -4372.0, yaw_deg=100.0)
    add_trail_marker(sc, 7274.0, -4344.0, yaw_deg=30.0, height=1.12, block=5)
    add_trail_marker(sc, 7316.0, -4300.0, yaw_deg=20.0, height=1.12, block=5)

    # 5) Cycle 5: 35 mixed native tree_*_lod1 woodland/park street trees in Block 5
    for i, (tx, tz, sp, scv) in enumerate(TREES_B5):
        if block_of(tx, tz) != 5:
            continue
        add_tree_safe(sc, tx, tz, species=sp, scale=scv, yaw_deg=rng.uniform(0, 360),
                      block=5, min_y=139.45, max_y=156.8)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_STOPS}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_STOPS}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')}")
    return {
        "scene": sc, "id": GLB_STOPS,
        "name": "KS-038 Fuldaseen NVV Stops, Waiting Aprons, Bike Racks & Park",
        "glb": glb_path, "report": rep, "extra_masks": [dict(BLOCK_MASKS[5])],
    }


# ==============================================================================
# BLOCK 6: NE Waldau Industrial Halls (POLYMA Werk 2 etc.)
# ==============================================================================

def build_block_waldau_industry(gt):
    sc = MapScene(GLB_WALDAU, tiles=TILES, anchor_xz=(7430.0, -4310.0), radius=240.0)
    register_custom_materials(sc)
    rng = random.Random(3806)

    # 1) Matched LoD2/OSM industrial/commercial halls & sheds in Block 6
    blds = [(idx, b) for idx, b in enumerate(gt["buildings"]) if block_of(b["cx"], b["cz"]) == 6]
    hall_meta = {
        5: ("brick_sand_de", "MetalCladBlueGreyDE", 0),
        38: ("MetalCladLightDE", "MetalCladBlueGreyDE", 0),
        37: ("brick_red_de", "MetalCladLightDE", 0),
        3: ("MetalCladBlueGreyDE", "MetalCladLightDE", 0),
        12: ("brick_sand_de", "MetalCladBlueGreyDE", 0),
    }
    for idx, b in blds:
        name = (b.get("name") or "")
        area = float(b.get("area_m2") or 0.0)
        h = float(b.get("height_m") or 6.0)
        if idx in hall_meta:
            base_wall, clad_mat, dock_side = hall_meta[idx]
            bh = add_kbk_bld(sc, b, gt["bbox"], idx,
                             wall_mat=base_wall, roof="gable", roof_mat="roof_metal_de",
                             win_style="ribbon", with_shopfront=False, with_balconies=False)
            try:
                add_hall_upgrades(sc, b, gt["bbox"], idx, bh, cladding_mat=clad_mat, dock_side=dock_side)
            except Exception as ex:
                print(f"[WARN] hall upgrade idx {idx}: {ex}")
            # Cycle 3: rooftop HVAC/vent stacks on hall roofs
            try:
                add_waldau_rooftop_hvac(sc, b, gt["bbox"], idx, bh, variant=idx)
            except Exception as ex:
                print(f"[WARN] hall HVAC idx {idx}: {ex}")
        elif "POLYMA" in name or area > 180.0:
            bh = add_kbk_bld(sc, b, gt["bbox"], idx,
                             wall_mat="MetalCladBlueGreyDE", roof="gable", roof_mat="roof_metal_de",
                             win_style="ribbon", with_shopfront=False, with_balconies=False)
            try:
                add_hall_upgrades(sc, b, gt["bbox"], idx, bh, cladding_mat="MetalCladLightDE", dock_side=0)
            except Exception as ex:
                print(f"[WARN] hall upgrade idx {idx}: {ex}")
        elif area < 8.0:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_grey_de", roof="flat", roof_mat="roof_metal_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)
        elif area > 100.0:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="brick_red_de", roof="gable", roof_mat="roof_metal_de",
                        win_style="ribbon", with_shopfront=False, with_balconies=False)
        else:
            add_kbk_bld(sc, b, gt["bbox"], idx,
                        wall_mat="plaster_warm_de" if idx % 2 == 0 else "plaster_cream_de",
                        roof="gable", roof_mat="roof_slate_de" if idx % 2 == 0 else "roof_clay_de",
                        win_style="casement_de", with_shopfront=False, with_balconies=False)

    # 2) Cycle 3: Industrial yard shipping containers, pallet stacks & wrapped goods clutter
    #    All positions verified dry, clear of asphalt pad>=0.8 m, clear of building OBBs & mutually disjoint
    add_shipping_container(sc, 7380.0, -4395.0, 48.0, mat="ContainerBlueDE")
    add_shipping_container(sc, 7414.0, -4344.0, 28.0, mat="ContainerRustDE")
    add_shipping_container(sc, 7450.0, -4299.0, 30.0, mat="ContainerGreenDE")
    add_shipping_container(sc, 7462.0, -4353.0, 25.0, mat="ContainerOchreDE")
    add_pallet_stack(sc, 7422.4, -4348.2, 30.0, layers=3, wrap_mat="SailCreamDE")
    add_pallet_stack(sc, 7427.0, -4345.4, 30.0, layers=2, wrap_mat=None)
    add_pallet_stack(sc, 7455.2, -4294.2, 30.0, layers=3, wrap_mat="MetalCladBlueGreyDE")
    add_pallet_stack(sc, 7456.8, -4293.0, 30.0, layers=2, wrap_mat=None)
    add_pallet_stack(sc, 7466.4, -4357.8, 30.0, layers=3, wrap_mat="SailCreamDE")
    add_pallet_stack(sc, 7468.0, -4356.6, 30.0, layers=2, wrap_mat=None)

    # 2b) Cycle 4: Industrial yard painted parking bays, hatched pedestrian corridors & yard lamps
    #     All zones verified dry (< 0.12 m slope), asphalt-free, clear of containers/pallets/buildings.
    add_yard_bay_zone(sc, 7371.0, -4393.5, 48.0, bays=2, bay_w=2.5, bay_d=4.6, hatch_side="-u")
    add_yard_bay_zone(sc, 7385.0, -4403.5, 48.0, bays=2, bay_w=2.5, bay_d=4.6, hatch_side="-u")
    add_yard_bay_zone(sc, 7405.6, -4338.2, 28.0, bays=2, bay_w=2.4, bay_d=4.6, hatch_side="-u")
    add_yard_bay_zone(sc, 7463.0, -4309.2, 30.0, bays=3, bay_w=2.4, bay_d=4.4, hatch_side="+u")
    # Blue/white hatched pedestrian safety corridors between yard clusters
    add_yard_hatch_corridor(sc, (7405.6, -4334.0), (7414.0, -4331.5), width=0.9)
    add_yard_hatch_corridor(sc, (7440.0, -4312.0), (7460.0, -4306.0), width=0.9)
    # 6 galvanized LED yard lamp posts (grounded, clear of asphalt pads & zones)
    for lx, lz in ((7374.0, -4388.0), (7400.0, -4352.0), (7420.0, -4350.0),
                   (7444.0, -4308.0), (7468.0, -4306.0), (7452.0, -4362.0)):
        sc.add_lamp_row([(lx, lz)], spacing=12.0, style="de_galv_led", min_dedup_m=12.0, height=7.2)

    # 3) Cycle 2: Industrial yard boundary hedges around NE Waldau halls
    add_hedge_safe(sc, [(7424.0, -4262.0), (7456.0, -4262.0), (7460.0, -4272.0)],
                   height=1.30, width=0.95, style="privet_trimmed", seed=392, min_y=141.0, block=6)
    add_hedge_safe(sc, [(7474.0, -4308.0), (7492.0, -4310.0)],
                   height=1.35, width=1.00, style="privet_trimmed", seed=393, min_y=141.0, block=6)
    add_hedge_safe(sc, [(7442.0, -4298.0), (7436.0, -4302.0)],
                   height=1.20, width=0.90, style="privet_trimmed", seed=394, min_y=141.0, block=6)

    # 3) Cycle 5: 14 mixed native tree_*_lod1 trees on Waldau industrial edge (dry)
    for i, (tx, tz, sp, scv) in enumerate(TREES_B6):
        if block_of(tx, tz) != 6:
            continue
        add_tree_safe(sc, tx, tz, species=sp, scale=scv, yaw_deg=rng.uniform(0, 360),
                      block=6, min_y=140.30, max_y=156.8)

    glb_path = os.path.join(LANDMARKS_DIR, f"{GLB_WALDAU}.glb")
    ok, rep = sc.build_and_verify(glb_path, max_mib=2.20, raise_on_fail=False)
    print(f"[{GLB_WALDAU}] ok={ok} size={rep.get('size_mib')} tris={rep.get('tris')} "
          f"road_hits={rep.get('road_hits')} lev={rep.get('max_levitation')} errs={rep.get('errors')}")
    return {
        "scene": sc, "id": GLB_WALDAU,
        "name": "KS-038 NE Waldau Industrial Halls (POLYMA Werk 2, Roof Monitors, Docks)",
        "glb": glb_path, "report": rep, "extra_masks": [dict(BLOCK_MASKS[6])],
    }


# ==============================================================================
# Main
# ==============================================================================

def _apply_clear_trees():
    """Cycle 6: attach engine `clearTrees` suppression boxes to the registered KS-038 landmark entries
    so stock FSB ambient OSM trees do not sprout on the Sandstrand beach, inside the Strandbar terrace,
    or out in the open Bugasee water basin. Uses the sanctioned ksh.register_sector_entries() upsert."""
    try:
        with open(ksh.LANDMARKS_JSON, "r", encoding="utf-8") as f:
            lm = json.load(f)
        ents = [b for b in lm.get("buildings", []) if b.get("sectorId") == SECTOR_ID]
        if not ents:
            print("[KS-038] WARN: no KS-038 entries for clearTrees patch")
            return

        def _box(wx, wz, hx=5.5, hz=5.5):
            return {"minX": round(wx - hx, 1), "maxX": round(wx + hx, 1),
                    "minZ": round(wz - hz, 1), "maxZ": round(wz + hz, 1)}

        # Stock FSB trees confirmed via decoded treeXZ/treeHK sections on the 4 tiles:
        # 8 cove trees sitting on the beach sand / terrace deck + 14 trees standing in open lake water
        clear_map = {
            "ks038_fuldaaue_hill": [
                {"minX": 7374.0, "maxX": 7446.0, "minZ": -4846.0, "maxZ": -4746.0},  # SE Sandstrand + Strandbar cove
                {"minX": 7421.0, "maxX": 7436.0, "minZ": -4802.0, "maxZ": -4788.0},  # Strandbar kiosk & terrace core
                _box(7334.3, -4728.3, 5.0, 5.0),  # open-water stock tree at SW tip of cove
            ],
            "ks038_bugasee_north_shore": [
                _box(6657.2, -4793.7), _box(6690.6, -4652.0), _box(6725.4, -4626.2),
                _box(6866.9, -4646.1), _box(6860.4, -4494.1), _box(6853.4, -4461.7),
                _box(6966.0, -4685.3), _box(6970.1, -4634.9),
                # Cycle 7: extra B1 lake-edge / NW pier water-margin stock trees
                _box(6686.0, -4287.3), _box(6721.7, -4587.7),
                _box(6798.7, -4642.8), _box(6799.4, -4644.1), _box(6804.7, -4720.8, 5.0, 5.0),
            ],
            "ks038_bugasee_south_bay": [
                _box(7009.4, -4788.9), _box(7033.7, -4494.8, 6.0, 6.0), _box(7034.2, -4533.0),
                _box(7054.1, -4581.0), _box(7058.5, -4593.7), _box(7075.7, -4615.0),
                _box(7083.6, -4576.0), _box(7087.6, -4518.2),
                _box(7227.1, -4847.0), _box(7240.6, -4801.4), _box(7251.1, -4830.1), _box(7251.9, -4839.4),
                # Cycle 8: lone remaining stock tree on open lake water at SW bay margin (gy 136.77)
                _box(7198.9, -4591.1, 5.0, 5.0),
            ],
        }
        for e in ents:
            eid = str(e.get("id", ""))
            if eid in clear_map:
                e["clearTrees"] = clear_map[eid]
        res = ksh.register_sector_entries(SECTOR_ID, ents, supersedes=[])
        print("[KS-038] clearTrees patched:", {k: len(v) for k, v in clear_map.items()},
              "total =", res.get("total_buildings"), "sacred_tha =", res.get("sacred_tha_intact"))
    except Exception as exc:
        print("[KS-038] clearTrees patch failed:", exc)


def main():
    os.makedirs(LANDMARKS_DIR, exist_ok=True)
    # Cycle 6: build KS-038-local compact 256px texture cache (frees substantial GLB texture budget,
    # provides rippled warm/damp/wet sand PBR, gravel, swash foam mask and sky-reflective THA7 glass)
    _prepare_ks038_tex_cache()
    gt = kbk.load_sector_gt(SECTOR_ID)
    specs = []
    for builder in (build_block_north_shore, build_block_seglerheim_hero, build_block_south_bay,
                    build_block_fuldaaue_hill, build_block_fuldaaue_stops, build_block_waldau_industry):
        spec = builder(gt)
        if not spec["report"].get("ok", False):
            print(f"[WARN] {spec['id']} verification issues: {spec['report'].get('errors')}")
        specs.append(spec)

    res = kbk.register_sector_scenes(SECTOR_ID, specs, supersedes=SUPERSEDES)
    print("Registered sector scenes:", json.dumps({
        k: (len(v) if isinstance(v, list) else v)
        for k, v in res.items() if k in ("entries", "glbs", "total_masks", "landmarks_json")
    }))
    _apply_clear_trees()

    summary_path = os.path.join(BUILD_DIR, "cycle15_build_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump({
            "sector_id": SECTOR_ID,
            "cycle": 15,
            "specs": [{
                "id": s["id"],
                "glb": s["glb"],
                "ok": s["report"].get("ok"),
                "size_mib": s["report"].get("size_mib"),
                "verts": s["report"].get("verts"),
                "tris": s["report"].get("tris"),
                "road_hits": s["report"].get("road_hits"),
                "max_levitation": s["report"].get("max_levitation"),
                "wheel_sink": s["report"].get("wheel_sink"),
                "errors": s["report"].get("errors"),
                "tree_instances": len(s["report"].get("tree_instances") or s["scene"].tree_instances or []),
            } for s in specs],
        }, f, indent=2)
    print("Saved summary:", summary_path)


if __name__ == "__main__":
    main()
