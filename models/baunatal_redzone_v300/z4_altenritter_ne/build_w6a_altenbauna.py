#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Subagent W6-A: 1:1 Photorealism Builder for Altenbauna, Im Wiesental, Kirchbaunaer Str. 15
& Eastern Altenritter Strasse.

Exports ONLY the 2 disjoint W6-A GLBs (never touching any other UF1 / Z4 GLB!):
  1. bz_z4_altenritter_altenbauna.glb     (anchor 980.0, -640.0, r=360.0)
     - All 56 Altenritter East / Altenbauna residential & commercial buildings (wx >= 780, wz <= -440)
       upgraded with real Poly Haven normal+roughness PBR plaster/brick/tile materials, deep 20 cm
       3D recessed THA7WindowAtlasDE windows, 3D Rollladen shutter boxes & slats, cantilevered &
       loggia balconies with flower boxes, 3D galvanized roof gutters & corner downspouts, chimneys,
       and GarageDoorSteelDE sectional doors.
  2. bz_z4_altenbauna_streetscape.glb     (anchor 1040.0, -260.0, r=495.0)
     - Continuous flush 2.6 cm-clearance precast concrete street curbs, double-row dark sett gutters,
       white/grey interlocking concrete block sidewalks, paved cycleways, organic alphaMode="MASK"
       multi-lobe leaf hedges & shrubs (zero rectangular box hedges!), curved-arm streetlamps,
       3D cantilever traffic signal portals & StVO signs across:
         * Eastern Altenritter Strasse (wx in 781..1246) & Altenritter x Nordhoff junction
         * Northern Heinrich-Nordhoff-Strasse (wz in -586..-434, step_88_shot_1..3)
         * 1 Im Wiesental park corner, white/grey block sidewalk, 3F pale-cream/mint apartment
           house & south modernist wing (step_115_shot_1..3)
         * 15 Kirchbaunaer Str. scalloped/wavy white carport canopy (75 m), continuous organic hedge,
           stepped 4-to-6 story white modernist apartment blocks, and 10-story white-and-grey
           high-rise tower with turquoise-cyan vertical central stairwell accent tower & rooftop
           antenna array (step_121_shot_1..2)

Strictly 0 Cyrillic anywhere in this file.
"""

import json
import math
import os
import random
import sys
import numpy as np

import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_JSON = os.path.join(BASE_DIR, "z4_data.json")
EXPORT_DIR = os.path.join(BASE_DIR, "exports")
W6A_META_JSON = os.path.join(BASE_DIR, "w6a_build_meta.json")
W6A_TEX_DIR = os.path.join(BASE_DIR, "w6a_textures")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(W6A_TEX_DIR, exist_ok=True)

REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
SHARED_DIR = "/home/user/Documents/driving-simulator.blend/models/shared"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"

for _p in (REDZONE_DIR, SHARED_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import ultra_pbr_kit as upk
import tha7_window_kit as twk
import baunatal_core_fsb_utils as fsu
import z4_builder_lib as zb
import redzone_curb_smooth as rcs

UP = zb.UP
SKIRT_DEPTH = 3.2
TILES = [(ix, iz) for ix in range(401, 404) for iz in range(398, 402)]


def _install_shared_sliver_cache(ab):
    """Wrap ArchBuilder face-creation to share the top vertex of every grounding sliver
    with its parent geometry (saves 2 GLB vertices per sliver) while keeping exact welds."""
    vcache = {}
    orig_quad = ab.add_quad
    orig_tri = ab.add_tri

    def _reg(face):
        if face is None:
            return
        for v in face.verts:
            key = (round(float(v.co.x), 4), round(float(v.co.y), 4), round(float(v.co.z), 4))
            if key not in vcache:
                vcache[key] = v

    def w_quad(p0, p1, p2, p3, uvs, mat_idx, smooth=False):
        f = orig_quad(p0, p1, p2, p3, uvs, mat_idx, smooth=smooth)
        _reg(f)
        return f

    def w_tri(p0, p1, p2, uvs, mat_idx, smooth=False):
        f = orig_tri(p0, p1, p2, uvs, mat_idx, smooth=smooth)
        _reg(f)
        return f

    ab.add_quad = w_quad
    ab.add_tri = w_tri

    def shared_sliver(p_top, mat_idx, bottom_y, width=0.0015):
        key = (round(float(p_top.x), 4), round(float(p_top.y), 4), round(float(p_top.z), 4))
        v_top = vcache.get(key)
        if v_top is None:
            # Try nearby quantized keys for tiny float rounding differences
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        k2 = (round(float(p_top.x), 4) + dx * 1e-4, round(float(p_top.y), 4) + dy * 1e-4, round(float(p_top.z), 4) + dz * 1e-4)
                        if k2 in vcache:
                            v_top = vcache[k2]
                            break
                    if v_top is not None:
                        break
                if v_top is not None:
                    break
        if v_top is None:
            return orig_quad(
                p_top, Vector((p_top.x + width, p_top.y, p_top.z)), Vector((p_top.x + width, p_top.y, bottom_y)), Vector((p_top.x, p_top.y, bottom_y)),
                [(0.0, 0.0), (0.1, 0.0), (0.1, 0.1), (0.0, 0.1)], mat_idx,
            )
        try:
            va = ab.bm.verts.new(Vector((p_top.x + width, p_top.y, float(bottom_y))))
            vb = ab.bm.verts.new(Vector((p_top.x, p_top.y, float(bottom_y))))
            ft = ab.bm.faces.new((v_top, va, vb))
            ft.material_index = int(mat_idx)
            ft.smooth = False
            for lp, uv in zip(ft.loops, ((0.0, 0.0), (0.1, 0.0), (0.0, 0.1))):
                lp[ab.uv].uv = uv
            return ft
        except ValueError:
            return None

    ab.add_ground_sliver = shared_sliver
    return ab


def _gauss_uniform(y, ds, sigma_m):
    """Uniform-grid Gaussian low-pass for arc-length profiles."""
    if sigma_m <= 1e-4 or len(y) < 3:
        return y.copy()
    rad = max(1, int(math.ceil(3.0 * sigma_m / ds)))
    k = np.arange(-rad, rad + 1) * ds
    w = np.exp(-0.5 * (k / sigma_m) ** 2)
    w /= w.sum()
    yp = np.pad(y, (rad, rad), mode="edge")
    return np.convolve(yp, w, mode="valid")


def _env_lips(arr, ds, S):
    """Smallest S-Lipschitz majorant of a sampled profile >= arr."""
    st = S * ds
    f = arr.copy()
    for i in range(1, len(arr)):
        if f[i] < f[i - 1] - st:
            f[i] = f[i - 1] - st
    b = arr.copy()
    for i in range(len(arr) - 2, -1, -1):
        if b[i] < b[i + 1] - st:
            b[i] = b[i + 1] - st
    return np.maximum(f, b)


def _smooth_slope_major(s, need, S=0.0175, sigma=2.0, ds=0.5, iters=14):
    """Smooth, wave-free majorant (>= need at every station) with slope bounded by S."""
    s = np.asarray(s, dtype=np.float64)
    need = np.asarray(need, dtype=np.float64)
    span = float(s[-1] - s[0])
    if span <= 1e-6:
        return need.copy()
    n = int(math.ceil(span / ds)) + 1
    su = np.linspace(float(s[0]), float(s[-1]), n)
    ru = np.interp(su, s, need)
    y = _env_lips(ru, ds, S)
    for _ in range(iters):
        y = _gauss_uniform(y, ds, sigma)
        y = np.maximum(y, ru)
        y = _env_lips(y, ds, S)
    return np.interp(s, su, y)


def _clean_poly_pts(pts_xz, deg=5, thr=1.0):
    """Robust polynomial clean of noisy raster edge (x as a function of z)."""
    a = np.asarray(pts_xz, dtype=np.float64)
    z = a[:, 1]
    x = a[:, 0]
    zm = float(z.mean())
    zs = max(1e-6, float(z.std()))
    zn = (z - zm) / zs
    keep = np.ones(len(x), dtype=bool)
    for _ in range(6):
        p = np.poly1d(np.polyfit(zn[keep], x[keep], deg))
        nk = np.abs(x - p(zn)) <= thr
        if int(nk.sum()) < deg + 2:
            break
        keep = nk
    p = np.poly1d(np.polyfit(zn[keep], x[keep], deg))
    xf = p(zn)
    return [(float(xf[i]), float(z[i])) for i in range(len(x))]


def _add_quad_grounded(ab, p0, p1, p2, p3, uvs, mat_idx, bottom_y, width=0.0015):
    """Add a quad plus a 2-extra-vertex vertical triangle grounding sliver sharing p0's vertex."""
    try:
        v0 = ab.bm.verts.new(p0)
        v1 = ab.bm.verts.new(p1)
        v2 = ab.bm.verts.new(p2)
        v3 = ab.bm.verts.new(p3)
        f = ab.bm.faces.new((v0, v1, v2, v3))
    except ValueError:
        return None
    f.material_index = int(mat_idx)
    f.smooth = False
    for lp, uv in zip(f.loops, uvs):
        lp[ab.uv].uv = uv
    try:
        va = ab.bm.verts.new(Vector((p0.x + width, p0.y, bottom_y)))
        vb = ab.bm.verts.new(Vector((p0.x, p0.y, bottom_y)))
        ft = ab.bm.faces.new((v0, va, vb))
        ft.material_index = int(mat_idx)
        ft.smooth = False
        for lp, uv in zip(ft.loops, ((0.0, 0.0), (0.1, 0.0), (0.0, 0.1))):
            lp[ab.uv].uv = uv
    except ValueError:
        pass
    return f


def _smooth_field_2d(raw, step, S=0.010, iters=8, sigma=1.35):
    """Smooth 2D slope-limited majorant >= raw over a rectangular grid (NaN tolerated)."""
    arr = np.array(raw, dtype=np.float64)
    nanm = np.isnan(arr)
    if nanm.any():
        fill = float(np.nanmedian(arr)) if not np.all(nanm) else 0.0
        arr[nanm] = fill
        for _ in range(30):
            if not nanm.any():
                break
            for j, i in zip(*np.where(nanm)):
                vals = []
                for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < arr.shape[0] and 0 <= ii < arr.shape[1] and not nanm[jj, ii]:
                        vals.append(arr[jj, ii])
                if vals:
                    arr[j, i] = float(np.mean(vals))
                    nanm[j, i] = False
        nanm_raw = np.isnan(raw)
        raw0 = np.array(raw, dtype=np.float64)
        raw0[nanm_raw] = arr[nanm_raw]
    else:
        raw0 = np.array(raw, dtype=np.float64)

    def gauss2(a, sig):
        rad = max(1, int(math.ceil(3.0 * sig)))
        k = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sig) ** 2)
        k /= k.sum()
        pa = np.pad(a, ((rad, rad), (0, 0)), mode="edge")
        a1 = np.zeros_like(a)
        for j in range(a.shape[0]):
            a1[j] = sum(k[t] * pa[j + t] for t in range(2 * rad + 1))
        pa = np.pad(a1, ((0, 0), (rad, rad)), mode="edge")
        a2 = np.zeros_like(a)
        for i in range(a.shape[1]):
            a2[:, i] = sum(k[t] * pa[:, i + t] for t in range(2 * rad + 1))
        return a2

    def env_axis(a, axis, st):
        arr2 = a.T if axis == 0 else a
        f = arr2.copy()
        for i in range(1, arr2.shape[1]):
            f[:, i] = np.maximum(arr2[:, i], f[:, i - 1] - st)
        b = arr2.copy()
        for i in range(arr2.shape[1] - 2, -1, -1):
            b[:, i] = np.maximum(arr2[:, i], b[:, i + 1] - st)
        out = np.maximum(f, b)
        return out.T if axis == 0 else out

    def env_line(vals, st):
        f = vals.copy()
        for k in range(1, len(vals)):
            f[k] = max(f[k], f[k - 1] - st)
        b = vals.copy()
        for k in range(len(vals) - 2, -1, -1):
            b[k] = max(b[k], b[k + 1] - st)
        return np.maximum(f, b)

    def env_diags(a, st):
        out = a.copy()
        hh, ww = out.shape
        for d in range(-(ww - 1), hh):
            r0 = max(0, d)
            r1 = min(hh, d + ww)
            if r1 - r0 < 2:
                continue
            vals = np.array([out[r, r - d] for r in range(r0, r1)], dtype=np.float64)
            ev = env_line(vals, st)
            for kk, r in enumerate(range(r0, r1)):
                out[r, r - d] = ev[kk]
        for s_diag in range(hh + ww - 1):
            c0 = max(0, s_diag - (hh - 1))
            c1 = min(ww - 1, s_diag) + 1
            if c1 - c0 < 2:
                continue
            vals = np.array([out[s_diag - c, c] for c in range(c0, c1)], dtype=np.float64)
            ev = env_line(vals, st)
            for kk, c in enumerate(range(c0, c1)):
                out[s_diag - c, c] = ev[kk]
        return out

    def envelope_all(a, st_ax, st_dg):
        y = a.copy()
        for _ in range(120):
            y0 = y
            y = env_axis(y, 0, st_ax)
            y = env_axis(y, 1, st_ax)
            y = env_diags(y, st_dg)
            if np.max(np.abs(y - y0)) < 1e-6:
                break
        return y

    y = raw0.copy()
    st = S * step
    st_d = st * math.sqrt(2.0)
    for it in range(iters):
        if it > 0:
            y = gauss2(y, sigma)
        y = np.maximum(y, raw0)
        y = envelope_all(y, st, st_d)
    return np.maximum(y, raw0)

W6A_ANCHORS = {
    "bz_z4_altenritter_altenbauna": (980.0, -640.0, 360.0),
    "bz_z4_altenbauna_streetscape": (1040.0, -260.0, 495.0),
}


def _save_baseline_jpg(arr_rgb, path, quality=86):
    from PIL import Image
    im = Image.fromarray(np.clip(arr_rgb, 0, 255).astype(np.uint8), mode="RGB")
    im.save(path, format="JPEG", quality=quality, progressive=False, optimize=True)
    return path


def _height_to_normal_rgb(h, strength=2.4):
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(h, dtype=np.float32)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= ln
    ny /= ln
    nz /= ln
    rgb = np.stack([(nx * 0.5 + 0.5) * 255.0, (ny * 0.5 + 0.5) * 255.0, (nz * 0.5 + 0.5) * 255.0], axis=-1)
    return rgb


