# -*- coding: utf-8 -*-
"""
Главный сборщик немецкого пожарного автомобиля HLF 20/16 (em_fire_hlf, FEUERWEHR 112).

Собирает все модули, настраивает драйверы подвижных узлов на EM_Fire_HLF_Root
(open_door_FL, open_door_FR, open_door_RL, open_door_RR, steer_angle_deg,
wheel_spin_deg, beacon_spin_deg), конвертирует 3D-шильдики в Mesh,
печатает точную статистику геометрии и габаритов (bounding box),
экспортирует чистый игровой export/em_fire_hlf.glb (БЕЗ студии!),
добавляет встроенную студию (пол, свет, камеры), упаковывает текстуры
и сохраняет мастер-файл EM_Fire_HLF.blend.
"""

import os
import sys
import bpy
from mathutils import Vector

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

import specs as S
from geom_utils import get_or_create_collection, make_empty
from build_cab_crew import build_cab_and_crew
from build_chassis_engine import build_chassis_and_engine
from build_wheels_brakes import build_wheels_and_brakes
from build_superstructure_pump import build_superstructure_and_pump
from build_roof_emergency import build_roof_and_emergency
from build_interior import build_interior


def _add_driver(obj, prop_path, index, root_obj, custom_prop, expr):
    """Привязывает анимируемый драйвер к объекту от пользовательского свойства на Root."""
    d = obj.driver_add(prop_path, index).driver
    d.type = "SCRIPTED"
    v = d.variables.new()
    v.name = "val"
    v.type = "SINGLE_PROP"
    v.targets[0].id = root_obj
    v.targets[0].data_path = f'["{custom_prop}"]'
    d.expression = expr


