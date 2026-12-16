#!/usr/bin/env python3
"""
Studio-grade 6-view and ultra-close-up QA contact-sheet renderer for BMW E39 / E39 M5 GLBs.
Imports the exact deployed GLB and renders under neutral automotive showroom studio lighting
(dark neutral sweep floor + softbox overhead + key/rim strips so white, blue, and red cars all read crisply).

Usage (via quiet_run.py blender):
  python3 .../quiet_run.py blender audit_render_e39_qa.py -- --glb <path.glb> --out <sheet.png> [--mode 6views|m5_detail] [--panel 0]
"""

import argparse
import math
import os
import shutil
import subprocess
import sys

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--glb", required=True, help="Input GLB path to import and render")
    p.add_argument("--out", required=True, help="Output contact sheet PNG path")
    p.add_argument("--mode", default="6views", choices=["6views", "m5_detail"])
    p.add_argument("--panel", type=int, default=-1, help="Optional single panel index to render")
    p.add_argument("--res", type=int, default=1100, help="Per-panel render width")
    p.add_argument("--paint_hex", default="", help="Optional override paint color hex e.g. 1E4D8C or B51E24")
    p.add_argument("--lamps_on", action="store_true", help="Night/dusk lamp glow comparison mode")
    p.add_argument("--label", default="", help="Optional label prefix for sheet banners")
    p.add_argument("--fast", action="store_true", help="Fast draft render (lower samples, no raytracing)")
    p.add_argument("--samples", type=int, default=0, help="Override EEVEE samples")
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb(path):
    bpy.ops.import_scene.gltf(filepath=path)
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    root = bpy.data.objects.get("BMW_E39_Touring_Root")
    if root is None:
        roots = [o for o in bpy.data.objects if o.parent is None]
        root = roots[0] if roots else None
    deps = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(deps)
        for c in eo.bound_box:
            p = eo.matrix_world @ Vector(c)
            mn.x = min(mn.x, p.x); mn.y = min(mn.y, p.y); mn.z = min(mn.z, p.z)
            mx.x = max(mx.x, p.x); mx.y = max(mx.y, p.y); mx.z = max(mx.z, p.z)
    print(f"[QA-IMPORT] {os.path.basename(path)} | root={root.name if root else None}")
    print(f"[QA-IMPORT] BBox min=({mn.x:.3f}, {mn.y:.3f}, {mn.z:.3f}) max=({mx.x:.3f}, {mx.y:.3f}, {mx.z:.3f})")
    print(f"[QA-IMPORT] Dims L(Y)={mx.y-mn.y:.3f} W(X)={mx.x-mn.x:.3f} H(Z)={mx.z-mn.z:.3f}")
    return root, mn, mx


