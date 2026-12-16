# -*- coding: utf-8 -*-
"""
Генератор детализированных кабин и панелей управления для автобусов:
  1. Mercedes-Benz Citaro O530 (1998) — стандартный кокпит VDV:
     - Скульптурный пневматический кран стояночного тормоза (Feststellbremse)
       слева с прорезной кулисой (F / P) и эргономичной рукояткой;
     - Правое крыло VDV с аутентичными кнопками дверей (TÜR 1 / TÜR 2 / TÜR 3
       с пиктограммами и красными LED), кнопочным селектором АКПП Voith/ZF
       (D / N / R / 1 / 2 / 3), аварийной кнопкой, тумблером остановочного тормоза
       (Haltestellenbremse) и клавишами книлинга/освещения;
     - Дефлекторы обдува с жалюзи и окантовка приборного блока VDV.
  2. Setra S315NF (1996) — пригородный кокпит MultiClass 300:
     - Реалистичный пневмокран ручника слева с кулисой и эргономичной жёлто-чёрной ручкой;
     - Правое полукруглое крыло с банком аутентичных клавиш Setra (Дверь 1 / Дверь 2,
       книлинг, аварийка, свет салона, отопление, обогрев зеркал) + кнопочный
       селектор АКПП ZF Ecomat (D / N / R / 1 / 2 / 3) + дефлекторы обдува.

Сохраняет отдельные самодостаточные `.blend`-сборки с упакованными текстурами:
  - `bus_citaro_cockpit_upgrade.blend`
  - `bus_setra_cockpit_upgrade.blend`
НЕ изменяет существующие `docs/game_assets/*_lod*.glb`!
"""

import math
import os
import subprocess
import sys

OUT_DIR = "/home/user/Documents/driving-simulator.blend/models/steering_wheels/bmw_mb_opel"
TEX_DIR = os.path.join(OUT_DIR, "textures")
CITARO_RIGHT_TEX = os.path.join(TEX_DIR, "citaro_vdv_right_console.png")
CITARO_BRAKE_TEX = os.path.join(TEX_DIR, "citaro_feststellbremse_gate.png")
SETRA_RIGHT_TEX = os.path.join(TEX_DIR, "setra_s315_right_console.png")
SETRA_BRAKE_TEX = os.path.join(TEX_DIR, "setra_handbrake_gate.png")


