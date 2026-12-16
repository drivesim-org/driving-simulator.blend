# -*- coding: utf-8 -*-
"""
Генератор аутентичной приборной панели и центральной консоли
Mercedes-Benz Sprinter W901 / W903 CDI (2000–2006) для kastenwagen.

Создаёт:
  - Высокодетализированные текстуры щитка приборов CDI (0-180 км/ч, тахометр,
    янтарный дисплей LCD, топливо/температура, контрольные лампы) и центральной
    консоли (магнитола Mercedes-Benz Sound 30, клавиши ASR/ЦЗ, шкалы HVAC).
  - Сборку `kastenwagen_cockpit_upgrade.blend` с упакованными текстурами
    (существующие `kastenwagen_lod0.glb` и `.blend` НЕ изменяются!).
"""

import math
import os
import subprocess
import sys

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/steering_wheels/bmw_mb_opel"
TEX_DIR = os.path.join(OUT_DIR, "textures")
CLUSTER_TEX = os.path.join(TEX_DIR, "sprinter_cluster_cdi.png")
RADIO_TEX = os.path.join(TEX_DIR, "sprinter_sound30_radio.png")
HVAC_TEX = os.path.join(TEX_DIR, "sprinter_hvac_panel.png")
SHIFT_TEX = os.path.join(TEX_DIR, "sprinter_shift_cap.png")