def apply_optional_paint_and_lamps(paint_hex_str, lamps_on):
    if paint_hex_str:
        h = int(paint_hex_str, 16)
        sr, sg, sb = ((h >> 16) & 255) / 255.0, ((h >> 8) & 255) / 255.0, (h & 255) / 255.0
        def to_lin(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        lr, lg, lb = to_lin(sr), to_lin(sg), to_lin(sb)
        for m in bpy.data.materials:
            if m.name.lower() in ("paint", "bodypaint", "carpaint"):
                bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
                if bsdf:
                    bsdf.inputs["Base Color"].default_value = (lr, lg, lb, 1.0)
                    bsdf.inputs["Roughness"].default_value = 0.14
                    bsdf.inputs["Metallic"].default_value = 0.25
                    if "Coat Weight" in bsdf.inputs:
                        bsdf.inputs["Coat Weight"].default_value = 1.0
                        bsdf.inputs["Coat Roughness"].default_value = 0.02
                    print(f"[QA-PAINT] Overrode material '{m.name}' to #{paint_hex_str}")
    if lamps_on:
        for m in bpy.data.materials:
            lo = m.name.lower()
            bsdf = m.node_tree.nodes.get("Principled BSDF") if m.node_tree else None
            if not bsdf:
                continue
            if any(k in lo for k in ("xenon_lens", "angel_eyes_glow", "projector_lens", "headlight_lens", "headlight_bulb", "headlight_crystal")):
                bsdf.inputs["Emission Strength"].default_value = 3.2
            elif any(k in lo for k in ("celis_led_red", "taillight_red", "taillight_reflector_red")):
                bsdf.inputs["Emission Strength"].default_value = 2.2


def setup_studio(lamps_on=False, fast=False, samples=0):
    scene = bpy.context.scene
    engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if cand in engines:
            scene.render.engine = cand
            break
    print(f"[QA-STUDIO] Engine: {scene.render.engine}")
    try:
        scene.eevee.taa_render_samples = samples if samples > 0 else (8 if fast else 32)
    except Exception:
        pass
    try:
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = (not fast)
    except Exception:
        pass
    try:
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
    except Exception:
        pass

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.look = "None"
        except Exception:
            pass
    scene.view_settings.exposure = 0.0 if not lamps_on else 0.2

    # Dark-to-mid neutral studio cyclorama world for crisp contrast on both Alpinweiss and dark paint
    world = bpy.data.worlds.new("QA_StudioWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.050, 0.060, 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (0.16, 0.18, 0.21, 1.0)
    e2 = ramp.color_ramp.elements.new(0.88)
    e2.color = (0.36, 0.40, 0.46, 1.0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.75 if not lamps_on else 0.18
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Neutral dark-grey studio sweep floor (reflects nicely, never blows out white cars)
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.active_object
    floor.name = "QA_StudioFloor"
    fm = bpy.data.materials.new("QA_FloorMat")
    bsdf = fm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.085, 0.092, 0.105, 1.0) if not lamps_on else (0.032, 0.036, 0.045, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.22 if not lamps_on else 0.14
    bsdf.inputs["Metallic"].default_value = 0.0
    floor.data.materials.append(fm)

    col_lights = bpy.data.collections.new("QA_StudioLights")
    scene.collection.children.link(col_lights)

    def add_area(name, loc, tgt, energy, sx, sy, rgb=(1, 1, 1)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.color = rgb
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        col_lights.objects.link(lo)
        return lo

    mult = 1.0 if not lamps_on else 0.42
    # Controlled automotive showroom lighting: strong overhead softbox + balanced 3/4 rim/key strips
    add_area("QA_OverheadStrip", ( 0.0,  0.0, 4.8), (0.0,  0.0, 0.6), 165 * mult, 2.6, 6.2, (0.99, 0.995, 1.00))
    add_area("QA_KeyFrontL",     (-4.2,  3.8, 2.3), (0.0,  0.2, 0.6), 240 * mult, 3.2, 1.8, (1.00, 0.99, 0.97))
    add_area("QA_FillFrontR",    ( 4.5,  3.2, 2.1), (0.0,  0.2, 0.6), 145 * mult, 3.4, 1.8, (0.95, 0.97, 1.00))
    add_area("QA_KeyRearR",      ( 4.2, -3.9, 2.3), (0.0, -0.2, 0.6), 220 * mult, 3.2, 1.8, (0.98, 0.99, 1.00))
    add_area("QA_FillRearL",     (-4.4, -3.2, 2.1), (0.0, -0.2, 0.6), 145 * mult, 3.4, 1.8, (0.95, 0.97, 1.00))
    # Side fill strips so wheel wells, clearcoat curves, spokes & brake discs read cleanly at 0.5 m
    add_area("QA_SideStripL",    (-5.0,  0.0, 1.2), (0.0,  0.0, 0.5), 120 * mult, 4.2, 1.2, (0.98, 0.99, 1.00))
    add_area("QA_SideStripR",    ( 5.0,  0.0, 1.2), (0.0,  0.0, 0.5), 120 * mult, 4.2, 1.2, (0.98, 0.99, 1.00))
    # Low kicker fills for low-angle bumper / intake / brake / rim detail
    add_area("QA_LowFront",      ( 0.0,  4.8, 0.35), (0.0,  2.1, 0.42), 75 * mult, 2.2, 0.8, (1.0, 1.0, 1.0))
    add_area("QA_LowRear",       ( 0.0, -4.8, 0.35), (0.0, -2.1, 0.42), 75 * mult, 2.2, 0.8, (1.0, 1.0, 1.0))
    add_area("QA_LowWheelL",     (-2.8,  1.4, 0.32), (-0.8,  1.4, 0.32), 80 * mult, 1.8, 0.8, (1.0, 1.0, 1.0))
    add_area("QA_LowWheelR",     ( 2.8,  1.4, 0.32), ( 0.8,  1.4, 0.32), 80 * mult, 1.8, 0.8, (1.0, 1.0, 1.0))

    cd = bpy.data.cameras.new("QA_Cam")
    cd.clip_start = 0.03
    cd.clip_end = 150.0
    cam = bpy.data.objects.new("QA_Cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def get_views(mode):
    # Blender after glTF import: +Y = forward (nose), -Y = rear, -X = car left (driver on LHD), +X = car right, +Z = up.
    if mode == "6views":
        return [
            ("1_Front34_Hero",       (-4.35,  4.40, 1.38), ( 0.00,  0.08, 0.70), 45.0, "PERSP", 5.2),
            ("2_Rear34_Hero",        ( 4.35, -4.50, 1.40), ( 0.00, -0.15, 0.70), 45.0, "PERSP", 5.2),
            ("3_Wheel_Arch_Closeup", (-1.52,  2.02, 0.34), (-0.76,  1.55, 0.32), 58.0, "PERSP", 1.0),
            ("4_Front_Nose_Closeup", (-1.18,  3.30, 0.72), (-0.04,  2.28, 0.59), 52.0, "PERSP", 1.0),
            ("5_Side_Profile",       (-7.60,  0.00, 0.82), ( 0.00,  0.00, 0.74), 72.0, "ORTHO", 5.45),
            ("6_Rear_Celis_Closeup", ( 1.25, -3.35, 0.76), ( 0.00, -2.22, 0.60), 50.0, "PERSP", 1.0),
        ]
    elif mode == "m5_detail":
        return [
            ("1_Wheel_05m_Roundness",(-1.38,  1.68, 0.33), (-0.76,  1.55, 0.33), 70.0, "PERSP", 1.0),
            ("2_AngelEyes_05m_Nose", (-1.02,  3.02, 0.66), (-0.10,  2.28, 0.59), 64.0, "PERSP", 1.0),
            ("3_Rear_QuadExhaust",   ( 0.92, -3.30, 0.40), ( 0.00, -2.22, 0.33), 60.0, "PERSP", 1.0),
            ("4_M5_Mirror_FenderGill",(-1.62, 1.32, 0.96), (-0.84,  0.94, 0.94), 68.0, "PERSP", 1.0),
            ("5_Front34_LowDrama",   (-3.70,  3.55, 0.62), ( 0.00,  0.30, 0.56), 44.0, "PERSP", 1.0),
            ("6_Rear34_LowDrama",    ( 3.75, -3.65, 0.65), ( 0.00, -0.25, 0.56), 44.0, "PERSP", 1.0),
        ]


def render_views(glb_path, out_path, mode, panel_idx, res_w, paint_hex, lamps_on, label, fast=False, samples=0):
    clear_scene()
    root, mn, mx = import_glb(glb_path)
    apply_optional_paint_and_lamps(paint_hex, lamps_on)
    cam = setup_studio(lamps_on, fast=fast, samples=samples)

    scene = bpy.context.scene
    res_h = int(round(res_w * 0.64))
    scene.render.resolution_x = res_w
    scene.render.resolution_y = res_h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    views = get_views(mode)
    if panel_idx >= 0:
        views = [views[panel_idx]]

    out_dir = os.path.dirname(out_path)
    os.makedirs(out_dir, exist_ok=True)
    tmp_files = []
    for idx, (name, loc, tgt, lens, ctype, oscale) in enumerate(views):
        cam.data.type = ctype
        if ctype == "ORTHO":
            cam.data.ortho_scale = oscale
        else:
            cam.data.lens = lens
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        tmp_idx = panel_idx if panel_idx >= 0 else idx
        tmp_png = os.path.join(out_dir, f"_tmp_{mode}_{tmp_idx}.png")
        scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        tmp_files.append((name, tmp_png))
        print(f"[QA-RENDER] Panel {idx}: {name} -> {tmp_png}")

    if panel_idx >= 0:
        try:
            import shutil as _sh
            _sh.copyfile(tmp_files[0][1], out_path)
        except Exception:
            pass
        return

    # Stitch contact sheet via system python3 (which has PIL installed)
    stitch_code = r"""
import os, sys, json
from PIL import Image, ImageDraw
out_path = sys.argv[1]
title = sys.argv[2]
items = json.loads(sys.argv[3])
cols = 3 if len(items) >= 6 else 2
rows = (len(items) + cols - 1) // cols
pw, ph, pad = 860, 550, 10
sheet = Image.new("RGB", (cols * pw + (cols + 1) * pad, rows * ph + (rows + 1) * pad), (18, 20, 24))
draw = ImageDraw.Draw(sheet)
for i, (nm, png) in enumerate(items):
    r, c = divmod(i, cols)
    im = Image.open(png).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
    x = pad + c * (pw + pad)
    y = pad + r * (ph + pad)
    sheet.paste(im, (x, y))
    draw.rectangle([x, y, x + 440, y + 28], fill=(12, 14, 18))
    draw.text((x + 10, y + 7), f"{nm} | {title}", fill=(245, 248, 255))
sheet.save(out_path, "PNG", optimize=True)
print(f"[QA-SHEET-SYS] Saved {out_path} {sheet.size} {os.path.getsize(out_path)} bytes")
"""
    import json
    title = label or os.path.basename(glb_path)
    items_json = json.dumps([(n, p) for n, p in tmp_files])
    res = subprocess.run(["python3", "-c", stitch_code, out_path, title, items_json], check=False)
    if res.returncode == 0:
        for _, tf in tmp_files:
            try:
                os.remove(tf)
            except OSError:
                pass


if __name__ == "__main__":
    args = parse_args()
    render_views(args.glb, args.out, args.mode, args.panel, args.res, args.paint_hex, args.lamps_on, args.label, fast=args.fast, samples=args.samples)
