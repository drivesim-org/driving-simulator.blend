# -*- coding: utf-8 -*-
"""
Главный сборщик классического европейского дорожного мотоцикла 650cc
(Standard / Naked Road Bike `generic_motorcycle`, DriveSim Moto DS-650)
в нейтральном учебном окрасе DriveSim Moto (белый Polarweiß + синяя полоса DriveSim.org +
тёмно-графитовая трубчатая дуплексная рама + хром выхлопа, вилки, дуг Sturzbügel и приборов).

Настраивает все 9 пользовательских параметров и драйверов на `Generic_Motorcycle_Root`:
- open_door_FL (0..1): откидывание боковой подножки (Seitenständer) до земли;
- open_door_FR (0..1): откидывание центральной подножки (Hauptständer);
- open_door_RL / open_door_RR (0..1): складывание левой / правой подножек пассажира;
- open_hood (0..1): подъём шарнирного топливного бака вверх на +42°;
- open_trunk (0..1): подъём двойного сиденья вверх на +48° с доступом к АКБ, предохранителям и инструментам;
- steer_angle_deg (-36..+36): поворот всей передней вилки, руля, фары, приборки, зеркал и переднего колеса
  вокруг наклонной оси рулевой колонки 25°;
- wheel_spin_deg: синхронное вращение 17" колёс, тормозных дисков, ведомой (45T) и ведущей (15T) звёзд;
- engine_crank_deg: коленвал 180°, точный ход 2 поршней и качание шатунов, 2 распредвала DOHC (0.5x) и сцепление!

Экспортирует чистые игровые `.glb` и `.fbx` (БЕЗ студии!), затем встраивает компактную
студию 16x16 м и сохраняет мастер-файл `Generic_Road_Motorcycle_650.blend`.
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
from build_frame_suspension import build_frame_and_suspension
from build_body_optics import build_body_and_optics
from build_wheels_brakes_chain import build_wheels_brakes_and_chain
from build_engine_650 import build_engine_650
from build_gearbox_clutch import build_gearbox_and_clutch
from build_cockpit_controls import build_cockpit_and_controls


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


def _setup_drivers(root, frame_pivots, body_pivots, wheel_pivots, eng_pivots, gbx_pivots):
    """Создаёт пользовательские параметры на Generic_Motorcycle_Root и привязывает все драйверы."""
    props = {
        "open_door_FL":     (0.0, 0.0, 1.0),       # откидывание боковой подножки (Seitenständer)
        "open_door_FR":     (0.0, 0.0, 1.0),       # откидывание центральной подножки (Hauptständer)
        "open_door_RL":     (0.0, 0.0, 1.0),       # складывание левой пассажирской подножки
        "open_door_RR":     (0.0, 0.0, 1.0),       # складывание правой пассажирской подножки
        "open_hood":        (0.0, 0.0, 1.0),       # подъём шарнирного топливного бака вверх на 42°
        "open_trunk":       (0.0, 0.0, 1.0),       # подъём 2-уровневого сиденья вверх на 48°
        "steer_angle_deg":  (0.0, -36.0, 36.0),    # поворот передней вилки, руля, фары, приборки и колеса (кастер 25°)
        "wheel_spin_deg":   (0.0, -36000.0, 36000.0),
        "engine_crank_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 1. Боковая подножка (open_door_FL: +95° вокруг X в наклонной базе 24° -> пятка точно на полу Z=0!)
    _add_driver(frame_pivots["Sidestand"], "rotation_euler", 0, root, "open_door_FL",
                f"val * {math.radians(95.0):.6f}")

    # 2. Центральная подножка (open_door_FR: +90° вниз до пола)
    _add_driver(frame_pivots["Centerstand"], "rotation_euler", 0, root, "open_door_FR",
                f"val * {math.radians(90.0):.6f}")

    # 3. Складывание пассажирских подножек (open_door_RL / open_door_RR)
    _add_driver(frame_pivots["PassPeg_L"], "rotation_euler", 1, root, "open_door_RL",
                f"val * {math.radians(85.0):.6f}")
    _add_driver(frame_pivots["PassPeg_R"], "rotation_euler", 1, root, "open_door_RR",
                f"-val * {math.radians(85.0):.6f}")

    # 4. Подъём шарнирного топливного бака вверх на +42° (open_hood)
    _add_driver(body_pivots["Tank"], "rotation_euler", 0, root, "open_hood",
                f"val * {math.radians(S.TANK_OPEN_DEG):.6f}")

    # 5. Подъём двойного сиденья вверх на +48° с доступом к АКБ и инструментам (open_trunk)
    _add_driver(body_pivots["Seat"], "rotation_euler", 0, root, "open_trunk",
                f"val * {math.radians(S.SEAT_OPEN_DEG):.6f}")

    # 6. Поворот руля, вилки, фары, приборки, зеркал и переднего колеса вокруг оси рулевой колонки 25°!
    _add_driver(frame_pivots["Steer_Turn"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")

    # 7. Синхронное вращение переднего (Ø0.600) и заднего (Ø0.624) 17" колёс, ведомой 45T и ведущей 15T звёзд!
    _add_driver(wheel_pivots["Wheel_F_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")
    r_ratio = S.F_TIRE_R / S.R_TIRE_R  # 0.300 / 0.312 = 0.96154
    _add_driver(wheel_pivots["Wheel_R_Spin"], "rotation_euler", 0, root, "wheel_spin_deg",
                f"-radians(val) * {r_ratio:.5f}")
    chain_ratio = r_ratio * (S.SPROCKET_R_T / S.SPROCKET_F_T)  # x3.0
    _add_driver(wheel_pivots["Sprocket_F_Spin"], "rotation_euler", 0, root, "wheel_spin_deg",
                f"-radians(val) * {chain_ratio:.5f}")
    _add_driver(gbx_pivots["Countershaft"], "rotation_euler", 0, root, "wheel_spin_deg",
                f"-radians(val) * {chain_ratio:.5f}")

    # 8. Кинематика 2-цил. ДВС 650cc DOHC: коленвал 180°, 2 поршня, 2 шатуна, 2 распредвала (0.5x) и сцепление!
    _add_driver(eng_pivots["Crank"], "rotation_euler", 0, root, "engine_crank_deg", "radians(val)")
    R_c = S.CRANK_R
    L_r = S.CONROD_L
    for p_piv, phase_sgn in eng_pivots["Pistons"]:
        _add_driver(p_piv, "location", 2, root, "engine_crank_deg",
                    f"{phase_sgn:+.1f} * {R_c:.5f} * cos(radians(val)) + sqrt({L_r*L_r:.6f} - ({R_c:.5f} * sin(radians(val)))**2)")
    for r_piv, phase_sgn in eng_pivots["Conrods"]:
        _add_driver(r_piv, "rotation_euler", 0, root, "engine_crank_deg",
                    f"-asin(({phase_sgn:+.1f} * {R_c:.5f} * sin(radians(val))) / {L_r:.5f})")
    for cam_piv in eng_pivots["Cams"]:
        _add_driver(cam_piv, "rotation_euler", 0, root, "engine_crank_deg", "radians(val) * 0.5")
    # Первичная передача коленвал (24T) -> корзина мокрого сцепления (56T)
    _add_driver(gbx_pivots["Clutch"], "rotation_euler", 0, root, "engine_crank_deg",
                f"-radians(val) * {24.0/56.0:.5f}")


def _export_game_formats():
    """Экспортирует чистую модель мотоцикла (БЕЗ студии!) в .glb и .fbx."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    glb_path = os.path.join(S.EXPORT_DIR, "Generic_Road_Motorcycle_650.glb")
    fbx_path = os.path.join(S.EXPORT_DIR, "Generic_Road_Motorcycle_650.fbx")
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
    """Встраивает компактную студию 16x16 м, свет и 5 камер под дорожный мотоцикл 2.12 x 0.78 x 1.16 м!"""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.42

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.21, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.46, 0.51, 0.58, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.76, 0.81, 0.88, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.92
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.0, -0.001))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.22, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.30
    fbsdf.inputs["Specular IOR Level"].default_value = 0.40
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

    add_area("Studio_Overhead",   ( 0.0,  0.0, 3.6), (0.0,  0.0, 0.60), 170, 2.8, 3.6, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-2.6,  2.8, 2.0), (0.0,  0.1, 0.62), 210, 2.2, 2.0, (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 2.8,  2.5, 1.9), (0.0,  0.0, 0.62), 145, 2.2, 1.9, (0.92, 0.96, 1.00))
    add_area("Studio_RimRear",    ( 2.5, -2.8, 2.0), (0.0, -0.2, 0.62), 185, 2.4, 2.0, (0.96, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-2.5, -2.6, 1.8), (0.0, -0.2, 0.58), 135, 2.2, 1.8, (0.96, 0.98, 1.00))
    add_area("Studio_Under",      ( 0.0,  0.0, -1.6),(0.0,  0.0, 0.30), 160, 2.0, 2.8, (0.96, 0.98, 1.0), hidden=True)

    cams = [
        ("Cam_Hero_Front34", (-2.10,  2.15, 0.98), (0.0,  0.02, 0.58), 45.0),
        ("Cam_Rear34",       ( 2.10, -2.20, 0.98), (0.0, -0.05, 0.58), 45.0),
        ("Cam_Side_Profile", (-4.60,  0.00, 0.60), (0.0,  0.00, 0.60), 50.0),
        ("Cam_EngineBay",    (-0.88,  0.42, 0.68), (0.0,  0.06, 0.48), 40.0),
        ("Cam_Cockpit",      ( 0.00, -0.24, 1.24), (0.0,  0.42, 0.96), 28.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.02
        cd.clip_end = 100.0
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

    col_root = get_or_create_collection("Generic_Motorcycle")
    root = make_empty("Generic_Motorcycle_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.08)

    frame_pivots = build_frame_and_suspension(root)
    body_pivots  = build_body_and_optics(root, frame_pivots)
    wheel_pivots = build_wheels_brakes_and_chain(root, frame_pivots)
    eng_pivots   = build_engine_650(root)
    gbx_pivots   = build_gearbox_and_clutch(root)
    build_cockpit_and_controls(root, frame_pivots)

    _setup_drivers(root, frame_pivots, body_pivots, wheel_pivots, eng_pivots, gbx_pivots)
    bpy.context.view_layer.update()

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    print(f"[GENERIC MOTORCYCLE 650] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")

    _export_game_formats()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
