# -*- coding: utf-8 -*-
"""
Главный сборщик классического европейского дизельного вилочного погрузчика 2.5 т
(`generic_forklift`, модель DS-FL25) в нейтральном промышленном окрасе DriveSim Logistics
(насыщенный янтарно-оранжевый + графитово-чёрная мачта и противовес + жёлто-чёрные полосы безопасности).

Настраивает все 8 пользовательских параметров и драйверов на `Generic_Forklift_Root`:
- open_trunk (0..1): подъём каретки вил и европаллеты на +1.45 м + синхронное выдвижение
  внутренней секции дуплекс-мачты (+0.75 м), штока свободного хода (+0.35 м), цепей и РВД!
- open_hood (0..1): откидывание капота-сиденья назад на 65° с полным обзором дизеля 2.2D и гидронасоса;
- open_door_FL (0..1): наклон дуплекс-мачты назад на 7° + синхронные штоки 2 цилиндров наклона;
- open_door_FR (0..1): открывание боковых сервисных крышек моторного отсека;
- open_door_RL / open_door_RR (0..1): боковое смещение каретки вил (±11 см);
- steer_angle_deg (-65..+65): поворот ЗАДНИХ рулевых колёс 6.00-9 + шток рулевого гидроцилиндра + руль с крутилкой;
- wheel_spin_deg: синхронное вращение передних Ø0.66 м и задних Ø0.53 м колёс;
- engine_crank_deg: коленвал 2.2D дизеля + приводной вал аксиально-поршневого гидронасоса!

Экспортирует чистые игровые `.glb` и `.fbx` (БЕЗ студии!), затем встраивает компактную
студию 28x28 м и сохраняет мастер-файл `Generic_Forklift_25t.blend`.
"""

import os
import sys
import math
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import specs as S
from geom_utils import get_or_create_collection, make_empty
from build_body_rops import build_body_and_rops
from build_mast_forks import build_mast_and_forks
from build_chassis_wheels import build_chassis_and_wheels
from build_engine_22d import build_engine_22d
from build_hydrostatic import build_hydrostatic_transmission
from build_interior import build_interior


def _add_driver(obj, prop_path, index, root_obj, custom_prop, expr):
    """Привязывает драйвер с одной переменной `val` к свойству объекта."""
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "val"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root_obj
    v.targets[0].data_path = f'["{custom_prop}"]'
    d.expression = expr


def _add_driver_2var(obj, prop_path, index, root_obj, prop_a, prop_b, expr):
    """Привязывает драйвер с двумя переменными `a`, `b` (например, боковое смещение каретки!)."""
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    for vname, pname in (("a", prop_a), ("b", prop_b)):
        v = d.variables.new()
        v.name = vname
        v.type = "SINGLE_PROP"
        v.targets[0].id = root_obj
        v.targets[0].data_path = f'["{pname}"]'
    d.expression = expr