# ==============================================================================
# ГЕНЕРАЦИЯ ВЫСОКОКОНТРАСТНЫХ ТЕКСТУР SPRINTER W901/W903 CDI (СИСТЕМНЫЙ PYTHON + PIL)
# ==============================================================================
def generate_sprinter_textures_pil():
    """Сгенерировать чёткие текстуры щитка приборов, магнитолы Sound 30, климата и рукоятки КПП."""
    from PIL import Image, ImageDraw, ImageFont

    os.makedirs(TEX_DIR, exist_ok=True)
    f_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    f_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    # ------------------------------------------------------------------
    # 1. ЩИТОК ПРИБОРОВ MERCEDES-BENZ SPRINTER W901 / W903 CDI (1024x384)
    # ------------------------------------------------------------------
    W, H = 1024, 384
    img = Image.new("RGB", (W, H), (14, 16, 19))
    d = ImageDraw.Draw(img)

    # Тёмно-антрацитовая маска панели и мягкая рамка вокруг циферблатов
    d.rounded_rectangle([14, 14, W - 14, H - 14], radius=28, fill=(18, 20, 24), outline=(44, 48, 56), width=3)

    def draw_dial(cx, cy, r_outer, ticks, labels, start_deg, end_deg, needle_frac,
                  red_from_frac=None, unit_txt="", sub_txt=""):
        # Тёмный корпус циферблата + тонкое серебристо-серое кольцо
        d.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer],
                  fill=(10, 12, 15), outline=(66, 72, 82), width=4)
        d.ellipse([cx - r_outer + 8, cy - r_outer + 8, cx + r_outer - 8, cy + r_outer - 8],
                  fill=(12, 14, 18), outline=(30, 34, 40), width=2)

        # Красная зона (для тахометра CDI)
        if red_from_frac is not None:
            n_arc = 36
            for k in range(n_arc):
                f0 = red_from_frac + (1.0 - red_from_frac) * (k / n_arc)
                f1 = red_from_frac + (1.0 - red_from_frac) * ((k + 1) / n_arc)
                a0 = math.radians(start_deg + (end_deg - start_deg) * f0)
                a1 = math.radians(start_deg + (end_deg - start_deg) * f1)
                p1 = (cx + (r_outer - 14) * math.cos(a0), cy + (r_outer - 14) * math.sin(a0))
                p2 = (cx + (r_outer - 28) * math.cos(a0), cy + (r_outer - 28) * math.sin(a0))
                p3 = (cx + (r_outer - 28) * math.cos(a1), cy + (r_outer - 28) * math.sin(a1))
                p4 = (cx + (r_outer - 14) * math.cos(a1), cy + (r_outer - 14) * math.sin(a1))
                d.polygon([p1, p2, p3, p4], fill=(215, 38, 28))

        # Риски шкалы
        n_minor = (ticks - 1) * 2
        for k in range(n_minor + 1):
            frac = k / max(n_minor, 1)
            ang = math.radians(start_deg + (end_deg - start_deg) * frac)
            is_maj = (k % 2 == 0)
            r0 = r_outer - 14
            r1 = r_outer - (32 if is_maj else 22)
            col = (242, 165, 58) if (red_from_frac is None or frac < red_from_frac) else (245, 55, 42)
            if is_maj and (red_from_frac is None or frac < red_from_frac):
                col = (238, 240, 244)
            d.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                    (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))],
                   fill=col, width=4 if is_maj else 2)

        # Числа на шкале
        fn_num = ImageFont.truetype(f_bold, 22)
        for i, lbl in enumerate(labels):
            frac = i / max(len(labels) - 1, 1)
            ang = math.radians(start_deg + (end_deg - start_deg) * frac)
            rn = r_outer - 54
            tx = cx + rn * math.cos(ang)
            ty = cy + rn * math.sin(ang)
            bbox = d.textbbox((0, 0), lbl, font=fn_num)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            col = (242, 244, 248) if (red_from_frac is None or frac < red_from_frac) else (245, 72, 55)
            d.text((tx - tw * 0.5, ty - th * 0.5 - 2), lbl, fill=col, font=fn_num)

        fn_u = ImageFont.truetype(f_bold, 15)
        if unit_txt:
            bb = d.textbbox((0, 0), unit_txt, font=fn_u)
            d.text((cx - (bb[2] - bb[0]) * 0.5, cy - 36), unit_txt, fill=(195, 200, 208), font=fn_u)
        if sub_txt:
            fn_s = ImageFont.truetype(f_reg, 12)
            bb = d.textbbox((0, 0), sub_txt, font=fn_s)
            d.text((cx - (bb[2] - bb[0]) * 0.5, cy + 56), sub_txt, fill=(175, 180, 190), font=fn_s)

        # Ярко-оранжевая стрелка Mercedes!
        na = math.radians(start_deg + (end_deg - start_deg) * needle_frac)
        ca, sa = math.cos(na), math.sin(na)
        px, py = -sa, ca
        tip = (cx + (r_outer - 22) * ca, cy + (r_outer - 22) * sa)
        tail = (cx - 24 * ca, cy - 24 * sa)
        b1 = (cx + px * 5.5, cy + py * 5.5)
        b2 = (cx - px * 5.5, cy - py * 5.5)
        d.polygon([tail, b1, tip, b2], fill=(255, 78, 22))
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(28, 30, 34), outline=(72, 76, 84), width=2)
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(55, 58, 64))

    # Левый крупный спидометр (0-180 км/ч) — классический Mercedes Sprinter W901/W903 CDI!
    draw_dial(246, 204, 150, 10, ["0", "20", "40", "60", "80", "100", "120", "140", "160", "180"],
              135.0, 405.0, needle_frac=0.0, unit_txt="km/h", sub_txt="VDO  CDI")

    # Правый крупный тахометр (0-5 x1000 RPM, дизельная красная зона 4.5-5.0, холостой ход ~850 об/мин!)
    draw_dial(778, 204, 150, 6, ["0", "1", "2", "3", "4", "5"],
              135.0, 405.0, needle_frac=0.17, red_from_frac=0.84, unit_txt="1/min x1000", sub_txt="316 CDI")

    # Центральный блок: верхние контрольные лампы + фирменный янтарный ЖК-дисплей Mercedes ASSYST + топливо/темп
    # Контрольные лампы вверху (поворотники зелёные, свечи накала, ABS/ASR, стояночный тормоз)
    d.rounded_rectangle([418, 36, 606, 80], radius=8, fill=(12, 14, 17), outline=(42, 46, 54), width=2)
    # Стрелки поворотников (приглушённо-зелёные)
    d.polygon([(442, 58), (456, 48), (456, 68)], fill=(38, 165, 68))
    d.polygon([(582, 58), (568, 48), (568, 68)], fill=(38, 165, 68))
    # Индикаторы (P) красный и ASR янтарный
    fn_w = ImageFont.truetype(f_bold, 15)
    d.text((472, 49), "(P)", fill=(235, 42, 34), font=fn_w)
    d.text((512, 49), "ASR", fill=(235, 162, 28), font=fn_w)

    # Центральный ЯНТАРНЫЙ ЖК-дисплей Sprinter CDI (ASSYST / Одометр / Часы / Температура)
    d.rounded_rectangle([422, 98, 602, 212], radius=10, fill=(28, 18, 8), outline=(72, 76, 84), width=3)
    d.rounded_rectangle([430, 106, 594, 204], radius=6, fill=(238, 126, 18))
    fn_lcd_lg = ImageFont.truetype(f_bold, 25)
    fn_lcd_sm = ImageFont.truetype(f_bold, 15)
    d.text((444, 114), "248 612", fill=(24, 14, 6), font=fn_lcd_lg)
    d.text((555, 124), "km", fill=(32, 18, 8), font=fn_lcd_sm)
    d.line([(438, 149), (586, 149)], fill=(120, 56, 10), width=2)
    d.text((442, 156), "14:35", fill=(24, 14, 6), font=fn_lcd_sm)
    d.text((518, 156), "+18.5°C", fill=(24, 14, 6), font=fn_lcd_sm)
    d.text((442, 180), "TRIP 184.2", fill=(38, 20, 8), font=fn_lcd_sm)

    # Нижние малые шкалы топлива (лево) и температуры ОЖ (право) в центре
    def draw_mini_bar(x0, y0, x1, y1, title, fill_frac, labels_lr, is_temp=False):
        d.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(14, 16, 20), outline=(52, 56, 64), width=2)
        fn_m = ImageFont.truetype(f_bold, 13)
        d.text((x0 + 8, y0 + 5), title, fill=(215, 220, 228), font=fn_m)
        # Сегменты полоски
        bx0, bx1 = x0 + 10, x1 - 10
        by0, by1 = y0 + 26, y0 + 44
        n_seg = 8
        for k in range(n_seg):
            sx0 = bx0 + k * (bx1 - bx0) / n_seg + 2
            sx1 = bx0 + (k + 1) * (bx1 - bx0) / n_seg - 2
            active = (k / n_seg) < fill_frac
            if active:
                col = (238, 140, 28) if not (is_temp and k >= 6) else (230, 48, 36)
            else:
                col = (38, 42, 48)
            d.rectangle([sx0, by0, sx1, by1], fill=col)
        fn_lbl = ImageFont.truetype(f_reg, 11)
        d.text((bx0, by1 + 4), labels_lr[0], fill=(180, 185, 192), font=fn_lbl)
        d.text((bx1 - 24, by1 + 4), labels_lr[1], fill=(180, 185, 192), font=fn_lbl)

    draw_mini_bar(420, 232, 604, 294, "DIESEL", 0.72, ("R", "1/1"), is_temp=False)
    draw_mini_bar(420, 304, 604, 366, "TEMP °C", 0.52, ("40", "120"), is_temp=True)

    img.save(CLUSTER_TEX, "PNG")

    # ------------------------------------------------------------------
    # 2. МАГНИТОЛА MERCEDES-BENZ SOUND 30 CD/RDS (768x240)
    # ------------------------------------------------------------------
    RW, RH = 768, 240
    rim = Image.new("RGB", (RW, RH), (20, 22, 26))
    dr = ImageDraw.Draw(rim)
    dr.rounded_rectangle([6, 6, RW - 6, RH - 6], radius=10, fill=(24, 26, 30), outline=(56, 60, 68), width=3)
    # Щель CD-привода сверху
    dr.rounded_rectangle([140, 22, 628, 38], radius=6, fill=(8, 9, 11), outline=(48, 52, 58), width=2)
    # Логотип Sound 30
    fn_r1 = ImageFont.truetype(f_bold, 16)
    dr.text((22, 20), "MB SOUND 30", fill=(205, 210, 218), font=fn_r1)
    dr.text((656, 20), "CD / RDS", fill=(185, 190, 198), font=fn_r1)
    # Янтарный экран радио
    dr.rounded_rectangle([156, 56, 612, 146], radius=8, fill=(24, 14, 6), outline=(62, 66, 74), width=3)
    dr.rounded_rectangle([164, 64, 604, 138], radius=5, fill=(235, 128, 20))
    fn_rlcd = ImageFont.truetype(f_bold, 28)
    fn_rsub = ImageFont.truetype(f_bold, 15)
    dr.text((182, 72), "FM1  SWR3  92.2 MHz", fill=(24, 12, 4), font=fn_rlcd)
    dr.text((184, 110), "RDS   TP   STEREO   TA", fill=(45, 22, 8), font=fn_rsub)
    # Круглая ручка громкости слева + кнопки станций 1..6 внизу
    dr.ellipse([36, 74, 120, 158], fill=(16, 18, 22), outline=(88, 92, 102), width=4)
    dr.ellipse([54, 92, 102, 140], fill=(32, 35, 42))
    fn_btn = ImageFont.truetype(f_bold, 18)
    for k in range(6):
        bx = 160 + k * 76
        dr.rounded_rectangle([bx, 166, bx + 64, 212], radius=6, fill=(32, 35, 42), outline=(72, 76, 86), width=2)
        dr.text((bx + 25, 178), str(k + 1), fill=(232, 152, 54), font=fn_btn)
    for k, lbl in enumerate(["FM", "CD", "TP"]):
        by = 62 + k * 52
        dr.rounded_rectangle([642, by, 738, by + 40], radius=6, fill=(32, 35, 42), outline=(72, 76, 86), width=2)
        dr.text((674, by + 10), lbl, fill=(224, 228, 236), font=fn_r1)
    rim.save(RADIO_TEX, "PNG")

    # ------------------------------------------------------------------
    # 3. ПАНЕЛЬ ШКАЛ КЛИМАТА HVAC SPRINTER (768x256)
    # ------------------------------------------------------------------
    HW, HH = 768, 256
    him = Image.new("RGB", (HW, HH), (22, 24, 28))
    dh = ImageDraw.Draw(him)
    dh.rounded_rectangle([6, 6, HW - 6, HH - 6], radius=12, fill=(24, 26, 30), outline=(52, 56, 64), width=3)
    fn_h = ImageFont.truetype(f_bold, 18)
    # 3 шкалы вокруг ручек: Вентилятор (0-4), Направление, Температура (синий->красный)
    centers_h = [148, 384, 620]
    for idx, cx in enumerate(centers_h):
        cy = 132
        r_ring = 78
        dh.ellipse([cx - r_ring, cy - r_ring, cx + r_ring, cy + r_ring],
                   fill=(16, 18, 22), outline=(66, 70, 80), width=3)
        if idx == 0:
            # Вентилятор 0-1-2-3-4
            for k, lbl in enumerate(["0", "1", "2", "3", "4"]):
                a = math.radians(150.0 + k * 60.0)
                tx = cx + (r_ring + 18) * math.cos(a)
                ty = cy + (r_ring + 18) * math.sin(a)
                dh.text((tx - 6, ty - 10), lbl, fill=(230, 234, 240), font=fn_h)
        elif idx == 1:
            # Направление обдува
            for a_d in (180, 235, 290, 345, 45):
                a = math.radians(a_d)
                p0 = (cx + (r_ring + 6) * math.cos(a), cy + (r_ring + 6) * math.sin(a))
                p1 = (cx + (r_ring + 20) * math.cos(a), cy + (r_ring + 20) * math.sin(a))
                dh.line([p0, p1], fill=(228, 232, 238), width=4)
        else:
            # Градиент температуры (синий -> белый -> красный)
            for k in range(24):
                f = k / 23.0
                a0 = math.radians(150.0 + f * 240.0)
                a1 = math.radians(150.0 + (f + 1.0 / 23.0) * 240.0)
                if f < 0.45:
                    col = (42, 138, 240)
                elif f < 0.55:
                    col = (232, 235, 240)
                else:
                    col = (235, 56, 38)
                p0 = (cx + (r_ring + 6) * math.cos(a0), cy + (r_ring + 6) * math.sin(a0))
                p1 = (cx + (r_ring + 18) * math.cos(a0), cy + (r_ring + 18) * math.sin(a0))
                p2 = (cx + (r_ring + 18) * math.cos(a1), cy + (r_ring + 18) * math.sin(a1))
                p3 = (cx + (r_ring + 6) * math.cos(a1), cy + (r_ring + 6) * math.sin(a1))
                dh.polygon([p0, p1, p2, p3], fill=col)
    him.save(HVAC_TEX, "PNG")

    # ------------------------------------------------------------------
    # 4. СХЕМА ПЕРЕКЛЮЧЕНИЯ 5-СТУП. КПП SPRINTER НА РУКОЯТКЕ (256x256)
    # ------------------------------------------------------------------
    sim = Image.new("RGB", (256, 256), (26, 28, 33))
    ds = ImageDraw.Draw(sim)
    ds.ellipse([10, 10, 246, 246], fill=(20, 22, 26), outline=(145, 150, 160), width=6)
    # Линии схемы R-1-3-5 / 2-4
    ds.line([(68, 128), (192, 128)], fill=(230, 234, 240), width=6)
    for x in (68, 110, 152, 192):
        ds.line([(x, 84), (x, 128)], fill=(230, 234, 240), width=6)
    for x in (110, 152):
        ds.line([(x, 128), (x, 172)], fill=(230, 234, 240), width=6)
    fn_g = ImageFont.truetype(f_bold, 28)
    for txt, tx, ty in [("R", 58, 46), ("1", 100, 46), ("3", 142, 46), ("5", 182, 46),
                        ("2", 100, 180), ("4", 142, 180)]:
        ds.text((tx, ty), txt, fill=(236, 240, 246) if txt != "R" else (240, 72, 54), font=fn_g)
    sim.save(SHIFT_TEX, "PNG")
    print("Generated Sprinter W901/W903 CDI textures OK")


