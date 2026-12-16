# -*- coding: utf-8 -*-
"""
Генератор модульных тюнинг-комплектов, аэродинамических обвесов, выхлопных систем
и 18" спортивных колёс BBS LM + Big Brake Kit для VW Passat B5 GP (3BG) — Ревизия 2 (полировка фитмента и полигонажа).

Все детали моделируются строго по реальной сетке docs/game_assets/passat3bg_lod0.glb
с использованием живого BVHTree-прилегания и параметрических поверхностей кузова 3BG:
  - passat3bg_kit_lip.glb            — изогнутый спойлер-лип Votex/M3 на кромку багажника
  - passat3bg_kit_gt_wing.glb        — карбоновое GT-антикрыло профиля NACA со стойками swan-neck (с вырезами облегчения)
  - passat3bg_kit_widebody.glb       — расширители арок (4 шт.) + пороги Rieger/Votex с реальным воздухозаборником + передний сплиттер/канарды
  - passat3bg_kit_diffuser.glb       — влитой карбоновый задний диффузор Вентури с 5 плавниками и кожухами выхлопных тоннелей
  - passat3bg_kit_exhaust_big.glb    — спортивный выхлоп 120мм обожжённый титан (N1 cannon, полностью закрывает стоковые патрубки TDI)
  - passat3bg_kit_exhaust_dual.glb   — раздвоенный (L+R) спортивный выхлоп 104мм полированная сталь
  - passat3bg_kit_exhaust_quad_w8.glb— заводской Passat W8 4.0L (2×2 овал хром) + шильдик W8 4MOTION (чисто перекрывает TDI) + хром-решётка W8
  - passat3bg_kit_wheel_18.glb       — 18" BBS LM 225/40 R18 deep-dish (тёмно-титановые Y-спицы, зеркальная полка, 20 болтов) + невращающийся BrakeAssembly

Запуск строго headless:
  nice -n 15 blender --background --python models/tuning_passat3bg/build_passat3bg_bodykits.py
"""

import json
import math
import os
import sys
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

REPO_DIR = "/home/user/Documents/driving-simulator.blend"
PASSAT_SRC_DIR = os.path.join(REPO_DIR, "models", "vw_passat_b5_gp_3bg")
GLB_REF_PATH = os.path.join(REPO_DIR, "docs", "game_assets", "passat3bg_lod0.glb")
OUT_DIR = os.path.join(REPO_DIR, "models", "tuning_passat3bg")
TEX_DIR = os.path.join(OUT_DIR, "textures")
BLEND_OUT = os.path.join(OUT_DIR, "passat3bg_tuning_kits.blend")

if PASSAT_SRC_DIR not in sys.path:
    sys.path.insert(0, PASSAT_SRC_DIR)

import specs as S
import body_surface as BS

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


# ============================================================================
# 1. ГЕНЕРАЦИЯ ПРОЦЕДУРНЫХ PBR-ТЕКСТУР (NumPy -> PNG -> packed in GLB)
# ============================================================================

