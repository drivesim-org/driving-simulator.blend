# -*- coding: utf-8 -*-
"""
Рендер 6 контрольных ракурсов салона VW Passat B5 GP (3BG) в headless Blender (EEVEE, 16 сэмплов).
Одинаковые камеры, свет и цветокоррекция для честного сравнения BEFORE vs AFTER.
"""
import argparse
import math
import os
import sys
import bpy
from mathutils import Vector

VIEWS = [
    # (id, cam_pos, target, lens_mm, label)
    # 01: Глаза водителя ровно (-0.36, -0.20, 1.20) в Blender == (-0.36, 1.20, 0.20) в glTF Y-up!
    ("01_driver_pov",           (-0.36, -0.20, 1.20), (-0.18,  0.62, 0.90), 20.5, "01 Driver Eye POV"),
    # 02: Крупный план центральной консоли: дефлекторы, кнопки, MFD, Climatronic, пепельница, КПП, ручник, подстаканники, подлокотник
    ("02_center_console",       (-0.26, -0.24, 0.96), ( 0.02,  0.34, 0.58), 23.0, "02 Center Stack & Console"),
    # 03: Крупный план водительской дверной карты (камера чуть назад — руль НЕ перекрывает карту!)
    ("03_door_card_fl",         ( 0.08, -0.10, 0.78), (-0.75,  0.30, 0.58), 22.0, "03 Front-Left Door Card"),
    # 04: Потолок, козырьки, плафон W8, люк, салонное зеркало, A/B-стойки и потолочные ручки (подголовник не мешает!)
    ("04_headliner_vis_mirror", (-0.06, -0.34, 1.04), ( 0.00,  0.18, 1.36), 19.5, "04 Headliner, Visors & Mirror"),
    # 05: Обзор через передние кресла на задний диван, подголовники, подлокотник, ремни, задние карты и полку с 3-м стопом!
    ("05_seats_rear_cabin",     ( 0.00,  0.34, 1.18), ( 0.00, -1.05, 0.74), 19.0, "05 Seats, Rear Cabin & Shelf"),
    # 06: Водительская ниша ног ПОД рулём: сцепление/тормоз/газ, площадка отдыха ноги, коврик, низ торпедо и переключатель фар!
    ("06_footwell_pedals",      (-0.18,  0.22, 0.62), (-0.48,  0.74, 0.45), 19.5, "06 Footwell, Pedals & Light Switch"),
]


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--prefix", default="before")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--views", default="", help="Comma-separated subset of view IDs")
    return p.parse_args(argv)


def setup_scene_lighting_and_render(samples):
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    if "BLENDER_EEVEE_NEXT" in engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = engines[0]

    scene.eevee.taa_render_samples = samples
    if hasattr(scene.eevee, "use_shadows"):
        scene.eevee.use_shadows = True
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = False  # стабильно и быстро на CPU/headless без шума

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    scene.view_settings.exposure = -0.35

    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Умеренный дневной небосвод — без пересвета бежевой кожи и антрацита!
    if not scene.world:
        scene.world = bpy.data.worlds.new("AuditWorld")
    w = scene.world
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.52, 0.60, 0.72, 1.0)
    bg.inputs["Strength"].default_value = 0.75
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Направленный мягкий солнечный свет (с тенями — даёт глубину рельефа, складок, дефлекторов!)
    sun_d = bpy.data.lights.new("Audit_Sun", type="SUN")
    sun_d.energy = 2.8
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(10.0)
    sun_o = bpy.data.objects.new("Audit_Sun", sun_d)
    sun_o.rotation_euler = (math.radians(48), math.radians(-26), math.radians(145))
    scene.collection.objects.link(sun_o)

    # Второй мягкий контр-источник сзади-справа для объёма кресел и потолка
    sun2_d = bpy.data.lights.new("Audit_SkyFill", type="SUN")
    sun2_d.energy = 0.9
    sun2_d.color = (0.85, 0.92, 1.0)
    sun2_d.angle = math.radians(25.0)
    if hasattr(sun2_d, "use_shadow"):
        sun2_d.use_shadow = False
    sun2_o = bpy.data.objects.new("Audit_SkyFill", sun2_d)
    sun2_o.rotation_euler = (math.radians(65), math.radians(25), math.radians(-35))
    scene.collection.objects.link(sun2_o)

    # Деликатная мягкая подсветка внутри салона (низкая мощность, чтобы сохранить объём и глубокий антрацит!)
    fill_lights = [
        ("Fill_FrontCabin",  ( 0.08,  0.10, 1.15), 5.5, 0.40, (1.00, 0.97, 0.93), True),
        ("Fill_Footwell_L",  (-0.32,  0.46, 0.56), 4.0, 0.25, (0.96, 0.98, 1.00), False),
        ("Fill_Door_FL",     (-0.12,  0.22, 0.76), 3.2, 0.30, (1.00, 0.97, 0.92), False),
        ("Fill_RearCabin",   ( 0.00, -0.78, 1.14), 5.5, 0.42, (0.98, 0.97, 0.95), True),
        ("Fill_Headliner",   ( 0.00, -0.02, 0.88), 3.5, 0.45, (1.00, 0.98, 0.95), False),
    ]
    for name, loc, energy, radius, col, cast_sh in fill_lights:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.energy = energy
        ld.color = col
        ld.shadow_soft_size = radius
        if hasattr(ld, "use_shadow"):
            ld.use_shadow = cast_sh
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        scene.collection.objects.link(lo)


def aim_camera(cam_obj, pos, target, lens_mm):
    cam_obj.location = Vector(pos)
    direction = Vector(target) - Vector(pos)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.lens = lens_mm
    cam_obj.data.clip_start = 0.02
    cam_obj.data.clip_end = 50.0


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.input.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=args.input)
    else:
        bpy.ops.import_scene.gltf(filepath=args.input)

    setup_scene_lighting_and_render(args.samples)

    cam_data = bpy.data.cameras.new("AuditCam")
    cam_obj = bpy.data.objects.new("AuditCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    subset = set(v.strip() for v in args.views.split(",") if v.strip()) if args.views else None

    for vid, pos, target, lens, label in VIEWS:
        if subset and vid not in subset:
            continue
        aim_camera(cam_obj, pos, target, lens)
        out_path = os.path.join(args.out_dir, f"{args.prefix}_{vid}.png")
        bpy.context.scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {out_path}")


if __name__ == "__main__":
    main()
