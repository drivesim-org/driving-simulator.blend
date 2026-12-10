# -*- coding: utf-8 -*-
"""
Быстрый скрипт сборки и студийного рендера экстерьера для визуальной проверки
пропорций кузова, зазоров, фар, фонарей, решётки, колёс и 6 открываемых элементов.
"""

import os
import sys
import math
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import specs as S
from geom_utils import make_empty, get_or_create_collection
from build_body import build_body_and_closures
from build_exterior_details import build_exterior_details
from build_wheels_brakes import build_wheels_and_brakes


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_studio(col_studio):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.view_settings.exposure = -0.65

    # Студийный мягкий мир с градиентом неба (чтобы белый кузов и хром красиво отражались!)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.95
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.14, 0.16, 0.20, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.34, 0.40, 0.50, 1.0)
    ramp.color_ramp.elements[-1].position = 0.90
    ramp.color_ramp.elements[-1].color = (0.72, 0.78, 0.88, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Тёмно-серый студийный пол (идеальный контраст для Candy White!)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Studio_Floor"
    mat_fl = bpy.data.materials.new("StudioFloorMat")
    bsdf = mat_fl.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.115, 0.125, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.42
    floor.data.materials.append(mat_fl)
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    col_studio.objects.link(floor)

    # Студийные софтбоксы (key, rim, top strip — дают чёткие автомобильные блики!)
    lights = [
        ("KeyLight",  "AREA", (4.5,  4.8, 3.8), (5.0, 2.5), 1400, (1.0, 0.98, 0.95)),
        ("FillLight", "AREA", (-5.2, 2.2, 2.6), (4.5, 2.2),  650, (0.85, 0.92, 1.0)),
        ("RimLight",  "AREA", (-3.2, -5.5, 3.4), (5.5, 1.8), 1100, (0.95, 0.97, 1.0)),
        ("TopStrip",  "AREA", (0.0,  0.2, 4.4), (1.8, 6.0),  700, (1.0, 1.0, 1.0)),
    ]
    for lname, ltype, loc, sz, energy, col_rgb in lights:
        ld = bpy.data.lights.new(lname, type=ltype)
        ld.energy = energy
        ld.color = col_rgb
        ld.shape = "RECTANGLE"
        ld.size = sz[0]
        ld.size_y = sz[1]
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        direction = Vector((0, 0, 0.72)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        col_studio.objects.link(lo)


def render_cam(cam_obj, loc, target, filepath, lens=50.0, ortho_scale=None):
    cam_obj.location = loc
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if ortho_scale is not None:
        cam_obj.data.type = "ORTHO"
        cam_obj.data.ortho_scale = ortho_scale
    else:
        cam_obj.data.type = "PERSP"
        cam_obj.data.lens = lens
    bpy.context.scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)


def main():
    os.makedirs(S.RENDER_DIR, exist_ok=True)
    clear_scene()
    col_rig = get_or_create_collection("10_Rig_Controls")
    col_studio = get_or_create_collection("99_Studio_Setup")
    root = make_empty("VW_Passat_B5_GP_Root", (0, 0, 0), col=col_rig, size=0.25)

    pivots = build_body_and_closures(root)
    build_exterior_details(root)
    build_wheels_and_brakes(root)

    setup_studio(col_studio)
    cam_d = bpy.data.cameras.new("VerifyCam")
    cam_o = bpy.data.objects.new("VerifyCam", cam_d)
    col_studio.objects.link(cam_o)
    bpy.context.scene.camera = cam_o

    # 1. Перед 3/4 (закрытый, полностью в кадре!)
    render_cam(cam_o, (-4.1, 4.9, 1.55), (0.0, 0.05, 0.68),
               os.path.join(S.RENDER_DIR, "step2_front34.png"), lens=50)
    # 2. Зад 3/4 (закрытый, полностью в кадре!)
    render_cam(cam_o, (-4.0, -4.9, 1.55), (0.0, -0.10, 0.68),
               os.path.join(S.RENDER_DIR, "step2_rear34.png"), lens=50)
    # 3. Чистый вид сбоку (ортография)
    render_cam(cam_o, (-6.5, 0.0, 0.72), (0.0, 0.0, 0.72),
               os.path.join(S.RENDER_DIR, "step2_side_ortho.png"), ortho_scale=5.4)
    # 4. Все 6 элементов открыты (правильные знаки поворота капота +X и багажника -X!)
    pivots["Door_FL"].rotation_euler.z = -math.radians(58)
    pivots["Door_FR"].rotation_euler.z =  math.radians(58)
    pivots["Door_RL"].rotation_euler.z = -math.radians(52)
    pivots["Door_RR"].rotation_euler.z =  math.radians(52)
    pivots["Hood"].rotation_euler.x    =  math.radians(50)
    pivots["Trunk"].rotation_euler.x   = -math.radians(72)
    render_cam(cam_o, (-4.6, 4.6, 2.25), (0.0, 0.0, 0.75),
               os.path.join(S.RENDER_DIR, "step2_open6.png"), lens=45)
    print("[verify] Step 2 renders complete!")


if __name__ == "__main__":
    main()