# ==============================================================================
# ГЕНЕРАЦИЯ ВЫСОКОКОНТРАСТНЫХ ТЕКСТУР ПАНЕЛЕЙ VDV И SETRA (PIL)
# ==============================================================================
def generate_bus_textures_pil():
    from PIL import Image, ImageDraw, ImageFont

    os.makedirs(TEX_DIR, exist_ok=True)
    f_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    f_reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    # ------------------------------------------------------------------
    # 1. ПРАВОЕ КРЫЛО VDV MERCEDES-BENZ CITARO O530 (768x768)
    # ------------------------------------------------------------------
    S = 768
    img = Image.new("RGB", (S, S), (22, 25, 30))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, S - 12, S - 12], radius=22, fill=(26, 29, 35), outline=(62, 68, 78), width=4)

    fn_hdr = ImageFont.truetype(f_bold, 22)
    fn_btn = ImageFont.truetype(f_bold, 30)
    fn_sm = ImageFont.truetype(f_bold, 17)
    fn_xs = ImageFont.truetype(f_reg, 14)

    # Верхняя секция: блок селектора АКПП Voith/ZF (D - N - R - 1 - 2 - 3) + Аварийка + Haltestellenbremse
    d.rounded_rectangle([32, 34, 480, 226], radius=14, fill=(16, 18, 22), outline=(58, 64, 74), width=3)
    d.text((48, 46), "VOITH / ZF AUTOMATIK", fill=(180, 188, 200), font=fn_xs)

    gear_specs = [
        ("D", (32, 118, 215), (242, 248, 255)),
        ("N", (210, 214, 222), (18, 22, 28)),
        ("R", (210, 42, 36), (255, 245, 245)),
        ("1", (46, 50, 58), (228, 232, 238)),
        ("2", (46, 50, 58), (228, 232, 238)),
        ("3", (46, 50, 58), (228, 232, 238)),
    ]
    for i, (lbl, bg, fg) in enumerate(gear_specs):
        col_i = i % 3
        row_i = i // 3
        x0 = 48 + col_i * 140
        y0 = 76 + row_i * 70
        d.rounded_rectangle([x0, y0, x0 + 124, y0 + 58], radius=8, fill=bg, outline=(95, 102, 114), width=3)
        bb = d.textbbox((0, 0), lbl, font=fn_btn)
        d.text((x0 + 62 - (bb[2] - bb[0]) * 0.5, y0 + 28 - (bb[3] - bb[1]) * 0.5 - 3), lbl, fill=fg, font=fn_btn)

    # Справа сверху: Красная аварийка (WARNBLINKER) + Остановочный тормоз (HALTESTELLENBREMSE)
    d.rounded_rectangle([506, 34, 736, 226], radius=14, fill=(16, 18, 22), outline=(58, 64, 74), width=3)
    # Кнопка аварийки (красная с белым треугольником!)
    d.rounded_rectangle([524, 52, 622, 140], radius=10, fill=(215, 34, 26), outline=(248, 120, 110), width=3)
    d.polygon([(573, 66), (542, 122), (604, 122)], outline=(255, 255, 255), width=4)
    d.polygon([(573, 80), (554, 114), (592, 114)], outline=(255, 255, 255), width=2)
    # Кнопка остановочного тормоза (жёлто-чёрный символ H-Bremse)
    d.rounded_rectangle([636, 52, 720, 140], radius=10, fill=(38, 42, 48), outline=(228, 175, 32), width=3)
    d.text((654, 72), "H", fill=(242, 188, 36), font=fn_btn)
    d.text((642, 112), "STOP", fill=(230, 234, 240), font=fn_xs)
    d.text((528, 162), "HALTESTELLEN-", fill=(195, 200, 210), font=fn_xs)
    d.text((528, 182), "BREMSE  /  WARN", fill=(195, 200, 210), font=fn_xs)

    # Средний ряд: 4 стандартные клавиши VDV (Книлинг, Пандус, Свет салона, Вентиляция)
    d.rounded_rectangle([32, 248, 736, 412], radius=14, fill=(16, 18, 22), outline=(58, 64, 74), width=3)
    vdv_rockers = [
        ("KNEEL", (36, 124, 215), "▼ BUS"),
        ("LICHT 1", (238, 152, 26), "☀ INT"),
        ("LICHT 2", (238, 152, 26), "☀ CAB"),
        ("HEIZUNG", (220, 68, 36), "♨ AIR"),
    ]
    for k, (title, led_col, sym) in enumerate(vdv_rockers):
        x0 = 50 + k * 168
        d.rounded_rectangle([x0, 268, x0 + 150, 392], radius=10, fill=(34, 38, 46), outline=(78, 85, 96), width=3)
        # Цветная светодиодная полоска сверху
        d.rectangle([x0 + 22, 280, x0 + 128, 292], fill=led_col)
        d.text((x0 + 24, 312), sym, fill=(238, 242, 248), font=fn_hdr)
        d.text((x0 + 24, 352), title, fill=(190, 198, 210), font=fn_sm)

    # Нижняя главная секция: 3 БОЛЬШИХ КЛАВИШИ ДВЕРЕЙ VDV (TÜR 1, TÜR 2, TÜR 3 с пиктограммами и красными LED!)
    d.rounded_rectangle([32, 434, 736, 736], radius=16, fill=(14, 16, 20), outline=(66, 72, 82), width=3)
    d.text((52, 448), "TÜRSTEUERUNG  VDV  —  CITARO O530", fill=(190, 196, 206), font=fn_sm)
    for k in range(3):
        x0 = 54 + k * 224
        y0 = 482
        # Крупная кнопка двери (красно-чёрная классика VDV с белой пиктограммой створок!)
        d.rounded_rectangle([x0, y0, x0 + 202, y0 + 228], radius=14, fill=(185, 28, 24), outline=(245, 118, 108), width=4)
        # Внутренняя светящаяся полоска LED сверху
        d.rounded_rectangle([x0 + 28, y0 + 16, x0 + 174, y0 + 34], radius=5, fill=(255, 215, 165))
        # Белая пиктограмма открывающихся створок двери: ◀ | | ▶
        cx = x0 + 101
        cy = y0 + 114
        d.rectangle([cx - 32, cy - 42, cx - 8, cy + 42], outline=(255, 255, 255), width=4)
        d.rectangle([cx + 8, cy - 42, cx + 32, cy + 42], outline=(255, 255, 255), width=4)
        d.polygon([(cx - 42, cy), (cx - 64, cy - 16), (cx - 64, cy + 16)], fill=(255, 255, 255))
        d.polygon([(cx + 42, cy), (cx + 64, cy - 16), (cx + 64, cy + 16)], fill=(255, 255, 255))
        d.text((cx - 44, y0 + 178), f"TÜR {k + 1}", fill=(255, 252, 248), font=fn_btn)

    img.save(CITARO_RIGHT_TEX, "PNG")

    # ------------------------------------------------------------------
    # 2. КУЛИСА СТОЯНОЧНОГО ТОРМОЗА FESTSTELLBREMSE (CITARO & SETRA)
    # ------------------------------------------------------------------
    for out_p, accent in [(CITARO_BRAKE_TEX, (235, 92, 24)), (SETRA_BRAKE_TEX, (232, 186, 28))]:
        bi = Image.new("RGB", (256, 512), (18, 20, 24))
        db = ImageDraw.Draw(bi)
        db.rounded_rectangle([10, 10, 246, 502], radius=22, fill=(24, 27, 32), outline=(72, 78, 88), width=4)
        # Центральная прорезь кулисы
        db.rounded_rectangle([102, 76, 154, 436], radius=14, fill=(6, 7, 9), outline=(56, 60, 68), width=3)
        # Маркировка F (Fahren - сверху) и P (Parken - снизу)
        fn_p = ImageFont.truetype(f_bold, 38)
        db.text((34, 88), "F", fill=(236, 240, 246), font=fn_p)
        db.text((178, 88), "▲", fill=(86, 195, 112), font=fn_p)
        db.ellipse([26, 366, 86, 426], fill=(210, 34, 28), outline=(250, 240, 240), width=4)
        db.text((44, 374), "P", fill=(255, 255, 255), font=fn_p)
        db.rectangle([176, 380, 224, 412], fill=accent)
        for yk in range(150, 355, 42):
            db.line([(56, yk), (88, yk)], fill=(155, 162, 174), width=5)
            db.line([(168, yk), (200, yk)], fill=(155, 162, 174), width=5)
        bi.save(out_p, "PNG")

    # ------------------------------------------------------------------
    # 3. ПРАВОЕ КРЫЛО SETRA S315NF MULTICLASS 300 (768x768)
    # ------------------------------------------------------------------
    si = Image.new("RGB", (S, S), (28, 32, 40))
    ds = ImageDraw.Draw(si)
    ds.rounded_rectangle([12, 12, S - 12, S - 12], radius=22, fill=(32, 36, 44), outline=(72, 78, 90), width=4)

    # Верх: Кнопочный селектор ZF Ecomat (D - N - R / 1 - 2 - 3)
    ds.rounded_rectangle([32, 34, 736, 212], radius=14, fill=(18, 20, 26), outline=(66, 72, 84), width=3)
    ds.text((52, 46), "ZF ECOMAT  —  SETRA S 315 NF", fill=(195, 202, 214), font=fn_sm)
    zf_btns = [
        ("1", (46, 52, 62), (225, 230, 238)),
        ("2", (46, 52, 62), (225, 230, 238)),
        ("3", (46, 52, 62), (225, 230, 238)),
        ("D", (36, 134, 218), (255, 255, 255)),
        ("N", (218, 222, 228), (20, 24, 30)),
        ("R", (212, 44, 36), (255, 248, 248)),
    ]
    for i, (lbl, bg, fg) in enumerate(zf_btns):
        x0 = 50 + i * 112
        ds.rounded_rectangle([x0, 86, x0 + 98, 188], radius=10, fill=bg, outline=(105, 112, 126), width=3)
        bb = ds.textbbox((0, 0), lbl, font=fn_btn)
        ds.text((x0 + 49 - (bb[2] - bb[0]) * 0.5, 136 - (bb[3] - bb[1]) * 0.5 - 3), lbl, fill=fg, font=fn_btn)

    # Середина: 6 фирменных клавиш Setra (Аварийка, Книлинг, Свет 1, Свет 2, Отопление, Обогрев зеркал)
    ds.rounded_rectangle([32, 234, 736, 448], radius=14, fill=(18, 20, 26), outline=(66, 72, 84), width=3)
    setra_sw = [
        ("WARN", (220, 36, 28), "▲"),
        ("KNEEL", (38, 128, 220), "▼"),
        ("LICHT 1", (242, 162, 28), "☀"),
        ("LICHT 2", (242, 162, 28), "☼"),
        ("HEIZ", (228, 78, 32), "♨"),
        ("SPIEGEL", (46, 186, 108), "◫"),
    ]
    for i, (lbl, led_c, sym) in enumerate(setra_sw):
        x0 = 48 + i * 114
        ds.rounded_rectangle([x0, 258, x0 + 102, 424], radius=10, fill=(38, 42, 50), outline=(84, 92, 106), width=3)
        ds.rectangle([x0 + 16, 272, x0 + 86, 286], fill=led_c)
        ds.text((x0 + 34, 310), sym, fill=(242, 246, 252), font=fn_btn)
        ds.text((x0 + 14, 376), lbl, fill=(198, 204, 214), font=fn_xs)

    # Низ: 2 крупные клавиши дверей TÜR 1 / TÜR 2 + Синяя клавиша книлинга/пандуса
    ds.rounded_rectangle([32, 470, 736, 736], radius=16, fill=(16, 18, 24), outline=(66, 72, 84), width=3)
    for k, (lbl, bg, out_c) in enumerate([
        ("TÜR 1", (192, 30, 26), (248, 124, 112)),
        ("TÜR 2", (192, 30, 26), (248, 124, 112)),
        ("RAMPE", (34, 108, 202), (128, 186, 248)),
    ]):
        x0 = 54 + k * 224
        y0 = 496
        ds.rounded_rectangle([x0, y0, x0 + 202, y0 + 216], radius=14, fill=bg, outline=out_c, width=4)
        ds.rounded_rectangle([x0 + 28, y0 + 16, x0 + 174, y0 + 32], radius=5, fill=(255, 224, 175))
        cx, cy = x0 + 101, y0 + 108
        if k < 2:
            ds.rectangle([cx - 32, cy - 38, cx - 8, cy + 38], outline=(255, 255, 255), width=4)
            ds.rectangle([cx + 8, cy - 38, cx + 32, cy + 38], outline=(255, 255, 255), width=4)
            ds.polygon([(cx - 42, cy), (cx - 64, cy - 15), (cx - 64, cy + 15)], fill=(255, 255, 255))
            ds.polygon([(cx + 42, cy), (cx + 64, cy - 15), (cx + 64, cy + 15)], fill=(255, 255, 255))
        else:
            ds.polygon([(cx - 45, cy + 28), (cx + 45, cy + 28), (cx + 45, cy - 18)], outline=(255, 255, 255), width=5)
        ds.text((cx - 48, y0 + 166), lbl, fill=(255, 252, 248), font=fn_btn)

    si.save(SETRA_RIGHT_TEX, "PNG")
    print("Generated Citaro VDV & Setra S315NF cockpit textures OK")


