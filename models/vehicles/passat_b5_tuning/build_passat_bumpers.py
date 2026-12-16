#!/usr/bin/env python3
"""
Build 8 high-detail VW Passat B5.5 (3BG) front & rear bumpers (4 front + 4 rear):
  1. passat3bg_stock_front.glb / passat3bg_stock_rear.glb        (OEM Highline: chrome rub-strip, 3-piece slat grille, round fog lamps, 4 flush PDC sensors, twin-pipe left exhaust recess, plate holder pocket, tow-eye cover)
  2. passat3bg_sport_rline_front.glb / passat3bg_sport_rline_rear.glb (R-Line / W8: deeper sculpted chin lip, wide aggressive honeycomb mesh grilles, twin-bar corner intake fins, LED fog/DRL accents, gloss-black diffuser valance with twin dual W8 exhaust cutouts, 4 flush PDC sensors)
  3. passat3bg_gt_aero_front.glb / passat3bg_gt_aero_rear.glb    (GT / Street Aero: large center intercooler opening with 3D FMIC core + end tanks + silicone coupler pipes behind mesh, carbon front splitter with twin aluminum tie rods + side canards, aggressive multi-fin carbon rear diffuser + vent louvers, 4 flush PDC sensors)
  4. passat3bg_drift_bash_front.glb / passat3bg_drift_bash_rear.glb (Drift / Widebody: wide aggressive drift bumper with oil-cooler duct, machined quick-release bumper tabs, red fabric tow strap, sculpted side vents, cut/vented rear drift bumper with exposed tubular bash bar + central diffuser fins, 4 flush PDC sensors)

Coordinate space: glTF 2.0 Y-up, -Z forward, vehicle HOLDER space (ground Y=0, i.e. raw passat3bg_lod0.glb shifted +0.01315078 m in Y).
All body panels use material name `body_paint` so ExpVehicleRig / TuningKitRig tints it automatically.
All files validated <= 1.5 MiB, baseline SOF0 JPEG / PNG only, 0 WebP, 0 Draco, 0 Cyrillic.
"""

import json
import math
import os
import re
import struct
import sys
import numpy as np

_SITE = "/home/user/.local/lib/python3.13/site-packages"
if _SITE not in sys.path:
    sys.path.append(_SITE)

from PIL import Image, ImageDraw, ImageFilter
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

# ============================================================================
# PATHS & SHARED CONSTANTS
# ============================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "export", "bumpers")
DEPLOY_DIR = "/home/user/Documents/driving-simulator.cpp/web/game_assets/bumpers"
TEX_DIR = os.path.join(BASE_DIR, "textures", "bumpers")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(DEPLOY_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)

ROOT_OFFSET_Y = 0.013150781393051147

# Exact PDC sensor anchor positions measured on passat3bg_lod0.glb (holder space)
REAR_PDC_XS = [-0.550, -0.220, 0.220, 0.550]
REAR_PDC_Y_BASE = 0.476 + ROOT_OFFSET_Y  # 0.48915 m
FRONT_PDC_XS = [-0.610, -0.230, 0.230, 0.610]
FRONT_PDC_Y_BASE = 0.345 + ROOT_OFFSET_Y  # 0.35815 m (inside lower painted band, above valance)

# ============================================================================
# EXACT BODY CONTOUR MODEL (MATCHES passat3bg_lod0.glb IN HOLDER COORDS)
# ============================================================================
# Convert Blender forward Y_fwd -> glTF Z = -Y_fwd.
# Body surface functions exactly matching vw_passat_b5_gp_3bg/body_surface.py & polish_passat3bg_rear_v300.py:

_Y_WIDTH = [-2.3665, -2.310, -2.200, -2.020, -1.750, -1.3515, -0.950,
            -0.155, 0.450, 0.865, 1.3515, 1.750, 2.020, 2.200, 2.300, 2.3365]
_X_MID = [0.440, 0.610, 0.745, 0.822, 0.858, 0.873, 0.869,
          0.866, 0.866, 0.868, 0.873, 0.858, 0.812, 0.708, 0.565, 0.420]
_X_BELT = [0.520, 0.625, 0.715, 0.778, 0.812, 0.824, 0.825,
           0.826, 0.825, 0.824, 0.818, 0.794, 0.746, 0.650, 0.520, 0.400]
_X_SILL = [0.435, 0.570, 0.680, 0.755, 0.795, 0.806, 0.804,
           0.802, 0.802, 0.804, 0.806, 0.790, 0.745, 0.650, 0.525, 0.395]
_Y_BELT_Z = [-2.3665, -2.235, -1.950, -1.620, -1.030, -0.155, 0.865, 1.3515, 1.850, 2.130, 2.265, 2.3365]
_Z_BELT = [0.840, 0.896, 0.928, 0.940, 0.934, 0.916, 0.888, 0.842, 0.774, 0.712, 0.674, 0.600]
_Y_BOT_Z = [-2.3665, -2.240, -1.750, -1.050, 0.950, 1.750, 2.240, 2.3365]
_Z_BOT = [0.252, 0.222, 0.205, 0.172, 0.172, 0.176, 0.172, 0.198]

Y_FRONT_AXLE = 1.3515
Y_REAR_AXLE = -1.3515
ARCH_RADIUS_F = 0.362
ARCH_RADIUS_R = 0.358
TIRE_RADIUS = 0.316
Y_FRONT_BUMPER = 2.3365
Y_REAR_BUMPER = -2.3665
Z_RUB_STRIP = 0.435


def _interp(xs, ys, x):
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] * (1.0 - t) + ys[i + 1] * t
    return ys[-1]


def _smoothstep(e0, e1, x):
    if abs(e1 - e0) < 1e-9:
        return 1.0 if x >= e0 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def eval_front_face_y(x, z):
    u = min(abs(x) / 0.84, 1.0)
    y_plan = Y_FRONT_BUMPER - 0.258 * (u ** 2.08)
    if z < 0.43:
        t = (0.43 - z) / 0.27
        y_prof = -0.062 * (t ** 1.60)
    else:
        t = (z - 0.43) / 0.28
        y_prof = -0.078 * (t ** 1.32)
    return y_plan + y_prof


def eval_rear_face_y(x, z):
    u = min(abs(x) / 0.82, 1.0)
    y_plan = Y_REAR_BUMPER + 0.252 * (u ** 2.08)
    if z > 0.56:
        t = (z - 0.56) / 0.36
        y_prof = 0.054 + 0.076 * (t ** 1.15)
    elif z < 0.43:
        t = (0.43 - z) / 0.22
        y_prof = 0.084 * (t ** 1.58)
    else:
        t = (z - 0.43) / 0.13
        y_prof = 0.014 * (t ** 1.9)
    return y_plan + y_prof


def eval_body_side_x(y, z, include_wheel_flare=True):
    z_bot = _interp(_Y_BOT_Z, _Z_BOT, y)
    z_belt = _interp(_Y_BELT_Z, _Z_BELT, y)
    x_sill = _interp(_Y_WIDTH, _X_SILL, y)
    x_mid = _interp(_Y_WIDTH, _X_MID, y)
    x_belt = _interp(_Y_WIDTH, _X_BELT, y)
    t = max(0.0, min(1.0, (z - z_bot) / max(z_belt - z_bot, 0.05)))
    if t < 0.14:
        u = t / 0.14
        x = x_sill + (x_mid * 0.975 - x_sill) * (u ** 0.75)
    elif t < 0.44:
        u = (t - 0.14) / 0.30
        x = x_mid * 0.975 + (x_mid - x_mid * 0.975) * math.sin(u * math.pi * 0.5)
    else:
        u = (t - 0.44) / 0.56
        x = x_mid - (x_mid - x_belt) * (u ** 1.55)
        if t > 0.88:
            x -= 0.005 * ((t - 0.88) / 0.12) ** 1.5
    if -1.05 < y < 1.00 and abs(z - Z_RUB_STRIP) < 0.028:
        x -= 0.0025 * math.cos((z - Z_RUB_STRIP) / 0.028 * math.pi * 0.5)
    if include_wheel_flare:
        for (y_ax, r_arch) in [(Y_FRONT_AXLE, ARCH_RADIUS_F), (Y_REAR_AXLE, ARCH_RADIUS_R)]:
            dist = math.hypot(y - y_ax, z - TIRE_RADIUS)
            if r_arch - 0.01 < dist < r_arch + 0.095 and z > 0.158:
                u_fl = (dist - r_arch) / 0.095
                if 0.0 <= u_fl <= 1.0:
                    x += 0.014 * math.sin((1.0 - u_fl) * math.pi * 0.85)
    return x


def corner_bell_dy(x, z):
    ax = abs(x)
    if ax <= 0.44 or ax >= 0.76 or z <= 0.21 or z >= 0.545:
        return 0.0
    u = (ax - 0.44) / (0.76 - 0.44)
    fx = math.sin(math.pi * u) ** 1.30
    fz = _smoothstep(0.21, 0.265, z) * (1.0 - _smoothstep(0.495, 0.545, z))
    return -0.036 * fx * fz


