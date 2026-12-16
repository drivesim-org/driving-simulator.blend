# -*- coding: utf-8 -*-
"""
Headless EEVEE (16 samples) рендер 4 контрольных ракурсов (2 салона + 2 экстерьера)
для VW Golf IV Variant, VW Bora 1J2 и VW Polo III 6N2.
Одинаковые камеры, освещение и цветокоррекция для честного сравнения BEFORE | AFTER.
"""
import argparse
import math
import os
import sys
import bpy
from mathutils import Vector

# (id, cam_pos, target, lens_mm, mode)
CAR_VIEWS = {
    "golf4v": [
        ("int_driver",  (-0.34, -0.14, 1.13), (-0.12,  0.60, 0.80), 15.8, "interior"),
        ("int_console", (-0.06, -0.14, 0.96), ( 0.04,  0.46, 0.56), 17.5, "interior"),
        ("ext_front34", (-3.45,  3.75, 1.32), ( 0.00,  0.04, 0.66), 34.0, "exterior"),
        ("ext_rear34",  ( 3.45, -3.80, 1.36), ( 0.00, -0.06, 0.68), 34.0, "exterior"),
    ],
    "bora": [
        ("int_driver",  (-0.34, -0.14, 1.13), (-0.12,  0.60, 0.80), 15.8, "interior"),
        ("int_console", (-0.06, -0.14, 0.96), ( 0.04,  0.46, 0.56), 17.5, "interior"),
        ("ext_front34", (-3.45,  3.75, 1.32), ( 0.00,  0.04, 0.66), 34.0, "exterior"),
        ("ext_rear34",  ( 3.45, -3.80, 1.36), ( 0.00, -0.06, 0.68), 34.0, "exterior"),
    ],
    "polo3": [
        ("int_driver",  (-0.315, -0.26, 1.09), (-0.10,  0.42, 0.76), 15.8, "interior"),
        ("int_console", (-0.05,  -0.26, 0.92), ( 0.04,  0.28, 0.54), 17.5, "interior"),
        ("ext_front34", (-3.00,   3.22, 1.24), ( 0.00,  0.02, 0.64), 34.0, "exterior"),
        ("ext_rear34",  ( 3.00,  -3.26, 1.28), ( 0.00, -0.04, 0.66), 34.0, "exterior"),
    ],
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--car", required=True, choices=list(CAR_VIEWS.keys()))
    p.add_argument("--input", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--prefix", default="before")
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--width", type=int, default=480)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--views", default="")
    return p.parse_args(argv)


def clear_rig():
    for obj in list(bpy.data.objects):
        if obj.type in ("CAMERA", "LIGHT") or obj.name.startswith("AuditStudio_"):
            bpy.data.objects.remove(obj, do_unlink=True)


def setup_render_base(samples, w, h):
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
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
        scene.eevee.use_raytracing = False

    scene.render.resolution_x = w
    scene.render.resolution_y = h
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


def setup_interior_lighting():
    clear_rig()
    scene = bpy.context.scene
    scene.view_settings.exposure = -0.25

    if not scene.world:
        scene.world = bpy.data.worlds.new("AuditWorld")
    nt = scene.world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.50, 0.58, 0.70, 1.0)
    bg.inputs["Strength"].default_value = 0.75
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_d = bpy.data.lights.new("AuditStudio_Sun", type="SUN")
    sun_d.energy = 2.6
    sun_d.color = (1.0, 0.96, 0.90)
    sun_d.angle = math.radians(12.0)
    sun_o = bpy.data.objects.new("AuditStudio_Sun", sun_d)
    sun_o.rotation_euler = (math.radians(48), math.radians(-26), math.radians(145))
    scene.collection.objects.link(sun_o)

    sun2_d = bpy.data.lights.new("AuditStudio_SkyFill", type="SUN")
    sun2_d.energy = 0.85
    sun2_d.color = (0.85, 0.92, 1.0)
    sun2_d.angle = math.radians(25.0)
    if hasattr(sun2_d, "use_shadow"):
        sun2_d.use_shadow = False
    sun2_o = bpy.data.objects.new("AuditStudio_SkyFill", sun2_d)
    sun2_o.rotation_euler = (math.radians(65), math.radians(25), math.radians(-35))
    scene.collection.objects.link(sun2_o)

    fills = [
        ("AuditStudio_FillCabin",   ( 0.08,  0.02, 1.12), 7.5, 0.42, (1.00, 0.97, 0.93), True),
        ("AuditStudio_FillFootL",   (-0.32,  0.38, 0.54), 5.0, 0.28, (0.96, 0.98, 1.00), False),
        ("AuditStudio_FillConsole", ( 0.14,  0.14, 0.76), 5.0, 0.32, (1.00, 0.98, 0.95), False),
        ("AuditStudio_FillRear",    ( 0.00, -0.75, 1.10), 6.0, 0.45, (0.98, 0.97, 0.95), False),
    ]
    for name, loc, energy, radius, col, cast_sh in fills:
        ld = bpy.data.lights.new(name, type="POINT")
        ld.energy = energy
        ld.color = col
        ld.shadow_soft_size = radius
        if hasattr(ld, "use_shadow"):
            ld.use_shadow = cast_sh
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        scene.collection.objects.link(lo)