def _save_np_image(name, rgba_float, colorspace="sRGB", filename=None):
    """Создаёт bpy.data.images из массива (H, W, 4) float32 [0..1], сохраняет PNG и пакует."""
    h, w, _ = rgba_float.shape
    if name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[name])
    img = bpy.data.images.new(name=name, width=w, height=h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    flipped = np.ascontiguousarray(rgba_float[::-1, :, :], dtype=np.float32)
    img.pixels.foreach_set(flipped.ravel())
    if filename:
        fpath = os.path.join(TEX_DIR, filename)
        img.filepath_raw = fpath
        img.file_format = "PNG"
        img.save()
    img.pack()
    return img


def generate_textures():
    """Генерирует чёткие процедурные PBR-текстуры: 2×2 карбон, обожжённый титан, перфорированный тормозной диск."""
    tex = {}

    # --- 1) 2x2 Twill Carbon Fiber (512x512 BaseColor, Roughness, Normal) ---
    sz = 512
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    period = 32.0
    u = (xx % period) / period * 4.0
    v = (yy % period) / period * 4.0
    phase = (np.floor(u) + np.floor(v)) % 4.0
    warp = (phase < 2.0).astype(np.float32)
    fu = (u % 1.0) * 2.0 - 1.0
    fv = (v % 1.0) * 2.0 - 1.0
    micro_u = 0.5 + 0.5 * np.sin(u * math.pi * 6.0)
    micro_v = 0.5 + 0.5 * np.sin(v * math.pi * 6.0)
    arch_warp = np.clip(1.0 - 0.58 * (fu ** 2), 0.22, 1.0) * np.clip(1.0 - 0.16 * (fv ** 2), 0.72, 1.0)
    arch_weft = np.clip(1.0 - 0.58 * (fv ** 2), 0.22, 1.0) * np.clip(1.0 - 0.16 * (fu ** 2), 0.72, 1.0)

    # Глубокий насыщенный карбон с выраженным переливом warp/weft
    val_warp = 0.036 + 0.056 * arch_warp + 0.010 * micro_u
    val_weft = 0.012 + 0.022 * arch_weft + 0.005 * micro_v
    lum = warp * val_warp + (1.0 - warp) * val_weft
    seam_u = np.exp(-((1.0 - np.abs(fu)) / 0.11) ** 2)
    seam_v = np.exp(-((1.0 - np.abs(fv)) / 0.11) ** 2)
    seam = np.clip(seam_u + seam_v, 0.0, 1.0)
    lum = lum * (1.0 - 0.62 * seam)

    c_col = np.zeros((sz, sz, 4), dtype=np.float32)
    c_col[:, :, 0] = lum * 0.95
    c_col[:, :, 1] = lum * 0.98
    c_col[:, :, 2] = lum * 1.05
    c_col[:, :, 3] = 1.0
    tex["carbon_base"] = _save_np_image("Tex_Carbon_Base", c_col, "sRGB", "tex_carbon_base.png")

    rough = warp * (0.12 + 0.08 * (1.0 - arch_warp)) + (1.0 - warp) * (0.28 + 0.10 * (1.0 - arch_weft))
    rough = np.clip(rough + 0.20 * seam, 0.08, 0.65)
    c_rgh = np.zeros((sz, sz, 4), dtype=np.float32)
    c_rgh[:, :, 0] = rough
    c_rgh[:, :, 1] = rough
    c_rgh[:, :, 2] = rough
    c_rgh[:, :, 3] = 1.0
    tex["carbon_rough"] = _save_np_image("Tex_Carbon_Rough", c_rgh, "Non-Color", "tex_carbon_rough.png")

    height = (warp * arch_warp + (1.0 - warp) * arch_weft) * (1.0 - 0.40 * seam)
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    nx, ny, nz = -dx * 2.5, -dy * 2.5, np.ones_like(dx)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    c_nrm = np.zeros((sz, sz, 4), dtype=np.float32)
    c_nrm[:, :, 0] = 0.5 + 0.5 * (nx / nlen)
    c_nrm[:, :, 1] = 0.5 + 0.5 * (ny / nlen)
    c_nrm[:, :, 2] = 0.5 + 0.5 * (nz / nlen)
    c_nrm[:, :, 3] = 1.0
    tex["carbon_norm"] = _save_np_image("Tex_Carbon_Norm", c_nrm, "Non-Color", "tex_carbon_norm.png")

    # --- 2) Burnt Titanium Gradient (256x256) ---
    tsz = 256
    ty, tx = np.mgrid[0:tsz, 0:tsz].astype(np.float32)
    tu = tx / (tsz - 1.0)
    brush = 0.96 + 0.04 * np.sin(ty * 0.9) * np.cos(tx * 0.15)
    t_stops = np.array([0.00, 0.34, 0.55, 0.68, 0.81, 0.92, 1.00], dtype=np.float32)
    r_stops = np.array([0.74, 0.72, 0.78, 0.54, 0.18, 0.10, 0.22], dtype=np.float32)
    g_stops = np.array([0.72, 0.67, 0.56, 0.22, 0.24, 0.40, 0.58], dtype=np.float32)
    b_stops = np.array([0.70, 0.60, 0.28, 0.60, 0.86, 0.96, 0.98], dtype=np.float32)
    t_col = np.zeros((tsz, tsz, 4), dtype=np.float32)
    t_col[:, :, 0] = np.clip(np.interp(tu, t_stops, r_stops) * brush, 0.0, 1.0)
    t_col[:, :, 1] = np.clip(np.interp(tu, t_stops, g_stops) * brush, 0.0, 1.0)
    t_col[:, :, 2] = np.clip(np.interp(tu, t_stops, b_stops) * brush, 0.0, 1.0)
    t_col[:, :, 3] = 1.0
    tex["titanium_base"] = _save_np_image("Tex_Burnt_Titanium", t_col, "sRGB", "tex_burnt_titanium.png")

    # --- 3) Cross-Drilled & Slotted Brake Rotor Texture (512x512) ---
    rsz = 512
    ry, rx = np.mgrid[0:rsz, 0:rsz].astype(np.float32)
    cx_r = (rx / (rsz - 1.0) - 0.5) * 2.0
    cy_r = (ry / (rsz - 1.0) - 0.5) * 2.0
    rad = np.sqrt(cx_r * cx_r + cy_r * cy_r)

    rings = 0.5 + 0.5 * np.sin(rad * 220.0)
    rings2 = 0.5 + 0.5 * np.sin(rad * 610.0 + 1.3)
    steel_val = 0.72 + 0.08 * rings + 0.04 * rings2
    in_pad_zone = (rad >= 0.54) & (rad <= 0.97)
    steel_val = np.where(rad < 0.54, 0.22, steel_val)

    hole_mask = np.zeros_like(rad)
    chamfer_mask = np.zeros_like(rad)
    for g in range(10):
        base_a = 2.0 * math.pi * g / 10.0
        for r_h, da_h in [(0.61, 0.00), (0.71, 0.095), (0.81, 0.195), (0.90, 0.305)]:
            a_h = base_a + da_h
            hx, hy = r_h * math.cos(a_h), r_h * math.sin(a_h)
            d_h = np.sqrt((cx_r - hx) ** 2 + (cy_r - hy) ** 2)
            hole_mask = np.maximum(hole_mask, np.clip((0.025 - d_h) / 0.006, 0.0, 1.0))
            chamfer_mask = np.maximum(chamfer_mask, np.clip((0.035 - d_h) / 0.009, 0.0, 1.0) * (1.0 - hole_mask))

    slot_mask = np.zeros_like(rad)
    for g in range(5):
        base_a = 2.0 * math.pi * (g + 0.5) / 5.0
        for step_k in range(28):
            t_s = step_k / 27.0
            r_s = 0.59 + 0.34 * t_s
            a_s = base_a + 0.26 * t_s
            sx, sy = r_s * math.cos(a_s), r_s * math.sin(a_s)
            d_s = np.sqrt((cx_r - sx) ** 2 + (cy_r - sy) ** 2)
            slot_mask = np.maximum(slot_mask, np.clip((0.011 - d_s) / 0.004, 0.0, 1.0))

    cut_mask = np.clip(hole_mask + 0.85 * slot_mask, 0.0, 1.0)
    rotor_lum = steel_val * (1.0 - 0.94 * cut_mask) + 0.10 * chamfer_mask
    r_col = np.zeros((rsz, rsz, 4), dtype=np.float32)
    r_col[:, :, 0] = np.clip(rotor_lum * 0.99, 0.012, 0.94)
    r_col[:, :, 1] = np.clip(rotor_lum * 0.98, 0.012, 0.93)
    r_col[:, :, 2] = np.clip(rotor_lum * 0.97, 0.012, 0.92)
    r_col[:, :, 3] = 1.0
    tex["rotor_base"] = _save_np_image("Tex_BrakeRotor_Base", r_col, "sRGB", "tex_brake_rotor_base.png")

    r_rgh_val = np.where(in_pad_zone, 0.22 + 0.08 * rings, 0.48)
    r_rgh_val = np.clip(r_rgh_val + 0.65 * cut_mask, 0.14, 0.92)
    r_rgh = np.zeros((rsz, rsz, 4), dtype=np.float32)
    r_rgh[:, :, 0] = r_rgh_val
    r_rgh[:, :, 1] = r_rgh_val
    r_rgh[:, :, 2] = r_rgh_val
    r_rgh[:, :, 3] = 1.0
    tex["rotor_rough"] = _save_np_image("Tex_BrakeRotor_Rough", r_rgh, "Non-Color", "tex_brake_rotor_rough.png")

    r_hgt = 1.0 - cut_mask - 0.25 * chamfer_mask + 0.04 * rings
    rdx = np.roll(r_hgt, -1, axis=1) - np.roll(r_hgt, 1, axis=1)
    rdy = np.roll(r_hgt, -1, axis=0) - np.roll(r_hgt, 1, axis=0)
    rnx, rny, rnz = -rdx * 3.0, -rdy * 3.0, np.ones_like(rdx)
    rlen = np.sqrt(rnx * rnx + rny * rny + rnz * rnz)
    r_nrm = np.zeros((rsz, rsz, 4), dtype=np.float32)
    r_nrm[:, :, 0] = 0.5 + 0.5 * (rnx / rlen)
    r_nrm[:, :, 1] = 0.5 + 0.5 * (rny / rlen)
    r_nrm[:, :, 2] = 0.5 + 0.5 * (rnz / rlen)
    r_nrm[:, :, 3] = 1.0
    tex["rotor_norm"] = _save_np_image("Tex_BrakeRotor_Norm", r_nrm, "Non-Color", "tex_brake_rotor_norm.png")

    return tex


# ============================================================================
# 2. БИБЛИОТЕКА PBR-МАТЕРИАЛОВ (высокий контраст и 100% совпадение Paint)
# ============================================================================

def build_materials(tex):
    """Создаёт реалистичные PBR-материалы с улучшенным контрастом резины, gunmetal, хрома и карбона."""
    mats = {}

    def make_pbr(name, color, metallic=0.0, roughness=0.4, coat=0.0, coat_rough=0.04, spec_ior=0.5):
        if name in bpy.data.materials:
            bpy.data.materials.remove(bpy.data.materials[name])
        m = bpy.data.materials.new(name=name)
        if hasattr(m, "use_nodes"):
            m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = spec_ior
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
        if "Coat Roughness" in bsdf.inputs:
            bsdf.inputs["Coat Roughness"].default_value = coat_rough
        mats[name] = m
        return m

    # Точное совпадение с Paint в docs/game_assets/passat3bg_lod0.glb
    make_pbr("Paint", (0.91, 0.915, 0.905), metallic=0.04, roughness=0.14, coat=1.0, coat_rough=0.03)
    make_pbr("Chrome", (0.96, 0.97, 0.99), metallic=1.0, roughness=0.035)
    make_pbr("ExhaustSteel", (0.66, 0.65, 0.63), metallic=0.92, roughness=0.26)
    make_pbr("ExhaustInnerDark", (0.010, 0.010, 0.012), metallic=0.12, roughness=0.90, spec_ior=0.15)
    make_pbr("SatinBlackABS", (0.018, 0.020, 0.023), metallic=0.04, roughness=0.42, spec_ior=0.28)
    make_pbr("GlossBlack", (0.012, 0.013, 0.016), metallic=0.05, roughness=0.08, coat=0.9, coat_rough=0.04)
    # Тёмно-анодированный фрезерованный алюминий CNC для стоек GT-крыла и крепежа (без белого засвета в профиль!)
    make_pbr("CNCAluminum", (0.055, 0.060, 0.070), metallic=0.84, roughness=0.34)
    # Полированная алмазная полка deep-dish (блестит по всему кругу 360° без тёмного зеркального провала!)
    make_pbr("PolishedAlloyLip", (0.95, 0.96, 0.98), metallic=0.95, roughness=0.11)
    # Спортивный BBS LM Gunmetal-Titanium для сильного контраста с полированной полкой и 20 болтами!
    make_pbr("AlloyGunmetal", (0.31, 0.33, 0.37), metallic=0.93, roughness=0.20, coat=0.4, coat_rough=0.06)
    # Глубокая чёрная спортивная резина (низкий Specular IOR, чтобы не была светло-серой в студии!)
    make_pbr("TireRubber", (0.012, 0.013, 0.015), metallic=0.0, roughness=0.64, spec_ior=0.16)
    make_pbr("CaliperRed", (0.76, 0.018, 0.018), metallic=0.24, roughness=0.14, coat=1.0, coat_rough=0.035)
    make_pbr("BadgeRed", (0.72, 0.016, 0.016), metallic=0.16, roughness=0.16, coat=0.85, coat_rough=0.04)
    make_pbr("BrakePadDark", (0.05, 0.05, 0.055), metallic=0.15, roughness=0.82, spec_ior=0.20)
    make_pbr("RotorHatDark", (0.055, 0.060, 0.068), metallic=0.84, roughness=0.32)

    # Текстурированный глянцевый 2×2 карбон (умеренный лак 0.50, чтобы тёмное плетение читалось под любым углом!)
    m_cf = make_pbr("CarbonFiber", (0.038, 0.040, 0.044), metallic=0.14, roughness=0.20, coat=0.50, coat_rough=0.09, spec_ior=0.34)
    nt = m_cf.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    n_cb = nt.nodes.new("ShaderNodeTexImage")
    n_cb.image = tex["carbon_base"]
    nt.links.new(mp.outputs["Vector"], n_cb.inputs["Vector"])
    nt.links.new(n_cb.outputs["Color"], bsdf.inputs["Base Color"])

    n_cr = nt.nodes.new("ShaderNodeTexImage")
    n_cr.image = tex["carbon_rough"]
    nt.links.new(mp.outputs["Vector"], n_cr.inputs["Vector"])
    nt.links.new(n_cr.outputs["Color"], bsdf.inputs["Roughness"])

    n_cn = nt.nodes.new("ShaderNodeTexImage")
    n_cn.image = tex["carbon_norm"]
    nt.links.new(mp.outputs["Vector"], n_cn.inputs["Vector"])
    n_nmap = nt.nodes.new("ShaderNodeNormalMap")
    n_nmap.inputs["Strength"].default_value = 0.55
    nt.links.new(n_cn.outputs["Color"], n_nmap.inputs["Color"])
    nt.links.new(n_nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Текстурированный обожжённый титан (BurntTitanium)
    m_ti = make_pbr("BurntTitanium", (0.65, 0.65, 0.72), metallic=0.96, roughness=0.13)
    nt = m_ti.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    n_tb = nt.nodes.new("ShaderNodeTexImage")
    n_tb.image = tex["titanium_base"]
    nt.links.new(n_tb.outputs["Color"], bsdf.inputs["Base Color"])

    # Перфорированный тормозной диск (BrakeRotorSteel)
    m_br = make_pbr("BrakeRotorSteel", (0.76, 0.76, 0.75), metallic=0.92, roughness=0.25)
    nt = m_br.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    n_rb = nt.nodes.new("ShaderNodeTexImage")
    n_rb.image = tex["rotor_base"]
    nt.links.new(n_rb.outputs["Color"], bsdf.inputs["Base Color"])

    n_rr = nt.nodes.new("ShaderNodeTexImage")
    n_rr.image = tex["rotor_rough"]
    nt.links.new(n_rr.outputs["Color"], bsdf.inputs["Roughness"])

    n_rn = nt.nodes.new("ShaderNodeTexImage")
    n_rn.image = tex["rotor_norm"]
    n_rnmap = nt.nodes.new("ShaderNodeNormalMap")
    n_rnmap.inputs["Strength"].default_value = 0.85
    nt.links.new(n_rn.outputs["Color"], n_rnmap.inputs["Color"])
    nt.links.new(n_rnmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mats


# ============================================================================
# 3. ЖИВОЙ BVH-ОБМЕРЩИК КУЗОВА passat3bg_lod0.glb
# ============================================================================

class PassatSurfaceSampler:
    """Строит BVHTree внешней обшивки docs/game_assets/passat3bg_lod0.glb для идеального прилегания."""

    def __init__(self, glb_path):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=glb_path)

        exclude = (
            "wheel_", "tire", "rim", "brake", "caliper", "rotor", "disc", "hub",
            "knuckle", "strut", "spring", "wishbone", "axle", "subframe",
            "exhaust", "muffler", "tailpipe", "catalytic", "engine", "gearbox",
            "clutch", "seat", "dash", "console", "carpet", "steering", "pedal",
            "spare_wheel", "badge_", "merged_trunk_lid_pivot",
        )
        verts, polys = [], []
        trunk_v, trunk_p = [], []
        for obj in bpy.data.objects:
            if obj.type != "MESH":
                continue
            low = obj.name.lower()
            if "trunk_lid_outer_skin" in low:
                self._append_mesh(obj, trunk_v, trunk_p)
            if any(tok in low for tok in exclude):
                continue
            self._append_mesh(obj, verts, polys)

        self.bvh_body = BVHTree.FromPolygons(verts, polys)
        self.bvh_trunk = BVHTree.FromPolygons(trunk_v, trunk_p) if trunk_p else self.bvh_body

        self.ref_col = bpy.data.collections.new("00_Ref_Passat_Stock")
        bpy.context.scene.collection.children.link(self.ref_col)
        for obj in list(bpy.context.scene.collection.objects):
            bpy.context.scene.collection.objects.unlink(obj)
            self.ref_col.objects.link(obj)

    @staticmethod
    def _append_mesh(obj, verts, polys):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        bm.verts.ensure_lookup_table()
        off = len(verts)
        for v in bm.verts:
            verts.append(v.co.copy())
        for f in bm.faces:
            if len(f.verts) >= 3:
                for i in range(1, len(f.verts) - 1):
                    polys.append((off + f.verts[0].index, off + f.verts[i].index, off + f.verts[i + 1].index))
        bm.free()

    def trunk_top_z(self, x, y):
        loc, norm, _, _ = self.bvh_trunk.ray_cast(Vector((x, y, 1.6)), Vector((0.0, 0.0, -1.0)))
        if loc and loc.z > 0.78:
            return loc.z, norm
        return BS.eval_trunk_z(x, y), Vector((0.0, -0.08, 0.996)).normalized()

    def trunk_trailing_ridge(self, x):
        y_est = BS.eval_rear_face_y(x, 0.910)
        best_y = y_est + 0.025
        best_z = BS.eval_trunk_z(x, best_y)
        y_scan = -1.96
        while y_scan >= -2.28:
            loc, norm, _, _ = self.bvh_trunk.ray_cast(Vector((x, y_scan, 1.5)), Vector((0.0, 0.0, -1.0)))
            if loc and loc.z > 0.82 and norm.z > 0.45:
                best_y = y_scan
                best_z = loc.z
            else:
                if y_scan < -2.02:
                    break
            y_scan -= 0.004
        return best_y, best_z

    def trunk_rear_y(self, x, z):
        loc, norm, _, _ = self.bvh_trunk.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)))
        if loc and loc.y < -1.9:
            return loc.y, norm
        return BS.eval_rear_face_y(x, z), Vector((0.0, -1.0, 0.0))

    def side_x(self, side, y, z, fallback_flare=True):
        loc, _, _, _ = self.bvh_body.ray_cast(Vector((side * 1.6, y, z)), Vector((-side, 0.0, 0.0)))
        if loc and abs(loc.x) > 0.60:
            return abs(loc.x)
        return BS.eval_body_side_x(y, z, include_wheel_flare=fallback_flare)

    def front_y(self, x, z):
        loc, _, _, _ = self.bvh_body.ray_cast(Vector((x, 3.0, z)), Vector((0.0, -1.0, 0.0)))
        if loc and loc.y > 1.7:
            return loc.y
        return BS.eval_front_face_y(x, z)

    def rear_y(self, x, z):
        loc, _, _, _ = self.bvh_body.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)))
        if loc and loc.y < -1.7:
            return loc.y
        return BS.eval_rear_face_y(x, z)

    def front_bumper_pt(self, s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.765 * math.sin(u * math.pi * 0.5))
            y = BS.eval_front_face_y(x, z)
            loc, _, _, _ = self.bvh_body.ray_cast(Vector((x, 3.0, z)), Vector((0.0, -1.0, 0.0)))
            if loc and abs(loc.y - y) < 0.05:
                y = 0.5 * y + 0.5 * loc.y
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_front_face_y(0.765, z)
            dz_f = z - S.TIRE_RADIUS
            y_arch_end = S.Y_FRONT_AXLE + math.sqrt(max(0.0, S.ARCH_RADIUS_F ** 2 - dz_f * dz_f)) + 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.32:
                k = u / 0.32
                x_c = sgn * (0.765 + 0.045 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))

    def rear_bumper_pt(self, s, z):
        sgn = -1.0 if s < 0 else 1.0
        a = abs(s)
        if a <= 0.62:
            u = a / 0.62
            x = sgn * (0.765 * math.sin(u * math.pi * 0.5))
            y = BS.eval_rear_face_y(x, z)
            loc, _, _, _ = self.bvh_body.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)))
            if loc and abs(loc.y - y) < 0.05:
                y = 0.5 * y + 0.5 * loc.y
        else:
            u = (a - 0.62) / 0.38
            y_corner = BS.eval_rear_face_y(0.765, z)
            dz_r = z - S.TIRE_RADIUS
            y_arch_end = S.Y_REAR_AXLE - math.sqrt(max(0.0, S.ARCH_RADIUS_R ** 2 - dz_r * dz_r)) - 0.002
            y = y_corner * (1.0 - u) + y_arch_end * u
            x = sgn * BS.eval_body_side_x(y, z, include_wheel_flare=True)
            if u < 0.32:
                k = u / 0.32
                x_c = sgn * (0.765 + 0.045 * math.sin(k * math.pi * 0.5))
                x = x_c * (1.0 - k) + x * k
        return Vector((x, y, z))


# ============================================================================
# 4. УТИЛИТЫ ЧИСТОГО BMESH-МОДЕЛИРОВАНИЯ, UV И ЭКСПОРТА
# ============================================================================

