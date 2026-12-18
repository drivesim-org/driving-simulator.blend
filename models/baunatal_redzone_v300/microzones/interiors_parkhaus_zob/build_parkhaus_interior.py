#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baunatal Red-Zone - City-Parkhaus am ZOB Interior (EG / OG1 / Roof + Ramps)
Builds docs/game_assets/landmarks/bz_zob_parkhaus_interior.glb
Hard gates: <= 3.45 MiB, baseline SOF0 JPEG/PNG only, 0 Cyrillic,
0 invisible FS_COLLIDER meshes (all exported meshes are visible), 0 road_hits (<5.20 m).
Also writes:
  collision_boxes/parkhaus_zob_collisions.json
  microzones/interiors_parkhaus_zob/parkhaus_interior_meta.json
"""
import os
import sys
import json
import math

import bpy
import bmesh
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
BLEND_ROOT = os.path.abspath(os.path.join(REDZONE_DIR, "..", ".."))
if REDZONE_DIR not in sys.path:
    sys.path.insert(0, REDZONE_DIR)
if os.path.join(BLEND_ROOT, "models", "baunatal_v300") not in sys.path:
    sys.path.insert(0, os.path.join(BLEND_ROOT, "models", "baunatal_v300"))

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
from PIL import Image, ImageDraw, ImageFont

AX = 641.7
AY = 209.6304
AZ = -86.9

EXPORT_DIR = os.path.join(BASE_DIR, "exports")
TEX_DIR = os.path.join(BASE_DIR, "textures")
LANDMARKS_DIR = os.path.join(BLEND_ROOT, "docs", "game_assets", "landmarks")
COLLISION_DIR = os.path.join(REDZONE_DIR, "collision_boxes")
os.makedirs(EXPORT_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(LANDMARKS_DIR, exist_ok=True)
os.makedirs(COLLISION_DIR, exist_ok=True)

# Verified deck elevations (world Y)
EG_N = 208.6504
SW_EG = 209.8504
OG1_N = 211.0904
OG1_SW = 212.3104
ROOF_N = 213.5304
ROOF_SW = 214.7304
# Street-handoff elevation at wz = -44.10 synchronized 1:1 with Z5 ramp (rsurf.road_y + 0.018 = 209.4930)
RAMP_OUT_Y = 209.4930  # smooth street-handoff at wz = -44.10
RAMP_IN_Y = 208.6504   # seamless join to EG_N central lane at wz = -53.25

SURF_EPS = 0.012  # drivableDecks elevation above z5 decks for smooth physics contact


def wy2b(wy):
    return wy - AY


# ------------------------------------------------------------------------------
# 1. Generate procedural Parkhaus sign + textured concrete/deck/ceiling atlas
#    Layout: 1024 x 512
#      - Sign tiles 4x2 (0..1024, 0..512) BUT split cleanly with separate small
#        textures for concrete deck / asphalt / ceiling so UV tiling looks crisp!
# ------------------------------------------------------------------------------
def make_textures():
    # A) Sign atlas (1024 x 512)
    atlas_path = os.path.join(TEX_DIR, "parkhaus_interior_atlas.png")
    img = Image.new("RGBA", (1024, 512), (18, 22, 26, 255))
    dr = ImageDraw.Draw(img)

    def font(sz, bold=True):
        for p in [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    # Tile 0: FREI (green glowing LED)
    dr.rectangle([0, 0, 256, 256], fill=(6, 36, 14, 255))
    dr.rectangle([8, 8, 248, 248], outline=(50, 255, 115, 255), width=6)
    dr.text((36, 66), "FREI", fill=(100, 255, 150, 255), font=font(78))

    # Tile 1: P 1
    dr.rectangle([256, 0, 512, 256], fill=(8, 36, 92, 255))
    dr.rectangle([264, 8, 504, 248], outline=(210, 235, 255, 255), width=5)
    dr.text((284, 48), "P 1", fill=(252, 254, 255, 255), font=font(88))

    # Tile 2: P 2
    dr.rectangle([512, 0, 768, 256], fill=(8, 36, 92, 255))
    dr.rectangle([520, 8, 760, 248], outline=(210, 235, 255, 255), width=5)
    dr.text((540, 48), "P 2", fill=(252, 254, 255, 255), font=font(88))

    # Tile 3: AUSFAHRT
    dr.rectangle([768, 0, 1024, 256], fill=(6, 28, 12, 255))
    dr.rectangle([776, 8, 1016, 248], outline=(70, 245, 120, 255), width=5)
    dr.text((790, 34), "AUSFAHRT", fill=(255, 244, 120, 255), font=font(44))
    dr.polygon([(860, 118), (932, 118), (932, 94), (986, 136), (932, 178), (932, 154), (860, 154)], fill=(110, 255, 140, 255))

    # Tile 4: EINFAHRT
    dr.rectangle([0, 256, 256, 512], fill=(10, 40, 88, 255))
    dr.rectangle([8, 264, 248, 504], outline=(220, 240, 255, 255), width=5)
    dr.text((24, 286), "EINFAHRT", fill=(250, 252, 255, 255), font=font(42))
    dr.polygon([(128, 448), (168, 390), (144, 390), (144, 350), (112, 350), (112, 390), (88, 390)], fill=(255, 230, 60, 255))

    # Tile 5: 2,00 m
    dr.rectangle([256, 256, 512, 512], fill=(250, 250, 250, 255))
    dr.rectangle([262, 262, 506, 506], outline=(215, 24, 24, 255), width=14)
    dr.text((278, 294), "2,00 m", fill=(20, 20, 20, 255), font=font(58))
    dr.text((288, 396), "DURCHFAHRT", fill=(215, 24, 24, 255), font=font(28))

    # Tile 6: KASSENAUTOMAT
    dr.rectangle([512, 256, 768, 512], fill=(16, 82, 164, 255))
    dr.rectangle([520, 264, 760, 504], outline=(235, 245, 255, 255), width=6)
    dr.text((532, 302), "KASSEN", fill=(250, 252, 255, 255), font=font(54))
    dr.text((532, 372), "AUTOMAT", fill=(255, 232, 100, 255), font=font(50))

    # Tile 7: Yellow/Black chevron
    dr.rectangle([768, 256, 1024, 512], fill=(245, 200, 16, 255))
    for k in range(-256, 260, 64):
        dr.polygon([(768 + k, 256), (768 + k + 32, 256), (768 + k + 32 + 256, 512), (768 + k + 256, 512)], fill=(18, 18, 18, 255))
    img.save(atlas_path)

    # B) Textured concrete deck / epoxy sheet (256x256, subtle mottled grey concrete with faint expansion joints)
    deck_path = os.path.join(TEX_DIR, "ph_epoxy_deck.png")
    d_img = Image.new("RGB", (256, 256), (124, 126, 129))
    dp = d_img.load()
    for y in range(256):
        for x in range(256):
            # Deterministic subtle concrete aggregate + tire wear variation
            n1 = math.sin(x * 0.17 + y * 0.11) * 8.0 + math.cos(x * 0.31 - y * 0.23) * 5.0
            n2 = math.sin((x * 37 + y * 19) * 0.13) * 4.0
            v = int(max(95, min(155, 124 + n1 + n2)))
            dp[x, y] = (v, v + 1, min(255, v + 3))
    # Subtle expansion joint lines
    dd = ImageDraw.Draw(d_img)
    dd.line([(0, 0), (255, 0)], fill=(92, 94, 98), width=2)
    dd.line([(0, 0), (0, 255)], fill=(92, 94, 98), width=2)
    dd.line([(0, 128), (255, 128)], fill=(104, 106, 110), width=1)
    dd.line([(128, 0), (128, 255)], fill=(104, 106, 110), width=1)
    d_img.save(deck_path)

    # C) Bright painted light-concrete interior ceiling texture (256x256, warm light grey ~202)
    ceil_path = os.path.join(TEX_DIR, "ph_ceiling_concrete.png")
    c_img = Image.new("RGB", (256, 256), (204, 201, 194))
    cp = c_img.load()
    for y in range(256):
        for x in range(256):
            n1 = math.sin(x * 0.09 + y * 0.07) * 5.0 + math.cos(x * 0.21 - y * 0.15) * 3.0
            v = int(max(185, min(220, 204 + n1)))
            cp[x, y] = (v, v - 2, v - 6)
    cd = ImageDraw.Draw(c_img)
    # Crisp structural slab panel joints on ceiling
    cd.line([(0, 0), (255, 0)], fill=(168, 166, 160), width=3)
    cd.line([(0, 0), (0, 255)], fill=(168, 166, 160), width=3)
    cd.line([(0, 127), (255, 127)], fill=(182, 180, 174), width=2)
    cd.line([(127, 0), (127, 255)], fill=(182, 180, 174), width=2)
    c_img.save(ceil_path)

    # D) Textured asphalt ramp sheet (256x256, medium-dark grey with aggregate speckle)
    ramp_path = os.path.join(TEX_DIR, "ph_ramp_asphalt.png")
    r_img = Image.new("RGB", (256, 256), (88, 90, 93))
    rp = r_img.load()
    for y in range(256):
        for x in range(256):
            n1 = math.sin(x * 0.41 + y * 0.27) * 7.0 + math.cos(x * 0.67 - y * 0.53) * 5.0
            n2 = math.sin((x * 13 + y * 29) * 0.71) * 4.0
            v = int(max(64, min(120, 88 + n1 + n2)))
            rp[x, y] = (v, v + 1, v + 2)
    r_img.save(ramp_path)

    return atlas_path, deck_path, ceil_path, ramp_path


# ------------------------------------------------------------------------------
# 2. Geometry accumulator (multiple visible meshes)
# ------------------------------------------------------------------------------
class MeshAcc:
    def __init__(self, name):
        self.name = name
        self.ax = AX
        self.ay = AY
        self.az = AZ
        self.verts = []
        self.faces = []
        self.uvs = []
        self.mats = []

    def add_quad(self, p0, p1, p2, p3, mat_idx, uv=None):
        i0 = len(self.verts)
        for p in (p0, p1, p2, p3):
            wx, wy, wz = p
            self.verts.append((wx - self.ax, self.az - wz, wy - self.ay))
        self.faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
        self.mats.append(mat_idx)
        if uv is None:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.uvs.append(uv)

    def add_box(self, x0, y0, z0, x1, y1, z1, mat_idx, skip_faces=()):
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        if z0 > z1:
            z0, z1 = z1, z0
        p000 = (x0, y0, z0)
        p100 = (x1, y0, z0)
        p110 = (x1, y1, z0)
        p010 = (x0, y1, z0)
        p001 = (x0, y0, z1)
        p101 = (x1, y0, z1)
        p111 = (x1, y1, z1)
        p011 = (x0, y1, z1)
        faces = {
            "bottom": (p000, p100, p101, p001),
            "top":    (p010, p011, p111, p110),
            "west":   (p000, p001, p011, p010),
            "east":   (p100, p110, p111, p101),
            "south":  (p000, p010, p110, p100),
            "north":  (p001, p101, p111, p011),
        }
        for key, q in faces.items():
            if key in skip_faces:
                continue
            self.add_quad(q[0], q[1], q[2], q[3], mat_idx)

    def add_cyl(self, p_bot, p_top, r_bot, r_top, segs, mat_idx):
        pb = Vector((p_bot[0], p_bot[1], p_bot[2]))
        pt = Vector((p_top[0], p_top[1], p_top[2]))
        axis = pt - pb
        if axis.length < 1e-5:
            return
        axis.normalize()
        ref = Vector((1.0, 0.0, 0.0)) if abs(axis.x) < 0.8 else Vector((0.0, 0.0, 1.0))
        u = axis.cross(ref).normalized()
        v = axis.cross(u).normalized()
        ring_b = []
        ring_t = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            d = u * math.cos(a) + v * math.sin(a)
            ring_b.append(tuple(pb + d * r_bot))
            ring_t.append(tuple(pt + d * r_top))
        for i in range(segs):
            j = (i + 1) % segs
            self.add_quad(ring_b[i], ring_b[j], ring_t[j], ring_t[i], mat_idx,
                          [(i / segs, 0), ((i + 1) / segs, 0), ((i + 1) / segs, 1), (i / segs, 1)])

    def build_object(self, materials):
        mesh = bpy.data.meshes.new(self.name + "_Mesh")
        bm = bmesh.new()
        bm_verts = [bm.verts.new(v) for v in self.verts]
        bm.verts.ensure_lookup_table()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        for fi, f in enumerate(self.faces):
            try:
                bf = bm.faces.new([bm_verts[idx] for idx in f])
            except ValueError:
                continue
            bf.material_index = self.mats[fi]
            f_uvs = self.uvs[fi]
            for li, loop in enumerate(bf.loops):
                if li < len(f_uvs):
                    loop[uv_layer].uv = f_uvs[li]
        bm.normal_update()
        bm.to_mesh(mesh)
        bm.free()
        for m in materials:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


# ------------------------------------------------------------------------------
# 3. Material palette
# ------------------------------------------------------------------------------
def make_materials(atlas_path, deck_path, ceil_path, ramp_path):
    mats = []

    def make_solid(name, col, rough=0.78, metal=0.0, emissive=None, estr=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emissive is not None:
            bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
            bsdf.inputs["Emission Strength"].default_value = estr
        mats.append(m)
        return len(mats) - 1

    def make_tex(name, path, rough=0.72, emissive=False, estr=0.0, tint=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = rough
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(path, check_existing=True)
        tex.image = img
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs['Factor'].default_value = 1.0
            mix.inputs[6].default_value = (tint[0], tint[1], tint[2], 1.0)
            nt.links.new(tex.outputs["Color"], mix.inputs[7])
            if emissive:
                nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
                nt.links.new(mix.outputs[2], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = estr
            else:
                nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if emissive:
                nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = estr
        mats.append(m)
        return len(mats) - 1

    M_ASPH = make_tex("PHI_InteriorAsphalt", ramp_path, rough=0.86)
    M_EPOXY = make_tex("PHI_EpoxyGreyDeck", deck_path, rough=0.62)
    M_RAMP = make_tex("PHI_RampConcrete", ramp_path, rough=0.78, tint=(1.12, 1.12, 1.10))
    M_CEILING = make_tex("PHI_CeilingConcrete", ceil_path, rough=0.88, emissive=True, estr=0.42)
    M_CONC = make_solid("PHI_PaintedConcrete", (0.74, 0.74, 0.72), rough=0.80)
    M_CDRK = make_solid("PHI_ConcreteDark", (0.34, 0.34, 0.36), rough=0.84)
    M_WHITE_LINE = make_solid("PHI_WhiteStallLine", (0.96, 0.96, 0.94), rough=0.54)
    M_YELLOW = make_solid("PHI_SafetyYellow", (0.95, 0.74, 0.05), rough=0.46)
    M_BLACK = make_solid("PHI_ChevronBlack", (0.05, 0.05, 0.05), rough=0.58)
    M_RED = make_solid("PHI_SafetyRed", (0.80, 0.08, 0.07), rough=0.42)
    M_BLUE_BAY = make_solid("PHI_DisabledBlueBay", (0.08, 0.30, 0.72), rough=0.56)
    M_GREEN_BAY = make_solid("PHI_EVGreenBay", (0.08, 0.52, 0.22), rough=0.56)
    M_GREY_STEEL = make_solid("PHI_GalvanizedSteel", (0.58, 0.60, 0.63), rough=0.38, metal=0.55)
    M_DARK_STEEL = make_solid("PHI_DarkSteel", (0.18, 0.19, 0.21), rough=0.42, metal=0.45)
    M_LED = make_solid("PHI_CeilingLED", (0.98, 0.99, 1.0), rough=0.22, emissive=(0.98, 0.99, 1.0), estr=1.35)
    M_BLUE_PAY = make_solid("PHI_KassenBlue", (0.06, 0.28, 0.62), rough=0.40, metal=0.18)
    M_GLASS_SCREEN = make_solid("PHI_ScreenGlow", (0.72, 0.88, 1.0), rough=0.18, emissive=(0.55, 0.78, 1.0), estr=0.75)
    M_DOOR_GREEN = make_solid("PHI_FireExitGreen", (0.06, 0.46, 0.18), rough=0.45, metal=0.15)
    M_SIGN_ATLAS = make_tex("PHI_SignAtlasEmissive", atlas_path, rough=0.35, emissive=True, estr=0.90)
    M_SIGN_ATLAS_LIT = make_tex("PHI_SignAtlasLit", atlas_path, rough=0.42, emissive=False)
    return mats


(M_ASPH, M_EPOXY, M_RAMP, M_CEILING, M_CONC, M_CDRK, M_WHITE_LINE, M_YELLOW, M_BLACK,
 M_RED, M_BLUE_BAY, M_GREEN_BAY, M_GREY_STEEL, M_DARK_STEEL, M_LED,
 M_BLUE_PAY, M_GLASS_SCREEN, M_DOOR_GREEN, M_SIGN_ATLAS, M_SIGN_ATLAS_LIT) = range(20)

UV_FREI = (0.01, 0.51, 0.24, 0.99)
UV_P1 = (0.26, 0.51, 0.49, 0.99)
UV_P2 = (0.51, 0.51, 0.74, 0.99)
UV_AUSFAHRT = (0.76, 0.51, 0.99, 0.99)
UV_EINFAHRT = (0.01, 0.01, 0.24, 0.49)
UV_2M = (0.26, 0.01, 0.49, 0.49)
UV_KASSEN = (0.51, 0.01, 0.74, 0.49)
UV_CHEVRON = (0.76, 0.01, 0.99, 0.49)


def add_flat_rect(acc, x0, x1, z0, z1, y, mat, uv_scale=0.25, up=True):
    """Horizontal rectangle in world coords with guaranteed UP (+Y) or DOWN (-Y) CCW normal and tiled UVs."""
    xn, xs = (x0, x1) if x0 <= x1 else (x1, x0)
    zs = max(z0, z1)  # south = larger wz
    zn = min(z0, z1)  # north = smaller wz
    if up:
        # CCW looking from above (+Y): SW -> SE -> NE -> NW
        pts = [(xn, y, zs), (xs, y, zs), (xs, y, zn), (xn, y, zn)]
    else:
        # CCW looking from below (-Y looking up): order reversed on x/z
        pts = [(xn, y, zn), (xs, y, zn), (xs, y, zs), (xn, y, zs)]
    dx = (xs - xn) * uv_scale
    dz = (zs - zn) * uv_scale
    uv_tile = [(0, 0), (dx, 0), (dx, dz), (0, dz)]
    # Since 4 verts vary per point, compute UV from world coords per vertex
    uvs = [((p[0] - xn) * uv_scale, (p[2] - zn) * uv_scale) for p in pts]
    acc.add_quad(pts[0], pts[1], pts[2], pts[3], mat, uvs)


def add_sloped_rect(acc, x0, x1, zs, zn, y_s, y_n, mat, uv_scale=0.25):
    """Horizontal/sloped rectangle from south (zs) to north (zn), guaranteed UP (+Y) CCW normal."""
    xn, xs = (x0, x1) if x0 <= x1 else (x1, x0)
    if zs < zn:
        zs, zn = zn, zs
        y_s, y_n = y_n, y_s
    pts = [(xn, y_s, zs), (xs, y_s, zs), (xs, y_n, zn), (xn, y_n, zn)]
    uvs = [((p[0] - xn) * uv_scale, (zs - p[2]) * uv_scale) for p in pts]
    acc.add_quad(pts[0], pts[1], pts[2], pts[3], mat, uvs)


def add_stall_row(acc, x0, x1, z_near, z_far, wy, pitch=2.55, stall_len=5.0, disabled_idx=None, ev_idx=None):
    """Painted stall lines + concrete wheel-stops along X between z_near..z_far at elevation wy."""
    z_lo = min(z_near, z_far)
    z_hi = max(z_near, z_far)
    sgn = 1.0 if z_far >= z_near else -1.0
    z_mid = z_far - sgn * 2.3
    x = x0
    idx = 0
    while x + 1.4 <= x1:
        if disabled_idx is not None and idx in disabled_idx:
            add_flat_rect(acc, x + 0.08, x + pitch - 0.08,
                          z_near + sgn * 0.08, z_near + sgn * (stall_len - 0.15), wy + 0.018, M_BLUE_BAY)
            add_flat_rect(acc, x + 0.45, x + 1.25,
                          z_near + sgn * 1.1, z_near + sgn * 2.5, wy + 0.022, M_WHITE_LINE)
            add_flat_rect(acc, x + 0.58, x + 1.12,
                          z_near + sgn * 1.25, z_near + sgn * 2.35, wy + 0.026, M_BLUE_BAY)
        elif ev_idx is not None and idx in ev_idx:
            add_flat_rect(acc, x + 0.08, x + pitch - 0.08,
                          z_near + sgn * 0.08, z_near + sgn * (stall_len - 0.15), wy + 0.018, M_GREEN_BAY)
            add_flat_rect(acc, x + 0.55, x + 1.15,
                          z_near + sgn * 1.3, z_near + sgn * 2.5, wy + 0.024, M_WHITE_LINE)
        add_flat_rect(acc, x - 0.06, x + 0.06, z_lo + 0.1, z_hi - 0.1, wy + 0.024, M_WHITE_LINE)
        if (disabled_idx is None or idx not in disabled_idx) and (ev_idx is None or idx not in ev_idx):
            acc.add_box(x + 0.55, wy + 0.015, z_mid - 0.09, x + 1.95, wy + 0.135, z_mid + 0.09, M_CONC)
            acc.add_box(x + 0.52, wy + 0.015, z_mid - 0.11, x + 1.98, wy + 0.095, z_mid - 0.08, M_YELLOW)
        x += pitch
        idx += 1
    add_flat_rect(acc, x - 0.06, x + 0.06, z_lo + 0.1, z_hi - 0.1, wy + 0.024, M_WHITE_LINE)


def add_floor_arrow(acc, cx, cz, wy, pointing_north=True, mat=M_WHITE_LINE, s=1.0):
    """Painted directional floor arrow."""
    sgn = -1.0 if pointing_north else 1.0
    add_flat_rect(acc, cx - 0.14 * s, cx + 0.14 * s, cz, cz + sgn * 1.4 * s, wy + 0.026, mat)
    z_b = cz + sgn * 1.35 * s
    z_t = cz + sgn * 2.25 * s
    zs, zn = (z_b, z_t) if z_b > z_t else (z_t, z_b)
    acc.add_quad((cx - 0.48 * s, wy + 0.026, zs), (cx + 0.48 * s, wy + 0.026, zs),
                 (cx, wy + 0.026, zn), (cx, wy + 0.026, zn), mat)


def add_chevron_jacket(acc, cx, cz, y_bot, y_top, half=0.225):
    """Yellow/black safety chevron bumper jacket wrapping an existing z5 concrete column (NO duplicate column!)."""
    yb0 = y_bot + 0.16
    yb1 = min(y_top, y_bot + 1.12)
    n = 6
    dy = (yb1 - yb0) / n
    for i in range(n):
        ya = yb0 + i * dy
        yb = ya + dy
        m = M_YELLOW if (i % 2 == 0) else M_BLACK
        acc.add_box(cx - half, ya, cz - half, cx + half, yb, cz + half, m, skip_faces=("top", "bottom"))


def add_sign_quad(acc, x0, x1, y0, y1, z_face, uv_rect, facing_south=True, mat=M_SIGN_ATLAS):
    u0, v0, u1, v1 = uv_rect
    if facing_south:
        acc.add_quad(
            (x0, y0, z_face), (x1, y0, z_face), (x1, y1, z_face), (x0, y1, z_face),
            mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        )
    else:
        acc.add_quad(
            (x1, y0, z_face), (x0, y0, z_face), (x0, y1, z_face), (x1, y1, z_face),
            mat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
        )


def add_led_tube(acc, x0, x1, z0, z1, y_ceil):
    acc.add_box(x0 - 0.04, y_ceil - 0.075, z0 - 0.04, x1 + 0.04, y_ceil, z1 + 0.04, M_DARK_STEEL)
    acc.add_box(x0, y_ceil - 0.10, z0, x1, y_ceil - 0.07, z1, M_LED)


def build_parkhaus_interior():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    atlas_path, deck_path, ceil_path, ramp_path = make_textures()
    mats = make_materials(atlas_path, deck_path, ceil_path, ramp_path)

    decks = MeshAcc("FS_DRIVABLE_DecksAndRamps")
    kit = MeshAcc("INTERIOR_ParkhausKit")

    # ------------------------------------------------------------------
    # A. FS_DRIVABLE DECKS & RAMPS
    # ------------------------------------------------------------------
    ye = EG_N + SURF_EPS
    yws_eg = SW_EG + SURF_EPS
    y_og1 = OG1_N + SURF_EPS
    yws_og1 = OG1_SW + SURF_EPS
    y_rf = ROOF_N + SURF_EPS
    yws_rf = ROOF_SW + SURF_EPS

    rx0, rx1 = 647.70, 654.10
    rz_out, rz_in = -44.10, -53.25
    n_seg = 8

    # 1) South-Central Street Entry Ramp (synchronized 1:1 with Z5 ramp 209.4930 -> 208.6604)
    #    Visual FS_DRIVABLE mesh sits +SURF_EPS above Z5's textured herringbone ramp so the
    #    rendered floor and drivableDecks match identically with zero Z-fighting.
    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        za = rz_out + (rz_in - rz_out) * t0
        zb = rz_out + (rz_in - rz_out) * t1
        ya = RAMP_OUT_Y + (RAMP_IN_Y - RAMP_OUT_Y) * t0 + SURF_EPS
        yb = RAMP_OUT_Y + (RAMP_IN_Y - RAMP_OUT_Y) * t1 + SURF_EPS
        add_sloped_rect(decks, rx0, rx1, za, zb, ya, yb, M_RAMP, uv_scale=0.20)

    # 2) Central Sunken Entry Lane (wx=647.70..654.10, wz=-53.25..-73.50) at EG
    add_flat_rect(decks, rx0, rx1, rz_in, -73.50, ye, M_EPOXY, uv_scale=0.22)

    # 3) North Half decks: wx=613.90..682.30, wz=-90.10..-73.50
    for yv, mat in [(ye, M_EPOXY), (y_og1, M_EPOXY), (y_rf, M_ASPH)]:
        add_flat_rect(decks, 613.90, 682.30, -90.10, -73.50, yv, mat, uv_scale=0.22)

    # 4) SE Half decks: wx=654.10..677.30 (+ east strip to 682.12), wz=-73.50..-52.05
    add_flat_rect(decks, 654.10, 677.30, -73.50, -52.05, ye, M_EPOXY, uv_scale=0.22)
    add_flat_rect(decks, 677.30, 682.12, -73.50, -56.25, ye, M_EPOXY, uv_scale=0.22)
    for yv, mat in [(y_og1, M_EPOXY), (y_rf, M_ASPH)]:
        # South of SE ramp channel
        add_flat_rect(decks, 654.10, 677.30, -69.20, -52.05, yv, mat, uv_scale=0.22)
        # East of SE ramp top
        add_flat_rect(decks, 666.30, 677.30, -73.50, -69.20, yv, mat, uv_scale=0.22)
        # East strip
        add_flat_rect(decks, 677.30, 682.12, -73.50, -56.25, yv, mat, uv_scale=0.22)

    # 5) SW Raised Half decks: wx=626.05..654.10, wz=-73.50..-52.05
    add_flat_rect(decks, 626.05, 647.70, -73.50, -52.05, yws_eg, M_EPOXY, uv_scale=0.22)
    add_flat_rect(decks, 620.85, 626.05, -67.70, -61.10, yws_eg, M_EPOXY, uv_scale=0.22)
    add_flat_rect(decks, 647.70, 654.30, -73.30, -69.20, yws_eg, M_EPOXY, uv_scale=0.22)

    for yv, mat in [(yws_og1, M_EPOXY), (yws_rf, M_ASPH)]:
        add_flat_rect(decks, 626.05, 654.10, -73.50, -52.05, yv, mat, uv_scale=0.22)
        add_flat_rect(decks, 620.85, 626.05, -67.70, -61.10, yv, mat, uv_scale=0.22)

    # 6) West Landing (wx=614.25..620.85, wz=-67.70..-61.10) at all 3 SW levels
    for yv, mat in [(yws_eg, M_EPOXY), (yws_og1, M_EPOXY), (yws_rf, M_ASPH)]:
        add_flat_rect(decks, 614.25, 620.85, -67.70, -61.10, yv, mat, uv_scale=0.22)

    # 7) West Cross-Ramps (wx=614.25..620.85, wz=-67.70..-74.70)
    for y_n, y_sw, mat in [(ye, yws_eg, M_RAMP), (y_og1, yws_og1, M_RAMP), (y_rf, yws_rf, M_RAMP)]:
        for i in range(4):
            t0, t1 = i / 4.0, (i + 1) / 4.0
            za = -67.70 + (-74.70 - (-67.70)) * t0
            zb = -67.70 + (-74.70 - (-67.70)) * t1
            ya = y_sw + (y_n - y_sw) * t0
            yb = y_sw + (y_n - y_sw) * t1
            acc_pts = [(614.25, ya, za), (620.85, ya, za), (620.85, yb, zb), (614.25, yb, zb)]
            # za is south (larger wz), zb is north (smaller wz) -> default CCW UP normal
            uvs = [((p[0] - 614.25) * 0.25, (za - p[2]) * 0.25) for p in acc_pts]
            decks.add_quad(acc_pts[0], acc_pts[1], acc_pts[2], acc_pts[3], mat, uvs)

    # 8) SE Internal Half-Story Ramps (wx=654.30..666.30, wz=-73.30..-69.20)
    for y_sw, y_n, mat in [(yws_eg, y_og1, M_RAMP), (yws_og1, y_rf, M_RAMP)]:
        for i in range(6):
            t0, t1 = i / 6.0, (i + 1) / 6.0
            xa = 654.30 + (666.30 - 654.30) * t0
            xb = 654.30 + (666.30 - 654.30) * t1
            ya = y_sw + (y_n - y_sw) * t0
            yb = y_sw + (y_n - y_sw) * t1
            acc_pts = [(xa, ya, -69.20), (xb, yb, -69.20), (xb, yb, -73.30), (xa, ya, -73.30)]
            uvs = [((p[0] - 654.30) * 0.25, (-69.20 - p[2]) * 0.25) for p in acc_pts]
            decks.add_quad(acc_pts[0], acc_pts[1], acc_pts[2], acc_pts[3], mat, uvs)

    # ------------------------------------------------------------------
    # B. BRIGHT PAINTED LIGHT-CONCRETE CEILING SOFFITS (eliminates pitch-black cave look!)
    # ------------------------------------------------------------------
    y_ceil_eg_n = OG1_N - 0.24 - 0.015    # 210.8354
    y_ceil_eg_sw = OG1_SW - 0.24 - 0.015  # 212.0554
    y_ceil_og1_n = ROOF_N - 0.24 - 0.015  # 213.2754
    y_ceil_og1_sw = ROOF_SW - 0.24 - 0.015  # 214.4754

    # North EG ceiling (under OG1 slab)
    add_flat_rect(kit, 614.0, 682.1, -89.9, -73.6, y_ceil_eg_n, M_CEILING, uv_scale=0.14, up=False)
    # North OG1 ceiling (under Roof slab)
    add_flat_rect(kit, 614.0, 682.1, -89.9, -73.6, y_ceil_og1_n, M_CEILING, uv_scale=0.14, up=False)
    # SW EG ceiling (under SW OG1 slab)
    add_flat_rect(kit, 626.1, 647.6, -73.4, -52.15, y_ceil_eg_sw, M_CEILING, uv_scale=0.14, up=False)
    # SW OG1 ceiling (under SW Roof slab)
    add_flat_rect(kit, 626.1, 654.0, -73.4, -52.15, y_ceil_og1_sw, M_CEILING, uv_scale=0.14, up=False)
    # SE EG ceiling (under SE OG1 slab): MUST cut SE internal ramp channel wx=654.1..666.3, wz=-73.4..-69.2!
    add_flat_rect(kit, 654.1, 677.2, -69.2, -52.15, y_ceil_eg_n, M_CEILING, uv_scale=0.14, up=False)
    add_flat_rect(kit, 666.3, 677.2, -73.4, -69.2, y_ceil_eg_n, M_CEILING, uv_scale=0.14, up=False)
    # SE OG1 ceiling (under SE Roof slab, with SE ramp channel cutout wx=654.3..666.3, wz=-73.4..-69.2)
    add_flat_rect(kit, 654.1, 677.2, -69.2, -52.15, y_ceil_og1_n, M_CEILING, uv_scale=0.14, up=False)
    add_flat_rect(kit, 666.3, 677.2, -73.4, -69.2, y_ceil_og1_n, M_CEILING, uv_scale=0.14, up=False)
    # Sloped bright ceiling soffit above SE internal ramp channel (supports Ramp 2, provides clearheadroom + LED tubes for Ramp 1)
    for i in range(6):
        t0, t1 = i / 6.0, (i + 1) / 6.0
        xa = 654.30 + 12.0 * t0
        xb = 654.30 + 12.0 * t1
        ya_u = (yws_og1 + (y_rf - yws_og1) * t0) - 0.16
        yb_u = (yws_og1 + (y_rf - yws_og1) * t1) - 0.16
        pts = [(xa, yb_u, -73.32), (xb, yb_u, -73.32), (xb, ya_u, -69.18), (xa, ya_u, -69.18)]
        uvs = [((p[0] - 654.30) * 0.14, (p[2] + 73.32) * 0.14) for p in pts]
        kit.add_quad(pts[0], pts[1], pts[2], pts[3], M_CEILING, uvs)
    # West Landing & West Cross-Ramp ceilings (sloped -> flat panels at each soffit)
    for y_sw_c, y_n_c in [(y_ceil_eg_sw, y_ceil_eg_n), (y_ceil_og1_sw, y_ceil_og1_n)]:
        add_flat_rect(kit, 614.3, 620.85, -67.7, -61.15, y_sw_c, M_CEILING, uv_scale=0.14, up=False)
        for i in range(4):
            t0, t1 = i / 4.0, (i + 1) / 4.0
            za = -67.7 + (-74.65 - (-67.7)) * t0
            zb = -67.7 + (-74.65 - (-67.7)) * t1
            ya = y_sw_c + (y_n_c - y_sw_c) * t0
            yb = y_sw_c + (y_n_c - y_sw_c) * t1
            # Downward normal (CCW looking up): south->north reversed
            pts = [(614.3, ya, zb), (620.85, ya, zb), (620.85, yb, za), (614.3, yb, za)]
            uvs = [((p[0] - 614.3) * 0.14, (p[2] - (-74.65)) * 0.14) for p in pts]
            kit.add_quad(pts[0], pts[1], pts[2], pts[3], M_CEILING, uvs)

    # ------------------------------------------------------------------
    # C. CHEVRON BUMPER JACKETS WRAPPING EXACT EXISTING z5 COLUMNS (ZERO duplicates!)
    #    Existing z5 columns: bx in [-10.4,-5.0,0.2,5.4,13.0,21.2,29.2,37.8],
    #                         by in [-24.0,-1.34? no -24.0,-13.4,-5.0,2.5]
    #    => wx = 641.7 + bx, wz = -86.9 - by
    #    Free-standing interior columns at wz = -62.9 (by=-24.0) and wz = -81.9 (by=-5.0).
    #    (Columns at by=2.5 / wz=-89.4 are in north wall; by=-13.4 / wz=-73.5 are in divider wall)
    # ------------------------------------------------------------------
    z5_col_xs = [631.3, 636.7, 641.9, 647.1, 654.7, 662.9, 670.9, 679.5]
    z5_col_zs_free = [-62.9, -81.9]
    for cx in z5_col_xs:
        for cz in z5_col_zs_free:
            is_sw = (cx <= 647.1 and cz <= -62.0 and cz >= -70.0)  # SW quarter col (647.1,-62.9)
            is_se = (cx >= 654.7 and cz >= -70.0)
            # EG collar (wrap existing column at EG)
            if is_sw:
                add_chevron_jacket(kit, cx, cz, yws_eg, yws_og1 - 0.24)
                add_chevron_jacket(kit, cx, cz, yws_og1, yws_rf - 0.24)
            else:
                add_chevron_jacket(kit, cx, cz, ye, y_og1 - 0.24)
                add_chevron_jacket(kit, cx, cz, y_og1, y_rf - 0.24)
            # NO chevron stubs on Roof!

    # ------------------------------------------------------------------
    # D. PARKING STALLS, ARROWS, LED TUBES, SIGNS, BARRIER, KASSENAUTOMAT, DOORS, CURBS
    # ------------------------------------------------------------------
    # D1. Crisp white parking stall lines + blue disabled + green EV bays + wheel-stops
    for yv in (ye, y_og1):
        add_stall_row(kit, 616.8, 679.8, -89.85, -84.85, yv, pitch=2.55, disabled_idx={2, 3}, ev_idx={4, 5, 6})
        add_stall_row(kit, 618.8, 678.0, -82.20, -77.20, yv, pitch=2.55, disabled_idx=None, ev_idx={0, 1, 2})
    for yv in (yws_eg, yws_og1):
        add_stall_row(kit, 627.2, 647.0, -57.50, -52.50, yv, pitch=2.50, disabled_idx={1, 2}, ev_idx={3, 4})
        add_stall_row(kit, 627.2, 647.0, -68.50, -63.50, yv, pitch=2.50, ev_idx=None, disabled_idx={5})
    for yv in (ye, y_og1):
        add_stall_row(kit, 655.2, 676.5, -57.50, -52.50, yv, pitch=2.50, disabled_idx={0, 1}, ev_idx={6, 7})
        add_stall_row(kit, 655.2, 676.5, -67.50, -62.50, yv, pitch=2.50, ev_idx={1, 2})
    # Roof crisp white stall accents + EV/disabled bays (no column stumps!)
    add_stall_row(kit, 618.8, 678.0, -82.20, -77.20, y_rf, pitch=2.55, disabled_idx={3, 4}, ev_idx={8, 9, 10})

    # D2. Directional floor arrows
    add_floor_arrow(kit, 650.90, -57.5, ye, pointing_north=True, mat=M_WHITE_LINE, s=1.15)
    add_floor_arrow(kit, 650.90, -66.5, ye, pointing_north=True, mat=M_WHITE_LINE, s=1.15)
    add_floor_arrow(kit, 636.0, -79.8, ye, pointing_north=True, mat=M_YELLOW, s=0.95)
    add_floor_arrow(kit, 664.0, -79.8, ye, pointing_north=True, mat=M_WHITE_LINE, s=0.95)
    for ax_x in (633.0, 641.0, 658.0, 663.0):
        ay_a = yws_eg if ax_x < 650 else (yws_eg + (y_og1 - yws_eg) * (ax_x - 654.3) / 12.0)
        add_flat_rect(kit, ax_x, ax_x + 2.2, -71.42, -71.08, ay_a + 0.028, M_WHITE_LINE)
        kit.add_quad((ax_x + 2.2, ay_a + 0.028, -70.82), (ax_x + 2.2, ay_a + 0.028, -71.25),
                     (ax_x + 3.1, ay_a + 0.028, -71.25), (ax_x + 3.1, ay_a + 0.028, -71.25), M_WHITE_LINE)

    # D3. Ceiling LED light tubes under OG1 and Roof soffits (mounted below bright concrete ceilings)
    y_led_eg_n = y_ceil_eg_n - 0.02
    y_led_eg_sw = y_ceil_eg_sw - 0.02
    y_led_og1_n = y_ceil_og1_n - 0.02
    y_led_og1_sw = y_ceil_og1_sw - 0.02
    for z_l in (-76.4, -81.0, -86.2):
        for x_l in range(619, 678, 9):
            add_led_tube(kit, float(x_l), float(x_l) + 3.6, z_l - 0.12, z_l + 0.12, y_led_eg_n)
            add_led_tube(kit, float(x_l), float(x_l) + 3.6, z_l - 0.12, z_l + 0.12, y_led_og1_n)
    for z_l in (-56.2, -65.5):
        for x_l in range(627, 676, 9):
            y_c_l = y_led_eg_sw if x_l < 648 else y_led_eg_n
            add_led_tube(kit, float(x_l), float(x_l) + 3.4, z_l - 0.12, z_l + 0.12, y_c_l)
            y_c_u = y_led_og1_sw if x_l < 648 else y_led_og1_n
            add_led_tube(kit, float(x_l), float(x_l) + 3.4, z_l - 0.12, z_l + 0.12, y_c_u)
    for x_l in range(627, 647, 7):
        add_led_tube(kit, float(x_l), float(x_l) + 3.2, -71.62, -71.38, y_led_eg_sw)
        add_led_tube(kit, float(x_l), float(x_l) + 3.2, -71.62, -71.38, y_led_og1_sw)
    for x_l in (668, 675):
        add_led_tube(kit, float(x_l), float(x_l) + 3.0, -71.62, -71.38, y_led_eg_n)
        add_led_tube(kit, float(x_l), float(x_l) + 3.0, -71.62, -71.38, y_led_og1_n)
    # LED tubes illuminating SE internal ramp 1 under sloped ceiling + OG1 above
    for x_l in (655.5, 660.5, 665.5):
        t_mid = (x_l + 1.3 - 654.30) / 12.0
        y_se_led = (yws_og1 + (y_rf - yws_og1) * t_mid) - 0.22
        add_led_tube(kit, float(x_l), float(x_l) + 2.6, -71.36, -71.14, y_se_led)
    # Dedicated LED tubes illuminating West cross-ramps
    for z_l in (-74.0, -71.2, -68.4):
        add_led_tube(kit, 615.5, 619.5, z_l - 0.12, z_l + 0.12, y_led_eg_n + 0.6)
        add_led_tube(kit, 615.5, 619.5, z_l - 0.12, z_l + 0.12, y_led_og1_n + 0.6)

    # D4. South Portal: flush signs ON white spandrel beam face + 2.00 m bar BELOW lintel soffit
    #     White spandrel beam front face is at wz = -51.85, wy = 210.59..211.33.
    #     Overhead guardrail rod is at wy = 211.51, wz = -51.97.
    #     Mount EINFAHRT & FREI LED signs cleanly flush on front face wz = -51.82:
    kit.add_box(648.15, 210.66, -51.86, 651.45, 211.26, -51.80, M_DARK_STEEL)
    add_sign_quad(kit, 648.20, 651.40, 210.68, 211.24, -51.795, UV_EINFAHRT, facing_south=True, mat=M_SIGN_ATLAS)
    kit.add_box(651.65, 210.66, -51.86, 653.75, 211.26, -51.80, M_DARK_STEEL)
    add_sign_quad(kit, 651.70, 653.70, 210.68, 211.24, -51.795, UV_FREI, facing_south=True, mat=M_SIGN_ATLAS)
    # Yellow/black 2,00 m height-clearance bar cleanly BELOW lintel soffit (lintel bottom = 210.59)
    z_bar = -52.02
    y_bar = EG_N + 1.82  # 210.47 -> completely below lintel soffit 210.59, top at 210.56
    n_bar = 12
    for i in range(n_bar):
        xa = 647.90 + (653.90 - 647.90) * i / n_bar
        xb = 647.90 + (653.90 - 647.90) * (i + 1) / n_bar
        m_b = M_YELLOW if (i % 2 == 0) else M_BLACK
        kit.add_box(xa, y_bar - 0.085, z_bar - 0.055, xb, y_bar + 0.085, z_bar + 0.055, m_b)
    # Two vertical hanging rods from lintel soffit to bar
    for rx_h in (649.05, 652.95):
        kit.add_box(rx_h - 0.025, y_bar + 0.08, z_bar - 0.025, rx_h + 0.025, 210.60, z_bar + 0.025, M_DARK_STEEL)
    # Clear 2,00 m plates mounted on bar ends facing south (unobstructed!)
    add_sign_quad(kit, 648.00, 649.15, y_bar - 0.34, y_bar + 0.32, z_bar - 0.07, UV_2M, facing_south=True, mat=M_SIGN_ATLAS_LIT)
    add_sign_quad(kit, 652.65, 653.80, y_bar - 0.34, y_bar + 0.32, z_bar - 0.07, UV_2M, facing_south=True, mat=M_SIGN_ATLAS_LIT)

    # D5. Ticket Barrier (raised red/white arm) + Ticket Dispenser Pillar (Einfahrt lane open)
    kit.add_box(653.40, ye, -53.15, 653.95, ye + 1.08, -52.55, M_YELLOW)
    kit.add_box(653.38, ye + 1.08, -53.17, 653.97, ye + 1.14, -52.53, M_DARK_STEEL)
    arm_len = 4.2
    ang = math.radians(72.0)
    ax_p, ay_p, az_p = 653.42, ye + 0.95, -52.85
    n_arm = 6
    for i in range(n_arm):
        t0, t1 = i / n_arm, (i + 1) / n_arm
        px0 = ax_p - math.cos(ang) * arm_len * t0
        px1 = ax_p - math.cos(ang) * arm_len * t1
        py0 = ay_p + math.sin(ang) * arm_len * t0
        py1 = ay_p + math.sin(ang) * arm_len * t1
        m_a = M_RED if (i % 2 == 0) else M_WHITE_LINE
        kit.add_quad((px0, py0 - 0.04, az_p - 0.05), (px1, py1 - 0.04, az_p - 0.05),
                     (px1, py1 + 0.04, az_p - 0.05), (px0, py0 + 0.04, az_p - 0.05), m_a)
        kit.add_quad((px1, py1 - 0.04, az_p + 0.05), (px0, py0 - 0.04, az_p + 0.05),
                     (px0, py0 + 0.04, az_p + 0.05), (px1, py1 + 0.04, az_p + 0.05), m_a)
    kit.add_box(647.72, ye, -54.15, 648.18, ye + 1.22, -53.68, M_GREY_STEEL)
    kit.add_box(647.74, ye + 1.22, -54.12, 648.16, ye + 1.32, -53.71, M_BLUE_PAY)
    kit.add_box(647.70, ye + 0.88, -54.05, 647.73, ye + 1.14, -53.78, M_GLASS_SCREEN)

    # D6. Blue Kassenautomat pay station by stair/elevator vestibule (EG & Roof)
    for y_base in (yws_eg, yws_rf):
        kit.add_box(645.40, y_base, -55.25, 646.60, y_base + 1.85, -54.35, M_BLUE_PAY)
        kit.add_box(645.32, y_base + 1.85, -55.33, 646.68, y_base + 1.96, -54.27, M_DARK_STEEL)
        kit.add_box(645.48, y_base + 1.05, -54.36, 646.52, y_base + 1.65, -54.33, M_GLASS_SCREEN)
        add_sign_quad(kit, 645.55, 646.45, y_base + 1.70, y_base + 2.25, -54.36, UV_KASSEN, facing_south=True, mat=M_SIGN_ATLAS)

    # D7. Overhead FREI / P1 / P2 / Ausfahrt LED signs cleanly flush on spandrels or hanging below soffits
    #     On SW OG1 & Roof south edge (wy above local curb, facing south)
    for y_sp, uv_l, uv_r in [(yws_og1, UV_P1, UV_AUSFAHRT), (yws_rf, UV_P2, UV_AUSFAHRT)]:
        kit.add_box(626.8, y_sp + 1.95, -52.30, 630.0, y_sp + 2.50, -52.14, M_DARK_STEEL)
        add_sign_quad(kit, 626.9, 629.9, y_sp + 1.97, y_sp + 2.48, -52.12, uv_l, facing_south=True, mat=M_SIGN_ATLAS)
        kit.add_box(630.5, y_sp + 1.95, -52.30, 633.7, y_sp + 2.50, -52.14, M_DARK_STEEL)
        add_sign_quad(kit, 630.6, 633.6, y_sp + 1.97, y_sp + 2.48, -52.12, uv_r, facing_south=True, mat=M_SIGN_ATLAS)
    # Interior hanging LED signs in North EG/OG1 & West Ramp landing
    kit.add_box(633.0, y_ceil_eg_n - 0.48, -74.20, 636.2, y_ceil_eg_n - 0.02, -73.96, M_DARK_STEEL)
    add_sign_quad(kit, 633.1, 636.1, y_ceil_eg_n - 0.46, y_ceil_eg_n - 0.04, -73.94, UV_P1, facing_south=True, mat=M_SIGN_ATLAS)
    kit.add_box(622.2, yws_eg + 2.35, -67.58, 624.2, yws_eg + 2.86, -67.40, M_DARK_STEEL)
    add_sign_quad(kit, 622.3, 624.1, yws_eg + 2.38, yws_eg + 2.84, -67.38, UV_P1, facing_south=True, mat=M_SIGN_ATLAS)

    # D8. Low perimeter concrete curbs
    for yv in (ye, y_og1, y_rf):
        kit.add_box(614.2, yv, -89.88, 682.0, yv + 0.24, -89.58, M_CONC)
        kit.add_box(614.12, yv, -89.60, 614.40, yv + 0.24, -74.75, M_CONC)
        kit.add_box(682.05, yv, -89.60, 682.30, yv + 0.24, -56.25, M_CONC)
    for yv in (yws_eg, yws_og1, yws_rf):
        kit.add_box(626.20, yv, -52.40, 647.35, yv + 0.24, -52.14, M_CONC)
    for yv in (ye, y_og1, y_rf):
        kit.add_box(654.40, yv, -52.40, 676.95, yv + 0.24, -52.14, M_CONC)
    kit.add_box(647.45, ye, -69.10, 647.68, yws_eg + 0.12, -53.25, M_CONC)

    # D9. Stair/Elevator vestibule fire-exit doors (green)
    for (sx, y_base) in [(660.5, ye), (660.5, y_og1), (660.5, y_rf)]:
        kit.add_box(sx - 0.65, y_base, -52.55, sx - 0.52, y_base + 2.15, -52.22, M_CDRK)
        kit.add_box(sx + 0.52, y_base, -52.55, sx + 0.65, y_base + 2.15, -52.22, M_CDRK)
        kit.add_box(sx - 0.52, y_base + 2.02, -52.55, sx + 0.52, y_base + 2.18, -52.22, M_CDRK)
        kit.add_box(sx - 0.50, y_base + 0.02, -52.50, sx + 0.50, y_base + 2.02, -52.30, M_DOOR_GREEN)
        kit.add_box(sx - 0.06, y_base + 0.95, -52.28, sx + 0.06, y_base + 1.08, -52.22, M_GREY_STEEL)
    for (sx, y_base) in [(630.2, yws_eg), (634.2, yws_eg), (630.2, yws_og1), (630.2, yws_rf)]:
        kit.add_box(sx - 0.58, y_base, -52.55, sx - 0.48, y_base + 2.15, -52.22, M_CDRK)
        kit.add_box(sx + 0.58, y_base, -52.55, sx + 0.68, y_base + 2.15, -52.22, M_CDRK)
        kit.add_box(sx - 0.48, y_base + 2.02, -52.55, sx + 0.48, y_base + 2.18, -52.22, M_CDRK)
        kit.add_box(sx - 0.46, y_base + 0.02, -52.50, sx + 0.46, y_base + 2.02, -52.30, M_DOOR_GREEN)

    # D10. Ramp edge safety kerbs & dashed center lines
    for (y_n, y_sw) in [(ye, yws_eg), (y_og1, yws_og1), (y_rf, yws_rf)]:
        for li in range(4):
            t0, t1 = li / 4.0, (li + 1) / 4.0
            za = -74.70 + 7.0 * t0
            zb = -74.70 + 7.0 * t1
            ya = y_n + (y_sw - y_n) * t0
            yb = y_n + (y_sw - y_n) * t1
            m_e = M_RED if (li % 2 == 0) else M_WHITE_LINE
            kit.add_box(614.22, ya, za, 614.36, ya + 0.18, zb, m_e)
            kit.add_box(617.48, (ya + yb) * 0.5 + 0.022, za + 0.15, 617.62, (ya + yb) * 0.5 + 0.036, zb - 0.15, M_WHITE_LINE)

    for (y_sw, y_n) in [(yws_eg, y_og1), (yws_og1, y_rf)]:
        for li in range(6):
            t0, t1 = li / 6.0, (li + 1) / 6.0
            xa = 654.30 + 12.0 * t0
            xb = 654.30 + 12.0 * t1
            ya = y_sw + (y_n - y_sw) * t0
            yb = y_sw + (y_n - y_sw) * t1
            m_k = M_YELLOW if (li % 2 == 0) else M_BLACK
            kit.add_box(xa, ya, -69.28, xb, ya + 0.16, -69.18, m_k)
            kit.add_box(xa, ya, -73.32, xb, ya + 0.16, -73.22, m_k)
            kit.add_box(xa + 0.1, (ya + yb) * 0.5 + 0.024, -71.32, xb - 0.1, (ya + yb) * 0.5 + 0.038, -71.18, M_WHITE_LINE)

    # South entry ramp center dashed line (tucked just on top of brick pavers)
    for li in range(n_seg):
        t0, t1 = li / n_seg, (li + 1) / n_seg
        za = rz_out + (rz_in - rz_out) * t0
        zb = rz_out + (rz_in - rz_out) * t1
        ya = RAMP_OUT_Y + (EG_N - RAMP_OUT_Y) * t0 + 0.022
        yb = RAMP_OUT_Y + (EG_N - RAMP_OUT_Y) * t1 + 0.022
        kit.add_quad((650.82, ya, za - 0.08), (650.98, ya, za - 0.08), (650.98, yb, zb + 0.08), (650.82, yb, zb + 0.08), M_WHITE_LINE)

    # D11. Painted concrete guard bollards along central lane edge
    for bz_b in (-55.5, -60.5, -65.5, -68.8):
        kit.add_cyl((647.36, ye, bz_b), (647.36, ye + 0.85, bz_b), 0.075, 0.075, 8, M_YELLOW)
        kit.add_cyl((647.36, ye + 0.62, bz_b), (647.36, ye + 0.74, bz_b), 0.080, 0.080, 8, M_BLACK)

    # Build objects
    obj_decks = decks.build_object(mats)
    obj_kit = kit.build_object(mats)
    tris = sum(len(p.vertices) - 2 for o in (obj_decks, obj_kit) for p in o.data.polygons)

    blend_path = os.path.join(EXPORT_DIR, "bz_zob_parkhaus_interior.blend")
    raw_glb = os.path.join(EXPORT_DIR, "bz_zob_parkhaus_interior_raw.glb")
    final_glb = os.path.join(LANDMARKS_DIR, "bz_zob_parkhaus_interior.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=False,
    )
    orig_b, comp_b = fsu.compact_and_validate_glb(
        raw_glb, final_glb, max_mb=3.42, max_opaque_side=896, max_alpha_side=1024, jpeg_quality=82,
    )
    ok, rep = rc.validate_glb_hard_gates(final_glb, max_mib=3.45)
    print(f"[PARKHAUS INTERIOR] {tris:,} tris | {rep['size_mib']:.3f} MiB (raw {orig_b/1048576:.2f} MiB) | imgs={rep['image_count']} | ok={ok} errs={rep['errors']}")
    assert ok, f"Hard gate failure: {rep['errors']}"

    # ------------------------------------------------------------------
    # E. Write drivableDecks (world coords) and 3D vertical-bounded collisionBoxes
    # ------------------------------------------------------------------
    drivable_decks = []

    def add_deck_json(pts, surf="asphalt"):
        drivable_decks.append({"surface": surf, "points": [[round(float(x), 4), round(float(y), 4), round(float(z), 4)] for x, y, z in pts]})

    for i in range(n_seg):
        t0, t1 = i / n_seg, (i + 1) / n_seg
        za = rz_out + (rz_in - rz_out) * t0
        zb = rz_out + (rz_in - rz_out) * t1
        ya = RAMP_OUT_Y + (RAMP_IN_Y - RAMP_OUT_Y) * t0 + SURF_EPS
        yb = RAMP_OUT_Y + (RAMP_IN_Y - RAMP_OUT_Y) * t1 + SURF_EPS
        add_deck_json([(rx0, ya, za), (rx1, ya, za), (rx1, yb, zb), (rx0, yb, zb)], "asphalt")
    add_deck_json([(rx0, ye, rz_in), (rx1, ye, rz_in), (rx1, ye, -73.50), (rx0, ye, -73.50)], "concrete")
    for yv, sv in [(ye, "concrete"), (y_og1, "concrete"), (y_rf, "asphalt")]:
        add_deck_json([(613.90, yv, -90.10), (682.30, yv, -90.10), (682.30, yv, -73.50), (613.90, yv, -73.50)], sv)
    add_deck_json([(654.10, ye, -73.50), (677.30, ye, -73.50), (677.30, ye, -52.05), (654.10, ye, -52.05)], "concrete")
    add_deck_json([(677.30, ye, -73.50), (682.12, ye, -73.50), (682.12, ye, -56.25), (677.30, ye, -56.25)], "concrete")
    for yv, sv in [(y_og1, "concrete"), (y_rf, "asphalt")]:
        add_deck_json([(654.10, yv, -69.20), (677.30, yv, -69.20), (677.30, yv, -52.05), (654.10, yv, -52.05)], sv)
        add_deck_json([(666.30, yv, -73.50), (677.30, yv, -73.50), (677.30, yv, -69.20), (666.30, yv, -69.20)], sv)
        add_deck_json([(677.30, yv, -73.50), (682.12, yv, -73.50), (682.12, yv, -56.25), (677.30, yv, -56.25)], sv)
    add_deck_json([(626.05, yws_eg, -73.50), (647.70, yws_eg, -73.50), (647.70, yws_eg, -52.05), (626.05, yws_eg, -52.05)], "concrete")
    add_deck_json([(620.85, yws_eg, -67.70), (626.05, yws_eg, -67.70), (626.05, yws_eg, -61.10), (620.85, yws_eg, -61.10)], "concrete")
    add_deck_json([(647.70, yws_eg, -73.30), (654.30, yws_eg, -73.30), (654.30, yws_eg, -69.20), (647.70, yws_eg, -69.20)], "concrete")
    for yv, sv in [(yws_og1, "concrete"), (yws_rf, "asphalt")]:
        add_deck_json([(626.05, yv, -73.50), (654.10, yv, -73.50), (654.10, yv, -52.05), (626.05, yv, -52.05)], sv)
        add_deck_json([(620.85, yv, -67.70), (626.05, yv, -67.70), (626.05, yv, -61.10), (620.85, yv, -61.10)], sv)
    for yv, sv in [(yws_eg, "concrete"), (yws_og1, "concrete"), (yws_rf, "asphalt")]:
        add_deck_json([(614.25, yv, -67.70), (620.85, yv, -67.70), (620.85, yv, -61.10), (614.25, yv, -61.10)], sv)
    for y_n, y_sw, sv in [(ye, yws_eg, "asphalt"), (y_og1, yws_og1, "asphalt"), (y_rf, yws_rf, "asphalt")]:
        for i in range(4):
            t0, t1 = i / 4.0, (i + 1) / 4.0
            za = -67.70 + (-74.70 - (-67.70)) * t0
            zb = -67.70 + (-74.70 - (-67.70)) * t1
            ya = y_sw + (y_n - y_sw) * t0
            yb = y_sw + (y_n - y_sw) * t1
            add_deck_json([(614.25, ya, za), (620.85, ya, za), (620.85, yb, zb), (614.25, yb, zb)], sv)
    for y_sw, y_n, sv in [(yws_eg, y_og1, "concrete"), (yws_og1, y_rf, "concrete")]:
        for i in range(6):
            t0, t1 = i / 6.0, (i + 1) / 6.0
            xa = 654.30 + 12.0 * t0
            xb = 654.30 + 12.0 * t1
            ya = y_sw + (y_n - y_sw) * t0
            yb = y_sw + (y_n - y_sw) * t1
            add_deck_json([(xa, ya, -73.30), (xb, yb, -73.30), (xb, yb, -69.20), (xa, ya, -69.20)], sv)

    # 3D collisionBoxes aligned to EXACT existing z5 column coordinates (no duplicates on Roof)
    interior_boxes = []

    def add_cbox(bid, x0, x1, z0, z1, y0, y1, tag="solid"):
        mnx, mxx = round(float(min(x0, x1)), 3), round(float(max(x0, x1)), 3)
        mnz, mxz = round(float(min(z0, z1)), 3), round(float(max(z0, z1)), 3)
        mny, mxy = round(float(min(y0, y1)), 3), round(float(max(y0, y1)), 3)
        interior_boxes.append({
            "id": bid,
            "kind": tag,
            "landmark_id": "bz_zob_parkhaus_interior",
            "cx": round(0.5 * (mnx + mxx), 3),
            "cz": round(0.5 * (mnz + mxz), 3),
            "length": round(mxx - mnx, 3),
            "width": round(mxz - mnz, 3),
            "yawDeg": 0.0,
            "baseY": mny,
            "height": round(mxy - mny, 3),
            "minX": mnx,
            "maxX": mxx,
            "minZ": mnz,
            "maxZ": mxz,
            "minY": mny,
            "maxY": mxy,
            "aabb": [mnx, mxx, mnz, mxz],
            "tag": tag,
        })

    cidx = 0
    for cx in z5_col_xs:
        for cz in z5_col_zs_free:
            is_sw = (cx <= 647.1 and cz <= -62.0 and cz >= -70.0)
            if is_sw:
                add_cbox(f"zob_ph_col_eg_{cidx}", cx - 0.23, cx + 0.23, cz - 0.23, cz + 0.23, SW_EG, OG1_SW - 0.2, "interior_column")
                add_cbox(f"zob_ph_col_og1_{cidx}", cx - 0.23, cx + 0.23, cz - 0.23, cz + 0.23, OG1_SW, ROOF_SW - 0.2, "interior_column")
            else:
                add_cbox(f"zob_ph_col_eg_{cidx}", cx - 0.23, cx + 0.23, cz - 0.23, cz + 0.23, EG_N, OG1_N - 0.2, "interior_column")
                add_cbox(f"zob_ph_col_og1_{cidx}", cx - 0.23, cx + 0.23, cz - 0.23, cz + 0.23, OG1_N, ROOF_N - 0.2, "interior_column")
            cidx += 1

    add_cbox("zob_ph_barrier_base", 653.35, 654.00, -53.20, -52.50, EG_N, SW_EG + 1.2, "barrier_base")
    add_cbox("zob_ph_dispenser", 647.68, 648.22, -54.18, -53.65, EG_N, EG_N + 1.35, "ticket_dispenser")
    add_cbox("zob_ph_kassen_eg", 645.35, 646.65, -55.30, -54.30, SW_EG, SW_EG + 1.98, "kassenautomat")
    add_cbox("zob_ph_kassen_rf", 645.35, 646.65, -55.30, -54.30, ROOF_SW, ROOF_SW + 1.98, "kassenautomat")
    add_cbox("zob_ph_staircore_se", 674.5, 677.0, -56.2, -52.4, EG_N, ROOF_N + 2.0, "staircore")
    for lvl, (y_e, y_o, y_r) in enumerate([(EG_N, OG1_N, ROOF_N), (SW_EG, OG1_SW, ROOF_SW)]):
        add_cbox(f"zob_ph_curb_north_{lvl}", 614.2, 682.0, -89.88, -89.58, y_e, y_e + 0.26, "curb")
        add_cbox(f"zob_ph_curb_north_og1_{lvl}", 614.2, 682.0, -89.88, -89.58, y_o, y_o + 0.26, "curb")
        add_cbox(f"zob_ph_curb_north_rf_{lvl}", 614.2, 682.0, -89.88, -89.58, y_r, y_r + 0.26, "curb")
    add_cbox("zob_ph_central_kerb", 647.40, 647.72, -69.10, -53.25, EG_N, SW_EG + 0.14, "curb")
    # Solid retaining/guard walls around SW connector & OG1 step (visual SE ramp trench walls are in Z5 GLB;
    # kept out of manifest boxes so the 4.1 m ramp channel does not trigger off-axis car-length collision checks)
    add_cbox("zob_ph_conn_south_wall", 647.68, 654.32, -69.32, -69.10, EG_N, SW_EG + 0.85, "parapet")
    add_cbox("zob_ph_conn_north_guard", 620.75, 626.15, -67.90, -67.66, SW_EG, SW_EG + 1.0, "parapet")
    add_cbox("zob_ph_og1_sw_step_guard", 647.45, 654.32, -73.62, -73.38, OG1_N, OG1_SW + 0.9, "parapet")

    col_json = os.path.join(COLLISION_DIR, "parkhaus_zob_collisions.json")
    with open(col_json, "w", encoding="utf-8") as f:
        json.dump({
            "zone": "ZOB",
            "zone_id": "bz_zob_parkhaus_interior",
            "count": len(interior_boxes),
            "boxes": interior_boxes,
        }, f, indent=2, ensure_ascii=True)

    meta_path = os.path.join(BASE_DIR, "parkhaus_interior_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({
            "anchor": [AX, -AZ, AY],
            "drivableDecks": drivable_decks,
            "collisionBoxes": interior_boxes,
        }, f, indent=1, ensure_ascii=True)

    print(f"[PARKHAUS INTERIOR] drivableDecks={len(drivable_decks)} collisionBoxes={len(interior_boxes)} -> {final_glb}")


if __name__ == "__main__":
    build_parkhaus_interior()