def ensure_bus_textures():
    if not (os.path.exists(CITARO_RIGHT_TEX) and os.path.exists(CITARO_BRAKE_TEX)
            and os.path.exists(SETRA_RIGHT_TEX) and os.path.exists(SETRA_BRAKE_TEX)):
        subprocess.run(["/usr/bin/python3", __file__, "--gen-textures"], check=True)


# ==============================================================================
# ПОМОЩНИКИ ДЛЯ BMesh И МАТЕРИАЛОВ АВТОБУСНЫХ КАБИН
# ==============================================================================
def _solid_mat(name, col, rough=0.45, met=0.0, grain=320.0, bump_s=0.05, emit_s=0.0):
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
    bsdf.inputs["Metallic"].default_value = met
    bsdf.inputs["Roughness"].default_value = rough
    if emit_s > 0.0:
        for s in ("Emission Color", "Emission"):
            if s in bsdf.inputs:
                bsdf.inputs[s].default_value = (*col, 1.0)
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit_s
    if grain > 0.0 and bump_s > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = grain
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_s
        bp.inputs["Distance"].default_value = 0.0012
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _tex_mat(name, path, emit_s=0.38, rough=0.26):
    import bpy
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emit_s > 0.0:
        for s in ("Emission Color", "Emission"):
            if s in bsdf.inputs:
                nt.links.new(tex.outputs["Color"], bsdf.inputs[s])
                break
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit_s
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _box(bm, center, size, rot=(0, 0, 0), bevel=0.0, segs=1, mat_idx=0):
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
    m = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=all_v)
    for f in {f for v in all_v for f in v.link_faces}:
        f.material_index = mat_idx
    return all_v