def _setup_drivers(root, door_pivots, wheel_pivots, sw_piv, em_pivots):
    """Настраивает пользовательские параметры на EM_Fire_HLF_Root и драйверы всех подвижных узлов."""
    props = {
        "open_door_FL":    (0.0, 0.0, 1.0),
        "open_door_FR":    (0.0, 0.0, 1.0),
        "open_door_RL":    (0.0, 0.0, 1.0),
        "open_door_RR":    (0.0, 0.0, 1.0),
        "steer_angle_deg": (0.0, -36.0, 36.0),
        "wheel_spin_deg":  (0.0, -36000.0, 36000.0),
        "beacon_spin_deg": (0.0, -36000.0, 36000.0),
    }
    for pname, (default, vmin, vmax) in props.items():
        root[pname] = default
        ui = root.id_properties_ui(pname)
        ui.update(min=vmin, max=vmax, soft_min=vmin, soft_max=vmax)

    # 4 распашные двери (передняя кабина + кабина боевого расчёта, ~72°)
    _add_driver(door_pivots["Door_FL"], "rotation_euler", 2, root, "open_door_FL", "-val * 1.25")
    _add_driver(door_pivots["Door_FR"], "rotation_euler", 2, root, "open_door_FR",  "val * 1.25")
    _add_driver(door_pivots["Door_RL"], "rotation_euler", 2, root, "open_door_RL", "-val * 1.25")
    _add_driver(door_pivots["Door_RR"], "rotation_euler", 2, root, "open_door_RR",  "val * 1.25")

    # Поворот передних колёс и 4-спицевого руля SteeringWheel (18:1)
    _add_driver(wheel_pivots["Wheel_FL"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(wheel_pivots["Wheel_FR"], "rotation_euler", 2, root, "steer_angle_deg", "radians(val)")
    _add_driver(sw_piv, "rotation_euler", 1, root, "steer_angle_deg", "radians(val) * 18.0")

    # Вращение всех 4 колёсных узлов (перед односкатный + зад двускатные спарки)
    for wtag in ("Wheel_FL", "Wheel_FR", "Wheel_RL", "Wheel_RR"):
        _add_driver(wheel_pivots[f"{wtag}_Spin"], "rotation_euler", 0, root, "wheel_spin_deg", "-radians(val)")

    # Вращение рефлекторов передних синих маяков BlueBeacon_L / BlueBeacon_R
    _add_driver(em_pivots["BlueBeacon_L"], "rotation_euler", 2, root, "beacon_spin_deg", "radians(val)")
    _add_driver(em_pivots["BlueBeacon_R"], "rotation_euler", 2, root, "beacon_spin_deg", "-radians(val) + 1.57")


def _convert_font_objects_to_mesh():
    """Конвертирует все 3D-шильдики (FONT) в Mesh для чистого экспорта в glTF."""
    font_objs = [o for o in bpy.data.objects if o.type == "FONT"]
    if not font_objs:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for fo in font_objs:
        fo.select_set(True)
    bpy.context.view_layer.objects.active = font_objs[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.select_all(action="DESELECT")


def _print_model_stats():
    """Выводит сводку по числу объектов, вершин, полигонов и точным мировым габаритам."""
    deps = bpy.context.evaluated_depsgraph_get()
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_polys = sum(len(o.data.polygons) for o in mesh_objs)
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)

    xs, ys, zs = [], [], []
    xs_body = []
    for o in mesh_objs:
        eo = o.evaluated_get(deps)
        for corner in eo.bound_box:
            wc = eo.matrix_world @ Vector(corner)
            xs.append(wc.x)
            ys.append(wc.y)
            zs.append(wc.z)
            if "Mirror" not in o.name and "SideMarker" not in o.name:
                xs_body.append(wc.x)

    print(f"[EM_FIRE_HLF] Mesh objects: {len(mesh_objs)}, Verts: {total_verts:,}, Polys: {total_polys:,}")
    print(f"[EM_FIRE_HLF] BBox Full: L(Y)={max(ys)-min(ys):.3f} m [{min(ys):+.3f}..{max(ys):+.3f}], "
          f"W(X)={max(xs)-min(xs):.3f} m (body {max(xs_body)-min(xs_body):.3f} m), "
          f"H(Z)={max(zs)-min(zs):.3f} m [{min(zs):+.3f}..{max(zs):+.3f}]")


def _export_glb():
    """Экспортирует чистую игровую модель пожарного автомобиля (БЕЗ студии!) в export/em_fire_hlf.glb."""
    os.makedirs(S.EXPORT_DIR, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=S.GLB_PATH,
        export_format="GLB",
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    print(f"[EXPORT] GLB: {S.GLB_PATH} ({os.path.getsize(S.GLB_PATH)/1024/1024:.2f} MB)")


def _setup_embedded_studio_viewport():
    """Встраивает студию (пол 56x56 м), мягкое освещение и 4 камеры под габариты 7.80x2.50x3.25 м."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = -0.52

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
    ramp.color_ramp.elements[1].color = (0.46, 0.50, 0.56, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.76, 0.80, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.88
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    col_st = get_or_create_collection("00_Studio_Lighting_Cameras")

    bpy.ops.mesh.primitive_plane_add(size=56.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_st.objects.link(floor)
    fmat = bpy.data.materials.new("StudioFloor_Mat")
    fmat.use_backface_culling = True
    fbsdf = fmat.node_tree.nodes.get("Principled BSDF")
    fbsdf.inputs["Base Color"].default_value = (0.17, 0.19, 0.22, 1.0)
    fbsdf.inputs["Roughness"].default_value = 0.34
    fbsdf.inputs["Specular IOR Level"].default_value = 0.35
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, color=(1, 1, 1)):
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
        return lo

    add_area("Studio_Overhead",   ( 0.0,  0.0, 9.0), (0.0,  0.0, 1.5), 680, 7.5, 10.5, (0.98, 0.99, 1.00))
    add_area("Studio_KeyFrontL",  (-8.2,  7.5, 4.6), (0.0,  0.4, 1.6), 920, 6.0, 4.2,  (1.00, 0.98, 0.95))
    add_area("Studio_FillFrontR", ( 8.4,  6.8, 4.2), (0.0,  0.4, 1.6), 560, 5.4, 3.8,  (0.92, 0.96, 1.00))
    add_area("Studio_RimRearR",   ( 8.6, -7.4, 6.2), (0.0, -0.8, 1.5), 760, 5.6, 3.8,  (0.98, 0.98, 1.00))
    add_area("Studio_FillRearL",  (-6.2, -9.2, 4.4), (0.0, -1.6, 1.5), 620, 5.2, 3.4,  (0.95, 0.98, 1.00))

    cams = [
        ("Cam_01_Front34",        (-7.90,  7.60, 2.75), (0.0,  0.10, 1.55), 36.0),
        ("Cam_02_Rear34",         ( 7.60, -8.40, 2.55), (0.0, -0.55, 1.52), 36.0),
        ("Cam_03_OpenDoors",      (-6.80,  4.10, 2.25), (0.0,  1.85, 1.78), 32.0),
        ("Cam_04_TopRoofLadder",  ( 5.80, -6.40, 7.40), (0.0, -0.60, 2.50), 34.0),
    ]
    hero_cam = None
    for cname, cloc, ctgt, lens in cams:
        cd = bpy.data.cameras.new(cname)
        cd.lens = lens
        cd.clip_start = 0.05
        cd.clip_end = 200.0
        co = bpy.data.objects.new(cname, cd)
        co.location = cloc
        co.rotation_euler = (Vector(ctgt) - Vector(cloc)).to_track_quat("-Z", "Y").to_euler()
        col_st.objects.link(co)
        if hero_cam is None:
            hero_cam = co
    scene.camera = hero_cam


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

    col_root = get_or_create_collection("EM_Fire_HLF")
    root = make_empty("EM_Fire_HLF_Root", location=(0.0, 0.0, 0.0), col=col_root, size=0.10)

    door_pivots = build_cab_and_crew(root)
    build_chassis_and_engine(root)
    wheel_pivots = build_wheels_and_brakes(root)
    build_superstructure_and_pump(root)
    em_pivots = build_roof_and_emergency(root)
    sw_piv = build_interior(root)

    _setup_drivers(root, door_pivots, wheel_pivots, sw_piv, em_pivots)
    _convert_font_objects_to_mesh()
    bpy.context.view_layer.update()

    _print_model_stats()
    _export_glb()

    _setup_embedded_studio_viewport()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=S.BLEND_PATH)
    print(f"[SAVED] {S.BLEND_PATH} ({os.path.getsize(S.BLEND_PATH)/1024/1024:.2f} MB)")


if __name__ == "__main__":
    main()