# ==============================================================================
# ПОСТРОЕНИЕ 3D-ТОРПЕДЫ И ЦЕНТРАЛЬНОЙ КОНСОЛИ MERCEDES SPRINTER W901/W903 CDI
# ==============================================================================
def ensure_sprinter_textures():
    if not (os.path.exists(CLUSTER_TEX) and os.path.exists(RADIO_TEX)
            and os.path.exists(HVAC_TEX) and os.path.exists(SHIFT_TEX)):
        subprocess.run(["/usr/bin/python3", __file__, "--gen-textures"], check=True)


def _make_tex_mat(name, img_path, emit_strength=0.45, roughness=0.22):
    import bpy
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(img_path, check_existing=True)
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_strength > 0.0:
        for sock in ("Emission Color", "Emission"):
            if sock in bsdf.inputs:
                nt.links.new(tex.outputs["Color"], bsdf.inputs[sock])
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_solid_mat(name, col, roughness=0.46, metallic=0.0, grain=320.0, bump_s=0.05, emit_s=0.0, coat=0.0):
    import bpy
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit_s > 0.0:
        for sock in ("Emission Color", "Emission"):
            if sock in bsdf.inputs:
                bsdf.inputs[sock].default_value = (*col, 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit_s
    if grain > 0.0 and bump_s > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = grain
        ns.inputs["Detail"].default_value = 5.0
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_s
        bp.inputs["Distance"].default_value = 0.0012
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_box_uv(bm, center, size, rot_euler=(0, 0, 0), bevel=0.0, segs=1, mat_idx=0):
    import bmesh
    from mathutils import Euler, Matrix, Vector
    prev = set(bm.verts)
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    bmesh.ops.scale(bm, vec=Vector(size), verts=verts)
    if bevel > 0.0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, offset_type='OFFSET',
                        segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    all_v = [v for v in bm.verts if v not in prev]
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=all_v)
    for f in {f for v in all_v for f in v.link_faces}:
        f.material_index = mat_idx
    return all_v