def _quad_top(name, center, width, length, rot_euler, mat, col, parent):
    """Создать текстурированную плоскость (локально в XY, нормаль +Z -> повёрнута rot_euler)."""
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector
    bm = bmesh.new()
    hw, hl = width * 0.5, length * 0.5
    v0 = bm.verts.new(Vector((-hw, -hl, 0.0)))
    v1 = bm.verts.new(Vector(( hw, -hl, 0.0)))
    v2 = bm.verts.new(Vector(( hw,  hl, 0.0)))
    v3 = bm.verts.new(Vector((-hw,  hl, 0.0)))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_l = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_l].uv = uv
    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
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


def _build_pneumatic_handbrake(bm, base_pos, accent_mat_idx, rot_z=0.0):
    """Построить реалистичный немецкий пневмокран стояночного тормоза WABCO/Knorr-Bremse."""
    import bmesh
    from mathutils import Euler, Matrix, Vector

    prev = set(bm.verts)
    # 1. Рельефный корпус кулисы на левой консоли
    _box(bm, (0.0, 0.0, 0.014), (0.088, 0.175, 0.030), bevel=0.006, segs=1, mat_idx=0)
    # Тёмная прорезь кулисы
    _box(bm, (0.0, 0.0, 0.028), (0.022, 0.138, 0.008), bevel=0.0, mat_idx=3)
    # Резиновый пыльник-манжета в основании рычага
    _box(bm, (0.0, -0.015, 0.036), (0.038, 0.044, 0.022), bevel=0.008, segs=1, mat_idx=2)
    # Изогнутый стальной шток крана (выходит из прорези и наклоняется к водителю)
    _box(bm, (0.0, -0.032, 0.095), (0.014, 0.014, 0.125), rot=(-0.28, 0.0, 0.0), bevel=0.004, segs=1, mat_idx=4)
    # Подпружиненная предохранительная муфта разблокировки (оранжевая/жёлтая!)
    _box(bm, (0.0, -0.044, 0.132), (0.024, 0.024, 0.028), rot=(-0.28, 0.0, 0.0), bevel=0.006, segs=1, mat_idx=accent_mat_idx)
    # Эргономичная Т-образная скульптурная рукоятка WABCO (чёрный рифлёный пластик + цветная вставка сверху!)
    _box(bm, (0.0, -0.056, 0.162), (0.054, 0.084, 0.028), rot=(-0.18, 0.0, 0.0), bevel=0.009, segs=2, mat_idx=1)
    _box(bm, (0.0, -0.056, 0.174), (0.042, 0.060, 0.008), rot=(-0.18, 0.0, 0.0), bevel=0.003, segs=1, mat_idx=accent_mat_idx)

    all_v = [v for v in bm.verts if v not in prev]
    m = Matrix.Translation(Vector(base_pos)) @ Euler((0.0, 0.0, rot_z), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=all_v)