def front_pt(s, z_holder, dr_scale=1.0, dr_extra_x=0.0, dr_extra_z=0.0, dr_raise_y=0.0):
    """Return (x, y_gltf, z_gltf) in HOLDER space for front bumper at parameter s in [-1,1], z_holder in raw-relative base."""
    z_raw = z_holder - ROOT_OFFSET_Y + dr_extra_z
    sgn = -1.0 if s < 0 else 1.0
    a = abs(s)
    if a <= 0.62:
        u = a / 0.62
        x = sgn * (0.765 * math.sin(u * math.pi * 0.5))
        y_b = eval_front_face_y(x, z_raw)
    else:
        u = (a - 0.62) / 0.38
        y_corner = eval_front_face_y(0.765, z_raw)
        dz_f = z_raw - TIRE_RADIUS
        y_arch_end = Y_FRONT_AXLE + math.sqrt(max(0.0, ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
        y_b = y_corner * (1.0 - u) + y_arch_end * u
        x = sgn * eval_body_side_x(y_b, z_raw, include_wheel_flare=True)
        if u < 0.25:
            k = u / 0.25
            x_c = sgn * (0.765 + 0.045 * math.sin(k * math.pi * 0.5))
            x = x_c * (1.0 - k) + x * k
    x = sgn * (abs(x) * dr_scale + dr_extra_x)
    # glTF Z = -y_b (forward is -Z). Extra protrusion forward => more negative glTF Z!
    z_gltf = -y_b * 1.0 if dr_scale == 1.0 else -y_b * (0.992 + 0.008 * dr_scale)
    # Apply protrusion cleanly outward along nose direction (more at center, tapering at corners)
    z_gltf = z_gltf - dr_raise_y * (1.0 - 0.35 * (a ** 2))
    return x, z_gltf, z_holder


def rear_pt(s, z_holder, dr_scale=1.0, dr_extra_x=0.0, dr_extra_z=0.0, dr_raise_y=0.0):
    """Return (x, y_gltf, z_gltf) in HOLDER space for rear bumper at parameter s in [-1,1], z_holder."""
    z_raw = z_holder - ROOT_OFFSET_Y + dr_extra_z
    sgn = -1.0 if s < 0 else 1.0
    a = abs(s)
    if a <= 0.62:
        u = a / 0.62
        x = sgn * (0.765 * math.sin(u * math.pi * 0.5))
        y_b = eval_rear_face_y(x, z_raw)
    else:
        u = (a - 0.62) / 0.38
        y_corner = eval_rear_face_y(0.765, z_raw)
        dz_r = z_raw - TIRE_RADIUS
        y_arch_end = Y_REAR_AXLE - math.sqrt(max(0.0, ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
        y_b = y_corner * (1.0 - u) + y_arch_end * u
        x = sgn * eval_body_side_x(y_b, z_raw, include_wheel_flare=True)
        if u < 0.25:
            k = u / 0.25
            x_c = sgn * (0.765 + 0.045 * math.sin(k * math.pi * 0.5))
            x = x_c * (1.0 - k) + x * k
    # Corner bell polish from polish_passat3bg_rear_v300.py
    y_b += corner_bell_dy(x, z_raw)
    x = sgn * (abs(x) * dr_scale + dr_extra_x)
    # glTF Z = -y_b (rear is +Z). Extra protrusion rearward => -dr_raise_y in Y_b => +dr_raise_y in glTF Z
    z_gltf = -y_b + dr_raise_y * (1.0 - 0.28 * (a ** 2))
    return x, z_gltf, z_holder


def to_bl(x, y_gltf, z_gltf):
    """Convert holder-space glTF (X right, Y up, Z rear) -> Blender (X, Y_fwd=-Z, Z_up=Y)."""
    return Vector((x, -z_gltf, y_gltf))


def snap_front_surface_z(x, y_gltf, side=1):
    """Approximate holder glTF Z of stock front bumper surface at (x, y_gltf)."""
    z_raw = y_gltf - ROOT_OFFSET_Y
    # Invert x = 0.765*sin(u*pi/2) for |x|<=0.765
    ax = abs(x)
    if ax <= 0.765:
        u = max(0.0, min(1.0, math.asin(min(ax / 0.765, 1.0)) / (math.pi * 0.5)))
        s = side * u * 0.62
    else:
        s = side * (0.62 + 0.38 * min(1.0, (ax - 0.765) / 0.10))
    _, zg, _ = front_pt(s, y_gltf)
    return zg


def snap_rear_surface_z(x, y_gltf, side=1):
    ax = abs(x)
    if ax <= 0.765:
        u = max(0.0, min(1.0, math.asin(min(ax / 0.765, 1.0)) / (math.pi * 0.5)))
        s = side * u * 0.62
    else:
        s = side * (0.62 + 0.38 * min(1.0, (ax - 0.765) / 0.10))
    _, zg, _ = rear_pt(s, y_gltf)
    return zg


def front_pt_for_x(x_target, y_holder, dr_scale=1.0, dr_extra_x=0.0, dr_raise_y=0.0):
    """Evaluate front bumper shell point (x, y, z) at requested |x| for scaled/widened shell."""
    sgn = 1.0 if x_target >= 0 else -1.0
    ax = abs(x_target)
    x_max = 0.765 * dr_scale + dr_extra_x
    if ax <= x_max:
        u = max(0.0, min(1.0, math.asin(max(0.0, min(1.0, (ax - dr_extra_x) / max(0.765 * dr_scale, 1e-4)))) / (math.pi * 0.5)))
        s = sgn * u * 0.62
    else:
        s = sgn * (0.62 + 0.38 * min(1.0, (ax - x_max) / 0.10))
    return front_pt(s, y_holder, dr_scale=dr_scale, dr_extra_x=dr_extra_x, dr_raise_y=dr_raise_y)


def rear_pt_for_x(x_target, y_holder, dr_scale=1.0, dr_extra_x=0.0, dr_raise_y=0.0):
    """Evaluate rear bumper shell point (x, y, z) at requested |x| for scaled/widened shell."""
    sgn = 1.0 if x_target >= 0 else -1.0
    ax = abs(x_target)
    x_max = 0.765 * dr_scale + dr_extra_x
    if ax <= x_max:
        u = max(0.0, min(1.0, math.asin(max(0.0, min(1.0, (ax - dr_extra_x) / max(0.765 * dr_scale, 1e-4)))) / (math.pi * 0.5)))
        s = sgn * u * 0.62
    else:
        s = sgn * (0.62 + 0.38 * min(1.0, (ax - x_max) / 0.10))
    return rear_pt(s, y_holder, dr_scale=dr_scale, dr_extra_x=dr_extra_x, dr_raise_y=dr_raise_y)


def make_shell_surface_fn(bm, is_front=True):
    """Snapshot current main shell mesh into BVHTree and return surf_fn(x, y_gltf) -> (z_gltf, unit_outward_normal_gltf)."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromBMesh(bm)
    ray_dir_bl = Vector((0.0, -1.0 if is_front else 1.0, 0.0))

    def surf(x, y_gltf):
        origin_bl = Vector((x, 4.0 if is_front else -4.0, y_gltf))
        loc, nrm, idx, dist = bvh.ray_cast(origin_bl, ray_dir_bl)
        if loc is None:
            z = snap_front_surface_z(x, y_gltf, side=(1 if x >= 0 else -1)) if is_front else snap_rear_surface_z(x, y_gltf, side=(1 if x >= 0 else -1))
            nx = x * (0.32 if is_front else 0.46)
            nz = -0.94 if is_front else 0.89
            L = math.hypot(nx, nz)
            return z, (nx / L, 0.02, nz / L)
        z_gltf = -loc.y
        ng = Vector((nrm.x, nrm.z, -nrm.y))
        if ng.length < 1e-6:
            ng = Vector((0.0, 0.0, -1.0 if is_front else 1.0))
        else:
            ng.normalize()
        if (is_front and ng.z > 0.0) or ((not is_front) and ng.z < 0.0):
            ng = -ng
        return z_gltf, (ng.x, ng.y, ng.z)

    return surf


def _pdc_slots(mlist):
    rub = next((i for i, m in enumerate(mlist) if m and m.name == "pdc_ring_rubber"), -1)
    pnt = next((i for i, m in enumerate(mlist) if m and m.name == "body_paint"), 0)
    chr_ = next((i for i, m in enumerate(mlist) if m and m.name in ("bumper_chrome", "bumper_aluminum")), -1)
    assert rub >= 0, "pdc_ring_rubber missing from mlist!"
    assert rub != pnt, "pdc_ring_rubber and body_paint share slot!"
    if chr_ >= 0 and chr_ != rub and chr_ != pnt:
        return (rub, pnt, chr_)
    return (rub, pnt)


# ============================================================================
# TEXTURE & MATERIAL HELPERS
# ============================================================================

def _save_tex(img, name, fmt="PNG"):
    path = os.path.join(TEX_DIR, name)
    if fmt == "JPEG":
        img.convert("RGB").save(path, format="JPEG", quality=86, progressive=False, optimize=True)
    else:
        img.save(path, format="PNG", optimize=True)
    return path


def gen_textures():
    tex = {}
    # 1. Fine dark metallic honeycomb mesh (512x512 baseline JPEG, ~86 hex cells per meter when mapped planar)
    S = 512
    hc = Image.new("RGB", (S, S), (3, 4, 6))
    dr = ImageDraw.Draw(hc)
    sx, sy = 5.9, 5.1
    for row in range(-1, int(S // sy) + 2):
        for col in range(-1, int(S // sx) + 2):
            cx = col * sx + (sx * 0.5 if row % 2 else 0)
            cy = row * sy
            r = 3.35
            pts = [(cx + r * math.cos(math.radians(60 * k + 30)),
                    cy + r * math.sin(math.radians(60 * k + 30))) for k in range(6)]
            # Fine raised metallic-plastic honeycomb wall
            dr.polygon(pts, fill=(42, 48, 58), outline=(86, 95, 108))
            pts_in = [(cx + (px - cx) * 0.58, cy + (py - cy) * 0.58) for px, py in pts]
            dr.polygon(pts_in, fill=(3, 4, 6))
    tex["honeycomb"] = _save_tex(hc, "bumper_honeycomb.jpg", "JPEG")

    # 2. 2x2 Twill carbon fiber (512x512 baseline JPEG)
    sz = 512
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    period = 32.0
    u = (xx % period) / period * 4.0
    v = (yy % period) / period * 4.0
    phase = (np.floor(u) + np.floor(v)) % 4.0
    warp = (phase < 2.0).astype(np.float32)
    fu = (u % 1.0) * 2.0 - 1.0
    fv = (v % 1.0) * 2.0 - 1.0
    aw = np.clip(1.0 - 0.62 * (fu ** 2), 0.18, 1.0) * np.clip(1.0 - 0.18 * (fv ** 2), 0.70, 1.0)
    ae = np.clip(1.0 - 0.62 * (fv ** 2), 0.18, 1.0) * np.clip(1.0 - 0.18 * (fu ** 2), 0.70, 1.0)
    lum = warp * (0.12 + 0.19 * aw) + (1.0 - warp) * (0.04 + 0.08 * ae)
    seam = np.clip(np.exp(-((1.0 - np.abs(fu)) / 0.10) ** 2) + np.exp(-((1.0 - np.abs(fv)) / 0.10) ** 2), 0.0, 1.0)
    lum *= (1.0 - 0.58 * seam)
    rgb = np.zeros((sz, sz, 3), dtype=np.uint8)
    rgb[..., 0] = np.clip(lum * 0.92 * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 1] = np.clip(lum * 0.96 * 255.0, 0, 255).astype(np.uint8)
    rgb[..., 2] = np.clip(lum * 1.06 * 255.0, 0, 255).astype(np.uint8)
    tex["carbon"] = _save_tex(Image.fromarray(rgb, "RGB"), "bumper_carbon.jpg", "JPEG")

    # Fine intercooler extruded cooling tubes & vertical louvered turbulator fins (512x512 baseline JPEG)
    ic = Image.new("RGB", (512, 512), (154, 162, 172))
    dr = ImageDraw.Draw(ic)
    for y in range(0, 512, 5):
        dr.rectangle([0, y, 512, y + 1], fill=(208, 215, 226))
        dr.rectangle([0, y + 2, 512, y + 4], fill=(92, 99, 110))
    for x in range(0, 512, 4):
        dr.line([(x, 0), (x, 512)], fill=(130, 138, 149), width=1)
    for y in range(0, 512, 5):
        for x in range(0, 512, 8):
            dr.line([(x + 2, y + 2), (x + 2, y + 4)], fill=(68, 74, 84), width=1)
    tex["fmic"] = _save_tex(ic, "bumper_fmic_core.jpg", "JPEG")

    # 4. Red CFRP/webbing tow strap texture (256x64 PNG)
    st = Image.new("RGB", (256, 64), (195, 22, 20))
    dr = ImageDraw.Draw(st)
    for x in range(-64, 320, 24):
        dr.line([(x, 0), (x + 64, 64)], fill=(235, 45, 35), width=6)
        dr.line([(x + 10, 0), (x + 74, 64)], fill=(130, 10, 10), width=3)
    tex["strap"] = _save_tex(st, "bumper_tow_strap.png", "PNG")

    # 5. Safety/frosted fog lens texture (256x256 PNG)
    fl = Image.new("RGB", (256, 256), (215, 226, 240))
    dr = ImageDraw.Draw(fl)
    for r in range(24, 124, 14):
        dr.ellipse([128 - r, 128 - r, 128 + r, 128 + r], outline=(150, 170, 198), width=4)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        dr.line([(128, 128), (128 + 120 * math.cos(rad), 128 + 120 * math.sin(rad))], fill=(165, 182, 206), width=3)
    tex["fog_lens"] = _save_tex(fl, "bumper_fog_fluted.png", "PNG")
    return tex


def make_mat(name, base=(0.5, 0.5, 0.5, 1.0), metallic=0.0, roughness=0.4,
             emission=None, emission_strength=0.0, alpha=1.0, base_tex=None, coat=0.0):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = False
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = 0.05
    if base_tex is not None:
        img = bpy.data.images.load(base_tex, check_existing=True)
        img.pack()
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_bumper_materials(tex):
    # Paintable body paint (recolored by ExpVehicleRig / TuningKitRig!)
    m_paint = make_mat("body_paint", (0.88, 0.90, 0.92, 1.0), 0.08, 0.16, coat=0.85)
    # Matte black lower valance
    m_valance = make_mat("bumper_valance", (0.025, 0.027, 0.032, 1.0), 0.05, 0.62)
    # Satin gloss-black diffuser / trim
    m_gloss_black = make_mat("bumper_gloss_black", (0.015, 0.017, 0.020, 1.0), 0.12, 0.14, coat=0.75)
    # Chrome trim
    m_chrome = make_mat("bumper_chrome", (0.95, 0.96, 0.98, 1.0), 1.0, 0.06, coat=0.4)
    # Brushed aluminum (FMIC end tanks, tie rods, quick-release tabs, bash bar)
    m_alu = make_mat("bumper_aluminum", (0.82, 0.85, 0.89, 1.0), 0.94, 0.26)
    # Gloss honeycomb mesh grille
    m_grille = make_mat("bumper_grille", (1, 1, 1, 1), 0.10, 0.30, base_tex=tex["honeycomb"])
    # Carbon fiber
    m_carbon = make_mat("bumper_carbon", (1, 1, 1, 1), 0.18, 0.22, base_tex=tex["carbon"], coat=0.55)
    # Dark compartment interior backing (behind grilles / intercooler)
    m_cavity = make_mat("bumper_grille_cavity", (0.008, 0.009, 0.012, 1.0), 0.0, 0.88)
    # Fog light glass & chrome reflector
    m_fog_glass = make_mat("fog_glass", (1, 1, 1, 1), 0.05, 0.08, base_tex=tex["fog_lens"], emission=(0.85, 0.92, 1.0), emission_strength=0.65, coat=0.6)
    m_fog_reflector = make_mat("fog_reflector", (0.94, 0.96, 1.0, 1.0), 1.0, 0.08)
    m_fog_led = make_mat("fog_led_drl", (0.92, 0.97, 1.0, 1.0), 0.0, 0.15, emission=(0.95, 0.98, 1.0), emission_strength=2.6)
    m_amber = make_mat("bumper_indicator_amber", (0.95, 0.45, 0.04, 1.0), 0.0, 0.18, emission=(1.0, 0.42, 0.04), emission_strength=1.4)
    # Flush PDC sensor gasket (dark micro-rubber ring)
    m_pdc_rubber = make_mat("pdc_ring_rubber", (0.018, 0.019, 0.022, 1.0), 0.0, 0.78)
    # Silicone coupler hoses (dark blue / black)
    m_silicone = make_mat("intercooler_silicone_blue", (0.04, 0.16, 0.45, 1.0), 0.0, 0.42)
    # FMIC core
    m_fmic = make_mat("intercooler_core", (1, 1, 1, 1), 0.82, 0.34, base_tex=tex["fmic"])
    # Tow strap red
    m_strap = make_mat("tow_strap_red", (1, 1, 1, 1), 0.0, 0.70, base_tex=tex["strap"])
    # License plate pocket dark backing / plate
    m_plate_pocket = make_mat("bumper_plate_pocket", (0.018, 0.019, 0.022, 1.0), 0.05, 0.55)
    m_plate_white = make_mat("bumper_plate_holder", (0.90, 0.91, 0.93, 1.0), 0.05, 0.32)
    # Резиновый уплотнитель молдинга и хромированный/алюминиевый декор
    m_rub_strip = make_mat("bumper_rub_strip_rubber", (0.012, 0.013, 0.016, 1.0), 0.02, 0.85)
    m_slats = make_mat("bumper_intake_slats", (0.028, 0.030, 0.035, 1.0), 0.08, 0.40, coat=0.25)
    m_vent_iron = make_mat("bumper_vent_louver", (0.030, 0.033, 0.038, 1.0), 0.12, 0.34, coat=0.30)
    m_badge_red = make_mat("bumper_tow_strap_red", (0.72, 0.05, 0.04, 1.0), 0.0, 0.55)
    m_reflector_red = make_mat("bumper_reflector_red", (0.62, 0.025, 0.020, 1.0), 0.05, 0.22,
                               emission=(0.80, 0.035, 0.025), emission_strength=0.85, coat=0.5)
    return dict(
        rub_strip=m_rub_strip, slats=m_slats, vent_iron=m_vent_iron, badge_red=m_badge_red,
        reflector_red=m_reflector_red,
        paint=m_paint, valance=m_valance, gloss_black=m_gloss_black, chrome=m_chrome,
        alu=m_alu, grille=m_grille, carbon=m_carbon, cavity=m_cavity,
        fog_glass=m_fog_glass, fog_reflector=m_fog_reflector, fog_led=m_fog_led,
        amber=m_amber, pdc_rubber=m_pdc_rubber, silicone=m_silicone, fmic=m_fmic,
        strap=m_strap, plate_pocket=m_plate_pocket, plate_white=m_plate_white,
    )


# ============================================================================
# MESH PRIMITIVE HELPERS (HOLDER SPACE: glTF X, Y up, Z rear -> Blender X, -Z, Y)
# ============================================================================

def new_bm_with_uv():
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    return bm, uv


def add_grid_surface(bm, uv_layer, grid_pts, mat_idx=0, closed_u=False, flip_normal=False, uv_scale=(1.0, 1.0)):
    """grid_pts[iu][iv] in glTF holder space -> Blender (x, -z, y)."""
    nu = len(grid_pts)
    nv = len(grid_pts[0])
    verts = [[bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in grid_pts[iu]] for iu in range(nu)]
    u_lim = nu if closed_u else nu - 1
    for iu in range(u_lim):
        iu2 = (iu + 1) % nu
        for iv in range(nv - 1):
            v00, v01 = verts[iu][iv], verts[iu][iv + 1]
            v10, v11 = verts[iu2][iv], verts[iu2][iv + 1]
            quad = (v00, v10, v11, v01) if not flip_normal else (v00, v01, v11, v10)
            f = bm.faces.new(quad)
            f.material_index = mat_idx
            u0 = iu / max(u_lim, 1) * uv_scale[0]
            u1 = (iu + 1) / max(u_lim, 1) * uv_scale[0]
            v0 = iv / max(nv - 1, 1) * uv_scale[1]
            v1 = (iv + 1) / max(nv - 1, 1) * uv_scale[1]
            uvs = ((u0, v0), (u1, v0), (u1, v1), (u0, v1)) if not flip_normal else ((u0, v0), (u0, v1), (u1, v1), (u1, v0))
            for lp, uvc in zip(f.loops, uvs):
                lp[uv_layer].uv = uvc
    return verts


def add_solid_ribbon(bm, uv_layer, pts_list, thickness=0.004, out_sign=-1.0, mat_idx=0, height=0.006):
    """Thick closed 3D bar along a 1D curve of glTF points (x, y, z).
    out_sign = -1 for front (-Z), +1 for rear (+Z).
    Creates a real 4-sided closed extruded bar (radial thickness x vertical height) with unique verts per corner.
    """
    n = len(pts_list)
    if n < 2:
        return
    # Build 4 longitudinal rails: (out_back_top, out_front_top, out_front_bot, out_back_bot)
    rails = [[], [], [], []]
    for i, p in enumerate(pts_list):
        p_prev = pts_list[max(0, i - 1)]
        p_next = pts_list[min(n - 1, i + 1)]
        tx, tz = p_next[0] - p_prev[0], p_next[2] - p_prev[2]
        L = math.hypot(tx, tz)
        if L < 1e-4 or abs(tx) < 0.15 * L:
            nx, nz = 0.0, out_sign
        else:
            nx, nz = -tz / L, tx / L
            if nz * out_sign < 0:
                nx, nz = -nx, -nz
            if abs(nz) < 0.25:
                nx, nz = 0.0, out_sign
        hh = height * 0.5
        # 4 unique corner points in glTF holder space: (x, y, z)
        corners = [
            (p[0], p[1] + hh, p[2]),
            (p[0] + nx * thickness, p[1] + hh, p[2] + nz * thickness),
            (p[0] + nx * thickness, p[1] - hh, p[2] + nz * thickness),
            (p[0], p[1] - hh, p[2]),
        ]
        # Convert to Blender (x, -z, y)
        for r in range(4):
            c = corners[r]
            rails[r].append(bm.verts.new(Vector((c[0], -c[2], c[1]))))
    for i in range(n - 1):
        # 4 side quads + end caps
        for r in range(4):
            r2 = (r + 1) % 4
            a0, b0 = rails[r][i], rails[r2][i]
            a1, b1 = rails[r][i + 1], rails[r2][i + 1]
            try:
                f = bm.faces.new((a0, a1, b1, b0))
                f.material_index = mat_idx
                for lp in f.loops:
                    lp[uv_layer].uv = ((i / max(n - 1, 1)) * 2.0, r * 0.25)
            except ValueError:
                pass
    # End caps
    for idx_end, flip in [(0, False), (n - 1, True)]:
        vs = [rails[r][idx_end] for r in range(4)]
        try:
            f = bm.faces.new(vs[::-1] if flip else vs)
            f.material_index = mat_idx
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
        except ValueError:
            pass


def add_box_holder(bm, uv_layer, cx, cy, cz, sx, sy, sz, mat_idx=0, rot_y=0.0, rot_x=0.0, bevel=0.0):
    """Add a box in holder space (center cx,cy,cz; full sizes sx,sy,sz) -> Blender coords."""
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.scale(sub, vec=Vector((sx, -sz, sy)), verts=sub.verts)
    if bevel > 0.0:
        edges = [e for e in sub.edges if e.calc_length() > bevel * 2.2]
        if edges:
            bmesh.ops.bevel(sub, geom=edges, offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    if rot_x != 0.0:
        bmesh.ops.rotate(sub, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_x, 3, "X"), verts=sub.verts)
    if rot_y != 0.0:
        # Yaw around vertical (Blender Z = glTF Y up): rot_y = atan2(dz_gltf, dx_gltf) along shell tangent
        bmesh.ops.rotate(sub, cent=(0, 0, 0), matrix=Matrix.Rotation(-rot_y, 3, "Z"), verts=sub.verts)
    bmesh.ops.translate(sub, vec=Vector((cx, -cz, cy)), verts=sub.verts)
    vmap = {}
    for v in sub.verts:
        vmap[v] = bm.verts.new(v.co)
    for f in sub.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
        for lp in nf.loops:
            lp[uv_layer].uv = ((lp.vert.co.x + lp.vert.co.z * 0.25), lp.vert.co.z)
    sub.free()


def add_cylinder_between(bm, uv_layer, p0, p1, r0, r1=None, segs=16, mat_idx=0, cap_ends=True):
    """3D cylinder/tube between two holder-space points (x, y, z)."""
    if r1 is None:
        r1 = r0
    v0 = Vector((p0[0], -p0[2], p0[1]))
    v1 = Vector((p1[0], -p1[2], p1[1]))
    axis = v1 - v0
    L = axis.length
    if L < 1e-6:
        return
    sub = bmesh.new()
    bmesh.ops.create_cone(sub, cap_ends=cap_ends, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=L)
    # align +Z of cone with axis
    q = Vector((0, 0, 1)).rotation_difference(axis.normalized())
    bmesh.ops.rotate(sub, cent=(0, 0, 0), matrix=q.to_matrix(), verts=sub.verts)
    bmesh.ops.translate(sub, vec=(v0 + v1) * 0.5, verts=sub.verts)
    vmap = {v: bm.verts.new(v.co) for v in sub.verts}
    for f in sub.faces:
        nf = bm.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_idx
        for lp in nf.loops:
            lp[uv_layer].uv = (0.5, 0.5)
    sub.free()


def add_flush_pdc_sensor(bm, uv_layer, x, y, z_surf, n_dir, mat_rubber, mat_paint,
                         r_outer=0.0122, r_inner=0.0088, depth=0.007, is_front=False, mat_chrome=None):
    """Детализированный OEM PDC-датчик: чёрное резиновое кольцо-уплотнитель, тонкий внешний ободок-фаска,
    металлическое кольцо датчика и окрашенный в цвет кузова утопленный колпачок."""
    nx, ny, nz = n_dir
    up = Vector((0.0, 1.0, 0.0))
    n_v = Vector((nx, -nz, ny)).normalized()
    right = up.cross(n_v)
    if right.length < 1e-5:
        right = Vector((1, 0, 0))
    else:
        right.normalize()
    up_o = n_v.cross(right).normalized()
    c_bl = Vector((x, -z_surf, y))

    segs = 32

    def ring_verts(rad, d_out):
        res = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            p = c_bl + right * (rad * math.cos(a)) + up_o * (rad * math.sin(a)) + n_v * d_out
            res.append(bm.verts.new(p))
        return res

    # Утопленное посадочное кольцо / влагозащитный гasket датчика
    g_back = ring_verts(r_outer, -depth * 0.8)
    g_mid_o = ring_verts(r_outer, 0.0004)
    g_step = ring_verts(r_outer - 0.0020, 0.0013)
    g_inner = ring_verts(r_inner + 0.0008, 0.0009)
    # Внутренний металлический ободок датчика (клеевой/хромированный кант)
    g_bezel = ring_verts(r_inner + 0.0012, 0.0016)
    g_inner_back = ring_verts(r_inner, -depth * 0.8)
    # Утопленный в центре окрашенный в цвет кузова колпачок с мягкой линзой
    g_cap_face = ring_verts(r_inner - 0.0009, 0.0011)
    g_cap_mid = ring_verts(r_inner * 0.78, 0.0018)
    g_cap_top = ring_verts(r_inner * 0.52, 0.0019)

    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((g_back[k], g_back[kn], g_mid_o[kn], g_mid_o[k])); f.material_index = mat_rubber
        f = bm.faces.new((g_mid_o[k], g_mid_o[kn], g_step[kn], g_step[k])); f.material_index = mat_rubber
        f = bm.faces.new((g_step[k], g_step[kn], g_inner[kn], g_inner[k])); f.material_index = mat_rubber
        f = bm.faces.new((g_inner[k], g_inner[kn], g_inner_back[kn], g_inner_back[k])); f.material_index = mat_rubber
        m_ring = mat_chrome if mat_chrome is not None else mat_paint
        f = bm.faces.new((g_inner_back[k], g_inner_back[kn], g_bezel[kn], g_bezel[k])); f.material_index = m_ring
        f = bm.faces.new((g_bezel[k], g_bezel[kn], g_cap_face[kn], g_cap_face[k])); f.material_index = mat_paint
        f = bm.faces.new((g_cap_face[k], g_cap_face[kn], g_cap_mid[kn], g_cap_mid[k])); f.material_index = mat_paint
        f = bm.faces.new((g_cap_mid[k], g_cap_mid[kn], g_cap_top[kn], g_cap_top[k])); f.material_index = mat_paint
    f_top = bm.faces.new(g_cap_top); f_top.material_index = mat_paint


def add_round_fog_lamp(bm, uv_layer, cx, cy, cz, side=1.0, mat_bezel=0, mat_refl=1, mat_glass=2, mat_bulb=3,
                       r_out=0.049, r_in=0.036, back_d=-0.028, lip_d=0.0035):
    """Deeply recessed circular OEM fog lamp housing with chrome bowl, bulb core, and clear fluted lens."""
    segs = 28
    yaw = side * 0.16
    c_bl = Vector((cx, -cz, cy))
    out_b = Vector((math.sin(yaw), math.cos(yaw), 0.0))
    right_b = Vector((math.cos(yaw), -math.sin(yaw), 0.0))
    up_b = Vector((0.0, 0.0, 1.0))

    def ring(rad, d):
        return [bm.verts.new(c_bl + right_b * (rad * math.cos(2 * math.pi * k / segs))
                             + up_b * (rad * math.sin(2 * math.pi * k / segs)) + out_b * d)
                for k in range(segs)]

    # Bezel outer sleeve + lip + inner barrel
    r_back = ring(r_out + 0.004, back_d)
    r_lip_o = ring(r_out + 0.002, lip_d)
    r_lip_i = ring(r_in + 0.003, lip_d + 0.001)
    r_inner = ring(r_in, -0.020)
    for k in range(segs):
        kn = (k + 1) % segs
        for (a, b, mi) in [(r_lip_o, r_lip_i, mat_bezel), (r_lip_i, r_inner, mat_bezel), (r_back, r_lip_o, mat_bezel)]:
            f = bm.faces.new((a[k], a[kn], b[kn], b[k])); f.material_index = mi

    # Chrome parabolic reflector bowl (depth -0.022 -> -0.006)
    r_bowl_back = ring(r_in * 0.30, -0.021)
    r_bowl_mid = ring(r_in * 0.72, -0.012)
    r_bowl_rim = ring(r_in - 0.001, -0.004)
    for k in range(segs):
        kn = (k + 1) % segs
        for (a, b) in [(r_bowl_back, r_bowl_mid), (r_bowl_mid, r_bowl_rim)]:
            f = bm.faces.new((a[k], a[kn], b[kn], b[k])); f.material_index = mat_refl
    f_cap = bm.faces.new(r_bowl_back[::-1]); f_cap.material_index = mat_refl

    # Central bulb / H8 capsule
    r_bulb_b = ring(0.011, -0.018)
    r_bulb_f = ring(0.009, -0.008)
    f_b = bm.faces.new(r_bulb_f); f_b.material_index = mat_bulb
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((r_bulb_b[k], r_bulb_b[kn], r_bulb_f[kn], r_bulb_f[k])); f.material_index = mat_bulb

    # Clear fluted glass lens (domed slightly forward, centered at d=-0.002..+0.002)
    r_gl_out = ring(r_in + 0.001, lip_d - 0.004)
    r_gl_ring = ring(r_in * 0.65, lip_d - 0.001)
    r_gl_center = ring(0.010, lip_d + 0.0005)
    for k in range(segs):
        kn = (k + 1) % segs
        f = bm.faces.new((r_gl_out[k], r_gl_out[kn], r_gl_ring[kn], r_gl_ring[k])); f.material_index = mat_glass
        f = bm.faces.new((r_gl_ring[k], r_gl_ring[kn], r_gl_center[kn], r_gl_center[k])); f.material_index = mat_glass
    f_gc = bm.faces.new(r_gl_center); f_gc.material_index = mat_glass


def assign_uvs_planar_holder(bm, uv_layer, mlist=None):
    for f in bm.faces:
        mname = ""
        if mlist is not None and f.material_index < len(mlist) and mlist[f.material_index] is not None:
            mname = mlist[f.material_index].name
        for lp in f.loops:
            co = lp.vert.co  # Blender (x, -z_gltf, y_gltf)
            if mname == "intercooler_core":
                lp[uv_layer].uv = (co.x * 1.4, co.z * 2.4)
            elif mname == "bumper_carbon":
                lp[uv_layer].uv = (co.x * 1.5 + co.y * 0.35, co.z * 1.5)
            else:
                lp[uv_layer].uv = (co.x * 0.9 + co.y * 0.25, co.z * 0.9)


def finalize_obj(name, bm, mats_list, smooth=True, angle_deg=42.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth and len(bm.edges):
        bm.edges.ensure_lookup_table()
        sharp = []
        for e in bm.edges:
            if len(e.link_faces) == 2:
                try:
                    ang = e.calc_face_angle(0.0)
                except Exception:
                    ang = 0.0
                if ang > math.radians(angle_deg):
                    sharp.append(e)
        if sharp:
            bmesh.ops.split_edges(bm, edges=sharp)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me)
    bm.free()
    for m in mats_list:
        me.materials.append(m)
    if smooth and len(me.polygons):
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export_bumper_glb(root_obj, children, filepath):
    # Join all into one multi-material mesh under root? Keep named sub-objects OR a clean root with named parts!
    # Keeping child meshes grouped under root Bumper_Front_Root / Bumper_Rear_Root preserves clean node names but still very compact.
    bpy.ops.object.select_all(action="DESELECT")
    for ch in [root_obj] + children:
        ch.hide_viewport = False
        ch.hide_render = False
        ch.select_set(True)
    bpy.context.view_layer.objects.active = root_obj
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
        export_yup=True,
    )
    data = open(filepath, "rb").read()
    size_kib = len(data) / 1024.0
    jlen = struct.unpack_from("<I", data, 12)[0]
    jbytes = data[20:20 + jlen]
    j = json.loads(jbytes.decode("utf-8"))
    cyr = bool(re.search(r"[\u0400-\u04FF]", jbytes.decode("utf-8", errors="ignore")))
    draco = any("draco" in e.lower() for e in (j.get("extensionsUsed", []) + j.get("extensionsRequired", [])))
    webp = any("webp" in e.lower() for e in (j.get("extensionsUsed", []) + j.get("extensionsRequired", [])))
    print(f"[BUMPER] {os.path.basename(filepath):36s} {size_kib:6.1f} KiB | nodes={len(j.get('nodes',[]))} "
          f"mats={len(j.get('materials',[]))} imgs={len(j.get('images',[]))} | WebP={webp} Draco={draco} Cyr={cyr}")
    import shutil
    dep = os.path.join(DEPLOY_DIR, os.path.basename(filepath))
    if os.path.abspath(filepath) != os.path.abspath(dep):
        shutil.copyfile(filepath, dep)
        print(f"[DEPLOY] {dep}")
    return j


def cleanup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ============================================================================
# COMMON BUMPER SUB-ASSEMBLIES
# ============================================================================

def add_loft_rect_along_x(bm, uv_layer, xs, ybot_fn, ytop_fn, zf_fn, zb_fn, mat_idx):
    """Closed curved bar lofted along X (ring of 4 verts: front-bot, front-top, back-top, back-bot)."""
    n = len(xs)
    if n < 2:
        return
    rings = []
    for x in xs:
        yb, yt = ybot_fn(x), ytop_fn(x)
        zf, zb = zf_fn(x, 0.5 * (yb + yt)), zb_fn(x, 0.5 * (yb + yt))
        vs = [
            bm.verts.new(Vector((x, -zf, yb))),
            bm.verts.new(Vector((x, -zf, yt))),
            bm.verts.new(Vector((x, -zb, yt))),
            bm.verts.new(Vector((x, -zb, yb))),
        ]
        rings.append(vs)
    for i in range(n - 1):
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
            f.material_index = mat_idx
    f0 = bm.faces.new(rings[0][::-1]); f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1]); f1.material_index = mat_idx


def add_loft_rect_along_y(bm, uv_layer, ys, xleft_fn, xright_fn, zf_fn, zb_fn, mat_idx):
    """Closed curved vertical bar lofted along Y (ring of 4 verts: front-left, front-right, back-right, back-left)."""
    n = len(ys)
    if n < 2:
        return
    rings = []
    for y in ys:
        xl, xr = xleft_fn(y), xright_fn(y)
        zf, zb = zf_fn(0.5 * (xl + xr), y), zb_fn(0.5 * (xl + xr), y)
        vs = [
            bm.verts.new(Vector((xl, -zf, y))),
            bm.verts.new(Vector((xr, -zf, y))),
            bm.verts.new(Vector((xr, -zb, y))),
            bm.verts.new(Vector((xl, -zb, y))),
        ]
        rings.append(vs)
    for i in range(n - 1):
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
            f.material_index = mat_idx
    f0 = bm.faces.new(rings[0][::-1]); f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1]); f1.material_index = mat_idx


def add_pdc_sensors_on_shell(bm, uv, xs, ys, is_front, pdc_slots, surf=None, r_outer=0.0122, r_inner=0.0088):
    """4 чётких flush PDC-датчика с резиновым кольцом и посадочным ободком, точно по оболочке (BVH)."""
    if surf is None:
        surf = make_shell_surface_fn(bm, is_front=is_front)
    mat_chrome = pdc_slots[2] if len(pdc_slots) > 2 else None
    for x, y in zip(xs, ys):
        z_surf, n_dir = surf(x, y)
        add_flush_pdc_sensor(bm, uv, x, y, z_surf, n_dir,
                             mat_rubber=pdc_slots[0], mat_paint=pdc_slots[1],
                             r_outer=r_outer, r_inner=r_inner, depth=0.007, is_front=is_front,
                             mat_chrome=mat_chrome)


def add_front_plate_pocket(bm, uv, surf_fn, y_center=0.446, w=0.520, h=0.094, o_off=0.0042,
                           mat_pocket=8, mat_holder=9, mat_tow=0):
    """Clean molded recessed license plate pocket + subtle euro plate holder collar + flush body-colored tow-eye cover."""
    # Molded recessed dark pocket backing (front faces -Z: recessed inward = +Z)
    grid_p = []
    for iu in range(11):
        u = -1.0 + 2.0 * iu / 10.0
        x = u * (w * 0.50)
        col = []
        for iv in range(4):
            vv = iv / 3.0
            y = (y_center - h * 0.52) + vv * (h * 1.04)
            z, _ = surf_fn(x, y)
            # Front faces -Z: pocket backing sits slightly proud (z - o_off) as molded dark plate backing
            col.append((x, y, z - o_off))
        grid_p.append(col)
    add_grid_surface(bm, uv, grid_p, mat_idx=mat_pocket, flip_normal=False)

    # Subtle euro plate holder 3D collar frame (thin raised border proud of pocket backing)
    def snap_out(x, y, out_m):
        z, _ = surf_fn(x, y)
        return (x, y, z - out_m)

    for dy in (-h * 0.52, h * 0.52):
        pts = [snap_out(-w * 0.50 + w * iu / 10.0, y_center + dy, o_off + 0.0020) for iu in range(11)]
        add_solid_ribbon(bm, uv, pts, thickness=0.0032, out_sign=-1.0, mat_idx=mat_holder, height=0.008)
    for sx in (-1.0, 1.0):
        pts = [snap_out(sx * w * 0.50, y_center + (-0.52 + 1.04 * iv / 5.0) * h, o_off + 0.0020) for iv in range(6)]
        add_solid_ribbon(bm, uv, pts, thickness=0.0032, out_sign=-1.0, mat_idx=mat_holder, height=0.008)

    # Flush body-colored tow-eye cover panel on left side of nose (x=-0.355, y=0.512)
    tx, ty = -0.355, 0.512
    tz, tn = surf_fn(tx, ty)
    add_box_holder(bm, uv, tx, ty, tz - 0.0012, 0.058, 0.044, 0.005, mat_idx=mat_tow, bevel=0.0025)
    # Fine dark seam outline around tow cover
    for sy in (-0.0225, 0.0225):
        pts = [snap_out(tx - 0.029 + 0.058 * i / 4.0, ty + sy, 0.0036) for i in range(5)]
        add_solid_ribbon(bm, uv, pts, thickness=0.0014, out_sign=-1.0, mat_idx=mat_pocket, height=0.0020)
    for sx in (-0.029, 0.029):
        pts = [snap_out(tx + sx, ty - 0.0225 + 0.045 * i / 3.0, 0.0036) for i in range(4)]
        add_solid_ribbon(bm, uv, pts, thickness=0.0014, out_sign=-1.0, mat_idx=mat_pocket, height=0.0020)


def add_smooth_tube_along_points(bm, uv_layer, pts, radius, segs=16, mat_idx=0, cap_ends=True):
    """Continuous welded swept tube along polyline (glTF holder-space points) with shared rings & smooth normals."""
    n = len(pts)
    if n < 2:
        return
    P = [Vector((p[0], -p[2], p[1])) for p in pts]  # Blender coords
    # Tangents
    tangents = []
    for i in range(n):
        if i == 0:
            t = P[1] - P[0]
        elif i == n - 1:
            t = P[-1] - P[-2]
        else:
            t1 = (P[i] - P[i - 1])
            t2 = (P[i + 1] - P[i])
            if t1.length > 1e-7:
                t1.normalize()
            if t2.length > 1e-7:
                t2.normalize()
            t = t1 + t2
            if t.length < 1e-7:
                t = t2
        if t.length < 1e-7:
            t = Vector((0.0, 1.0, 0.0))
        tangents.append(t.normalized())
    # Parallel transport frame
    t0 = tangents[0]
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = t0.cross(ref)
    if u.length < 1e-7:
        u = Vector((1.0, 0.0, 0.0))
    u.normalize()
    v = t0.cross(u).normalized()
    rings = []
    for i in range(n):
        if i > 0:
            # project previous u onto plane perpendicular to tangent[i]
            u = u - tangents[i] * u.dot(tangents[i])
            if u.length < 1e-7:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tangents[i].z) < 0.9 else Vector((1.0, 0.0, 0.0))
                u = tangents[i].cross(ref)
            u.normalize()
            v = tangents[i].cross(u).normalized()
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            p = P[i] + (u * math.cos(a) + v * math.sin(a)) * radius
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
            f.material_index = mat_idx
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
    if cap_ends:
        f0 = bm.faces.new(rings[0][::-1])
        f0.material_index = mat_idx
        for lp in f0.loops:
            lp[uv_layer].uv = (0.5, 0.5)
        f1 = bm.faces.new(rings[-1])
        f1.material_index = mat_idx
        for lp in f1.loops:
            lp[uv_layer].uv = (0.5, 0.5)


def add_curved_slab_x(bm, uv_layer, xs, y0, y1, zf_fn, zb_fn, mat_front, mat_side, mat_back=None, ny=2):
    """Closed curved slab spanning xs (list of x) and y0..y1, front face z=zf_fn(x,y), back face z=zb_fn(x,y) (front bumper -Z)."""
    if mat_back is None:
        mat_back = mat_side
    nx = len(xs)
    F = []
    B = []
    for x in xs:
        col_f, col_b = [], []
        for j in range(ny):
            y = y0 + (y1 - y0) * j / (ny - 1)
            col_f.append(bm.verts.new(Vector((x, -zf_fn(x, y), y))))
            col_b.append(bm.verts.new(Vector((x, -zb_fn(x, y), y))))
        F.append(col_f)
        B.append(col_b)
    # front faces (facing -Z): order giving outward normal -Z in Blender +Y? recalc_face_normals fixes closed volumes
    for i in range(nx - 1):
        for j in range(ny - 1):
            f = bm.faces.new((F[i][j], F[i + 1][j], F[i + 1][j + 1], F[i][j + 1]))
            f.material_index = mat_front
            f2 = bm.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))
            f2.material_index = mat_back
    # perimeter strips
    for i in range(nx - 1):
        # bottom j=0
        f = bm.faces.new((F[i][0], B[i][0], B[i + 1][0], F[i + 1][0])); f.material_index = mat_side
        # top j=ny-1
        j = ny - 1
        f = bm.faces.new((F[i][j], F[i + 1][j], B[i + 1][j], B[i][j])); f.material_index = mat_side
    for j in range(ny - 1):
        # left i=0
        f = bm.faces.new((F[0][j], F[0][j + 1], B[0][j + 1], B[0][j])); f.material_index = mat_side
        # right i=nx-1
        i = nx - 1
        f = bm.faces.new((F[i][j], B[i][j], B[i][j + 1], F[i][j + 1])); f.material_index = mat_side


def add_fin_plate(bm, uv_layer, fx, profile_pts, thickness, mat_idx=0):
    """Thin 3D swept vertical fin plate at constant x with profile points [(y_gltf, z_gltf), ...]."""
    x0 = fx - thickness * 0.5
    x1 = fx + thickness * 0.5
    vs0 = [bm.verts.new(Vector((x0, -p[1], p[0]))) for p in profile_pts]
    vs1 = [bm.verts.new(Vector((x1, -p[1], p[0]))) for p in profile_pts]
    f0 = bm.faces.new(vs0); f0.material_index = mat_idx
    f1 = bm.faces.new(vs1[::-1]); f1.material_index = mat_idx
    n = len(profile_pts)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((vs0[i], vs0[j], vs1[j], vs1[i]))
        f.material_index = mat_idx


def add_oriented_box_tab(bm, uv_layer, p_surf, tangent_g, outward_g, sx, sy, sz, mat_idx, out_offset=0.0, bevel=0.002):
    """Compact 3D tab/plate aligned to shell tangent yaw and offset along unit outward_g (glTF XZ)."""
    rot_y = math.atan2(tangent_g[1], tangent_g[0])
    cx = p_surf[0] + outward_g[0] * out_offset
    cy = p_surf[1]
    cz = p_surf[2] + outward_g[1] * out_offset
    add_box_holder(bm, uv_layer, cx, cy, cz, sx, sy, sz, mat_idx=mat_idx, rot_y=rot_y, bevel=bevel)


# ============================================================================
# 1. OEM HIGHLINE STOCK FRONT & REAR BUMPERS
# ============================================================================

def add_vertical_grille_rib(bm, uv_layer, xc, ys, z_surface_fn, width=0.0055, depth=0.0065, mat_idx=0):
    """Настоящее объёмное вертикальное ребро решётки: вдоль Y, ширина width по X, глубина depth по Z.
    z_surface_fn(y) возвращает переднюю плоскость (outward = -Z_gltf); задняя стенка zf + depth."""
    rings = []
    for y in ys:
        zf = z_surface_fn(y)
        zb = zf + depth
        xl, xr = xc - width * 0.5, xc + width * 0.5
        # glTF (x, y, z_gltf) -> Blender (x, -z_gltf, y)
        vs = [
            bm.verts.new(Vector((xl, -zf, y))),
            bm.verts.new(Vector((xr, -zf, y))),
            bm.verts.new(Vector((xr, -zb, y))),
            bm.verts.new(Vector((xl, -zb, y))),
        ]
        rings.append(vs)
    for i in range(len(rings) - 1):
        for k in range(4):
            kn = (k + 1) % 4
            f = bm.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][kn], rings[i][kn]))
            f.material_index = mat_idx
            for lp in f.loops:
                lp[uv_layer].uv = (0.5, 0.5)
    f0 = bm.faces.new(rings[0][::-1]); f0.material_index = mat_idx
    f1 = bm.faces.new(rings[-1]); f1.material_index = mat_idx
    for f in (f0, f1):
        for lp in f.loops:
            lp[uv_layer].uv = (0.5, 0.5)


def _add_stock_rub_strip_and_plate_features(bm, uv, mats, mlist):
    """Дополнительная детализация OEM-бамперов Passat B5.5:
    - выразительная чёрная молдинговая полоса (rub-strip) с хромированной вставкой по бокам и кантом;
    - объёмные горизонтальные ламели в нижних воздухозаборниках;
    - аккуратная окантовка номерного кармана, буксировочная заглушка с фаской;
    - дефлекторы боковых воздховодов на углах.
    Возвращает индексы материалов, не создавая дубликатов слотов."""
    def mat_idx(name):
        for i, m in enumerate(mlist):
            if m and m.name == name:
                return i
        m = mats.get("rub_strip") if name == "bumper_rub_strip_rubber" else None
        if m is None:
            m = bpy.data.materials.get(name)
        if m is None:
            return 0
        mlist.append(m)
        return len(mlist) - 1

    idx_paint = mat_idx("body_paint")
    idx_rub = mat_idx("bumper_rub_strip_rubber")
    idx_chr = mat_idx("bumper_chrome")
    idx_cav = mat_idx("bumper_grille_cavity")
    idx_val = mat_idx("bumper_valance")
    idx_gl = mat_idx("bumper_gloss_black")
    idx_slat = mat_idx("bumper_intake_slats")
    idx_vent = mat_idx("bumper_vent_louver")

    # --- 1) Тонкая вертикальная сетка-перегородки перед штатными горизонтальными ламелями ---
    # Передняя плоскость горизонтальных ламелей: z = snap + 0.034*k - 0.024 (толщина ~0.030).
    # Вертикальные рёбра ставим на 2 мм впереди ламелей, образуя аккуратную 3D-решётку в нижних проёмах.
    def front_shell_off(x, y):
        return 0.034 * _smoothstep(0.722, 0.686, abs(x))

    # Центральный и внутренние боковые проёмы (|x| <= 0.480): 5 вертикальных рёбер
    for xv in (-0.220, -0.110, 0.0, 0.110, 0.220):
        ys = [0.268, 0.284, 0.300, 0.316, 0.332, 0.344]
        def _zfn(yy, xc=xv):
            return snap_front_surface_z(xc, yy, side=(1 if xc >= 0 else -1)) + front_shell_off(xc, yy) - 0.0292
        add_vertical_grille_rib(bm, uv, xv, ys, _zfn, width=0.0062, depth=0.0110, mat_idx=idx_gl)
    # Внутренние боковые секции (|x| 0.346..0.484): по 2 ребра
    for side in (-1.0, 1.0):
        for xv0 in (0.374, 0.456):
            xs = side * xv0
            ys = [0.270, 0.286, 0.304, 0.322, 0.340]
            def _zfn(yy, xc=xs, sd=side):
                return snap_front_surface_z(xc, yy, side=sd) + front_shell_off(xc, yy) - 0.0286
            add_vertical_grille_rib(bm, uv, xs, ys, _zfn, width=0.0056, depth=0.0105, mat_idx=idx_slat)
    # Внешние угловые секции за туманками (|x| 0.608..0.640): по 1 ребру
    for side in (-1.0, 1.0):
        xs = side * 0.624
        ys = [0.268, 0.286, 0.304, 0.322, 0.340]
        def _zfn(yy, xc=xs, sd=side):
            return snap_front_surface_z(xc, yy, side=sd) + front_shell_off(xc, yy) - 0.0280
        add_vertical_grille_rib(bm, uv, xs, ys, _zfn, width=0.0050, depth=0.0100, mat_idx=idx_slat)
    # Плотная тёмная сетка-подложка в глубине центрального проёма (за ламелями, чуть впереди кавити)
    for xg in (-0.272, -0.136, 0.0, 0.136, 0.272):
        ys = [0.270, 0.296, 0.322, 0.342]
        def _zfn(yy, xc=xg):
            return snap_front_surface_z(xc, yy, side=(1 if xc >= 0 else -1)) + front_shell_off(xc, yy) - 0.0220
        add_vertical_grille_rib(bm, uv, xg, ys, _zfn, width=0.0042, depth=0.0060, mat_idx=idx_rub)

    # --- 2) Небольшие вертикальные направляющие-дефлекторы в нижнем наружном углу ---
    for side in (-1.0, 1.0):
        for k in range(2):
            y0 = 0.372 + k * 0.022
            pts2 = []
            for i in range(7):
                s = side * (0.845 + 0.095 * i / 6.0)
                x, z, y = front_pt(s, y0)
                pts2.append((x, y, z - 0.005))
            add_solid_ribbon(bm, uv, pts2, thickness=0.006, out_sign=-1.0, mat_idx=idx_vent, height=0.0065)



def _add_stock_rear_details(bm, uv, mats, mlist):
    """Детализация заднего OEM-бампера: молдинг, хромированная планка, диффузорная накладка, рамка номера,
    диффузорные рёбра и патрубки выхлопа в нише бампера."""
    def mat_idx(name):
        for i, m in enumerate(mlist):
            if m and m.name == name:
                return i
        m = mats.get("rub_strip") if name == "bumper_rub_strip_rubber" else None
        if m is None:
            m = bpy.data.materials.get(name)
        if m is None:
            return 0
        mlist.append(m)
        return len(mlist) - 1
    idx_paint = mat_idx("body_paint")
    idx_rub = mat_idx("bumper_rub_strip_rubber")
    idx_chr = mat_idx("bumper_chrome")
    idx_val = mat_idx("bumper_valance")
    idx_cav = mat_idx("bumper_grille_cavity")
    idx_gl = mat_idx("bumper_gloss_black")

    def rear_shell_z(xx, yy):
        """Фактическая поверхность задней оболочки с учётом выпуклости молдинга (y 0.452..0.495)
        и выборки под номерной знак (y>=0.538, |x|<0.28)."""
        zz = snap_rear_surface_z(xx, yy, side=(1 if xx >= 0 else -1))
        if 0.452 <= yy <= 0.495:
            zz += 0.010 * math.sin((yy - 0.452) / 0.043 * math.pi)
        if yy >= 0.538:
            zz -= 0.010 * _smoothstep(0.28, 0.22, abs(xx))
        return zz

    # 1) Рельефная чёрная молдинговая полоса (rub-strip) точно по выпуклости бампера
    #    (y 0.4485..0.4695, ниже датчиков PDC с центром 0.489) + уплотнитель по шву нижней юбки
    for side in (-1.0, 1.0):
        pts = []
        for i in range(17):
            u = i / 16.0
            s = side * (0.055 + 0.89 * u)
            xx, _, _ = rear_pt(s, 0.459)
            zz = rear_shell_z(xx, 0.459) + 0.0010
            pts.append((xx, 0.459, zz))
        add_solid_ribbon(bm, uv, pts, thickness=0.0026, out_sign=1.0, mat_idx=idx_rub, height=0.021)
        # тонкая нижняя окантовка молдинга (скрывает стык с краской)
        pts_lip = []
        for i in range(17):
            u = i / 16.0
            s = side * (0.055 + 0.89 * u)
            xx, _, _ = rear_pt(s, 0.446)
            zz = rear_shell_z(xx, 0.446) + 0.0008
            pts_lip.append((xx, 0.446, zz))
        add_solid_ribbon(bm, uv, pts_lip, thickness=0.0018, out_sign=1.0, mat_idx=idx_gl, height=0.0045)
        pts0 = []
        for i in range(20):
            s = side * (0.06 + 0.88 * i / 19.0)
            x, z, y = rear_pt(s, 0.326)
            pts0.append((x, y, z + 0.0030))
        add_solid_ribbon(bm, uv, pts0, thickness=0.0045, out_sign=1.0, mat_idx=idx_rub, height=0.008)

    # 2) Центральный диффузорный кант в нижней юбке (y=0.262..0.304, x -0.335..+0.345 — вне ниши выхлопа)
    for yk in (0.266, 0.292):
        pts = []
        for i in range(15):
            xx = -0.335 + 0.680 * i / 14.0
            zz = snap_rear_surface_z(xx, yk, side=(1 if xx >= 0 else -1))
            pts.append((xx, yk, zz + 0.0040))
        add_solid_ribbon(bm, uv, pts, thickness=0.0045, out_sign=1.0, mat_idx=idx_gl, height=0.0070)
    for xf in (-0.30, -0.15, 0.0, 0.15, 0.30):
        pts = []
        for yy in (0.224, 0.250, 0.278, 0.302):
            zz = snap_rear_surface_z(xf, yy, side=(1 if xf >= 0 else -1))
            pts.append((xf, yy, zz + 0.0045))
        add_solid_ribbon(bm, uv, pts, thickness=0.0045, out_sign=1.0, mat_idx=idx_gl, height=0.0065)

    # 3) Два выхлопных патрубка в левой нише (x -0.530 и -0.460; y=0.258) — утоплены в нишу бампера
    for ex in (-0.530, -0.460):
        ez = snap_rear_surface_z(ex, 0.258, side=-1)
        add_cylinder_between(bm, uv, (ex, 0.258, ez - 0.044), (ex, 0.258, ez - 0.008),
                             r0=0.031, r1=0.033, segs=20, mat_idx=idx_chr, cap_ends=False)
        add_cylinder_between(bm, uv, (ex, 0.258, ez - 0.027), (ex, 0.258, ez - 0.025),
                             r0=0.027, r1=0.027, segs=18, mat_idx=idx_cav, cap_ends=True)

    # 5) Красные парковочные отражатели в нижних углах заднего бампера (Passat B5.5 OEM)
    idx_refl = mat_idx("bumper_reflector_red")
    for sx in (-1.0, 1.0):
        xa = sx * 0.742
        ya = 0.243
        za = snap_rear_surface_z(xa, ya, side=sx) + 0.0025
        add_box_holder(bm, uv, xa, ya, za, 0.056, 0.016, 0.0055, mat_idx=idx_refl, bevel=0.0025)


def build_stock_front(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Front_Stock_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    # Material slots: 0=body_paint, 1=bumper_valance, 2=bumper_chrome, 3=bumper_grille, 4=bumper_cavity,
    # 5=fog_glass, 6=fog_reflector, 7=fog_led, 8=bumper_plate_pocket, 9=bumper_plate_holder,
    # 10=pdc_ring_rubber, 11=body_paint, 12=bumper_indicator_amber, 13=fog_led
    mlist = [mats["paint"], mats["valance"], mats["chrome"], mats["grille"], mats["cavity"],
             mats["fog_glass"], mats["fog_reflector"], mats["fog_led"],
             mats["plate_pocket"], mats["plate_white"], mats["pdc_rubber"], mats["paint"],
             mats["amber"], mats["fog_led"], mats["rub_strip"]]

    # 1) Main sculpted OEM body shell: dense y rows around lower intake band (y 0.250..0.356)
    # so the recess transition is crisp (6 mm bevel lips) and NEVER leaks paint into the grille band.
    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.238, 0.244, 0.250, 0.260, 0.304, 0.350, 0.356, 0.362, 0.376, 0.400, 0.422, 0.432,
              0.445, 0.458, 0.474, 0.500, 0.528, 0.557]
    grid_main = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = front_pt(s, yh)
            ax = abs(x)
            # Lower 3-piece black grille band (y 0.250..0.356, |x| < 0.686 full recessed 34 mm inward)
            if 0.250 <= yh <= 0.356 and ax < 0.722:
                edge = _smoothstep(0.722, 0.686, ax)
                z += 0.034 * edge
            # Upper central U-grille notch
            if yh >= 0.500 and ax < 0.315:
                k = _smoothstep(0.315, 0.275, ax)
                y_mod = yh - (yh - 0.506) * k
                col.append((x, y_mod, z + 0.020 * k))
                continue
            # Highline rub-strip relief channel (y 0.425..0.462)
            if 0.430 <= yh <= 0.458 and 0.18 <= ax <= 0.80:
                rub_bulge = math.sin((yh - 0.430) / 0.028 * math.pi)
                z -= 0.006 * rub_bulge
            col.append((x, yh, z))
        grid_main.append(col)
    add_grid_surface(bm, uv, grid_main, mat_idx=0, flip_normal=False, uv_scale=(4, 2))

    # Top return lip tucking inward under headlights & hood/grille
    grid_top = []
    for i, s in enumerate(s_vals):
        p_top = grid_main[i][-1]
        x, y, z = p_top
        ax = abs(x)
        tuck = 0.040 * max(0.0, 1.0 - (ax / 0.80) ** 2) + 0.012
        y_lip = y if ax < 0.315 else y + 0.006
        grid_top.append((x * 0.99, y_lip, z + tuck))
    for i in range(n_s - 1):
        p0, p1 = grid_main[i][-1], grid_main[i + 1][-1]
        q0, q1 = grid_top[i], grid_top[i + 1]
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v); f.material_index = 0

    # 2) Slanted painted bridge pillars between U-grille and headlights (x 0.295..0.396, y 0.536..0.698)
    for side in (-1.0, 1.0):
        g_br = []
        for ix in range(5):
            u = ix / 4.0
            col = []
            for iy in range(7):
                t = iy / 6.0
                x_in = side * (0.295 + 0.060 * t)
                x_out = side * (0.340 + 0.056 * t)
                xx = x_in * (1.0 - u) + x_out * u
                yt = 0.538 * (1.0 - t) + max(0.65, 0.695 - 0.035 * abs(abs(xx) - 0.35)) * t
                z_surf = snap_front_surface_z(xx, yt, side=side)
                col.append((xx, yt, z_surf + 0.002))
            g_br.append(col)
        add_grid_surface(bm, uv, g_br, mat_idx=0, flip_normal=(side < 0))

    # 3) Lower matte black valance skirt (y 0.190..0.240, clean seam with body paint)
    z_val = [0.190, 0.206, 0.226, 0.240]
    g_val = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(z_val):
            x, z, y = front_pt(s, yh)
            if iz == 0:
                z += 0.038 * max(0.0, 1.0 - abs(s) * 0.4)
                x *= 0.965
            elif iz == 1:
                z -= 0.004
            col.append((x, y, z))
        g_val.append(col)
    add_grid_surface(bm, uv, g_val, mat_idx=1, flip_normal=False)

    # 4) Highline side painted rub-strips + chrome upper inserts (left & right, x 0.16..0.76)
    for side in (-1.0, 1.0):
        for (y0, y1, mat_i, prot) in [(0.425, 0.449, 14, 0.008), (0.452, 0.468, 2, 0.011)]:
            g_st = []
            for i in range(23):
                u = i / 22.0
                s = side * (0.20 + 0.74 * u)
                col = []
                for (yv, dz) in [(y0, 0.0), (y0 + 0.004, -prot), (y1 - 0.004, -prot), (y1, 0.0)]:
                    x, z, y = front_pt(s, yv)
                    nx_dir = (1.0 if x >= 0 else -1.0) * (abs(x) / 0.78) ** 1.6
                    col.append((x + nx_dir * (-dz), yv, z + dz))
                g_st.append(col)
            add_grid_surface(bm, uv, g_st, mat_idx=mat_i, flip_normal=(side > 0))

    # 5) Central Upper U-grille chrome surround bars (deep stock 3BG trapezoid grille frame)
    for (yg, hw, th) in [(0.522, 0.305, 0.008), (0.558, 0.292, 0.007)]:
        pts = []
        for i in range(17):
            u = -1.0 + 2.0 * i / 16.0
            x = u * hw
            z = snap_front_surface_z(x, yg, side=(1 if x >= 0 else -1))
            pts.append((x, yg, z - 0.006))
        add_solid_ribbon(bm, uv, pts, thickness=th, out_sign=-1.0, mat_idx=2)
    for sx in (-1.0, 1.0):
        pts = []
        for iv in range(6):
            t = iv / 5.0
            yy = 0.524 + (0.562 - 0.524) * t
            xx = sx * (0.304 - 0.012 * t)
            z = snap_front_surface_z(xx, yy, side=sx)
            pts.append((xx, yy, z - 0.006))
        add_solid_ribbon(bm, uv, pts, thickness=0.007, out_sign=-1.0, mat_idx=2)

    # 6) 3-Piece Recessed Lower Black Slatted Grilles + Dark Cavity Panels + Round Fog Lamps
    # Dark cavity panels sit 16 mm IN FRONT of the recessed painted shell floor (z_surf + 0.034)
    # and 18 mm behind the outer bumper plane, leaving clean round pockets for the two round fog lamps!
    def add_cav_panel(x_lo, x_hi, nx):
        g_c = []
        for i in range(nx):
            xx = x_lo + (x_hi - x_lo) * i / max(nx - 1, 1)
            col = []
            for yy in (0.248, 0.278, 0.304, 0.330, 0.358):
                zz = snap_front_surface_z(xx, yy, side=(1 if xx >= 0 else -1)) + 0.018
                col.append((xx, yy, zz))
            g_c.append(col)
        add_grid_surface(bm, uv, g_c, mat_idx=4, flip_normal=False, uv_scale=(2, 1))

    # Center + inner side panels stop at |x|=0.492; outer panels start at |x|=0.604 (fog lamp pocket 0.548 +- 0.054)
    add_cav_panel(-0.336, 0.336, 15)
    add_cav_panel(-0.492, -0.336, 8)
    add_cav_panel(0.336, 0.492, 8)
    add_cav_panel(-0.716, -0.604, 6)
    add_cav_panel(0.604, 0.716, 6)

    # Horizontal slats (4 crisp closed bars per section) seated 14 mm proud of the dark backing, 4 mm behind outer nose plane
    slat_x_ranges = [(-0.286, 0.286, 16, 1), (-0.486, -0.338, 8, -1), (0.338, 0.486, 8, 1),
                     (-0.642, -0.606, 4, -1), (0.606, 0.642, 4, 1)]
    for y_slat in (0.272, 0.292, 0.314, 0.334):
        for (x0, x1, nx, side) in slat_x_ranges:
            xs = [x0 + (x1 - x0) * i / max(nx - 1, 1) for i in range(nx)]

            def _zf(xx, yy, ys=y_slat):
                k = _smoothstep(0.722, 0.686, abs(xx))
                return snap_front_surface_z(xx, yy, side=(1 if xx >= 0 else -1)) + 0.034 * k - 0.024

            def _zb(xx, yy, ys=y_slat):
                k = _smoothstep(0.722, 0.686, abs(xx))
                return snap_front_surface_z(xx, yy, side=(1 if xx >= 0 else -1)) + 0.034 * k + 0.006

            add_loft_rect_along_x(bm, uv, xs,
                                  lambda xx, ys=y_slat: ys - 0.0046,
                                  lambda xx, ys=y_slat: ys + 0.0046,
                                  _zf, _zb, mat_idx=3)

    # Painted vertical dividers between central and inner side grilles (x = +-0.311, y 0.250..0.356)
    for sx in (-1.0, 1.0):
        xx = sx * 0.311
        ys = [0.250, 0.272, 0.303, 0.334, 0.356]

        def _zd_f(yy, xc=xx):
            return snap_front_surface_z(xc, yy, side=sx) + 0.034 - 0.024

        def _zd_b(yy, xc=xx):
            return snap_front_surface_z(xc, yy, side=sx) + 0.034 + 0.006

        add_loft_rect_along_y(bm, uv, ys,
                              lambda yy, xc=xx: xc - 0.011,
                              lambda yy, xc=xx: xc + 0.011,
                              _zd_f, _zd_b, mat_idx=0)

    # Twin OEM round fog lamps + clear fluted lenses + amber indicator markers
    for side in (-1.0, 1.0):
        xf = side * 0.548
        yf = 0.303
        zf = snap_front_surface_z(xf, yf, side=side) + 0.034 - 0.006  # recessed wall minus 6 mm proud
        add_round_fog_lamp(bm, uv, xf, yf, zf, side=side, mat_bezel=4, mat_refl=6, mat_glass=5, mat_bulb=7,
                           r_out=0.0475, r_in=0.035, back_d=-0.036, lip_d=0.0040)
        # Small amber side-marker lens beside fog lamp at outer pocket edge
        xa = side * 0.668
        za = snap_front_surface_z(xa, 0.303, side=side) + 0.034 - 0.012
        add_box_holder(bm, uv, xa, 0.303, za, 0.022, 0.036, 0.008, mat_idx=12)

    # 7) Molded license plate pocket + flush euro plate holder + tow-eye cover (snapped to final shell)
    surf_sf = make_shell_surface_fn(bm, is_front=True)
    add_front_plate_pocket(bm, uv, surf_sf, y_center=0.446, w=0.520, h=0.094, o_off=0.0042,
                           mat_pocket=8, mat_holder=9, mat_tow=0)

    # 8) 4 Flush Front PDC Parking Sensors with crisp dark gasket rings
    add_pdc_sensors_on_shell(bm, uv, FRONT_PDC_XS, [FRONT_PDC_Y_BASE] * 4, True, _pdc_slots(mlist), surf=surf_sf)

    # 9) Доп. детализация: молдинг, хром, ламели автокондиционера охлаждения, заглушка буксира, рамка номера
    _add_stock_rub_strip_and_plate_features(bm, uv, mats, mlist)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Front_Stock_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_stock_front.glb"))


def build_stock_rear(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Rear_Stock_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    # 0=paint, 1=valance, 2=chrome, 3=grille, 4=cavity, 5=plate_pocket, 6=plate_white, 7=pdc_rubber, 8=paint
    mlist = [mats["paint"], mats["valance"], mats["chrome"], mats["grille"], mats["cavity"],
             mats["plate_pocket"], mats["plate_white"], mats["pdc_rubber"], mats["paint"],
             mats["reflector_red"]]

    # 1) Main sculpted OEM rear shell (y 0.308..0.569), dense rows for crisp seams
    n_s = 72
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.308, 0.330, 0.360, 0.392, 0.425, 0.452, 0.474, 0.495, 0.538, 0.569]
    grid_rb = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = rear_pt(s, yh)
            ax = abs(x)
            # Highline painted rub-strip relief (y 0.452..0.495)
            if 0.452 <= yh <= 0.495:
                rub = math.sin((yh - 0.452) / 0.043 * math.pi)
                z += 0.010 * rub
            # Molded recessed license plate step on upper center (|x|<0.30, y>0.538)
            if yh >= 0.538 and ax < 0.28:
                z -= 0.010 * _smoothstep(0.28, 0.22, ax)
            col.append((x, yh, z))
        grid_rb.append(col)
    add_grid_surface(bm, uv, grid_rb, mat_idx=0, flip_normal=True, uv_scale=(4, 2))

    # Top horizontal shelf under trunk opening (y=0.569 -> inward toward trunk seal)
    grid_shelf = []
    for i in range(n_s):
        p = grid_rb[i][-1]
        ax = abs(p[0])
        tuck = 0.044 * max(0.0, 1.0 - (ax / 0.78) ** 2) + 0.012
        grid_shelf.append((p[0] * 0.985, 0.569 + 0.004 * (1.0 - ax / 0.80), p[2] - tuck))
    for i in range(n_s - 1):
        p0, p1 = grid_rb[i][-1], grid_rb[i + 1][-1]
        q0, q1 = grid_shelf[i], grid_shelf[i + 1]
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v[::-1]); f.material_index = 0

    # 2) Continuous Highline chrome strip across rear rub-strip (y 0.502..0.520)
    g_rchr = []
    for i in range(49):
        s = -0.95 + 1.90 * i / 48.0
        col = []
        for (yv, dz) in [(0.502, 0.0), (0.505, 0.011), (0.518, 0.011), (0.521, 0.0)]:
            x, z, y = rear_pt(s, yv)
            nx_dir = (1.0 if x >= 0 else -1.0) * (abs(x) / 0.78) ** 1.5
            col.append((x + nx_dir * dz * 0.65, yv, z + dz))
        g_rchr.append(col)
    add_grid_surface(bm, uv, g_rchr, mat_idx=2, flip_normal=True)

    # 3) Sculpted matte-black lower valance with cleanly molded IN-SKIN twin-pipe left exhaust recess basin
    y_vrows = [0.208, 0.222, 0.238, 0.254, 0.270, 0.286, 0.300, 0.308]
    def _ex_basin_mask(xx, yy):
        kx = _smoothstep(-0.566, -0.534, xx) * _smoothstep(-0.342, -0.374, xx)
        ky = _smoothstep(0.214, 0.236, yy) * _smoothstep(0.304, 0.284, yy)
        return kx * ky
    g_rval = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(y_vrows):
            x, z, y = rear_pt(s, yh)
            if iz == 0:
                z -= 0.036 * max(0.0, 1.0 - abs(s) * 0.35)
                x *= 0.965
            else:
                # Smooth 24 mm recessed basin inside valance skin (no protruding flaps!)
                z -= 0.024 * _ex_basin_mask(x, yh)
            col.append((x, yh, z))
        g_rval.append(col)
    add_grid_surface(bm, uv, g_rval, mat_idx=1, flip_normal=True)

    # Dark matte cavity floor inside the recessed valance basin (3 mm proud of recessed black valance floor)
    ex_xs = [-0.556, -0.525, -0.490, -0.455, -0.420, -0.385, -0.350]
    g_ex = []
    for xx in ex_xs:
        col = []
        for yy in (0.218, 0.236, 0.254, 0.272, 0.288, 0.302):
            zz = snap_rear_surface_z(xx, yy, side=(1 if xx >= 0 else -1)) - 0.024 * _ex_basin_mask(xx, yy) + 0.003
            col.append((xx, yy, zz))
        g_ex.append(col)
    add_grid_surface(bm, uv, g_ex, mat_idx=4, flip_normal=True)

    # 4) Subtle center valance chrome accent strip (y=0.358)
    pts_d = []
    for i in range(17):
        u = -1.0 + 2.0 * i / 16.0
        x = u * 0.42
        z = snap_rear_surface_z(x, 0.358, side=(1 if x >= 0 else -1)) + 0.004
        pts_d.append((x, 0.358, z))
    add_solid_ribbon(bm, uv, pts_d, thickness=0.005, out_sign=1.0, mat_idx=2)

    # 5) 4 Flush Rear PDC Parking Sensors at exact Passat spacing (x=-0.55,-0.22,+0.22,+0.55; y=0.489)
    surf_sr = make_shell_surface_fn(bm, is_front=False)
    add_pdc_sensors_on_shell(bm, uv, REAR_PDC_XS, [REAR_PDC_Y_BASE] * 4, False, _pdc_slots(mlist), surf=surf_sr)

    # 6) Доп. детализация: молдинг, хромированная планка, диффузорные рёбра, выхлопные патрубки
    _add_stock_rear_details(bm, uv, mats, mlist)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Rear_Stock_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_stock_rear.glb"))


# ============================================================================
# 2. SPORT R-LINE / W8 FRONT & REAR BUMPERS
# ============================================================================

def _vent_pocket_rear(bm, uv, sx, x0, x1, y_rows, z_out_fn, recess_depth, mat_backing, mat_slat, mat_frame,
                      n_slats=4, backing_off=0.004, slat_fwd=0.014, frame_thick=0.008):
    """Clean recessed rear side-vent pocket (dark curved backing + angled slats + sculpted surround frame).
    z_out_fn(x, y) -> outer shell z_gltf. Rear outward = +Z; recess moves -Z."""
    xs = [sx * (x0 + (x1 - x0) * i / 5.0) for i in range(6)]
    # Dark curved backing conforming to pocket depth (just proud of painted floor by backing_off)
    g = []
    for xx in xs:
        col = []
        for yy in y_rows:
            col.append((xx, yy, z_out_fn(xx, yy) - recess_depth + backing_off))
        g.append(col)
    add_grid_surface(bm, uv, g, mat_idx=mat_backing, flip_normal=(sx > 0))
    # Slim louver slats inside pocket (never protruding past outer shell plane!)
    y0, y1 = y_rows[0], y_rows[-1]
    for k in range(n_slats):
        ys = y0 + (y1 - y0) * (k + 0.7) / (n_slats + 0.4)
        pts = []
        for i in range(7):
            xx = sx * (x0 + 0.004 + (x1 - x0 - 0.008) * i / 6.0)
            pts.append((xx, ys, z_out_fn(xx, ys) - recess_depth + backing_off + slat_fwd))
        add_solid_ribbon(bm, uv, pts, thickness=0.012, out_sign=1.0, mat_idx=mat_slat, height=0.0075)
    # Sculpted dark surround frame around recess opening (flush lip 12 mm inside outer plane)
    for yb in (y0, y1):
        pts = [(xx, yb, z_out_fn(xx, yb) - 0.008) for xx in xs]
        add_solid_ribbon(bm, uv, pts, thickness=frame_thick, out_sign=1.0, mat_idx=mat_frame, height=frame_thick)
    for xb in (sx * x0, sx * x1):
        pts = [(xb, yy, z_out_fn(xb, yy) - 0.008) for yy in y_rows]
        add_solid_ribbon(bm, uv, pts, thickness=frame_thick, out_sign=1.0, mat_idx=mat_frame, height=frame_thick)


def build_sport_rline_front(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Front_SportRLine_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    mlist = [mats["paint"], mats["valance"], mats["gloss_black"], mats["grille"], mats["cavity"],
             mats["fog_glass"], mats["fog_reflector"], mats["fog_led"], mats["chrome"],
             mats["plate_pocket"], mats["pdc_rubber"], mats["paint"]]

    DR_SC, DR_EX, DR_RY = 1.006, 0.004, 0.005
    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.218, 0.242, 0.248, 0.262, 0.304, 0.340, 0.354, 0.360, 0.380, 0.410, 0.438, 0.466,
              0.492, 0.512, 0.534, 0.558]
    grid_body = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = front_pt(s, yh, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            ax = abs(x)
            # Wide aggressive recessed hexagonal intake band (y 0.248..0.354, |x| < 0.680 full 38 mm recess)
            if 0.248 <= yh <= 0.354 and ax < 0.720:
                k = _smoothstep(0.720, 0.676, ax)
                z += 0.038 * k
            # Side sculpted brake cooling intakes (|x| 0.54..0.73, y 0.378..0.474, 24 mm recess)
            if 0.378 <= yh <= 0.474 and 0.53 < ax < 0.74:
                kx = _smoothstep(0.53, 0.58, ax) * _smoothstep(0.74, 0.69, ax)
                ky = _smoothstep(0.378, 0.394, yh) * _smoothstep(0.474, 0.456, yh)
                z += 0.024 * kx * ky
            if yh >= 0.512 and ax < 0.315:
                k = _smoothstep(0.315, 0.275, ax)
                col.append((x, yh - (yh - 0.512) * k, z + 0.020 * k))
                continue
            col.append((x, yh, z))
        grid_body.append(col)
    add_grid_surface(bm, uv, grid_body, mat_idx=0, flip_normal=False, uv_scale=(4, 2))

    # Top return lip
    for i in range(n_s - 1):
        p0, p1 = grid_body[i][-1], grid_body[i + 1][-1]
        q0 = (p0[0] * 0.99, p0[1] + 0.006, p0[2] + 0.042)
        q1 = (p1[0] * 0.99, p1[1] + 0.006, p1[2] + 0.042)
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v); f.material_index = 0

    # Slanted bridge pillars between upper grille & headlights
    for side in (-1.0, 1.0):
        g_br = []
        for ix in range(4):
            u = ix / 3.0
            col = []
            for iy in range(5):
                t = iy / 4.0
                xx = side * ((0.295 + 0.056 * t) * (1 - u) + (0.340 + 0.052 * t) * u)
                yt = 0.542 * (1 - t) + 0.700 * t
                zs = snap_front_surface_z(xx, yt, side=side) - 0.004
                col.append((xx, yt, zs))
            g_br.append(col)
        add_grid_surface(bm, uv, g_br, mat_idx=0, flip_normal=(side < 0))

    # Deeper sculpted gloss-black lower chin lip (protrudes +14..24 mm forward, extends down to y=0.168)
    z_chin = [0.168, 0.182, 0.202, 0.222]
    g_chin = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(z_chin):
            x, z, y = front_pt(s, yh, dr_scale=1.012, dr_extra_x=0.006,
                               dr_raise_y=0.010 + (0.010 if iz == 0 else 0.0))
            if iz == 0:
                x *= 0.975
                z += 0.014
            col.append((x, y, z))
        g_chin.append(col)
    add_grid_surface(bm, uv, g_chin, mat_idx=2, flip_normal=False)
    # Slim gloss-black splitter blade accent along chin bottom edge
    pts_lip = []
    for s in s_vals[6:-6]:
        x, z, y = front_pt(s, 0.166, dr_scale=1.015, dr_extra_x=0.007, dr_raise_y=0.020)
        pts_lip.append((x, y, z))
    add_solid_ribbon(bm, uv, pts_lip, thickness=0.010, out_sign=-1.0, mat_idx=2)

    # Dark cavities & FINE high-frequency honeycomb mesh screens recessed inside the lower intake band
    # Shell floor in band = snap + 0.038; cavity backing at snap + 0.036, mesh at snap + 0.030 (8 mm proud of floor, 30 mm inside nose).
    def add_cav_rect(x0, x1, y0, y1, off):
        nx = max(3, int(abs(x1 - x0) / 0.04) + 1)
        g = []
        for i in range(nx):
            xx = x0 + (x1 - x0) * i / (nx - 1)
            col = []
            for yy in (y0, 0.5 * (y0 + y1), y1):
                k = _smoothstep(0.720, 0.676, abs(xx))
                zz = snap_front_surface_z(xx, yy, side=(1 if xx >= 0 else -1)) + 0.038 * k + off
                col.append((xx, yy, zz))
            g.append(col)
        add_grid_surface(bm, uv, g, mat_idx=4, flip_normal=False)

    def add_mesh_rect(x0, x1, y0, y1, off):
        nx = max(4, int(abs(x1 - x0) / 0.035) + 1)
        g = []
        for i in range(nx):
            xx = x0 + (x1 - x0) * i / (nx - 1)
            k = _smoothstep(0.720, 0.676, abs(xx))
            zz = snap_front_surface_z(xx, 0.5 * (y0 + y1), side=(1 if xx >= 0 else -1)) + 0.038 * k + off
            g.append([(xx, y0, zz), (xx, y1, zz)])
        add_grid_surface(bm, uv, g, mat_idx=3, flip_normal=False, uv_scale=(1.0, 1.0))

    # Center intake opening: honeycomb screen + dark cavity behind
    add_cav_rect(-0.492, 0.492, 0.251, 0.351, 0.006)
    add_mesh_rect(-0.492, 0.492, 0.252, 0.350, -0.002)
    # Outer corner intake slots
    for sx in (-1.0, 1.0):
        add_cav_rect(sx * 0.606, sx * 0.712, 0.251, 0.351, 0.006)
        add_mesh_rect(sx * 0.606, sx * 0.712, 0.252, 0.350, -0.002)

    # Sculpted gloss-black intake bezel frames (clean 3D lip around central opening & outer slots)
    for (yf, tag) in [(0.249, "bot"), (0.353, "top")]:
        pts = [(-0.492 + 0.984 * i / 20.0, yf,
                snap_front_surface_z(-0.492 + 0.984 * i / 20.0, yf, side=1) + 0.038 - 0.012) for i in range(21)]
        add_solid_ribbon(bm, uv, pts, thickness=0.009, out_sign=-1.0, mat_idx=2, height=0.010)
    for sx in (-1.0, 1.0):
        for xb in (0.492 * sx, 0.606 * sx, 0.712 * sx):
            pts = [(xb, 0.252 + 0.098 * i / 6.0,
                    snap_front_surface_z(xb, 0.252 + 0.098 * i / 6.0, side=(1 if xb >= 0 else -1)) + 0.038 - 0.012)
                   for i in range(7)]
            add_solid_ribbon(bm, uv, pts, thickness=0.009, out_sign=-1.0, mat_idx=2, height=0.010)

    # Twin R-Line rounded side pods (|x|=0.549): round projector fog lamp + bright slim horizontal LED DRL blade
    for side in (-1.0, 1.0):
        xf = side * 0.549
        # Dark gloss pod backing insert
        g_pod = []
        for i in range(5):
            xx = side * (0.502 + (0.596 - 0.502) * i / 4.0)
            col = []
            for yy in (0.253, 0.274, 0.303, 0.332, 0.350):
                col.append((xx, yy, snap_front_surface_z(xx, yy, side=side) + 0.038 + 0.005))
            g_pod.append(col)
        add_grid_surface(bm, uv, g_pod, mat_idx=2, flip_normal=False)
        # Slim LED DRL strip upper (seated in recessed pod, facing forward)
        y_drl = 0.330
        pts = [(side * (0.512 + 0.074 * i / 6.0), y_drl,
                snap_front_surface_z(side * (0.512 + 0.074 * i / 6.0), y_drl, side=side) + 0.038 - 0.014)
               for i in range(7)]
        add_solid_ribbon(bm, uv, pts, thickness=0.008, out_sign=-1.0, mat_idx=7, height=0.011)
        # Round projector fog lamp lower in recessed pod
        y_fog = 0.288
        zf = snap_front_surface_z(xf, y_fog, side=side) + 0.038 - 0.008
        add_round_fog_lamp(bm, uv, xf, y_fog, zf, side=side, mat_bezel=2, mat_refl=6, mat_glass=5, mat_bulb=7,
                           r_out=0.031, r_in=0.0225, back_d=-0.034, lip_d=0.0035)

    # Side sculpted brake ducts: dark backing + twin-bar gloss-black strakes recessed inside vents
    def _sv_off(xx, yy):
        ax = abs(xx)
        kx = _smoothstep(0.53, 0.58, ax) * _smoothstep(0.74, 0.69, ax)
        ky = _smoothstep(0.378, 0.394, yy) * _smoothstep(0.474, 0.456, yy)
        return 0.024 * kx * ky
    for side in (-1.0, 1.0):
        g_sv = []
        for i in range(7):
            xx = side * (0.565 + (0.710 - 0.565) * i / 6.0)
            col = []
            for yy in (0.385, 0.408, 0.432, 0.466):
                col.append((xx, yy, snap_front_surface_z(xx, yy, side=side) + _sv_off(xx, yy) + 0.004))
            g_sv.append(col)
        add_grid_surface(bm, uv, g_sv, mat_idx=4, flip_normal=False)
        for yfin in (0.408, 0.444):
            pts = []
            for i in range(6):
                xx = side * (0.575 + 0.125 * i / 5.0)
                ys = yfin + 0.006 * (i / 5.0)
                pts.append((xx, ys, snap_front_surface_z(xx, ys, side=side) + _sv_off(xx, ys) - 0.008))
            add_solid_ribbon(bm, uv, pts, thickness=0.009, out_sign=-1.0, mat_idx=2, height=0.008)

    # Upper R-Line honeycomb grille fill & gloss-black surround
    gm_up = []
    for i in range(15):
        xx = -0.296 + 0.592 * i / 14.0
        zs = snap_front_surface_z(xx, 0.538, side=(1 if xx >= 0 else -1)) + 0.020 - 0.009
        gm_up.append([(xx, 0.516, zs), (xx, 0.558, zs)])
    add_grid_surface(bm, uv, gm_up, mat_idx=3, flip_normal=False)
    pts = [(-0.302 + 0.604 * i / 16.0, 0.514,
            snap_front_surface_z(-0.302 + 0.604 * i / 16.0, 0.514, side=1) + 0.020 - 0.012) for i in range(17)]
    add_solid_ribbon(bm, uv, pts, thickness=0.008, out_sign=-1.0, mat_idx=2, height=0.009)

    # Plate pocket + 4 flush PDC sensors (snapped to final shell)
    surf_srf = make_shell_surface_fn(bm, is_front=True)
    add_front_plate_pocket(bm, uv, surf_srf, y_center=0.446, w=0.520, h=0.092, o_off=0.0042,
                           mat_pocket=9, mat_holder=8, mat_tow=0)
    add_pdc_sensors_on_shell(bm, uv, [-0.615, -0.235, 0.235, 0.615], [0.373] * 4, True, _pdc_slots(mlist), surf=surf_srf)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Front_SportRLine_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_sport_rline_front.glb"))


def build_sport_rline_rear(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Rear_SportRLine_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    mlist = [mats["paint"], mats["valance"], mats["gloss_black"], mats["grille"], mats["cavity"],
             mats["chrome"], mats["alu"], mats["pdc_rubber"], mats["paint"]]

    DR_SC, DR_EX, DR_RY = 1.006, 0.004, 0.005

    def z_srr(x, y, sc=DR_SC, ex=DR_EX, ry=DR_RY):
        return rear_pt_for_x(x, y, sc, ex, ry)[1]

    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.270, 0.312, 0.345, 0.372, 0.392, 0.415, 0.438, 0.460, 0.482, 0.490, 0.514, 0.542, 0.569]
    grid_rb = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = rear_pt(s, yh, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            ax = abs(x)
            # Sculpted side vertical aero vent pocket (|x| 0.56..0.77, y 0.372..0.490, crisp 32 mm recess)
            if 0.372 <= yh <= 0.490 and 0.55 < ax < 0.78:
                kx = _smoothstep(0.56, 0.60, ax) * _smoothstep(0.77, 0.72, ax)
                ky = _smoothstep(0.372, 0.386, yh) * _smoothstep(0.490, 0.474, yh)
                z -= 0.032 * kx * ky
            col.append((x, yh, z))
        grid_rb.append(col)
    add_grid_surface(bm, uv, grid_rb, mat_idx=0, flip_normal=True, uv_scale=(4, 2))

    # Top shelf under trunk
    for i in range(n_s - 1):
        p0, p1 = grid_rb[i][-1], grid_rb[i + 1][-1]
        q0 = (p0[0] * 0.985, 0.572, p0[2] - 0.044)
        q1 = (p1[0] * 0.985, 0.572, p1[2] - 0.044)
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v[::-1]); f.material_index = 0

    # Recessed sculpted side vent pockets (dark backing + gloss-black fins + border frame)
    for sx in (-1.0, 1.0):
        _vent_pocket_rear(bm, uv, sx, 0.575, 0.725, [0.378, 0.410, 0.444, 0.478],
                          lambda x, y: z_srr(x, y), 0.032, 4, 2, 2, n_slats=3,
                          backing_off=0.004, slat_fwd=0.014, frame_thick=0.008)

    # Sculpted gloss-black W8 / R-Line lower diffuser valance (y 0.202..0.318, protrudes +8..14 mm rearward)
    y_dif = [0.202, 0.226, 0.262, 0.294, 0.318]
    g_dif = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(y_dif):
            x, z, y = rear_pt(s, yh, dr_scale=1.010, dr_extra_x=0.005,
                              dr_raise_y=0.008 + (0.006 if iz >= 1 else 0.0))
            ax = abs(x)
            if iz >= 1 and ax < 0.36:
                k = _smoothstep(0.36, 0.26, ax)
                z -= 0.016 * k
            if iz == 0:
                z -= 0.030 * max(0.0, 1.0 - abs(s) * 0.3)
                x *= 0.96
            col.append((x, yh, z))
        g_dif.append(col)
    add_grid_surface(bm, uv, g_dif, mat_idx=2, flip_normal=True)

    def z_dif(x, y):
        return rear_pt_for_x(x, y, 1.010, 0.005, 0.014)[1]

    # 4 vertical gloss-black core diffuser fins in center channel
    for fx in (-0.22, -0.075, 0.075, 0.22):
        zs = z_dif(fx, 0.252) - 0.004
        add_box_holder(bm, uv, fx, 0.252, zs + 0.008, 0.011, 0.086, 0.046, mat_idx=2, bevel=0.002)

    # Signature W8 twin-dual chrome exhaust cutouts (2x2 per side: x=-0.56,-0.45 & +0.45,+0.56, y=0.264)
    for cluster_x in (-0.505, 0.505):
        zc = z_dif(cluster_x, 0.264) + 0.006
        # Recessed gloss-black surround pod flush with diffuser skin
        add_box_holder(bm, uv, cluster_x, 0.264, zc - 0.008, 0.240, 0.090, 0.016, mat_idx=4, bevel=0.004)
        for dx in (-0.054, 0.054):
            ex = cluster_x + dx
            # Chrome double-wall W8 exhaust sleeve (open inner bore with dark soot cap recessed 14 mm inside)
            add_cylinder_between(bm, uv, (ex, 0.264, zc + 0.003), (ex, 0.264, zc - 0.032),
                                 r0=0.0355, r1=0.0365, segs=24, mat_idx=5, cap_ends=False)
            add_cylinder_between(bm, uv, (ex, 0.264, zc - 0.012), (ex, 0.264, zc - 0.010),
                                 r0=0.031, r1=0.031, segs=20, mat_idx=4, cap_ends=True)
        # Splitter strake vanes flanking exhaust pod
        for dzx in (-0.145, 0.145):
            add_box_holder(bm, uv, cluster_x + dzx, 0.214,
                           z_dif(cluster_x + dzx, 0.214) + 0.008, 0.012, 0.058, 0.044, mat_idx=2, bevel=0.002)

    # Upper gloss-black / chrome accent strip across mid bumper (y 0.490..0.510)
    g_chr = []
    for i in range(45):
        s = -0.92 + 1.84 * i / 44.0
        col = []
        for (yv, dz) in [(0.495, 0.0), (0.498, 0.006), (0.508, 0.006), (0.511, 0.0)]:
            x, z, y = rear_pt(s, yv, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            col.append((x, yv, z + dz))
        g_chr.append(col)
    add_grid_surface(bm, uv, g_chr, mat_idx=5, flip_normal=True)

    # Lower center aero strake bar flush on diffuser (y=0.234)
    pts_bar = [(x, 0.234, z_dif(x, 0.234) + 0.009) for x in [-0.34 + 0.68 * i / 12.0 for i in range(13)]]
    add_solid_ribbon(bm, uv, pts_bar, thickness=0.008, out_sign=1.0, mat_idx=2)

    # 4 Flush Rear PDC sensors
    surf_srr = make_shell_surface_fn(bm, is_front=False)
    add_pdc_sensors_on_shell(bm, uv, REAR_PDC_XS, [REAR_PDC_Y_BASE + 0.014] * 4, False, _pdc_slots(mlist), surf=surf_srr)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Rear_SportRLine_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_sport_rline_rear.glb"))


# ============================================================================
# 3. CUSTOM GT / STREET AERO FRONT & REAR BUMPERS
# ============================================================================

def build_gt_aero_front(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Front_GTAero_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    mlist = [mats["paint"], mats["valance"], mats["carbon"], mats["grille"], mats["cavity"],
             mats["alu"], mats["fmic"], mats["silicone"], mats["gloss_black"],
             mats["plate_pocket"], mats["pdc_rubber"], mats["paint"]]

    DR_SC, DR_EX, DR_RY = 1.006, 0.004, 0.006
    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.226, 0.246, 0.252, 0.270, 0.290, 0.324, 0.350, 0.378, 0.392, 0.398,
              0.415, 0.438, 0.462, 0.488, 0.512, 0.534, 0.558]
    grid_body = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = front_pt(s, yh, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            ax = abs(x)
            # GENUINE WIDE CENTER INTERCOOLER MOUTH CUTOUT (y 0.252..0.392, |x|<0.485 full 84 mm recess)
            if 0.252 <= yh <= 0.392 and ax < 0.545:
                k = _smoothstep(0.545, 0.485, ax)
                z += 0.084 * k
            # Side brake ducts (|x| 0.55..0.74, y 0.270..0.386, 36 mm recess)
            if 0.270 <= yh <= 0.386 and 0.53 < ax < 0.74:
                kx = _smoothstep(0.54, 0.59, ax) * _smoothstep(0.74, 0.69, ax)
                ky = _smoothstep(0.270, 0.292, yh) * _smoothstep(0.386, 0.362, yh)
                z += 0.036 * kx * ky
            if yh >= 0.512 and ax < 0.315:
                k = _smoothstep(0.315, 0.275, ax)
                col.append((x, yh - (yh - 0.498) * k, z + 0.022 * k))
                continue
            col.append((x, yh, z))
        grid_body.append(col)
    add_grid_surface(bm, uv, grid_body, mat_idx=0, flip_normal=False, uv_scale=(4, 2))

    # Top return lip
    for i in range(n_s - 1):
        p0, p1 = grid_body[i][-1], grid_body[i + 1][-1]
        q0 = (p0[0] * 0.99, p0[1] + 0.006, p0[2] + 0.042)
        q1 = (p1[0] * 0.99, p1[1] + 0.006, p1[2] + 0.042)
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v); f.material_index = 0

    # Bridge pillars
    for side in (-1.0, 1.0):
        g_br = []
        for ix in range(4):
            u = ix / 3.0
            col = []
            for iy in range(5):
                t = iy / 4.0
                xx = side * ((0.295 + 0.056 * t) * (1 - u) + (0.340 + 0.052 * t) * u)
                yt = 0.536 * (1 - t) + 0.698 * t
                zs = snap_front_surface_z(xx, yt, side=side) - 0.006
                col.append((xx, yt, zs))
            g_br.append(col)
        add_grid_surface(bm, uv, g_br, mat_idx=0, flip_normal=(side < 0))

    # --- RECESSED 3D ALUMINUM FRONT-MOUNT INTERCOOLER (FMIC) CORE + END TANKS + COUPLERS INSIDE MOUTH ---
    # Shell outer nose plane at center y=0.324 is snap_f(0,0.324) - 0.006; mouth floor is +0.084 = +0.078.
    # FMIC core front sits ~48 mm behind outer nose plane (snap + 0.042), well INSIDE the mouth cutout!
    snap_c = snap_front_surface_z(0.0, 0.324, side=1)
    fmic_cz = snap_c + 0.056   # core center; front face at snap_c + 0.042 (recessed ~48 mm behind nose)
    # Dark cavity backing wall deep behind FMIC
    add_box_holder(bm, uv, 0.0, 0.324, snap_c + 0.090, 1.02, 0.160, 0.010, mat_idx=4)
    # Core fin/tube block (beveled extruded intercooler core)
    add_box_holder(bm, uv, 0.0, 0.324, fmic_cz, 0.700, 0.104, 0.030, mat_idx=6, bevel=0.003)
    # Machined cast-aluminum end tanks inside mouth edges (x = +-0.388, widths 0.062 -> inside |x|<0.485 mouth)
    for sx in (-1.0, 1.0):
        add_box_holder(bm, uv, sx * 0.388, 0.324, fmic_cz + 0.004, 0.064, 0.116, 0.044, mat_idx=5, bevel=0.010)
        # Top & bottom cast-aluminum elbow necks
        add_box_holder(bm, uv, sx * 0.390, 0.380, fmic_cz + 0.008, 0.044, 0.018, 0.040, mat_idx=5, bevel=0.004)
        add_box_holder(bm, uv, sx * 0.390, 0.268, fmic_cz + 0.008, 0.044, 0.018, 0.040, mat_idx=5, bevel=0.004)
        # Blue silicone coupler elbows routed rearward into the engine bay (fully behind outer shell plane)
        add_cylinder_between(bm, uv, (sx * 0.390, 0.386, fmic_cz + 0.010), (sx * 0.372, 0.428, fmic_cz + 0.040),
                             r0=0.025, r1=0.025, segs=18, mat_idx=7)
        add_cylinder_between(bm, uv, (sx * 0.390, 0.262, fmic_cz + 0.010), (sx * 0.372, 0.228, fmic_cz + 0.040),
                             r0=0.025, r1=0.025, segs=18, mat_idx=7)
        # Stainless T-bolt clamp bands on couplers (tucked deep behind nose lip)
        add_cylinder_between(bm, uv, (sx * 0.390, 0.396, fmic_cz + 0.016), (sx * 0.386, 0.404, fmic_cz + 0.022),
                             r0=0.0272, r1=0.0272, segs=18, mat_idx=5, cap_ends=True)
        add_cylinder_between(bm, uv, (sx * 0.390, 0.254, fmic_cz + 0.016), (sx * 0.386, 0.248, fmic_cz + 0.022),
                             r0=0.0272, r1=0.0272, segs=18, mat_idx=5, cap_ends=True)
        # FMIC mounting tie brackets behind core
        add_box_holder(bm, uv, sx * 0.330, 0.324, fmic_cz + 0.024, 0.018, 0.086, 0.014, mat_idx=5)

    # Sculpted gloss-black + carbon lip surround frame around center mouth cutout
    for (yf, mat_i) in [(0.250, 2), (0.394, 2)]:
        pts = [(x, yf, snap_front_surface_z(x, yf, side=(1 if x >= 0 else -1)) - 0.006 - 0.004)
               for x in [-0.482 + 0.964 * i / 18.0 for i in range(19)]]
        add_solid_ribbon(bm, uv, pts, thickness=0.014, out_sign=-1.0, mat_idx=mat_i, height=0.010)
    for sx in (-1.0, 1.0):
        xb = sx * 0.486
        pts = [(xb, yy, snap_front_surface_z(xb, yy, side=sx) - 0.006 - 0.004) for yy in [0.252 + 0.140 * i / 8.0 for i in range(9)]]
        add_solid_ribbon(bm, uv, pts, thickness=0.014, out_sign=-1.0, mat_idx=2, height=0.010)

    # Open 3D dark lattice mesh across mouth IN FRONT of FMIC core (recessed ~44 mm behind outer nose plane!)
    # snap + 0.032 = 44 mm behind shell lip; FMIC core front face is at snap + 0.042 -> 10 mm gap behind mesh.
    for yb in (0.268, 0.292, 0.324, 0.354, 0.378):
        pts = [(x, yb, snap_front_surface_z(x, yb, side=(1 if x >= 0 else -1)) + 0.032)
               for x in [-0.466 + 0.932 * i / 16.0 for i in range(17)]]
        add_solid_ribbon(bm, uv, pts, thickness=0.0035, out_sign=-1.0, mat_idx=8, height=0.0052)
    for xb in (-0.40, -0.30, -0.20, -0.10, 0.0, 0.10, 0.20, 0.30, 0.40):
        yb = 0.323
        zz = snap_front_surface_z(xb, yb, side=1) + 0.032
        add_box_holder(bm, uv, xb, yb, zz + 0.0006, 0.0048, 0.114, 0.0048, mat_idx=8)

    # Side brake duct cavities + 3 slim carbon louver fins recessed inside pockets
    def _gbd_off(xx, yy):
        ax = abs(xx)
        kx = _smoothstep(0.54, 0.59, ax) * _smoothstep(0.74, 0.69, ax)
        ky = _smoothstep(0.270, 0.292, yy) * _smoothstep(0.386, 0.362, yy)
        return 0.036 * kx * ky
    for sx in (-1.0, 1.0):
        g_sb = []
        for i in range(7):
            xx = sx * (0.575 + (0.710 - 0.575) * i / 6.0)
            col = []
            for yy in (0.284, 0.310, 0.340, 0.370):
                col.append((xx, yy, snap_front_surface_z(xx, yy, side=sx) + _gbd_off(xx, yy) + 0.004))
            g_sb.append(col)
        add_grid_surface(bm, uv, g_sb, mat_idx=4, flip_normal=(sx < 0))
        for yf in (0.302, 0.326, 0.350):
            pts = [(sx * (0.582 + 0.122 * i / 5.0), yf + 0.005 * (i / 5.0),
                    snap_front_surface_z(sx * (0.582 + 0.122 * i / 5.0), yf, side=sx) + _gbd_off(sx * (0.582 + 0.122 * i / 5.0), yf) - 0.009)
                   for i in range(6)]
            add_solid_ribbon(bm, uv, pts, thickness=0.009, out_sign=-1.0, mat_idx=2, height=0.007)

    # --- CARBON-FIBER LOWER FRONT AERO SPLITTER + TWIN ALUMINUM TIE RODS + SIDE AERO CANARDS ---
    z_sp = [0.170, 0.182, 0.202, 0.222]
    g_sp = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(z_sp):
            pro = 0.030 * max(0.0, 1.0 - (abs(s) / 1.06) ** 1.6) + (0.008 if iz == 0 else 0.0)
            x, z, y = front_pt(s, yh, dr_scale=1.010 + 0.004 * (iz == 0), dr_extra_x=0.006,
                               dr_raise_y=0.008 + pro)
            col.append((x, yh, z))
        g_sp.append(col)
    add_grid_surface(bm, uv, g_sp, mat_idx=2, flip_normal=False, uv_scale=(6, 1.2))
    # Carbon splitter front edge blade accent
    pts_sp = []
    for s in s_vals[5:-5]:
        pro = 0.030 * max(0.0, 1.0 - (abs(s) / 1.06) ** 1.6) + 0.010
        x, z, y = front_pt(s, 0.168, dr_scale=1.014, dr_extra_x=0.007, dr_raise_y=0.008 + pro)
        pts_sp.append((x, y, z))
    add_solid_ribbon(bm, uv, pts_sp, thickness=0.012, out_sign=-1.0, mat_idx=2)

    # Twin brushed-aluminum adjustable splitter tie rods (from splitter lip to lower mouth lip)
    for sx in (-1.0, 1.0):
        x_tip = sx * 0.430
        x_top = sx * 0.405
        y_bot, y_top = 0.178, 0.254
        z_bot = snap_front_surface_z(x_tip, y_bot, side=sx) - 0.044
        z_top = snap_front_surface_z(x_top, y_top, side=sx) - 0.013
        add_cylinder_between(bm, uv, (x_tip, y_bot, z_bot), (x_top, y_top, z_top),
                             r0=0.0042, r1=0.0042, segs=12, mat_idx=5)
        add_box_holder(bm, uv, x_tip, y_bot - 0.003, z_bot + 0.004, 0.012, 0.014, 0.012, mat_idx=5, bevel=0.002)
        add_box_holder(bm, uv, x_top, y_top + 0.003, z_top + 0.004, 0.012, 0.014, 0.012, mat_idx=5, bevel=0.002)

    # Side aero canards / dive planes on front bumper corners (2 per side, closed carbon wedges)
    for sx in (-1.0, 1.0):
        for cy, span, fwd in [(0.252, 0.085, 0.034), (0.326, 0.068, 0.026)]:
            cx = sx * 0.795
            cz = snap_front_surface_z(cx, cy, side=sx) - 0.004
            g_can = [
                [(cx - sx * 0.025, cy + 0.009, cz + 0.003), (cx + sx * span * 0.55, cy + 0.016, cz - fwd * 0.55),
                 (cx + sx * span, cy + 0.001, cz - fwd), (cx + sx * span * 0.45, cy - 0.008, cz - fwd * 0.48),
                 (cx - sx * 0.025, cy - 0.007, cz + 0.003)],
                [(cx - sx * 0.025, cy + 0.003, cz - 0.002), (cx + sx * span * 0.55, cy + 0.008, cz - fwd * 0.55 - 0.003),
                 (cx + sx * span, cy - 0.005, cz - fwd - 0.003), (cx + sx * span * 0.45, cy - 0.012, cz - fwd * 0.48 - 0.003),
                 (cx - sx * 0.025, cy - 0.011, cz - 0.002)],
            ]
            if sx < 0:
                g_can = [row[::-1] for row in g_can]
            add_grid_surface(bm, uv, g_can, mat_idx=2, flip_normal=(sx > 0), uv_scale=(1, 1))

    # Plate pocket + 4 flush PDC sensors spread cleanly along mid painted bar (outside plate pocket!)
    surf_gf = make_shell_surface_fn(bm, is_front=True)
    add_front_plate_pocket(bm, uv, surf_gf, y_center=0.448, w=0.520, h=0.090, o_off=0.0042,
                           mat_pocket=9, mat_holder=8, mat_tow=0)
    add_pdc_sensors_on_shell(bm, uv, [-0.625, -0.335, 0.335, 0.625], [0.456] * 4, True, _pdc_slots(mlist), surf=surf_gf)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Front_GTAero_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_gt_aero_front.glb"))


def build_gt_aero_rear(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Rear_GTAero_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    mlist = [mats["paint"], mats["valance"], mats["carbon"], mats["grille"], mats["cavity"],
             mats["chrome"], mats["alu"], mats["gloss_black"], mats["pdc_rubber"], mats["paint"]]

    DR_SC, DR_EX, DR_RY = 1.006, 0.004, 0.006
    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.295, 0.320, 0.350, 0.372, 0.392, 0.415, 0.438, 0.462, 0.486, 0.502, 0.520, 0.545, 0.569]
    grid_rb = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = rear_pt(s, yh, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            ax = abs(x)
            # Sculpted vertical side vent pocket (|x| 0.54..0.77, y 0.372..0.486, crisp 36 mm recess)
            if 0.350 <= yh <= 0.502 and 0.53 < ax < 0.79:
                kx = _smoothstep(0.54, 0.59, ax) * _smoothstep(0.77, 0.71, ax)
                ky = _smoothstep(0.350, 0.372, yh) * _smoothstep(0.502, 0.484, yh)
                z -= 0.036 * kx * ky
            col.append((x, yh, z))
        grid_rb.append(col)
    add_grid_surface(bm, uv, grid_rb, mat_idx=0, flip_normal=True, uv_scale=(4, 2))

    def z_gr(x, y, sc=DR_SC, ex=DR_EX, ry=DR_RY):
        return rear_pt_for_x(x, y, sc, ex, ry)[1]

    # Top shelf
    for i in range(n_s - 1):
        p0, p1 = grid_rb[i][-1], grid_rb[i + 1][-1]
        q0 = (p0[0] * 0.985, 0.572, p0[2] - 0.044)
        q1 = (p1[0] * 0.985, 0.572, p1[2] - 0.044)
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v[::-1]); f.material_index = 0

    # Recessed sculpted carbon-louver side vent pockets (4 carbon slats + dark pocket + carbon surround frame)
    for sx in (-1.0, 1.0):
        _vent_pocket_rear(bm, uv, sx, 0.575, 0.725, [0.376, 0.412, 0.448, 0.482],
                          lambda x, y: z_gr(x, y), 0.036, 4, 2, 2, n_slats=4,
                          backing_off=0.004, slat_fwd=0.015, frame_thick=0.008)

    # Aggressive multi-fin carbon-fiber rear diffuser (sweeps up cleanly from y=0.205 to 0.320, protrudes +8..26 mm)
    y_dif = [0.205, 0.230, 0.262, 0.292, 0.318]
    g_dif = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(y_dif):
            pro = 0.012 * max(0.0, 1.0 - abs(s) ** 1.6) + (0.006 if iz >= 2 else 0.0)
            x, z, y = rear_pt(s, yh, dr_scale=1.010, dr_extra_x=0.005, dr_raise_y=0.008 + pro)
            if iz == 0:
                x *= 0.955
                z -= 0.025
            col.append((x, yh, z))
        g_dif.append(col)
    add_grid_surface(bm, uv, g_dif, mat_idx=2, flip_normal=True, uv_scale=(6, 1.2))

    def z_dif(x, y):
        return z_gr(x, y, 1.010, 0.005, 0.026)

    # 7 vertical swept carbon venturi diffuser fins
    for fx in (-0.38, -0.26, -0.13, 0.0, 0.13, 0.26, 0.38):
        zs = z_dif(fx, 0.258)
        add_box_holder(bm, uv, fx, 0.256, zs + 0.008, 0.011, 0.102, 0.054, mat_idx=2, bevel=0.002)

    # Outer diffuser side bolsters / aero tunnels
    for sx in (-1.0, 1.0):
        xx = sx * 0.50
        zs = z_dif(xx, 0.254)
        add_box_holder(bm, uv, xx, 0.256, zs + 0.006, 0.018, 0.094, 0.060, mat_idx=2, bevel=0.003)

    # Twin center exhaust cutouts integrated into carbon diffuser (x=+-0.30, y=0.263)
    for sx in (-1.0, 1.0):
        ex = sx * 0.300
        zc = z_dif(ex, 0.263) + 0.004
        add_box_holder(bm, uv, ex, 0.263, zc - 0.006, 0.140, 0.090, 0.012, mat_idx=4, bevel=0.003)
        add_cylinder_between(bm, uv, (ex, 0.263, zc + 0.002), (ex, 0.263, zc - 0.032),
                             r0=0.038, r1=0.040, segs=24, mat_idx=5, cap_ends=False)
        add_cylinder_between(bm, uv, (ex, 0.263, zc - 0.011), (ex, 0.263, zc - 0.009),
                             r0=0.031, r1=0.031, segs=20, mat_idx=4, cap_ends=True)

    # Gloss-black upper aero deck lip (flush 5 mm proud on mid bar)
    pts_d = [(x, 0.502, z_gr(x, 0.502) + 0.005) for x in [-0.42 + 0.84 * i / 12.0 for i in range(13)]]
    add_solid_ribbon(bm, uv, pts_d, thickness=0.007, out_sign=1.0, mat_idx=7)

    # 4 Flush Rear PDC sensors
    surf_gr = make_shell_surface_fn(bm, is_front=False)
    add_pdc_sensors_on_shell(bm, uv, REAR_PDC_XS, [REAR_PDC_Y_BASE + 0.026] * 4, False, _pdc_slots(mlist), surf=surf_gr)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Rear_GTAero_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_gt_aero_rear.glb"))


# ============================================================================
# 4. CUSTOM DRIFT / WIDEBODY BASH FRONT & REAR BUMPERS
# ============================================================================

def build_drift_bash_front(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Front_DriftBash_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    # Slots: 0=body_paint, 1=valance, 2=alu, 3=grille, 4=cavity,
    # 5=gloss_black, 6=strap, 7=pdc_rubber, 8=body_paint (pdc cap), 9=silicone
    mlist = [mats["paint"], mats["valance"], mats["alu"], mats["grille"], mats["cavity"],
             mats["gloss_black"], mats["strap"], mats["pdc_rubber"], mats["paint"], mats["silicone"]]

    DR_SC, DR_EX, DR_RY = 1.030, 0.014, 0.012

    def z_df(x, y, sc=DR_SC, ex=DR_EX, ry=DR_RY):
        return front_pt_for_x(x, y, sc, ex, ry)[1]

    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.215, 0.242, 0.275, 0.298, 0.322, 0.346, 0.360, 0.372, 0.382, 0.405,
              0.425, 0.448, 0.470, 0.492, 0.512, 0.534, 0.555]
    grid_body = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = front_pt(s, yh, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            ax = abs(x)
            # Clean recessed center oil-cooler duct (y 0.275..0.360, |x|<0.315 full 80 mm recess)
            if 0.275 <= yh <= 0.360 and ax < 0.385:
                k = _smoothstep(0.385, 0.315, ax)
                z += 0.080 * k
            # Clean recessed vertical side vents (|x| 0.50..0.71, y 0.275..0.360, 42 mm recess)
            if 0.275 <= yh <= 0.360 and 0.45 < ax < 0.79:
                kx = _smoothstep(0.46, 0.51, ax) * _smoothstep(0.78, 0.71, ax)
                z += 0.042 * kx
            if yh >= 0.512 and ax < 0.315:
                k = _smoothstep(0.315, 0.275, ax)
                col.append((x, yh - (yh - 0.512) * k, z + 0.022 * k))
                continue
            col.append((x, yh, z))
        grid_body.append(col)
    add_grid_surface(bm, uv, grid_body, mat_idx=0, flip_normal=False, uv_scale=(4, 2))

    # Wide fender flare cheek extensions blending smoothly into widebody front arches
    for sx in (-1.0, 1.0):
        g_ch = []
        for iz in range(8):
            t = iz / 7.0
            yy = 0.222 + 0.338 * t
            col = []
            for iu in range(6):
                u = iu / 5.0
                xe, ze, _ = front_pt(sx * 0.985, yy, dr_scale=1.036, dr_extra_x=0.016, dr_raise_y=0.008)
                x_in = xe * (1.0 - u) + sx * 0.888 * u
                z_in = ze * (1.0 - u) + (-1.725) * u
                col.append((x_in, yy, z_in))
            g_ch.append(col)
        add_grid_surface(bm, uv, g_ch, mat_idx=0, flip_normal=(sx < 0), uv_scale=(2, 2))

    # Top return lip
    for i in range(n_s - 1):
        p0, p1 = grid_body[i][-1], grid_body[i + 1][-1]
        q0 = (p0[0] * 0.99, p0[1] + 0.006, p0[2] + 0.042)
        q1 = (p1[0] * 0.99, p1[1] + 0.006, p1[2] + 0.042)
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v); f.material_index = 0

    # Lower drift bash plate / matte black air dam (y 0.184..0.216)
    z_val = [0.184, 0.198, 0.216]
    g_val = []
    for s in s_vals:
        col = []
        for iz, yh in enumerate(z_val):
            x, z, y = front_pt(s, yh, dr_scale=1.030, dr_extra_x=0.014,
                               dr_raise_y=0.010 + (0.006 if iz == 0 else 0.0))
            if iz == 0:
                z += 0.020
                x *= 0.965
            col.append((x, yh, z))
        g_val.append(col)
    add_grid_surface(bm, uv, g_val, mat_idx=1, flip_normal=False)

    # --- RECESSED OIL COOLER RADIATOR + END TANKS + HOSES INSIDE CENTER DUCT ---
    # Center shell outer plane = snap_f - DR_RY; duct floor center = snap_f - 0.012 + 0.080 = snap_f + 0.068.
    # Oil cooler front face sits at snap_f + 0.026 (49 mm recessed inside nose, 32 mm behind duct opening, 42 mm ahead of floor).
    snap_oc = snap_front_surface_z(0.0, 0.316, side=1)
    oc_cz = snap_oc + 0.048
    # Deep dark duct backing wall
    add_box_holder(bm, uv, 0.0, 0.316, snap_oc + 0.070, 0.68, 0.100, 0.010, mat_idx=4)
    # Dark oil cooler core block
    add_box_holder(bm, uv, 0.0, 0.316, oc_cz + 0.004, 0.438, 0.102, 0.034, mat_idx=4, bevel=0.004)
    # Stacked aluminum finned cooler face (tucked inside duct)
    add_box_holder(bm, uv, 0.0, 0.316, oc_cz - 0.016, 0.400, 0.090, 0.012, mat_idx=2, bevel=0.002)
    for yf in (0.282, 0.299, 0.316, 0.333, 0.350):
        add_box_holder(bm, uv, 0.0, yf, oc_cz - 0.023, 0.398, 0.005, 0.004, mat_idx=4)
    # Billet end tanks + tucked silicone oil lines inside duct
    for sx in (-1.0, 1.0):
        add_box_holder(bm, uv, sx * 0.216, 0.316, oc_cz + 0.002, 0.030, 0.098, 0.046, mat_idx=2, bevel=0.004)
        add_cylinder_between(bm, uv, (sx * 0.218, 0.296, oc_cz + 0.016), (sx * 0.235, 0.262, oc_cz + 0.036),
                             r0=0.011, r1=0.011, segs=12, mat_idx=9)
        add_cylinder_between(bm, uv, (sx * 0.218, 0.338, oc_cz + 0.016), (sx * 0.232, 0.372, oc_cz + 0.036),
                             r0=0.011, r1=0.011, segs=12, mat_idx=9)
    # Sculpted gloss-black lip frame around center oil-cooler duct opening (clean recessed bezel ~20 mm behind nose skin)
    for yf in (0.273, 0.362):
        pts = [(x, yf, snap_front_surface_z(x, yf, side=(1 if x >= 0 else -1)) + 0.004)
               for x in [-0.318 + 0.636 * i / 14.0 for i in range(15)]]
        add_solid_ribbon(bm, uv, pts, thickness=0.011, out_sign=-1.0, mat_idx=5, height=0.010)
    for sx in (-1.0, 1.0):
        xb = sx * 0.321
        pts = [(xb, yy, snap_front_surface_z(xb, yy, side=sx) + 0.004) for yy in [0.276 + 0.083 * i / 6.0 for i in range(7)]]
        add_solid_ribbon(bm, uv, pts, thickness=0.011, out_sign=-1.0, mat_idx=5, height=0.010)

    # Side vent dark curved backing + angled gloss-black slats (fully recessed inside 42 mm pockets)
    for sx in (-1.0, 1.0):
        g_side = []
        for i in range(7):
            xx = sx * (0.518 + (0.706 - 0.518) * i / 6.0)
            kx = _smoothstep(0.46, 0.51, abs(xx)) * _smoothstep(0.78, 0.71, abs(xx))
            col = []
            for yy in (0.278, 0.298, 0.318, 0.338, 0.358):
                col.append((xx, yy, z_df(xx, yy) + 0.042 * kx - 0.006))
            g_side.append(col)
        add_grid_surface(bm, uv, g_side, mat_idx=4, flip_normal=(sx < 0))
        def _dside_kx(xx):
            ax = abs(xx)
            return _smoothstep(0.46, 0.51, ax) * _smoothstep(0.78, 0.71, ax)
        for ysl in (0.294, 0.318, 0.342):
            pts = []
            for i in range(6):
                xx = sx * (0.522 + 0.178 * i / 5.0)
                yy = ysl + 0.015 * (i / 5.0)
                zz = z_df(xx, yy) + 0.042 * _dside_kx(xx) - 0.016
                pts.append((xx, yy, zz))
            add_solid_ribbon(bm, uv, pts, thickness=0.011, out_sign=-1.0, mat_idx=5, height=0.0085)

    # --- EXPOSED RED FABRIC TOW STRAP (mounted on left painted pillar, x=-0.425, y=0.398) ---
    brk_x, brk_y = -0.425, 0.398
    z_brk = z_df(brk_x, brk_y)  # actual widened shell outer surface at bracket
    add_box_holder(bm, uv, brk_x, brk_y, z_brk - 0.003, 0.062, 0.034, 0.022, mat_idx=5, bevel=0.003)
    add_box_holder(bm, uv, brk_x, brk_y - 0.002, z_brk - 0.017, 0.028, 0.020, 0.008, mat_idx=2, bevel=0.002)
    # Thick folded red webbing loop draping down from bracket, hugging actual widened bumper curve cleanly
    g_str = []
    n_st = 12
    for i in range(n_st):
        t = i / (n_st - 1)
        yy = 0.392 - 0.092 * t + 0.006 * math.sin(t * math.pi)
        zz_center = z_df(brk_x, yy) - 0.010 - 0.008 * math.sin(t * math.pi) - 0.004 * t
        hw, th = 0.022, 0.0045
        g_str.append([
            (brk_x - hw, yy, zz_center - th),
            (brk_x + hw, yy, zz_center - th),
            (brk_x + hw, yy, zz_center + th),
            (brk_x - hw, yy, zz_center + th),
            (brk_x - hw, yy, zz_center - th),
        ])
    add_grid_surface(bm, uv, g_str, mat_idx=6, flip_normal=False, uv_scale=(1.0, 2.4))

    # --- TIDY BUMPER-TO-FENDER CORNER QUICK-RELEASE TABS (2 machined tabs at corners, no upper random latches) ---
    for sx in (-1.0, 1.0):
        p0 = front_pt(sx * 0.86, 0.468, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        p1 = front_pt(sx * 0.90, 0.468, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        px, py, pz = front_pt(sx * 0.88, 0.468, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        Lt = math.hypot(tx, tz)
        if Lt < 1e-5:
            tx, tz = sx * 0.3, 0.95
            Lt = 1.0
        tx, tz = tx / Lt, tz / Lt
        # Outward normal perpendicular to tangent (points outward +sx and forward -Z)
        ox, oz = -tz, tx
        if ox * sx < 0:
            ox, oz = -ox, -oz
        add_oriented_box_tab(bm, uv, (px, pz, py), (tx, tz), (ox, oz), 0.030, 0.046, 0.012,
                             mat_idx=2, out_offset=0.002, bevel=0.002)
        add_oriented_box_tab(bm, uv, (px, pz, py), (tx, tz), (ox, oz), 0.014, 0.022, 0.008,
                             mat_idx=5, out_offset=0.010, bevel=0.0015)

    # Compact matte-black swept corner winglets under widebody cheeks
    for sx in (-1.0, 1.0):
        p0 = front_pt(sx * 0.84, 0.202, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        p1 = front_pt(sx * 0.95, 0.202, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        g_wl = [
            [(p0[0], 0.210, p0[1] + 0.004), (0.5 * (p0[0] + p1[0]) + sx * 0.035, 0.214, 0.5 * (p0[1] + p1[1]) - 0.020),
             (p1[0] + sx * 0.030, 0.200, p1[1] - 0.032)],
            [(p0[0], 0.198, p0[1] + 0.004), (0.5 * (p0[0] + p1[0]) + sx * 0.035, 0.200, 0.5 * (p0[1] + p1[1]) - 0.023),
             (p1[0] + sx * 0.030, 0.188, p1[1] - 0.035)],
        ]
        if sx < 0:
            # reorder x ascending for grid
            g_wl = [sorted(row, key=lambda p: p[0]) for row in g_wl]
        add_grid_surface(bm, uv, g_wl, mat_idx=5, flip_normal=(sx < 0), uv_scale=(1, 1))

    # 4 Flush Front PDC sensors (spread cleanly on painted mid bar)
    surf_df = make_shell_surface_fn(bm, is_front=True)
    add_pdc_sensors_on_shell(bm, uv, [-0.635, -0.245, 0.245, 0.635], [0.448] * 4, True, _pdc_slots(mlist), surf=surf_df)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Front_DriftBash_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_drift_bash_front.glb"))


def build_drift_bash_rear(mats):
    cleanup_scene()
    mats = build_bumper_materials(mats)
    root = bpy.data.objects.new("Bumper_Rear_DriftBash_Root", None)
    bpy.context.scene.collection.objects.link(root)

    bm, uv = new_bm_with_uv()
    mlist = [mats["paint"], mats["valance"], mats["alu"], mats["grille"], mats["cavity"],
             mats["gloss_black"], mats["strap"], mats["pdc_rubber"], mats["paint"]]

    DR_SC, DR_EX, DR_RY = 1.030, 0.014, 0.010

    def z_dr(x, y, sc=DR_SC, ex=DR_EX, ry=DR_RY):
        return rear_pt_for_x(x, y, sc, ex, ry)[1]

    n_s = 84
    s_vals = [-1.0 + 2.0 * i / (n_s - 1) for i in range(n_s)]
    y_rows = [0.342, 0.362, 0.382, 0.398, 0.418, 0.442, 0.466, 0.486, 0.510, 0.535, 0.555, 0.570]
    grid_rb = []
    for s in s_vals:
        col = []
        for yh in y_rows:
            x, z, y = rear_pt(s, yh, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
            ax = abs(x)
            # Center cutaway opening exposing tubular bash bar (|x|<0.41 full cut to y=0.398; lip recessed INWARD -0.045!)
            if yh <= 0.390 and ax < 0.47:
                k = _smoothstep(0.47, 0.41, ax)
                y_cut = yh + (0.398 - yh) * k
                z -= 0.045 * k
                col.append((x, y_cut, z))
                continue
            # Side vented louver pocket (|x| 0.54..0.77, y 0.402..0.486, crisp 40 mm recess)
            if 0.382 <= yh <= 0.510 and 0.53 < ax < 0.78:
                kx = _smoothstep(0.54, 0.59, ax) * _smoothstep(0.77, 0.70, ax)
                ky = _smoothstep(0.382, 0.402, yh) * _smoothstep(0.502, 0.484, yh)
                z -= 0.040 * kx * ky
            col.append((x, yh, z))
        grid_rb.append(col)
    add_grid_surface(bm, uv, grid_rb, mat_idx=0, flip_normal=True, uv_scale=(4, 2))

    # Top shelf under trunk
    for i in range(n_s - 1):
        p0, p1 = grid_rb[i][-1], grid_rb[i + 1][-1]
        q0 = (p0[0] * 0.985, 0.572, p0[2] - 0.044)
        q1 = (p1[0] * 0.985, 0.572, p1[2] - 0.044)
        v = [bm.verts.new(Vector((p[0], -p[2], p[1]))) for p in (p0, p1, q1, q0)]
        f = bm.faces.new(v[::-1]); f.material_index = 0

    # Crisp matte-black cut edge trim lip along center cutaway top edge (y=0.396, recessed lip)
    pts_cut = [(x, 0.396, z_dr(x, 0.396) - 0.045 + 0.004) for x in [-0.415 + 0.830 * i / 14.0 for i in range(15)]]
    add_solid_ribbon(bm, uv, pts_cut, thickness=0.010, out_sign=1.0, mat_idx=5, height=0.012)
    # Inner cutaway vertical side return lips at x=+-0.415 from y=0.342..0.396
    for sx in (-1.0, 1.0):
        pts_ret = [(sx * 0.416, yy, z_dr(sx * 0.416, yy) - 0.045 + 0.004) for yy in (0.344, 0.356, 0.370, 0.384, 0.396)]
        add_solid_ribbon(bm, uv, pts_ret, thickness=0.010, out_sign=1.0, mat_idx=5, height=0.012)

    # Wide lower sculpted drift corner skirts / rear spats (left & right leaving center cut open)
    for sx in (-1.0, 1.0):
        g_corner = []
        for iz in range(5):
            t = iz / 4.0
            yy = 0.215 + 0.145 * t
            col = []
            for iu in range(6):
                u = iu / 5.0
                xb, zb, _ = rear_pt(sx * (0.64 + 0.35 * u), yy, dr_scale=1.034, dr_extra_x=0.016, dr_raise_y=0.008)
                xm = sx * (0.475 + (0.838 - 0.475) * u) + sx * 0.012 * (1 - t)
                col.append((xm, yy, zb - 0.010 * (1 - u)))
            g_corner.append(col)
        add_grid_surface(bm, uv, g_corner, mat_idx=1, flip_normal=(sx < 0), uv_scale=(2, 2))
        # Upper fender flare cheek blending rear bumper into widebody rear arch
        g_rcheek = []
        for iz in range(6):
            t = iz / 5.0
            yy = 0.345 + 0.225 * t
            col = []
            for iu in range(5):
                u = iu / 4.0
                xe, ze, _ = rear_pt(sx * 0.985, yy, dr_scale=1.036, dr_extra_x=0.016, dr_raise_y=0.008)
                col.append((xe * (1 - u) + sx * 0.878 * u, yy, ze * (1 - u) + 1.735 * u))
            g_rcheek.append(col)
        add_grid_surface(bm, uv, g_rcheek, mat_idx=0, flip_normal=(sx < 0), uv_scale=(2, 2))

    # --- EXPOSED TUBULAR REAR BASH BAR (ONE CONTINUOUS WELDED TUBE PER BAR — SMOOTH, NO BEADS!) ---
    # Main horizontal curved bash bar wrapping behind cutaway center (y=0.312, spans x -0.56..+0.56)
    bar_pts = []
    for i in range(17):
        u = -1.0 + 2.0 * i / 16.0
        xx = u * 0.56
        bar_pts.append((xx, 0.312, z_dr(xx, 0.312) + 0.014))
    add_smooth_tube_along_points(bm, uv, bar_pts, radius=0.023, segs=20, mat_idx=2, cap_ends=True)
    # Secondary lower bash tube bar (y=0.248)
    bar2_pts = []
    for i in range(15):
        u = -1.0 + 2.0 * i / 14.0
        xx = u * 0.50
        bar2_pts.append((xx, 0.248, z_dr(xx, 0.248) + 0.014))
    add_smooth_tube_along_points(bm, uv, bar2_pts, radius=0.017, segs=18, mat_idx=2, cap_ends=True)
    # Vertical bash-bar wishbone gusset struts connecting upper & lower tubes + chassis mounting struts
    for xv in (-0.42, -0.21, 0.0, 0.21, 0.42):
        zu = z_dr(xv, 0.312) + 0.014
        zl = z_dr(xv, 0.248) + 0.014
        add_cylinder_between(bm, uv, (xv, 0.248, zl), (xv, 0.312, zu), r0=0.0135, r1=0.0135, segs=16, mat_idx=2, cap_ends=False)
        # Chassis stay struts routing forward into trunk floor (hidden behind/inside bumper)
        add_cylinder_between(bm, uv, (xv, 0.296, zu), (xv * 0.90, 0.372, zu - 0.14), r0=0.012, r1=0.012, segs=12, mat_idx=2, cap_ends=False)
    # Angled upper bash-bar gusset braces to corner cutaway edges
    for sx in (-1.0, 1.0):
        zc = z_dr(sx * 0.44, 0.312) + 0.014
        add_cylinder_between(bm, uv, (sx * 0.42, 0.312, zc), (sx * 0.49, 0.376, z_dr(sx * 0.49, 0.376) - 0.030),
                             r0=0.013, r1=0.013, segs=14, mat_idx=2, cap_ends=False)

    # --- CENTRAL DIFFUSER FIN ARRAY mounted beneath bash bar (7 vertical swept gloss-black strakes) ---
    for fx in (-0.45, -0.30, -0.15, 0.0, 0.15, 0.30, 0.45):
        zf = z_dr(fx, 0.245) + 0.004
        prof = [
            (0.204, zf - 0.026),
            (0.204, zf + 0.006),
            (0.250, zf + 0.024),
            (0.268, zf + 0.024),
            (0.268, zf - 0.004),
        ]
        add_fin_plate(bm, uv, fx, prof, thickness=0.010, mat_idx=5)

    # Recessed scooped side vent pockets (dark backing + gloss-black louver slats + frame, zero flat patches!)
    for sx in (-1.0, 1.0):
        _vent_pocket_rear(bm, uv, sx, 0.575, 0.725, [0.404, 0.430, 0.458, 0.484],
                          lambda x, y: z_dr(x, y), 0.040, 4, 5, 5, n_slats=3,
                          backing_off=0.004, slat_fwd=0.014, frame_thick=0.008)

    # Rear fender corner quick-release latch tabs (tidy machined tabs at sides)
    for sx in (-1.0, 1.0):
        p0 = rear_pt(sx * 0.86, 0.524, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        p1 = rear_pt(sx * 0.90, 0.524, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        px, py, pz = rear_pt(sx * 0.88, 0.524, dr_scale=DR_SC, dr_extra_x=DR_EX, dr_raise_y=DR_RY)
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        Lt = math.hypot(tx, tz)
        if Lt < 1e-5:
            tx, tz = sx * 0.3, -0.95
            Lt = 1.0
        tx, tz = tx / Lt, tz / Lt
        ox, oz = -tz, tx
        if ox * sx < 0:
            ox, oz = -ox, -oz
        add_oriented_box_tab(bm, uv, (px, pz, py), (tx, tz), (ox, oz), 0.028, 0.044, 0.012,
                             mat_idx=2, out_offset=0.002, bevel=0.002)
        add_oriented_box_tab(bm, uv, (px, pz, py), (tx, tz), (ox, oz), 0.013, 0.020, 0.008,
                             mat_idx=5, out_offset=0.010, bevel=0.0015)

    # 4 Flush Rear PDC sensors
    surf_dr = make_shell_surface_fn(bm, is_front=False)
    add_pdc_sensors_on_shell(bm, uv, REAR_PDC_XS, [REAR_PDC_Y_BASE + 0.022] * 4, False, _pdc_slots(mlist), surf=surf_dr)

    assign_uvs_planar_holder(bm, uv, mlist)
    obj = finalize_obj("Bumper_Rear_DriftBash_Body", bm, mlist, smooth=True, angle_deg=40.0)
    obj.parent = root
    export_bumper_glb(root, [obj], os.path.join(OUT_DIR, "passat3bg_drift_bash_rear.glb"))


def main():
    print("=== BUILDING VW PASSAT B5.5 (3BG) BUMPERS ===")
    tex = gen_textures()
    build_stock_front(tex)
    build_stock_rear(tex)
    build_sport_rline_front(tex)
    build_sport_rline_rear(tex)
    build_gt_aero_front(tex)
    build_gt_aero_rear(tex)
    build_drift_bash_front(tex)
    build_drift_bash_rear(tex)
    print("=== BUMPERS COMPLETE ===")


if __name__ == "__main__":
    main()
