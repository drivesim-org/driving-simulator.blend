# -*- coding: utf-8 -*-
"""
Студийный рендер-компаратор всех модульных тюнинг-комплектов VW Passat B5 GP (3BG) — Ревизия 2.
Идеальное кадрирование (весь кузов с запасом в 3/4 и профиль, макро с аркой widebody на 04,
диффузор + квад W8 + шильдик W8 + GT-крыло на 05) + высококонтрастный автомобильный шоурум-свет!

Запуск строго headless (бережный EEVEE, 16 сэмплов):
  nice -n 15 blender --background --python models/tuning_passat3bg/render_passat3bg_tuning_compare.py
"""

import math
import os
import tempfile
import numpy as np
import bpy
from mathutils import Vector, Euler

REPO_DIR = "/home/user/Documents/driving-simulator.blend"
STOCK_GLB = os.path.join(REPO_DIR, "docs", "game_assets", "passat3bg_lod0.glb")
KITS_DIR = os.path.join(REPO_DIR, "models", "tuning_passat3bg")
OUT_COMPARE = "/home/user/.gemini/antigravity/brain/a335e82f-a63b-413f-8d08-755240a84020/passat_tuning_compare"
os.makedirs(OUT_COMPARE, exist_ok=True)


def setup_studio_scene():
    """Высококонтрастная автомобильная фотостудия (AgX Medium High Contrast, бережный EEVEE 16 samples)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    vt_items = [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in vt_items:
        scene.view_settings.view_transform = "AgX"
        look_items = [e.identifier for e in scene.view_settings.bl_rna.properties["look"].enum_items]
        for pref in ("AgX - Medium High Contrast", "AgX - High Contrast", "AgX - Punchy"):
            if pref in look_items:
                scene.view_settings.look = pref
                break
    else:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.05

    # Контрастный тёмно-графитовый градиентный студийный мир (хром и белый лак играют живыми бликами!)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    n_tc = nt.nodes.new("ShaderNodeTexCoord")
    n_sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    n_ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = n_ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.035, 0.040, 0.050, 1.0)
    cr.elements[1].position = 0.36
    cr.elements[1].color = (0.14, 0.16, 0.20, 1.0)
    e2 = cr.elements.new(0.68)
    e2.color = (0.48, 0.52, 0.58, 1.0)
    e3 = cr.elements.new(0.95)
    e3.color = (0.86, 0.90, 0.96, 1.0)
    n_bg = nt.nodes.new("ShaderNodeBackground")
    n_bg.inputs["Strength"].default_value = 0.95
    n_out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(n_tc.outputs["Generated"], n_sep.inputs["Vector"])
    nt.links.new(n_sep.outputs["Z"], n_ramp.inputs["Fac"])
    nt.links.new(n_ramp.outputs["Color"], n_bg.inputs["Color"])
    nt.links.new(n_bg.outputs["Background"], n_out.inputs["Surface"])

    # Тёмно-графитовый полуматовый пол шоурума (идеальный контраст для чёрных шин, карбона и белого Passat!)
    bpy.ops.mesh.primitive_plane_add(size=50.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    m_fl = bpy.data.materials.new("StudioFloorMat")
    if hasattr(m_fl, "use_nodes"):
        m_fl.use_nodes = True
    bsdf = m_fl.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.042, 0.046, 0.054, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.24
    floor.data.materials.append(m_fl)

    def add_area(name, loc, target, energy, size_x, size_y, color=(1.0, 1.0, 1.0)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = size_x
        ld.size_y = size_y
        ld.energy = energy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
        return lo

    # Верхний вытянутый студийный лайтбокс (даёт длинный чёткий блик вдоль кузова и крыла!)
    add_area("Light_OverheadStrip", (0.2, 0.0, 4.3), (0.0, 0.0, 0.6), 920.0, 2.2, 6.8, (1.0, 0.99, 0.97))
    # Правый передне-боковой ключевой свет (подчёркивает рельеф фендеров, сплиттера и колёс!)
    add_area("Light_KeyFR", (4.6, 3.8, 2.2), (0.0, 0.3, 0.5), 680.0, 3.2, 2.0, (1.0, 0.96, 0.91))
    # Правый задне-боковой свет (подчёркивает карбоновый диффузор, GT-крыло, спойлер-лип и квад W8!)
    add_area("Light_KeyRR", (4.2, -4.6, 1.85), (0.0, -1.6, 0.48), 640.0, 3.2, 1.9, (0.92, 0.96, 1.0))
    # Левый контровой рим-свет
    add_area("Light_RimL", (-5.0, -1.5, 2.1), (0.0, 0.0, 0.6), 420.0, 4.2, 1.8, (0.86, 0.92, 1.0))
    # Мягкий нижний подсвет заднего диффузора и выхлопа
    add_area("Light_LowRearFill", (1.4, -4.5, 0.48), (0.0, -2.2, 0.24), 95.0, 2.0, 0.55, (0.98, 0.98, 1.0))
    # Мягкий нижний боковой подсвет дисков/тормозов/сплиттера
    add_area("Light_LowFrontFill", (2.8, 3.4, 0.48), (0.4, 1.4, 0.30), 85.0, 2.0, 0.65, (1.0, 0.98, 0.96))

    cam_d = bpy.data.cameras.new("StudioCam")
    cam_o = bpy.data.objects.new("StudioCam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    return scene, cam_o


def import_glb_under_empty(filepath, root_name, parent=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    added = [o for o in bpy.data.objects if o not in before]
    emp = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(emp)
    if parent:
        emp.parent = parent
    for o in added:
        if o.parent is None or o.parent not in added:
            o.parent = emp
    return emp, added


def hide_stock_wheels(car_objs):
    for o in car_objs:
        low = o.name.lower()
        if ("wheel_spinpivot" in low or "wheel_steerpivot" in low
                or low.startswith("wheel_fl") or low.startswith("wheel_fr")
                or low.startswith("wheel_rl") or low.startswith("wheel_rr")
                or "tire_" in low or "brake_" in low):
            o.hide_viewport = True
            o.hide_render = True


def mount_18_wheels(parent_car_ground, track_add_f=0.012, track_add_r=0.012, camber_deg=-0.8, steer_f_deg=0.0):
    wheel_glb = os.path.join(KITS_DIR, "passat3bg_kit_wheel_18.glb")
    configs = [
        ("FL", -1.0, -0.7575 - track_add_f,  1.3515, 0.318, steer_f_deg),
        ("FR",  1.0,  0.7575 + track_add_f,  1.3515, 0.318, steer_f_deg),
        ("RL", -1.0, -0.7500 - track_add_r, -1.3515, 0.318, 0.0),
        ("RR",  1.0,  0.7500 + track_add_r, -1.3515, 0.318, 0.0),
    ]
    roots = []
    for tag, side, x, y, z, steer_d in configs:
        w_root, w_objs = import_glb_under_empty(wheel_glb, f"Mounted_Wheel18_{tag}", parent=parent_car_ground)
        w_root.location = Vector((x, y, z))
        rz = (math.pi if side < 0 else 0.0) + math.radians(steer_d)
        ry = math.radians(-camber_deg)
        w_root.rotation_euler = Euler((0.0, ry, rz), "XYZ")
        roots.append((w_root, w_objs))
    return roots


def build_car_variant(variant_name, kits=(), drop_z=0.0, use_wheel18=False,
                      track_add_f=0.010, track_add_r=0.012, camber_deg=0.0, steer_f_deg=0.0):
    car_ground = bpy.data.objects.new(f"CarGround_{variant_name}", None)
    bpy.context.scene.collection.objects.link(car_ground)

    body_root = bpy.data.objects.new(f"CarBody_{variant_name}", None)
    body_root.parent = car_ground
    body_root.location = Vector((0.0, 0.0, -drop_z))
    bpy.context.scene.collection.objects.link(body_root)

    _, stock_objs = import_glb_under_empty(STOCK_GLB, f"StockPassat_{variant_name}", parent=body_root)
    all_objs = [car_ground, body_root] + stock_objs
    if use_wheel18:
        hide_stock_wheels(stock_objs)
        for wr, wobjs in mount_18_wheels(car_ground, track_add_f=track_add_f, track_add_r=track_add_r,
                                         camber_deg=camber_deg, steer_f_deg=steer_f_deg):
            all_objs.append(wr)
            all_objs.extend(wobjs)
    elif drop_z > 0.0:
        for o in stock_objs:
            if o.name.startswith("Wheel_SteerPivot_"):
                o.location.z += drop_z

    for kit_glb in kits:
        k_root, k_objs = import_glb_under_empty(os.path.join(KITS_DIR, kit_glb), f"Kit_{kit_glb}_{variant_name}", parent=body_root)
        all_objs.append(k_root)
        all_objs.extend(k_objs)

    return car_ground, all_objs


def set_camera(cam_o, loc, target, lens=50.0):
    cam_o.location = Vector(loc)
    cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_o.data.lens = lens
    cam_o.data.clip_start = 0.05
    cam_o.data.clip_end = 100.0


def render_shot(scene, filepath, width, height):
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)


def stitch_side_by_side(left_png, right_png, out_png):
    img_l = bpy.data.images.load(left_png)
    img_r = bpy.data.images.load(right_png)
    w, h = img_l.size[0], img_l.size[1]
    al = np.array(img_l.pixels[:], dtype=np.float32).reshape((h, w, 4))
    ar = np.array(img_r.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img_l)
    bpy.data.images.remove(img_r)

    combined = np.concatenate([al, ar], axis=1)
    combined[:, w - 1:w + 1, :3] = 0.90
    combined[:, w - 1:w + 1, 3] = 1.0

    out_img = bpy.data.images.new("Stitched_Tmp", width=w * 2, height=h, alpha=True)
    out_img.pixels.foreach_set(np.ascontiguousarray(combined).ravel())
    out_img.filepath_raw = out_png
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)


def remove_objects(objs):
    for o in list(objs):
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass


def main():
    tmp_dir = tempfile.mkdtemp(prefix="passat_render_v2_")
    scene, cam_o = setup_studio_scene()

    # Увеличенные дистанции камер для идеального кадрирования ВСЕГО автомобиля от бампера до бампера + крыши!
    cam_rear34 = ((3.65, -5.55, 1.32), (0.0, -0.15, 0.64), 50.0)
    cam_front34 = ((3.75, 5.65, 1.28), (0.0, 0.15, 0.64), 50.0)

    # 1. STOCK BASELINES
    print("=== Rendering STOCK Passat B5 GP baselines (v2) ===")
    _, stock_objs = build_car_variant("STOCK", kits=(), drop_z=0.0, use_wheel18=False)
    set_camera(cam_o, *cam_rear34)
    p_stock_rear = os.path.join(tmp_dir, "stock_rear34.png")
    render_shot(scene, p_stock_rear, 960, 540)

    set_camera(cam_o, *cam_front34)
    p_stock_front = os.path.join(tmp_dir, "stock_front34.png")
    render_shot(scene, p_stock_front, 960, 540)
    remove_objects(stock_objs)

    # 2. 01_stock_vs_w8_rear34.png
    print("=== Rendering 01_stock_vs_w8_rear34.png ===")
    _, w8_objs = build_car_variant(
        "W8_OEM",
        kits=("passat3bg_kit_exhaust_quad_w8.glb", "passat3bg_kit_lip.glb"),
        drop_z=0.015, use_wheel18=True, track_add_f=0.008, track_add_r=0.012, camber_deg=-0.6,
    )
    set_camera(cam_o, *cam_rear34)
    p_w8_rear = os.path.join(tmp_dir, "w8_rear34.png")
    render_shot(scene, p_w8_rear, 960, 540)
    stitch_side_by_side(p_stock_rear, p_w8_rear, os.path.join(OUT_COMPARE, "01_stock_vs_w8_rear34.png"))
    remove_objects(w8_objs)

    # 3. FULL TUNING SUITE (02..06)
    print("=== Rendering FULL TUNING suite (02..06) ===")
    _, full_objs = build_car_variant(
        "FULL_TUNING",
        kits=(
            "passat3bg_kit_widebody.glb",
            "passat3bg_kit_gt_wing.glb",
            "passat3bg_kit_diffuser.glb",
            "passat3bg_kit_exhaust_quad_w8.glb",
        ),
        drop_z=0.032, use_wheel18=True,
        track_add_f=0.036, track_add_r=0.042, camber_deg=-1.6,
    )

    # 02_stock_vs_full_front34.png
    set_camera(cam_o, *cam_front34)
    p_full_front = os.path.join(tmp_dir, "full_front34.png")
    render_shot(scene, p_full_front, 960, 540)
    stitch_side_by_side(p_stock_front, p_full_front, os.path.join(OUT_COMPARE, "02_stock_vs_full_front34.png"))

    # 03_stock_vs_full_rear34.png
    set_camera(cam_o, *cam_rear34)
    p_full_rear = os.path.join(tmp_dir, "full_rear34.png")
    render_shot(scene, p_full_rear, 960, 540)
    stitch_side_by_side(p_stock_rear, p_full_rear, os.path.join(OUT_COMPARE, "03_stock_vs_full_rear34.png"))

    # 04_closeup_wheel_brake.png — виден ВЕСЬ 18" BBS LM с алмазной полкой + 20 болтов + перфорированный диск + красный суппорт + арка widebody!
    set_camera(cam_o, (2.36, 2.22, 0.46), (0.80, 1.35, 0.37), lens=50.0)
    render_shot(scene, os.path.join(OUT_COMPARE, "04_closeup_wheel_brake.png"), 960, 540)

    # 05_closeup_diffuser_w8_exhaust.png — виден карбоновый диффузор + 5 плавников + квад W8 + чистый шильдик W8 4MOTION + карбоновое GT-крыло!
    set_camera(cam_o, (1.42, -4.35, 0.64), (0.0, -2.18, 0.60), lens=44.0)
    render_shot(scene, os.path.join(OUT_COMPARE, "05_closeup_diffuser_w8_exhaust.png"), 960, 540)

    # 06_side_profile_lowered.png — ВЕСЬ силуэт заниженного Passat от переднего карбонового сплиттера до заднего GT-крыла и крыши!
    set_camera(cam_o, (8.30, -0.05, 0.82), (0.0, -0.05, 0.72), lens=50.0)
    render_shot(scene, os.path.join(OUT_COMPARE, "06_side_profile_lowered.png"), 1280, 540)

    remove_objects(full_objs)

    # 4. САМОПРОВЕРКА exhaust_big (120mm titanium) и exhaust_dual (L+R stainless)
    print("=== Rendering exhaust_big & exhaust_dual self-audit (v2) ===")
    _, ex_big = build_car_variant(
        "EX_BIG",
        kits=("passat3bg_kit_diffuser.glb", "passat3bg_kit_exhaust_big.glb", "passat3bg_kit_lip.glb"),
        drop_z=0.025, use_wheel18=True, track_add_f=0.010, track_add_r=0.012,
    )
    set_camera(cam_o, (-1.15, -3.55, 0.42), (-0.10, -2.22, 0.28), lens=52.0)
    p_ex_big = os.path.join(tmp_dir, "ex_big.png")
    render_shot(scene, p_ex_big, 640, 400)
    remove_objects(ex_big)

    _, ex_dual = build_car_variant(
        "EX_DUAL",
        kits=("passat3bg_kit_diffuser.glb", "passat3bg_kit_exhaust_dual.glb", "passat3bg_kit_lip.glb"),
        drop_z=0.025, use_wheel18=True, track_add_f=0.010, track_add_r=0.012,
    )
    set_camera(cam_o, (1.15, -3.55, 0.42), (0.0, -2.22, 0.28), lens=52.0)
    p_ex_dual = os.path.join(tmp_dir, "ex_dual.png")
    render_shot(scene, p_ex_dual, 640, 400)
    remove_objects(ex_dual)

    stitch_side_by_side(p_ex_big, p_ex_dual, os.path.join(KITS_DIR, "audit_exhaust_big_vs_dual.png"))
    print("ALL V2 RENDERS COMPLETE!")


if __name__ == "__main__":
    main()