def _add_bus_vent(bm, center, w, l, rot=(0, 0, 0)):
    """Построить дефлектор обдува с 4 жалюзи (на верхней плоскости крыла)."""
    import bmesh
    from mathutils import Euler, Matrix, Vector
    prev = set(bm.verts)
    _box(bm, (0.0, 0.0, 0.0), (w, l, 0.016), bevel=0.004, segs=1, mat_idx=0)
    _box(bm, (0.0, 0.0, 0.005), (w - 0.012, l - 0.012, 0.008), bevel=0.0, mat_idx=3)
    for k in range(4):
        ly = -l * 0.30 + k * (l * 0.20)
        _box(bm, (0.0, ly, 0.009), (w - 0.016, 0.005, 0.008), bevel=0.0, mat_idx=1)
    all_v = [v for v in bm.verts if v not in prev]
    m = Matrix.Translation(Vector(center)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=all_v)


def _make_textured_3d_console(name, center, width, length, rot_euler, mat_tex, mat_side,
                              button_rects_px, tex_size, col, parent):
    """Создать 3D-консоль с рельефными выпуклыми кнопками, на вершину каждой точно натянута UV-текстура!"""
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector

    bm = bmesh.new()
    uv_l = bm.loops.layers.uv.new("UVMap")
    hw, hl = width * 0.5, length * 0.5

    def _px_to_xy(px, py):
        u = px / float(tex_size)
        v = 1.0 - py / float(tex_size)
        return (u - 0.5) * width, (v - 0.5) * length, u, v

    # Базовая пластина консоли (с UV по всей площади [0..1])
    v0 = bm.verts.new(Vector((-hw, -hl, 0.0)))
    v1 = bm.verts.new(Vector(( hw, -hl, 0.0)))
    v2 = bm.verts.new(Vector(( hw,  hl, 0.0)))
    v3 = bm.verts.new(Vector((-hw,  hl, 0.0)))
    f_base = bm.faces.new((v0, v1, v2, v3))
    f_base.material_index = 0
    for loop, uv in zip(f_base.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_l].uv = uv

    # Рельефные объёмные скошенные 3D-клавиши точно по прямоугольникам текстуры!
    for (px0, py0, px1, py1, h_btn) in button_rects_px:
        x0, y_top, u0, v_top = _px_to_xy(px0, py0)
        x1, y_bot, u1, v_bot = _px_to_xy(px1, py1)
        # Лёгкая фаска (сужение верхней площадки кнопки на 7% -> красивый 3D-блик!)
        cx, cy = 0.5 * (x0 + x1), 0.5 * (y_bot + y_top)
        bx0, bx1 = cx + (x0 - cx) * 0.90, cx + (x1 - cx) * 0.90
        by0, by1 = cy + (y_bot - cy) * 0.90, cy + (y_top - cy) * 0.90
        # Нижнее кольцо (на поверхности консоли z=0.0005)
        b0 = bm.verts.new(Vector((x0, y_bot, 0.0005)))
        b1 = bm.verts.new(Vector((x1, y_bot, 0.0005)))
        b2 = bm.verts.new(Vector((x1, y_top, 0.0005)))
        b3 = bm.verts.new(Vector((x0, y_top, 0.0005)))
        # Верхнее кольцо (приподнятая лицевая грань клавиши z=h_btn)
        t0 = bm.verts.new(Vector((bx0, by0, h_btn)))
        t1 = bm.verts.new(Vector((bx1, by0, h_btn)))
        t2 = bm.verts.new(Vector((bx1, by1, h_btn)))
        t3 = bm.verts.new(Vector((bx0, by1, h_btn)))
        # Верхняя грань с идеальной UV-проекцией пиктограммы кнопки!
        ft = bm.faces.new((t0, t1, t2, t3))
        ft.material_index = 0
        for loop, uv in zip(ft.loops, [(u0, v_bot), (u1, v_bot), (u1, v_top), (u0, v_top)]):
            loop[uv_l].uv = uv
        # 4 скошенные боковины клавиши (тёмный материал корпуса)
        for p_a, p_b, p_c, p_d in [(b0, b1, t1, t0), (b1, b2, t2, t1), (b2, b3, t3, t2), (b3, b0, t0, t3)]:
            fs = bm.faces.new((p_a, p_b, p_c, p_d))
            fs.material_index = 1

    m = Matrix.Translation(Vector(center)) @ Euler(rot_euler, 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat_tex)
    mesh.materials.append(mat_side)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.parent = parent
    return obj