def setup_exterior_lighting():
    clear_rig()
    scene = bpy.context.scene
    scene.view_settings.exposure = -0.55

    if not scene.world:
        scene.world = bpy.data.worlds.new("AuditWorld")
    nt = scene.world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.12, 0.14, 0.18, 1.0)
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = (0.44, 0.49, 0.56, 1.0)
    e2 = ramp.color_ramp.elements.new(0.90)
    e2.color = (0.74, 0.79, 0.86, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.88
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    bpy.ops.mesh.primitive_plane_add(size=36.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "AuditStudio_Floor"
    fmat = bpy.data.materials.new("AuditStudio_FloorMat")
    fmat.use_backface_culling = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.18, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.36
    floor.data.materials.append(fmat)

    def add_area(name, loc, tgt, energy, sx, sy, col=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    add_area("AuditStudio_Top",    ( 0.0,  0.1, 4.8), (0.0,  0.0, 0.7), 210, 4.4, 5.4, (0.98, 0.99, 1.00))
    add_area("AuditStudio_KeyFL",  (-3.8,  3.4, 2.2), (0.0,  0.1, 0.6), 310, 3.2, 2.2, (1.00, 0.98, 0.95))
    add_area("AuditStudio_FillFR", ( 4.0,  2.6, 2.0), (0.0,  0.1, 0.6), 190, 3.0, 2.0, (0.92, 0.96, 1.00))
    add_area("AuditStudio_RimRR",  ( 3.2, -4.2, 2.2), (0.0, -0.2, 0.7), 260, 3.6, 1.8, (0.98, 0.98, 1.00))
    add_area("AuditStudio_FillRL", (-3.4, -3.8, 1.9), (0.0, -0.2, 0.6), 180, 3.2, 1.8, (0.95, 0.97, 1.00))


def aim_camera(cam_obj, pos, target, lens_mm):
    cam_obj.location = Vector(pos)
    cam_obj.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    cam_obj.data.sensor_fit = "HORIZONTAL"
    cam_obj.data.sensor_width = 36.0
    cam_obj.data.lens = lens_mm
    cam_obj.data.clip_start = 0.02
    cam_obj.data.clip_end = 80.0


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if args.input.endswith(".blend"):
        bpy.ops.wm.open_mainfile(filepath=args.input)
    else:
        bpy.ops.import_scene.gltf(filepath=args.input)

    setup_render_base(args.samples, args.width, args.height)
    subset = set(v.strip() for v in args.views.split(",") if v.strip()) if args.views else None

    cur_mode = None
    cam_obj = None
    for vid, pos, target, lens, mode in CAR_VIEWS[args.car]:
        if subset and vid not in subset:
            continue
        if mode != cur_mode:
            if mode == "interior":
                setup_interior_lighting()
            else:
                setup_exterior_lighting()
            cur_mode = mode
            cam_d = bpy.data.cameras.new("AuditCam")
            cam_obj = bpy.data.objects.new("AuditCam", cam_d)
            bpy.context.scene.collection.objects.link(cam_obj)
            bpy.context.scene.camera = cam_obj
        aim_camera(cam_obj, pos, target, lens)
        out_path = os.path.join(args.out_dir, f"{args.prefix}_{args.car}_{vid}.png")
        bpy.context.scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"Rendered {out_path}")


if __name__ == "__main__":
    main()