def _make_textured_quad(name, center, width, height, tilt_x, mat, col, parent):
    """Создать плоскую грань, обращённую к водителю (-Y), с точным UV-разворотом [0..1]."""
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new(Vector((-hw, 0.0, -hh)))
    v1 = bm.verts.new(Vector(( hw, 0.0, -hh)))
    v2 = bm.verts.new(Vector(( hw, 0.0,  hh)))
    v3 = bm.verts.new(Vector((-hw, 0.0,  hh)))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    m = Matrix.Translation(Vector(center)) @ Euler((tilt_x, 0.0, 0.0), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.parent = parent
    return obj


def build_sprinter_w901_cockpit(col, parent=None):
    """Построить полную заводскую переднюю панель и консоль Mercedes-Benz Sprinter W901/W903 CDI."""
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector

    ensure_sprinter_textures()

    root = bpy.data.objects.new("Sprinter_Cockpit_Upgrade_Root", None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.08
    col.objects.link(root)
    if parent is not None:
        root.parent = parent

    # Палитра материалов аутентичного салона Sprinter T1N (двухцветный графитово-серый пластик Mercedes)
    m_dash_top = _make_solid_mat("Sprinter_Dash_UpperCharcoal", (0.030, 0.032, 0.037), roughness=0.50, grain=360.0, bump_s=0.07)
    m_dash_low = _make_solid_mat("Sprinter_Dash_LowerSlate", (0.052, 0.055, 0.062), roughness=0.54, grain=340.0, bump_s=0.06)
    m_bezel = _make_solid_mat("Sprinter_Console_Bezel", (0.020, 0.021, 0.025), roughness=0.42, grain=280.0, bump_s=0.04)
    m_rubber = _make_solid_mat("Sprinter_ShiftBoot_Rubber", (0.014, 0.015, 0.018), roughness=0.72, grain=240.0, bump_s=0.08)
    m_recess = _make_solid_mat("Sprinter_Vent_DarkRecess", (0.005, 0.005, 0.007), roughness=0.88, grain=0.0, bump_s=0.0)
    m_chrome = _make_solid_mat("Sprinter_Chrome_Accent", (0.86, 0.88, 0.91), roughness=0.14, metallic=0.95, grain=0.0, bump_s=0.0)
    m_red_sw = _make_solid_mat("Sprinter_Switch_RedLED", (0.88, 0.09, 0.05), roughness=0.26, grain=0.0, bump_s=0.0, emit_s=0.55)
    m_amber_sw = _make_solid_mat("Sprinter_Switch_AmberLED", (0.96, 0.44, 0.04), roughness=0.26, grain=0.0, bump_s=0.0, emit_s=0.80)
    m_icon_w = _make_solid_mat("Sprinter_Icon_White", (0.86, 0.88, 0.92), roughness=0.30, grain=0.0, bump_s=0.0, emit_s=0.18)

    m_cluster = _make_tex_mat("Sprinter_Cluster_CDI_Face", CLUSTER_TEX, emit_strength=0.62, roughness=0.18)
    m_radio = _make_tex_mat("Sprinter_Sound30_Face", RADIO_TEX, emit_strength=0.42, roughness=0.22)
    m_hvac = _make_tex_mat("Sprinter_HVAC_Face", HVAC_TEX, emit_strength=0.35, roughness=0.25)
    m_shiftcap = _make_tex_mat("Sprinter_ShiftCap_5Spd", SHIFT_TEX, emit_strength=0.12, roughness=0.25)

    # Координаты кокпита Kastenwagen: x_drv = -0.46, y_dash = 1.72, z_floor = 0.56, ширина 1.81м
    x_drv = -0.46
    mat_list = [m_dash_top, m_dash_low, m_bezel, m_rubber, m_recess, m_chrome, m_red_sw, m_amber_sw, m_icon_w]
    bm = bmesh.new()

    # 1. ДВУХЪЯРУСНАЯ СКУЛЬПТУРНАЯ ПЕРЕДНЯЯ ПАНЕЛЬ SPRINTER W901/W903
    # Верхняя графитовая мягкая накладка во всю ширину кабины
    _add_box_uv(bm, (0.0, 1.72, 1.375), (1.82, 0.44, 0.135), bevel=0.024, segs=2, mat_idx=0)
    # Средняя наклонная консоль-полка + нижняя светло-сланцевая панель
    _add_box_uv(bm, (0.0, 1.71, 1.210), (1.80, 0.41, 0.225), bevel=0.018, segs=2, mat_idx=1)
    # Нижний коленный валик со стороны водителя и бардачок пассажира
    _add_box_uv(bm, (-0.48, 1.63, 1.075), (0.68, 0.22, 0.115), rot_euler=(0.14, 0.0, 0.0), bevel=0.014, segs=1, mat_idx=1)
    _add_box_uv(bm, (0.56, 1.62, 1.150), (0.62, 0.24, 0.210), bevel=0.016, segs=1, mat_idx=1)
    # Открытая верхняя ниша-планшет (clipboard shelf) по центру и справа сверху торпеды Sprinter!
    _add_box_uv(bm, (0.08, 1.72, 1.448), (0.48, 0.26, 0.032), bevel=0.008, segs=1, mat_idx=2)
    _add_box_uv(bm, (0.08, 1.72, 1.460), (0.42, 0.21, 0.020), bevel=0.004, segs=1, mat_idx=4)
    _add_box_uv(bm, (0.58, 1.72, 1.448), (0.44, 0.24, 0.030), bevel=0.008, segs=1, mat_idx=2)
    _add_box_uv(bm, (0.58, 1.72, 1.459), (0.38, 0.19, 0.018), bevel=0.004, segs=1, mat_idx=4)

    # 2. АРОЧНЫЙ КОЗЫРЁК ЩИТКА ПРИБОРОВ SPRINTER W901 (обтекает приборку дугой, 100% открывая циферблаты через верх руля!)
    n_arch = 16
    r_arch_x = 0.245
    r_arch_z = 0.145
    z_arch_base = 1.335
    y_front_hood = 1.445
    y_back_hood = 1.780
    rings_hood = []
    for yy, sc in [(y_front_hood, 1.00), (y_front_hood + 0.045, 1.02), (y_back_hood, 0.96)]:
        ring = []
        for k in range(n_arch + 1):
            a = math.pi * k / n_arch
            px = x_drv + r_arch_x * sc * math.cos(a)
            pz = z_arch_base + r_arch_z * sc * math.sin(a)
            ring.append(Vector((px, yy, pz)))
        for k in range(n_arch, -1, -1):
            a = math.pi * k / n_arch
            px = x_drv + (r_arch_x - 0.018) * sc * math.cos(a)
            pz = z_arch_base + (r_arch_z - 0.018) * sc * math.sin(a)
            ring.append(Vector((px, yy, pz)))
        rings_hood.append([bm.verts.new(p) for p in ring])
    nv = len(rings_hood[0])
    for i in range(len(rings_hood) - 1):
        for j in range(nv):
            j2 = (j + 1) % nv
            f = bm.faces.new((rings_hood[i][j], rings_hood[i + 1][j], rings_hood[i + 1][j2], rings_hood[i][j2]))
            f.material_index = 0
    # Тёмная рамка колодца приборки строго впереди плоскости торпеды (y=1.498)
    _add_box_uv(bm, (x_drv, 1.500, 1.384), (0.440, 0.016, 0.168), rot_euler=(-0.08, 0.0, 0.0), bevel=0.006, segs=1, mat_idx=2)

    # 3. ДЕФЛЕКТОРЫ ОБДУВА С ГОРИЗОНТАЛЬНЫМИ ЖАЛЮЗИ (левый водительский, два центральных, правый)
    def add_slatted_vent(cx, cy, cz, vw, vh, rot_z=0.0):
        _add_box_uv(bm, (cx, cy, cz), (vw, 0.026, vh), rot_euler=(0.0, 0.0, rot_z), bevel=0.005, segs=1, mat_idx=2)
        _add_box_uv(bm, (cx, cy - 0.008, cz), (vw - 0.014, 0.014, vh - 0.014), rot_euler=(0.0, 0.0, rot_z), bevel=0.0, mat_idx=4)
        for k in range(4):
            lz = cz - vh * 0.30 + k * (vh * 0.20)
            _add_box_uv(bm, (cx, cy - 0.012, lz), (vw - 0.018, 0.010, 0.0045), rot_euler=(0.0, 0.0, rot_z), bevel=0.0, mat_idx=0)
        _add_box_uv(bm, (cx, cy - 0.016, cz), (0.011, 0.008, 0.024), rot_euler=(0.0, 0.0, rot_z), bevel=0.002, segs=1, mat_idx=2)

    # Водительский левый дефлектор (чётко виден слева от руля!)
    add_slatted_vent(-0.79, 1.500, 1.355, 0.118, 0.088, rot_z=0.08)
    # Парные центральные дефлекторы Sprinter прямо НАД магнитолой Sound 30 (чётко впереди консоли!)
    add_slatted_vent(-0.095, 1.474, 1.402, 0.132, 0.068, rot_z=0.0)
    add_slatted_vent( 0.050, 1.474, 1.402, 0.132, 0.068, rot_z=0.0)
    # Правый пассажирский дефлектор
    add_slatted_vent( 0.78, 1.508, 1.355, 0.118, 0.088, rot_z=-0.08)

    # 4. ПОВОРОТНЫЙ ПЕРЕКЛЮЧАТЕЛЬ СВЕТА MERCEDES СЛЕВА ОТ РУЛЯ + КОРРЕКТОР ФАР
    _add_box_uv(bm, (-0.775, 1.500, 1.240), (0.110, 0.026, 0.085), bevel=0.006, segs=1, mat_idx=2)
    _add_box_uv(bm, (-0.792, 1.482, 1.240), (0.036, 0.020, 0.036), bevel=0.010, segs=1, mat_idx=0)
    _add_box_uv(bm, (-0.792, 1.470, 1.240), (0.010, 0.014, 0.030), rot_euler=(0.0, 0.35, 0.0), bevel=0.002, segs=1, mat_idx=2)
    _add_box_uv(bm, (-0.792, 1.463, 1.240), (0.003, 0.002, 0.014), rot_euler=(0.0, 0.35, 0.0), bevel=0.0, mat_idx=8)
    _add_box_uv(bm, (-0.742, 1.486, 1.240), (0.016, 0.016, 0.036), bevel=0.004, segs=1, mat_idx=0)

    # 5. ЦЕНТРАЛЬНАЯ КОНСОЛЬ SPRINTER W901/W903 (строго вертикальная маска y=1.498 -> лицо y=1.478!)
    xc = -0.022
    _add_box_uv(bm, (xc, 1.498, 1.258), (0.318, 0.040, 0.380), rot_euler=(0.0, 0.0, 0.0), bevel=0.010, segs=1, mat_idx=2)

    # Ряд фирменных клавиш Sprinter между магнитолой Sound 30 и крутилками климата (z = 1.258)
    # ASR OFF, ЦЗ (с красным LED), Подогрев зеркал, Обогрев стекла, Свет фургона
    for k, led_m in enumerate((7, 6, 7, 7, 8)):
        sx = xc - 0.104 + k * 0.052
        _add_box_uv(bm, (sx, 1.468, 1.258), (0.042, 0.016, 0.026), bevel=0.003, segs=1, mat_idx=0)
        # Маленькая иконка/светодиод на каждой клавише
        _add_box_uv(bm, (sx, 1.459, 1.262), (0.014, 0.002, 0.004), bevel=0.0, mat_idx=8)
        _add_box_uv(bm, (sx, 1.459, 1.252), (0.010, 0.002, 0.003), bevel=0.0, mat_idx=led_m)

    # 3 ОБЪЁМНЫЕ КРУТИЛКИ КЛИМАТА HVAC SPRINTER (z = 1.175: Вентилятор / Обдув / Температура) + кнопки EC / REST / Recirc
    for k, ang_dial in enumerate((-0.45, 0.25, 0.65)):
        dx = xc - 0.088 + k * 0.088
        # Круглый барабан ручки
        _add_box_uv(bm, (dx, 1.460, 1.175), (0.042, 0.024, 0.042), bevel=0.012, segs=1, mat_idx=0)
        # Рельефный язычок-указатель
        _add_box_uv(bm, (dx, 1.446, 1.175), (0.011, 0.014, 0.036), rot_euler=(0.0, ang_dial, 0.0), bevel=0.0025, segs=1, mat_idx=2)
        _add_box_uv(bm, (dx, 1.438, 1.175), (0.003, 0.002, 0.014), rot_euler=(0.0, ang_dial, 0.0), bevel=0.0, mat_idx=8)
    # 3 кнопки под крутилками климата (A/C EC, REST, Recirc) с оранжевыми индикаторами
    for k in range(3):
        bx = xc - 0.068 + k * 0.068
        _add_box_uv(bm, (bx, 1.465, 1.116), (0.034, 0.014, 0.018), bevel=0.003, segs=1, mat_idx=0)
        _add_box_uv(bm, (bx, 1.457, 1.118), (0.010, 0.002, 0.004), bevel=0.0, mat_idx=6 if k == 0 else 7)

    # 6. КУЛЬТОВЫЙ КОРОТКИЙ РЫЧАГ КПП SPRINTER НА ПЕРЕДНЕЙ ПАНЕЛИ (DASH-MOUNTED SHIFTER!)
    # Выступает из нижней центральной консоли прямо справа внизу от руля — 100% визитная карточка Sprinter W901/W903!
    xs, ys, zs = xc - 0.045, 1.440, 1.045
    # Скульптурный выступающий подиум-наплыв кулисы на торпеде
    _add_box_uv(bm, (xs, 1.472, 1.040), (0.148, 0.105, 0.110), rot_euler=(0.35, 0.0, 0.0), bevel=0.020, segs=1, mat_idx=2)
    # Ребристый резиновый чехол-гармошка кулисы КПП (4 складки!)
    sh_dir = Vector((0.02, -0.58, 0.81)).normalized()
    n_sb = 14
    boot_rings = []
    for k in range(7):
        t = k / 6.0
        p_c = Vector((xs, ys, zs)) + sh_dir * (t * 0.088)
        rr = (0.048 * (1.0 - t * 0.62)) * (1.08 if k % 2 == 0 else 0.90)
        up_r = Vector((1, 0, 0))
        v_r = sh_dir.cross(up_r).normalized()
        boot_rings.append([bm.verts.new(p_c + up_r * (rr * math.cos(2 * math.pi * j / n_sb))
                                        + v_r * (rr * math.sin(2 * math.pi * j / n_sb))) for j in range(n_sb)])
    for i in range(len(boot_rings) - 1):
        for j in range(n_sb):
            j2 = (j + 1) % n_sb
            f = bm.faces.new((boot_rings[i][j], boot_rings[i + 1][j], boot_rings[i + 1][j2], boot_rings[i][j2]))
            f.material_index = 3
    # Эргономичная массивная рукоятка КПП Sprinter (на вершине чехла!)
    knob_c = Vector((xs, ys, zs)) + sh_dir * 0.118
    _add_box_uv(bm, knob_c, (0.052, 0.056, 0.064), rot_euler=(0.56, 0.0, 0.0), bevel=0.018, segs=2, mat_idx=3)
    # Хромированный ободок колпачка схемы КПП
    _add_box_uv(bm, knob_c + sh_dir * 0.028, (0.036, 0.036, 0.010), rot_euler=(0.56, 0.0, 0.0), bevel=0.006, segs=1, mat_idx=5)

    # Выдвижной подстаканник и ниша мелочей справа от кулисы КПП + розетка 12V
    _add_box_uv(bm, (xc + 0.095, 1.482, 1.042), (0.115, 0.060, 0.075), bevel=0.008, segs=1, mat_idx=0)
    _add_box_uv(bm, (xc + 0.095, 1.454, 1.048), (0.088, 0.018, 0.044), bevel=0.004, segs=1, mat_idx=4)
    # Круглая крышка розетки 12V с хромовым кольцом
    _add_box_uv(bm, (xc + 0.088, 1.456, 1.010), (0.024, 0.012, 0.024), bevel=0.006, segs=1, mat_idx=5)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    dash_mesh = bpy.data.meshes.new("Sprinter_W901_Dashboard_Mesh")
    bm.to_mesh(dash_mesh)
    bm.free()
    if len(dash_mesh.polygons):
        dash_mesh.polygons.foreach_set("use_smooth", [True] * len(dash_mesh.polygons))
    for m in mat_list:
        dash_mesh.materials.append(m)
    dash_obj = bpy.data.objects.new("Sprinter_W901_Dashboard", dash_mesh)
    col.objects.link(dash_obj)
    dash_obj.parent = root
    mod = dash_obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT')
    mod.split_angle = math.radians(42.0)

    # 7. ВЫСОКОЧЁТКИЕ ТЕКСТУРИРОВАННЫЕ ПАНЕЛИ (ЩИТОК CDI, SOUND 30, HVAC, СХЕМА КПП)
    # Щиток приборов Sprinter CDI (чётко перед торпедой на y=1.488, внутри арочного козырька, 100% виден через верх руля!)
    _make_textured_quad("Sprinter_Cluster_CDI_Screen",
                        (x_drv, 1.488, 1.384), 0.418, 0.156, math.radians(-8.0), m_cluster, col, root)
    # Магнитола Mercedes-Benz Sound 30 CD/RDS (чётко впереди лицевой грани консоли y=1.474!)
    _make_textured_quad("Sprinter_Sound30_Screen",
                        (xc, 1.472, 1.320), 0.284, 0.088, 0.0, m_radio, col, root)
    # Панель шкал климата HVAC за тремя крутилками
    _make_textured_quad("Sprinter_HVAC_DialPlate",
                        (xc, 1.474, 1.175), 0.278, 0.092, 0.0, m_hvac, col, root)
    # Колпачок со схемой 5-ступ. КПП на вершине рукоятки
    cap_pos = knob_c + sh_dir * 0.034
    _make_textured_quad("Sprinter_ShiftKnob_Pattern",
                        tuple(cap_pos), 0.030, 0.030, math.radians(-58.0), m_shiftcap, col, root)

    return root


def save_standalone_cockpit_blend():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Sprinter_W901_Cockpit_Upgrade")
    bpy.context.scene.collection.children.link(col)
    root = build_sprinter_w901_cockpit(col)
    bpy.ops.file.pack_all()

    depsgraph = bpy.context.evaluated_depsgraph_get()
    tris = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            eo = o.evaluated_get(depsgraph)
            me = eo.to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            eo.to_mesh_clear()

    out_blend = os.path.join(OUT_DIR, "kastenwagen_cockpit_upgrade.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print(f"Saved Sprinter W901 cockpit upgrade: {out_blend} ({tris} tris)")
    return out_blend, tris


if __name__ == "__main__":
    if "--gen-textures" in sys.argv:
        generate_sprinter_textures_pil()
    else:
        save_standalone_cockpit_blend()