# ==============================================================================
# 1. КОКПИТ MERCEDES-BENZ CITARO O530 (1998) — СТАНДАРТ VDV
# ==============================================================================
def build_citaro_vdv_cockpit_upgrade(col, parent=None):
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector

    ensure_bus_textures()
    root = bpy.data.objects.new("Citaro_VDV_Cockpit_Upgrade_Root", None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.08
    col.objects.link(root)
    if parent is not None:
        root.parent = parent

    mats = [
        _solid_mat("Citaro_VDV_Bezel", (0.018, 0.020, 0.024), rough=0.42),
        _solid_mat("Citaro_VDV_HandleABS", (0.024, 0.026, 0.031), rough=0.48),
        _solid_mat("Citaro_VDV_Rubber", (0.012, 0.013, 0.016), rough=0.72),
        _solid_mat("Citaro_VDV_Recess", (0.005, 0.005, 0.007), rough=0.88, grain=0.0, bump_s=0.0),
        _solid_mat("Citaro_VDV_Chrome", (0.88, 0.90, 0.93), rough=0.14, met=0.95, grain=0.0, bump_s=0.0),
        _solid_mat("Citaro_VDV_BrakeOrange", (0.86, 0.22, 0.03), rough=0.30, grain=0.0, bump_s=0.0, emit_s=0.12),
    ]
    m_right_tex = _tex_mat("Citaro_VDV_RightPod_Face", CITARO_RIGHT_TEX, emit_s=0.52, rough=0.22)
    m_gate_tex = _tex_mat("Citaro_VDV_BrakeGate_Face", CITARO_BRAKE_TEX, emit_s=0.22, rough=0.32)

    bm = bmesh.new()

    # 1. ЛЕВАЯ КОНСОЛЬ VDV: реалистичный пневмокран Feststellbremse + дефлектор обдува!
    _build_pneumatic_handbrake(bm, (-1.08, 5.02, 0.945), accent_mat_idx=5, rot_z=0.04)
    _add_bus_vent(bm, (-1.10, 5.26, 0.955), 0.115, 0.135, rot=(0.0, 0.0, 0.04))

    # 2. ПРАВОЕ КРЫЛО VDV: корпус-рамка + декоративная окантовка приборного блока VDV
    wing_pos = Vector((-0.28, 5.125, 1.152))
    wing_rot = Euler((-0.26, 0.0, -0.38), 'XYZ')
    wing_m = Matrix.Translation(wing_pos) @ wing_rot.to_matrix().to_4x4()
    prev = set(bm.verts)
    _box(bm, (0.0, 0.0, 0.008), (0.340, 0.308, 0.022), bevel=0.006, segs=1, mat_idx=0)
    wing_v = [v for v in bm.verts if v not in prev]
    bmesh.ops.transform(bm, matrix=wing_m, verts=wing_v)

    _box(bm, (-0.74, 5.235, 1.385), (0.64, 0.095, 0.022), rot=(-0.38, 0.0, 0.0), bevel=0.006, segs=1, mat_idx=0)
    _box(bm, (-0.74, 5.255, 1.158), (0.62, 0.045, 0.020), rot=(-0.38, 0.0, 0.0), bevel=0.005, segs=1, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    mesh = bpy.data.meshes.new("Citaro_VDV_Upgrade_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("Citaro_VDV_Cockpit_Parts", mesh)
    col.objects.link(obj)
    obj.parent = root
    mod = obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT')
    mod.split_angle = math.radians(40.0)

    # 3D-кнопки VDV с идеально натянутой UV-графикой (D/N/R/1/2/3, Аварийка, H-Stop, 4 клавиши VDV, 3 кнопки TÜR 1-2-3!)
    citaro_btns = [
        (48, 76, 172, 134, 0.011), (188, 76, 312, 134, 0.011), (328, 76, 452, 134, 0.011),
        (48, 146, 172, 204, 0.009), (188, 146, 312, 204, 0.009), (328, 146, 452, 204, 0.009),
        (524, 52, 622, 140, 0.014), (636, 52, 720, 140, 0.014),
        (50, 268, 200, 392, 0.011), (218, 268, 368, 392, 0.011), (386, 268, 536, 392, 0.011), (554, 268, 704, 392, 0.011),
        (54, 482, 256, 710, 0.015), (278, 482, 480, 710, 0.015), (502, 482, 704, 710, 0.015),
    ]
    p_face = wing_m @ Vector((0.0, 0.0, 0.020))
    _make_textured_3d_console("Citaro_VDV_RightPod_3D", tuple(p_face), 0.320, 0.288,
                              (-0.26, 0.0, -0.38), m_right_tex, mats[0], citaro_btns, 768, col, root)
    _quad_top("Citaro_VDV_BrakeGate_Plate", (-1.08, 5.02, 0.976), 0.078, 0.162, (0.0, 0.0, 0.04), m_gate_tex, col, root)

    return root


# ==============================================================================
# 2. КОКПИТ SETRA S315NF (1996) — MULTICLASS 300
# ==============================================================================
def build_setra_s315_cockpit_upgrade(col, parent=None):
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector

    ensure_bus_textures()
    root = bpy.data.objects.new("Setra_S315_Cockpit_Upgrade_Root", None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.08
    col.objects.link(root)
    if parent is not None:
        root.parent = parent

    mats = [
        _solid_mat("Setra_Dash_Bezel", (0.022, 0.025, 0.031), rough=0.42),
        _solid_mat("Setra_Handle_ABS", (0.026, 0.029, 0.035), rough=0.48),
        _solid_mat("Setra_Rubber_Boot", (0.012, 0.013, 0.016), rough=0.72),
        _solid_mat("Setra_Recess", (0.005, 0.005, 0.007), rough=0.88, grain=0.0, bump_s=0.0),
        _solid_mat("Setra_Chrome", (0.88, 0.90, 0.93), rough=0.14, met=0.95, grain=0.0, bump_s=0.0),
        _solid_mat("Setra_BrakeYellow", (0.86, 0.68, 0.04), rough=0.30, grain=0.0, bump_s=0.0, emit_s=0.10),
    ]
    m_right_tex = _tex_mat("Setra_S315_RightPod_Face", SETRA_RIGHT_TEX, emit_s=0.52, rough=0.22)
    m_gate_tex = _tex_mat("Setra_S315_BrakeGate_Face", SETRA_BRAKE_TEX, emit_s=0.22, rough=0.32)

    bm = bmesh.new()

    # 1. ЛЕВОЕ КРЫЛО SETRA: реалистичный пневмокран ручника с жёлто-чёрной рукояткой + дефлектор обдува!
    _build_pneumatic_handbrake(bm, (-1.045, 4.985, 1.048), accent_mat_idx=5, rot_z=0.14)
    _add_bus_vent(bm, (-1.08, 5.24, 1.056), 0.125, 0.145, rot=(0.0, 0.0, 0.14))

    # 2. ПРАВОЕ КРЫЛО SETRA S315NF: корпус-рамка + дефлектор + окантовка приборного козырька
    wing_pos = Vector((-0.20, 5.195, 1.126))
    wing_rot = Euler((0.18, 0.0, -0.46), 'XYZ')
    wing_m = Matrix.Translation(wing_pos) @ wing_rot.to_matrix().to_4x4()
    prev = set(bm.verts)
    _box(bm, (0.0, 0.0, 0.008), (0.316, 0.334, 0.022), bevel=0.006, segs=1, mat_idx=0)
    wing_v = [v for v in bm.verts if v not in prev]
    bmesh.ops.transform(bm, matrix=wing_m, verts=wing_v)

    _add_bus_vent(bm, (-0.11, 5.42, 1.132), 0.115, 0.090, rot=(0.0, 0.0, -0.46))
    _box(bm, (-0.68, 5.265, 1.305), (0.72, 0.085, 0.022), rot=(0.14, 0.0, 0.0), bevel=0.006, segs=1, mat_idx=0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    mesh = bpy.data.meshes.new("Setra_S315_Upgrade_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons):
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new("Setra_S315_Cockpit_Parts", mesh)
    col.objects.link(obj)
    obj.parent = root
    mod = obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT')
    mod.split_angle = math.radians(40.0)

    # 3D-кнопки Setra MultiClass с идеально натянутой UV-графикой (ZF Ecomat 1-2-3-D-N-R, 6 клавиш Setra, TÜR 1/2 + RAMPE!)
    setra_btns = [
        (50 + i * 112, 86, 148 + i * 112, 188, 0.011) for i in range(6)
    ] + [
        (48 + i * 114, 258, 150 + i * 114, 424, 0.012) for i in range(6)
    ] + [
        (54 + i * 224, 496, 256 + i * 224, 712, 0.015) for i in range(3)
    ]
    p_face = wing_m @ Vector((0.0, 0.0, 0.020))
    _make_textured_3d_console("Setra_S315_RightPod_3D", tuple(p_face), 0.298, 0.314,
                              (0.18, 0.0, -0.46), m_right_tex, mats[0], setra_btns, 768, col, root)
    _quad_top("Setra_S315_BrakeGate_Plate", (-1.045, 4.985, 1.078), 0.078, 0.162, (0.0, 0.0, 0.14), m_gate_tex, col, root)

    return root


def save_standalone_bus_blends():
    import bpy
    for tag, fn, fname in [
        ("Citaro_VDV", build_citaro_vdv_cockpit_upgrade, "bus_citaro_cockpit_upgrade.blend"),
        ("Setra_S315", build_setra_s315_cockpit_upgrade, "bus_setra_cockpit_upgrade.blend"),
    ]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        col = bpy.data.collections.new(f"{tag}_Cockpit_Upgrade")
        bpy.context.scene.collection.children.link(col)
        fn(col)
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
        out_p = os.path.join(OUT_DIR, fname)
        bpy.ops.wm.save_as_mainfile(filepath=out_p)
        print(f"Saved {tag} cockpit upgrade: {out_p} ({tris} tris)")


if __name__ == "__main__":
    if "--gen-textures" in sys.argv:
        generate_bus_textures_pil()
    else:
        save_standalone_bus_blends()