def get_collection(name):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def build_loft_bmesh(grid, closed_u=False, closed_v=False, cap_u_ends=False,
                     uv_scale=(1.0, 1.0), uv_mode="grid"):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu = len(grid)
    nv = len(grid[0])
    verts = [[bm.verts.new(Vector(p)) for p in row] for row in grid]

    u_len = [0.0] * nu
    for iu in range(1, nu):
        u_len[iu] = u_len[iu - 1] + (Vector(grid[iu][nv // 2]) - Vector(grid[iu - 1][nv // 2])).length
    v_len = [0.0] * nv
    for iv in range(1, nv):
        v_len[iv] = v_len[iv - 1] + (Vector(grid[nu // 2][iv]) - Vector(grid[nu // 2][iv - 1])).length

    u_max = max(u_len[-1], 1e-4)
    v_max = max(v_len[-1], 1e-4)
    u_range = range(nu) if closed_u else range(nu - 1)
    v_range = range(nv) if closed_v else range(nv - 1)

    for iu in u_range:
        iu2 = (iu + 1) % nu
        for iv in v_range:
            iv2 = (iv + 1) % nv
            fverts = [verts[iu][iv], verts[iu2][iv], verts[iu2][iv2], verts[iu][iv2]]
            if len(set(fverts)) < 3:
                continue
            try:
                f = bm.faces.new(fverts)
            except ValueError:
                continue
            for loop, (ui, vi) in zip(f.loops, [(iu, iv), (iu2, iv), (iu2, iv2), (iu, iv2)]):
                if uv_mode == "arc":
                    uu = u_len[ui] * uv_scale[0]
                    vv = v_len[vi] * uv_scale[1]
                elif uv_mode == "norm":
                    uu = (ui / max(nu - 1, 1)) * uv_scale[0]
                    vv = (vi / max(nv - 1, 1)) * uv_scale[1]
                else:
                    uu = (u_len[ui] / u_max) * uv_scale[0]
                    vv = (v_len[vi] / v_max) * uv_scale[1]
                loop[uv_layer].uv = (uu, vv)

    if cap_u_ends and closed_v and not closed_u:
        for end_idx, rev in [(0, True), (nu - 1, False)]:
            ring = verts[end_idx][::-1] if rev else verts[end_idx]
            try:
                f = bm.faces.new(ring)
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = (co.y * uv_scale[0], co.z * uv_scale[1])
            except ValueError:
                pass

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_obj_from_bmesh(name, bm, mat, col, parent=None, smooth=True, edge_split_deg=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    obj = bpy.data.objects.new(name, mesh)
    if mat:
        obj.data.materials.append(mat)
    col.objects.link(obj)
    if parent:
        obj.parent = parent
    if edge_split_deg is not None:
        mod = obj.modifiers.new("EdgeSplit", "EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(edge_split_deg)
    return obj


def add_box_uv_to_bmesh(bm, scale=4.0):
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x * scale, co.y * scale)
            elif ax >= ay:
                loop[uv_layer].uv = (co.y * scale, co.z * scale)
            else:
                loop[uv_layer].uv = (co.x * scale, co.z * scale)


def make_tube_bmesh(points, radii, segs=14, cap_start=False, cap_end=False, uv_u_scale=1.0, uv_v_scale=1.0):
    n_pts = len(points)
    pts = [Vector(p) for p in points]
    grid = []
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        up = Vector((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        if prev_n is None:
            b = t.cross(up).normalized()
            n = b.cross(t).normalized()
        else:
            b = t.cross(prev_n).normalized()
            n = b.cross(t).normalized()
        prev_n = n
        rad = radii[i] if isinstance(radii, (list, tuple)) and len(radii) == n_pts else radii
        rx, rz = (rad[0], rad[1]) if isinstance(rad, (list, tuple)) else (float(rad), float(rad))
        grid.append([p + b * (rx * math.cos(2 * math.pi * k / segs)) + n * (rz * math.sin(2 * math.pi * k / segs))
                     for k in range(segs)])

    bm = build_loft_bmesh(grid, closed_u=False, closed_v=True,
                          uv_scale=(uv_u_scale, uv_v_scale), uv_mode="norm")
    if cap_start or cap_end:
        bm.verts.ensure_lookup_table()
        if cap_start:
            try:
                bm.faces.new([bm.verts[k] for k in range(segs)][::-1])
            except ValueError:
                pass
        if cap_end:
            base = (n_pts - 1) * segs
            try:
                bm.faces.new([bm.verts[base + k] for k in range(segs)])
            except ValueError:
                pass
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def make_beveled_extruded_plate(profile_2d, thickness, transform_fn, bevel_w=0.0022, uv_scale=4.5):
    bm = bmesh.new()
    n = len(profile_2d)
    cx = sum(p[0] for p in profile_2d) / n
    cy = sum(p[1] for p in profile_2d) / n
    ht = thickness * 0.5
    bw = min(bevel_w, ht * 0.45)

    def shrink(pt, amt):
        dx, dy = pt[0] - cx, pt[1] - cy
        ln = math.hypot(dx, dy)
        if ln < 1e-5:
            return pt
        f = max(0.2, (ln - amt) / ln)
        return (cx + dx * f, cy + dy * f)

    layers = [
        (-ht, [shrink(p, bw) for p in profile_2d]),
        (-ht + bw, profile_2d),
        (ht - bw, profile_2d),
        (ht, [shrink(p, bw) for p in profile_2d]),
    ]
    rings = [[bm.verts.new(transform_fn(px, py, z_off)) for (px, py) in pts] for z_off, pts in layers]
    for li in range(len(rings) - 1):
        r0, r1 = rings[li], rings[li + 1]
        for i in range(n):
            i2 = (i + 1) % n
            bm.faces.new([r0[i], r0[i2], r1[i2], r1[i]])
    f0 = bm.faces.new(rings[0][::-1])
    f1 = bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm, faces=[f0, f1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add_box_uv_to_bmesh(bm, scale=uv_scale)
    return bm


def make_exhaust_tip_obj(name, center_x, y_start, y_end, z_center, rx, rz,
                         wall=0.0045, slash_angle_deg=12.0, toe_out_deg=0.0,
                         pitch_up_deg=1.5, segs=28, outer_mat=None, inner_mat=None,
                         col=None, parent=None):
    """Строит двустенный завальцованный выхлопной патрубок со скошенным срезом и тёмным каналом."""
    objs = []
    slash_tan = math.tan(math.radians(slash_angle_deg))
    toe_rad = math.radians(toe_out_deg)
    pitch_rad = math.radians(pitch_up_deg)
    L = abs(y_end - y_start)

    outer_stations = [
        (0.00, 0.90, 0.90),
        (0.25, 1.00, 1.00),
        (0.70, 1.00, 1.00),
        (0.96, 1.00, 1.00),
        (0.992, 0.995, 0.995),
        (1.000, 0.962, 0.958),
        (0.985, 1.0 - wall / rx, 1.0 - wall / rz),
        (0.900, 1.0 - wall / rx, 1.0 - wall / rz),
    ]

    def tip_point(s_frac, scx, scz, theta):
        lx = rx * scx * math.cos(theta)
        lz = rz * scz * math.sin(theta)
        slash_w = max(0.0, (s_frac - 0.55) / 0.45)
        ly = -s_frac * L - slash_w * (lz * slash_tan)
        cy_p = ly * math.cos(pitch_rad) - lz * math.sin(pitch_rad)
        cz_p = ly * math.sin(pitch_rad) + lz * math.cos(pitch_rad)
        cx_t = lx * math.cos(toe_rad) - cy_p * math.sin(toe_rad)
        cy_t = lx * math.sin(toe_rad) + cy_p * math.cos(toe_rad)
        return Vector((center_x + cx_t, y_start + cy_t, z_center + cz_p))

    grid_out = [[tip_point(sf, scx, scz, 2.0 * math.pi * k / segs) for k in range(segs)]
                for sf, scx, scz in outer_stations]
    objs.append(make_obj_from_bmesh(name + "_Outer",
                                    build_loft_bmesh(grid_out, False, True, uv_mode="norm"),
                                    outer_mat, col, parent, smooth=True, edge_split_deg=55.0))

    irx, irz = 1.0 - wall / rx, 1.0 - wall / rz
    # Тёмный закопчённый канал с рецессом 22 мм внутрь от края (s_frac=0.84) — полностью прячет сток TDI!
    inner_stations = [(0.92, irx, irz), (0.85, irx * 0.94, irz * 0.94), (0.82, 0.02, 0.02)]
    grid_in = [[tip_point(sf, scx, scz, 2.0 * math.pi * k / segs) for k in range(segs)]
               for sf, scx, scz in inner_stations]
    objs.append(make_obj_from_bmesh(name + "_InnerBore",
                                    build_loft_bmesh(grid_in, False, True, uv_mode="norm"),
                                    inner_mat, col, parent, smooth=True))
    return objs


def join_collection_meshes(col, joined_name, parent=None):
    meshes = [o for o in col.objects if o.type == "MESH"]
    if not meshes:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        for mod in list(o.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception:
                pass
        o.select_set(False)

    if len(meshes) == 1:
        obj = meshes[0]
        obj.name = joined_name
        obj.data.name = joined_name + "_Mesh"
        if parent:
            obj.parent = parent
        return obj

    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = joined_name
    obj.data.name = joined_name + "_Mesh"
    if parent:
        obj.parent = parent
    bpy.ops.object.select_all(action="DESELECT")
    return obj


def count_tris(objs):
    total = 0
    for o in objs:
        if o.type == "MESH" and o.data:
            total += sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)
    return total


def export_objects_glb(objs, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.hide_render = False
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]

    kwargs = dict(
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
    )
    valid = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    filtered = {k: v for k, v in kwargs.items() if k in valid}
    bpy.ops.export_scene.gltf(**filtered)
    bpy.ops.object.select_all(action="DESELECT")


# ============================================================================
# 5. KIT 1: OEM VOTEX / M3 CURVED TRUNK LIP SPOILER (passat3bg_kit_lip.glb)
# ============================================================================

def build_kit_lip(sampler, mats):
    """Изогнутый спойлер-лип Votex/M3 с более чётким ducktail-подъёмом и тонким чёрным уплотнителем основания."""
    col = get_collection("Kit_01_Trunk_Lip")
    n_x = 36
    half_span = 0.580

    raw_xs = [-half_span + 2.0 * half_span * i / (n_x - 1) for i in range(n_x)]
    raw_yz = [sampler.trunk_trailing_ridge(x) for x in raw_xs]
    ys = [0.5 * (raw_yz[i][0] + raw_yz[n_x - 1 - i][0]) for i in range(n_x)]
    zs = [0.5 * (raw_yz[i][1] + raw_yz[n_x - 1 - i][1]) for i in range(n_x)]
    for _ in range(3):
        ys = [ys[0]] + [0.25 * ys[i - 1] + 0.5 * ys[i] + 0.25 * ys[i + 1] for i in range(1, n_x - 1)] + [ys[-1]]
        zs = [zs[0]] + [0.25 * zs[i - 1] + 0.5 * zs[i] + 0.25 * zs[i + 1] for i in range(1, n_x - 1)] + [zs[-1]]

    # Более выразительный Votex/M3 ducktail-профиль (подъём +48 мм в центре, чёткий козырёк назад +32 мм!)
    prof_norm = [
        ( 0.082, -0.002),
        ( 0.068,  0.007),
        ( 0.046,  0.018),
        ( 0.022,  0.032),
        (-0.002,  0.044),
        (-0.024,  0.052),  # острая скульптурная полка Votex
        (-0.033,  0.049),
        (-0.035,  0.038),
        (-0.024,  0.024),
        (-0.006,  0.010),
        ( 0.006, -0.003),
        ( 0.044, -0.004),
    ]

    grid = []
    g_gasket = []
    for i, x in enumerate(raw_xs):
        u = abs(x) / half_span
        taper_h = 1.0 - 0.50 * (u ** 2.4)
        taper_c = 1.0 - 0.26 * (u ** 2.6)
        if u > 0.93:
            k_end = (u - 0.93) / 0.07
            tip_sq = math.sqrt(max(0.02, 1.0 - k_end * k_end))
            taper_h *= (0.26 + 0.74 * tip_sq)
            taper_c *= (0.45 + 0.55 * tip_sq)

        y_r, z_r = ys[i], zs[i]
        z_fwd, _ = sampler.trunk_top_z(x, y_r + 0.075)
        slope = (z_fwd - z_r) / 0.075

        row = []
        for df, du in prof_norm:
            y_p = y_r + df * taper_c
            z_surf = z_r + max(0.0, df * taper_c) * slope
            row.append(Vector((x, y_p, z_surf + du * taper_h)))
        grid.append(row)

        # Тонкий заводской чёрный кант-уплотнитель 3М по передней кромке (подчёркивает силуэт на белом кузове!)
        yf_g = y_r + 0.083 * taper_c
        zf_g = z_r + 0.083 * taper_c * slope
        g_gasket.append([
            Vector((x, yf_g + 0.002, zf_g - 0.002)),
            Vector((x, yf_g + 0.002, zf_g + 0.0025)),
            Vector((x, yf_g - 0.005, zf_g + 0.003)),
            Vector((x, yf_g - 0.005, zf_g - 0.002)),
        ])

    make_obj_from_bmesh("Passat3BG_Kit_TrunkLip",
                        build_loft_bmesh(grid, False, True, cap_u_ends=True, uv_scale=(2.0, 0.5), uv_mode="arc"),
                        mats["Paint"], col, smooth=True, edge_split_deg=50.0)
    make_obj_from_bmesh("Passat3BG_Kit_TrunkLip_Gasket",
                        build_loft_bmesh(g_gasket, False, True, cap_u_ends=True),
                        mats["SatinBlackABS"], col, smooth=True)

    joined = join_collection_meshes(col, "Passat3BG_Kit_Lip")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_lip.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 6. KIT 2: CARBON NACA GT WING + CNC SWAN-NECK MOUNTS (passat3bg_kit_gt_wing.glb)
# ============================================================================

def _naca_4414_inverted(n_pts=20):
    m, p, t = 0.045, 0.40, 0.135
    upper, lower = [], []
    for i in range(n_pts // 2 + 1):
        beta = math.pi * i / (n_pts // 2)
        xc = 0.5 * (1.0 - math.cos(beta))
        yt = 5.0 * t * (0.2969 * math.sqrt(max(xc, 0.0)) - 0.1260 * xc
                        - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1015 * xc ** 4)
        if xc < p:
            yc = (m / (p * p)) * (2.0 * p * xc - xc * xc)
            dyc = (2.0 * m / (p * p)) * (p - xc)
        else:
            yc = (m / ((1.0 - p) ** 2)) * ((1.0 - 2.0 * p) + 2.0 * p * xc - xc * xc)
            dyc = (2.0 * m / ((1.0 - p) ** 2)) * (p - xc)
        th = math.atan(dyc)
        upper.append((xc - yt * math.sin(th), -(yc + yt * math.cos(th))))
        lower.append((xc + yt * math.sin(th), -(yc - yt * math.cos(th))))
    return list(reversed(upper)) + lower[1:-1]


def build_kit_gt_wing(sampler, mats):
    """
    Карбоновое GT-антикрыло DTM/Time-Attack профиля NACA 4414 + Gurney flap +
    фигурные карбоновые торцевые шайбы + облегчённые CNC-стойки swan-neck с вырезами-окнами!
    """
    col = get_collection("Kit_02_GT_Wing")
    half_span = 0.765
    n_span = 26
    airfoil = _naca_4414_inverted(20)

    def wing_section_params(x):
        u = abs(x) / half_span
        chord = 0.248 - 0.032 * (u ** 1.6)
        y_le = -2.045 - 0.038 * (u ** 1.8)
        z_le = 1.150 + 0.020 * (1.0 - u ** 2.0)
        aoa = math.radians(7.5 + 1.5 * u)
        return chord, y_le, z_le, aoa

    # 1. Карбоновое полотно крыла NACA
    grid_wing = []
    for i in range(n_span):
        x = -half_span + 2.0 * half_span * i / (n_span - 1)
        chord, y_le, z_le, aoa = wing_section_params(x)
        ca, sa = math.cos(aoa), math.sin(aoa)
        row = [Vector((x, y_le - (xc * chord * ca - zc * chord * sa),
                       z_le + (xc * chord * sa + zc * chord * ca))) for xc, zc in airfoil]
        grid_wing.append(row)
    make_obj_from_bmesh("GTWing_Airfoil_Carbon",
                        build_loft_bmesh(grid_wing, False, True, cap_u_ends=True, uv_scale=(4.5, 4.5), uv_mode="arc"),
                        mats["CarbonFiber"], col, smooth=True, edge_split_deg=55.0)

    # Gurney-флэп вдоль задней кромки
    grid_gf = []
    for i in range(n_span):
        x = -half_span + 2.0 * half_span * i / (n_span - 1)
        chord, y_le, z_le, aoa = wing_section_params(x)
        ca, sa = math.cos(aoa), math.sin(aoa)
        te = Vector((x, y_le - chord * ca, z_le + chord * sa))
        grid_gf.append([te + Vector((0, 0.008, 0)), te + Vector((0, 0.002, 0)),
                        te + Vector((0, 0.0, 0.009)), te + Vector((0, 0.005, 0.009))])
    make_obj_from_bmesh("GTWing_GurneyFlap",
                        build_loft_bmesh(grid_gf, False, True, cap_u_ends=True, uv_scale=(4.5, 4.5), uv_mode="arc"),
                        mats["CarbonFiber"], col, smooth=False)

    # 2. Фигурные карбоновые торцевые шайбы (с чётким карбоновым плетением и аэро-вырезом!)
    ep_chord, ep_yle, ep_zle, _ = wing_section_params(half_span)
    ep_profile = [
        (ep_yle + 0.050, ep_zle - 0.036),
        (ep_yle + 0.034, ep_zle + 0.056),
        (ep_yle - 0.045, ep_zle + 0.088),
        (ep_yle - ep_chord - 0.040, ep_zle + 0.112),
        (ep_yle - ep_chord - 0.054, ep_zle + 0.082),
        (ep_yle - ep_chord - 0.044, ep_zle - 0.018),
        (ep_yle - ep_chord * 0.50, ep_zle - 0.068),
        (ep_yle + 0.012, ep_zle - 0.062),
    ]
    for sgn, tag in [(-1.0, "L"), (1.0, "R")]:
        x_ep = sgn * (half_span + 0.003)
        bm_ep = make_beveled_extruded_plate(
            ep_profile, thickness=0.008,
            transform_fn=lambda py, pz, dx, xx=x_ep: Vector((xx + dx, py, pz)),
            bevel_w=0.0020, uv_scale=4.2,
        )
        make_obj_from_bmesh(f"GTWing_Endplate_{tag}", bm_ep, mats["CarbonFiber"], col, smooth=False)

    # 3. Ажурные CNC-стойки Swan-Neck (2 наклонные силовые балки + перемычки = настоящая ферменная CNC-стойка с вырезами!)
    for sgn, tag in [(-1.0, "L"), (1.0, "R")]:
        x_m = sgn * 0.335
        chord, y_le, z_le, aoa = wing_section_params(x_m)
        y_f, y_b = -1.968, -2.126
        z_f, _ = sampler.trunk_top_z(x_m, y_f)
        z_b, _ = sampler.trunk_top_z(x_m, y_b)

        # Конформная фрезерованная опорная плита на багажнике
        g_base = []
        for iy in range(5):
            ty = iy / 4.0
            yy = y_f * (1.0 - ty) + y_b * ty
            zz_s, _ = sampler.trunk_top_z(x_m, yy)
            hw = 0.020 * (0.68 + 0.32 * math.sin(ty * math.pi))
            g_base.append([
                Vector((x_m - hw, yy, zz_s - 0.003)),
                Vector((x_m + hw, yy, zz_s - 0.003)),
                Vector((x_m + hw * 0.82, yy, zz_s + 0.007)),
                Vector((x_m - hw * 0.82, yy, zz_s + 0.007)),
            ])
        make_obj_from_bmesh(f"GTWing_BasePlate_{tag}",
                            build_loft_bmesh(g_base, False, True, cap_u_ends=True),
                            mats["CNCAluminum"], col, smooth=False)

        # 4 хромированных болта крепления на плите
        bm_bolts = bmesh.new()
        for by_t in (0.16, 0.84):
            yy = y_f * (1.0 - by_t) + y_b * by_t
            zz_s, _ = sampler.trunk_top_z(x_m, yy)
            for bx_o in (-0.011, 0.011):
                bmesh.ops.create_cone(
                    bm_bolts, cap_ends=True, cap_tris=False, segments=6,
                    radius1=0.0038, radius2=0.0032, depth=0.004,
                    matrix=Matrix.Translation((x_m + bx_o, yy, zz_s + 0.0085)),
                )
        make_obj_from_bmesh(f"GTWing_Bolts_{tag}", bm_bolts, mats["Chrome"], col, smooth=False)

        # Передняя и задняя изогнутые CNC-балки (создают реальный сквозной просвет облегчения в центре стойки!)
        ca, sa = math.cos(aoa), math.sin(aoa)
        top_y1 = y_le - (0.26 * chord) * ca
        top_z1 = z_le + (0.26 * chord) * sa + 0.008
        top_y2 = y_le - (0.56 * chord) * ca
        top_z2 = z_le + (0.56 * chord) * sa + 0.004

        # Передняя изогнутая ветка swan-neck (идёт от передней части базы, огибает нос крыла и крепится СВЕРХУ!)
        front_leg = [
            (y_f - 0.008, z_f + 0.002),
            (y_f + 0.004, z_f + 0.112),
            (y_le + 0.038, z_le + 0.050),
            (y_le + 0.012, z_le + 0.076),
            (top_y1 + 0.010, top_z1 + 0.050),
            (top_y2 - 0.012, top_z2 + 0.036),
            (top_y2 - 0.014, top_z2 - 0.003),
            (top_y1 + 0.002, top_z1 - 0.003),
            (top_y1 + 0.004, top_z1 + 0.022),
            (y_le + 0.008, z_le + 0.044),
            (y_le + 0.015, z_le + 0.026),
            (y_f - 0.026, z_f + 0.105),
            (y_f - 0.038, z_f + 0.002),
        ]
        make_obj_from_bmesh(f"GTWing_SwanLegFront_{tag}",
                            make_beveled_extruded_plate(front_leg, 0.012,
                                                        lambda py, pz, dx, xx=x_m: Vector((xx + dx, py, pz)),
                                                        bevel_w=0.0024),
                            mats["CNCAluminum"], col, smooth=False)

        # Задняя силовая раскосина (образует треугольный силовой каркас с просветом!)
        rear_leg = [
            (y_b + 0.036, z_b + 0.002),
            (y_le + 0.014, z_le + 0.024),
            (y_le + 0.002, z_le + 0.004),
            (y_b + 0.010, z_b + 0.002),
        ]
        make_obj_from_bmesh(f"GTWing_SwanLegRear_{tag}",
                            make_beveled_extruded_plate(rear_leg, 0.012,
                                                        lambda py, pz, dx, xx=x_m: Vector((xx + dx, py, pz)),
                                                        bevel_w=0.0022),
                            mats["CNCAluminum"], col, smooth=False)

        # Горизонтальная перемычка жёсткости посередине стойки (образует 2 аккуратных треугольных CNC-окна!)
        mid_bar = [
            (y_f - 0.018, z_f + 0.095),
            (y_f - 0.016, z_f + 0.112),
            (y_b + 0.030, z_b + 0.105),
            (y_b + 0.028, z_b + 0.088),
        ]
        make_obj_from_bmesh(f"GTWing_SwanCrossBar_{tag}",
                            make_beveled_extruded_plate(mid_bar, 0.010,
                                                        lambda py, pz, dx, xx=x_m: Vector((xx + dx, py, pz)),
                                                        bevel_w=0.0018),
                            mats["CNCAluminum"], col, smooth=False)

        # Верхний зажим clevis на спине крыла
        clevis_2d = [
            (top_y1 + 0.012, top_z1 - 0.005),
            (top_y1 + 0.008, top_z1 + 0.015),
            (top_y2 - 0.006, top_z2 + 0.013),
            (top_y2 - 0.012, top_z2 - 0.005),
        ]
        make_obj_from_bmesh(f"GTWing_Clevis_{tag}",
                            make_beveled_extruded_plate(clevis_2d, 0.024,
                                                        lambda py, pz, dx, xx=x_m: Vector((xx + dx, py, pz)),
                                                        bevel_w=0.0020),
                            mats["GlossBlack"], col, smooth=False)

    joined = join_collection_meshes(col, "Passat3BG_Kit_GT_Wing")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_gt_wing.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 7. KIT 3: WIDEBODY OVERFENDERS + SIDE SKIRTS (REAL SCOOP!) + FRONT SPLITTER
# ============================================================================

def build_kit_widebody(sampler, mats):
    """
    Полный обвес Passat 3BG (~4,100 tris):
    - 4 расширителя арок с точной посадкой, отбортовкой и 7 скрытыми болтами на арку;
    - Пороги Votex/Rieger с РЕАЛЬНЫМ видимым задним воздухозаборником охлаждения тормозов
      (тёмная решётка + выступающий внешний дефлектор-ковш) + яркое нижнее карбоновое лезвие;
    - Плавно скруглённая передняя губа Votex + смелый карбоновый сплиттер + боковые винглеты +
      объёмные двойные канарды + тёмные анодированные CNC-тяги сплиттера!
    """
    col = get_collection("Kit_03_Widebody")

    # ------------------------------------------------------------------
    # A. 4 РАСШИРИТЕЛЯ АРОК (FL, FR, RL, RR)
    # ------------------------------------------------------------------
    arch_specs = [
        ("FL", -1.0, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, 0.042, True),
        ("FR",  1.0, S.Y_FRONT_AXLE, S.ARCH_RADIUS_F, 0.042, True),
        ("RL", -1.0, S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, 0.048, False),
        ("RR",  1.0, S.Y_REAR_AXLE,  S.ARCH_RADIUS_R, 0.048, False),
    ]
    z_ax = S.TIRE_RADIUS
    sec_pts = [
        (0.096, -0.04),
        (0.084,  0.22),
        (0.062,  0.64),
        (0.036,  0.94),
        (0.016,  1.00),
        (0.000,  0.86),
        (0.002,  0.30),
        (0.008, -0.25),
    ]
    for tag, side, y_ax, r_arch, flare_w, is_front in arch_specs:
        deg_start = -22.0 if is_front else -20.0
        deg_end = 202.0 if is_front else 196.0
        n_ang = 24

        grid_arch = []
        bolt_pts = []
        for i in range(n_ang):
            t_a = i / (n_ang - 1)
            deg = deg_start + (deg_end - deg_start) * t_a
            ang = math.radians(deg)
            ca, sa = math.cos(ang), math.sin(ang)

            end_blend = 1.0
            if t_a < 0.10:
                end_blend = 0.65 + 0.35 * (t_a / 0.10)
            elif t_a > 0.90:
                end_blend = 0.65 + 0.35 * ((1.0 - t_a) / 0.10)

            r_open = r_arch + 0.006
            z_floor = 0.155 if is_front else (0.158 if deg < 90 else 0.195)

            row = []
            for idx_s, (dr, ff) in enumerate(sec_pts):
                rr = r_open + dr
                py = y_ax + rr * ca
                pz = max(z_floor, z_ax + rr * sa)
                x_body = BS.eval_body_side_x(py, pz, include_wheel_flare=True)
                x_bvh = sampler.side_x(side, py, pz, fallback_flare=True)
                x_surf = (0.55 * x_bvh + 0.45 * x_body) if abs(x_bvh - x_body) < 0.045 else x_body
                px = side * (x_surf + flare_w * end_blend * ff)
                row.append(Vector((px, py, pz)))
                if idx_s == 2 and i in (3, 6, 9, 12, 15, 18, 21):
                    bolt_pts.append(Vector((px + side * 0.001, py, pz)))
            grid_arch.append(row)

        make_obj_from_bmesh(f"Widebody_Arch_{tag}",
                            build_loft_bmesh(grid_arch, False, True, cap_u_ends=True, uv_scale=(2.0, 2.0), uv_mode="arc"),
                            mats["Paint"], col, smooth=True, edge_split_deg=54.0)

        bm_bolts = bmesh.new()
        for bp in bolt_pts:
            mat_b = Matrix.Translation(bp) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
            bmesh.ops.create_cone(bm_bolts, cap_ends=True, cap_tris=False, segments=6,
                                  radius1=0.0044, radius2=0.0034, depth=0.0035, matrix=mat_b)
        bmesh.ops.recalc_face_normals(bm_bolts, faces=bm_bolts.faces)
        make_obj_from_bmesh(f"Widebody_ArchBolts_{tag}", bm_bolts, mats["CNCAluminum"], col, smooth=False)

    # ------------------------------------------------------------------
    # B. ПОРОГИ VOTEX / RIEGER + РЕАЛЬНЫЙ ВЫСТУПАЮЩИЙ ВОЗДУХОЗАБОРНИК + КАРБОНОВОЕ ЛЕЗВИЕ
    # ------------------------------------------------------------------
    for side, tag in [(-1.0, "L"), (1.0, "R")]:
        y_vals = [-0.985, -0.920, -0.840, -0.720, -0.580, -0.350, 0.0, 0.350, 0.720, 0.900, 0.988]
        grid_sk = []
        for y in y_vals:
            u_end = abs(y) / 0.985
            flare_match = 0.022 + 0.024 * (u_end ** 2.6)
            x_top = sampler.side_x(side, y, 0.248)
            x_mid = sampler.side_x(side, y, 0.205)
            x_bot = sampler.side_x(side, y, 0.172)

            z_top, z_bot = 0.250, 0.132
            x_out_top = x_top + 0.015 + flare_match * 0.65
            x_out_mid = x_mid + 0.036 + flare_match
            x_out_bot = x_bot + 0.048 + flare_match * 0.85

            grid_sk.append([
                Vector((side * (x_top - 0.012), y, z_top)),
                Vector((side * x_out_top,       y, z_top - 0.008)),
                Vector((side * x_out_mid,       y, 0.194)),
                Vector((side * x_out_bot,       y, z_bot + 0.016)),
                Vector((side * (x_out_bot - 0.008), y, z_bot)),
                Vector((side * (x_bot - 0.075), y, z_bot + 0.006)),
                Vector((side * (x_bot - 0.075), y, 0.176)),
            ])
        make_obj_from_bmesh(f"Widebody_SideSkirt_{tag}",
                            build_loft_bmesh(grid_sk, False, True, cap_u_ends=True, uv_scale=(2.0, 1.0), uv_mode="arc"),
                            mats["Paint"], col, smooth=True, edge_split_deg=48.0)

        # Чёткий трапециевидный воздухозаборник Rieger на наружной стенке порога перед задней аркой!
        g_scoop = []
        for k, (y, z_lo, z_hi, out_s) in enumerate([
            (-0.885, 0.156, 0.218, 0.002),
            (-0.865, 0.156, 0.218, 0.009),
            (-0.675, 0.156, 0.210, 0.007),
            (-0.635, 0.158, 0.196, 0.001),
        ]):
            u_end = abs(y) / 0.985
            flare_match = 0.022 + 0.024 * (u_end ** 2.6)
            xm = sampler.side_x(side, y, 0.194) + 0.036 + flare_match
            g_scoop.append([
                Vector((side * (xm - 0.005), y, z_lo)),
                Vector((side * (xm + out_s), y, z_lo + 0.004)),
                Vector((side * (xm + out_s), y, z_hi - 0.004)),
                Vector((side * (xm - 0.005), y, z_hi)),
            ])
        make_obj_from_bmesh(f"Widebody_SkirtIntake_{tag}",
                            build_loft_bmesh(g_scoop, False, True, cap_u_ends=True),
                            mats["GlossBlack"], col, smooth=False)

        # Горизонтальный карбоновый рассекатель в центре воздухозаборника
        g_vane = []
        for y in [-0.875, -0.760, -0.655]:
            u_end = abs(y) / 0.985
            xm = sampler.side_x(side, y, 0.194) + 0.044 + (0.022 + 0.024 * (u_end ** 2.6))
            g_vane.append([
                Vector((side * (xm - 0.010), y, 0.189)),
                Vector((side * (xm + 0.005), y, 0.189)),
                Vector((side * (xm + 0.005), y, 0.183)),
                Vector((side * (xm - 0.010), y, 0.183)),
            ])
        make_obj_from_bmesh(f"Widebody_SkirtIntakeVane_{tag}",
                            build_loft_bmesh(g_vane, False, True, cap_u_ends=True, uv_scale=(4.0, 4.0), uv_mode="arc"),
                            mats["CarbonFiber"], col, smooth=False)

        # Выраженное нижнее карбоновое лезвие-порог (16 мм толщины, +28 мм вылет + яркий задний винглет!)
        blade_ys = [-0.978, -0.925, -0.820, -0.450, 0.0, 0.450, 0.860, 0.978]
        g_blade = []
        for y in blade_ys:
            u_end = abs(y) / 0.978
            flare_match = 0.022 + 0.024 * (u_end ** 2.6)
            xb = sampler.side_x(side, y, 0.172)
            x_in = xb - 0.045
            x_edge = xb + 0.076 + flare_match * 0.88
            z_up = 0.072 * (((-0.82 - y) / 0.158) ** 1.55) if y < -0.82 else 0.0
            g_blade.append([
                Vector((side * x_in,   y, 0.135)),
                Vector((side * x_edge, y, 0.136 + z_up)),
                Vector((side * (x_edge + 0.004), y, 0.128 + z_up * 0.88)),
                Vector((side * x_edge, y, 0.118)),
                Vector((side * x_in,   y, 0.119)),
            ])
        make_obj_from_bmesh(f"Widebody_SkirtBlade_CF_{tag}",
                            build_loft_bmesh(g_blade, False, True, cap_u_ends=True, uv_scale=(4.5, 4.5), uv_mode="arc"),
                            mats["CarbonFiber"], col, smooth=True, edge_split_deg=44.0)

    # ------------------------------------------------------------------
    # C. ПЛАВНАЯ ПЕРЕДНЯЯ ГУБА VOTEX + БОЛДОВЫЙ КАРБОНОВЫЙ СПЛИТТЕР + ВИНГЛЕТЫ + КАНАРДЫ + ТЯГИ
    # ------------------------------------------------------------------
    n_fs = 34
    # Предварительно сглаживаем опорные точки обвода переднего бампера для идеально округлого носа без изломов!
    s_list = [-1.0 + 2.0 * i / (n_fs - 1) for i in range(n_fs)]
    pts_top = [sampler.front_bumper_pt(s, 0.240) for s in s_list]
    pts_mid = [sampler.front_bumper_pt(s, 0.200) for s in s_list]
    pts_bot = [sampler.front_bumper_pt(s, 0.168) for s in s_list]
    for arr in (pts_top, pts_mid, pts_bot):
        for _ in range(3):
            for k in range(1, n_fs - 1):
                arr[k] = arr[k - 1] * 0.25 + arr[k] * 0.50 + arr[k + 1] * 0.25

    # 1) Крашеный в цвет кузова нижний фартук Votex (гладкий, с округлым обтеканием углов!)
    g_lip_f = []
    for i, s in enumerate(s_list):
        a = abs(s)
        pt, pm, pb = pts_top[i], pts_mid[i], pts_bot[i]
        n_xy = Vector((pm.x, max(0.0, pm.y - 1.62), 0.0)).normalized()
        out_top = 0.005 + 0.016 * (a ** 2.4)
        out_mid = 0.018 + 0.022 * (a ** 2.2)
        out_bot = 0.026 + 0.018 * (a ** 1.8)
        z_low = 0.136 + 0.008 * math.exp(-((a / 0.28) ** 2))
        g_lip_f.append([
            Vector((pt.x - n_xy.x * 0.012, pt.y - n_xy.y * 0.012, 0.244)),
            Vector((pt.x + n_xy.x * out_top, pt.y + n_xy.y * out_top, 0.238)),
            Vector((pm.x + n_xy.x * out_mid, pm.y + n_xy.y * out_mid, 0.194)),
            Vector((pb.x + n_xy.x * out_bot, pb.y + n_xy.y * out_bot, z_low + 0.012)),
            Vector((pb.x + n_xy.x * (out_bot - 0.006), pb.y + n_xy.y * (out_bot - 0.006), z_low)),
            Vector((pb.x - n_xy.x * 0.075, pb.y - n_xy.y * 0.075, z_low + 0.006)),
        ])
    make_obj_from_bmesh("Widebody_FrontChin_Votex",
                        build_loft_bmesh(g_lip_f, False, True, cap_u_ends=True, uv_scale=(2.0, 1.0), uv_mode="arc"),
                        mats["Paint"], col, smooth=True, edge_split_deg=52.0)

    # 2) Яркое толстое (18мм) карбоновое лезвие сплиттера + выраженные боковые винглеты!
    g_spl = []
    for i, s in enumerate(s_list):
        a = abs(s)
        pb = pts_bot[i]
        n_xy = Vector((pb.x, max(0.0, pb.y - 1.62), 0.0)).normalized()
        reach = 0.092 * (1.0 - 0.22 * (a ** 1.8))  # +92 мм в центре -> мощный читаемый карбоновый сплиттер!
        winglet_z = 0.082 * (((a - 0.84) / 0.16) ** 1.5) if a > 0.84 else 0.0

        p_in = Vector((pb.x - n_xy.x * 0.12, pb.y - n_xy.y * 0.12, 0.135))
        p_out_t = Vector((pb.x + n_xy.x * reach, pb.y + n_xy.y * reach, 0.136 + winglet_z))
        p_out_m = Vector((pb.x + n_xy.x * (reach + 0.006), pb.y + n_xy.y * (reach + 0.006), 0.128 + winglet_z * 0.90))
        p_out_b = Vector((pb.x + n_xy.x * (reach - 0.004), pb.y + n_xy.y * (reach - 0.004), 0.118))
        p_in_b = Vector((pb.x - n_xy.x * 0.12, pb.y - n_xy.y * 0.12, 0.119))
        g_spl.append([p_in, p_out_t, p_out_m, p_out_b, p_in_b])
    make_obj_from_bmesh("Widebody_FrontSplitter_CF",
                        build_loft_bmesh(g_spl, False, True, cap_u_ends=True, uv_scale=(4.5, 4.5), uv_mode="arc"),
                        mats["CarbonFiber"], col, smooth=True, edge_split_deg=42.0)

    # 3) Две тёмно-анодированные CNC-тяги сплиттера (на X = ±0.245 м, уходят назад в решётку бампера!)
    for sgn, tag in [(-1.0, "L"), (1.0, "R")]:
        x_rod = sgn * 0.245
        p_top_r = Vector((x_rod, sampler.front_y(x_rod, 0.268) - 0.005, 0.268))
        p_bot_r = Vector((x_rod, sampler.front_y(x_rod, 0.172) + 0.078, 0.135))
        make_obj_from_bmesh(f"Widebody_SplitterRod_{tag}",
                            make_tube_bmesh([p_top_r, p_bot_r], 0.0052, segs=8, cap_start=True, cap_end=True),
                            mats["CNCAluminum"], col, smooth=True)
        for cname, cp in [("Top", p_top_r), ("Bot", p_bot_r)]:
            bm_c = bmesh.new()
            bmesh.ops.create_cube(bm_c, size=0.015, matrix=Matrix.Translation(cp))
            make_obj_from_bmesh(f"Widebody_RodMount_{tag}_{cname}", bm_c, mats["Chrome"], col, smooth=False)

    # 4) Парные скульптурные карбоновые канарды (Dive-Planes) на углах переднего бампера
    for sgn, tag in [(-1.0, "L"), (1.0, "R")]:
        for c_idx, (z_front, z_rear, w_can) in enumerate([(0.285, 0.348, 0.052), (0.368, 0.425, 0.042)]):
            g_can = []
            for k in range(7):
                tk = k / 6.0
                s_val = sgn * (0.52 + 0.30 * tk)
                zz = z_front * (1.0 - tk) + z_rear * tk
                pb = sampler.front_bumper_pt(s_val, zz)
                n_xy = Vector((pb.x, max(0.0, pb.y - 1.62), 0.0)).normalized()
                w_loc = w_can * math.sin(tk * math.pi * 0.90 + 0.14)
                p0 = pb - n_xy * 0.009
                p1 = pb + n_xy * (w_loc * 0.72) + Vector((0.0, 0.0, 0.005))
                p2 = pb + n_xy * w_loc + Vector((0.0, 0.0, 0.026 * tk))
                p3 = pb + n_xy * w_loc + Vector((0.0, 0.0, 0.026 * tk - 0.006))
                p4 = pb + n_xy * (w_loc * 0.72) - Vector((0.0, 0.0, 0.003))
                p5 = pb - n_xy * 0.009 - Vector((0.0, 0.0, 0.007))
                g_can.append([p0, p1, p2, p3, p4, p5])
            make_obj_from_bmesh(f"Widebody_Canard_{tag}_{c_idx+1}",
                                build_loft_bmesh(g_can, False, True, cap_u_ends=True, uv_scale=(4.5, 4.5), uv_mode="arc"),
                                mats["CarbonFiber"], col, smooth=True, edge_split_deg=44.0)

    joined = join_collection_meshes(col, "Passat3BG_Kit_Widebody")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_widebody.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 8. KIT 4: FLUSH CARBON REAR VENTURI DIFFUSER (passat3bg_kit_diffuser.glb)
# ============================================================================

def build_kit_diffuser(sampler, mats):
    """Влитой карбоновый задний диффузор Вентури с 5 плавниками и чёрными теплоэкранами тоннелей."""
    col = get_collection("Kit_04_Diffuser")
    n_s = 50

    def exhaust_cutout_z(x):
        ax = abs(x)
        cx_ex, hw_ex = 0.472, 0.114
        dx = abs(ax - cx_ex)
        if dx >= hw_ex:
            return 0.0
        u = dx / hw_ex
        return 0.106 * ((max(0.0, 1.0 - u ** 3.2)) ** 0.55)

    g_shell = []
    for i in range(n_s):
        s = -1.0 + 2.0 * i / (n_s - 1)
        a = abs(s)
        p_top = sampler.rear_bumper_pt(s, 0.296)
        p_mid = sampler.rear_bumper_pt(s, 0.258)
        p_bot = sampler.rear_bumper_pt(s, 0.218)
        n_xy = Vector((p_mid.x, min(0.0, p_mid.y + 1.62), 0.0)).normalized()

        cut_h = exhaust_cutout_z(p_mid.x)
        in_center = max(0.0, 1.0 - (abs(p_mid.x) / 0.36) ** 4.0)
        z_low = min(0.166 + 0.042 * in_center + cut_h, 0.282)

        out_top = 0.008 + 0.010 * (a ** 2.0)
        out_mid = 0.018 + 0.014 * (a ** 1.5)
        out_bot = 0.025 + 0.014 * (1.0 - a)

        g_shell.append([
            Vector((p_top.x - n_xy.x * 0.012, p_top.y - n_xy.y * 0.012, 0.300)),
            Vector((p_top.x + n_xy.x * out_top, p_top.y + n_xy.y * out_top, 0.295)),
            Vector((p_mid.x + n_xy.x * out_mid, p_mid.y + n_xy.y * out_mid, max(z_low + 0.007, 0.258))),
            Vector((p_bot.x + n_xy.x * out_bot, p_bot.y + n_xy.y * out_bot, z_low + 0.006)),
            Vector((p_bot.x + n_xy.x * (out_bot - 0.008), p_bot.y + n_xy.y * (out_bot - 0.008), z_low)),
            Vector((p_bot.x - n_xy.x * 0.065, p_bot.y - n_xy.y * 0.065, z_low + 0.005)),
        ])
    make_obj_from_bmesh("Diffuser_Carbon_Shell",
                        build_loft_bmesh(g_shell, False, True, cap_u_ends=True, uv_scale=(4.8, 4.8), uv_mode="arc"),
                        mats["CarbonFiber"], col, smooth=True, edge_split_deg=48.0)

    # Центральная восходящая плита Вентури
    g_tray = []
    for ix in range(16):
        x = -0.352 + 0.704 * ix / 15.0
        y_rear = sampler.rear_y(x, 0.220) - 0.022
        y_fwd = -1.940
        g_tray.append([
            Vector((x, y_fwd, 0.162)),
            Vector((x, 0.5 * (y_fwd + y_rear), 0.184)),
            Vector((x, y_rear, 0.214)),
            Vector((x, y_rear + 0.004, 0.205)),
            Vector((x, 0.5 * (y_fwd + y_rear), 0.174)),
            Vector((x, y_fwd, 0.154)),
        ])
    make_obj_from_bmesh("Diffuser_Venturi_Undertray",
                        build_loft_bmesh(g_tray, False, True, cap_u_ends=True, uv_scale=(4.8, 4.8), uv_mode="arc"),
                        mats["CarbonFiber"], col, smooth=True, edge_split_deg=45.0)

    # 5 вертикальных плавников Вентури
    for f_idx, fx in enumerate([-0.315, -0.158, 0.000, 0.158, 0.315]):
        y_r = sampler.rear_y(fx, 0.220) - 0.038
        y_top = sampler.rear_y(fx, 0.268) - 0.025
        y_f = -1.950
        is_outer = (f_idx in (0, 4))
        fin_th = 0.014 if is_outer else 0.011
        z_bot_rear = 0.152 if is_outer else 0.160
        fin_2d = [
            (y_f, 0.162), (y_f + 0.015, 0.148),
            (y_r + 0.018, z_bot_rear), (y_r, z_bot_rear + 0.018),
            (y_r + 0.008, 0.220), (y_top, 0.270 if is_outer else 0.256),
            (y_top + 0.045, 0.272 if is_outer else 0.250), (y_f + 0.045, 0.190),
        ]
        make_obj_from_bmesh(f"Diffuser_Strake_{f_idx+1}",
                            make_beveled_extruded_plate(fin_2d, fin_th,
                                                        lambda py, pz, dx, xx=fx: Vector((xx + dx, py, pz)),
                                                        bevel_w=0.0024, uv_scale=4.8),
                            mats["CarbonFiber"], col, smooth=False)

    # Верхний матовый кант-уплотнитель на стыке с крашеным бампером
    g_trim = []
    for i in range(n_s):
        s = -0.96 + 1.92 * i / (n_s - 1)
        p = sampler.rear_bumper_pt(s, 0.296)
        n_xy = Vector((p.x, min(0.0, p.y + 1.62), 0.0)).normalized()
        g_trim.append([
            Vector((p.x - n_xy.x * 0.004, p.y - n_xy.y * 0.004, 0.299)),
            Vector((p.x + n_xy.x * 0.012, p.y + n_xy.y * 0.012, 0.298)),
            Vector((p.x + n_xy.x * 0.012, p.y + n_xy.y * 0.012, 0.293)),
            Vector((p.x - n_xy.x * 0.004, p.y - n_xy.y * 0.004, 0.293)),
        ])
    make_obj_from_bmesh("Diffuser_UpperTrim",
                        build_loft_bmesh(g_trim, False, True, cap_u_ends=True),
                        mats["SatinBlackABS"], col, smooth=True)

    joined = join_collection_meshes(col, "Passat3BG_Kit_Diffuser")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_diffuser.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 9. KIT 5: 120MM BURNT-TITANIUM SPORT CANNON (passat3bg_kit_exhaust_big.glb)
# ============================================================================

def build_kit_exhaust_big(sampler, mats):
    """
    Скульптурная 135мм спортивная титановая пушка-глушитель N1 слева (X=-0.470 м):
    чистым объёмом (rx=0.072, rz=0.058, z=0.238) 100% поглощает оба штатных патрубка TDI
    без каких-либо коробок и клиппинга!
    """
    col = get_collection("Kit_05_Exhaust_Big")
    x_c = -0.470
    z_c = 0.238
    y_bumper = sampler.rear_y(x_c, 0.248)

    make_exhaust_tip_obj(
        "Exhaust_Big_Tip120", center_x=x_c,
        y_start=y_bumper + 0.165,
        y_end=y_bumper - 0.138,  # ~ -2.370 м
        z_center=z_c, rx=0.072, rz=0.058, wall=0.005,
        slash_angle_deg=14.0, toe_out_deg=0.0, pitch_up_deg=1.8, segs=32,
        outer_mat=mats["BurntTitanium"], inner_mat=mats["ExhaustInnerDark"], col=col,
    )

    can_pts = [
        (x_c + 0.025, -1.72, z_c + 0.016),
        (x_c + 0.012, -1.78, z_c + 0.014),
        (x_c + 0.006, -1.83, z_c + 0.010),
        (x_c,         -2.06, z_c + 0.004),
        (x_c,         -2.12, z_c + 0.002),
    ]
    bm_can = make_tube_bmesh(can_pts, [0.032, 0.036, 0.090, 0.090, 0.068], segs=22, cap_start=True)
    make_obj_from_bmesh("Exhaust_Big_Canister", bm_can, mats["ExhaustSteel"], col, smooth=True, edge_split_deg=50.0)

    joined = join_collection_meshes(col, "Passat3BG_Kit_Exhaust_Big")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_exhaust_big.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 10. KIT 6: TWIN LEFT+RIGHT SPORT STAINLESS EXHAUST (passat3bg_kit_exhaust_dual.glb)
# ============================================================================

def build_kit_exhaust_dual(sampler, mats):
    """Раздвоенный (L+R) спортивный выхлоп Euro RS-style (овальные 140×96мм полированные патрубки, 100% скрывает TDI!)."""
    col = get_collection("Kit_06_Exhaust_Dual")
    z_c = 0.238

    for side, tag in [(-1.0, "L"), (1.0, "R")]:
        x_c = side * 0.470
        y_b = sampler.rear_y(x_c, 0.248)
        make_exhaust_tip_obj(
            f"Exhaust_Dual_Tip_{tag}", center_x=x_c,
            y_start=y_b + 0.165,
            y_end=y_b - 0.128,  # ~ -2.360 м
            z_center=z_c, rx=0.070, rz=0.048, wall=0.0045,
            slash_angle_deg=11.0, toe_out_deg=0.0, pitch_up_deg=1.0, segs=30,
            outer_mat=mats["Chrome"], inner_mat=mats["ExhaustInnerDark"], col=col,
        )
        can_pts = [(x_c, -1.78, z_c + 0.018), (x_c, -1.84, z_c + 0.014),
                   (x_c, -2.08, z_c + 0.008), (x_c, -2.14, z_c + 0.004)]
        bm_c = make_tube_bmesh(can_pts, [(0.030, 0.030), (0.094, 0.060), (0.094, 0.060), (0.066, 0.046)],
                               segs=18, cap_start=True)
        make_obj_from_bmesh(f"Exhaust_Dual_Muffler_{tag}", bm_c, mats["ExhaustSteel"], col,
                            smooth=True, edge_split_deg=50.0)

    bm_yp = make_tube_bmesh([(-0.46, -1.78, z_c + 0.018), (-0.25, -1.70, z_c + 0.024),
                             (0.0, -1.68, z_c + 0.026), (0.25, -1.70, z_c + 0.024), (0.46, -1.78, z_c + 0.018)],
                            0.028, segs=12, cap_start=True, cap_end=True)
    make_obj_from_bmesh("Exhaust_Dual_CrossoverPipe", bm_yp, mats["ExhaustSteel"], col, smooth=True)

    joined = join_collection_meshes(col, "Passat3BG_Kit_Exhaust_Dual")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_exhaust_dual.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 11. KIT 7: AUTHENTIC VW PASSAT W8 4.0L QUAD EXHAUST + W8 BADGE + CHROME GRILLE
# ============================================================================

def _create_3d_text_mesh(name, text_str, size, extrude, bevel, mat, col, location, rotation_euler):
    """Создаёт лёгкий и чёткий 3D-шильдик (resolution_u=2 -> ~180 tris вместо 1500!)."""
    fc = bpy.data.curves.new(name + "_Curve", "FONT")
    fc.body = text_str
    fc.size = size
    fc.extrude = extrude
    fc.bevel_depth = bevel
    fc.bevel_resolution = 0
    fc.resolution_u = 2
    fc.align_x = "CENTER"
    fc.align_y = "CENTER"
    fo = bpy.data.objects.new(name, fc)
    fo.location = location
    fo.rotation_euler = rotation_euler
    col.objects.link(fo)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = fo
    fo.select_set(True)
    bpy.ops.object.convert(target="MESH")
    mo = bpy.context.view_layer.objects.active
    mo.data.materials.clear()
    mo.data.materials.append(mat)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")
    return mo


def build_kit_exhaust_quad_w8(sampler, mats):
    """
    Оригинальный пакет флагмана VW Passat B5 GP (3BG) W8 4.0L 4MOTION:
    - Квад-выхлоп 2×2 овальный хром (чисто обтекает кривизну бампера, левые овалы 88×72мм на z=0.236
      полностью поглощают штатные трубы TDI без каких-либо коробок!);
    - Шильдик W8 / 4MOTION на глянцевой плашке (фронт на Y=-2.228 -> 100% закрывает стоковый TDI до Y=-2.224!);
    - Двойные хром-ламели передней решётки W8 + хром-молдинги нижнего бампера + передний шильдик W8!
    """
    col = get_collection("Kit_07_Exhaust_Quad_W8")
    z_c = 0.241

    for side, tag in [(-1.0, "L"), (1.0, "R")]:
        x_in = side * 0.425
        x_out = side * 0.515
        for xt, ptag in [(x_in, "In"), (x_out, "Out")]:
            y_b = sampler.rear_y(xt, 0.248)
            y_end = y_b - 0.122  # ступенчатый заводской выступ по дуге бампера (100% закрывает сток TDI!)
            make_exhaust_tip_obj(
                f"W8_QuadTip_{tag}_{ptag}", center_x=xt,
                y_start=y_b + 0.155, y_end=y_end,
                z_center=z_c, rx=0.045, rz=0.037, wall=0.0042,
                slash_angle_deg=9.0, toe_out_deg=0.0, pitch_up_deg=0.6, segs=22,
                outer_mat=mats["Chrome"], inner_mat=mats["ExhaustInnerDark"], col=col,
            )
            bm_cn = make_tube_bmesh([(side * 0.470, -2.04, z_c + 0.004), (xt, y_b + 0.130, z_c)],
                                    0.032, segs=10)
            make_obj_from_bmesh(f"W8_YBranch_{tag}_{ptag}", bm_cn, mats["ExhaustSteel"], col, smooth=True)

        xm = side * 0.470
        bm_c = make_tube_bmesh(
            [(xm, -1.78, z_c + 0.016), (xm, -1.84, z_c + 0.012), (xm, -2.04, z_c + 0.006), (xm, -2.09, z_c + 0.004)],
            [(0.030, 0.030), (0.095, 0.056), (0.095, 0.056), (0.052, 0.038)], segs=14, cap_start=True,
        )
        make_obj_from_bmesh(f"W8_Muffler_{tag}", bm_c, mats["ExhaustSteel"], col, smooth=True, edge_split_deg=50.0)

    bm_yp = make_tube_bmesh(
        [(-0.46, -1.78, z_c + 0.016), (-0.22, -1.70, z_c + 0.022),
         (0.0, -1.68, z_c + 0.024), (0.22, -1.70, z_c + 0.022), (0.46, -1.78, z_c + 0.016)],
        0.026, segs=10, cap_start=True, cap_end=True,
    )
    make_obj_from_bmesh("W8_CrossoverPipe", bm_yp, mats["ExhaustSteel"], col, smooth=True)

    # 2. Задний шильдик W8 / 4MOTION (гарантированно перекрывает стоковый TDI X[0.391..0.455] Y[-2.224..-2.194]!)
    bx_c, bz_c = 0.428, 0.799
    y_c, _ = sampler.trunk_rear_y(bx_c, bz_c)
    y_l, _ = sampler.trunk_rear_y(bx_c - 0.052, bz_c)
    y_r, _ = sampler.trunk_rear_y(bx_c + 0.052, bz_c)
    y_u, _ = sampler.trunk_rear_y(bx_c, bz_c + 0.022)
    y_d, _ = sampler.trunk_rear_y(bx_c, bz_c - 0.022)
    rot_z = math.atan2(y_r - y_l, 0.104)
    rot_x = math.pi * 0.5 + math.atan2(y_u - y_d, 0.044)

    # Фронтальная плоскость плашки с гарантированным запасом 4мм перед стоковым TDI (Y <= -2.228 на левом крае!)
    def plaque_front_y(x):
        y_surf, _ = sampler.trunk_rear_y(x, bz_c)
        # Линейная касательная с гарантированным перекрытием Y=-2.224 при x=0.392
        y_ref = -2.223 + (x - bx_c) * math.tan(rot_z)
        return min(y_surf - 0.018, y_ref)

    g_plaque = []
    for ix in range(8):
        x = bx_c - 0.060 + 0.120 * ix / 7.0
        yt, _ = sampler.trunk_rear_y(x, bz_c + 0.021)
        yb, _ = sampler.trunk_rear_y(x, bz_c - 0.021)
        yf = plaque_front_y(x)
        g_plaque.append([
            Vector((x, yb + 0.002, bz_c - 0.022)),
            Vector((x, yf,         bz_c - 0.019)),
            Vector((x, yf,         bz_c + 0.019)),
            Vector((x, yt + 0.002, bz_c + 0.022)),
        ])
    make_obj_from_bmesh("W8_TrunkPlaque_Base",
                        build_loft_bmesh(g_plaque, False, True, cap_u_ends=True),
                        mats["GlossBlack"], col, smooth=False)

    yf_w = plaque_front_y(bx_c - 0.016) - 0.0022
    yf_8 = plaque_front_y(bx_c + 0.020) - 0.0022
    _create_3d_text_mesh(
        "W8_RearBadge_W", "W", size=0.034, extrude=0.0022, bevel=0.0005,
        mat=mats["Chrome"], col=col,
        location=Vector((bx_c - 0.016, yf_w, bz_c)),
        rotation_euler=(rot_x, 0.0, rot_z),
    )
    _create_3d_text_mesh(
        "W8_RearBadge_8", "8", size=0.035, extrude=0.0022, bevel=0.0005,
        mat=mats["BadgeRed"], col=col,
        location=Vector((bx_c + 0.020, yf_8, bz_c)),
        rotation_euler=(rot_x, 0.0, rot_z),
    )
    y_4m, _ = sampler.trunk_rear_y(bx_c, 0.758)
    _create_3d_text_mesh(
        "W8_RearBadge_4MOTION", "4MOTION", size=0.016, extrude=0.0018, bevel=0.0003,
        mat=mats["Chrome"], col=col,
        location=Vector((bx_c, y_4m - 0.006, 0.758)),
        rotation_euler=(rot_x, 0.0, rot_z),
    )

    # 3. Хром-акценты передней решётки W8 + нижние хром-полосы бампера + передний шильдик W8
    z_g_bot, z_g_top = 0.516, 0.676
    xw_bot, xw_top = 0.278, 0.348
    for idx in range(4):
        frac = (idx + 1) / 5.0
        z_slat = z_g_bot + (z_g_top - z_g_bot) * frac
        xw = (xw_bot - 0.008) + (xw_top - xw_bot) * frac
        segs = [(-xw, -0.072, "L"), (0.072, xw, "R")] if idx in (1, 2) else [(-xw, xw, "")]
        for x0_s, x1_s, stag in segs:
            for dz_off, otag in [(-0.0055, "Lo"), (0.0055, "Hi")]:
                pts = [
                    Vector((x0_s + (x1_s - x0_s) * ix / 6.0,
                            BS.eval_front_face_y(x0_s + (x1_s - x0_s) * ix / 6.0, z_slat + dz_off) + 0.0055,
                            z_slat + dz_off))
                    for ix in range(7)
                ]
                make_obj_from_bmesh(f"W8_GrilleChrome_{idx+1}{stag}_{otag}",
                                    make_tube_bmesh(pts, 0.0029, segs=6, cap_start=True, cap_end=True),
                                    mats["Chrome"], col, smooth=True)

    for x0_b, x1_b, btag in [(-0.66, -0.34, "L"), (-0.28, 0.28, "C"), (0.34, 0.66, "R")]:
        pts_b = [
            Vector((x0_b + (x1_b - x0_b) * k / 7.0,
                    sampler.front_y(x0_b + (x1_b - x0_b) * k / 7.0, 0.296) + 0.006,
                    0.296))
            for k in range(8)
        ]
        make_obj_from_bmesh(f"W8_LowerGrilleChrome_{btag}",
                            make_tube_bmesh(pts_b, 0.0044, segs=6, cap_start=True, cap_end=True),
                            mats["Chrome"], col, smooth=True)

    # Передний шильдик W8 на решётке радиатора (крупнее и контрастнее: глянцевая база + хром W + красная 8!)
    fx_b, fz_b = 0.198, 0.596
    fy_b = BS.eval_front_face_y(fx_b, fz_b) + 0.009
    fy_l = BS.eval_front_face_y(fx_b - 0.03, fz_b)
    fy_r = BS.eval_front_face_y(fx_b + 0.03, fz_b)
    slope_f = math.atan2(fy_r - fy_l, 0.06)
    f_rz = math.pi + slope_f
    bm_fb = bmesh.new()
    mat_fb = Matrix.Translation((fx_b, fy_b - 0.002, fz_b)) @ Matrix.Rotation(slope_f, 4, "Z")
    bmesh.ops.create_cube(bm_fb, size=1.0, matrix=mat_fb @ Matrix.Diagonal((0.066, 0.007, 0.030, 1.0)))
    make_obj_from_bmesh("W8_FrontBadge_Backing", bm_fb, mats["GlossBlack"], col, smooth=False)
    _create_3d_text_mesh(
        "W8_FrontBadge_W", "W", size=0.023, extrude=0.0020, bevel=0.0004,
        mat=mats["Chrome"], col=col,
        location=Vector((fx_b - 0.011, fy_b + 0.003 - 0.011 * math.tan(slope_f), fz_b)),
        rotation_euler=(math.pi * 0.5, 0.0, f_rz),
    )
    _create_3d_text_mesh(
        "W8_FrontBadge_8", "8", size=0.024, extrude=0.0020, bevel=0.0004,
        mat=mats["BadgeRed"], col=col,
        location=Vector((fx_b + 0.014, fy_b + 0.003 + 0.014 * math.tan(slope_f), fz_b)),
        rotation_euler=(math.pi * 0.5, 0.0, f_rz),
    )

    joined = join_collection_meshes(col, "Passat3BG_Kit_Exhaust_Quad_W8")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_exhaust_quad_w8.glb")
    export_objects_glb([joined], out_glb)
    return [joined], out_glb


# ============================================================================
# 12. KIT 8: 18" BBS LM DEEP-DISH SPORT WHEEL + SEPARATE BRAKE ASSEMBLY (~4,200 tris!)
# ============================================================================

def build_kit_wheel_18(mats):
    """
    18" спортивное колесо BBS LM (225/40 R18) + отдельный невращающийся BrakeAssembly (~4,200 tris):
    - Глубокая чёрная низкопрофильная резина с плечевыми блоками;
    - 56мм зеркальная 2-ступенчатая полка deep-dish (Chrome);
    - Тёмно-титановые (AlloyGunmetal) 10 Y-спиц BBS LM + 20 чётких 3D-хром болтов обода СНАРУЖИ кольца +
      5 утопленных тёмных колодцев с хромированными болтами M14 + объёмный VW-колпачок;
    - Отдельный `BrakeAssembly`: 344мм перфорированный вентилируемый тормозной диск + красный 4-поршневой Brembo суппорт!
    """
    col_w = get_collection("Kit_08_Wheel_18_Spin")
    col_b = get_collection("Kit_08_Wheel_18_Brake")

    r_tire = 0.318
    r_rim = 0.242
    r_barrel = 0.205
    hw_tire = 0.113
    hw_rim = 0.106
    x_face = 0.048

    # 1.1 Шина 225/40 R18 (36 угловых сегментов × 18 точек профиля -> плавная и лёгкая!)
    tire_prof = [
        (-hw_rim * 0.96, r_rim - 0.005),
        (-hw_tire * 0.95, r_rim + 0.014),
        (-hw_tire * 1.02, r_rim + 0.038),
        (-hw_tire * 0.98, r_tire - 0.014),
        (-hw_tire * 0.84, r_tire),
        (-hw_tire * 0.52, r_tire + 0.0018),
        (-hw_tire * 0.44, r_tire - 0.0055),
        (-hw_tire * 0.36, r_tire + 0.0018),
        (-hw_tire * 0.06, r_tire + 0.0020),
        ( 0.00,           r_tire - 0.0055),
        ( hw_tire * 0.06, r_tire + 0.0020),
        ( hw_tire * 0.36, r_tire + 0.0018),
        ( hw_tire * 0.44, r_tire - 0.0055),
        ( hw_tire * 0.52, r_tire + 0.0018),
        ( hw_tire * 0.84, r_tire),
        ( hw_tire * 0.98, r_tire - 0.014),
        ( hw_tire * 1.02, r_rim + 0.038),
        ( hw_tire * 0.95, r_rim + 0.014),
        ( hw_rim * 0.96,  r_rim - 0.005),
    ]
    n_t = 36
    g_tire = []
    for k in range(n_t):
        a = 2.0 * math.pi * k / n_t
        ca, sa = math.cos(a), math.sin(a)
        blk = 0.0030 if (k % 2 == 0) else -0.0008
        row = []
        for idx, (px, pr) in enumerate(tire_prof):
            rr = pr + (blk if idx in (4, 5, 13, 14) else (0.5 * blk if idx in (7, 8, 10, 11) else 0.0))
            row.append(Vector((px, rr * ca, rr * sa)))
        g_tire.append(row)
    make_obj_from_bmesh("Wheel18_Tire_225_40", build_loft_bmesh(g_tire, True, True),
                        mats["TireRubber"], col_w, smooth=True, edge_split_deg=50.0)

    # 1.2 2-ступенчатая зеркальная полированная полка Deep-Dish (36 сегментов)
    lip_prof = [
        ( hw_rim,         r_rim),
        ( hw_rim - 0.007, r_rim + 0.002),
        ( hw_rim - 0.015, r_rim - 0.011),
        ( hw_rim - 0.036, r_rim - 0.015),
        ( hw_rim - 0.044, r_rim - 0.029),
        ( x_face + 0.009, r_barrel + 0.007),
        ( x_face,         r_barrel - 0.002),
        ( x_face - 0.012, r_barrel - 0.005),
        (-hw_rim + 0.024, r_barrel - 0.004),
        (-hw_rim,         r_rim),
        (-hw_rim,         r_rim - 0.011),
        (-hw_rim + 0.020, r_barrel - 0.012),
        ( hw_rim - 0.018, r_barrel - 0.012),
        ( hw_rim,         r_rim - 0.007),
    ]
    g_lip = [[Vector((px, pr * math.cos(2 * math.pi * k / 36), pr * math.sin(2 * math.pi * k / 36)))
              for (px, pr) in lip_prof] for k in range(36)]
    make_obj_from_bmesh("Wheel18_SteppedBarrel_Chrome", build_loft_bmesh(g_lip, True, True),
                        mats["PolishedAlloyLip"], col_w, smooth=True, edge_split_deg=34.0)

    # 1.3 Посадочное кольцо звёздочки + конусная чаша ступицы 5×112 (AlloyGunmetal)
    ring_prof = [
        (x_face + 0.008, r_barrel + 0.006),
        (x_face + 0.008, r_barrel - 0.016),
        (x_face - 0.010, r_barrel - 0.016),
        (x_face - 0.010, r_barrel + 0.006),
    ]
    g_ring = [[Vector((px, pr * math.cos(2 * math.pi * k / 30), pr * math.sin(2 * math.pi * k / 30)))
               for (px, pr) in ring_prof] for k in range(30)]
    make_obj_from_bmesh("Wheel18_FaceMountRing", build_loft_bmesh(g_ring, True, True),
                        mats["AlloyGunmetal"], col_w, smooth=True, edge_split_deg=42.0)

    hub_prof = [
        (x_face + 0.014, 0.032),
        (x_face - 0.005, 0.036),
        (x_face - 0.009, 0.070),
        (x_face + 0.006, 0.084),
        (x_face - 0.018, 0.084),
        (x_face - 0.028, 0.068),
        (x_face - 0.028, 0.030),
    ]
    g_hub = [[Vector((px, pr * math.cos(2 * math.pi * k / 24), pr * math.sin(2 * math.pi * k / 24)))
              for (px, pr) in hub_prof] for k in range(24)]
    make_obj_from_bmesh("Wheel18_CenterHub", build_loft_bmesh(g_hub, True, True),
                        mats["AlloyGunmetal"], col_w, smooth=True, edge_split_deg=42.0)

    # 1.4 10 Скульптурных BBS LM Y-спиц (4 станции вдоль луча -> чёткие грани и экономия треугольников!)
    bm_spokes = bmesh.new()
    for iy in range(10):
        a0 = 2.0 * math.pi * iy / 10.0
        for br in (-1.0, 1.0):
            stations = [
                (0.074, br * 0.042, 0.0095, x_face + 0.003, x_face - 0.016),
                (0.115, br * 0.076, 0.0082, x_face + 0.009, x_face - 0.011),
                (0.162, br * 0.130, 0.0074, x_face + 0.009, x_face - 0.009),
                (0.198, br * 0.152, 0.0078, x_face + 0.006, x_face - 0.010),
            ]
            rings = []
            for rr, da, hw, xf, xb in stations:
                ang = a0 + da
                ca, sa = math.cos(ang), math.sin(ang)
                ty, tz = -sa, ca
                xm = 0.5 * (xf + xb)
                pts_r = [
                    Vector((xf,         rr * ca - ty * hw * 0.65, rr * sa - tz * hw * 0.65)),
                    Vector((xf,         rr * ca + ty * hw * 0.65, rr * sa + tz * hw * 0.65)),
                    Vector((xm + 0.003, rr * ca + ty * hw,        rr * sa + tz * hw)),
                    Vector((xb,         rr * ca + ty * hw * 0.72, rr * sa + tz * hw * 0.72)),
                    Vector((xb,         rr * ca - ty * hw * 0.72, rr * sa - tz * hw * 0.72)),
                    Vector((xm + 0.003, rr * ca - ty * hw,        rr * sa - tz * hw)),
                ]
                rings.append([bm_spokes.verts.new(p) for p in pts_r])
            for si in range(len(rings) - 1):
                r0, r1 = rings[si], rings[si + 1]
                for ci in range(6):
                    ci2 = (ci + 1) % 6
                    bm_spokes.faces.new([r0[ci], r0[ci2], r1[ci2], r1[ci]])
    bmesh.ops.recalc_face_normals(bm_spokes, faces=bm_spokes.faces)
    make_obj_from_bmesh("Wheel18_BBS_YSpokes", bm_spokes, mats["AlloyGunmetal"], col_w,
                        smooth=True, edge_split_deg=42.0)

    # 1.5 20 ОТЧЁТЛИВО ВИДИМЫХ хромированных болтиков сборки BBS LM по периметру полки + 5 болтов M14 + вентиль!
    bm_hw = bmesh.new()
    for ib in range(20):
        # Ставим чётко на видимой фаске кольца звёздочки (r = 0.194, x = x_face + 0.012) между Y-спицами!
        a = 2.0 * math.pi * (ib + 0.5) / 20.0
        pos = Vector((x_face + 0.012, 0.194 * math.cos(a), 0.194 * math.sin(a)))
        mat_b = Matrix.Translation(pos) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm_hw, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.0054, radius2=0.0046, depth=0.008, matrix=mat_b)
    # 5 хромированных болтов M14
    for il in range(5):
        a = 2.0 * math.pi * il / 5.0
        pos = Vector((x_face - 0.001, 0.053 * math.cos(a), 0.053 * math.sin(a)))
        mat_l = Matrix.Translation(pos) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm_hw, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.0095, radius2=0.0085, depth=0.014, matrix=mat_l)
    # Металлический ниппель в хром-полке
    mat_v = Matrix.Translation((hw_rim - 0.026, 0.220, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "X")
    bmesh.ops.create_cone(bm_hw, cap_ends=True, cap_tris=False, segments=6,
                          radius1=0.0045, radius2=0.0035, depth=0.018, matrix=mat_v)
    bmesh.ops.recalc_face_normals(bm_hw, faces=bm_hw.faces)
    make_obj_from_bmesh("Wheel18_ChromeHardware", bm_hw, mats["Chrome"], col_w, smooth=False)

    # 5 тёмных колодцев вокруг колёсных болтов (создают визуальную глубину ступицы!)
    bm_wells = bmesh.new()
    for il in range(5):
        a = 2.0 * math.pi * il / 5.0
        pos = Vector((x_face - 0.0075, 0.053 * math.cos(a), 0.053 * math.sin(a)))
        mat_w = Matrix.Translation(pos) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm_wells, cap_ends=True, cap_tris=False, segments=10,
                              radius1=0.0135, radius2=0.0135, depth=0.004, matrix=mat_w)
    make_obj_from_bmesh("Wheel18_LugWells", bm_wells, mats["SatinBlackABS"], col_w, smooth=False)

    # 1.6 Центральный колпачок VW
    bm_cap = bmesh.new()
    bmesh.ops.create_cone(bm_cap, cap_ends=True, cap_tris=False, segments=20,
                          radius1=0.032, radius2=0.030, depth=0.010,
                          matrix=Matrix.Translation((x_face + 0.011, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"))
    make_obj_from_bmesh("Wheel18_VW_CapBase", bm_cap, mats["GlossBlack"], col_w, smooth=True)

    ring_c = [Vector((x_face + 0.016, 0.028 * math.cos(2 * math.pi * k / 18), 0.028 * math.sin(2 * math.pi * k / 18)))
              for k in range(19)]
    make_obj_from_bmesh("Wheel18_VW_CapRing", make_tube_bmesh(ring_c, 0.0022, segs=5),
                        mats["Chrome"], col_w, smooth=True)
    for s_i, st in enumerate([
        [(-0.016, 0.018), (-0.007, -0.015), (0.0, 0.003), (0.007, -0.015), (0.016, 0.018)],
        [(-0.010, 0.018), (0.0, 0.002), (0.010, 0.018)],
    ]):
        make_obj_from_bmesh(f"Wheel18_VW_Stroke_{s_i}",
                            make_tube_bmesh([Vector((x_face + 0.0165, py, pz)) for (py, pz) in st],
                                            0.0020, segs=5, cap_start=True, cap_end=True),
                            mats["Chrome"], col_w, smooth=True)

    # ------------------------------------------------------------------
    # PART 2: SEPARATE NON-SPINNING BRAKE ASSEMBLY (`BrakeAssembly`)
    # ------------------------------------------------------------------
    x_rot = -0.024
    r_disc = 0.172
    r_hat = 0.094

    # 2.1 Перфорированный тормозной диск (28 сегментов -> круглый и лёгкий!)
    for d_off, d_lbl in [(-0.0095, "In"), (0.0095, "Out")]:
        bm_d = bmesh.new()
        uv_d = bm_d.loops.layers.uv.new("UVMap")
        segs_d = 28
        ring_of, ring_if, ring_ob, ring_ib = [], [], [], []
        for k in range(segs_d):
            a = 2.0 * math.pi * k / segs_d
            ca, sa = math.cos(a), math.sin(a)
            xf, xb = x_rot + d_off + 0.004, x_rot + d_off - 0.004
            ring_of.append(bm_d.verts.new((xf, r_disc * ca, r_disc * sa)))
            ring_if.append(bm_d.verts.new((xf, r_hat * ca, r_hat * sa)))
            ring_ob.append(bm_d.verts.new((xb, r_disc * ca, r_disc * sa)))
            ring_ib.append(bm_d.verts.new((xb, r_hat * ca, r_hat * sa)))

        def _uv_pt(co):
            return (0.5 + 0.49 * (co.y / r_disc), 0.5 + 0.49 * (co.z / r_disc))

        for k in range(segs_d):
            k2 = (k + 1) % segs_d
            for ff in [
                bm_d.faces.new([ring_if[k], ring_of[k], ring_of[k2], ring_if[k2]]),
                bm_d.faces.new([ring_ib[k2], ring_ob[k2], ring_ob[k], ring_ib[k]]),
                bm_d.faces.new([ring_ob[k], ring_of[k], ring_of[k2], ring_ob[k2]]),
                bm_d.faces.new([ring_if[k], ring_ib[k], ring_ib[k2], ring_if[k2]]),
            ]:
                for lp in ff.loops:
                    lp[uv_d].uv = _uv_pt(lp.vert.co)
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        make_obj_from_bmesh(f"Brake_RotorFace_{d_lbl}", bm_d, mats["BrakeRotorSteel"], col_b,
                            smooth=True, edge_split_deg=42.0)

    # 2.2 16 реальных 3D-лопаток вентиляции между щёками
    bm_v = bmesh.new()
    for k in range(16):
        a = 2.0 * math.pi * k / 16.0
        ca, sa = math.cos(a), math.sin(a)
        ty, tz = -sa * 0.0038, ca * 0.0038
        r0, r1 = r_hat + 0.006, r_disc - 0.003
        x0, x1 = x_rot - 0.0065, x_rot + 0.0065
        vs = [
            bm_v.verts.new((x0, r0 * ca - ty, r0 * sa - tz)),
            bm_v.verts.new((x0, r0 * ca + ty, r0 * sa + tz)),
            bm_v.verts.new((x0, r1 * ca + ty, r1 * sa + tz)),
            bm_v.verts.new((x0, r1 * ca - ty, r1 * sa - tz)),
            bm_v.verts.new((x1, r0 * ca - ty, r0 * sa - tz)),
            bm_v.verts.new((x1, r0 * ca + ty, r0 * sa + tz)),
            bm_v.verts.new((x1, r1 * ca + ty, r1 * sa + tz)),
            bm_v.verts.new((x1, r1 * ca - ty, r1 * sa - tz)),
        ]
        for fi in [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]:
            bm_v.faces.new([vs[i] for i in fi])
    bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
    make_obj_from_bmesh("Brake_RotorVents", bm_v, mats["RotorHatDark"], col_b, smooth=False)

    # 2.3 Анодированная ступичная шляпка + 10 боббинов + пыльник
    bm_hat = bmesh.new()
    bmesh.ops.create_cone(
        bm_hat, cap_ends=True, cap_tris=False, segments=22,
        radius1=r_hat + 0.002, radius2=0.076, depth=0.036,
        matrix=Matrix.Translation((x_rot + 0.012, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    make_obj_from_bmesh("Brake_RotorHat", bm_hat, mats["RotorHatDark"], col_b, smooth=True, edge_split_deg=45.0)

    bm_bob = bmesh.new()
    for ib in range(10):
        a = 2.0 * math.pi * ib / 10.0
        mat_bb = Matrix.Translation((x_rot + 0.014, (r_hat - 0.002) * math.cos(a), (r_hat - 0.002) * math.sin(a))) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.create_cone(bm_bob, cap_ends=True, cap_tris=False, segments=6,
                              radius1=0.0055, radius2=0.0055, depth=0.006, matrix=mat_bb)
    make_obj_from_bmesh("Brake_FloatingBobbins", bm_bob, mats["Chrome"], col_b, smooth=False)

    bm_ds = bmesh.new()
    bmesh.ops.create_cone(
        bm_ds, cap_ends=True, cap_tris=False, segments=22,
        radius1=r_disc + 0.010, radius2=r_disc + 0.010, depth=0.003,
        matrix=Matrix.Translation((x_rot - 0.022, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    make_obj_from_bmesh("Brake_DustShield", bm_ds, mats["SatinBlackABS"], col_b, smooth=True)

    # 2.4 Скульптурный красный 4-поршневой суппорт Brembo
    n_ca = 12
    a_start, a_end = math.radians(-32.0), math.radians(46.0)
    r_c_in, r_c_out = 0.114, 0.193
    x_c_out, x_c_in = x_rot + 0.044, x_rot - 0.036

    g_cal = []
    for i in range(n_ca):
        t = i / (n_ca - 1)
        ang = a_start + (a_end - a_start) * t
        ca, sa = math.cos(ang), math.sin(ang)
        end_taper = math.sin(t * math.pi) ** 0.35
        piston_bulge = 0.007 * (math.exp(-((t - 0.32) / 0.14) ** 2) + math.exp(-((t - 0.68) / 0.14) ** 2))
        r_lo = r_c_in + 0.012 * (1.0 - end_taper)
        r_hi = r_c_out - 0.014 * (1.0 - end_taper)
        xo = x_rot + 0.018 + (x_c_out - (x_rot + 0.018)) * end_taper + piston_bulge
        xi = x_rot - 0.016 - ((x_rot - 0.016) - x_c_in) * end_taper - piston_bulge * 0.7
        sec = [
            (xo - 0.007, r_lo), (xo, r_lo + 0.012), (xo + 0.002, 0.5 * (r_lo + r_hi)),
            (xo - 0.004, r_hi - 0.010), (xo - 0.016, r_hi), (xi + 0.014, r_hi),
            (xi + 0.004, r_hi - 0.010), (xi, 0.5 * (r_lo + r_hi)), (xi + 0.006, r_lo + 0.012), (xi + 0.012, r_lo),
        ]
        g_cal.append([Vector((px, pr * ca, pr * sa)) for (px, pr) in sec])
    make_obj_from_bmesh("Brake_Caliper_Red4Pot", build_loft_bmesh(g_cal, False, True, cap_u_ends=True),
                        mats["CaliperRed"], col_b, smooth=True, edge_split_deg=52.0)

    g_pad = []
    for i in range(5):
        t = 0.22 + 0.56 * i / 4.0
        ang = a_start + (a_end - a_start) * t
        ca, sa = math.cos(ang), math.sin(ang)
        g_pad.append([
            Vector((x_rot + 0.024, (r_c_out - 0.016) * ca, (r_c_out - 0.016) * sa)),
            Vector((x_rot + 0.024, (r_c_out + 0.001) * ca, (r_c_out + 0.001) * sa)),
            Vector((x_rot - 0.024, (r_c_out + 0.001) * ca, (r_c_out + 0.001) * sa)),
            Vector((x_rot - 0.024, (r_c_out - 0.016) * ca, (r_c_out - 0.016) * sa)),
        ])
    make_obj_from_bmesh("Brake_Caliper_PadBridge", build_loft_bmesh(g_pad, False, True, True),
                        mats["BrakePadDark"], col_b, smooth=False)

    g_logo = []
    for i in range(6):
        t = 0.24 + 0.52 * i / 5.0
        ang = a_start + (a_end - a_start) * t
        ca, sa = math.cos(ang), math.sin(ang)
        r_m = 0.5 * (r_c_in + r_c_out)
        xo = x_c_out + 0.0075
        g_logo.append([
            Vector((xo, (r_m - 0.006) * ca, (r_m - 0.006) * sa)),
            Vector((xo + 0.002, (r_m - 0.005) * ca, (r_m - 0.005) * sa)),
            Vector((xo + 0.002, (r_m + 0.005) * ca, (r_m + 0.005) * sa)),
            Vector((xo, (r_m + 0.006) * ca, (r_m + 0.006) * sa)),
        ])
    make_obj_from_bmesh("Brake_Caliper_SilverAccent", build_loft_bmesh(g_logo, False, True, True),
                        mats["Chrome"], col_b, smooth=True)

    bm_bl = bmesh.new()
    a_top = a_end - math.radians(10.0)
    bmesh.ops.create_cone(
        bm_bl, cap_ends=True, cap_tris=False, segments=6, radius1=0.005, radius2=0.004, depth=0.018,
        matrix=Matrix.Translation((x_rot + 0.012, (r_c_out + 0.004) * math.cos(a_top), (r_c_out + 0.004) * math.sin(a_top))),
    )
    make_obj_from_bmesh("Brake_Bleeder", bm_bl, mats["Chrome"], col_b, smooth=False)

    wheel_obj = join_collection_meshes(col_w, "WheelAssembly")
    brake_obj = join_collection_meshes(col_b, "BrakeAssembly")
    out_glb = os.path.join(OUT_DIR, "passat3bg_kit_wheel_18.glb")
    export_objects_glb([wheel_obj, brake_obj], out_glb)
    return [wheel_obj, brake_obj], out_glb


# ============================================================================
# 13. ГЛАВНАЯ СБОРКА И ОТЧЁТ
# ============================================================================

def main():
    print("=== [Passat 3BG Tuning Kit Builder v2] Loading reference GLB & building BVH ===")
    sampler = PassatSurfaceSampler(GLB_REF_PATH)
    tex = generate_textures()
    mats = build_materials(tex)

    builders = [
        ("passat3bg_kit_lip.glb", lambda: build_kit_lip(sampler, mats)),
        ("passat3bg_kit_gt_wing.glb", lambda: build_kit_gt_wing(sampler, mats)),
        ("passat3bg_kit_widebody.glb", lambda: build_kit_widebody(sampler, mats)),
        ("passat3bg_kit_diffuser.glb", lambda: build_kit_diffuser(sampler, mats)),
        ("passat3bg_kit_exhaust_big.glb", lambda: build_kit_exhaust_big(sampler, mats)),
        ("passat3bg_kit_exhaust_dual.glb", lambda: build_kit_exhaust_dual(sampler, mats)),
        ("passat3bg_kit_exhaust_quad_w8.glb", lambda: build_kit_exhaust_quad_w8(sampler, mats)),
        ("passat3bg_kit_wheel_18.glb", lambda: build_kit_wheel_18(mats)),
    ]

    report = {}
    print("\n=== EXPORT SUMMARY (REV 2) ===")
    for fname, fn in builders:
        objs, path = fn()
        tris = count_tris(objs)
        kb = os.path.getsize(path) / 1024.0
        report[fname] = {"path": path, "objects": [o.name for o in objs], "tris": tris, "kb": round(kb, 1)}
        print(f"  [OK] {fname:34s} | {tris:5d} tris | {kb:6.1f} KB | objs={[o.name for o in objs]}")

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    rep_path = os.path.join(OUT_DIR, "kits_build_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\nSaved master blend: {BLEND_OUT}")
    print(f"Saved report:       {rep_path}")


if __name__ == "__main__":
    main()