def _setup_drivers(root, body_pivots, mast_pivots, wheel_pivots, sw_piv, crank_piv, pump_rot):
    """Создаёт все пользовательские параметры на Generic_Forklift_Root и привязывает драйверы."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),       # наклон мачты назад на 7°
        "open_door_FR":     (0.0, 0.0, 1.0),       # боковые сервисные крышки моторного отсека
        "open_door_RL":     (0.0, 0.0, 1.0),       # боковое смещение каретки влево (-11 см)
        "open_door_RR":     (0.0, 0.0, 1.0),       # боковое смещение каретки вправо (+11 см)
        "open_hood":        (0.0, 0.0, 1.0),       # откидывание капота-сиденья назад на 65°
        "open_trunk":       (0.0, 0.0, 1.0),       # подъём вил (+1.45 м) + внутр. мачта (+0.75 м) + цепи!
        "steer_angle_deg":  (0.0, -65.0, 65.0),    # поворот ЗАДНИХ рулевых колёс ±65° + руль!
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. ПОДЪЁМ КАРЕТКИ ВИЛ (+1.45 м) И ВЫДВИЖЕНИЕ ДУПЛЕКС-МАЧТЫ (+0.75 м) + 2:1 ПОЛИСПАСТ ЦЕПЕЙ!
    _add_driver(mast_pivots["Carriage_Lift"], "location", 2, root, "open_trunk", f"val * {S.LIFT_CARRIAGE_H:.4f}")
    _add_driver(mast_pivots["Mast_Inner"],    "location", 2, root, "open_trunk", f"val * {S.LIFT_INNER_H:.4f}")
    _add_driver(mast_pivots["Mast_FreeLift"], "location", 2, root, "open_trunk", f"val * {S.LIFT_FREELIFT_H:.4f}")

    # Идеальное натяжение передних и задних ветвей цепей и РВД при любом подъёме 0..1!
    for cp_f, len_f in mast_pivots["Chains_Front"]:
        _add_driver(cp_f, "scale", 2, root, "open_trunk", f"1.0 - ({S.LIFT_FREELIFT_H:.4f} / {len_f:.4f}) * val")
    for cp_r, len_r in mast_pivots["Chains_Rear"]:
        _add_driver(cp_r, "scale", 2, root, "open_trunk", f"1.0 + ({S.LIFT_FREELIFT_H:.4f} / {len_r:.4f}) * val")
    hf_piv, hf_len = mast_pivots["Hose_Front"]
    hr_piv, hr_len = mast_pivots["Hose_Rear"]
    _add_driver(hf_piv, "scale", 2, root, "open_trunk", f"1.0 - ({S.LIFT_FREELIFT_H:.4f} / {hf_len:.4f}) * val")
    _add_driver(hr_piv, "scale", 2, root, "open_trunk", f"1.0 + ({S.LIFT_FREELIFT_H:.4f} / {hr_len:.4f}) * val")

    # 2. ОТКИДЫВАНИЕ КАПОТА-СИДЕНЬЯ НАЗАД НА 65° (open_hood = 0..1)
    _add_driver(body_pivots["Hood"], "rotation_euler", 0, root, "open_hood", f"val * {math.radians(65.0):.6f}")

    # 3. НАКЛОН МАЧТЫ НАЗАД НА 7° + СИНХРОННОЕ ДВИЖЕНИЕ ШТОКОВ ЦИЛИНДРОВ НАКЛОНА (open_door_FL)
    tilt_rad = math.radians(S.MAST_TILT_DEG)
    _add_driver(mast_pivots["Mast_Tilt"], "rotation_euler", 0, root, "open_door_FL", f"val * {tilt_rad:.6f}")
    for rpiv in mast_pivots["Tilt_Rods"]:
        _add_driver(rpiv, "location", 1, root, "open_door_FL", f"0.295 - 0.125 * sin(val * {tilt_rad:.6f})")

    # 4. БОКОВЫЕ СЕРВИСНЫЕ КРЫШКИ МОТОРНОГО ОТСЕКА (open_door_FR)
    _add_driver(body_pivots["Service_R"], "rotation_euler", 2, root, "open_door_FR", "-val * 1.15")
    _add_driver(body_pivots["Service_L"], "rotation_euler", 2, root, "open_door_FR", "val * 1.15")

    # 5. БОКОВОЕ СМЕЩЕНИЕ КАРЕТКИ ВИЛ (open_door_RL влево, open_door_RR вправо!)
    _add_driver_2var(mast_pivots["Carriage_Sideshift"], "location", 0, root,
                     "open_door_RL", "open_door_RR", f"(b - a) * {S.SIDESHIFT_MAX:.4f}")

    # 6. ПОВОРОТ ЗАДНИХ РУЛЕВЫХ КОЛЁС (±65°!) + ШТОК ЦЕНТРАЛЬНОГО РУЛЕВОГО ЦИЛИНДРА + РУЛЬ С КРУТИЛКОЙ!
    _add_driver(wheel_pivots["Wheel_RL_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_RR_Steer"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["RearSteer_Rod"],  "location",       0, root, "steer_angle_deg", "sin(radians(val)) * 0.036")
    _add_driver(sw_piv,                         "rotation_euler", 2, root, "steer_angle_deg", "-radians(val) * 4.5")

    # 7. ВРАЩЕНИЕ ВСЕХ 4 КОЛЁС (С УЧЁТОМ РАЗНЫХ ДИАМЕТРОВ 0.66 м И 0.53 м!)
    for wtag in ("Wheel_FL_Spin", "Wheel_FR_Spin"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")
    ratio_r = S.F_TIRE_R / S.R_TIRE_R  # 0.330 / 0.265 = 1.24528
    for wtag in ("Wheel_RL_Spin", "Wheel_RR_Spin"):
        _add_driver(wheel_pivots[wtag], "rotation_euler", 0, root, "wheel_spin_deg", f"-radians(val) * {ratio_r:.5f}")

    # 8. ВРАЩЕНИЕ КОЛЕНВАЛА ДИЗЕЛЯ 2.2D И БАРАБАНА АКСИАЛЬНО-ПОРШНЕВОГО ГИДРОНАСОСА!
    _add_driver(crank_piv, "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")
    _add_driver(pump_rot,  "rotation_euler", 1, root, "engine_crank_deg", "radians(val)")


def _convert_font_objects_to_mesh():
    """Конвертирует 3D-тексты (если есть) в Mesh для чистого экспорта glTF/FBX."""
    font_objs = [o for o in bpy.data.objects if o.type == "FONT"]
    if not font_objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for fo in font_objs:
        fo.select_set(True)
    bpy.context.view_layer.objects.active = font_objs[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.select_all(action="DESELECT")


def _export_game_formats():
    """Экспортирует чистую модель вилочного погрузчика (БЕЗ студии!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "Generic_Forklift_25t.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "Generic_Forklift_25t.fbx")
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format="GLB", export_apply=True,
        export_texcoords=True, export_normals=True, export_materials="EXPORT",
    )
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_mesh_modifiers=True, path_mode="COPY", embed_textures=True,
        bake_anim=False, add_leaf_bones=False,
    )
    print(f"[EXPORT] GLB: {glb_path} ({os.path.getsize(glb_path)/1024/1024:.2f} MB)")
    print(f"[EXPORT] FBX: {fbx_path} ({os.path.getsize(fbx_path)/1024/1024:.2f} MB)")