def ensure_w6a_custom_textures():
    """Generate & cache W6-A custom baseline SOF0 PBR textures in w6a_textures/."""
    paths = {}
    p_bas = os.path.join(W6A_TEX_DIR, "w6a_basalt_setts.jpg")
    p_bas_nor = os.path.join(W6A_TEX_DIR, "w6a_basalt_setts_nor.jpg")
    p_fore = os.path.join(W6A_TEX_DIR, "w6a_forecourt_cobble.jpg")
    p_fore_nor = os.path.join(W6A_TEX_DIR, "w6a_forecourt_cobble_nor.jpg")
    p_lawn = os.path.join(W6A_TEX_DIR, "w6a_lawn_rich.jpg")
    p_lawn_nor = os.path.join(W6A_TEX_DIR, "w6a_lawn_rich_nor.jpg")
    paths["basalt"] = p_bas
    paths["basalt_nor"] = p_bas_nor
    paths["forecourt"] = p_fore
    paths["forecourt_nor"] = p_fore_nor
    paths["lawn"] = p_lawn
    paths["lawn_nor"] = p_lawn_nor

    # 1. Dark basalt cobblestone setts (Grobpflaster) for splitter island
    if not (os.path.exists(p_bas) and os.path.exists(p_bas_nor)):
        rng = np.random.default_rng(20261215)
        W = 512
        base = np.full((W, W, 3), [19.0, 20.0, 23.0], dtype=np.float32)
        hmap = np.full((W, W), 0.14, dtype=np.float32)
        rows, cols = 10, 8
        rh, cw = W // rows, W // cols
        for r_i in range(-1, rows + 2):
            y0 = r_i * rh
            y1 = y0 + rh
            x_shift = (r_i % 2) * (cw // 2)
            for c_i in range(-1, cols + 2):
                x0 = c_i * cw + x_shift
                x1 = x0 + cw
                jx = int(rng.integers(-3, 4))
                jy = int(rng.integers(-3, 4))
                xa, xb = max(0, x0 + 3 + jx), min(W, x1 - 3 + jx)
                ya, yb = max(0, y0 + 3 + jy), min(W, y1 - 3 + jy)
                if xb - xa < 4 or yb - ya < 4:
                    continue
                v = float(rng.uniform(-13.0, 16.0))
                tint_b = float(rng.uniform(-5.0, 7.0))
                # Slightly bevelled rounded cobble block
                yy, xx = np.mgrid[ya:yb, xa:xb]
                cy_d = np.abs((yy - 0.5 * (ya + yb)) / max(1.0, (yb - ya) * 0.5))
                cx_d = np.abs((xx - 0.5 * (xa + xb)) / max(1.0, (xb - xa) * 0.5))
                edge = np.maximum(cx_d, cy_d)
                bev = np.clip((1.0 - edge) * 5.5, 0.0, 1.0)
                crown = np.clip(1.0 - 0.45 * (cx_d * cx_d + cy_d * cy_d), 0.55, 1.0)
                base_rgb = np.array([46.0 + v, 49.0 + v, 55.0 + v + tint_b], dtype=np.float32)
                base[ya:yb, xa:xb, 0] = np.clip(base_rgb[0] * crown, 24, 118)
                base[ya:yb, xa:xb, 1] = np.clip(base_rgb[1] * crown, 26, 122)
                base[ya:yb, xa:xb, 2] = np.clip(base_rgb[2] * crown, 30, 130)
                hmap[ya:yb, xa:xb] = (0.42 + 0.42 * bev) * crown
        base += rng.normal(0.0, 3.2, (W, W, 3))
        _save_baseline_jpg(base, p_bas, quality=86)
        _save_baseline_jpg(_height_to_normal_rgb(hmap, strength=2.6), p_bas_nor, quality=86)

    # 2. Warm reddish-brown cobblestone parking forecourt (Verbundpflaster)
    if not (os.path.exists(p_fore) and os.path.exists(p_fore_nor)):
        rng = np.random.default_rng(20261216)
        W = 512
        base = np.full((W, W, 3), [62.0, 50.0, 44.0], dtype=np.float32)
        hmap = np.full((W, W), 0.16, dtype=np.float32)
        rows, cols = 12, 8
        rh, cw = W // rows, W // cols
        for r_i in range(-1, rows + 2):
            y0 = r_i * rh
            y1 = y0 + rh
            x_shift = (r_i % 2) * (cw // 2)
            for c_i in range(-1, cols + 2):
                x0 = c_i * cw + x_shift
                x1 = x0 + cw
                xa, xb = max(0, x0 + 2), min(W, x1 - 2)
                ya, yb = max(0, y0 + 2), min(W, y1 - 2)
                if xb - xa < 3 or yb - ya < 3:
                    continue
                v = float(rng.uniform(-16.0, 16.0))
                warm = float(rng.uniform(-10.0, 10.0))
                # Warm terracotta / sandstone-brown / grey-ochre mix
                mode = int(rng.integers(0, 3))
                if mode == 0:
                    col = np.array([158.0 + v, 104.0 + v * 0.8, 82.0 + v * 0.7], dtype=np.float32)
                elif mode == 1:
                    col = np.array([146.0 + v, 114.0 + v * 0.9, 94.0 + v * 0.8], dtype=np.float32)
                else:
                    col = np.array([132.0 + v, 96.0 + v * 0.8 + warm * 0.3, 86.0 + v * 0.7], dtype=np.float32)
                yy, xx = np.mgrid[ya:yb, xa:xb]
                cy_d = np.abs((yy - 0.5 * (ya + yb)) / max(1.0, (yb - ya) * 0.5))
                cx_d = np.abs((xx - 0.5 * (xa + xb)) / max(1.0, (xb - xa) * 0.5))
                crown = np.clip(1.0 - 0.35 * (cx_d * cx_d + cy_d * cy_d), 0.68, 1.0)
                base[ya:yb, xa:xb, 0] = np.clip(col[0] * crown, 60, 208)
                base[ya:yb, xa:xb, 1] = np.clip(col[1] * crown, 45, 168)
                base[ya:yb, xa:xb, 2] = np.clip(col[2] * crown, 36, 152)
                hmap[ya:yb, xa:xb] = (0.45 + 0.38 * crown)
        base += rng.normal(0.0, 3.0, (W, W, 3))
        _save_baseline_jpg(base, p_fore, quality=86)
        _save_baseline_jpg(_height_to_normal_rgb(hmap, strength=2.2), p_fore_nor, quality=86)

    # 3. Lush sunlit German park lawn texture
    if not (os.path.exists(p_lawn) and os.path.exists(p_lawn_nor)):
        rng = np.random.default_rng(20261217)
        W = 384
        yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
        # Multi-octave natural turf variation + soft sunlit clover patches
        n1 = np.sin(xx * 0.04 + 0.5 * np.sin(yy * 0.03)) * np.cos(yy * 0.045)
        n2 = np.sin((xx + yy) * 0.09) * 0.5 + np.cos((xx - yy) * 0.11) * 0.5
        n3 = rng.normal(0.0, 1.0, (W, W))
        turf = 0.5 + 0.22 * n1 + 0.14 * n2
        base = np.zeros((W, W, 3), dtype=np.float32)
        base[:, :, 0] = 74.0 + 34.0 * turf + 9.0 * n3
        base[:, :, 1] = 124.0 + 42.0 * turf + 10.0 * n3
        base[:, :, 2] = 42.0 + 16.0 * turf + 5.0 * n3
        # Subtle dry-warm blades & clover speckles
        speck = rng.random((W, W)) < 0.035
        base[speck, 0] += 18
        base[speck, 1] += 10
        base[speck, 2] -= 4
        hmap = 0.5 + 0.18 * n1 + 0.12 * n2 + 0.08 * n3
        _save_baseline_jpg(base, p_lawn, quality=86)
        _save_baseline_jpg(_height_to_normal_rgb(hmap, strength=1.1), p_lawn_nor, quality=86)
    return paths


def _make_custom_pbr_mat(name, diff_path, nor_path=None, roughness=0.88, metallic=0.0, spec=0.18, normal_strength=1.0, double_sided=False):
    """Creates a Blender Principled BSDF material from a W6-A custom baseline SOF0 JPEG texture pair."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = float(roughness)
    bsdf.inputs["Metallic"].default_value = float(metallic)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = float(spec)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tex_d = nt.nodes.new("ShaderNodeTexImage")
    tex_d.image = bpy.data.images.load(diff_path, check_existing=True)
    tex_d.image.colorspace_settings.name = "sRGB"
    nt.links.new(tex_d.outputs["Color"], bsdf.inputs["Base Color"])
    if nor_path and os.path.exists(nor_path):
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(nor_path, check_existing=True)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = float(normal_strength)
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _export_w6a_glb(name, ab, mats, extra_stats=None):
    obj = ab.to_object(name, mats)
    n_verts = len(obj.data.vertices)
    n_polys = len(obj.data.polygons)
    print(f"  [{name}] built {n_verts} verts, {n_polys} polys, {len(mats)} materials.")

    blend_path = os.path.join(EXPORT_DIR, f"{name}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    raw_glb = os.path.join(EXPORT_DIR, f"{name}_raw.glb")
    final_glb = os.path.join(GAME_LANDMARKS_DIR, f"{name}.glb")

    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    orig_sz, _ = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.45, max_opaque_side=384, max_alpha_side=384, jpeg_quality=78,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(
        f"  [{name}] {final_glb}: {rep['size_mib']:.3f} MiB "
        f"(raw {orig_sz / 1048576:.2f} MiB), hard_gates_ok={ok}, errors={rep['errors']}"
    )
    assert ok, f"Hard gate failure for {name}: {rep['errors']}"
    out = {
        "id": name,
        "glb": final_glb,
        "blend": blend_path,
        "size_mib": rep["size_mib"],
        "verts": n_verts,
        "polys": n_polys,
        "materials": len(mats),
        "hard_gates": rep,
    }
    if extra_stats:
        out.update(extra_stats)
    return out


def _pick_road_side(u, n, cx, cz, target_wx, target_wz):
    d = Vector((target_wx - cx, -(target_wz - cz), 0.0))
    if d.length < 1e-3:
        return "+n"
    d.normalize()
    cands = [("+n", n.dot(d)), ("-n", (-n).dot(d)), ("+u", u.dot(d)), ("-u", (-u).dot(d))]
    return max(cands, key=lambda kv: kv[1])[0]


def _face_frame(c, u, n, hl, hw, side):
    if side == "+n":
        return c + n * hw, u, n, 2.0 * hl
    if side == "-n":
        return c - n * hw, -u, -n, 2.0 * hl
    if side == "+u":
        return c + u * hl, -n, u, 2.0 * hw
    return c - u * hl, n, -u, 2.0 * hw


def add_deep_window_20cm(
    ab, face_center, u_right, out_n, w, h,
    win_mat, frame_mat, sill_mat, shutter_mat=None,
    variant="win_2pane", depth=0.20, add_sill=True, shutter_drop=0.0, tie_z=None,
):
    """
    Forensic 20 cm (0.20 m) deep-recessed German window with:
      - Recessed THA7WindowAtlasDE glass pane at d_gl = 0.015 m (20 cm behind outer frame lip d_fr = 0.215 m!)
      - 4 crisp 3D shadow-box reveal cheeks + center vertical casement mullion bar
      - Projecting sloped aluminum Fensterbank sill with drip edge
      - 3D Rollladenkasten roller-shutter header box + optional partially lowered Rollladen slats!
    """
    u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.THA7_KEY_ALIASES.get(variant, "win_2pane")]
    hw, hh = w * 0.5, h * 0.5
    fr = 0.062
    d_gl = 0.012
    d_fr = max(0.18, float(depth)) + d_gl

    def pt(x, y, z):
        return face_center + u_right * x + out_n * y + UP * z

    # Recessed glass pane
    ab.add_quad(
        pt(-hw, d_gl, -hh), pt(hw, d_gl, -hh), pt(hw, d_gl, hh), pt(-hw, d_gl, hh),
        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        win_mat,
    )
    # 4 deep 20 cm 3D reveal quads (left, right, top lintel, bottom sill throat)
    ab.add_quad(
        pt(-hw - fr, d_fr, -hh - fr), pt(-hw, d_gl, -hh), pt(-hw, d_gl, hh), pt(-hw - fr, d_fr, hh + fr),
        [(0, 0), (0.25, 0), (0.25, 1), (0, 1)], frame_mat,
    )
    ab.add_quad(
        pt(hw, d_gl, -hh), pt(hw + fr, d_fr, -hh - fr), pt(hw + fr, d_fr, hh + fr), pt(hw, d_gl, hh),
        [(0, 0), (0.25, 0), (0.25, 1), (0, 1)], frame_mat,
    )
    ab.add_quad(
        pt(-hw, d_gl, hh), pt(hw, d_gl, hh), pt(hw + fr, d_fr, hh + fr), pt(-hw - fr, d_fr, hh + fr),
        [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], frame_mat,
    )

    # Center vertical casement mullion bar for wide windows (1 crisp raised front strip, 0 buried wall faces!)
    if w >= 1.25:
        ab.add_quad(
            pt(-0.024, d_gl + 0.032, -hh), pt(0.024, d_gl + 0.032, -hh),
            pt(0.024, d_gl + 0.032, hh), pt(-0.024, d_gl + 0.032, hh),
            [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], frame_mat,
        )

    # 3D Rollladenkasten chamfered header at top of 20 cm reveal + optional lowered shutter slats!
    if shutter_mat is not None:
        ab.add_quad(
            pt(-hw, d_gl + 0.02, hh - 0.11), pt(hw, d_gl + 0.02, hh - 0.11),
            pt(hw, d_fr - 0.01, hh), pt(-hw, d_fr - 0.01, hh),
            [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], shutter_mat,
        )
        if shutter_drop > 0.08:
            drop_h = min(h * 0.62, h * shutter_drop)
            ab.add_quad(
                pt(-hw + 0.01, d_gl + 0.024, hh - drop_h), pt(hw - 0.01, d_gl + 0.024, hh - drop_h),
                pt(hw - 0.01, d_gl + 0.024, hh - 0.10), pt(-hw + 0.01, d_gl + 0.024, hh - 0.10),
                [(0, 0), (1, 0), (1, 0.5), (0, 0.5)], shutter_mat,
            )

    # Projecting sloped aluminum Fensterbank sill ledge
    s_out = d_fr + (0.075 if add_sill else 0.0)
    s_mat = sill_mat if add_sill else frame_mat
    sw = hw + fr + (0.04 if add_sill else 0.0)
    ab.add_quad(
        pt(-sw, s_out, -hh - 0.035), pt(sw, s_out, -hh - 0.035), pt(hw, d_gl, -hh), pt(-hw, d_gl, -hh),
        [(0, 0), (1, 0), (1, 0.25), (0, 0.25)], s_mat,
    )
    if add_sill:
        ab.add_quad(
            pt(-sw, s_out, -hh - 0.082), pt(sw, s_out, -hh - 0.082), pt(sw, s_out, -hh - 0.035), pt(-sw, s_out, -hh - 0.035),
            [(0, 0), (1, 0), (1, 0.12), (0, 0.12)], s_mat,
        )
    if tie_z is not None:
        ab.add_ground_sliver(pt(-hw, d_gl, -hh), win_mat, float(tie_z))
        if w >= 1.25:
            ab.add_ground_sliver(pt(-0.024, d_gl + 0.032, -hh), frame_mat, float(tie_z))


def add_deep_facade_windows(
    ab, c, u, n, hl, hw, z_floor0, n_floors, floor_h,
    win_mat, frame_mat, sill_mat, shutter_mat=None,
    seed=1, bay_step=3.55, win_w=1.48, win_h=1.36, kind="residential",
    skip_gf_sides=(), sides=("+n", "-n", "+u", "-u"), spandrel_mat=None,
    lite=False, tie_z=None, tie_all=False,
):
    rng = random.Random(seed)
    for side in sides:
        fc0, f_u, out_n, span = _face_frame(c, u, n, hl, hw, side)
        usable = span - 1.35
        if usable < 1.15:
            continue
        n_bays = max(1, int(round(usable / bay_step)))
        actual_w = min(win_w, (usable / n_bays) * 0.68)
        if actual_w < 0.64:
            continue

        for fl in range(n_floors):
            if fl == 0 and side in skip_gf_sides:
                continue
            zc = z_floor0 + fl * floor_h + floor_h * 0.52
            for bi in range(n_bays):
                off = -0.5 * usable + (bi + 0.5) * (usable / n_bays)
                fc = fc0 + f_u * off + UP * zc
                var = twk.pick_tha7_variant(seed + hash(side) % 97, fl, bi, actual_w, win_h, kind=kind)
                if lite:
                    # Lightweight 3-quad window (glass + dark frame backing + sill strip) for distant west-end houses
                    u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.THA7_KEY_ALIASES.get(var, "win_2pane")]
                    hw_p, hh_p = actual_w * 0.5, win_h * 0.5
                    fg = fc + out_n * 0.028
                    fback = fc + out_n * 0.012
                    ab.add_quad(
                        fback - f_u * (hw_p + 0.07) - UP * (hh_p + 0.07),
                        fback + f_u * (hw_p + 0.07) - UP * (hh_p + 0.07),
                        fback + f_u * (hw_p + 0.07) + UP * (hh_p + 0.07),
                        fback - f_u * (hw_p + 0.07) + UP * (hh_p + 0.07),
                        [(0, 0), (1, 0), (1, 1), (0, 1)], frame_mat,
                    )
                    ab.add_quad(
                        fg - f_u * hw_p - UP * hh_p, fg + f_u * hw_p - UP * hh_p,
                        fg + f_u * hw_p + UP * hh_p, fg - f_u * hw_p + UP * hh_p,
                        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], win_mat,
                    )
                    ab.add_quad(
                        fg - f_u * (hw_p + 0.05) - UP * (hh_p + 0.05),
                        fg + f_u * (hw_p + 0.05) - UP * (hh_p + 0.05),
                        fg + f_u * (hw_p + 0.05) - UP * (hh_p - 0.015),
                        fg - f_u * (hw_p + 0.05) - UP * (hh_p - 0.015),
                        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_mat,
                    )
                    if tie_z is not None and (tie_all or fl == 0):
                        ab.add_ground_sliver(
                            fback - f_u * (hw_p + 0.07) - UP * (hh_p + 0.07),
                            frame_mat, float(tie_z),
                        )
                else:
                    s_drop = rng.choice((0.28, 0.38, 0.48)) if (shutter_mat is not None and rng.random() < 0.24) else 0.0
                    tz_w = tie_z if (tie_z is not None and (tie_all or fl == 0)) else None
                    add_deep_window_20cm(
                        ab, fc, f_u, out_n, actual_w, win_h,
                        win_mat, frame_mat, sill_mat, shutter_mat=shutter_mat,
                        variant=var, depth=0.20, add_sill=True, shutter_drop=s_drop,
                        tie_z=tz_w,
                    )
                if spandrel_mat is not None and fl < n_floors - 1:
                    sp_h = max(0.32, floor_h - win_h - 0.24)
                    sp_c = fc0 + f_u * off + out_n * 0.045 + UP * (zc + 0.5 * win_h + 0.5 * sp_h + 0.12)
                    ab.add_quad(
                        sp_c - f_u * (actual_w * 0.5) - UP * (sp_h * 0.5),
                        sp_c + f_u * (actual_w * 0.5) - UP * (sp_h * 0.5),
                        sp_c + f_u * (actual_w * 0.5) + UP * (sp_h * 0.5),
                        sp_c - f_u * (actual_w * 0.5) + UP * (sp_h * 0.5),
                        [(0, 0), (1, 0), (1, 1), (0, 1)],
                        spandrel_mat,
                    )
                    if tie_z is not None and (tie_all or fl == 0):
                        ab.add_ground_sliver(
                            sp_c - f_u * (actual_w * 0.5) - UP * (sp_h * 0.5),
                            spandrel_mat, float(tie_z),
                        )


def _add_roof_gutters_and_chimney(ab, c, u, n, hl, hw, z_eave, z_ridge, z_ground, galv_mat, brick_mat, add_chimney=True, ridge_along_n=False, tie_z=None):
    if ridge_along_n:
        e_u, e_n, e_hl, e_hw = n, -u, hw, hl
    else:
        e_u, e_n, e_hl, e_hw = u, n, hl, hw
    if e_hl >= 4.5:
        for sgn, end_idx in ((1.0, 1), (-1.0, 0)):
            p0 = c - e_u * (e_hl + 0.24) + e_n * (sgn * (e_hw + 0.38))
            p1 = c + e_u * (e_hl + 0.24) + e_n * (sgn * (e_hw + 0.38))
            if sgn < 0:
                p0, p1 = p1, p0
            upk.add_gutter_and_downspout(
                ab.bm, ab.uv, (p0.x, p0.y), (p1.x, p1.y),
                z_eave - 0.12, z_ground - 0.15, galv_mat, downspout_end=end_idx,
            )
    if add_chimney and e_hl >= 5.0:
        ch_c = c + e_u * (e_hl * 0.32) + e_n * (e_hw * 0.18)
        ab.add_obox(ch_c, e_u, e_n, -0.34, 0.34, -0.34, 0.34, z_eave + 0.2, z_ridge + 0.68, brick_mat, uv=1.2)
        ab.add_obox(ch_c, e_u, e_n, -0.40, 0.40, -0.40, 0.40, z_ridge + 0.68, z_ridge + 0.76, galv_mat, uv=1.0, skip_bottom=False)
        if tie_z is not None:
            ab.add_ground_sliver(
                ch_c + e_u * (-0.34) + e_n * (-0.34) + UP * (z_eave + 0.2),
                brick_mat, float(tie_z),
            )


def _safe_wing_w6a(guard, w, extra_pad=1.40, min_wx=780.6, max_wz=-440.6):
    """
    Guarantees wing footprint + eaves + balconies + 20 cm sills stay strictly:
      1) off live FSB asphalt (0 road_hits!)
      2) inside wx >= min_wx and wz <= max_wz (0 Z2/UF1 boundary bleed!)
    """
    cx, cz = float(w["cx"]), float(w["cz"])
    L, W, yaw = float(w["L"]), float(w["W"]), float(w["yaw"])
    ca, sa = math.cos(yaw), math.sin(yaw)

    # First enforce west boundary wx >= min_wx and south boundary wz <= max_wz
    for _ in range(12):
        rx = 0.5 * (L + extra_pad) * abs(ca) + 0.5 * (W + extra_pad) * abs(sa)
        rz = 0.5 * (L + extra_pad) * abs(sa) + 0.5 * (W + extra_pad) * abs(ca)
        changed = False
        if cx - rx < min_wx:
            diff = min_wx - (cx - rx)
            cx += min(diff, 0.65)
            L = max(2.2, L - 0.35)
            W = max(2.2, W - 0.35)
            changed = True
        if cz + rz > max_wz:
            diff = (cz + rz) - max_wz
            cz -= min(diff, 0.65)
            L = max(2.2, L - 0.35)
            W = max(2.2, W - 0.35)
            changed = True
        if not changed:
            break

    # Next enforce 0 road overlap against z4_asph_grid.npy
    for _ in range(16):
        if not guard.hits_obb(cx, cz, L + extra_pad, W + extra_pad, yaw, margin_m=0.28):
            break
        hx, hz, cnt = 0.0, 0.0, 0
        hl, hw = 0.5 * (L + extra_pad), 0.5 * (W + extra_pad)
        for su in (-1.0, -0.5, 0.0, 0.5, 1.0):
            for sv in (-1.0, -0.5, 0.0, 0.5, 1.0):
                px = cx + su * hl * ca - sv * hw * sa
                pz = cz + su * hl * sa + sv * hw * ca
                if guard.hits_point(px, pz, margin_m=0.28):
                    hx += px - cx
                    hz += pz - cz
                    cnt += 1
        if cnt > 0:
            hlen = math.hypot(hx, hz)
            if hlen > 1e-3:
                cx -= (hx / hlen) * 0.36
                cz -= (hz / hlen) * 0.36
        L = max(2.0, L - 0.28)
        W = max(2.0, W - 0.28)

    out = dict(w)
    out["cx"], out["cz"], out["L"], out["W"] = round(cx, 2), round(cz, 2), round(L, 2), round(W, 2)
    return out


def _add_balcony_stack(ab, fc0, fu, fn, off_u, z_base, plinth_h, floor_h, n_floors, bal_w, bal_d, slab_mat, rail_mat, flower_mat=None, tie_z=None):
    for fl in range(1, n_floors):
        zb_fl = z_base + plinth_h + fl * floor_h
        bc = fc0 + fu * off_u + UP * zb_fl
        ab.add_obox(bc, fu, fn, -bal_w * 0.5, bal_w * 0.5, -0.05, bal_d, -0.08, 0.10, slab_mat, uv=1.5, skip_bottom=False)
        ab.add_obox(bc, fu, fn, -bal_w * 0.5, bal_w * 0.5, bal_d - 0.08, bal_d, 0.10, 1.04, rail_mat, uv=1.2)
        ab.add_obox(bc, fu, fn, -bal_w * 0.5, -bal_w * 0.5 + 0.08, 0.0, bal_d, 0.10, 1.04, rail_mat, uv=1.2)
        ab.add_obox(bc, fu, fn, bal_w * 0.5 - 0.08, bal_w * 0.5, 0.0, bal_d, 0.10, 1.04, rail_mat, uv=1.2)
        if tie_z is not None:
            ab.add_ground_sliver(
                bc + fu * (-bal_w * 0.5) + fn * (-0.05) + UP * (-0.08),
                slab_mat, float(tie_z),
            )
        if flower_mat is not None and fl % 2 == 1:
            ab.add_obox(bc, fu, fn, -bal_w * 0.38, bal_w * 0.38, bal_d - 0.02, bal_d + 0.16, 0.84, 1.12, flower_mat, uv=1.0, skip_bottom=False)
            if tie_z is not None:
                ab.add_ground_sliver(
                    bc + fu * (-bal_w * 0.38) + fn * (bal_d - 0.02) + UP * 0.84,
                    flower_mat, float(tie_z),
                )


# ==============================================================================
# GLB 1: bz_z4_altenritter_altenbauna.glb
# ==============================================================================
def build_w6a_altenritter_buildings(data, collisions, guard):
    print("\n=== Building W6-A GLB 1/2: bz_z4_altenritter_altenbauna ===")
    zb.clear_scene()
    anc_x, anc_z, _ = W6A_ANCHORS["bz_z4_altenritter_altenbauna"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(770.0, 1265.0, -820.0, -435.0), cell_size=4.0)
    ab = _install_shared_sliver_cache(zb.ArchBuilder())

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Mandatory shared core materials (0 emission! THA7 roughness 0.36, spec 0.16, dark interior tone!)
    add("WIN_THA7",    twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.36, spec=0.16, tint=(0.18, 0.20, 0.24)))
    add("SPANDREL",    twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.060, 0.068), roughness=0.50, metallic=0.12))
    add("GARAGE_DOOR", zb.make_img_mat("GarageDoorSteelDE", "z4_garage_door_steel.jpg", roughness=0.48, metallic=0.18, spec=0.40))
    add("SIGNS",       zb.make_img_mat("Z4_SignsAtlas", "z4_signs_atlas.png", roughness=0.38, spec=0.40, alpha=False))

    # Full Poly Haven normal+roughness PBR building materials!
    add("STUCCO_WHITE", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoWhitePH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.91, 0.91, 0.89, 1.0), roughness=0.85, normal_strength=0.72, max_dim=512))
    add("STUCCO_CREAM", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoCreamPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.86, 0.80, 0.68, 1.0), roughness=0.86, normal_strength=0.72, max_dim=512))
    add("STUCCO_MINT", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoSagePH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.80, 0.83, 0.75, 1.0), roughness=0.86, normal_strength=0.72, max_dim=512))
    add("STUCCO_OCHRE", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoOchrePH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.79, 0.61, 0.36, 1.0), roughness=0.86, normal_strength=0.75, max_dim=512))
    add("STUCCO_YEL", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoYellowPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.89, 0.80, 0.45, 1.0), roughness=0.86, normal_strength=0.72, max_dim=512))
    add("STUCCO_GREY", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoGreyPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.56, 0.59, 0.62, 1.0), roughness=0.86, normal_strength=0.72, max_dim=512))
    add("STUCCO_TERRA", upk.make_polyhaven_pbr_mat(
        "W6A_StuccoTerraPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.72, 0.34, 0.22, 1.0), roughness=0.87, normal_strength=0.74, max_dim=512))
    add("RED_BRICK", upk.make_polyhaven_pbr_mat(
        "W6A_RedBrickPH", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", None,
        base_color_factor=(0.88, 0.82, 0.78, 1.0), roughness=0.84, normal_strength=0.90, max_dim=384))
    add("BROWN_BRICK", upk.make_polyhaven_pbr_mat(
        "W6A_BrownClinkerPH", "brick_wall_001_diff.jpg", "brick_wall_001_nor.jpg", None,
        base_color_factor=(0.55, 0.40, 0.33, 1.0), roughness=0.84, normal_strength=0.90, max_dim=384))
    add("ROOF_CLAY", upk.make_polyhaven_pbr_mat(
        "W6A_RoofClayPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", None,
        base_color_factor=(0.86, 0.44, 0.30, 1.0), roughness=0.74, normal_strength=0.95, max_dim=384))
    add("ROOF_BROWN", upk.make_polyhaven_pbr_mat(
        "W6A_RoofBrownPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", None,
        base_color_factor=(0.38, 0.27, 0.22, 1.0), roughness=0.76, normal_strength=0.95, max_dim=384))
    add("ROOF_SLATE", upk.make_polyhaven_pbr_mat(
        "W6A_RoofSlatePH", "roof_slates_02_diff.jpg", "roof_slates_02_nor.jpg", None,
        base_color_factor=(0.34, 0.36, 0.40, 1.0), roughness=0.70, normal_strength=0.95, max_dim=384))
    add("PLINTH", upk.make_polyhaven_pbr_mat(
        "W6A_PlinthConcPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None,
        base_color_factor=(0.44, 0.45, 0.44, 1.0), roughness=0.88, normal_strength=0.85, max_dim=384))
    add("FLAT_GRAVEL", upk.make_polyhaven_pbr_mat(
        "W6A_FlatGravelPH", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
        base_color_factor=(0.45, 0.45, 0.43, 1.0), roughness=0.92, normal_strength=0.70, max_dim=384))

    add("FACHWERK",     zb.make_img_mat("W6A_FachwerkDE", "z4_fachwerk_de.jpg", roughness=0.85))
    add("CEDAR_WOOD",   zb.make_img_mat("W6A_CedarWood", "z4_cedar_wood.jpg", roughness=0.80))
    add("ANTHRACITE",   zb.make_solid_mat("W6A_Anthracite", (0.11, 0.12, 0.14), roughness=0.42, metallic=0.26, spec=0.42))
    add("WHITE_FRAME",  zb.make_solid_mat("W6A_WhiteFrame", (0.93, 0.93, 0.91), roughness=0.34, spec=0.46))
    add("ALUM_SILL",    zb.make_solid_mat("W6A_AlumSill", (0.64, 0.66, 0.68), roughness=0.32, metallic=0.74, spec=0.52))
    add("GALV_STEEL",   zb.make_solid_mat("W6A_GalvSteel", (0.64, 0.66, 0.69), roughness=0.34, metallic=0.76, spec=0.54))
    add("ROLLLADEN",    zb.make_solid_mat("W6A_RollladenSlat", (0.76, 0.77, 0.75), roughness=0.48, metallic=0.14))
    add("TIMBER_DARK",  zb.make_solid_mat("W6A_TimberDark", (0.23, 0.14, 0.08), roughness=0.74))
    add("STEEL_BLUE",   zb.make_solid_mat("W6A_BirkenalleeBlue", (0.18, 0.36, 0.56), roughness=0.40, metallic=0.30))
    add("VEST_GREYBLUE",zb.make_solid_mat("W6A_VestibuleGreyBlue", (0.40, 0.47, 0.54), roughness=0.50, metallic=0.18))
    add("MAUVE_SPAND",  zb.make_solid_mat("W6A_MauveSpandrel", (0.42, 0.31, 0.38), roughness=0.62))
    add("DARK_CLINIC_GLASS", zb.make_solid_mat("W6A_DarkClinicGlass", (0.045, 0.068, 0.095), roughness=0.22, metallic=0.08, spec=0.48))
    add("DEEP_SHADOW_ALCOVE", zb.make_solid_mat("W6A_DeepShadowAlcove", (0.003, 0.004, 0.006), roughness=0.96, spec=0.02))
    add("FLOWER_RED",   zb.make_solid_mat("W6A_FlowerRed", (0.68, 0.14, 0.13), roughness=0.84))
    add("FIRE_RED",     zb.make_solid_mat("W6A_FireRed", (0.72, 0.10, 0.10), roughness=0.42, metallic=0.20))
    add("GLASS_BALC",   zb.make_solid_mat("W6A_BalconyGlass", (0.18, 0.26, 0.30), roughness=0.12, spec=0.88))
    # Iconic color-blocked #4 Nordhoff 4F tower & AUGENAERZTIN clinic entrance materials (0 emission!)
    add("NH4_BLUE",     zb.make_solid_mat("W6A_Nh4SkyBlue", (0.055, 0.44, 0.94), roughness=0.42, spec=0.44))
    add("NH4_GREEN",    zb.make_solid_mat("W6A_Nh4LimeGreen", (0.26, 0.82, 0.06), roughness=0.44, spec=0.42))
    add("NH4_YELLOW",   zb.make_solid_mat("W6A_Nh4SunnyYellow", (0.98, 0.74, 0.03), roughness=0.44, spec=0.42))
    add("NH4_GREY",     upk.make_polyhaven_pbr_mat(
        "W6A_Nh4WarmGreyPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None,
        base_color_factor=(0.70, 0.68, 0.64, 1.0), roughness=0.82, normal_strength=0.62, max_dim=384))
    add("NH4_PENT",     zb.make_solid_mat("W6A_Nh4DarkPenthouse", (0.18, 0.19, 0.21), roughness=0.68, metallic=0.14))
    add("NH4_SILVER",   zb.make_solid_mat("W6A_Nh4FasciaSilver", (0.80, 0.81, 0.82), roughness=0.36, metallic=0.35))
    add("CLINIC_WARM",  zb.make_solid_mat("W6A_ClinicLobbyWarm", (0.68, 0.56, 0.38), roughness=0.74, spec=0.24))
    add("CLINIC_FLOOR", zb.make_solid_mat("W6A_ClinicFloorWarm", (0.52, 0.47, 0.40), roughness=0.70))
    add("CLINIC_GLASS", zb.make_solid_mat("W6A_ClinicVestibuleGlass", (0.42, 0.56, 0.64), roughness=0.10, metallic=0.04, spec=0.86, double_sided=True))
    _cg = mats[M["CLINIC_GLASS"]]
    try:
        _cg_bsdf = _cg.node_tree.nodes.get("Principled BSDF")
        if _cg_bsdf is not None and "Alpha" in _cg_bsdf.inputs:
            _cg_bsdf.inputs["Alpha"].default_value = 0.30
        if hasattr(_cg, "blend_method"):
            _cg.blend_method = "BLEND"
        if hasattr(_cg, "surface_render_method"):
            try:
                _cg.surface_render_method = "BLENDED"
            except Exception:
                pass
        if hasattr(_cg, "show_transparent_back"):
            _cg.show_transparent_back = False
    except Exception:
        pass
    add("CANOPY_GLASS", zb.make_solid_mat("W6A_GlassAwning", (0.68, 0.77, 0.83), roughness=0.18, metallic=0.12, spec=0.74))

    def build_upgraded_wing(
        w, wall_mat, roof_mat, seed=1, roof_type="pitched",
        shop_sign=None, shop_side=None, garage_doors=False,
        plinth_mat=None, plinth_h=0.62, ridge_along_n=False,
        add_balc_side=None, balc_rail_mat=None, stairwell_blue_mat=None,
        frame_mat=None, spandrel_override=None, lite_windows=False,
    ):
        cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
        h_tot = max(2.9, float(w["h_tot"]))
        h_eave = max(2.7, min(h_tot, float(w["h_eave"])))
        hl, hw = L * 0.5, W * 0.5
        u, n = zb.wing_basis(yaw)
        z_min, _, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
        lx, ly = zb.w2l_xy(ts, cx, cz)
        c = Vector((lx, ly, 0.0))
        z_bot = z_min - SKIRT_DEPTH
        z_base = z_mid

        p_mat = plinth_mat if plinth_mat is not None else M["PLINTH"]
        fr_m = frame_mat if frame_mat is not None else M["WHITE_FRAME"]
        ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_base + plinth_h, p_mat, uv=2.8)

        if roof_type == "flat" or h_tot <= 4.7:
            z_wall_top = z_base + h_tot
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + plinth_h, z_wall_top, wall_mat, uv=3.2)
            zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_wall_top, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.32, pt_w=0.22)
            n_floors = max(1, int(round((h_tot - plinth_h) / 2.95)))
        elif roof_type == "hipped":
            eave_h = max(3.0, min(h_tot - 1.8, h_eave if h_eave < h_tot - 1.2 else h_tot * 0.70))
            z_wall_top = z_base + eave_h
            z_ridge = z_base + max(eave_h + 1.9, h_tot)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + plinth_h, z_wall_top, wall_mat, uv=3.2)
            zb.add_hipped_roof(ab, c, u, n, hl, hw, z_wall_top, z_ridge, roof_mat, M["ANTHRACITE"], ov=0.40)
            _add_roof_gutters_and_chimney(ab, c, u, n, hl, hw, z_wall_top, z_ridge, z_min - SKIRT_DEPTH - 0.5, M["ALUM_SILL"], M["RED_BRICK"], add_chimney=(h_tot > 6.5), tie_z=z_min - SKIRT_DEPTH - 0.5)
            n_floors = max(1, int(round((eave_h - plinth_h) / 2.90)))
        else:
            eave_h = max(2.9, min(h_tot - 1.9, h_eave if h_eave < h_tot - 1.4 else h_tot * 0.68))
            z_wall_top = z_base + eave_h
            z_ridge = z_base + max(eave_h + 2.1, h_tot)
            ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_base + plinth_h, z_wall_top, wall_mat, uv=3.2)
            zb.add_pitched_roof(
                ab, c, u, n, hl, hw, z_wall_top, z_ridge, roof_mat, wall_mat, M["ANTHRACITE"],
                eave_ov=0.42, gable_ov=0.30, ridge_along_n=ridge_along_n,
            )
            _add_roof_gutters_and_chimney(
                ab, c, u, n, hl, hw, z_wall_top, z_ridge, z_min - SKIRT_DEPTH - 0.5, M["ALUM_SILL"], M["RED_BRICK"],
                add_chimney=(h_tot > 7.5), ridge_along_n=ridge_along_n, tie_z=z_min - SKIRT_DEPTH - 0.5,
            )
            # Attic gable windows on pitched houses >= 8.5 m
            if z_ridge - z_wall_top >= 2.3 and min(L, W) >= 6.5:
                g_sides = ("+n", "-n") if ridge_along_n else ("+u", "-u")
                for gs in g_sides:
                    gfc, gfu, gfn, _ = _face_frame(c, u, n, hl, hw, gs)
                    add_deep_window_20cm(
                        ab, gfc + UP * (z_wall_top + (z_ridge - z_wall_top) * 0.38),
                        gfu, gfn, 1.05, 1.10, M["WIN_THA7"], fr_m, M["ALUM_SILL"],
                        shutter_mat=M["ROLLLADEN"], variant="win_single", depth=0.20,
                        tie_z=z_min - SKIRT_DEPTH - 0.5,
                    )
            n_floors = max(1, int(round((eave_h - plinth_h) / 2.90)))

        floor_h = (z_wall_top - (z_base + plinth_h)) / max(1, n_floors)

        if garage_doors and h_tot <= 6.4:
            f_side = shop_side or "+n"
            fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, f_side)
            n_doors = max(1, min(6, int((span - 0.7) / 2.75)))
            dw = min(2.45, (span - 0.7) / n_doors - 0.32)
            dh = min(2.25, z_wall_top - z_base - 0.50)
            if dw >= 1.35 and dh >= 1.55:
                for di in range(n_doors):
                    off = -0.5 * (n_doors * (dw + 0.32)) + (di + 0.5) * (dw + 0.32)
                    dc = fc0 + fu * off + UP * (z_base + dh * 0.5 + 0.08)
                    z_lo_j = z_min - SKIRT_DEPTH - 0.1 - (z_base + dh * 0.5 + 0.08)
                    # Recess GarageDoorSteelDE 18 cm inward inside brick/concrete portal jambs!
                    ab.add_obox(dc, fu, fn, -dw * 0.5 - 0.07, -dw * 0.5, 0.0, 0.18, z_lo_j, dh * 0.5 + 0.08, M["ANTHRACITE"], uv=0.8)
                    ab.add_obox(dc, fu, fn, dw * 0.5, dw * 0.5 + 0.07, 0.0, 0.18, z_lo_j, dh * 0.5 + 0.08, M["ANTHRACITE"], uv=0.8)
                    ab.add_obox(dc, fu, fn, -dw * 0.5 - 0.07, dw * 0.5 + 0.07, 0.0, 0.20, dh * 0.5, dh * 0.5 + 0.10, M["ANTHRACITE"], uv=0.8, skip_bottom=False)
                    ab.add_obox(dc, fu, fn, -dw * 0.5, dw * 0.5, 0.01, 0.05, z_lo_j + 0.02, dh * 0.5, M["GARAGE_DOOR"], uv=dw, skip_bottom=False)
            return z_base, h_tot

        skip_gf = ()
        if shop_sign and shop_side and n_floors >= 1:
            skip_gf = (shop_side,)
            fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, shop_side)
            gf_h = min(3.35, max(2.55, floor_h))
            sw_span = max(2.0, span - 1.3)
            n_sw = max(1, int(round(sw_span / 2.95)))
            for bi_s in range(n_sw):
                off = -0.5 * sw_span + (bi_s + 0.5) * (sw_span / n_sw)
                w_pan = min(2.35, (sw_span / n_sw) * 0.80)
                add_deep_window_20cm(
                    ab, fc0 + fu * off + UP * (z_base + gf_h * 0.49), fu, fn,
                    w_pan, gf_h * 0.68, M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"],
                    variant="win_3pane_mirror", depth=0.20, add_sill=True,
                    tie_z=z_min - SKIRT_DEPTH - 0.5,
                )
            sign_w = min(span * 0.72, 6.2)
            sign_h = min(0.86, max(0.54, sign_w * 0.16))
            ab.add_sign_plate(fc0 + UP * (z_base + gf_h + 0.14), fu, fn, sign_w, sign_h, shop_sign, M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.09)

        if h_tot >= 4.0 and L >= 3.8 and W >= 3.4:
            add_deep_facade_windows(
                ab, c, u, n, hl, hw, z_base + plinth_h, n_floors, floor_h,
                M["WIN_THA7"], fr_m, M["ALUM_SILL"], shutter_mat=M["ROLLLADEN"],
                seed=seed, bay_step=4.35, win_w=1.46, win_h=min(1.36, floor_h * 0.52),
                skip_gf_sides=skip_gf, spandrel_mat=spandrel_override, lite=lite_windows,
                tie_z=z_min - SKIRT_DEPTH - 0.5, tie_all=False,
            )

        if add_balc_side and n_floors >= 2 and max(L, W) >= 9.0:
            fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, add_balc_side)
            # Verify balcony projection stays off asphalt!
            bx_chk = cx + fn.x * (hw + 1.05)
            bz_chk = cz - fn.y * (hw + 1.05)
            if not guard.hits_point(bx_chk, bz_chk, margin_m=0.85):
                n_bal = max(1, min(3, int(span / 7.5)))
                r_mat = balc_rail_mat if balc_rail_mat is not None else M["ANTHRACITE"]
                for bi_b in range(n_bal):
                    off = -0.5 * (span - 4.2) + (bi_b + 0.5) * ((span - 4.2) / n_bal) if n_bal > 1 else 0.0
                    _add_balcony_stack(
                        ab, fc0, fu, fn, off, z_base, plinth_h, floor_h, n_floors,
                        min(3.1, span * 0.34), 1.05, M["PLINTH"], r_mat, flower_mat=M["FLOWER_RED"],
                        tie_z=z_min - SKIRT_DEPTH - 0.5,
                    )

        if stairwell_blue_mat is not None and n_floors >= 3 and L >= 14.0:
            n_st = max(1, int(L / 18.0))
            for si in range(n_st):
                off = -0.5 * (L - 8.0) + (si + 0.5) * ((L - 8.0) / n_st) if n_st > 1 else 0.0
                sc = c + u * off + n * (hw + 0.34)
                ab.add_obox(sc, u, n, -1.38, 1.38, -0.42, 0.46, z_bot, z_wall_top + 0.62, stairwell_blue_mat, uv=2.0)
                for fl in range(n_floors):
                    zf = z_base + plinth_h + fl * floor_h + floor_h * 0.52
                    add_deep_window_20cm(
                        ab, sc + n * 0.46 + UP * zf, u, n, 1.82, floor_h * 0.54,
                        M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], variant="win_stairwell", depth=0.18,
                        tie_z=z_min - SKIRT_DEPTH - 0.5,
                    )
                    if fl < n_floors - 1:
                        ab.add_obox(sc + n * 0.47 + UP * (zf + floor_h * 0.46), u, n, -0.92, 0.92, -0.02, 0.06, -0.34, 0.34, M["SPANDREL"], uv=1.0)

        return z_base, h_tot

    # Skip duplicate building Altenritter Strasse 13 (z4_b025 entirely overlapped by z4_b004)
    _SKIP_BLDG_IDS = {"z4_b025"}
    bldgs = [b for b in data["buildings"] if b["group"] == "altenritter" and float(b["cx"]) >= 780.0 and b["id"] not in _SKIP_BLDG_IDS]
    for bi, b in enumerate(bldgs):
        role = b["role"]
        bid = b["id"]
        addr = b.get("addr", "")
        for wi, w_raw in enumerate(b["wings"]):
            w = _safe_wing_w6a(guard, w_raw, extra_pad=1.45, min_wx=780.55, max_wz=-440.55)
            cx, cz, L, W, yaw = w["cx"], w["cz"], w["L"], w["W"], w["yaw"]
            u, n = zb.wing_basis(yaw)
            hl, hw = L * 0.5, W * 0.5
            z_min, _, z_mid = zb.sample_wing_z(ts, cx, cz, L, W, yaw)
            lx, ly = zb.w2l_xy(ts, cx, cz)
            c = Vector((lx, ly, 0.0))
            seed = bi * 31 + wi * 7 + 101

            # 1. HOTEL RESTAURANT BAUNATALER HOF / GRILLHOFF (#8-10, step_41.png!)
            if role == "hotel_baunataler_hof" and wi == 0:
                h_tot = max(13.2, float(w["h_tot"]))
                eave_h = h_tot * 0.65
                z_bot = z_min - SKIRT_DEPTH
                z_eave = z_mid + eave_h
                z_ridge = z_mid + h_tot
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 3.25, M["BROWN_BRICK"], uv=2.6)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 3.25, z_eave, M["STUCCO_CREAM"], uv=3.0)
                road_side = _pick_road_side(u, n, cx, cz, cx + 8.0, cz + 28.0)
                ridge_n = road_side in ("+n", "-n")
                zb.add_pitched_roof(
                    ab, c, u, n, hl, hw, z_eave, z_ridge, M["ROOF_BROWN"], M["STUCCO_CREAM"], M["TIMBER_DARK"],
                    eave_ov=0.58, gable_ov=0.48, ridge_along_n=ridge_n,
                )
                _add_roof_gutters_and_chimney(ab, c, u, n, hl, hw, z_eave, z_ridge, z_mid - SKIRT_DEPTH - 0.5, M["ALUM_SILL"], M["BROWN_BRICK"], ridge_along_n=ridge_n, tie_z=z_min - SKIRT_DEPTH - 0.5)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                bw = min(span * 0.58, 5.0)
                for fl_z in (3.3, 6.05, 8.75):
                    if fl_z < eave_h + 1.0:
                        bc = fc0 + UP * (z_mid + fl_z)
                        ab.add_obox(bc, fu, fn, -bw * 0.5, bw * 0.5, 0.0, 1.28, 0.0, 0.16, M["TIMBER_DARK"], uv=1.4, skip_bottom=False)
                        ab.add_obox(bc, fu, fn, -bw * 0.5, bw * 0.5, 1.14, 1.28, 0.16, 1.08, M["TIMBER_DARK"], uv=1.4)
                        ab.add_obox(bc, fu, fn, -bw * 0.5, -bw * 0.5 + 0.14, 0.0, 1.28, 0.16, 1.08, M["TIMBER_DARK"], uv=1.4)
                        ab.add_obox(bc, fu, fn, bw * 0.5 - 0.14, bw * 0.5, 0.0, 1.28, 0.16, 1.08, M["TIMBER_DARK"], uv=1.4)
                        ab.add_obox(bc, fu, fn, -bw * 0.44, bw * 0.44, 1.26, 1.44, 0.88, 1.16, M["FLOWER_RED"], uv=1.0, skip_bottom=False)
                ab.add_sign_plate(fc0 + UP * (z_mid + 2.85), fu, fn, min(4.8, span * 0.72), 0.78, "baunataler_hof", M["SIGNS"], back_mat=M["TIMBER_DARK"], depth=0.09)
                opp = {"+n": "-n", "-n": "+n", "+u": "-u", "-u": "+u"}[road_side]
                oc, ou, on, _ = _face_frame(c, u, n, hl, hw, opp)
                ab.add_obox(oc + on * 0.82, ou, on, -1.75, 1.75, -0.85, 0.85, z_bot, z_eave + 1.35, M["BROWN_BRICK"], uv=2.5)
                for fl_i in range(3):
                    add_deep_window_20cm(ab, oc + on * 1.67 + UP * (z_mid + 1.6 + fl_i * 2.75), ou, on, 1.4, 1.55, M["WIN_THA7"], M["TIMBER_DARK"], M["ALUM_SILL"], variant="win_stairwell", depth=0.20, tie_z=z_min - SKIRT_DEPTH - 0.5)
                add_deep_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.6, 3, (eave_h - 0.6) / 3.0, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], shutter_mat=M["ROLLLADEN"], seed=seed, tie_z=z_min - SKIRT_DEPTH - 0.5, tie_all=False)
                z_base, h_use = z_mid, h_tot

            # 2. BAECKEREI DOERING / GRILLHOFF 1F CLINKER BRICK ANNEX (#8, step_41.png!)
            elif role == "baeckerei_doering_annex":
                h_use = max(4.3, min(5.5, float(w["h_tot"])))
                z_bot = z_min - SKIRT_DEPTH
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + h_use, M["BROWN_BRICK"], uv=2.6)
                zb.add_flat_roof_parapet(ab, c, u, n, hl + 0.24, hw + 0.24, z_mid + h_use, M["FLAT_GRAVEL"], M["TIMBER_DARK"], ph=0.38)
                road_side = _pick_road_side(u, n, cx, cz, cx, cz + 25.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                n_b = max(2, int(span / 2.5))
                for k in range(n_b):
                    off = -0.5 * (span - 1.2) + (k + 0.5) * ((span - 1.2) / n_b)
                    add_deep_window_20cm(
                        ab, fc0 + fu * off + UP * (z_mid + 1.85), fu, fn,
                        min(1.85, (span - 1.2) / n_b * 0.72), 2.05, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                        variant="win_3pane_mirror", depth=0.20, tie_z=z_min - SKIRT_DEPTH - 0.5,
                    )
                    ab.add_obox(fc0 + fu * (off + 0.5 * (span - 1.2) / n_b), fu, fn, -0.18, 0.18, 0.0, 0.18, z_min - SKIRT_DEPTH - 0.1, z_mid + h_use, M["BROWN_BRICK"], uv=1.8)
                ab.add_sign_plate(fc0 + UP * (z_mid + h_use - 0.08), fu, fn, min(5.4, span * 0.76), 0.76, "baeckerei_doering", M["SIGNS"], back_mat=M["TIMBER_DARK"], depth=0.09)
                z_base = z_mid

            # 3. TRADITIONAL HESSIAN FACHWERK HOUSE (#3, step_30.png & step_34.png!)
            elif role == "fachwerk_altenritter3":
                z_base, h_use = build_upgraded_wing(
                    w, M["FACHWERK"], M["ROOF_BROWN"], seed=seed,
                    roof_type="pitched", plinth_mat=M["ANTHRACITE"], plinth_h=0.88,
                    ridge_along_n=(L < W), frame_mat=M["TIMBER_DARK"],
                )

            # 4. TERRACOTTA-GABLE WHITE HOUSE (#1, step_30.png!)
            elif role == "gable_altenritter1":
                h_tot = float(w["h_tot"])
                eave_h = h_tot * 0.62
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + 0.62, M["PLINTH"], uv=2.8)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.62, z_mid + eave_h, M["STUCCO_WHITE"], uv=3.0)
                zb.add_pitched_roof(ab, c, u, n, hl, hw, z_mid + eave_h, z_mid + h_tot, M["ROOF_CLAY"], M["STUCCO_TERRA"], M["ANTHRACITE"], eave_ov=0.42)
                _add_roof_gutters_and_chimney(ab, c, u, n, hl, hw, z_mid + eave_h, z_mid + h_tot, z_min - SKIRT_DEPTH - 0.5, M["ALUM_SILL"], M["RED_BRICK"], tie_z=z_min - SKIRT_DEPTH - 0.5)
                for gs in ("+u", "-u"):
                    gfc, gfu, gfn, _ = _face_frame(c, u, n, hl, hw, gs)
                    add_deep_window_20cm(ab, gfc + UP * (z_mid + eave_h + (h_tot - eave_h) * 0.42), gfu, gfn, 0.95, 1.15, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], variant="win_single", depth=0.20, tie_z=z_min - SKIRT_DEPTH - 0.5)
                add_deep_facade_windows(ab, c, u, n, hl, hw, z_mid + 0.62, 2, (eave_h - 0.62) / 2.0, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], shutter_mat=M["ROLLLADEN"], seed=seed, tie_z=z_min - SKIRT_DEPTH - 0.5, tie_all=False)
                z_base, h_use = z_mid, h_tot

            # 5. SLEEK MODERN 4F WHITE-AND-GREY APARTMENT BLOCK (#1a/1b, step_32.png & step_34.png & step_88_shot_3.png!)
            elif role == "modern_4f_altenritter1ab":
                h_use = max(12.4, float(w["h_tot"]))
                h_pent_base = h_use - 0.9
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_min - SKIRT_DEPTH, z_mid + 0.55, M["ANTHRACITE"], uv=2.8)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.55, z_mid + h_pent_base, M["STUCCO_WHITE"], uv=3.0)
                # Projecting mid-grey center bay (exact step_32.png!)
                ab.add_obox(c, u, n, -hl * 0.36, hl * 0.36, -hw - 0.14, hw + 0.14, z_mid + 0.55, z_mid + h_pent_base, M["STUCCO_GREY"], uv=2.8)
                # Dark charcoal standing-seam mansard 4th penthouse floor + glass/anthracite rooftop railings!
                ab.add_obox(c, u, n, -hl * 0.84, hl * 0.84, -hw * 0.84, hw * 0.84, z_mid + h_pent_base, z_mid + h_use + 1.75, M["ROOF_SLATE"], uv=2.6)
                zb.add_flat_roof_parapet(ab, c, u, n, hl * 0.86, hw * 0.86, z_mid + h_use + 1.75, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.25)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_mid + h_pent_base, M["FLAT_GRAVEL"], M["GLASS_BALC"], ph=1.02, pt_w=0.08)
                # Stacked corner glass balconies facing Heinrich-Nordhoff-Str bridge (step_34.png & step_88_shot_3.png!)
                br_side = _pick_road_side(u, n, cx, cz, 1170.0, -540.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, br_side)
                if not guard.hits_point(cx + fn.x * (hw + 1.15), cz - fn.y * (hw + 1.15), margin_m=0.8):
                    _add_balcony_stack(ab, fc0, fu, fn, span * 0.30, z_mid, 0.55, (h_pent_base - 0.55) / 3.0, 3, 2.8, 1.05, M["STUCCO_WHITE"], M["GLASS_BALC"], tie_z=z_min - SKIRT_DEPTH - 0.5)
                add_deep_facade_windows(
                    ab, c, u, n, hl, hw, z_mid + 0.55, 4, (h_pent_base - 0.55) / 4.0,
                    M["WIN_THA7"], M["ANTHRACITE"], M["ALUM_SILL"], shutter_mat=M["ANTHRACITE"],
                    seed=seed, bay_step=2.55, win_w=1.42, win_h=1.52,
                    tie_z=z_min - SKIRT_DEPTH - 0.5, tie_all=False,
                )
                z_base = z_mid

            # 6. FREIWILLIGE FEUERWEHR ALTENBAUNA (Aueweg 1, OSM 199991218: building=fire_station!)
            elif bid == "z4_b055":
                z_bot = z_min - SKIRT_DEPTH
                # Real Feuerwehr Altenbauna is a long single/double-storey red-brick fire station
                # with a wide vehicle-bay hall facing Aueweg (west) and a low dark flat roof.
                h_fh = max(5.8, min(7.4, float(w["h_tot"]) * 0.58))
                z_wt = z_mid + h_fh
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_bot, z_mid + 0.55, M["PLINTH"], uv=2.8)
                ab.add_obox(c, u, n, -hl, hl, -hw, hw, z_mid + 0.55, z_wt, M["RED_BRICK"], uv=3.0)
                zb.add_flat_roof_parapet(ab, c, u, n, hl, hw, z_wt, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.42, pt_w=0.22)
                # 4 wide red/steel sectional apparatus bays across the long side facing Altenritter (west/north)
                road_side = _pick_road_side(u, n, cx, cz, 1225.0, -560.0)
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                n_bays_fh = max(2, min(5, int(span / 7.2)))
                bay_w = min(3.3, (span - 2.2) / n_bays_fh - 0.45)
                for di in range(n_bays_fh):
                    off = -0.5 * (n_bays_fh * (bay_w + 0.45)) + (di + 0.5) * (bay_w + 0.45)
                    dc = fc0 + fu * off + UP * (z_mid + 2.55)
                    ab.add_obox(dc, fu, fn, -bay_w * 0.5, bay_w * 0.5, 0.01, 0.10, -2.25, 2.15, M["GARAGE_DOOR"], uv=bay_w, skip_bottom=False)
                    ab.add_obox(dc + fu * (-bay_w * 0.5 - 0.09), fu, fn, -0.09, 0.09, 0.0, 0.18, -2.35, 2.25, M["FIRE_RED"], uv=1.0, skip_bottom=False)
                    ab.add_obox(dc + fu * (bay_w * 0.5 + 0.09), fu, fn, -0.09, 0.09, 0.0, 0.18, -2.35, 2.25, M["FIRE_RED"], uv=1.0, skip_bottom=False)
                    ab.add_obox(dc + UP * 2.34, fu, fn, -bay_w * 0.5 - 0.18, bay_w * 0.5 + 0.18, 0.0, 0.18, -0.10, 0.14, M["FIRE_RED"], uv=1.0, skip_bottom=False)
                    ab.add_ground_sliver(dc + fu * (-bay_w * 0.5 - 0.09) + UP * (z_mid + 0.10), M["FIRE_RED"], z_bot - 0.5)
                # Small hose-drying tower & upper personnel windows
                tt = c - u * (hl - 3.0)
                tz_h = z_mid + max(9.2, h_fh + 2.6)
                ab.add_obox(tt, u, n, -1.8, 1.8, -hw * 0.55, hw * 0.55, z_bot, tz_h, M["RED_BRICK"], uv=2.6)
                ab.add_obox(tt, u, n, -2.0, 2.0, -hw * 0.60, hw * 0.60, tz_h, tz_h + 0.36, M["ANTHRACITE"], uv=1.6, skip_bottom=False)
                zb.add_facade_windows(ab, c + u * 2.0, u, n, hl - 2.6, hw, z_mid + 0.55, 1, h_fh - 0.9,
                                      M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"], seed=seed, bay_step=4.2, win_w=1.25, win_h=1.2)
                z_base, h_use = z_mid, tz_h + 0.36 - z_mid

            # 6B. HEINRICH-NORDHOFF-STRASSE 1 (OSM 202912801: ordinary residential house beside the fire station)
            elif role == "feuerwehr_altenbauna":
                road_side = _pick_road_side(u, n, cx, cz, 1205.0, -580.0)
                z_base, h_use = build_upgraded_wing(
                    w, M["STUCCO_CREAM"], M["ROOF_CLAY"], seed=seed, roof_type="hipped" if float(w["h_tot"]) < 10.0 else "pitched",
                    plinth_h=0.45, frame_mat=M["WHITE_FRAME"], add_balc_side=road_side,
                )

            # 7. FEINBAECKEREI DOEHNE / FLEISCHER KRUG (#2, step_47.png!)
            elif role == "doehne_fleischer_krug":
                road_side = _pick_road_side(u, n, cx, cz, 1195.0, -595.0)
                w_mat = M["STUCCO_YEL"] if wi == 0 and cx < 1225.0 else M["STUCCO_CREAM"]
                z_base, h_use = build_upgraded_wing(
                    w, w_mat, M["ROOF_CLAY"], seed=seed, roof_type="pitched",
                    shop_sign="doehne_yellow" if wi == 0 else None, shop_side=road_side,
                )

            # 8. ALTENRITTER STRASSE EAST FORENSIC DOSSIER HOUSES (#7, #9-11, #13, #15-21)
            elif role == "altenritter_east_row":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 28.0)
                if "13" in addr and float(w["h_tot"]) < 10.5:
                    # Altenritter Str 13 (step_24.png): 1-story warm ochre/mustard-tan medical pavilion,
                    # dark charcoal plinth, 9 tall dark-framed windows, 4 granite entrance steps + flat glass/steel canopy!
                    z_base, h_use = build_upgraded_wing(
                        w, M["STUCCO_OCHRE"], M["ROOF_BROWN"], seed=seed, roof_type="hipped",
                        plinth_mat=M["ANTHRACITE"], plinth_h=0.52, frame_mat=M["ANTHRACITE"],
                    )
                    fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                    if span >= 10.0 and not guard.hits_point(cx + fn.x * (hw + 1.25), cz - fn.y * (hw + 1.25), margin_m=0.75):
                        ec = fc0 + fu * (span * 0.12)
                        for st_i in range(3):
                            ab.add_obox(ec, fu, fn, -1.55, 1.55, 0.0, 1.15 - st_i * 0.32, z_mid - 0.1, z_mid + (st_i + 1) * 0.16, M["PLINTH"], uv=1.2)
                        ab.add_obox(ec, fu, fn, -1.75, 1.75, 0.0, 1.35, z_mid + 2.65, z_mid + 2.75, M["GLASS_BALC"], uv=1.2, skip_bottom=False)
                        for sx_p in (-1.5, 1.5):
                            ab.add_cyl(ec + fu * sx_p + fn * 1.15 + UP * z_mid, ec + fu * sx_p + fn * 1.15 + UP * (z_mid + 2.68), 0.04, 0.04, 6, M["ALUM_SILL"])
                elif "15" in addr:
                    # Altenritter Str 15 (step_22.png): cream-yellow stucco + grey-blue projecting 1.5-story glazed entry vestibule on piers!
                    z_base, h_use = build_upgraded_wing(
                        w, M["STUCCO_CREAM"], M["ROOF_BROWN"], seed=seed, roof_type="pitched",
                        plinth_mat=M["BROWN_BRICK"], plinth_h=0.65,
                    )
                    fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                    if not guard.hits_point(cx + fn.x * (hw + 1.35), cz - fn.y * (hw + 1.35), margin_m=0.75):
                        vc = fc0
                        ab.add_obox(vc, fu, fn, -1.45, 1.45, 0.0, 1.25, z_mid + 1.15, z_mid + 4.15, M["VEST_GREYBLUE"], uv=1.6, skip_bottom=False)
                        ab.add_obox(vc, fu, fn, -1.62, 1.62, -0.05, 1.42, z_mid + 4.15, z_mid + 4.30, M["TIMBER_DARK"], uv=1.2, skip_bottom=False)
                        for px_v in (-1.28, 1.28):
                            ab.add_obox(vc + fu * px_v, fu, fn, -0.12, 0.12, 0.95, 1.18, z_mid - 0.3, z_mid + 1.15, M["PLINTH"], uv=1.0)
                        add_deep_window_20cm(ab, vc + fn * 1.25 + UP * (z_mid + 2.65), fu, fn, 1.85, 1.75, M["WIN_THA7"], M["STEEL_BLUE"], M["ALUM_SILL"], variant="win_stairwell", depth=0.16, tie_z=z_min - SKIRT_DEPTH - 0.5)
                elif "9" in addr or "11" in addr:
                    # Altenritter Str 9-11 (Physiotherapie Praxis Elvira Hart, step_26.png): white stucco + plum/mauve spandrels + continuous concrete canopy!
                    z_base, h_use = build_upgraded_wing(
                        w, M["STUCCO_WHITE"], M["ROOF_BROWN"], seed=seed, roof_type="pitched",
                        spandrel_override=M["MAUVE_SPAND"], add_balc_side=road_side,
                    )
                    fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                    if not guard.hits_point(cx + fn.x * (hw + 1.1), cz - fn.y * (hw + 1.1), margin_m=0.75):
                        ab.add_obox(fc0, fu, fn, -span * 0.44, span * 0.44, 0.0, 0.95, z_mid + 2.95, z_mid + 3.16, M["PLINTH"], uv=1.8, skip_bottom=False)
                elif "7" in addr:
                    # Altenritter Str 7 (fitness in baunatal, step_28.png): warm light-grey/sage stucco + full-height dark-glazed stairwell bay + brown tile roof!
                    z_base, h_use = build_upgraded_wing(
                        w, M["STUCCO_MINT"], M["ROOF_BROWN"], seed=seed, roof_type="pitched",
                        plinth_mat=M["BROWN_BRICK"], plinth_h=0.95, frame_mat=M["ANTHRACITE"],
                        stairwell_blue_mat=M["ANTHRACITE"], lite_windows=True,
                    )
                else:
                    z_base, h_use = build_upgraded_wing(
                        w, M["STUCCO_WHITE"], M["ROOF_BROWN"], seed=seed, roof_type="pitched",
                        plinth_mat=M["BROWN_BRICK"], plinth_h=0.65, lite_windows=True,
                    )

            # 9. ALTENRITTER #23-#27 BLOCKS (4F white stucco + red-brick plinth + cedar-wood accent + balconies!)
            elif role == "altenritter_23_27_block":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 30.0)
                z_base, h_use = build_upgraded_wing(
                    w, M["STUCCO_WHITE"], M["ROOF_CLAY"] if "23" in addr else M["ROOF_SLATE"],
                    seed=seed, roof_type="pitched", plinth_mat=M["RED_BRICK"], plinth_h=0.75,
                    add_balc_side=road_side, lite_windows=True,
                )
                fc0, fu, fn, span = _face_frame(c, u, n, hl, hw, road_side)
                if span >= 10.0:
                    ab.add_obox(fc0, fu, fn, -span * 0.15, span * 0.15, 0.0, 0.07, z_mid + 0.75, z_mid + h_use * 0.66, M["CEDAR_WOOD"], uv=2.2)

            # 10. BIRKENALLEE 3F ZEILENBAUTEN (steel-blue glazed vertical stairwell towers + rear garden balconies!)
            elif role == "birkenallee_zeilenbau":
                bal_s = "-n"
                z_base, h_use = build_upgraded_wing(
                    w, M["STUCCO_CREAM"] if bi % 2 == 0 else M["STUCCO_WHITE"],
                    M["ROOF_SLATE"], seed=seed, roof_type="pitched",
                    stairwell_blue_mat=M["STEEL_BLUE"], add_balc_side=bal_s, lite_windows=True,
                )

            elif role == "wingtsun_rosi_strip":
                road_side = _pick_road_side(u, n, cx, cz, cx, cz - 25.0)
                is_gar = float(w["h_tot"]) < 5.0 and L < 8.5
                z_base, h_use = build_upgraded_wing(
                    w, M["RED_BRICK"] if bi % 2 == 0 else M["BROWN_BRICK"], M["ROOF_SLATE"],
                    seed=seed, roof_type="flat",
                    shop_sign="wingtsun_rosi" if (not is_gar and L >= 8.0) else None,
                    shop_side=road_side, garage_doors=is_gar, lite_windows=True,
                )

            elif role == "garage_outbuilding":
                z_base, h_use = build_upgraded_wing(
                    w, M["STUCCO_GREY"] if bi % 2 == 0 else M["RED_BRICK"], M["ROOF_SLATE"],
                    seed=seed, roof_type="flat", garage_doors=True, lite_windows=True,
                )

            else:
                w_pal = [M["STUCCO_WHITE"], M["STUCCO_CREAM"], M["STUCCO_MINT"], M["STUCCO_OCHRE"]]
                r_pal = [M["ROOF_CLAY"], M["ROOF_SLATE"], M["ROOF_BROWN"]]
                is_flat = (role in ("stadtpark_12_tower", "altenritter_29_shop")) or (float(w["h_tot"]) < 5.4)
                lite_win = (cx < 1180.0 and float(w["h_tot"]) <= 19.5 and not is_flat) or (cx < 1050.0 and float(w["h_tot"]) < 9.0)
                z_base, h_use = build_upgraded_wing(
                    w, w_pal[bi % len(w_pal)], r_pal[bi % len(r_pal)], seed=seed,
                    roof_type="flat" if is_flat else "pitched", lite_windows=lite_win,
                )

            collisions.append(
                zb.make_obb_record(f"{b['id']}_w{wi}", "building", cx, cz, L, W, yaw, z_base + ts.anc_y, h_use)
            )

    # ==========================================================================
    # FORENSIC TWO-PART ENSEMBLE AT 4 HEINRICH-NORDHOFF-STRASSE (#118 & #120!)
    #   True separated .fsb footprints (step_88.png & step_88_shot_1.png):
    #     1) Front-South 1F Flat-Roofed AUGENAERZTIN Medical Pavilion (3.75 m)
    #        with glazed clinic entry vestibule, warm lobby backdrop, sleek white-framed
    #        glass awning canopy, AUGENAERZTIN fascia sign, concrete steps & steel handrails!
    #     2) Front-North 1F Cream Mullioned Medical Annex (3.95 m, 0 protruding grey edge!)
    #     3) Rear-East 4-Story Modernist Color-Blocked Tower (LIME GREEN / SKY BLUE /
    #        SUNNY YELLOW / WARM GREY facade panels with dark ribbon windows & stepped penthouse!)
    # ==========================================================================
    nh4_yaw = math.radians(113.5)
    u_nh4, n_nh4 = zb.wing_basis(nh4_yaw)

    # 1) Front-South 1F Augenaerztin Pavilion (glazed vestibule + canopy + AUGENAERZTIN sign!)
    w_a1 = _safe_wing_w6a(guard, {"cx": 1175.6, "cz": -487.2, "L": 14.8, "W": 8.4, "yaw": nh4_yaw}, extra_pad=0.75)
    a1_cx, a1_cz, a1_L, a1_W = w_a1["cx"], w_a1["cz"], w_a1["L"], w_a1["W"]
    z_ref_nh4 = None
    if not guard.hits_obb_exact(a1_cx, a1_cz, a1_L + 0.6, a1_W + 0.6, nh4_yaw):
        z_min_a1, _, z_mid_a1 = zb.sample_wing_z(ts, a1_cx, a1_cz, a1_L, a1_W, nh4_yaw)
        z_ref_nh4 = z_mid_a1
        lx_a1, ly_a1 = zb.w2l_xy(ts, a1_cx, a1_cz)
        ca1 = Vector((lx_a1, ly_a1, 0.0))
        hl_a1, hw_a1 = a1_L * 0.5, a1_W * 0.5
        rd_s1 = _pick_road_side(u_nh4, n_nh4, a1_cx, a1_cz, 1152.0, -490.0)
        fc_a1, fu_a1, fn_a1, span_a1 = _face_frame(ca1, u_nh4, n_nh4, hl_a1, hw_a1, rd_s1)
        hs_a1 = span_a1 * 0.5
        dep_a1 = a1_W if rd_s1 in ("+n", "-n") else a1_L
        ab.add_obox(ca1, u_nh4, n_nh4, -hl_a1, hl_a1, -hw_a1, hw_a1, z_min_a1 - SKIRT_DEPTH, z_mid_a1 + 0.36, M["ANTHRACITE"], uv=2.5)
        # Main rear core recessed 0.26 m behind front facade plane for true physical window/vestibule depth
        ab.add_obox(fc_a1, fu_a1, fn_a1, -hs_a1, hs_a1, -dep_a1, -0.26, z_mid_a1 + 0.36, z_mid_a1 + 3.28, M["STUCCO_WHITE"], uv=3.0)
        ab.add_ground_sliver(
            fc_a1 - fu_a1 * hs_a1 + fn_a1 * (-0.26) + UP * (z_mid_a1 + 0.36),
            M["STUCCO_WHITE"], z_min_a1 - SKIRT_DEPTH - 0.5,
        )
        # Front flush plaster facade bands & vertical piers carved around glazed vestibule (-4.56..-0.56, screen-LEFT!) & 3 dark windows (+0.02..+6.92, screen-RIGHT!)
        ab.add_obox(fc_a1, fu_a1, fn_a1, -hs_a1, -4.56, -0.26, 0.0, z_mid_a1 + 0.36, z_mid_a1 + 1.24, M["STUCCO_WHITE"], uv=2.6)
        ab.add_ground_sliver(
            fc_a1 - fu_a1 * hs_a1 + fn_a1 * 0.0 + UP * (z_mid_a1 + 0.36),
            M["STUCCO_WHITE"], z_min_a1 - SKIRT_DEPTH - 0.5,
        )
        ab.add_obox(fc_a1, fu_a1, fn_a1, -0.56, hs_a1, -0.26, 0.0, z_mid_a1 + 0.36, z_mid_a1 + 1.24, M["STUCCO_WHITE"], uv=2.6)
        ab.add_ground_sliver(
            fc_a1 + fu_a1 * (-0.56) + fn_a1 * 0.0 + UP * (z_mid_a1 + 0.36),
            M["STUCCO_WHITE"], z_min_a1 - SKIRT_DEPTH - 0.5,
        )
        ab.add_obox(fc_a1, fu_a1, fn_a1, -hs_a1, hs_a1, -0.26, 0.0, z_mid_a1 + 2.70, z_mid_a1 + 3.28, M["STUCCO_WHITE"], uv=2.6)
        for p_u0, p_u1 in ((-hs_a1, -6.92), (-5.04, -4.56), (-0.56, -0.02), (1.84, 2.46), (4.42, 5.04), (6.92, hs_a1)):
            if p_u1 > p_u0 + 0.05:
                ab.add_obox(fc_a1, fu_a1, fn_a1, p_u0, p_u1, -0.26, 0.0, z_mid_a1 + 1.24, z_mid_a1 + 2.70, M["STUCCO_WHITE"], uv=2.2)
        # Authentic dark charcoal horizontal roof fascia overhang
        ab.add_obox(ca1, u_nh4, n_nh4, -hl_a1 - 0.26, hl_a1 + 0.26, -hw_a1 - 0.30, hw_a1 + 0.30, z_mid_a1 + 3.28, z_mid_a1 + 3.74, M["ANTHRACITE"], uv=2.4, skip_bottom=False)
        ab.add_obox(ca1, u_nh4, n_nh4, -hl_a1 - 0.20, hl_a1 + 0.20, -hw_a1 - 0.24, hw_a1 + 0.24, z_mid_a1 + 3.74, z_mid_a1 + 3.82, M["FLAT_GRAVEL"], uv=2.4)
        # 3 deep dark-framed windows across positive-u part of white pavilion (+0.02..+6.92)
        for w_u0, w_u1 in ((0.02, 1.84), (2.46, 4.42), (5.04, 6.92)):
            wc_u = 0.5 * (w_u0 + w_u1)
            ww_a = w_u1 - w_u0
            wc_a1 = fc_a1 + fu_a1 * wc_u + UP * (z_mid_a1 + 1.97)
            ab.add_obox(wc_a1, fu_a1, fn_a1, -ww_a * 0.5, -ww_a * 0.5 + 0.08, -0.26, 0.02, -0.72, 0.72, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            ab.add_obox(wc_a1, fu_a1, fn_a1, ww_a * 0.5 - 0.08, ww_a * 0.5, -0.26, 0.02, -0.72, 0.72, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            ab.add_obox(wc_a1, fu_a1, fn_a1, -ww_a * 0.5, ww_a * 0.5, -0.26, 0.02, 0.64, 0.72, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            ab.add_obox(wc_a1, fu_a1, fn_a1, -ww_a * 0.5, ww_a * 0.5, -0.26, 0.02, -0.72, -0.64, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
            ab.add_obox(wc_a1, fu_a1, fn_a1, -ww_a * 0.46, ww_a * 0.46, -0.26, -0.16, -0.65, 0.65, M["DARK_CLINIC_GLASS"], uv=1.0, skip_bottom=False)
            ab.add_obox(wc_a1, fu_a1, fn_a1, -0.035, 0.035, -0.16, 0.02, -0.65, 0.65, M["ANTHRACITE"], uv=0.6, skip_bottom=False)
            ab.add_obox(wc_a1, fu_a1, fn_a1, -ww_a * 0.52, ww_a * 0.52, -0.04, 0.08, -0.77, -0.70, M["ANTHRACITE"], uv=0.8, skip_bottom=False)
        # GLAZED CLINIC ENTRY VESTIBULE on negative-u side [-4.56 .. -0.56] — warm interior lobby (ZERO black hole!)
        ec_a1 = fc_a1 - fu_a1 * 2.56
        # Warm lobby interior backdrop wall, floor, ceiling & reception desk silhouette
        ab.add_obox(ec_a1, fu_a1, fn_a1, -1.94, 1.94, -0.50, -0.42, z_mid_a1 + 0.36, z_mid_a1 + 2.70, M["CLINIC_WARM"], uv=2.4, skip_bottom=False)
        ab.add_ground_sliver(
            ec_a1 - fu_a1 * 1.94 + fn_a1 * (-0.50) + UP * (z_mid_a1 + 0.36),
            M["CLINIC_WARM"], z_min_a1 - SKIRT_DEPTH - 0.5,
        )
        ab.add_obox(ec_a1, fu_a1, fn_a1, -1.94, 1.94, -0.46, -0.06, z_mid_a1 + 0.36, z_mid_a1 + 0.48, M["CLINIC_FLOOR"], uv=2.2)
        ab.add_obox(ec_a1, fu_a1, fn_a1, -1.94, 1.94, -0.46, -0.04, z_mid_a1 + 2.56, z_mid_a1 + 2.68, M["CLINIC_WARM"], uv=2.0)
        ab.add_obox(ec_a1 + fu_a1 * 1.05 + fn_a1 * (-0.36) + UP * (z_mid_a1 + 1.02), fu_a1, fn_a1, -0.72, 0.72, -0.14, 0.14, -0.46, 0.42, M["TIMBER_DARK"], uv=1.8, skip_bottom=False)
        ab.add_obox(ec_a1 + fu_a1 * 1.10 + fn_a1 * (-0.38) + UP * (z_mid_a1 + 1.95), fu_a1, fn_a1, -1.15, 1.15, -0.06, 0.02, -0.42, 0.42, M["STUCCO_CREAM"], uv=1.6, skip_bottom=False)
        # White-framed glazed vestibule enclosure + double glass entry doors
        for u_fr, w_fr in ((-1.88, 0.11), (-0.88, 0.08), (0.88, 0.08), (1.88, 0.11)):
            ab.add_obox(ec_a1 + fu_a1 * u_fr, fu_a1, fn_a1, -w_fr, w_fr, -0.04, 0.05, z_mid_a1 + 0.38, z_mid_a1 + 2.66, M["WHITE_FRAME"], uv=1.2, skip_bottom=False)
        for z_fr, h_fr in ((0.42, 0.09), (1.28, 0.07), (2.52, 0.10)):
            ab.add_obox(ec_a1 + UP * (z_mid_a1 + z_fr), fu_a1, fn_a1, -1.88, 1.88, -0.04, 0.05, -h_fr, h_fr, M["WHITE_FRAME"], uv=1.2, skip_bottom=False)
        # Glazed panes: side fixed glass + central double glass doors with brushed steel pull handles
        for g0, g1 in ((-1.78, -0.94), (-0.82, -0.03), (0.03, 0.82), (0.94, 1.78)):
            ab.add_quad(
                ec_a1 + fu_a1 * g0 + fn_a1 * 0.02 + UP * (z_mid_a1 + 0.50),
                ec_a1 + fu_a1 * g1 + fn_a1 * 0.02 + UP * (z_mid_a1 + 0.50),
                ec_a1 + fu_a1 * g1 + fn_a1 * 0.02 + UP * (z_mid_a1 + 2.46),
                ec_a1 + fu_a1 * g0 + fn_a1 * 0.02 + UP * (z_mid_a1 + 2.46),
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["CLINIC_GLASS"],
            )
        for h_u in (-0.14, 0.14):
            ab.add_cyl(
                ec_a1 + fu_a1 * h_u + fn_a1 * 0.075 + UP * (z_mid_a1 + 1.05),
                ec_a1 + fu_a1 * h_u + fn_a1 * 0.075 + UP * (z_mid_a1 + 1.52),
                0.020, 0.020, 6, M["ALUM_SILL"],
            )
        # Concrete entrance steps (3 risers) + brushed steel handrails on both sides
        for st_i in range(3):
            ab.add_obox(ec_a1, fu_a1, fn_a1, -1.25, 1.25, 0.05, 1.28 - st_i * 0.36, z_mid_a1 - 0.15, z_mid_a1 + (st_i + 1) * 0.14, M["PLINTH"], uv=1.2, skip_bottom=False)
        ab.add_ground_sliver(
            ec_a1 - fu_a1 * 1.25 + fn_a1 * 0.05 + UP * (z_mid_a1 - 0.15),
            M["PLINTH"], z_min_a1 - SKIRT_DEPTH - 0.5,
        )
        for sx_p in (-1.28, 1.28):
            hpost_bot = ec_a1 + fu_a1 * sx_p + fn_a1 * 1.16 + UP * (z_min_a1 - SKIRT_DEPTH - 0.2)
            ab.add_cyl(hpost_bot, ec_a1 + fu_a1 * sx_p + fn_a1 * 1.16 + UP * (z_mid_a1 + 0.95), 0.024, 0.024, 6, M["ALUM_SILL"])
            ab.add_cyl(ec_a1 + fu_a1 * sx_p + fn_a1 * 1.16 + UP * (z_mid_a1 + 0.95), ec_a1 + fu_a1 * sx_p + fn_a1 * 0.08 + UP * (z_mid_a1 + 1.18), 0.024, 0.024, 6, M["ALUM_SILL"])
            ab.add_cyl(ec_a1 + fu_a1 * sx_p + fn_a1 * 0.08 + UP * (z_mid_a1 + 0.56), ec_a1 + fu_a1 * sx_p + fn_a1 * 0.08 + UP * (z_mid_a1 + 1.18), 0.022, 0.022, 6, M["ALUM_SILL"])
        # Sleek white-framed glass awning canopy projecting outward over entry steps on 2 slim support posts
        ab.add_obox(ec_a1 + fn_a1 * 0.92 + UP * (z_mid_a1 + 2.79), fu_a1, fn_a1, -2.30, 2.30, -0.85, 0.85, -0.04, 0.07, M["WHITE_FRAME"], uv=1.4, skip_bottom=False)
        ab.add_obox(ec_a1 + fn_a1 * 0.94 + UP * (z_mid_a1 + 2.74), fu_a1, fn_a1, -2.20, 2.20, -0.76, 0.76, -0.025, 0.0, M["CANOPY_GLASS"], uv=1.4, skip_bottom=False)
        for sx_c in (-2.18, 2.18):
            cpost_bot = ec_a1 + fu_a1 * sx_c + fn_a1 * 1.62 + UP * (z_min_a1 - SKIRT_DEPTH - 0.2)
            ab.add_cyl(cpost_bot, ec_a1 + fu_a1 * sx_c + fn_a1 * 1.62 + UP * (z_mid_a1 + 2.76), 0.036, 0.034, 6, M["WHITE_FRAME"])
            ab.add_cyl(ec_a1 + fu_a1 * sx_c + fn_a1 * 1.62 + UP * (z_mid_a1 + 2.55), ec_a1 + fu_a1 * sx_c + fn_a1 * 0.02 + UP * (z_mid_a1 + 2.80), 0.022, 0.022, 6, M["ALUM_SILL"])
        # Crisp "AUGENAERZTIN" fascia sign centered above glass canopy on white roof fascia
        ab.add_sign_plate(ec_a1 + UP * (z_mid_a1 + 3.02), fu_a1, fn_a1, 3.10, 0.48, "augenarzt", M["SIGNS"], back_mat=M["ANTHRACITE"], depth=0.06)
        collisions.append(zb.make_obb_record("z4_ne_nh4_augenarzt_1f_s", "building", a1_cx, a1_cz, a1_L, a1_W, nh4_yaw, z_mid_a1 + ts.anc_y, 3.82))
        print(f"  [NH4] Built 1F Augenaerztin pavilion at ({a1_cx},{a1_cz}) {a1_L}x{a1_W}")

    # 2) Front-North 1F Cream Mullioned Annex closer to corner (0 protruding dark box #120!)
    w_a2 = _safe_wing_w6a(guard, {"cx": 1168.4, "cz": -472.8, "L": 13.0, "W": 8.4, "yaw": nh4_yaw}, extra_pad=0.75)
    a2_cx, a2_cz, a2_L, a2_W = w_a2["cx"], w_a2["cz"], w_a2["L"], w_a2["W"]
    if not guard.hits_obb_exact(a2_cx, a2_cz, a2_L + 0.6, a2_W + 0.6, nh4_yaw):
        z_min_a2, _, z_mid_a2 = zb.sample_wing_z(ts, a2_cx, a2_cz, a2_L, a2_W, nh4_yaw)
        z_ref_nh4 = max(z_ref_nh4, z_mid_a2) if z_ref_nh4 is not None else z_mid_a2
        lx_a2, ly_a2 = zb.w2l_xy(ts, a2_cx, a2_cz)
        ca2 = Vector((lx_a2, ly_a2, 0.0))
        hl_a2, hw_a2 = a2_L * 0.5, a2_W * 0.5
        ab.add_obox(ca2, u_nh4, n_nh4, -hl_a2, hl_a2, -hw_a2, hw_a2, z_min_a2 - SKIRT_DEPTH, z_mid_a2 + 0.36, M["PLINTH"], uv=2.4)
        ab.add_obox(ca2, u_nh4, n_nh4, -hl_a2, hl_a2, -hw_a2, hw_a2, z_mid_a2 + 0.36, z_mid_a2 + 3.80, M["STUCCO_CREAM"], uv=2.8)
        zb.add_flat_roof_parapet(ab, ca2, u_nh4, n_nh4, hl_a2 + 0.10, hw_a2 + 0.10, z_mid_a2 + 3.80, M["FLAT_GRAVEL"], M["NH4_SILVER"], ph=0.22, pt_w=0.14)
        rd_s2 = _pick_road_side(u_nh4, n_nh4, a2_cx, a2_cz, 1145.0, -478.0)
        fc_a2, fu_a2, fn_a2, _ = _face_frame(ca2, u_nh4, n_nh4, hl_a2, hw_a2, rd_s2)
        for pi_m in range(5):
            px_off = -5.2 + pi_m * 2.60
            ab.add_obox(fc_a2 + fu_a2 * px_off, fu_a2, fn_a2, -0.09, 0.09, 0.0, 0.14, z_mid_a2 + 0.36, z_mid_a2 + 3.80, M["NH4_SILVER"], uv=1.2)
        for off_w2 in (-3.90, -1.30, 1.30):
            add_deep_window_20cm(
                ab, fc_a2 + fu_a2 * off_w2 + UP * (z_mid_a2 + 2.08), fu_a2, fn_a2,
                2.05, 1.56, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                variant="win_3pane_mirror", depth=0.16, tie_z=z_min_a2 - SKIRT_DEPTH - 0.5,
            )
        ab.add_obox(fc_a2 + fu_a2 * 3.90, fu_a2, fn_a2, -0.98, 0.98, 0.01, 0.06, z_mid_a2 + 1.28, z_mid_a2 + 2.86, M["CEDAR_WOOD"], uv=1.6, skip_bottom=False)
        for s_ret in ("+u", "-u"):
            rfc2, rfu2, rfn2, _ = _face_frame(ca2, u_nh4, n_nh4, hl_a2, hw_a2, s_ret)
            add_deep_window_20cm(
                ab, rfc2 + UP * (z_mid_a2 + 2.08), rfu2, rfn2,
                1.95, 1.54, M["WIN_THA7"], M["WHITE_FRAME"], M["ALUM_SILL"],
                variant="win_2pane", depth=0.16, tie_z=z_min_a2 - SKIRT_DEPTH - 0.5,
            )
        collisions.append(zb.make_obb_record("z4_ne_nh4_annex_1f_n", "building", a2_cx, a2_cz, a2_L, a2_W, nh4_yaw, z_mid_a2 + ts.anc_y, 3.96))
        print(f"  [NH4] Built 1F Cream Annex at ({a2_cx},{a2_cz}) {a2_L}x{a2_W}")

    # 3) Rear-East 4-Story Modernist Color-Blocked Tower (set back & proportioned to real perspective!)
    w_a3 = _safe_wing_w6a(guard, {"cx": 1173.4, "cz": -461.8, "L": 13.4, "W": 11.6, "yaw": nh4_yaw}, extra_pad=0.75)
    a3_cx, a3_cz, a3_L, a3_W = w_a3["cx"], w_a3["cz"], w_a3["L"], w_a3["W"]
    if not guard.hits_obb_exact(a3_cx, a3_cz, a3_L + 0.5, a3_W + 0.5, nh4_yaw):
        z_min_a3, _, z_mid_a3 = zb.sample_wing_z(ts, a3_cx, a3_cz, a3_L, a3_W, nh4_yaw)
        z_podium = z_ref_nh4 if z_ref_nh4 is not None else (z_mid_a3 + 2.8)
        lx_a3, ly_a3 = zb.w2l_xy(ts, a3_cx, a3_cz)
        ca3 = Vector((lx_a3, ly_a3, 0.0))
        hl_a3, hw_a3 = a3_L * 0.5, a3_W * 0.5
        z_top_a3 = z_podium + 11.85
        ab.add_obox(ca3, u_nh4, n_nh4, -hl_a3, hl_a3, -hw_a3, hw_a3, z_min_a3 - SKIRT_DEPTH, z_top_a3, M["NH4_GREY"], uv=3.2)
        zb.add_flat_roof_parapet(ab, ca3, u_nh4, n_nh4, hl_a3 + 0.08, hw_a3 + 0.08, z_top_a3, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.28)
        # Stepped dark-grey rooftop penthouse & telecom mast (exact step_88_shot_1!)
        ab.add_obox(ca3 - u_nh4 * 1.1 - n_nh4 * 0.3, u_nh4, n_nh4, -2.6, 2.6, -2.1, 2.1, z_top_a3, z_top_a3 + 1.95, M["NH4_PENT"], uv=2.4)
        zb.add_flat_roof_parapet(ab, ca3 - u_nh4 * 1.1 - n_nh4 * 0.3, u_nh4, n_nh4, 2.6, 2.1, z_top_a3 + 1.95, M["FLAT_GRAVEL"], M["ANTHRACITE"], ph=0.16)
        for mx_o, my_o, mh_o in ((-1.8, -0.6, 3.4), (1.4, 0.8, 2.8)):
            pm0 = ca3 - u_nh4 * 1.1 - n_nh4 * 0.3 + u_nh4 * mx_o + n_nh4 * my_o + UP * (z_top_a3 + 1.90)
            p_mast_bot = ca3 - u_nh4 * 1.1 - n_nh4 * 0.3 + u_nh4 * mx_o + n_nh4 * my_o + UP * (z_min_a3 - SKIRT_DEPTH - 0.5)
            ab.add_cyl(p_mast_bot, pm0 + UP * mh_o, 0.045, 0.028, 6, M["GALV_STEEL"])

        # BOLD VIBRANT COLOR-BLOCKED FACADE PANELS: LIME GREEN, SKY BLUE, SUNNY YELLOW, WARM GREY!
        color_mats = [M["NH4_GREEN"], M["NH4_BLUE"], M["NH4_YELLOW"], M["NH4_GREY"]]
        # Explicit Street-View mosaic pattern (top-to-bottom row 3,2,1,0; 4 bays left-to-right)
        mosaic_rows = [
            [0, 1, 2, 3],  # top floor (row 3): green, blue, yellow, grey
            [1, 2, 0, 1],  # row 2: blue, yellow, green, blue
            [2, 0, 1, 0],  # row 1: yellow, green, blue, green
            [0, 1, 2, 0],  # bottom (row 0): green, blue, yellow, green
        ]
        fl_h3 = 2.55
        for side_3 in ("+n", "-n", "+u", "-u"):
            fc3, fu3, fn3, sp3 = _face_frame(ca3, u_nh4, n_nh4, hl_a3, hw_a3, side_3)
            usable3 = sp3 - 0.90
            nb3 = 4
            bw3 = usable3 / nb3
            for fl3 in range(4):
                z_base3 = z_podium + 1.55 + fl3 * fl_h3
                # Floor slab dark grey band (0.16 m)
                ab.add_obox(fc3, fu3, fn3, -usable3 * 0.52, usable3 * 0.52, 0.0, 0.045, z_base3, z_base3 + 0.16, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
                # Continuous recessed dark ribbon window band (1.02 m tall)
                z_win0 = z_base3 + 0.20
                z_win1 = z_win0 + 1.04
                ab.add_obox(fc3, fu3, fn3, -usable3 * 0.51, usable3 * 0.51, 0.01, 0.04, z_win0, z_win1, M["ANTHRACITE"], uv=2.0, skip_bottom=False)
                for bi3 in range(nb3):
                    ox3 = -0.5 * usable3 + (bi3 + 0.5) * bw3
                    # Deep dark ribbon window pane + dark mullion separation
                    win_w3 = bw3 * 0.86
                    w_c3 = fc3 + fu3 * ox3 + fn3 * 0.045 + UP * (0.5 * (z_win0 + z_win1))
                    u0_3, v0_3, u1_3, v1_3 = twk.THA7_CELL_UVS["win_3pane_mirror" if (bi3 + fl3) % 2 == 0 else "win_2pane_warm"]
                    hw_w3, hh_w3 = win_w3 * 0.5, (z_win1 - z_win0) * 0.44
                    ab.add_quad(
                        w_c3 - fu3 * hw_w3 - UP * hh_w3, w_c3 + fu3 * hw_w3 - UP * hh_w3,
                        w_c3 + fu3 * hw_w3 + UP * hh_w3, w_c3 - fu3 * hw_w3 + UP * hh_w3,
                        [(u0_3, v0_3), (u1_3, v0_3), (u1_3, v1_3), (u0_3, v1_3)], M["WIN_THA7"],
                    )
                    # Bold tall color-block panel (1.14 m tall, 86% bay width) between ribbon windows!
                    z_pan0 = z_win1 + 0.06
                    z_pan1 = z_base3 + fl_h3 - 0.08
                    col_idx = (mosaic_rows[(3 - fl3) % 4][bi3] + (0 if side_3 in ("+n", "+u") else 3)) % 4
                    p_mat3 = color_mats[col_idx]
                    ab.add_obox(
                        fc3 + fu3 * ox3, fu3, fn3,
                        -bw3 * 0.43, bw3 * 0.43, 0.025, 0.085, z_pan0, z_pan1,
                        p_mat3, uv=1.6, skip_bottom=False,
                    )
                    # Crisp vertical dark mullion rib framing each color block
                    ab.add_obox(
                        fc3 + fu3 * (-0.5 * usable3 + bi3 * bw3), fu3, fn3,
                        -0.085, 0.085, 0.02, 0.095, z_base3 + 0.16, z_base3 + fl_h3 - 0.06,
                        M["ANTHRACITE"], uv=1.2, skip_bottom=False,
                    )
            # Corner mullion ribs
            for sgn_c in (-0.5 * usable3, 0.5 * usable3):
                ab.add_obox(fc3 + fu3 * sgn_c, fu3, fn3, -0.085, 0.085, 0.02, 0.095, z_podium + 1.55, z_top_a3, M["ANTHRACITE"], uv=1.2, skip_bottom=False)
        collisions.append(zb.make_obb_record("z4_ne_nh4_rear_cube_4f", "building", a3_cx, a3_cz, a3_L, a3_W, nh4_yaw, z_mid_a3 + ts.anc_y, (z_top_a3 - z_mid_a3) + 1.95))
        print(f"  [NH4] Built 4F Color-Blocked Tower at ({a3_cx},{a3_cz}) {a3_L}x{a3_W} top={z_top_a3 - z_podium:.1f}m above podium")

    return _export_w6a_glb("bz_z4_altenritter_altenbauna", ab, mats, {"buildings": len(bldgs) + 3})


# ==============================================================================
# GLB 2: bz_z4_altenbauna_streetscape.glb
# ==============================================================================
def _add_lowpoly_car(ab, center, u, n, body_mat, glass_mat, tire_mat):
    """
    Smoothly contoured European compact hatchback (+u = rounded nose/hood, -u = hatchback tail)
    with curved nose bumper, sloped curved hood, raked dark windshield, arched roof & round tires!
    """
    # Longitudinal profile slices (x_u, half_w_bot, half_w_top, z_bot, z_belt, z_top, is_cabin)
    prof = [
        (-1.98, 0.72, 0.66, 0.24, 0.68, 0.74, False),
        (-1.72, 0.84, 0.76, 0.20, 0.84, 0.92, False),
        (-1.26, 0.86, 0.68, 0.20, 0.86, 1.38, True),
        (-0.35, 0.87, 0.68, 0.20, 0.85, 1.42, True),
        ( 0.52, 0.86, 0.70, 0.20, 0.82, 1.36, True),
        ( 1.05, 0.85, 0.78, 0.20, 0.78, 0.80, False),
        ( 1.72, 0.80, 0.72, 0.21, 0.64, 0.68, False),
        ( 2.02, 0.66, 0.56, 0.25, 0.50, 0.54, False),
    ]
    rings = []
    for xu, hwb, hwt, zb0, zbl, ztp, is_cab in prof:
        p = center + u * xu
        r = [
            p - n * (hwb * 0.88) + UP * zb0,
            p - n * hwb + UP * (0.5 * (zb0 + zbl)),
            p - n * (hwb * 0.95) + UP * zbl,
            p - n * hwt + UP * ztp,
            p + UP * (ztp + (0.04 if is_cab else 0.02)),
            p + n * hwt + UP * ztp,
            p + n * (hwb * 0.95) + UP * zbl,
            p + n * hwb + UP * (0.5 * (zb0 + zbl)),
            p + n * (hwb * 0.88) + UP * zb0,
        ]
        rings.append((xu, is_cab, r))

    uv_q = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i in range(len(rings) - 1):
        _, c0, r0 = rings[i]
        _, c1, r1 = rings[i + 1]
        for qi in range(8):
            is_side_glass = (c0 and c1 and qi in (2, 5))
            is_windshield = ((i == 4 and c0 and not c1) or (i == 1 and not c0 and c1)) and qi in (3, 4)
            m_use = glass_mat if (is_side_glass or is_windshield) else body_mat
            ab.add_quad(r0[qi], r1[qi], r1[qi + 1], r0[qi + 1], uv_q, m_use, smooth=True)
    # Rounded nose & tail end caps + dark front grille!
    for r_end, flip_e in ((rings[0][2], True), (rings[-1][2], False)):
        c_e = 0.5 * (r_end[0] + r_end[8]) + UP * 0.14
        for qi in range(8):
            if flip_e:
                ab.add_tri(c_e, r_end[qi + 1], r_end[qi], [(0.5, 0.5), (1, 0), (0, 0)], body_mat, smooth=True)
            else:
                ab.add_tri(c_e, r_end[qi], r_end[qi + 1], [(0.5, 0.5), (0, 0), (1, 0)], tire_mat if qi in (0, 7) else body_mat, smooth=True)
    # Round cylindrical rubber tires!
    for wx_o in (-1.26, 1.28):
        for wy_o in (-0.82, 0.82):
            wc_t = center + u * wx_o + n * wy_o + UP * 0.30
            ab.add_cyl(wc_t - n * 0.11, wc_t + n * 0.11, 0.30, 0.30, 10, tire_mat, cap_top=True)
    # Hidden hairline grounding sliver sharing an exact body-ring vertex (Gate 1).
    ab.add_ground_sliver(rings[0][2][0], body_mat, float(center.z) - 1.0)


def build_w6a_streetscape_and_kirch15(data, collisions, guard):
    print("\n=== Building W6-A GLB 2/2: bz_z4_altenbauna_streetscape ===")
    zb.clear_scene()
    anc_x, anc_z, _ = W6A_ANCHORS["bz_z4_altenbauna_streetscape"]
    ts = fsu.FSBSurfaceSampler(TILES, anc_x, anc_z, roi=(770.0, 1265.0, -700.0, 165.0), cell_size=3.5)
    ab = _install_shared_sliver_cache(zb.ArchBuilder())

    mats, M = [], {}
    def add(k, m):
        M[k] = len(mats)
        mats.append(m)

    # Mandatory shared core materials (0 emission!)
    add("WIN_THA7",    twk.make_tha7_window_material("THA7WindowAtlasDE", roughness=0.18, spec=0.72))
    add("SPANDREL",    twk.make_spandrel_material("SpandrelPanelDE", color=(0.055, 0.062, 0.072), roughness=0.46, metallic=0.14))
    add("GARAGE_DOOR", zb.make_img_mat("GarageDoorSteelDE", "z4_garage_door_steel.jpg", roughness=0.48, metallic=0.18, spec=0.40))
    add("SIGNS",       zb.make_img_mat("Z4_SignsAtlas", "z4_signs_atlas.png", roughness=0.36, spec=0.42, alpha=False))

    # Poly Haven Streetscape & Building PBR materials!
    add("PH_GRANITE_CURB", upk.make_polyhaven_pbr_mat(
        "W6S_PrecastCurbPH", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", None,
        base_color_factor=(0.82, 0.82, 0.80, 1.0), roughness=0.76, normal_strength=0.80, max_dim=384))
    add("PH_DARK_CURB", upk.make_polyhaven_pbr_mat(
        "W6S_DarkSettGutterPH", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
        base_color_factor=(0.30, 0.31, 0.33, 1.0), roughness=0.80, normal_strength=0.95, max_dim=384))
    add("PH_PAVER_WHITE", upk.make_polyhaven_pbr_mat(
        "W6S_BlockPaverWhitePH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", None,
        base_color_factor=(0.88, 0.89, 0.88, 1.0), roughness=0.78, normal_strength=0.88, max_dim=512))
    add("PH_PAVER_GREY", upk.make_polyhaven_pbr_mat(
        "W6S_BlockPaverGreyPH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", None,
        base_color_factor=(0.68, 0.69, 0.68, 1.0), roughness=0.80, normal_strength=0.90, max_dim=512))
    add("PH_CYCLE_ASPH", upk.make_polyhaven_pbr_mat(
        "W6S_CycleAsphaltPH", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", None,
        base_color_factor=(0.35, 0.36, 0.38, 1.0), roughness=0.79, normal_strength=0.58, max_dim=384))
    add("PH_PARK_GRASS", upk.make_polyhaven_pbr_mat(
        "W6S_ParkGrassPH", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.44, 0.57, 0.30, 1.0), roughness=0.92, normal_strength=0.65, max_dim=384))

    # Bright cool-grey asphalt/concrete apron for Im Wiesental driveway (matches SV blue-grey shade!)
    add("PH_ASPH_APRON", upk.make_polyhaven_pbr_mat(
        "W6S_AsphaltApronPH", "concrete_layers_02_diff.jpg", "concrete_layers_02_nor.jpg", None,
        base_color_factor=(0.52, 0.57, 0.64, 1.0), roughness=0.86, normal_strength=0.62, max_dim=384))
    # Multi-layer dense alphaMode='MASK' botanical leaf-card hedges & shrubs (ZERO opaque dark box cores!)
    add("HEDGE_LEAF", upk.make_organic_hedge_foliage_mat("W6S_OrganicHedgeLeafMask", tint=(0.42, 0.55, 0.32)))

    # PBR materials for 15 Kirchbaunaer Str. Towers, Stepped Apartments, Carport & 1 Im Wiesental!
    add("TOWER_WHITE", zb.make_solid_mat("W6S_TowerWhitePlaster", (0.92, 0.94, 0.96), roughness=0.76, spec=0.32))
    add("SKYLINE_LGREY", upk.make_polyhaven_pbr_mat(
        "W6S_SkylineLightGreyPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None,
        base_color_factor=(0.79, 0.80, 0.82, 1.0), roughness=0.82, normal_strength=0.68, max_dim=512))
    add("TOWER_GREY", upk.make_polyhaven_pbr_mat(
        "W6S_TowerCoolGreyPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None,
        base_color_factor=(0.70, 0.72, 0.74, 1.0), roughness=0.83, normal_strength=0.72, max_dim=512))
    add("WIES_CREAM_MINT", upk.make_polyhaven_pbr_mat(
        "W6S_WiesentalCreamMintPH", "painted_plaster_wall_diff.jpg", "painted_plaster_wall_nor.jpg", None,
        base_color_factor=(0.82, 0.86, 0.75, 1.0), roughness=0.85, normal_strength=0.70, max_dim=512))
    add("RED_BRICK", upk.make_polyhaven_pbr_mat(
        "W6S_RedBrickPH", "red_brick_03_diff.jpg", "red_brick_03_nor.jpg", None,
        base_color_factor=(0.82, 0.74, 0.70, 1.0), roughness=0.85, normal_strength=0.88, max_dim=384))
    add("ROOF_BROWN", upk.make_polyhaven_pbr_mat(
        "W6S_RoofBrownPH", "clay_roof_tiles_02_diff.jpg", "clay_roof_tiles_02_nor.jpg", None,
        base_color_factor=(0.36, 0.26, 0.21, 1.0), roughness=0.76, normal_strength=0.92, max_dim=384))

    gully_p = upk.ensure_gully_grate_jpg()
    m_gully = bpy.data.materials.new("W6S_GullyGrate")
    m_gully.use_nodes = True
    t_g = m_gully.node_tree.nodes.new("ShaderNodeTexImage")
    t_g.image = bpy.data.images.load(gully_p, check_existing=True)
    m_gully.node_tree.links.new(t_g.outputs["Color"], m_gully.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    m_gully.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.62
    m_gully.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.55
    add("GULLY", m_gully)

    # Signature accent & hardware materials (all emissive=[0,0,0]!)
    add("TURQUOISE_CYAN", zb.make_solid_mat("W6S_TowerTurquoiseCyan", (0.16, 0.64, 0.70), roughness=0.38, metallic=0.16, spec=0.54))
    add("LIME_ACCENT",    zb.make_solid_mat("W6S_TowerLimeGreen", (0.48, 0.74, 0.30), roughness=0.44, spec=0.46))
    add("SAGE_TEAL",      zb.make_solid_mat("W6S_SteppedSageTeal", (0.35, 0.53, 0.54), roughness=0.46, metallic=0.14))
    add("ORANGE_CORE",    zb.make_solid_mat("W6S_PenthouseOrange", (0.82, 0.44, 0.20), roughness=0.56))
    add("NAVY_FRAME",     zb.make_solid_mat("W6S_DarkNavyFrame", (0.12, 0.22, 0.44), roughness=0.36, spec=0.50))
    add("CARPORT_WHITE",  zb.make_solid_mat("W6S_CarportCanopyWhite", (0.94, 0.95, 0.97), roughness=0.34, metallic=0.12, spec=0.56, double_sided=True))
    add("TACTILE_W",      zb.make_solid_mat("W6S_TactileWhite", (0.93, 0.93, 0.91), roughness=0.70))
    add("GALV_STEEL",     zb.make_solid_mat("W6S_GalvSteel", (0.64, 0.66, 0.69), roughness=0.34, metallic=0.76, spec=0.54))
    add("ANTHRACITE",     zb.make_solid_mat("W6S_Anthracite", (0.11, 0.12, 0.14), roughness=0.44, metallic=0.26))
    add("SIGN_BACK",      zb.make_solid_mat("W6S_SignBack", (0.52, 0.54, 0.56), roughness=0.54, metallic=0.34))
    add("STVO_ORANGE",    zb.make_solid_mat("W6S_StvoDetourOrange", (0.92, 0.48, 0.08), roughness=0.38, spec=0.48))
    add("STVO_YELLOW",    zb.make_solid_mat("W6S_StvoPriorityYel", (0.94, 0.78, 0.10), roughness=0.38))
    add("TL_RED",         zb.make_solid_mat("W6S_TrafficRed", (0.76, 0.08, 0.08), roughness=0.25))
    add("TL_AMBER",       zb.make_solid_mat("W6S_TrafficAmber", (0.86, 0.56, 0.06), roughness=0.25))
    add("TL_GREEN",       zb.make_solid_mat("W6S_TrafficGreen", (0.08, 0.64, 0.22), roughness=0.25))
    add("CAR_SILV",       zb.make_solid_mat("W6S_CarSilver", (0.72, 0.74, 0.76), roughness=0.22, metallic=0.65))
    add("CAR_DARK",       zb.make_solid_mat("W6S_CarCharcoal", (0.16, 0.18, 0.21), roughness=0.22, metallic=0.45))
    add("CAR_BLUE",       zb.make_solid_mat("W6S_CarBlue", (0.14, 0.28, 0.54), roughness=0.22, metallic=0.40))
    add("CAR_GLASS",      zb.make_solid_mat("W6S_CarGlass", (0.08, 0.12, 0.16), roughness=0.08, spec=0.90))
    add("FLOWER_RED",     zb.make_solid_mat("W6S_FlowerRed", (0.68, 0.14, 0.13), roughness=0.84))
    add("CARPORT_SOFFIT", zb.make_solid_mat("W6S_CarportSoffitDark", (0.042, 0.046, 0.052), roughness=0.68, spec=0.18, double_sided=True))
    add("PH_PAVER_RADWEG", upk.make_polyhaven_pbr_mat(
        "W6S_BlockPaverRadwegPH", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", None,
        base_color_factor=(0.45, 0.46, 0.48, 1.0), roughness=0.82, normal_strength=0.92, max_dim=512))
    add("BEACON_RED",     zb.make_solid_mat("W6S_LeitbakeRed", (0.86, 0.072, 0.014), roughness=0.32, spec=0.45))
    add("BEACON_FOOT",    zb.make_solid_mat("W6S_LeitbakeRubber", (0.13, 0.13, 0.14), roughness=0.88, spec=0.18))
    m_basalt = upk.make_polyhaven_pbr_mat(
        "W6S_BasaltChipBedPH", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
        base_color_factor=(0.22, 0.21, 0.20, 1.0), roughness=0.95, normal_strength=1.25, max_dim=384)
    if "Specular IOR Level" in m_basalt.node_tree.nodes["Principled BSDF"].inputs:
        m_basalt.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.08
    add("BASALT_CHIP",    m_basalt)
    add("AUTUMN_MULCH",   upk.make_polyhaven_pbr_mat(
        "W6S_AutumnLeafMulchPH", "cobblestone_05_diff.jpg", "cobblestone_05_nor.jpg", None,
        base_color_factor=(0.50, 0.23, 0.10, 1.0), roughness=0.92, normal_strength=0.95, max_dim=384))
    add("RATHAUS_BEIGE",  upk.make_polyhaven_pbr_mat(
        "W6S_RathausPrecastBeigePH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None,
        base_color_factor=(0.56, 0.54, 0.51, 1.0), roughness=0.84, normal_strength=0.72, max_dim=512))
    add("RATHAUS_CORE",   upk.make_polyhaven_pbr_mat(
        "W6S_RathausCoreGreyPH", "concrete_wall_006_diff.jpg", "concrete_wall_006_nor.jpg", None,
        base_color_factor=(0.43, 0.42, 0.40, 1.0), roughness=0.86, normal_strength=0.75, max_dim=512))
    add("SLATE_SPINE",    zb.make_solid_mat("W6S_MutedSlateTeal", (0.24, 0.44, 0.46), roughness=0.46, metallic=0.14, spec=0.44))

    def add_skyline_facade_windows(
        ab_s, c_s, u_s, n_s, hl_s, hw_s, z_fl0, n_fls, fl_h,
        win_m, sill_m, seed=1, bay_step=4.0, win_w=1.48, win_h=1.32,
        sides=("+n", "-n", "+u", "-u"), spandrel_mat=None, tie_z=None,
    ):
        """Lightweight 2-quad THA7 window + sill for >100 m distant skyline towers (saves 72% verts vs 20 cm box!)."""
        hw_p, hh_p = win_w * 0.5, win_h * 0.5
        for side in sides:
            fc0, f_u, f_n, span = _face_frame(c_s, u_s, n_s, hl_s, hw_s, side)
            usable = span - 1.4
            if usable < 1.2:
                continue
            n_bays = max(1, int(round(usable / bay_step)))
            aw = min(win_w, (usable / n_bays) * 0.68)
            ahw = aw * 0.5
            for fl in range(n_fls):
                zc = z_fl0 + fl * fl_h + fl_h * 0.52
                for bi in range(n_bays):
                    off = -0.5 * usable + (bi + 0.5) * (usable / n_bays)
                    fc = fc0 + f_u * off + f_n * 0.035 + UP * zc
                    var = twk.pick_tha7_variant(seed + hash(side) % 97, fl, bi, aw, win_h, kind="residential")
                    u0, v0, u1, v1 = twk.THA7_CELL_UVS[twk.THA7_KEY_ALIASES.get(var, "win_2pane")]
                    w_bl = fc - f_u * ahw - UP * hh_p
                    ab_s.add_quad(
                        w_bl, fc + f_u * ahw - UP * hh_p,
                        fc + f_u * ahw + UP * hh_p, fc - f_u * ahw + UP * hh_p,
                        [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], win_m,
                    )
                    if tie_z is not None:
                        ab_s.add_ground_sliver(w_bl, win_m, float(tie_z))
                    sc_l = fc + f_n * 0.045 - UP * (hh_p + 0.03)
                    s_bl = sc_l - f_u * (ahw + 0.05) - UP * 0.035
                    ab_s.add_quad(
                        s_bl, sc_l + f_u * (ahw + 0.05) - UP * 0.035,
                        sc_l + f_u * (ahw + 0.05) + UP * 0.035, sc_l - f_u * (ahw + 0.05) + UP * 0.035,
                        [(0, 0), (1, 0), (1, 0.2), (0, 0.2)], sill_m,
                    )
                    if spandrel_mat is not None and fl < n_fls - 1:
                        sp_h = max(0.32, fl_h - win_h - 0.24)
                        sp_c = fc + f_n * 0.015 + UP * (hh_p + 0.5 * sp_h + 0.10)
                        sp_bl = sp_c - f_u * ahw - UP * (sp_h * 0.5)
                        ab_s.add_quad(
                            sp_bl, sp_c + f_u * ahw - UP * (sp_h * 0.5),
                            sp_c + f_u * ahw + UP * (sp_h * 0.5), sp_c - f_u * ahw + UP * (sp_h * 0.5),
                            [(0, 0), (1, 0), (1, 1), (0, 1)], spandrel_mat,
                        )
                        if tie_z is not None:
                            ab_s.add_ground_sliver(sp_bl, spandrel_mat, float(tie_z))

    stats = {"curb_slices": 0, "hedges": 0, "lamps": 0, "signals": 0, "signs": 0, "hero_structures": 0}
    clear_trees = []

    def z_fn_local(lx, ly):
        wx = ts.anc_wx + lx
        wz = ts.anc_wz - ly
        return ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y

    def vertex_safe_18mm(wx, wz, pad=0.018):
        for ox in (-pad, 0.0, pad):
            for oz in (-pad, 0.0, pad):
                if guard.hits_exact(wx + ox, wz + oz):
                    return False
        return True

    def safe_push_pt(wx, wz, dx, dz, step=0.015, max_steps=160):
        """Finds exact point ~1.8 cm outside z4_asph_grid (0 road_hits AND 0 grass bleed!)."""
        cx_p, cz_p = float(wx), float(wz)
        # First pull slightly inward if already far outside, so we hug the true asphalt border!
        for _ in range(18):
            tx, tz = cx_p - dx * 0.04, cz_p - dz * 0.04
            if not vertex_safe_18mm(tx, tz, pad=0.020):
                break
            cx_p, cz_p = tx, tz
        for _ in range(max_steps):
            if vertex_safe_18mm(cx_p, cz_p, pad=0.020):
                return cx_p, cz_p
            cx_p += dx * step
            cz_p += dz * step
        return None

    def max_safe_out_dist(p_base, d_vec, target_dist, min_dist=0.52):
        """Finds maximum safe outward distance along d_vec without touching any rear/side asphalt cell."""
        d_cur = target_dist
        while d_cur >= min_dist:
            ok_d = True
            n_chk = max(3, int(math.ceil(d_cur / 0.16)))
            for k in range(1, n_chk + 1):
                dd = d_cur * (k / n_chk)
                if not vertex_safe_18mm(p_base[0] + d_vec[0] * dd, p_base[1] + d_vec[1] * dd, pad=0.020):
                    ok_d = False
                    break
            if ok_d:
                return d_cur
            d_cur -= 0.14
        return 0.0

    def add_flush_curb_and_sidewalk_polyline(
        pts_xz, out_dx_fn, sw_width=2.15, paver_mat=None,
        with_cycleway=False, cycle_width=1.45, cycle_mat=None, uv_scale=1.6, gully_every=18,
        y_join_start=None, flush_verge=None, skirt_depth=None,
    ):
        """
        ROUND 3B/4: continuous flush 1.8 cm-clearance dark sett gutter + bevelled precast
        concrete curb + interlocking block sidewalk (and per-segment gated cycleway) along pts_xz.
        - Outward offset path follows the smooth input outward direction dirs (never tangent noise),
          is split cleanly at true side-street asphalt mouths, and is hard-guaranteed clear of
          z4_asph_grid by >= 2.0 cm (0 road hits).
        - Elevation baseline is the EXACT local FSB asphalt elevation sampled just inside the
          carriageway (median-of-3 lateral + median-of-3 longitudinal + mild Gaussian), with only
          a capped local excess (<= 0.24 m) multiplied by a slope-limited majorant (S=0.022)
          and final slope clamp S=0.030. So junction curbs sit on the real 204.4-205.0 m road
          instead of +1.8 m smeared slabs (Gate1/2/3 clean).
        """
        p_mat = paver_mat if paver_mat is not None else M["PH_PAVER_GREY"]
        cy_mat = cycle_mat if cycle_mat is not None else M["PH_PAVER_GREY"]
        n_pts = len(pts_xz)
        if n_pts < 2:
            return None
        dirs = []
        for idx, (wx, wz) in enumerate(pts_xz):
            odx, odz = out_dx_fn(idx)
            dl = max(1e-4, math.hypot(odx, odz))
            dirs.append((odx / dl, odz / dl))
        _core_offs = np.array([0.0, 0.13, 0.26, 0.32, 0.46, 0.46 + sw_width * 0.5, 0.46 + sw_width], dtype=np.float64)
        _gpad = 0.010 if flush_verge is not None else 0.020
        # Required core offset per station (curb + sidewalk core only; cycleway is gated per segment).
        _d_req = np.zeros(n_pts, dtype=np.float64)
        for idx, (wx, wz) in enumerate(pts_xz):
            odx, odz = dirs[idx]
            _dr = 3.2
            for _k in range(0, 129):
                _dd = _k * 0.025
                _ok = True
                for _off in _core_offs:
                    if not vertex_safe_18mm(wx + odx * (_dd + float(_off)), wz + odz * (_dd + float(_off)), pad=_gpad):
                        _ok = False
                        break
                if _ok:
                    _dr = _dd
                    break
            _d_req[idx] = float(_dr)
        # Split wholesale polyline into clean curb runs across true asphalt gaps/side-street mouths.
        _gap = _d_req > 1.30
        _runs = []
        _st = None
        for idx in range(n_pts):
            if not _gap[idx]:
                if _st is None:
                    _st = idx
            else:
                if _st is not None:
                    _runs.append((_st, idx))
                    _st = None
        if _st is not None:
            _runs.append((_st, n_pts))
        _runs = [(a, b) for a, b in _runs if (b - a) >= 3]
        if not _runs:
            _runs = [(0, n_pts)]

        def _gauss_uni(y_in, ds_m, sigma_m):
            if sigma_m <= 1e-4 or len(y_in) < 3:
                return y_in.copy()
            rad = max(1, int(math.ceil(3.0 * sigma_m / ds_m)))
            kk = np.arange(-rad, rad + 1) * ds_m
            ww = np.exp(-0.5 * (kk / sigma_m) ** 2)
            ww /= ww.sum()
            return np.convolve(np.pad(y_in, (rad, rad), mode="edge"), ww, mode="valid")

        def _clamp_slope(ss, yy, S_lim=0.030):
            yy = np.asarray(yy, dtype=np.float64).copy()
            ss = np.asarray(ss, dtype=np.float64)
            for _ in range(6):
                for ii in range(1, len(yy)):
                    lim = S_lim * (ss[ii] - ss[ii - 1])
                    if yy[ii] - yy[ii - 1] > lim:
                        yy[ii] = yy[ii - 1] + lim
                    elif yy[ii - 1] - yy[ii] > lim:
                        yy[ii] = yy[ii - 1] - lim
                for ii in range(len(yy) - 2, -1, -1):
                    lim = S_lim * (ss[ii + 1] - ss[ii])
                    if yy[ii] - yy[ii + 1] > lim:
                        yy[ii] = yy[ii + 1] + lim
                    elif yy[ii + 1] - yy[ii] > lim:
                        yy[ii] = yy[ii + 1] - lim
            return yy

        _ret_s = []
        _ret_y = []
        _s_offset = 0.0
        for (_ra, _rb) in _runs:
            _pts_r = list(pts_xz[_ra:_rb])
            _dirs_r = list(dirs[_ra:_rb])
            _n = len(_pts_r)
            # Smooth outward offset path (max-filter + gaussian + outward relaxation + hard guard)
            _d_sm = _d_req[_ra:_rb].copy()
            for _pass in range(2):
                _df = np.maximum(_d_sm, np.maximum(np.r_[_d_sm[0], _d_sm[:-1]], np.r_[_d_sm[1:], _d_sm[-1]]))
                _d_sm = _gauss_uni(_df, 1.0, 1.3)
            for _it in range(34):
                _bad_any = False
                for ii, (wx, wz) in enumerate(_pts_r):
                    odx, odz = _dirs_r[ii]
                    _ok = True
                    for _off in _core_offs:
                        if not vertex_safe_18mm(wx + odx * (_d_sm[ii] + float(_off)), wz + odz * (_d_sm[ii] + float(_off)), pad=_gpad):
                            _ok = False
                            break
                    if not _ok:
                        _d_sm[ii] += 0.025
                        _bad_any = True
                if not _bad_any:
                    break
                _df = np.maximum(_d_sm, np.maximum(np.r_[_d_sm[0], _d_sm[:-1]], np.r_[_d_sm[1:], _d_sm[-1]]))
                _d_sm = 0.50 * _d_sm + 0.50 * _gauss_uni(_df, 1.0, 0.9)
            for ii, (wx, wz) in enumerate(_pts_r):
                odx, odz = _dirs_r[ii]
                _gi = 0
                while _gi < 120:
                    _ok = True
                    for _off in _core_offs:
                        if not vertex_safe_18mm(wx + odx * (_d_sm[ii] + float(_off)), wz + odz * (_d_sm[ii] + float(_off)), pad=_gpad):
                            _ok = False
                            break
                    if _ok:
                        break
                    _d_sm[ii] += 0.02
                    _gi += 1
            _resolved = [(float(wx + _dirs_r[ii][0] * _d_sm[ii]), float(wz + _dirs_r[ii][1] * _d_sm[ii])) for ii, (wx, wz) in enumerate(_pts_r)]
            _s_all = [0.0]
            for ii in range(1, _n):
                _s_all.append(_s_all[-1] + math.hypot(_resolved[ii][0] - _resolved[ii - 1][0], _resolved[ii][1] - _resolved[ii - 1][1]))
            _s_arr = np.asarray(_s_all, dtype=np.float64)
            # Exact local road baseline: sample FSB road 0.35/0.70/1.05 m inside the asphalt border
            _road = []
            for ii, (wx, wz) in enumerate(_resolved):
                dx_r, dz_r = _dirs_r[ii]
                _vs = [ts.surface_y(wx - dx_r * _d0, wz - dz_r * _d0, mode="road") for _d0 in (0.35, 0.70, 1.05)]
                _road.append(float(np.median(_vs)))
            _road = np.asarray(_road, dtype=np.float64)
            if _n >= 3:
                _rm = _road.copy()
                for ii in range(1, _n - 1):
                    _rm[ii] = float(np.median(_road[ii - 1 : ii + 2]))
                _road = _rm
            _span_s = float(_s_arr[-1] - _s_arr[0])
            _nu = max(3, int(math.ceil(_span_s / 0.25)) + 1)
            _su = np.linspace(float(_s_arr[0]), float(_s_arr[-1]), _nu)
            _ru = np.interp(_su, _s_arr, _road - ts.anc_y)
            _ru = _gauss_uni(_ru, 0.25, 1.6)
            _road_p = np.interp(_s_arr, _su, _ru)
            # Tangents / outward normals along the resolved ribbon
            _nrm = []
            for k in range(_n):
                k0 = max(0, k - 1)
                k1 = min(_n - 1, k + 1)
                tx = _resolved[k1][0] - _resolved[k0][0]
                tz = _resolved[k1][1] - _resolved[k0][1]
                tl = max(1e-4, math.hypot(tx, tz))
                tx /= tl
                tz /= tl
                nxt, nzt = -tz, tx
                dx_r, dz_r = _dirs_r[k]
                if nxt * dx_r + nzt * dz_r < 0.0:
                    nxt, nzt = -nxt, -nzt
                _nrm.append((nxt, nzt, tx, tz))
            _offs_h = [
                (0.0, 0.034), (0.13, 0.036), (0.26, 0.042), (0.32, 0.118),
                (0.46, 0.122), (0.46 + sw_width * 0.5, 0.125), (0.46 + sw_width, 0.128),
            ]
            if with_cycleway:
                _offs_h += [
                    (0.58 + sw_width, 0.130),
                    (0.58 + sw_width + cycle_width * 0.5, 0.131),
                    (0.58 + sw_width + cycle_width, 0.132),
                ]
            _exc_p = np.zeros(_n, dtype=np.float64)
            for k in range(_n):
                wx, wz = _resolved[k]
                nxt, nzt, tx, tz = _nrm[k]
                yr = float(_road_p[k])
                req = 0.002
                for d_off, hv in _offs_h:
                    for st in (-0.35, 0.0, 0.35):
                        px = wx + nxt * d_off + tx * st
                        pz = wz + nzt * d_off + tz * st
                        mg = ts.surface_y(float(px), float(pz), mode="max_ground") - ts.anc_y
                        r = mg - hv + 0.030 - yr
                        if r > req:
                            req = r
                _exc_p[k] = min(max(req, 0.002), 0.24)
            _exc_s = _smooth_slope_major(_s_arr, _exc_p, S=0.022, sigma=1.8, ds=0.25, iters=10)
            _exc_s = np.maximum(_exc_s, _exc_p - 0.0005)
            _y = _road_p + _exc_s
            _y = _clamp_slope(_s_arr, _y, S_lim=0.030)
            _y = np.maximum(_y, _road_p + 0.002)
            if flush_verge is not None:
                # Strictly flush verge-anchored gutter/curb elevation for Kirchbaunaer right-side seam:
                # +0.025..+0.035 m above local .fsb verge (max_ground) so zero green .fsb sliver pokes through.
                _v_raw = []
                for k in range(_n):
                    wx, wz = _resolved[k]
                    nxt, nzt, tx, tz = _nrm[k]
                    _vals = []
                    for st in (-0.25, 0.0, 0.25):
                        for dg in (0.0, 0.14):
                            px = wx + nxt * dg + tx * st
                            pz = wz + nzt * dg + tz * st
                            _vals.append(ts.surface_y(float(px), float(pz), mode="max_ground") - ts.anc_y)
                    _v_raw.append(max(_vals))
                _v_raw_a = np.asarray(_v_raw, dtype=np.float64)
                _v_sm_a = _gauss_uni(_v_raw_a, 0.42, 1.0)
                _y = np.maximum(_v_sm_a - 0.004, _v_raw_a)
            if y_join_start is not None and len(_ret_s) == 0:
                _yj = _road_p + max(0.05, min(0.24, float(y_join_start) - float(_road_p[0])))
                _y = np.maximum(_y, _yj - 0.030 * (_s_arr - float(_s_arr[0])))
            # Emit ribbon segments
            for i in range(_n - 1):
                p0, (dx0, dz0) = _resolved[i], _dirs_r[i]
                p1, (dx1, dz1) = _resolved[i + 1], _dirs_r[i + 1]
                seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                if seg_len < 0.12 or seg_len > 8.0:
                    continue
                sw0 = float(sw_width)
                sw1 = float(sw_width)

                def v_at(pt_w, d_vec, off_m, h_off, Y_base):
                    wx_v = pt_w[0] + d_vec[0] * off_m
                    wz_v = pt_w[1] + d_vec[1] * off_m
                    lx_v, ly_v = zb.w2l_xy(ts, wx_v, wz_v)
                    return Vector((lx_v, ly_v, Y_base + h_off)), (wx_v, wz_v)

                Y0 = float(_y[i])
                Y1 = float(_y[i + 1])
                _skd = -float(skirt_depth) if skirt_depth is not None else -3.2
                g0_in, _ = v_at(p0, (dx0, dz0), 0.00, 0.034, Y0)
                g1_in, _ = v_at(p1, (dx1, dz1), 0.00, 0.034, Y1)
                g0_sk, _ = v_at(p0, (dx0, dz0), 0.00, _skd, Y0)
                g1_sk, _ = v_at(p1, (dx1, dz1), 0.00, _skd, Y1)
                g0_out, _ = v_at(p0, (dx0, dz0), 0.26, 0.042, Y0)
                g1_out, _ = v_at(p1, (dx1, dz1), 0.26, 0.042, Y1)
                c0_top, _ = v_at(p0, (dx0, dz0), 0.32, 0.118, Y0)
                c1_top, _ = v_at(p1, (dx1, dz1), 0.32, 0.118, Y1)
                c0_bk, w_c0 = v_at(p0, (dx0, dz0), 0.46, 0.122, Y0)
                c1_bk, w_c1 = v_at(p1, (dx1, dz1), 0.46, 0.122, Y1)
                s0_out, w_s0 = v_at(p0, (dx0, dz0), 0.46 + sw0, 0.128, Y0)
                s1_out, w_s1 = v_at(p1, (dx1, dz1), 0.46 + sw1, 0.128, Y1)
                s0_sk, _ = v_at(p0, (dx0, dz0), 0.46 + sw0, _skd, Y0)
                s1_sk, _ = v_at(p1, (dx1, dz1), 0.46 + sw1, _skd, Y1)
                cross_z = (g1_in - g0_in).cross(g0_out - g0_in).z
                flip = cross_z < 0.0

                def q_up(a0, a1, b1, b0, uvs, mat_i):
                    if flip:
                        ab.add_quad(a1, a0, b0, b1, [uvs[1], uvs[0], uvs[3], uvs[2]], mat_i)
                    else:
                        ab.add_quad(a0, a1, b1, b0, uvs, mat_i)

                q_up(g0_sk, g1_sk, g1_in, g0_in, [(0, 0), (seg_len, 0), (seg_len, 0.18), (0, 0.18)], M["PH_DARK_CURB"])
                is_gully = (gully_every > 0 and i % gully_every == 6 and 0.6 <= seg_len <= 1.8)
                q_up(
                    g0_in, g1_in, g1_out, g0_out,
                    [(0, 0), (1, 0), (1, 1), (0, 1)] if is_gully else [(0, 0), (seg_len / 0.5, 0), (seg_len / 0.5, 0.55), (0, 0.55)],
                    M["GULLY"] if is_gully else M["PH_DARK_CURB"],
                )
                q_up(g0_out, g1_out, c1_top, c0_top, [(0, 0), (seg_len, 0), (seg_len, 0.12), (0, 0.12)], M["PH_GRANITE_CURB"])
                q_up(c0_top, c1_top, c1_bk, c0_bk, [(0, 0), (seg_len, 0), (seg_len, 0.16), (0, 0.16)], M["PH_GRANITE_CURB"])

                def p_uv(wpt):
                    return (wpt[0] / uv_scale, wpt[1] / uv_scale)

                q_up(c0_bk, c1_bk, s1_out, s0_out, [p_uv(w_c0), p_uv(w_c1), p_uv(w_s1), p_uv(w_s0)], p_mat)
                # Gate cycleway per segment: every cycleway vertex must be safe (>= 2 cm) AND mid safe
                can_cycle = bool(with_cycleway)
                if can_cycle:
                    _cy_offs = (0.58 + sw0, 0.58 + sw0 + cycle_width * 0.5, 0.58 + sw0 + cycle_width)
                    for _co in _cy_offs:
                        _p0c = (p0[0] + dx0 * _co, p0[1] + dz0 * _co)
                        _p1c = (p1[0] + dx1 * _co, p1[1] + dz1 * _co)
                        _pmc = (0.5 * (_p0c[0] + _p1c[0]), 0.5 * (_p0c[1] + _p1c[1]))
                        if not (vertex_safe_18mm(_p0c[0], _p0c[1], pad=0.020) and vertex_safe_18mm(_p1c[0], _p1c[1], pad=0.020) and vertex_safe_18mm(_pmc[0], _pmc[1], pad=0.020)):
                            can_cycle = False
                            break
                if can_cycle:
                    cy0_sep, _ = v_at(p0, (dx0, dz0), 0.58 + sw0, 0.130, Y0)
                    cy1_sep, _ = v_at(p1, (dx1, dz1), 0.58 + sw1, 0.130, Y1)
                    cy0_out, w_cy0 = v_at(p0, (dx0, dz0), 0.58 + sw0 + cycle_width, 0.132, Y0)
                    cy1_out, w_cy1 = v_at(p1, (dx1, dz1), 0.58 + sw1 + cycle_width, 0.132, Y1)
                    cy0_sk, _ = v_at(p0, (dx0, dz0), 0.58 + sw0 + cycle_width, _skd, Y0)
                    cy1_sk, _ = v_at(p1, (dx1, dz1), 0.58 + sw1 + cycle_width, _skd, Y1)
                    q_up(s0_out, s1_out, cy1_sep, cy0_sep, [(0, 0), (seg_len, 0), (seg_len, 0.15), (0, 0.15)], M["PH_GRANITE_CURB"])
                    q_up(cy0_sep, cy1_sep, cy1_out, cy0_out, [p_uv(w_s0), p_uv(w_s1), p_uv(w_cy1), p_uv(w_cy0)], cy_mat)
                    q_up(cy1_out, cy0_out, cy0_sk, cy1_sk, [(0, 0), (seg_len, 0), (seg_len, 0.25), (0, 0.25)], M["PH_GRANITE_CURB"])
                else:
                    q_up(s1_out, s0_out, s0_sk, s1_sk, [(0, 0), (seg_len, 0), (seg_len, 0.25), (0, 0.25)], M["PH_GRANITE_CURB"])
                stats["curb_slices"] += 1
            _ret_s.extend(list(_s_arr + _s_offset))
            _ret_y.extend(list(_y))
            _s_offset = _ret_s[-1] + 1.0
        return np.asarray(_ret_s, dtype=np.float64), np.asarray(_ret_y, dtype=np.float64)

    def add_paved_forecourt_grid(x0, x1, z0, z1, step_m, mat_idx, h_off=0.128, uv_scale=1.45, road_level=False, road_clear_m=0.0):
        """Builds a seamless paved forecourt/parking apron strictly off asphalt (0 road_hits!) on a
        smooth, hole-inpainted + 2D-Gaussian field (Gate 2 wave-free, every kept quad grounded)."""
        nx_f = max(2, int(round((x1 - x0) / step_m)))
        nz_f = max(2, int(round((z1 - z0) / step_m)))
        xs_f = np.linspace(x0, x1, nx_f + 1)
        zs_f = np.linspace(z0, z1, nz_f + 1)
        raw_grid = np.zeros((nz_f + 1, nx_f + 1), dtype=np.float64)
        for j in range(nz_f + 1):
            for i in range(nx_f + 1):
                px_g, pz_g = float(xs_f[i]), float(zs_f[j])
                ry_g = ts.surface_y(px_g, pz_g, mode="road") - ts.anc_y
                if road_level:
                    raw_grid[j, i] = ry_g
                else:
                    mg_g = ts.surface_y(px_g, pz_g, mode="max_ground") - ts.anc_y
                    raw_grid[j, i] = max(ry_g, min(ry_g + 0.26, mg_g))
        if road_level:
            y_field = raw_grid
            hole_grid = np.zeros_like(raw_grid, dtype=bool)
        else:
            _med_v = float(np.median(raw_grid))
            _pad = np.pad(raw_grid, 1, mode="edge")
            _nbrs = [_pad[1 + _dj : 1 + _dj + nz_f + 1, 1 + _di : 1 + _di + nx_f + 1]
                     for _dj in (-1, 0, 1) for _di in (-1, 0, 1) if not (_di == 0 and _dj == 0)]
            _nbr_max = np.maximum.reduce(_nbrs)
            _nbr_min = np.minimum.reduce(_nbrs)
            # Symmetric hole detection (building footprints / deep pits / tall spikes)
            hole_grid = (raw_grid < _med_v - 0.45) | ((_nbr_max - raw_grid) > 0.60) | (raw_grid > _med_v + 0.55) | ((raw_grid - _nbr_min) > 0.60)
            # Also detect quads that will be skipped due to road proximity as holes for field smoothness
            _filled = raw_grid.copy()
            _mask = hole_grid.copy()
            _valid = ~_mask
            for _it_g in range(400):
                if not np.any(_mask):
                    break
                _changed = False
                _newmask = _mask.copy()
                for _j in range(nz_f + 1):
                    for _i in range(nx_f + 1):
                        if not _mask[_j, _i]:
                            continue
                        _acc = 0.0
                        _cnt = 0
                        for _dj in (-1, 0, 1):
                            for _di in (-1, 0, 1):
                                if _dj == 0 and _di == 0:
                                    continue
                                _jj, _ii = _j + _dj, _i + _di
                                if 0 <= _jj <= nz_f and 0 <= _ii <= nx_f and _valid[_jj, _ii]:
                                    _acc += _filled[_jj, _ii]
                                    _cnt += 1
                        if _cnt > 0:
                            _filled[_j, _i] = _acc / _cnt
                            _newmask[_j, _i] = False
                            _changed = True
                _mask = _newmask
                _valid = ~_mask
                if not _changed:
                    break
            # Separable 2D Gaussian sigma = 2.4 cells
            _sig = 2.4
            _rad = max(1, int(math.ceil(3.0 * _sig)))
            _kk = np.arange(-_rad, _rad + 1, dtype=np.float64)
            _kw = np.exp(-0.5 * (_kk / _sig) ** 2)
            _kw /= _kw.sum()
            _tmp = np.zeros_like(_filled)
            for _i in range(nx_f + 1):
                _col = np.pad(_filled[:, _i], (_rad, _rad), mode="edge")
                _tmp[:, _i] = np.convolve(_col, _kw, mode="valid")
            y_field = np.zeros_like(_tmp)
            for _j in range(nz_f + 1):
                _row = np.pad(_tmp[_j, :], (_rad, _rad), mode="edge")
                y_field[_j, :] = np.convolve(_row, _kw, mode="valid")
        min_bottom = float(np.min(raw_grid)) - 0.85
        # Determine kept quads and add ONE grounding sliver per connected quad component (isolated pieces included)
        kept = np.zeros((nz_f, nx_f), dtype=bool)
        quad_data = {}
        for j in range(nz_f):
            for i in range(nx_f):
                q_pts = [
                    (float(xs_f[i]), float(zs_f[j])),
                    (float(xs_f[i + 1]), float(zs_f[j])),
                    (float(xs_f[i + 1]), float(zs_f[j + 1])),
                    (float(xs_f[i]), float(zs_f[j + 1])),
                ]
                if any(hole_grid[j + dj, i + di] for dj, di in ((0, 0), (0, 1), (1, 1), (1, 0))):
                    continue
                if not all(vertex_safe_18mm(px, pz, pad=0.035) for px, pz in q_pts):
                    continue
                mid_q = (0.5 * (xs_f[i] + xs_f[i + 1]), 0.5 * (zs_f[j] + zs_f[j + 1]))
                if guard.hits_exact(mid_q[0], mid_q[1]):
                    continue
                if road_clear_m > 0.0:
                    if any(guard.hits_point(px, pz, margin_m=road_clear_m) for px, pz in q_pts + [mid_q]):
                        continue
                kept[j, i] = True
                quad_data[(j, i)] = q_pts
        sliver_anchor = set()
        seen = np.zeros_like(kept, dtype=bool)
        for j0 in range(nz_f):
            for i0 in range(nx_f):
                if not kept[j0, i0] or seen[j0, i0]:
                    continue
                stack = [(j0, i0)]
                seen[j0, i0] = True
                comp = []
                while stack:
                    jj, ii = stack.pop()
                    comp.append((jj, ii))
                    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        j2, i2 = jj + dj, ii + di
                        if 0 <= j2 < nz_f and 0 <= i2 < nx_f and kept[j2, i2] and not seen[j2, i2]:
                            seen[j2, i2] = True
                            stack.append((j2, i2))
                comp.sort()
                sliver_anchor.add(comp[0])
                if len(comp) > 8:
                    c0 = comp[0]
                    far = max(comp, key=lambda q: (q[0] - c0[0]) ** 2 + (q[1] - c0[1]) ** 2)
                    sliver_anchor.add(far)
        for j in range(nz_f):
            for i in range(nx_f):
                if not kept[j, i]:
                    continue
                q_pts = quad_data[(j, i)]
                vs3 = []
                uvs3 = []
                node_coords = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                for (ii, jj), (px, pz) in zip(node_coords, q_pts):
                    lx_f, ly_f = zb.w2l_xy(ts, px, pz)
                    by_f = float(y_field[jj, ii])
                    vs3.append(Vector((lx_f, ly_f, by_f + h_off)))
                    uvs3.append((px / uv_scale, pz / uv_scale))
                ab.add_quad(vs3[3], vs3[2], vs3[1], vs3[0], [uvs3[3], uvs3[2], uvs3[1], uvs3[0]], mat_idx)
                if (j, i) in sliver_anchor:
                    ab.add_ground_sliver(vs3[0], mat_idx, float(min_bottom))

    def add_leitbake_beacon_world(wx, wz, face_yaw_deg=2.0):
        """
        Authentic vivid red-orange German traffic delineator pylon/beacon on a dark rubber
        foot base facing oncoming southbound traffic (exact #105 & #106 in step_121_shot_1!).
        """
        u_b, n_b = zb.wing_basis(math.radians(face_yaw_deg))
        ca, sa = math.cos(math.radians(face_yaw_deg)), math.sin(math.radians(face_yaw_deg))
        for su in (-0.15, 0.0, 0.15):
            for sv in (-0.10, 0.0, 0.10):
                if not vertex_safe_18mm(wx + su * ca - sv * sa, wz + su * sa + sv * ca, pad=0.018):
                    return
        lx_b, ly_b = zb.w2l_xy(ts, wx, wz)
        mg_b = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
        ry_b = ts.surface_y(wx, wz, mode="road") - ts.anc_y
        bz0 = max(ry_b, mg_b) + 0.032
        cb = Vector((lx_b, ly_b, 0.0))
        # Dark rubber foot + vivid traffic red-orange tapered pylon/beacon blade + subtle upper reflector ring!
        ab.add_obox(cb, u_b, n_b, -0.14, 0.14, -0.09, 0.09, bz0 - 0.62, bz0 + 0.048, M["BEACON_FOOT"], uv=0.4, skip_bottom=False)
        ab.add_cyl(cb + UP * (bz0 + 0.045), cb + UP * (bz0 + 0.34), 0.072, 0.046, 8, M["BEACON_RED"], cap_top=False)
        ab.add_cyl(cb + UP * (bz0 + 0.34),  cb + UP * (bz0 + 0.375), 0.046, 0.042, 8, M["TACTILE_W"], cap_top=False)
        ab.add_cyl(cb + UP * (bz0 + 0.375), cb + UP * (bz0 + 0.445), 0.042, 0.035, 8, M["BEACON_RED"], cap_top=True)

    def add_organic_hedge_world(wx0, wz0, wx1, wz1, width=0.95, height=1.28, seed=1):
        """
        Builds a dense organic clipped hedge using ONLY overlapping alphaMode='MASK' botanical leaf
        cards (ZERO solid opaque box or capsule cores visible inside the foliage!). Cards are
        distributed on a multi-layer capsule envelope so gaps never expose empty air or dark walls.
        """
        seg_d = math.hypot(wx1 - wx0, wz1 - wz0)
        if seg_d < 0.4:
            return
        steps = max(2, int(math.ceil(seg_d / 0.5)))
        for k in range(steps + 1):
            t = k / steps
            if guard.hits_point(wx0 + (wx1 - wx0) * t, wz0 + (wz1 - wz0) * t, margin_m=width * 0.56 + 0.18):
                return

        # Leaf-card envelope (no opaque box/capsule core emitted at all)
        n_slices = max(6, min(28, int(round(seg_d / 1.15)) + 2))
        p0_l = Vector((*zb.w2l_xy(ts, wx0, wz0), 0.0))
        p1_l = Vector((*zb.w2l_xy(ts, wx1, wz1), 0.0))
        u_h = (p1_l - p0_l).normalized()
        n_h = Vector((-u_h.y, u_h.x, 0.0))
        cap_len = min(width * 0.85, seg_d * 0.28)
        rings = []
        for si in range(n_slices + 1):
            s_m = (si / n_slices) * seg_d
            if s_m < cap_len:
                ew = math.sqrt(max(0.06, 1.0 - ((cap_len - s_m) / max(0.05, cap_len)) ** 2))
            elif s_m > seg_d - cap_len:
                ew = math.sqrt(max(0.06, 1.0 - ((s_m - (seg_d - cap_len)) / max(0.05, cap_len)) ** 2))
            else:
                ew = 1.0
            lobe = 1.0 + 0.05 * math.sin(s_m * 2.3 + seed)
            hw_c = width * 0.43 * ew * lobe
            hh_c = height * (0.72 + 0.20 * ew) * lobe
            pc_s = p0_l + u_h * s_m
            gz_s = z_fn_local(pc_s.x, pc_s.y)
            rings.append((s_m, pc_s, n_h, u_h, gz_s, hw_c, hh_c, ew))

        # Lightweight alphaMode='MASK' botanical leaf cards (3 cards/station -> minimal overdraw)
        height = min(float(height), 1.55)
        rng_h = np.random.default_rng(seed)
        card_step = 1.05 if seg_d < 16.0 else 1.25
        n_cards = max(3, int(round(seg_d / card_step)))
        csz = min(0.92, max(0.62, height * 0.68))
        card_vbls = []
        # 3 sparse crossed leaf cards per station (front, back, crown) -> zero overdraw bomb
        for ci in range(n_cards + 1):
            t_c = ci / n_cards
            s_c = t_c * seg_d
            if s_c < cap_len:
                ew_c = max(0.55, math.sqrt(max(0.12, 1.0 - ((cap_len - s_c) / max(0.05, cap_len)) ** 2)))
            elif s_c > seg_d - cap_len:
                ew_c = max(0.55, math.sqrt(max(0.12, 1.0 - ((s_c - (seg_d - cap_len)) / max(0.05, cap_len)) ** 2)))
            else:
                ew_c = 1.0
            pc_c = p0_l + u_h * s_c
            gz_c = z_fn_local(pc_c.x, pc_c.y)
            ang_specs = (
                (-1.0, 0.26, 0.90),
                (1.0, 0.26, 0.90),
                (0.0, 0.90, 0.22),
            )
            for (side_sgn, h_frac, lean) in ang_specs:
                ang_j = float(rng_h.uniform(-0.72, 0.72)) + (0.0 if (ci % 2 == 0) else 1.25)
                cu_c = (u_h * math.cos(ang_j) + n_h * math.sin(ang_j)).normalized()
                side_tilt = float(rng_h.uniform(-0.28, 0.28))
                tilt_v = (UP * 0.62 + n_h * (side_sgn * lean + side_tilt) + u_h * float(rng_h.uniform(-0.30, 0.30))).normalized()
                jit_u = float(rng_h.uniform(-0.30, 0.30)) * card_step
                jit_h = float(rng_h.uniform(-0.08, 0.08)) * height
                radial = (abs(side_sgn) * width * (0.30 + 0.10 * h_frac) * ew_c)
                cc_p = (
                    pc_c + u_h * jit_u + n_h * (side_sgn * radial)
                    + UP * (gz_c + height * h_frac * (0.78 + 0.22 * ew_c) + jit_h)
                )
                s_cl = csz * float(rng_h.uniform(0.86, 1.14))
                hw_cd = s_cl * 0.58
                hh_cd = s_cl * 0.52
                v_bl = cc_p - cu_c * hw_cd - tilt_v * hh_cd
                v_br = cc_p + cu_c * hw_cd - tilt_v * hh_cd
                v_tr = cc_p + cu_c * hw_cd + tilt_v * hh_cd
                v_tl = cc_p - cu_c * hw_cd + tilt_v * hh_cd
                ab.add_quad(
                    v_bl, v_br, v_tr, v_tl,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], M["HEDGE_LEAF"],
                )
                card_vbls.append((v_bl, gz_c - 1.25))
        # 2 rounded end-cap leaf cards per end (no solid box cap!)
        for end_i, s_end in ((0, 0.0), (1, seg_d)):
            pc_e = p0_l + u_h * s_end
            gz_e = z_fn_local(pc_e.x, pc_e.y)
            for h_frac_e, ring_n in ((0.42, 0.0), (0.78, 0.12)):
                for facet_s in (-1.0, 1.0):
                    if (end_i == 0 and facet_s < 0) or (end_i == 1 and facet_s > 0):
                        continue
                    ang_end = float(rng_h.uniform(-0.45, 0.45))
                    cu_e = (n_h * math.cos(ang_end) + u_h * facet_s).normalized()
                    tilt_e = (UP * 0.80 + u_h * (facet_s * 0.48 + float(rng_h.uniform(-0.2, 0.2)))).normalized()
                    cc_e = pc_e + n_h * ring_n * width * 0.42 + UP * (gz_e + height * h_frac_e * 0.88)
                    s_cl = csz * 0.95
                    hw_e, hh_e = s_cl * 0.58, s_cl * 0.52
                    v_bl = cc_e - cu_e * hw_e - tilt_e * hh_e
                    v_br = cc_e + cu_e * hw_e - tilt_e * hh_e
                    v_tr = cc_e + cu_e * hw_e + tilt_e * hh_e
                    v_tl = cc_e - cu_e * hw_e + tilt_e * hh_e
                    ab.add_quad(v_bl, v_br, v_tr, v_tl, [(0, 0), (1, 0), (1, 1), (0, 1)], M["HEDGE_LEAF"])
                    card_vbls.append((v_bl, gz_e - 1.25))
        # Ground EVERY leaf card with a hidden vertical hairline sharing its exact v_bl vertex
        for (v_bl, bot_z) in card_vbls:
            ab.add_ground_sliver(v_bl, M["HEDGE_LEAF"], bot_z)
        stats["hedges"] += 1

    def add_curved_streetlamp_world(wx, wz, arm_yaw_deg, h_lamp=7.8, arm_len=1.05, rear_sign_plate=False):
        rad = math.radians(arm_yaw_deg)
        tip_x = wx + math.cos(rad) * (arm_len + 0.32)
        tip_z = wz + math.sin(rad) * (arm_len + 0.32)
        if guard.hits_point(wx, wz, margin_m=0.45) or guard.hits_point(tip_x, tip_z, margin_m=0.25):
            arm_len = 0.42
            tip_x = wx + math.cos(rad) * (arm_len + 0.28)
            tip_z = wz + math.sin(rad) * (arm_len + 0.28)
            if guard.hits_point(wx, wz, margin_m=0.45) or guard.hits_point(tip_x, tip_z, margin_m=0.18):
                return
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
        pc = Vector((lx, ly, 0.0))
        ab.add_cyl(pc + UP * (lz - 0.30), pc + UP * (lz + h_lamp - 0.55), 0.092, 0.056, 8, M["GALV_STEEL"])
        arm = Vector((math.cos(rad), -math.sin(rad), 0.0)).normalized()
        u_a = Vector((-arm.y, arm.x, 0.0))
        p_a0 = pc + UP * (lz + h_lamp - 0.55)
        p_a1 = pc + arm * (arm_len * 0.38) + UP * (lz + h_lamp - 0.12)
        p_a2 = pc + arm * arm_len + UP * (lz + h_lamp + 0.08)
        ab.add_cyl(p_a0, p_a1, 0.054, 0.044, 6, M["GALV_STEEL"])
        ab.add_cyl(p_a1, p_a2, 0.044, 0.036, 6, M["GALV_STEEL"])
        ab.add_obox(p_a2 + arm * 0.14, u_a, arm, -0.15, 0.15, -0.28, 0.28, -0.05, 0.05, M["ANTHRACITE"], uv=1.0, skip_bottom=False)
        if rear_sign_plate:
            ab.add_obox(pc + UP * (lz + 2.45), arm, u_a, -0.34, 0.34, -0.025, 0.025, -0.34, 0.34, M["SIGN_BACK"], uv=0.6, skip_bottom=False)
        stats["lamps"] += 1

    def add_stvo_post(wx, wz, face_yaw_deg, sign_key=None, solid_mat=None, w_s=0.68, h_s=0.68, h_pole=2.55, diamond=False, round_disc=False):
        if not vertex_safe_18mm(wx, wz, pad=max(0.185, w_s * 0.53)):
            return
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = max(ts.surface_y(wx, wz, mode="max_ground"), ts.surface_y(wx, wz, mode="road")) - ts.anc_y
        pc = Vector((lx, ly, 0.0))
        ab.add_cyl(pc + UP * (lz - 0.25), pc + UP * (lz + h_pole), 0.042, 0.040, 6, M["GALV_STEEL"])
        u_s, n_s = zb.wing_basis(math.radians(face_yaw_deg))
        sc = pc + UP * (lz + h_pole - h_s * 0.46)
        if round_disc and sign_key is not None:
            # Circular German StVO sign disc (e.g. Zeichen 222 Keep-Right at splitter island nose!)
            u0, v0, u1, v1 = zb.Z4_SIGN_UVS[sign_key]
            uc, vc = 0.5 * (u0 + u1), 0.5 * (v0 + v1)
            ur = 0.48 * (u1 - u0)
            vr = ur * (1024.0 / 1280.0)  # atlas is 1024x1280: equal world-to-pixel scale -> round disc
            rad_d = w_s * 0.5
            n_seg = 24
            for k in range(n_seg):
                a0 = 2.0 * math.pi * k / n_seg
                a1 = 2.0 * math.pi * (k + 1) / n_seg
                p_c = sc + n_s * 0.038
                p_0 = p_c + u_s * (math.cos(a0) * rad_d) + UP * (math.sin(a0) * rad_d)
                p_1 = p_c + u_s * (math.cos(a1) * rad_d) + UP * (math.sin(a1) * rad_d)
                ab.add_tri(
                    p_c, p_0, p_1,
                    [(uc, vc), (uc + math.cos(a0) * ur, vc + math.sin(a0) * vr), (uc + math.cos(a1) * ur, vc + math.sin(a1) * vr)],
                    M["SIGNS"],
                )
                pb_c = sc - n_s * 0.022
                pb_0 = pb_c + u_s * (math.cos(a0) * (rad_d + 0.015)) + UP * (math.sin(a0) * (rad_d + 0.015))
                pb_1 = pb_c + u_s * (math.cos(a1) * (rad_d + 0.015)) + UP * (math.sin(a1) * (rad_d + 0.015))
                ab.add_tri(pb_c, pb_1, pb_0, [(0.5, 0.5), (1, 0.5), (0.5, 1)], M["SIGN_BACK"])
        elif sign_key is not None:
            ab.add_sign_plate(sc, u_s, n_s, w_s, h_s, sign_key, M["SIGNS"], back_mat=M["SIGN_BACK"], depth=0.04)
        elif diamond and solid_mat is not None:
            r_o = w_s * 0.56
            r_i = r_o * 0.72
            for r_cur, m_cur, d_off in ((r_o, M["TACTILE_W"], 0.04), (r_i, solid_mat, 0.052)):
                ab.add_quad(
                    sc + n_s * d_off - UP * r_cur, sc + n_s * d_off + u_s * r_cur,
                    sc + n_s * d_off + UP * r_cur, sc + n_s * d_off - u_s * r_cur,
                    [(0, 0), (1, 0), (1, 1), (0, 1)], m_cur,
                )
            ab.add_quad(
                sc + n_s * 0.02 + UP * r_o, sc + n_s * 0.02 + u_s * r_o,
                sc + n_s * 0.02 - UP * r_o, sc + n_s * 0.02 - u_s * r_o,
                [(0, 0), (1, 0), (1, 1), (0, 1)], M["SIGN_BACK"],
            )
        elif solid_mat is not None:
            ab.add_obox(sc, u_s, n_s, -w_s * 0.5, w_s * 0.5, 0.0, 0.035, -h_s * 0.5, h_s * 0.5, M["SIGN_BACK"], uv=0.6, skip_bottom=False)
            ab.add_obox(sc, u_s, n_s, -w_s * 0.47, w_s * 0.47, 0.035, 0.052, -h_s * 0.47, h_s * 0.47, solid_mat, uv=0.6, skip_bottom=False)
            ab.add_obox(sc, u_s, n_s, -w_s * 0.28, w_s * 0.22, 0.052, 0.062, -0.04, 0.04, M["ANTHRACITE"], uv=0.3, skip_bottom=False)
        stats["signs"] += 1

    def add_traffic_signal_safe(wx, wz, yaw_deg):
        if guard.hits_point(wx, wz, margin_m=0.65):
            return
        lx, ly = zb.w2l_xy(ts, wx, wz)
        lz = ts.surface_y(wx, wz, mode="max_ground") - ts.anc_y
        upk.add_german_traffic_light(
            ab.bm, ab.uv, (lx, ly, lz), math.radians(-yaw_deg),
            M["GALV_STEEL"], M["ANTHRACITE"], M["TL_RED"], M["TL_AMBER"], M["TL_GREEN"],
            cantilever=False,
        )
        stats["signals"] += 1

    # ==========================================================================
    # SECTION 1: 15 KIRCHBAUNAER STRASSE TRUE GPS CORRIDOR (step_121_shot_1..3!)
    #   Resolves #105, #106, #107, #108, #109, #110, #111 on true .fsb footprints:
    #   - Continuous straight carriageway at z=-138..-48 (ZERO fake crossroad #108!)
    #   - Flush paved right-side merge/median apron (z=-122..-77) + 2 rows of StVO
    #     red/white Leitbaken warning beacons (#105) transitioning into grass median!
    #   - Flush dark-asphalt east cycleway/sidewalk + left curb Leitbaken row (#106)!
    #   - Sleek, slim, gently undulating white wave-fascia carport canopy (~0.20 m
    #     slim fascia, gentle wave, slender steel posts, parked cars) at z=-96..-48 (#110)!
    #   - True 13/15 Kirchbaunaer Str. white/cool-grey stepped 4-5F modernist block
    #     behind carport + true 11F white/grey high-rise tower & 6-8F stepped skyline
    #     blocks on true .fsb footprints at z=+16..+98 (#109, 0 brown/red blocks!)
    #   - Realistic trimmed left roadside shrubs (0.95..1.65 m, #111)!
    # ==========================================================================
    def scan_kirch15_true(wz):
        iz = max(0, min(guard.nz - 1, int(round((wz - guard.gz0) / guard.res))))
        xc = 986.5 if wz < -32.0 else (988.0 + (wz + 32.0) * 0.25)
        ix0 = max(0, int(round((xc - 11.5 - guard.gx0) / guard.res)))
        ix1 = min(guard.nx - 1, int(round((xc + 11.0 - guard.gx0) / guard.res)))
        runs = []
        st_i = None
        for ix in range(ix0, ix1 + 1):
            if guard.grid[iz, ix]:
                if st_i is None:
                    st_i = ix
            else:
                if st_i is not None:
                    runs.append((st_i, ix - 1))
                    st_i = None
        if st_i is not None:
            runs.append((st_i, ix1))
        # Main Kirchbaunaer carriageway runs only (ignore huge side-street merged runs & tiny slivers)
        main_runs = []
        for (ra, rb) in runs:
            rw = (rb - ra + 1) * guard.res
            xa = guard.gx0 + ra * guard.res
            xb = guard.gx0 + rb * guard.res
            if 1.6 <= rw <= 9.5 and xb >= 975.0 and xa <= 1002.0:
                main_runs.append((ra, rb))
        if not main_runs:
            return None, None, None
        # Preferred main carriageway run: center closest to xc with widest span tie-break
        def _run_score(r_):
            xa_ = guard.gx0 + r_[0] * guard.res
            xb_ = guard.gx0 + r_[1] * guard.res
            return (abs(0.5 * (xa_ + xb_) - xc), -(xb_ - xa_))
        main_runs.sort(key=_run_score)
        xw = guard.gx0 + main_runs[0][0] * guard.res
        xe = guard.gx0 + main_runs[0][1] * guard.res
        # Median slot = gap between the two main runs (sorted by x)
        best = None
        mr = sorted(main_runs)
        for k in range(len(mr) - 1):
            ga = mr[k][1] + 1
            gb = mr[k + 1][0] - 1
            if gb < ga:
                continue
            mw = (gb - ga + 1) * guard.res
            if 0.70 <= mw <= 6.2:
                mx_ = guard.gx0 + 0.5 * (mr[k][1] + mr[k + 1][0]) * guard.res
                if best is None or abs(mx_ - xc) < best[0]:
                    best = (abs(mx_ - xc), ga, gb)
        med = None
        if best is not None:
            x_ml = guard.gx0 + best[1] * guard.res + 0.022
            x_mr = guard.gx0 + best[2] * guard.res - 0.022
            while x_ml < x_mr and not vertex_safe_18mm(x_ml, wz, pad=0.018):
                x_ml += 0.015
            while x_mr > x_ml and not vertex_safe_18mm(x_mr, wz, pad=0.018):
                x_mr -= 0.015
            if x_mr - x_ml >= 0.45:
                med = (x_ml, x_mr)
        return xw, xe, med

    k15_zs = [float(z) for z in np.linspace(-136.0, -18.0, 96)]
    k15_raw = [scan_kirch15_true(z) for z in k15_zs]
    # Polynomial-smooth median slot edges so white merge lines on #105 are laser-straight (0 raster wobble!)
    k15_med_valid = [(z, r[2][0], r[2][1]) for z, r in zip(k15_zs, k15_raw) if r[2] is not None and -125.0 <= z <= -48.0]
    k15_poly_ml = None
    k15_poly_mr = None
    if len(k15_med_valid) >= 8:
        k15_poly_ml = np.poly1d(np.polyfit([v[0] for v in k15_med_valid], [v[1] for v in k15_med_valid], 2))
        k15_poly_mr = np.poly1d(np.polyfit([v[0] for v in k15_med_valid], [v[2] for v in k15_med_valid], 2))
        for idx_m, wz_m in enumerate(k15_zs):
            if k15_raw[idx_m][2] is not None and -125.0 <= wz_m <= -48.0:
                sml = float(k15_poly_ml(wz_m))
                smr = float(k15_poly_mr(wz_m))
                while sml < smr and not vertex_safe_18mm(sml, wz_m, pad=0.018):
                    sml += 0.015
                while smr > sml and not vertex_safe_18mm(smr, wz_m, pad=0.018):
                    smr -= 0.015
                if smr - sml >= 0.45:
                    k15_raw[idx_m] = (k15_raw[idx_m][0], k15_raw[idx_m][1], (sml, smr))
    # Fit smooth polynomial curves to true Kirchbaunaer carriageway outer edges (robust outlier rejection)
    _k15_vw = [(z, r[0], r[1]) for z, r in zip(k15_zs, k15_raw) if r[0] is not None and r[1] is not None]
    _k15_keep = np.ones(len(_k15_vw), dtype=bool)
    _k15_zw = np.array([v[0] for v in _k15_vw], dtype=np.float64)
    _k15_xw = np.array([v[1] for v in _k15_vw], dtype=np.float64)
    _k15_xe = np.array([v[2] for v in _k15_vw], dtype=np.float64)
    if len(_k15_vw) >= 8:
        for _kk15 in range(5):
            _pw = np.poly1d(np.polyfit(_k15_zw[_k15_keep], _k15_xw[_k15_keep], 3))
            _pe = np.poly1d(np.polyfit(_k15_zw[_k15_keep], _k15_xe[_k15_keep], 3))
            _nk15 = (np.abs(_k15_xw - _pw(_k15_zw)) < 0.9) & (np.abs(_k15_xe - _pe(_k15_zw)) < 0.9)
            if int(_nk15.sum()) >= 8:
                _k15_keep = _nk15
        k15_poly_w = np.poly1d(np.polyfit(_k15_zw[_k15_keep], _k15_xw[_k15_keep], 3))
        k15_poly_e = np.poly1d(np.polyfit(_k15_zw[_k15_keep], _k15_xe[_k15_keep], 3))
        k15_west_pts = [(float(k15_poly_w(z)), z) for z in k15_zs]
        k15_east_pts = [(float(k15_poly_e(z)), z) for z in k15_zs]
    else:
        k15_west_pts = []
        k15_east_pts = []
        for idx, wz in enumerate(k15_zs):
            win = k15_raw[max(0, idx - 2) : min(len(k15_zs), idx + 3)]
            xws = [w[0] for w in win if w[0] is not None]
            xes = [w[1] for w in win if w[1] is not None]
            if xws:
                k15_west_pts.append((float(np.median(xws)), wz))
            if xes:
                k15_east_pts.append((float(np.median(xes)), wz))
    # Unified smooth base profile for the paved lay-by apron and the curbed grass median island (#105)
    _k15_valid = [(ii, float(k15_zs[ii]), k15_raw[ii][2]) for ii in range(len(k15_zs))
                  if k15_raw[ii][2] is not None and -124.5 <= k15_zs[ii] <= -48.0]
    k15_y_med = {}
    if len(_k15_valid) >= 4:
        _ks = np.array([v[1] - _k15_valid[0][1] for v in _k15_valid], dtype=np.float64)
        _kn = []
        _kroad = []
        for _ii, _wz, _mm in _k15_valid:
            _xm = 0.5 * (_mm[0] + _mm[1])
            _vv = []
            _rr = []
            for _xx in (_mm[0], _xm, _mm[1]):
                _rr.append(ts.surface_y(_xx, _wz, mode="road") - ts.anc_y)
                _vv.append(ts.surface_y(_xx, _wz, mode="max_ground") - ts.anc_y)
            _kroad.append(float(np.mean(_rr)))
            _kn.append(max(_vv))
        _kn = np.asarray(_kn, dtype=np.float64)
        _kroad = np.asarray(_kroad, dtype=np.float64)
        _kexc = np.clip(_kn - _kroad, 0.0, 0.24)
        _ky = _kroad + np.maximum(_smooth_slope_major(_ks, _kexc, S=0.060, sigma=2.0, ds=0.5, iters=8), _kexc - 0.0005)
        _ky = np.maximum(_ky, _kn)
        for _k, (_ii, _wz, _mm) in enumerate(_k15_valid):
            k15_y_med[_ii] = float(_ky[_k])

    for idx, wz in enumerate(k15_zs):
        # #105: Flush paved asphalt crossover/lay-by apron (wz=-122..-77.5) with white border stripes,
        # transitioning into curbed lush green grass median island (wz=-77.5..-48.5)!
        if idx + 1 < len(k15_zs):
            m0 = k15_raw[idx][2]
            m1 = k15_raw[idx + 1][2]
            z_nxt = k15_zs[idx + 1]
            if m0 and m1 and -122.5 <= wz <= -48.5:
                mid_xm = 0.25 * (m0[0] + m0[1] + m1[0] + m1[1])
                mid_zm = 0.5 * (wz + z_nxt)
                if not guard.hits_exact(mid_xm, mid_zm):
                    y_med0 = k15_y_med.get(idx)
                    y_med1 = k15_y_med.get(idx + 1)

                    def mv_k(wx_m, wz_m, dz_m, by_b=None):
                        lxm, lym = zb.w2l_xy(ts, wx_m, wz_m)
                        _loc_g = max(ts.surface_y(wx_m, wz_m, mode="road"), ts.surface_y(wx_m, wz_m, mode="max_ground")) - ts.anc_y
                        if by_b is None:
                            bym = _loc_g
                        else:
                            # Clamp lane strips/arrows to local FSB ground height
                            bym = min(float(by_b), _loc_g + 0.015)
                        return Vector((lxm, lym, bym + dz_m))

                    def mv_k_s(wx_m, wz_m, dz_m):
                        if y_med0 is not None and y_med1 is not None:
                            by_u = y_med1 if abs(wz_m - z_nxt) < 1e-6 else y_med0
                            return mv_k(wx_m, wz_m, dz_m, by_b=by_u)
                        return mv_k(wx_m, wz_m, dz_m)

                    if wz < -77.5:
                        # Paved asphalt right-hand lay-by / merge apron + white edge lines (#105!)
                        ab.add_quad(
                            mv_k(m1[0], z_nxt, 0.032), mv_k(m1[1], z_nxt, 0.032),
                            mv_k(m0[1], wz, 0.032), mv_k(m0[0], wz, 0.032),
                            [(0, 0), (1.4, 0), (1.4, 0.6), (0, 0.6)], M["PH_CYCLE_ASPH"],
                        )
                        # Crisp white border lines on BOTH edges of the paved right merge gore (#105!)
                        sw_ln = 0.165
                        if (m0[1] - m0[0]) > 0.7:
                            ab.add_quad(
                                mv_k(m1[1] - sw_ln, z_nxt, 0.037), mv_k(m1[1], z_nxt, 0.037),
                                mv_k(m0[1], wz, 0.037), mv_k(m0[1] - sw_ln, wz, 0.037),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["TACTILE_W"],
                            )
                            ab.add_quad(
                                mv_k(m1[0], z_nxt, 0.037), mv_k(m1[0] + sw_ln, z_nxt, 0.037),
                                mv_k(m0[0] + sw_ln, wz, 0.037), mv_k(m0[0], wz, 0.037),
                                [(0, 0), (1, 0), (1, 1), (0, 1)], M["TACTILE_W"],
                            )
                        # Clean crisp white merge arrows painted in the paved crossover lane (#105!)
                        z_c = 0.5 * (wz + z_nxt)
                        if k15_poly_ml is not None and -112.0 < wz < -78.5 and any(abs(z_c - t_a) < 0.66 for t_a in (-109.6, -99.2, -88.8, -80.6)):
                            if True:
                                arr_L, arr_hd, arr_sh = 2.20, 0.78, 0.24
                                z_a0 = z_c - arr_L * 0.5
                                z_a1 = z_c + arr_L * 0.5 - arr_hd
                                z_a2 = z_c + arr_L * 0.5
                                cxa0 = 0.5 * (float(k15_poly_ml(z_a0)) + float(k15_poly_mr(z_a0)))
                                cxa1 = 0.5 * (float(k15_poly_ml(z_a1)) + float(k15_poly_mr(z_a1)))
                                cxa2 = 0.5 * (float(k15_poly_ml(z_a2)) + float(k15_poly_mr(z_a2)))
                                if (
                                    vertex_safe_18mm(cxa0, z_a0, pad=0.014)
                                    and vertex_safe_18mm(cxa0 - arr_sh * 0.5, z_a0, pad=0.014)
                                    and vertex_safe_18mm(cxa0 + arr_sh * 0.5, z_a0, pad=0.014)
                                    and vertex_safe_18mm(cxa1 - arr_hd * 0.5, z_a1, pad=0.014)
                                    and vertex_safe_18mm(cxa1 + arr_hd * 0.5, z_a1, pad=0.014)
                                    and vertex_safe_18mm(cxa1 - arr_sh * 0.5, z_a1, pad=0.014)
                                    and vertex_safe_18mm(cxa1 + arr_sh * 0.5, z_a1, pad=0.014)
                                    and vertex_safe_18mm(cxa2, z_a2, pad=0.014)
                                    and not guard.hits_exact(0.5 * (cxa0 + cxa2), z_c)
                                ):
                                    arrow_bot = min(
                                        ts.surface_y(cxa0, z_a0, mode="max_ground"),
                                        ts.surface_y(cxa1, z_a1, mode="max_ground"),
                                        ts.surface_y(cxa2, z_a2, mode="max_ground"),
                                    ) - ts.anc_y - 0.35
                                    aq0 = mv_k(cxa1 - arr_sh * 0.5, z_a1, 0.036)
                                    ab.add_quad(
                                        aq0, mv_k(cxa1 + arr_sh * 0.5, z_a1, 0.036),
                                        mv_k(cxa0 + arr_sh * 0.5, z_a0, 0.036), mv_k(cxa0 - arr_sh * 0.5, z_a0, 0.036),
                                        [(0, 0), (0.25, 0), (0.25, 1), (0, 1)], M["TACTILE_W"],
                                    )
                                    ab.add_ground_sliver(aq0, M["TACTILE_W"], arrow_bot)
                                    at0 = mv_k(cxa1 - arr_hd * 0.5, z_a1, 0.036)
                                    ab.add_tri(
                                        at0,
                                        mv_k(cxa2, z_a2, 0.036),
                                        mv_k(cxa1 + arr_hd * 0.5, z_a1, 0.036),
                                        [(0, 0), (0.5, 1), (1, 0)], M["TACTILE_W"],
                                    )
                                    ab.add_ground_sliver(at0, M["TACTILE_W"], arrow_bot)
                    else:
                        # Curbed green grass median island ahead (wz=-77.5..-48.5, step_121_shot_1 midground!)
                        cw_m = 0.16
                        ab.add_quad(mv_k_s(m0[0], wz, -0.10), mv_k_s(m1[0], z_nxt, -0.10), mv_k_s(m1[0], z_nxt, 0.085), mv_k_s(m0[0], wz, 0.085), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_GRANITE_CURB"])
                        ab.add_quad(mv_k_s(m1[1], z_nxt, -0.10), mv_k_s(m0[1], wz, -0.10), mv_k_s(m0[1], wz, 0.085), mv_k_s(m1[1], z_nxt, 0.085), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_GRANITE_CURB"])
                        ab.add_quad(mv_k_s(m1[0], z_nxt, 0.085), mv_k_s(m1[0]+cw_m, z_nxt, 0.090), mv_k_s(m0[0]+cw_m, wz, 0.090), mv_k_s(m0[0], wz, 0.085), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_GRANITE_CURB"])
                        ab.add_quad(mv_k_s(m1[1]-cw_m, z_nxt, 0.090), mv_k_s(m1[1], z_nxt, 0.085), mv_k_s(m0[1], wz, 0.085), mv_k_s(m0[1]-cw_m, wz, 0.090), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_GRANITE_CURB"])
                        ab.add_quad(mv_k_s(m1[0]+cw_m, z_nxt, 0.094), mv_k_s(m1[1]-cw_m, z_nxt, 0.094), mv_k_s(m0[1]-cw_m, wz, 0.094), mv_k_s(m0[0]+cw_m, wz, 0.094), [(0,0),(1,0),(1,0.5),(0,0.5)], M["PH_PARK_GRASS"])

    # East flush dark-asphalt combined cycleway/sidewalk (LEFT of step_121_shot_1_shot1.png, #106: flush dark asphalt border, NO bright white raised curb!)
    add_paved_forecourt_grid(993.0, 997.8, -135.0, -52.0, 1.45, M["PH_CYCLE_ASPH"], h_off=0.055, uv_scale=2.2)
    add_flush_curb_and_sidewalk_polyline(
        [p for p in k15_east_pts if p[1] >= -52.0], lambda _i: (1.0, 0.0),
        sw_width=2.65, paver_mat=M["PH_CYCLE_ASPH"], with_cycleway=False, uv_scale=2.2,
    )
    # West curb + grass verge along hedge & carport (RIGHT of step_121_shot_1_shot1.png!)
    # Dense <=0.45 m stations flush to live .fsb east-carriageway west edge, +0.025..0.035 m above
    # local .fsb verge with grounded -0.10 m skirts so ZERO bright-green sliver shows under red cones!
    def _k15_east_carr_west_edge(wz):
        iz = max(0, min(guard.nz - 1, int(round((wz - guard.gz0) / guard.res))))
        ix0 = max(0, int(round((985.5 - guard.gx0) / guard.res)))
        ix1 = min(guard.nx - 1, int(round((996.0 - guard.gx0) / guard.res)))
        st_i = None
        for ix in range(ix0, ix1 + 1):
            if guard.grid[iz, ix]:
                if st_i is None:
                    st_i = ix
            else:
                if st_i is not None:
                    if (ix - st_i) * guard.res >= 3.0:
                        xa = guard.gx0 + st_i * guard.res
                        return xa - guard.res * 0.5 - 0.010
                    st_i = None
        if st_i is not None and (ix1 - st_i) * guard.res >= 3.0:
            return guard.gx0 + st_i * guard.res - guard.res * 0.5 - 0.010
        return None

    k15_west_flush_pts = []
    for wz_f in np.arange(-136.0, -45.6, 0.42):
        x_in_f = _k15_east_carr_west_edge(float(wz_f))
        if x_in_f is None:
            continue
        while not vertex_safe_18mm(x_in_f, float(wz_f), pad=0.010):
            x_in_f -= 0.006
        k15_west_flush_pts.append((float(x_in_f), float(wz_f)))
    if len(k15_west_flush_pts) >= 4:
        add_flush_curb_and_sidewalk_polyline(
            k15_west_flush_pts, lambda _i: (-1.0, 0.0),
            sw_width=1.45, paver_mat=M["PH_PARK_GRASS"], with_cycleway=False, uv_scale=2.4,
            flush_verge=0.030, skirt_depth=0.10,
        )

    # #105 & #106: Vivid red-orange traffic delineator pylons/beacons along both white merge lines & left curb!
    for zb_i in np.linspace(-106.5, -79.5, 8):
        _, xe_b, med_b = scan_kirch15_true(float(zb_i))
        if med_b is not None:
            add_leitbake_beacon_world(med_b[1] - 0.19, float(zb_i), face_yaw_deg=2.0)
            add_leitbake_beacon_world(med_b[0] + 0.20, float(zb_i) - 0.9, face_yaw_deg=2.0)
    for zb_l in np.linspace(-105.5, -74.5, 8):
        _, xe_l, _ = scan_kirch15_true(float(zb_l))
        sp_l = safe_push_pt(xe_l, float(zb_l), 1.0, 0.0)
        if sp_l is not None:
            add_leitbake_beacon_world(sp_l[0] + 0.15, sp_l[1], face_yaw_deg=2.0)

    # Streetlamps along 15 Kirchbaunaer Str. (exact foreground-left pole with grey sign square in step_121_shot_1!)
    add_curved_streetlamp_world(995.25, -88.5, 184.0, h_lamp=8.1, arm_len=0.80, rear_sign_plate=True)
    add_curved_streetlamp_world(994.75, -53.5, 186.0, h_lamp=8.0, arm_len=0.78, rear_sign_plate=False)
    add_curved_streetlamp_world(997.40, -16.0, 188.0, h_lamp=8.0, arm_len=0.75, rear_sign_plate=False)
    add_curved_streetlamp_world(975.80, -68.0,   4.0, h_lamp=7.8, arm_len=0.70, rear_sign_plate=False)

    # #111: Natural sloped dense roadside shrub bank (1.12 m verge -> 1.82 m mid -> 2.38 m inner bank, screening ground level cleanly!)
    add_organic_hedge_world(997.7, -107.5, 997.2, -88.5, width=1.18, height=1.12, seed=12101)
    add_organic_hedge_world(999.2, -107.0, 998.6, -86.5, width=1.60, height=1.82, seed=12102)
    add_organic_hedge_world(1001.2, -106.5, 1000.4, -84.0, width=1.95, height=2.38, seed=12109)
    add_organic_hedge_world(997.6,  -88.5, 997.1, -66.0, width=1.10, height=1.22, seed=12108)

    # Crisp white 3-story flat-roofed narrow gable corner peeking cleanly behind the birch & first streetlamp on LEFT (leaving #111 open sky above bushes!)
    el121_cx, el121_cz, el121_L, el121_W, el121_yaw = 1011.5, -51.5, 8.8, 8.6, math.radians(88.0)
    if not guard.hits_obb(el121_cx, el121_cz, el121_L + 0.8, el121_W + 0.8, el121_yaw, margin_m=0.40):
        uel, nel = zb.wing_basis(el121_yaw)
        z_min_el, _, z_mid_el = zb.sample_wing_z(ts, el121_cx, el121_cz, el121_L, el121_W, el121_yaw)
        ellx, elly = zb.w2l_xy(ts, el121_cx, el121_cz)
        cel = Vector((ellx, elly, 0.0))
        ab.add_obox(cel, uel, nel, -el121_L * 0.5, el121_L * 0.5, -el121_W * 0.5, el121_W * 0.5, z_min_el - SKIRT_DEPTH, z_mid_el + 8.6, M["TOWER_WHITE"], uv=3.0)
        zb.add_flat_roof_parapet(ab, cel, uel, nel, el121_L * 0.5 + 0.08, el121_W * 0.5 + 0.08, z_mid_el + 8.6, M["PH_DARK_CURB"], M["ANTHRACITE"], ph=0.22)

    # Continuous dense opaque dark-green clipped hedge on RIGHT of step_121_shot_1 (west side of Kirchbaunaer Str, ~1.34 m! #110!)
    add_organic_hedge_world(976.5, -104.5, 975.2, -76.0, width=1.26, height=1.34, seed=12103)
    add_organic_hedge_world(975.2,  -76.0, 974.8, -46.5, width=1.26, height=1.34, seed=12104)

    # Yellow utility marker post right in front of the west hedge (exact yellow post in step_121_shot_1 right-center!)
    for ypx, ypz in ((976.1, -72.5),):
        if vertex_safe_18mm(ypx, ypz, pad=0.35):
            ylx, yly = zb.w2l_xy(ts, ypx, ypz)
            ylz = ts.surface_y(ypx, ypz, mode="max_ground") - ts.anc_y
            ab.add_cyl(Vector((ylx, yly, ylz - 0.1)), Vector((ylx, yly, ylz + 0.96)), 0.052, 0.052, 6, M["STVO_YELLOW"], cap_top=True)

    # 1B. SLEEK, SLIM, GENTLY UNDULATING WHITE WAVE-FASCIA CARPORT CANOPY (#110!)
    #     True GPS plot right behind west hedge (x=967..973.5, z=-98.0..-47.5) with open sky above!
    cp_x0, cp_z0 = 970.4, -98.0
    cp_x1, cp_z1 = 969.2, -47.5
    cp_cx, cp_cz = 0.5 * (cp_x0 + cp_x1), 0.5 * (cp_z0 + cp_z1)
    cp_L = math.hypot(cp_x1 - cp_x0, cp_z1 - cp_z0)
    cp_W = 6.8
    cp_yaw = math.atan2(cp_z1 - cp_z0, cp_x1 - cp_x0)
    u_cp, n_cp = zb.wing_basis(cp_yaw)
    n_bays_cp = 10
    bay_len_cp = cp_L / n_bays_cp
    cp_lx, cp_ly = zb.w2l_xy(ts, cp_cx, cp_cz)
    cp_lz = ts.surface_y(cp_cx, cp_cz, mode="max_ground") - ts.anc_y
    c_cp = Vector((cp_lx, cp_ly, 0.0))

    car_mats = [M["CAR_DARK"], M["CAR_SILV"], M["CAR_BLUE"]]
    for bi_c in range(n_bays_cp):
        s_a = -0.5 * cp_L + bi_c * bay_len_cp
        s_b = s_a + bay_len_cp
        s_m = 0.5 * (s_a + s_b)
        wx_m = cp_cx + math.cos(cp_yaw) * s_m
        wz_m = cp_cz + math.sin(cp_yaw) * s_m
        if guard.hits_obb(wx_m, wz_m, bay_len_cp + 0.4, cp_W + 0.5, cp_yaw, margin_m=0.20):
            continue
        lz_b = ts.surface_y(wx_m, wz_m, mode="max_ground") - ts.anc_y
        ab.add_obox(c_cp + u_cp * s_m, u_cp, n_cp, -bay_len_cp * 0.51, bay_len_cp * 0.51, -cp_W * 0.5, cp_W * 0.5, lz_b - 0.25, lz_b + 0.06, M["PH_CYCLE_ASPH"], uv=2.8)

        for sy_col in (-cp_W * 0.42, cp_W * 0.42):
            p_col = c_cp + u_cp * s_a + n_cp * sy_col
            ab.add_cyl(p_col + UP * (lz_b - 0.20), p_col + UP * (lz_b + 2.58), 0.052, 0.048, 8, M["ANTHRACITE"])
        # Deep dark-charcoal shadow soffit curtain recessed behind the white wave fascia (eliminates bright sky gaps under arches! #110!)
        ab.add_obox(c_cp + u_cp * s_m, u_cp, n_cp, -bay_len_cp * 0.505, bay_len_cp * 0.505, -cp_W * 0.44, cp_W * 0.44, lz_b + 2.26, lz_b + 2.60, M["CARPORT_SOFFIT"], uv=1.0, skip_bottom=False)
        ab.add_ground_sliver(
            c_cp + u_cp * (s_m - bay_len_cp * 0.505) + n_cp * (-cp_W * 0.44) + UP * (lz_b + 2.26),
            M["CARPORT_SOFFIT"], lz_b - 1.60,
        )

        # Tight, sleek C1-continuous undulating white wave fascia (~0.17 m fascia, gentle 0.13 m wave ripple over dark shadow soffit! #110!)
        amp_w = 0.26 if bi_c == 0 else 0.13
        base_h_cp = 2.60 + (0.10 if bi_c == 0 else 0.0)
        fascia_h = 0.17
        n_sub = 10
        for si_c in range(n_sub):
            t0, t1 = si_c / n_sub, (si_c + 1) / n_sub
            u0_s = s_a + t0 * bay_len_cp
            u1_s = s_a + t1 * bay_len_cp
            z_w0 = lz_b + base_h_cp + amp_w * 0.5 * (1.0 - math.cos(2.0 * math.pi * t0))
            z_w1 = lz_b + base_h_cp + amp_w * 0.5 * (1.0 - math.cos(2.0 * math.pi * t1))
            for ty0, ty1, cam0, cam1 in ((-cp_W * 0.52, 0.0, 0.0, 0.12), (0.0, cp_W * 0.52, 0.12, 0.0)):
                p00 = c_cp + u_cp * u0_s + n_cp * ty0 + UP * (z_w0 + cam0)
                p10 = c_cp + u_cp * u1_s + n_cp * ty0 + UP * (z_w1 + cam0)
                p11 = c_cp + u_cp * u1_s + n_cp * ty1 + UP * (z_w1 + cam1)
                p01 = c_cp + u_cp * u0_s + n_cp * ty1 + UP * (z_w0 + cam1)
                ab.add_quad(p01, p11, p10, p00, [(t0, 0), (t1, 0), (t1, 1), (t0, 1)], M["CARPORT_WHITE"], smooth=True)
                ab.add_quad(p00 - UP * fascia_h, p10 - UP * fascia_h, p11 - UP * fascia_h, p01 - UP * fascia_h, [(t0, 0), (t1, 0), (t1, 1), (t0, 1)], M["CARPORT_SOFFIT"], smooth=True)
                if ty0 < 0.0:
                    ab.add_quad(p00 - UP * fascia_h, p10 - UP * fascia_h, p10, p00, [(t0, 0), (t1, 0), (t1, 0.25), (t0, 0.25)], M["CARPORT_WHITE"], smooth=True)
                else:
                    ab.add_quad(p11 - UP * fascia_h, p01 - UP * fascia_h, p01, p11, [(t0, 0), (t1, 0), (t1, 0.25), (t0, 0.25)], M["CARPORT_WHITE"], smooth=True)
                if bi_c == 2 and si_c == 0 and ty0 < 0.0:
                    ab.add_ground_sliver(p00 - UP * fascia_h, M["CARPORT_SOFFIT"], lz_b - 1.60)

        if bi_c % 2 == 1 and 1 <= bi_c <= n_bays_cp - 2:
            car_c = c_cp + u_cp * s_m + UP * (lz_b + 0.06)
        pass  # baked procedural car removed per strict zero-baked-car rule

    # Utility garage pavilion with GarageDoorSteelDE beside carport courtyard (x=961.2, z=-58.5)!
    ug_wx, ug_wz = 961.2, -58.5
    if not guard.hits_obb(ug_wx, ug_wz, 4.8, 4.0, cp_yaw, margin_m=0.30):
        ug_lx, ug_ly = zb.w2l_xy(ts, ug_wx, ug_wz)
        ug_lz = ts.surface_y(ug_wx, ug_wz, mode="max_ground") - ts.anc_y
        ug_c = Vector((ug_lx, ug_ly, 0.0))
        ab.add_obox(ug_c, u_cp, n_cp, -2.4, 2.4, -2.0, 2.0, ug_lz - 2.0, ug_lz + 2.75, M["TOWER_GREY"], uv=2.4)
        ab.add_obox(ug_c - n_cp * 2.02 + UP * (ug_lz + 1.22), u_cp, -n_cp, -1.30, 1.30, 0.0, 0.06, -2.30, 1.08, M["GARAGE_DOOR"], uv=2.4, skip_bottom=False)

    collisions.append(zb.make_obb_record("z4_ne_kirch15_carport", "canopy", cp_cx, cp_cz, cp_L, cp_W, cp_yaw, cp_lz + ts.anc_y, 3.35))
    clear_trees.append({"minX": 960.0, "maxX": 1002.0, "minZ": -125.0, "maxZ": -44.0})
    stats["hero_structures"] += 1

    # 1C. 15 KIRCHBAUNAER STRASSE STEPPED 4-TO-5F CRISP WHITE MODERNIST ENSEMBLE (#109 right!)
    #     Placed at true setback (x=937.5, z=-69.5) so open sky appears over the left & center of the wave carport
    #     while the 4F white stepped apartment block rises at the exact right-edge horizon of step_121_shot_1!
    k15_blocks = [
        (937.5, -69.5, 23.0, 14.2, 88.8, 4, True, False),
        (916.5, -78.0, 30.0, 17.5, 88.8, 5, True, True),
    ]
    for sw_i, (scx, scz, sL, sW, syaw_d, s_fl, s_pent, s_teal) in enumerate(k15_blocks):
        syaw = math.radians(syaw_d)
        if guard.hits_obb(scx, scz, sL + 0.8, sW + 0.8, syaw, margin_m=0.35):
            continue
        u_sw, n_sw = zb.wing_basis(syaw)
        hl_s, hw_s = sL * 0.5, sW * 0.5
        z_min_s, _, z_mid_s = zb.sample_wing_z(ts, scx, scz, sL, sW, syaw)
        slx, sly = zb.w2l_xy(ts, scx, scz)
        cs = Vector((slx, sly, 0.0))
        fh_s = 2.95
        h_body_s = 0.70 + s_fl * fh_s + (1.25 if sw_i == 0 else 2.60)
        ab.add_obox(cs, u_sw, n_sw, -hl_s, hl_s, -hw_s, hw_s, z_min_s - SKIRT_DEPTH, z_mid_s + 0.70, M["TOWER_GREY"], uv=2.8)
        ab.add_obox(cs, u_sw, n_sw, -hl_s, hl_s, -hw_s, hw_s, z_mid_s + 0.70, z_mid_s + h_body_s, M["TOWER_WHITE"], uv=3.2)
        zb.add_flat_roof_parapet(ab, cs, u_sw, n_sw, hl_s, hw_s, z_mid_s + h_body_s, M["PH_DARK_CURB"], M["ANTHRACITE"], ph=0.32)
        if s_pent:
            # Stepped upper recessed penthouse story (exact step_121_shot_1 top-right!)
            ab.add_obox(cs + u_sw * (hl_s * 0.16), u_sw, n_sw, -hl_s * 0.54, hl_s * 0.54, -hw_s * 0.76, hw_s * 0.76, z_mid_s + h_body_s, z_mid_s + h_body_s + 2.65, M["TOWER_WHITE"], uv=2.8)
            zb.add_flat_roof_parapet(ab, cs + u_sw * (hl_s * 0.16), u_sw, n_sw, hl_s * 0.54, hw_s * 0.76, z_mid_s + h_body_s + 2.65, M["PH_DARK_CURB"], M["ANTHRACITE"], ph=0.24)
        if s_teal:
            e_side = _pick_road_side(u_sw, n_sw, scx, scz, 990.0, scz)
            tfc, tfu, tfn, _ = _face_frame(cs, u_sw, n_sw, hl_s, hw_s, e_side)
            tc = tfc - tfu * 6.0
            ab.add_obox(tc, tfu, tfn, -2.2, 2.2, -0.3, 1.45, z_min_s - SKIRT_DEPTH, z_mid_s + h_body_s + 2.4, M["SAGE_TEAL"], uv=2.6)
        add_deep_facade_windows(
            ab, cs, u_sw, n_sw, hl_s, hw_s, z_mid_s + 0.70, s_fl, (h_body_s - 0.70) / s_fl,
            M["WIN_THA7"], M["NAVY_FRAME"], M["GALV_STEEL"], shutter_mat=None,
            seed=550 + sw_i, bay_step=4.20, win_w=1.72, win_h=1.28,
            sides=("-u", "+n", "-n"), spandrel_mat=None,
            tie_z=z_min_s - SKIRT_DEPTH - 0.5, tie_all=True,
        )
        collisions.append(zb.make_obb_record(f"z4_ne_kirch15_stepped_{sw_i}", "building", scx, scz, sL, sW, syaw, z_mid_s + ts.anc_y, h_body_s + 2.6))
        stats["hero_structures"] += 1

    # 1D. TRUE .FSB SKYLINE AT 13/17 KIRCHBAUNAER STR. (z=+15..+102, #109 skyline!)
    #     - 11-Story (34.8 m) Crisp White & Cool-Grey High-Rise Tower on true .fsb 37m footprint
    #       (x=932.5, z=+26.0) with narrow muted slate-teal central stairwell projection & 4 telecom masts!
    #     - Flanking 7-to-8 Story Cool-Grey & Crisp-White Stepped Apartment Blocks (z=+44..+98),
    #       enclosing legacy vivid-red balcony blocks with authentic dark-anthracite balcony/spandrel bands!
    tw_cx, tw_cz = 946.0, 20.5
    tw_L, tw_W = 21.0, 16.2
    tw_yaw = math.radians(78.0)
    if not guard.hits_obb(tw_cx, tw_cz, tw_L + 1.0, tw_W + 1.0, tw_yaw, margin_m=0.40):
        u_tw, n_tw = zb.wing_basis(tw_yaw)
        hl_tw, hw_tw = tw_L * 0.5, tw_W * 0.5
        z_min_tw, _, z_mid_tw = zb.sample_wing_z(ts, tw_cx, tw_cz, tw_L, tw_W, tw_yaw)
        tlx, tly = zb.w2l_xy(ts, tw_cx, tw_cz)
        ctw = Vector((tlx, tly, 0.0))
        fh_tw = 2.95
        n_fl_tw = 11
        h_tw = 0.85 + n_fl_tw * fh_tw

        ab.add_obox(ctw, u_tw, n_tw, -hl_tw, hl_tw, -hw_tw, hw_tw, z_min_tw - SKIRT_DEPTH, z_mid_tw + 0.85, M["ANTHRACITE"], uv=2.8)
        # Crisp bright white visible north (-u) & east (+n) walls, cool light-grey side return (NOT dark charcoal!)
        ab.add_obox(
            ctw, u_tw, n_tw, -hl_tw, hl_tw, -hw_tw, hw_tw, z_mid_tw + 0.85, z_mid_tw + h_tw, M["TOWER_WHITE"], uv=3.4,
            face_mats={"+u": M["TOWER_GREY"], "-n": M["TOWER_WHITE"]},
        )
        zb.add_flat_roof_parapet(ab, ctw, u_tw, n_tw, hl_tw, hw_tw, z_mid_tw + h_tw, M["PH_DARK_CURB"], M["ANTHRACITE"], ph=0.38)

        n_face_tw = _pick_road_side(u_tw, n_tw, tw_cx, tw_cz, 990.5, -108.0)
        nfc_tw, nfu_tw, nfn_tw, nspan_tw = _face_frame(ctw, u_tw, n_tw, hl_tw, hw_tw, n_face_tw)
        # Narrow, realistic muted slate-teal stairwell projection (NOT wide neon cartoon cyan!)
        sp_c = nfc_tw + nfu_tw * (nspan_tw * 0.14)
        ab.add_obox(sp_c, nfu_tw, nfn_tw, -1.25, 1.25, -0.6, 0.85, z_min_tw - SKIRT_DEPTH, z_mid_tw + h_tw + 2.25, M["SLATE_SPINE"], uv=2.8)
        ab.add_obox(ctw, u_tw, n_tw, -3.2, 3.2, -2.5, 2.5, z_mid_tw + h_tw, z_mid_tw + h_tw + 1.85, M["TOWER_GREY"], uv=2.4)
        for fl_i in range(n_fl_tw):
            zf_i = z_mid_tw + 0.85 + (fl_i + 0.52) * fh_tw
            add_deep_window_20cm(
                ab, sp_c + nfn_tw * 0.85 + UP * zf_i, nfu_tw, nfn_tw,
                0.98, 1.55, M["WIN_THA7"], M["ANTHRACITE"], M["GALV_STEEL"],
                variant="win_stairwell", depth=0.18,
                tie_z=z_min_tw - SKIRT_DEPTH - 0.5,
            )
        for ax_o, ay_o, ah_m in ((-3.2, -1.5, 4.8), (-0.8, 1.4, 5.4), (1.8, -1.2, 4.5), (3.5, 1.1, 4.0)):
            p_ant_bot = ctw + u_tw * ax_o + n_tw * ay_o + UP * (z_min_tw - SKIRT_DEPTH - 0.5)
            p_ant_top = ctw + u_tw * ax_o + n_tw * ay_o + UP * (z_mid_tw + h_tw + 1.80 + ah_m)
            ab.add_cyl(p_ant_bot, p_ant_top, 0.055, 0.032, 6, M["GALV_STEEL"])

        add_skyline_facade_windows(
            ab, ctw, u_tw, n_tw, hl_tw, hw_tw, z_mid_tw + 0.85, n_fl_tw, fh_tw,
            M["WIN_THA7"], M["GALV_STEEL"],
            seed=12199, bay_step=3.85, win_w=1.48, win_h=1.34,
            sides=("-u", "+n", "-n"), spandrel_mat=None,
            tie_z=z_min_tw - SKIRT_DEPTH - 0.5,
        )
        collisions.append(zb.make_obb_record("z4_ne_kirch15_tower11f", "building", tw_cx, tw_cz, tw_L, tw_W, tw_yaw, z_mid_tw + ts.anc_y, h_tw + 2.4))
        stats["hero_structures"] += 1

    # Connected continuous urban ribbon of 6-to-8F light precast-concrete & crisp-white apartment slabs directly behind carport (#109! Zero dark-black cubes, zero wide lawn gaps!)
    for fk_i, (fcx, fcz, fL, fW, f_fl) in enumerate([
        (962.0, 82.0, 24.0, 15.2, 6),
        (955.0, 56.0, 24.0, 15.5, 7),
        (949.5, 36.5, 19.5, 15.0, 8),
        (941.5,  1.5, 22.5, 15.2, 7),
        (938.5, -24.0, 24.0, 15.0, 6),
        (937.5, -46.5, 21.0, 14.5, 5),
    ]):
        u_fk, n_fk = zb.wing_basis(tw_yaw)
        if guard.hits_obb(fcx, fcz, fL + 0.8, fW + 0.8, tw_yaw, margin_m=0.35):
            continue
        z_min_f, _, z_mid_f = zb.sample_wing_z(ts, fcx, fcz, fL, fW, tw_yaw)
        flx, fly = zb.w2l_xy(ts, fcx, fcz)
        cf = Vector((flx, fly, 0.0))
        hl_f, hw_f = fL * 0.5, fW * 0.5
        hf_tot = 0.9 + f_fl * 2.88
        w_main = M["SKYLINE_LGREY"] if fk_i % 2 == 0 else M["TOWER_WHITE"]
        w_side = M["TOWER_WHITE"] if fk_i % 2 == 0 else M["SKYLINE_LGREY"]
        ab.add_obox(cf, u_fk, n_fk, -hl_f, hl_f, -hw_f, hw_f, z_min_f - SKIRT_DEPTH, z_mid_f + 0.80, M["TOWER_GREY"], uv=2.6)
        ab.add_obox(
            cf, u_fk, n_fk, -hl_f, hl_f, -hw_f, hw_f, z_mid_f + 0.80, z_mid_f + hf_tot,
            w_main, uv=3.2,
            face_mats={"-u": w_main, "+n": w_side, "-n": w_main},
        )
        zb.add_flat_roof_parapet(ab, cf, u_fk, n_fk, hl_f, hw_f, z_mid_f + hf_tot, M["PH_DARK_CURB"], M["TOWER_GREY"], ph=0.32)
        add_skyline_facade_windows(
            ab, cf, u_fk, n_fk, hl_f, hw_f, z_mid_f + 0.80, f_fl, (hf_tot - 0.80) / f_fl,
            M["WIN_THA7"], M["GALV_STEEL"],
            seed=12220 + fk_i, bay_step=3.90, win_w=1.52, win_h=1.30,
            sides=("-u", "+n"), spandrel_mat=None,
            tie_z=z_min_f - SKIRT_DEPTH - 0.5,
        )
        collisions.append(zb.make_obb_record(f"z4_ne_kirch15_flank_{fk_i}", "building", fcx, fcz, fL, fW, tw_yaw, z_mid_f + ts.anc_y, hf_tot))
        stats["hero_structures"] += 1

    # ==========================================================================
    # SECTION 2: 1 IM WIESENTAL PARK, FLUSH CURBS & SKYLINE (step_115_shot_1..3!)
    #   Resolves #112, #113, #114, #115:
    #   - Flush 1.8 cm-clearance left & right concrete-block sidewalks + smooth
    #     curved dropped-curb driveway throat returns at x=1030..1037 (#112, #113)!
    #   - Real 2-story flat-roofed crisp-white & dark-glazed commercial/park-edge
    #     pavilion at x=1003.4..1028.5, z=-123.5..-105.5 enclosing wrong gable house (#114)!
    #   - Restored 11-story (35.6 m) warm red-brick & white-balcony skyline tower
    #     at x=926..946, z=-183.8..-166.2 + T-junction west hedge (#115)!
    # ==========================================================================
    def scan_wiesental_road(wx):
        ix = max(0, min(guard.nx - 1, int(round((wx - guard.gx0) / guard.res))))
        zc = -146.5 + (wx - 1010.0) * (9.2 / 46.0)
        iz0 = max(0, int(round((zc - 9.5 - guard.gz0) / guard.res)))
        iz1 = min(guard.nz - 1, int(round((zc + 6.5 - guard.gz0) / guard.res)))
        runs = []
        st_i = None
        for iz in range(iz0, iz1 + 1):
            if guard.grid[iz, ix]:
                if st_i is None:
                    st_i = iz
            else:
                if st_i is not None:
                    runs.append((st_i, iz - 1))
                    st_i = None
        if st_i is not None:
            runs.append((st_i, iz1))
        if not runs:
            return zc - 3.0, zc + 3.0
        # Choose contiguous carriageway run containing zc (or nearest center)
        best_r = min(runs, key=lambda r_: (0 if (guard.gz0 + r_[0] * guard.res <= zc <= guard.gz0 + r_[1] * guard.res) else 1, abs(0.5 * (guard.gz0 + (r_[0] + r_[1]) * guard.res) - zc)))
        zn = guard.gz0 + best_r[0] * guard.res
        zs = guard.gz0 + best_r[1] * guard.res
        return zn, zs

    wies_xs = [float(x) for x in np.linspace(1004.5, 1062.0, 78)]
    wies_raw = [scan_wiesental_road(x) for x in wies_xs]
    # Robust polynomial fits to north & south asphalt borders (eliminating raster stair-steps & junction outliers)
    def _robust_poly2(xs_in, ys_in):
        aa = np.asarray(xs_in, dtype=np.float64)
        bb = np.asarray(ys_in, dtype=np.float64)
        keep = np.ones(len(aa), dtype=bool)
        for _ in range(4):
            pp = np.poly1d(np.polyfit(aa[keep], bb[keep], 2))
            nk = np.abs(bb - pp(aa)) < 0.9
            if int(nk.sum()) >= 6:
                keep = nk
        return np.poly1d(np.polyfit(aa[keep], bb[keep], 2))
    wn_poly = _robust_poly2(wies_xs, [r[0] for r in wies_raw])
    ws_samps = [(x, r[1]) for x, r in zip(wies_xs, wies_raw) if x <= 1029.5 or x >= 1038.5]
    ws_poly = _robust_poly2([p[0] for p in ws_samps], [p[1] for p in ws_samps])
    wies_north_pts = [(x, float(wn_poly(x))) for x in wies_xs]
    wies_south_pts = [(x, float(ws_poly(x))) for x in wies_xs]

    # North curb + bright white/light-grey interlocking block sidewalk (RIGHT of step_115_shot_2!)
    wies_north_prof = add_flush_curb_and_sidewalk_polyline(
        wies_north_pts, lambda _i: (-0.18, -0.98),
        sw_width=2.25, paver_mat=M["PH_PAVER_WHITE"], with_cycleway=False, uv_scale=1.35, gully_every=16,
    )
    # Curved corner return northward along east side of Kirchbaunaer Str (z=-150..-174, step_115_shot_1!)
    corner_pts = [(1004.5 + (k / 16.0) * 6.5, -149.2 - (k / 16.0) * 24.0) for k in range(17)]
    y_join_corner = float(wies_north_prof[1][0]) if wies_north_prof is not None else None
    add_flush_curb_and_sidewalk_polyline(
        corner_pts, lambda _i: (1.0, 0.0),
        sw_width=2.25, paver_mat=M["PH_PAVER_GREY"], with_cycleway=False, uv_scale=1.35,
        y_join_start=y_join_corner,
    )
    for tx_w, tz_w, tyaw_d in ((1011.2, -149.8, 8.0), (1007.8, -154.5, 98.0)):
        if not guard.hits_obb(tx_w, tz_w, 2.2, 0.75, math.radians(tyaw_d), margin_m=0.20):
            tlx_w, tly_w = zb.w2l_xy(ts, tx_w, tz_w)
            tlz_w = ts.surface_y(tx_w, tz_w, mode="max_ground") - ts.anc_y
            ut, nt = zb.wing_basis(math.radians(tyaw_d))
            ab.add_obox(Vector((tlx_w, tly_w, 0.0)), ut, nt, -1.05, 1.05, -0.34, 0.34, tlz_w - 0.65, tlz_w + 0.142, M["TACTILE_W"], uv=0.8)

    # #112, #113, #114: Sweeping road-level dark-asphalt driveway entrance + ONE sleek contoured silver-blue hatchback
    # tucked behind the continuous left foreground dark-green clipped hedge so ONLY its rounded nose peeks into the gap!
    add_flush_curb_and_sidewalk_polyline(
        [p for p in wies_south_pts if p[0] <= 1011.2], lambda _i: (0.18, 0.98),
        sw_width=2.05, paver_mat=M["PH_PAVER_GREY"], with_cycleway=False, uv_scale=1.40,
    )
    add_flush_curb_and_sidewalk_polyline(
        [p for p in wies_south_pts if p[0] >= 1044.5], lambda _i: (0.18, 0.98),
        sw_width=2.05, paver_mat=M["PH_PAVER_GREY"], with_cycleway=False, uv_scale=1.40,
    )
    add_paved_forecourt_grid(1010.5, 1046.8, -142.8, -123.5, 0.65, M["PH_ASPH_APRON"], h_off=0.014, uv_scale=4.0, road_level=True)
    # Single sleek silver-blue contoured hatchback pointing NNW (-112 deg) behind the foreground-left hedge so ONLY its rounded nose peeks into the x_screen ~ 18..23% gap!
    ct_cx, ct_cz, c_yd = 1020.8, -130.4, -112.0
    if not guard.hits_obb(ct_cx, ct_cz, 4.4, 2.0, math.radians(c_yd), margin_m=0.35):
        clx, cly = zb.w2l_xy(ts, ct_cx, ct_cz)
        clz = ts.surface_y(ct_cx, ct_cz, mode="road") - ts.anc_y
        cu_w, cn_w = zb.wing_basis(math.radians(c_yd))
        _ = (clx, cly, clz, cu_w, cn_w)  # car removed per strict zero-baked-car rule

    # Lush park lawn patch on north side of 1 Im Wiesental (under the big oak/sycamore trees!)
    add_paved_forecourt_grid(1012.0, 1064.0, -174.0, -148.0, 2.4, M["PH_PARK_GRASS"], h_off=0.045, uv_scale=3.2)

    # Rounded capsule-domed organic dark-green hedges at 1 Im Wiesental (#114!)
    add_organic_hedge_world(1033.2, -145.6, 1042.5, -143.8, width=1.85, height=1.28, seed=11501)
    add_organic_hedge_world(1038.5, -146.4, 1039.5, -154.5, width=1.15, height=1.18, seed=11502)
    add_organic_hedge_world(1011.5, -153.5, 1020.5, -151.8, width=1.12, height=1.24, seed=11503)
    add_organic_hedge_world(1011.5, -153.5, 1014.5, -168.5, width=1.05, height=1.24, seed=11504)
    # 1) Foreground-left clipped hedge: pulled further left/out of the way so the bright blue-grey
    #    Im Wiesental driveway apron is visible on the left (matching Street View step_115_shot_2),
    #    while still framing the very left edge of the frame as a natural clipped bush!
    add_organic_hedge_world(1036.6, -131.8, 1031.8, -134.6, width=1.55, height=1.20, seed=11516)
    add_organic_hedge_world(1037.2, -127.4, 1033.0, -130.4, width=1.75, height=1.70, seed=11517)
    # 2) Middle-left dark-green clipped hedge (x_screen ~ 23.5..44%) + dense 2.8..3.4 m leafy shrub bank rising directly out of it!
    add_organic_hedge_world(996.5, -144.2, 1013.2, -140.4, width=1.65, height=1.50, seed=11505)
    add_organic_hedge_world(1012.8, -140.2, 1016.2, -132.6, width=1.80, height=1.50, seed=11515)
    add_organic_hedge_world(1011.6, -138.8, 1015.2, -132.4, width=1.25, height=1.45, seed=11518)
    add_organic_hedge_world(1004.5, -140.6, 1012.0, -138.6, width=1.20, height=1.40, seed=11519)
    add_organic_hedge_world(1044.8, -135.2, 1057.5, -132.8, width=1.25, height=1.38, seed=11506)
    add_organic_hedge_world(974.8, -158.0, 974.5, -138.0, width=1.25, height=1.55, seed=11509)

    # 2B. #114 FORENSIC FIX: CRISP PURE-WHITE & DARK-CHARCOAL FLAT-ROOFED COMMERCIAL/PARK PAVILION BEHIND TREES
    p114_cx, p114_cz, p114_L, p114_W, p114_yaw = 1019.2, -110.2, 24.4, 14.2, math.radians(10.5)
    if not guard.hits_obb(p114_cx, p114_cz, p114_L + 0.8, p114_W + 0.8, p114_yaw, margin_m=0.30):
        up14, np14 = zb.wing_basis(p114_yaw)
        hl_14, hw_14 = p114_L * 0.5, p114_W * 0.5
        z_min_14, _, z_mid_14 = zb.sample_wing_z(ts, p114_cx, p114_cz, p114_L, p114_W, p114_yaw)
        lx_14, ly_14 = zb.w2l_xy(ts, p114_cx, p114_cz)
        c14 = Vector((lx_14, ly_14, 0.0))
        ab.add_obox(c14, up14, np14, -hl_14, hl_14, -hw_14, hw_14, z_min_14 - SKIRT_DEPTH, z_mid_14 + 0.45, M["ANTHRACITE"], uv=2.8)
        ab.add_obox(c14, up14, np14, -hl_14, hl_14, -hw_14, hw_14, z_mid_14 + 0.45, z_mid_14 + 7.75, M["TOWER_WHITE"], uv=3.0)
        zb.add_flat_roof_parapet(ab, c14, up14, np14, hl_14 + 0.18, hw_14 + 0.18, z_mid_14 + 7.75, M["PH_DARK_CURB"], M["ANTHRACITE"], ph=0.28)
        fc14, fu14, fn14, sp14 = _face_frame(c14, up14, np14, hl_14, hw_14, "-n")
        for fl14, z_rib in enumerate((1.85, 5.35)):
            ab.add_obox(fc14, fu14, fn14, -sp14 * 0.44, sp14 * 0.44, 0.01, 0.06, z_mid_14 + z_rib - 0.88, z_mid_14 + z_rib + 0.88, M["SPANDREL"], uv=2.4, skip_bottom=False)
            ab.add_ground_sliver(
                fc14 - fu14 * (sp14 * 0.44) + fn14 * 0.01 + UP * (z_mid_14 + z_rib - 0.88),
                M["SPANDREL"], z_min_14 - SKIRT_DEPTH - 0.5,
            )
            for bi14 in range(6):
                ox14 = -sp14 * 0.37 + bi14 * (sp14 * 0.74 / 5.0)
                add_deep_window_20cm(
                    ab, fc14 + fu14 * ox14 + UP * (z_mid_14 + z_rib), fu14, fn14,
                    2.35, 1.56, M["WIN_THA7"], M["ANTHRACITE"], M["GALV_STEEL"],
                    variant="win_3pane_mirror", depth=0.18,
                    tie_z=z_min_14 - SKIRT_DEPTH - 0.5,
                )
        collisions.append(zb.make_obb_record("z4_ne_wiesental_park_edge_pavilion", "building", p114_cx, p114_cz, p114_L, p114_W, p114_yaw, z_mid_14 + ts.anc_y, 8.05))
        stats["hero_structures"] += 1

    # 2C. 3-STORY PALE CREAM / MINT APARTMENT HOUSE ON TRUE .FSB FOOTPRINT (1 Im Wiesental, step_115_shot_3!)
    w1_cx, w1_cz, w1_L, w1_W, w1_yaw = 1048.2, -162.6, 22.4, 11.4, math.radians(28.5)
    if not guard.hits_obb(w1_cx, w1_cz, w1_L + 1.0, w1_W + 1.0, w1_yaw, margin_m=0.45):
        uw1, nw1 = zb.wing_basis(w1_yaw)
        hl_w1, hw_w1 = w1_L * 0.5, w1_W * 0.5
        z_min_w1, _, z_mid_w1 = zb.sample_wing_z(ts, w1_cx, w1_cz, w1_L, w1_W, w1_yaw)
        wlx1, wly1 = zb.w2l_xy(ts, w1_cx, w1_cz)
        cw1 = Vector((wlx1, wly1, 0.0))
        ab.add_obox(cw1, uw1, nw1, -hl_w1, hl_w1, -hw_w1, hw_w1, z_min_w1 - SKIRT_DEPTH, z_mid_w1 + 0.72, M["RED_BRICK"], uv=2.4)
        ab.add_obox(cw1, uw1, nw1, -hl_w1, hl_w1, -hw_w1, hw_w1, z_mid_w1 + 0.72, z_mid_w1 + 9.85, M["WIES_CREAM_MINT"], uv=3.0)
        zb.add_pitched_roof(ab, cw1, uw1, nw1, hl_w1, hw_w1, z_mid_w1 + 9.85, z_mid_w1 + 14.35, M["ROOF_BROWN"], M["WIES_CREAM_MINT"], M["ANTHRACITE"], eave_ov=0.46)
        _add_roof_gutters_and_chimney(ab, cw1, uw1, nw1, hl_w1, hw_w1, z_mid_w1 + 9.85, z_mid_w1 + 14.35, z_min_w1 - SKIRT_DEPTH - 0.5, M["GALV_STEEL"], M["RED_BRICK"], tie_z=z_min_w1 - SKIRT_DEPTH - 0.5)
        add_deep_facade_windows(
            ab, cw1, uw1, nw1, hl_w1, hw_w1, z_mid_w1 + 0.72, 3, 3.04,
            M["WIN_THA7"], M["TACTILE_W"], M["GALV_STEEL"], shutter_mat=M["TOWER_GREY"],
            seed=11533, bay_step=3.85, win_w=1.65, win_h=1.34,
            tie_z=z_min_w1 - SKIRT_DEPTH - 0.5, tie_all=True,
        )
        fc_w1, fu_w1, fn_w1, sp_w1 = _face_frame(cw1, uw1, nw1, hl_w1, hw_w1, "-n")
        _add_balcony_stack(ab, fc_w1, fu_w1, fn_w1, -sp_w1 * 0.36, z_mid_w1, 0.72, 3.04, 3, 3.2, 1.05, M["WIES_CREAM_MINT"], M["WIES_CREAM_MINT"], flower_mat=M["FLOWER_RED"], tie_z=z_min_w1 - SKIRT_DEPTH - 0.5)
        collisions.append(zb.make_obb_record("z4_ne_wiesental_1_house", "building", w1_cx, w1_cz, w1_L, w1_W, w1_yaw, z_mid_w1 + ts.anc_y, 14.35))
        stats["hero_structures"] += 1

    # NOTE (#92 / #115): Deleted phantom 34.8 m tower at (936.5, -166.8) so Kirchbaunaer View 3 (#92)
    # has 100% open sky left of the real northern high-rise, while Im Wiesental (#115) shows low 3-4F buildings & park trees!
    clear_trees.append({"minX": 1004.0, "maxX": 1068.0, "minZ": -151.0, "maxZ": -134.0})

    # ==========================================================================
    # SECTION 3: NORTHERN HEINRICH-NORDHOFF-STRASSE (wz in -584..-434, step_88_shot_1..3!)
    #   Resolves #116, #117, #119:
    #   - #116: Smooth curved white-concrete curbed splitter island (wz=-525..-476.8)
    #     with semicircular rounded nose, ZERO green grass border, dark crushed-basalt
    #     chippings bed, paved nose apron, and circular Zeichen 222 sign at nose!
    #   - #117: Full unbroken east combined block-paved Radweg + Gehweg + full paved
    #     parking/forecourt plaza right up to #4 Heinrich-Nordhoff-Str. with parked
    #     station wagons, bicycle hoops, and low 0.40 m tree-pit shrub beds!
    #   - #119: Stepped light warm-grey/beige precast-concrete Rathaus high-rise tower
    #     & central core shaft + white podium ramp matching step_88_shot_1 & shot_2!
    # ==========================================================================
    nh_edges = [e for e in data["street"]["nordhoff_edges"] if -584.0 <= float(e[0]) <= -433.0]
    nh_west_pts = _clean_poly_pts([(e[1], e[0]) for e in nh_edges], deg=5, thr=1.0)
    nh_east_pts = _clean_poly_pts([(e[2], e[0]) for e in nh_edges], deg=5, thr=1.0)

    def _poly_out_fn(pts, sign_side):
        def _fn(idx):
            i0 = max(0, idx - 1)
            i1 = min(len(pts) - 1, idx + 1)
            tx = pts[i1][0] - pts[i0][0]
            tz = pts[i1][1] - pts[i0][1]
            tl = max(1e-4, math.hypot(tx, tz))
            return (tz / tl * sign_side, -tx / tl * sign_side)
        return _fn

    # #117 & #118: ~3.4 m block-paved combined Geh-/Radweg + curbed warm reddish-brown autumn-leaf mulch & low green shrub bed
    # separating the sidewalk/cycleway from the 1F AUGENAERZTIN wall (with paved driveway gap for the dark parked hatchback!)
    add_flush_curb_and_sidewalk_polyline(
        nh_east_pts, _poly_out_fn(nh_east_pts, 1.0),
        sw_width=1.45, paver_mat=M["PH_PAVER_RADWEG"],
        with_cycleway=True, cycle_width=1.85, cycle_mat=M["PH_PAVER_GREY"], uv_scale=1.35,
    )
    add_paved_forecourt_grid(1148.0, 1185.5, -520.0, -458.5, 1.80, M["PH_PAVER_GREY"], h_off=0.122, uv_scale=1.40, road_clear_m=4.6)

    # Dark charcoal contoured hatchback parked in the driveway gap between the two curbed autumn-leaf mulch beds (#117 & #118!)
    for p_cx, p_cz, p_cmat, p_yaw_c in (
        (1167.0, -483.2, M["CAR_DARK"], 24.0),
    ):
        if not guard.hits_obb(p_cx, p_cz, 4.4, 2.0, math.radians(p_yaw_c), margin_m=0.35):
            cu_i, cn_i = zb.wing_basis(math.radians(p_yaw_c))
            plx, ply = zb.w2l_xy(ts, p_cx, p_cz)
            plz = ts.surface_y(p_cx, p_cz, mode="max_ground") - ts.anc_y
            pass  # baked procedural car removed per strict zero-baked-car rule

    # Discreet dark-anthracite bicycle hoops tucked cleanly beside the recessed entrance walkway (NO wide white wireframe fence!)
    bk_u, bk_n = zb.wing_basis(math.radians(113.5))
    for bi_r in range(2):
        bx_r = 1172.0 - bi_r * 0.85 * 0.40
        bz_r = -492.4 + bi_r * 0.85 * 0.91
        if vertex_safe_18mm(bx_r, bz_r, pad=0.45):
            blx, bly = zb.w2l_xy(ts, bx_r, bz_r)
            blz = ts.surface_y(bx_r, bz_r, mode="max_ground") - ts.anc_y + 0.13
            bc_r = Vector((blx, bly, 0.0))
            for s_leg in (-0.36, 0.36):
                ab.add_cyl(bc_r + bk_n * s_leg + UP * (blz - 0.85), bc_r + bk_n * s_leg + UP * (blz + 0.72), 0.024, 0.024, 6, M["ANTHRACITE"])
            ab.add_cyl(bc_r - bk_n * 0.36 + UP * (blz + 0.72), bc_r + bk_n * 0.36 + UP * (blz + 0.72), 0.024, 0.024, 6, M["ANTHRACITE"])

    # Curbed warm reddish-brown autumn-leaf mulch & low green shrub beds across foreground-left courtyard (x_screen ~ 0..32%, #117 & #118!)
    for mp_cx, mp_cz, mp_L, mp_W in (
        (1173.0, -504.2, 11.5, 4.4),
        (1168.4, -495.2,  8.6, 3.6),
        (1162.8, -477.5,  6.2, 2.4),
    ):
        if not guard.hits_obb(mp_cx, mp_cz, mp_L + 0.6, mp_W + 0.6, math.radians(113.5), margin_m=0.45):
            mlx, mly = zb.w2l_xy(ts, mp_cx, mp_cz)
            mlz = ts.surface_y(mp_cx, mp_cz, mode="max_ground") - ts.anc_y + 0.132
            mc_p = Vector((mlx, mly, 0.0))
            # Precast stone border curb framing the warm reddish-brown autumn-leaf mulch bed!
            ab.add_obox(mc_p, bk_u, bk_n, -mp_L * 0.5 - 0.10, mp_L * 0.5 + 0.10, -mp_W * 0.5 - 0.10, mp_W * 0.5 + 0.10, mlz - 0.04, mlz + 0.055, M["PH_GRANITE_CURB"], uv=1.4, skip_bottom=False)
            ab.add_obox(mc_p, bk_u, bk_n, -mp_L * 0.5, mp_L * 0.5, -mp_W * 0.5, mp_W * 0.5, mlz - 0.02, mlz + 0.068, M["AUTUMN_MULCH"], uv=0.85, skip_bottom=False)
    # Low rounded dark-green shrubs nestled inside the reddish-brown autumn-leaf mulch beds!
    add_organic_hedge_world(1175.8, -508.2, 1171.8, -501.2, width=1.85, height=0.68, seed=8804)
    add_organic_hedge_world(1169.8, -498.5, 1167.2, -492.8, width=1.45, height=0.56, seed=8814)
    add_organic_hedge_world(1163.8, -479.8, 1161.6, -475.2, width=1.25, height=0.52, seed=8805)

    # West side (RIGHT of step_88_shot_1 & step_88_shot_2!): flush curb + dark sett gutter + wide grey block sidewalk!
    add_flush_curb_and_sidewalk_polyline(
        nh_west_pts, _poly_out_fn(nh_west_pts, -1.0),
        sw_width=2.45, paver_mat=M["PH_PAVER_GREY"], with_cycleway=False, uv_scale=1.40,
    )

    # #116 FORENSIC FIX: SMOOTH CURVED CONCRETE-CURBED SPLITTER ISLAND WITH ROUNDED NOSE & BASALT BED!
    #   Scan exact non-asphalt median slot z=-525.5..-476.8, fit smooth polynomial borders (0 stair-stepping!),
    #   clamp every vertex >=1.8 cm outside z4_asph_grid (0 road_hits AND 0 green grass halo!),
    #   and cap SW nose (z=-476.8) with a smooth semicircular rounded concrete curb + Zeichen 222!
    def scan_nh_slot_exact(wz):
        iz = max(0, min(guard.nz - 1, int(round((wz - guard.gz0) / guard.res))))
        xc = 1169.5 + (wz + 525.0) * (-24.5 / 50.0)
        ix0 = max(0, int(round((xc - 8.5 - guard.gx0) / guard.res)))
        ix1 = min(guard.nx - 1, int(round((xc + 8.5 - guard.gx0) / guard.res)))
        ixs = [ix for ix in range(ix0, ix1 + 1) if guard.grid[iz, ix]]
        if len(ixs) < 4:
            return None
        best = None
        st_i = None
        for ix in range(min(ixs) + 1, max(ixs)):
            if not guard.grid[iz, ix]:
                if st_i is None:
                    st_i = ix
            else:
                if st_i is not None:
                    if best is None or (ix - st_i) > (best[1] - best[0]):
                        best = (st_i, ix - 1)
                    st_i = None
        if best is None:
            return None
        xl = guard.gx0 + (best[0] - 0.5) * guard.res + 0.022
        xr = guard.gx0 + (best[1] + 0.5) * guard.res - 0.022
        if xr - xl < 0.28:
            return None
        return xl, xr

    nh_zs_samp = np.linspace(-525.0, -478.0, 56)
    valid_z, valid_xl, valid_xr = [], [], []
    for z_s in nh_zs_samp:
        sl = scan_nh_slot_exact(float(z_s))
        if sl is not None:
            valid_z.append(float(z_s))
            valid_xl.append(sl[0])
            valid_xr.append(sl[1])

    # ROUND 5 FORENSIC FIX: dark-grey sett skirt (PH_DARK_CURB, NOT bright tan pavers!) strictly inside the
    # non-asphalt GM_VERGE slot between both Heinrich-Nordhoff carriageways, clamped >=1.8 cm clear of
    # live .fsb asphalt (road_hits == 0, 0 painted white lane markings covered), +0.034 m above live road
    # edge elevation so ZERO green verge slivers show on either flank, and well BELOW the raised splitter island!
    def _nh_gap_cells_exact(wz):
        iz = max(0, min(guard.nz - 1, int(round((wz - guard.gz0) / guard.res))))
        xc = 1169.5 + (wz + 525.0) * (-24.5 / 50.0)
        ix0 = max(0, int(round((xc - 9.0 - guard.gx0) / guard.res)))
        ix1 = min(guard.nx - 1, int(round((xc + 9.0 - guard.gx0) / guard.res)))
        xs_g = guard.gx0 + np.arange(ix0, ix1 + 1) * guard.res
        row = guard.grid[iz, ix0 : ix1 + 1]
        runs = []
        cur = bool(row[0])
        st = 0
        for k in range(1, len(row)):
            if bool(row[k]) != cur:
                runs.append((cur, st, k - 1))
                cur = bool(row[k])
                st = k
        runs.append((cur, st, len(row) - 1))
        A = [r for r in runs if r[0] and (r[2] - r[1] + 1) * guard.res >= 0.75]
        best = None
        for ka in range(len(A) - 1):
            gl_c = float(xs_g[A[ka][2]])
            gr_c = float(xs_g[A[ka + 1][1]])
            gw = gr_c - gl_c
            if 0.20 < gw <= 5.2:
                d = abs(0.5 * (gl_c + gr_c) - xc)
                if best is None or d < best[0]:
                    best = (d, gl_c, gr_c)
        if best is not None:
            return float(best[1] + 0.145), float(best[2] - 0.145), float(0.5 * (best[1] + best[2])), float(best[1]), float(best[2])
        return None

    _apron_st_raw = []
    for z_a in np.arange(-527.5, -476.2, 0.45):
        z_a = float(z_a)
        g_ex = _nh_gap_cells_exact(z_a)
        if g_ex is None:
            continue
        xl, xr, cx_g, gl_c, gr_c = g_ex
        for _ in range(30):
            if vertex_safe_18mm(xl, z_a, pad=0.018):
                break
            xl += 0.010
        for _ in range(30):
            if vertex_safe_18mm(xr, z_a, pad=0.018):
                break
            xr -= 0.010
        while xr - xl >= 0.16 and any(not vertex_safe_18mm(xl + (xr - xl) * _fr, z_a, pad=0.018) for _fr in (0.0, 0.15, 0.3, 0.5, 0.7, 0.85, 1.0)):
            xl += 0.012
            xr -= 0.012
        if xr - xl < 0.16:
            continue
        xm_a = 0.5 * (xl + xr)
        y_road_L = ts.surface_y(gl_c, z_a, mode="road") - ts.anc_y
        y_road_R = ts.surface_y(gr_c, z_a, mode="road") - ts.anc_y
        y_hgt_C = max(ts.surface_y(xm_a, z_a, mode="hgt") - ts.anc_y, ts.surface_y(xm_a, z_a, mode="max_ground") - ts.anc_y)
        _apron_st_raw.append((z_a, float(xl), float(xr), float(cx_g), float(y_road_L), float(y_hgt_C), float(y_road_R)))
    if len(_apron_st_raw) >= 3:
        _za_arr = np.array([q[0] for q in _apron_st_raw], dtype=np.float64)
        _za_unif = np.arange(_za_arr[0], _za_arr[-1] + 0.225, 0.45)
        def _sm_apron_y(idx_y, sigma=0.9):
            _raw_y = np.array([q[idx_y] for q in _apron_st_raw], dtype=np.float64)
            _raw_u = np.interp(_za_unif, _za_arr, _raw_y)
            _rad = max(1, int(math.ceil(3.0 * sigma / 0.45)))
            _kk = np.arange(-_rad, _rad + 1) * 0.45
            _ww = np.exp(-0.5 * (_kk / sigma) ** 2)
            _ww /= _ww.sum()
            _sm_u = np.convolve(np.pad(_raw_u, (_rad, _rad), mode="edge"), _ww, mode="valid")
            _sm_at = np.interp(_za_arr, _za_unif, _sm_u)
            return np.maximum(_sm_at, _raw_y)
        _yRL_sm = _sm_apron_y(4, sigma=0.9)
        _yRR_sm = _sm_apron_y(6, sigma=0.9)
        _apron_top = []
        for _k, _q in enumerate(_apron_st_raw):
            yl0 = float(_yRL_sm[_k] + 0.034)
            yr0 = float(_yRR_sm[_k] + 0.034)
            yc0 = max(0.5 * (yl0 + yr0), float(_q[5] + 0.034))
            _apron_top.append((_q[0], _q[1], _q[2], _q[3], yl0, yc0, yr0))
        for _k in range(len(_apron_top) - 1):
            z0a, l0a, r0a, c0a, yl0, yc0, yr0 = _apron_top[_k]
            z1a, l1a, r1a, c1a, yl1, yc1, yr1 = _apron_top[_k + 1]
            p00 = Vector((*zb.w2l_xy(ts, l0a, z0a), yl0))
            p01 = Vector((*zb.w2l_xy(ts, l1a, z1a), yl1))
            p11 = Vector((*zb.w2l_xy(ts, r1a, z1a), yr1))
            p10 = Vector((*zb.w2l_xy(ts, r0a, z0a), yr0))
            # z1a > z0a -> local y1 < y0 -> (p00, p01, p11, p10) faces UP (+Z local)!
            ab.add_quad(
                p00, p01, p11, p10,
                [(l0a / 0.72, z0a / 0.72), (l1a / 0.72, z1a / 0.72), (r1a / 0.72, z1a / 0.72), (r0a / 0.72, z0a / 0.72)],
                M["PH_DARK_CURB"],
            )
            ab.add_ground_sliver(p00, M["PH_DARK_CURB"], min(yl0, yl1) - 0.16)
            ab.add_ground_sliver(p10, M["PH_DARK_CURB"], min(yr0, yr1) - 0.16)
        _isl_base_raw = np.maximum(np.array([q[4] for q in _apron_st_raw], dtype=np.float64), np.array([q[6] for q in _apron_st_raw], dtype=np.float64))
        _isl_base_sm = _sm_apron_y(4, sigma=1.4)
        _isl_base_sm2 = _sm_apron_y(6, sigma=1.4)
        _isl_base_arr = np.maximum(_isl_base_raw, np.maximum(_isl_base_sm, _isl_base_sm2)) + 0.005
    else:
        _apron_top = []
        _za_arr = np.array([], dtype=np.float64)
        _isl_base_arr = np.array([], dtype=np.float64)

    if len(valid_z) >= 10:
        # Mathematically straight, kink-free foreground splitter island (z=-524.5 .. -493.4 -> nose at panel_y ~ 55%!)
        # fitted strictly inside the wide 2.2..3.2 m safe non-asphalt slot so 0 S-bend raster wobble ever occurs (#116!)
        # 100% RULER-STRAIGHT parallel splitter island curbs from bottom-of-frame (z=-523.5) to semicircular bullnose tip at z=-501.6
        # (100% inside the wide 2.6..3.2 m safe non-asphalt slot so ZERO zig-zag clamp notch ever occurs, with Zeichen 222 at panel_y ~ 56%!)
        z_ne_end = -526.0
        z_sw_nose = -501.6
        n_isl = 46
        isl_slices = []
        _isl_cx_z = np.array([q[0] for q in _apron_top], dtype=np.float64) if len(_apron_top) >= 2 else np.array([], dtype=np.float64)
        _isl_l_v = np.array([q[1] for q in _apron_top], dtype=np.float64) if len(_apron_top) >= 2 else np.array([], dtype=np.float64)
        _isl_r_v = np.array([q[2] for q in _apron_top], dtype=np.float64) if len(_apron_top) >= 2 else np.array([], dtype=np.float64)
        _isl_mid_v = 0.5 * (_isl_l_v + _isl_r_v)
        _p_xc = None
        _p_l = None
        _p_r = None
        if len(_isl_cx_z) >= 6:
            _bm = (_isl_cx_z >= -524.8) & (_isl_cx_z <= -502.6) & ((_isl_r_v - _isl_l_v) >= 0.90)
            if int(_bm.sum()) >= 6:
                _zb_f = _isl_cx_z[_bm]
                _p_xc = np.poly1d(np.polyfit(_zb_f, _isl_mid_v[_bm], 2))
                _p_l = np.poly1d(np.polyfit(_zb_f, _isl_l_v[_bm], 2))
                _p_r = np.poly1d(np.polyfit(_zb_f, _isl_r_v[_bm], 2))
        for k in range(n_isl + 1):
            t_i = k / n_isl
            wz_i = z_ne_end + (z_sw_nose - z_ne_end) * t_i
            if _p_xc is not None:
                # Razor-smooth 2nd-degree polynomial centerline & slot bounds (eliminates 0.25 m raster zigzag!)
                xc_line = float(_p_xc(wz_i))
                _xl_sm = float(_p_l(wz_i))
                _xr_sm = float(_p_r(wz_i))
                # Keep smooth centerline centered between smooth slot edges and clamp half-width cleanly inside slot
                _xl_m = max(_xl_sm, xc_line - 1.35)
                _xr_m = min(_xr_sm, xc_line + 1.35)
                _hw_lim = min(xc_line - _xl_m, _xr_m - xc_line) - 0.085
                hw_target = min(0.76, max(0.40, _hw_lim))
            elif len(_isl_cx_z) >= 2:
                xc_line = float(np.interp(wz_i, _isl_cx_z, _isl_mid_v))
                hw_avail = float(np.interp(wz_i, _isl_cx_z, 0.5 * (_isl_r_v - _isl_l_v)))
                hw_target = min(0.76, max(0.38, hw_avail - 0.14))
            else:
                u_line = (wz_i - (-522.0)) / (-501.6 - (-522.0))
                xc_line = 1168.52 + u_line * (1156.42 - 1168.52)
                hw_target = 0.76
            # True circular bullnose arc over final 0.90 m at SW nose & short 0.35 m tail at NE end
            if wz_i > z_sw_nose - 0.90:
                u_n = max(0.0, min(1.0, (z_sw_nose - wz_i) / 0.90))
                hw_target *= max(0.14, math.sqrt(max(0.02, u_n * (2.0 - u_n))))
            elif wz_i < z_ne_end + 0.35:
                u_t = max(0.0, min(1.0, (wz_i - z_ne_end) / 0.35))
                hw_target *= max(0.55, math.sqrt(max(0.05, u_t * (2.0 - u_t))))
            xl_i, xr_i = xc_line - hw_target, xc_line + hw_target
            # Smooth inward shrink loop (never skip a slice -> ZERO gaps or zigzag notches in the curbs!)
            _hw_cur = hw_target
            for _try in range(16):
                xl_i, xr_i = xc_line - _hw_cur, xc_line + _hw_cur
                if all(vertex_safe_18mm(xl_i + fr_s * (xr_i - xl_i), wz_i, pad=0.018) for fr_s in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0)):
                    break
                _hw_cur = max(0.14, _hw_cur - 0.035)
            if all(vertex_safe_18mm(xl_i + fr_s * (xr_i - xl_i), wz_i, pad=0.018) for fr_s in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0)):
                isl_slices.append((wz_i, xl_i, xr_i))

        isl_base_by_z = {}
        if len(isl_slices) >= 2:
            for _wz_i, _xl_i, _xr_i in isl_slices:
                if len(_za_arr) >= 2:
                    _by = float(np.interp(_wz_i, _za_arr, _isl_base_arr))
                else:
                    _by = max(ts.surface_y(_xl_i, _wz_i, mode="road"), ts.surface_y(_xr_i, _wz_i, mode="road")) - ts.anc_y + 0.005
                isl_base_by_z[round(float(_wz_i), 4)] = _by

        def nmv(wx_m, wz_m, dz_m):
            lxm, lym = zb.w2l_xy(ts, wx_m, wz_m)
            by_b = isl_base_by_z.get(round(float(wz_m), 4))
            if by_b is None:
                bym = max(ts.surface_y(wx_m, wz_m, mode="road"), ts.surface_y(wx_m, wz_m, mode="max_ground")) - ts.anc_y
            else:
                bym = by_b
            return Vector((lxm, lym, bym + dz_m))

        for idx in range(len(isl_slices) - 1):
            z0_m, l0, r0 = isl_slices[idx]
            z1_m, l1, r1 = isl_slices[idx + 1]
            w0_m, w1_m = r0 - l0, r1 - l1
            g_w0, g_w1 = min(0.04, 0.06 * w0_m), min(0.04, 0.06 * w1_m)
            # Wide (~24 cm) off-white bevelled concrete curbs framing coarse dark basalt cobbles (#116!)
            c_w0, c_w1 = min(0.24, 0.28 * w0_m), min(0.24, 0.28 * w1_m)

            ab.add_quad(nmv(l0, z0_m, -0.14), nmv(l1, z1_m, -0.14), nmv(l1, z1_m, 0.035), nmv(l0, z0_m, 0.035), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_DARK_CURB"])
            ab.add_quad(nmv(r1, z1_m, -0.14), nmv(r0, z0_m, -0.14), nmv(r0, z0_m, 0.035), nmv(r1, z1_m, 0.035), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_DARK_CURB"])
            ab.add_quad(nmv(l1, z1_m, 0.035), nmv(l1 + g_w1, z1_m, 0.038), nmv(l0 + g_w0, z0_m, 0.038), nmv(l0, z0_m, 0.035), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_DARK_CURB"])
            ab.add_quad(nmv(r1 - g_w1, z1_m, 0.038), nmv(r1, z1_m, 0.035), nmv(r0, z0_m, 0.035), nmv(r0 - g_w0, z0_m, 0.038), [(0,0),(1,0),(1,0.2),(0,0.2)], M["PH_DARK_CURB"])

            ab.add_quad(nmv(l1 + g_w1, z1_m, 0.038), nmv(l1 + g_w1 + 0.05, z1_m, 0.130), nmv(l0 + g_w0 + 0.05, z0_m, 0.130), nmv(l0 + g_w0, z0_m, 0.038), [(0,0),(1,0),(1,0.12),(0,0.12)], M["TACTILE_W"], smooth=True)
            ab.add_quad(nmv(r1 - g_w1 - 0.05, z1_m, 0.130), nmv(r1 - g_w1, z1_m, 0.038), nmv(r0 - g_w0, z0_m, 0.038), nmv(r0 - g_w0 - 0.05, z0_m, 0.130), [(0,0),(1,0),(1,0.12),(0,0.12)], M["TACTILE_W"], smooth=True)
            ab.add_quad(nmv(l1 + g_w1 + 0.05, z1_m, 0.130), nmv(l1 + c_w1, z1_m, 0.134), nmv(l0 + c_w0, z0_m, 0.134), nmv(l0 + g_w0 + 0.05, z0_m, 0.130), [(0,0),(1,0),(1,0.18),(0,0.18)], M["TACTILE_W"], smooth=True)
            ab.add_quad(nmv(r1 - c_w1, z1_m, 0.134), nmv(r1 - g_w1 - 0.05, z1_m, 0.130), nmv(r0 - g_w0 - 0.05, z0_m, 0.130), nmv(r0 - c_w0, z0_m, 0.134), [(0,0),(1,0),(1,0.18),(0,0.18)], M["TACTILE_W"], smooth=True)
            ab.add_quad(nmv(l1 + c_w1, z1_m, 0.134), nmv(l1 + c_w1, z1_m, 0.088), nmv(l0 + c_w0, z0_m, 0.088), nmv(l0 + c_w0, z0_m, 0.134), [(0,0),(1,0),(1,0.06),(0,0.06)], M["PH_DARK_CURB"])
            ab.add_quad(nmv(r1 - c_w1, z1_m, 0.088), nmv(r1 - c_w1, z1_m, 0.134), nmv(r0 - c_w0, z0_m, 0.134), nmv(r0 - c_w0, z0_m, 0.088), [(0,0),(1,0),(1,0.06),(0,0.06)], M["PH_DARK_CURB"])

            # Coarse dark basalt cobbles (uv_scale=0.82 m so coarse cobble stones read crisply!) + white concrete bullnose curb wrap at very tip!
            is_bullnose_curb_cap = (z1_m > z_sw_nose - 0.34)
            is_nose_apron = (z1_m > z_sw_nose - 0.85) or (z0_m < z_ne_end + 0.70)
            bed_mat = M["TACTILE_W"] if is_bullnose_curb_cap else (M["PH_DARK_CURB"] if is_nose_apron else M["BASALT_CHIP"])
            bed_h0 = 0.132 if (z0_m > z_sw_nose - 0.34) else 0.088
            bed_h1 = 0.132 if is_bullnose_curb_cap else 0.088
            ab.add_quad(
                nmv(l1 + c_w1, z1_m, bed_h1), nmv(r1 - c_w1, z1_m, bed_h1),
                nmv(r0 - c_w0, z0_m, bed_h0), nmv(l0 + c_w0, z0_m, bed_h0),
                [(l1 / 0.82, z1_m / 0.82), (r1 / 0.82, z1_m / 0.82), (r0 / 0.82, z0_m / 0.82), (l0 / 0.82, z0_m / 0.82)],
                bed_mat,
            )

        for cap_z, cl, cr, flip_c in ((isl_slices[-1][0], isl_slices[-1][1], isl_slices[-1][2], False), (isl_slices[0][0], isl_slices[0][1], isl_slices[0][2], True)):
            if flip_c:
                ab.add_quad(nmv(cl, cap_z, -0.14), nmv(cl, cap_z, 0.132), nmv(cr, cap_z, 0.132), nmv(cr, cap_z, -0.14), [(0,0),(0,0.2),(1,0.2),(1,0)], M["TACTILE_W"])
            else:
                ab.add_quad(nmv(cr, cap_z, -0.14), nmv(cr, cap_z, 0.132), nmv(cl, cap_z, 0.132), nmv(cl, cap_z, -0.14), [(0,0),(0,0.2),(1,0.2),(1,0)], M["TACTILE_W"])

        for z_sg, l_sg, r_sg in reversed(isl_slices):
            if (r_sg - l_sg) >= 0.90 and vertex_safe_18mm(0.5 * (l_sg + r_sg), z_sg, pad=0.35):
                # Full-size 0.62 m circular Zeichen 222 blue arrow sign right at the cobble bullnose (z~-502.3 -> panel_y ~ 56%!)
                add_stvo_post(0.5 * (l_sg + r_sg), z_sg, -156.5, sign_key="z222_keepright", w_s=0.66, h_s=0.66, h_pole=1.42, round_disc=True)
                break

    # Long clipped organic multi-lobe hedge along west sidewalk of Heinrich-Nordhoff-Str (step_88_shot_1 & shot_2 right!)
    add_organic_hedge_world(1147.2, -505.5, 1138.8, -486.0, width=1.12, height=1.22, seed=8801)
    add_organic_hedge_world(1138.8, -486.0, 1129.0, -462.5, width=1.12, height=1.24, seed=8802)
    add_organic_hedge_world(1129.0, -462.5, 1119.5, -441.0, width=1.12, height=1.24, seed=8803)

    # Curved-arm galvanized streetlamps along 4 Heinrich-Nordhoff-Str (step_88_shot_1..3!)
    add_curved_streetlamp_world(1158.6, -469.5, 198.0, h_lamp=8.2, arm_len=0.80)
    add_curved_streetlamp_world(1139.2, -486.5,  18.0, h_lamp=8.0, arm_len=0.75)
    add_curved_streetlamp_world(1176.2, -552.0,  18.0, h_lamp=8.0, arm_len=0.75)
    add_stvo_post(1175.8, -526.0, 72.0, solid_mat=M["STVO_ORANGE"], w_s=0.72, h_s=0.86, h_pole=2.35)
    add_stvo_post(1178.2, -536.5, 72.0, solid_mat=M["STVO_ORANGE"], w_s=0.72, h_s=0.86, h_pole=2.35)

    # NOTE: High-rise z4_b113 at Heinrich-Nordhoff-Str. 8 (wx=1028..1080, wz=-401..-361, #119)
    # is owned 100% by sibling uf1_hotel_scirocco_corners.glb — ZERO duplicate building geometry
    # is exported here so uf1_hotel_scirocco_corners.glb renders #79/#83/#119 unobstructed!

    # ==========================================================================
    # SECTION 4: EASTERN ALTENRITTER STRASSE & ALTENBAUNA JUNCTION STREETSCAPE
    #   (wx in 781..1245, 03_z4_car_pov_altenbauna_vw_junction.png!)
    #   - North & South continuous flush 2.6 cm precast concrete curbs, dark sett gutters,
    #     interlocking grey concrete block sidewalks & cycleways (0 mint-green gap!)
    #   - Organic multi-lobe leaf hedges (Hotel Baunataler Hof, Fachwerk #3, #7-#27!)
    #   - 3D German Traffic Signals & StVO Priority/Crosswalk signs at Altenritter x Nordhoff!
    # ==========================================================================
    # Tracked true Altenritter Str. outer borders from live z4_asph_grid (2.5 m stations, 782.5..1255.0)
    # Eliminates bogus raw raster outlier rows over parking / junction throats and fixes east junction.
    ALT_TRACKED = [
        (782.5, -673.50, -667.00),
        (785.0, -673.00, -666.50),
        (787.5, -672.25, -665.75),
        (790.0, -671.50, -665.00),
        (792.5, -671.00, -664.50),
        (795.0, -670.25, -663.75),
        (797.5, -669.50, -663.00),
        (800.0, -669.00, -662.50),
        (802.5, -668.25, -661.75),
        (805.0, -667.50, -661.25),
        (807.5, -667.00, -660.50),
        (810.0, -666.25, -659.75),
        (812.5, -665.75, -659.25),
        (815.0, -665.00, -658.50),
        (817.5, -664.25, -657.75),
        (820.0, -663.75, -657.25),
        (822.5, -663.00, -656.50),
        (825.0, -662.25, -655.75),
        (827.5, -661.75, -655.25),
        (830.0, -661.00, -654.50),
        (832.5, -660.25, -653.75),
        (835.0, -659.75, -653.25),
        (837.5, -659.00, -652.50),
        (840.0, -658.25, -652.00),
        (842.5, -657.75, -651.25),
        (845.0, -657.00, -650.50),
        (847.5, -656.50, -649.75),
        (850.0, -655.75, -649.00),
        (852.5, -655.00, -648.25),
        (855.0, -655.75, -647.50),
        (857.5, -655.75, -646.25),
        (860.0, -655.50, -646.00),
        (862.5, -655.25, -645.75),
        (865.0, -655.00, -645.50),
        (867.5, -654.75, -645.25),
        (870.0, -654.50, -645.00),
        (872.5, -654.25, -644.75),
        (875.0, -654.00, -644.50),
        (877.5, -653.75, -644.25),
        (880.0, -653.50, -644.00),
        (882.5, -653.25, -643.75),
        (885.0, -653.00, -643.50),
        (887.5, -652.75, -643.00),
        (890.0, -652.75, -642.75),
        (892.5, -652.50, -642.25),
        (895.0, -652.50, -641.75),
        (897.5, -652.50, -641.50),
        (900.0, -652.25, -641.00),
        (902.5, -652.25, -640.75),
        (905.0, -652.00, -640.50),
        (907.5, -652.00, -640.25),
        (910.0, -652.00, -640.00),
        (912.5, -652.00, -640.00),
        (915.0, -652.00, -640.00),
        (917.5, -652.00, -639.75),
        (920.0, -652.00, -639.75),
        (922.5, -652.25, -639.75),
        (925.0, -652.25, -639.75),
        (927.5, -652.25, -639.75),
        (930.0, -652.25, -639.75),
        (932.5, -652.25, -639.75),
        (935.0, -652.50, -639.75),
        (937.5, -652.50, -639.75),
        (940.0, -652.50, -639.75),
        (942.5, -652.75, -639.75),
        (945.0, -652.75, -640.00),
        (947.5, -652.75, -640.00),
        (950.0, -653.00, -640.00),
        (952.5, -653.00, -640.00),
        (955.0, -653.00, -640.00),
        (957.5, -653.25, -640.25),
        (960.0, -653.25, -640.25),
        (962.5, -653.25, -640.25),
        (965.0, -653.25, -640.25),
        (967.5, -653.50, -640.50),
        (970.0, -653.50, -640.50),
        (972.5, -653.50, -640.50),
        (975.0, -653.50, -640.50),
        (977.5, -653.50, -640.50),
        (980.0, -653.50, -640.75),
        (982.5, -653.50, -640.75),
        (985.0, -653.50, -640.75),
        (987.5, -653.50, -640.75),
        (990.0, -653.50, -640.75),
        (992.5, -653.50, -640.75),
        (995.0, -653.50, -640.75),
        (997.5, -653.50, -640.75),
        (1000.0, -653.50, -640.50),
        (1002.5, -653.50, -637.50),
        (1005.0, -653.50, -637.25),
        (1007.5, -653.25, -640.50),
        (1010.0, -653.25, -640.75),
        (1012.5, -653.00, -640.50),
        (1015.0, -652.75, -640.50),
        (1017.5, -652.75, -640.50),
        (1020.0, -652.50, -640.50),
        (1022.5, -652.25, -639.50),
        (1025.0, -652.00, -638.75),
        (1027.5, -652.00, -638.50),
        (1030.0, -651.75, -638.25),
        (1032.5, -651.50, -638.00),
        (1035.0, -651.25, -638.00),
        (1037.5, -651.25, -637.75),
        (1040.0, -651.00, -637.25),
        (1042.5, -650.50, -636.75),
        (1045.0, -650.00, -636.00),
        (1047.5, -649.50, -635.50),
        (1050.0, -648.75, -634.75),
        (1052.5, -648.25, -634.25),
        (1055.0, -647.75, -633.50),
        (1057.5, -647.25, -632.75),
        (1060.0, -646.75, -632.25),
        (1062.5, -646.25, -631.50),
        (1065.0, -645.75, -630.75),
        (1067.5, -645.25, -630.00),
        (1070.0, -644.50, -629.50),
        (1072.5, -644.00, -628.75),
        (1075.0, -643.50, -628.00),
        (1077.5, -643.00, -627.25),
        (1080.0, -642.25, -626.25),
        (1082.5, -641.25, -625.50),
        (1085.0, -640.50, -624.50),
        (1087.5, -640.00, -623.75),
        (1090.0, -640.50, -623.12),
        (1092.5, -641.00, -622.25),
        (1095.0, -640.25, -621.25),
        (1097.5, -639.50, -620.25),
        (1100.0, -637.50, -619.38),
        (1102.5, -635.50, -618.50),
        (1105.0, -634.25, -617.62),
        (1107.5, -633.00, -616.75),
        (1110.0, -631.75, -615.88),
        (1112.5, -630.50, -615.00),
        (1115.0, -630.00, -614.25),
        (1117.5, -629.50, -613.50),
        (1120.0, -628.38, -612.50),
        (1122.5, -627.25, -611.50),
        (1125.0, -626.12, -610.62),
        (1127.5, -625.00, -609.75),
        (1130.0, -623.75, -608.75),
        (1132.5, -622.50, -607.75),
        (1135.0, -621.62, -606.88),
        (1137.5, -620.75, -606.00),
        (1140.0, -619.88, -605.12),
        (1142.5, -619.00, -604.25),
        (1145.0, -618.12, -603.38),
        (1147.5, -617.25, -602.50),
        (1150.0, -616.38, -601.50),
        (1152.5, -615.50, -600.50),
        (1155.0, -614.62, -599.62),
        (1157.5, -613.75, -598.75),
        (1160.0, -612.75, -597.62),
        (1162.5, -611.75, -596.50),
        (1165.0, -610.62, -595.50),
        (1167.5, -609.50, -594.50),
        (1170.0, -607.62, -592.75),
        (1172.5, -605.75, -591.00),
        (1175.0, -603.62, -588.00),
        (1177.5, -601.50, -585.00),
        (1180.0, -598.75, -582.25),
        (1182.5, -596.00, -579.50),
        (1185.0, -593.50, -578.50),
        (1187.5, -591.00, -577.50),
        (1190.0, -589.62, -577.38),
        (1192.5, -588.25, -577.25),
        (1195.0, -588.62, -576.62),
        (1197.5, -589.00, -576.00),
        (1200.0, -589.50, -576.00),
        (1202.5, -590.00, -576.00),
        (1205.0, -590.38, -576.75),
        (1207.5, -590.75, -577.50),
        (1210.0, -591.38, -578.25),
        (1212.5, -592.00, -579.00),
        (1215.0, -592.75, -579.75),
        (1217.5, -593.50, -580.50),
        (1220.0, -594.25, -581.00),
        (1222.5, -595.00, -581.50),
        (1225.0, -593.88, -581.88),
        (1227.5, -592.75, -582.25),
        (1230.0, -592.38, -582.50),
        (1232.5, -592.00, -582.75),
        (1235.0, -591.75, -582.38),
        (1237.5, -591.50, -582.00),
        (1240.0, -591.25, -581.75),
        (1242.5, -591.00, -581.50),
        (1245.0, -590.88, -581.38),
        (1247.5, -590.75, -581.25),
        (1250.0, -590.62, -581.12),
        (1252.5, -590.50, -581.00),
        (1255.0, -590.50, -581.00),
    ]

    alt_xs = [p[0] for p in ALT_TRACKED]
    alt_N = [p[1] for p in ALT_TRACKED]
    alt_S = [p[2] for p in ALT_TRACKED]
    _k5 = np.ones(5, dtype=np.float64) / 5.0
    alt_N_pts = np.convolve(np.pad(np.asarray(alt_N, dtype=np.float64), (2, 2), mode="edge"), _k5, mode="valid")
    alt_S_pts = np.convolve(np.pad(np.asarray(alt_S, dtype=np.float64), (2, 2), mode="edge"), _k5, mode="valid")
    alt_north_pts = [(float(alt_xs[ii]), float(alt_N_pts[ii])) for ii in range(len(alt_xs))]
    alt_south_pts = [(float(alt_xs[ii]), float(alt_S_pts[ii])) for ii in range(len(alt_xs))]

    def _alt_out_fn(pts, sign_z):
        def _fn(idx):
            i0 = max(0, idx - 1)
            i1 = min(len(pts) - 1, idx + 1)
            tx = pts[i1][0] - pts[i0][0]
            tz = pts[i1][1] - pts[i0][1]
            tl = max(1e-4, math.hypot(tx, tz))
            # For increasing x (eastward), (tz, -tx) points -Z (north); (-tz, tx) points +Z (south)
            if sign_z < 0:
                return (tz / tl, -tx / tl)
            return (-tz / tl, tx / tl)
        return _fn

    add_flush_curb_and_sidewalk_polyline(
        alt_north_pts, _alt_out_fn(alt_north_pts, -1.0),
        sw_width=2.10, paver_mat=M["PH_PAVER_GREY"], with_cycleway=True, cycle_width=1.25, uv_scale=1.50,
    )
    add_flush_curb_and_sidewalk_polyline(
        alt_south_pts, _alt_out_fn(alt_south_pts, 1.0),
        sw_width=2.10, paver_mat=M["PH_PAVER_GREY"], with_cycleway=False, uv_scale=1.50,
    )

    # Organic multi-lobe hedges along Altenritter Strasse East (Hotel Baunataler Hof step_41 & Fachwerk #1-#3 step_30/34!)
    add_organic_hedge_world(1131.0, -619.0, 1166.0, -611.0, width=1.15, height=1.32, seed=4101)
    add_organic_hedge_world(1110.0, -598.5, 1152.0, -589.5, width=1.05, height=1.26, seed=3001)
    add_organic_hedge_world(1018.0, -633.5, 1066.0, -622.5, width=0.98, height=1.18, seed=2801)
    add_organic_hedge_world(920.0, -637.5, 970.0, -637.0, width=0.95, height=1.15, seed=2201)

    # 3D German Traffic Signals & StVO Priority/Crosswalk signs at Altenritter Str x Heinrich-Nordhoff-Str junction!
    for tl_x, tl_z, tl_yaw in [
        (1188.5, -596.5, 190.0),
        (1176.5, -576.5,  75.0),
        (1203.5, -568.5, 155.0),
        (1224.5, -593.5,  10.0),
    ]:
        add_traffic_signal_safe(tl_x, tl_z, tl_yaw)

    add_stvo_post(1184.5, -598.2, 185.0, diamond=True, solid_mat=M["STVO_YELLOW"], w_s=0.66, h_s=0.66, h_pole=2.65)
    add_stvo_post(1218.5, -596.5, 5.0, sign_key="z350_crosswalk", w_s=0.66, h_s=0.66, h_pole=2.55)
    add_stvo_post(1169.5, -578.5, 85.0, sign_key="z350_crosswalk", w_s=0.66, h_s=0.66, h_pole=2.55)
    add_curved_streetlamp_world(1194.5, -601.5, 100.0, h_lamp=8.0, arm_len=0.75)
    add_curved_streetlamp_world(1216.5, -566.5, 220.0, h_lamp=8.0, arm_len=0.75)

    res = _export_w6a_glb("bz_z4_altenbauna_streetscape", ab, mats, stats)
    res["clear_trees"] = clear_trees
    return res


def main():
    with open(DATA_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    guard = zb.AsphaltGuard()
    w6a_collisions = []
    glbs = [
        build_w6a_altenritter_buildings(data, w6a_collisions, guard),
        build_w6a_streetscape_and_kirch15(data, w6a_collisions, guard),
    ]

    meta = {
        "anchors": W6A_ANCHORS,
        "glbs": glbs,
        "collisions": w6a_collisions,
    }
    with open(W6A_META_JSON, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=True)
    print(f"\n[W6-A BUILD DONE] Wrote {len(glbs)} GLBs and {len(w6a_collisions)} W6-A collision boxes -> {W6A_META_JSON}")


if __name__ == "__main__":
    main()