def _setup_embedded_studio_viewport():
    """Встраивает компактную студию 28x28 м, свет и 5 камер под погрузчик 3.65 x 1.18 x 2.15 м!"""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.46

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.48, 0.52, 0.58, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.76, 0.80, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.92
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.18, 0.20, 0.23, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.34
    fbsdf.inputs["Specular IOR Level"].default_value = 0.35
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, color=(1, 1, 1), hidden=False):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(lo)
        if hidden:
            lo.hide_viewport = True
            lo.hide_render = True
        return lo

    add_area("Studio_Overhead",   ( 0.0,  0.0, 5.4), (0.0,  0.0, 1.0), 340, 4.2, 5.5, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-4.2,  4.5, 3.0), (0.0,  0.2, 1.0), 420, 3.5, 3.0, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 4.4,  4.0, 2.8), (0.0,  0.1, 1.0), 280, 3.4, 2.8, (0.92, 0.96, 1.00))
    add_area("Studio_RimRear",    ( 4.0, -4.6, 3.0), (0.0, -0.4, 1.0), 380, 3.6, 3.0, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-4.0, -4.2, 2.6), (0.0, -0.4, 0.9), 260, 3.4, 2.6, (0.96, 0.98, 1.00))
    add_area("Studio_Under",      ( 0.0, -0.2, -2.2), (0.0, -0.2, 0.4), 320, 3.2, 4.2, (0.96, 0.98, 1.0), hidden=True)

    cams = [
        ("Cam_Hero_Front34", (-4.15,  4.45, 1.66), (0.0,  0.05, 1.02), 36.0),
        ("Cam_Rear34",       ( 4.15, -4.55, 1.68), (0.0, -0.15, 1.04), 36.0),
        ("Cam_Side_Profile", (-7.80,  0.00, 1.12), (0.0,  0.00, 1.12), 50.0),
        ("Cam_EngineBay",    (-1.18, -0.05, 1.54), (0.02,-0.58, 0.62), 30.0),
        ("Cam_Cockpit",      (-0.14, -0.52, 1.68), (0.06, 0.08, 1.02), 21.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.03
        cd.clip_end = 150.0
        co = bpy.data.objects.new(cname, cd)
        co.location = cloc
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if hero_cam is None:
            hero_cam = co
    scene.camera = hero_cam

    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.shading.type = "MATERIAL"
                        sp.shading.use_scene_lights = True
                        sp.shading.use_scene_world = True
                        sp.overlay.show_floor = False
                        sp.overlay.show_axis_x = False
                        sp.overlay.show_axis_y = False
                        sp.overlay.show_relationship_lines = False
                        sp.overlay.show_extras = False
                        if sp.region_3d:
                            sp.region_3d.view_perspective = "CAMERA"


def main():
    bpy.ops.wm.read_factory_settings(use_empty=False)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m, do_unlink=True)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l, do_unlink=True)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)

    col_root = get_or_create_collection("Generic_Forklift")
    root = make_empty("Generic_Forklift_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.10)

    body_pivots  = build_body_and_rops(root)
    mast_pivots  = build_mast_and_forks(root)
    wheel_pivots = build_chassis_and_wheels(root)
    eng_root, crank_piv = build_engine_22d(root)
    pump_rot     = build_hydrostatic_transmission(root, crank_piv)
    sw_piv       = build_interior(root, body_pivots)

    _setup_drivers(root, body_pivots, mast_pivots, wheel_pivots, sw_piv, crank_piv, pump_rot)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[GENERIC FORKLIFT 2.5t] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
