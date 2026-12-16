#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Студийная QA-съёмка обновлённых щитков приборов и бамперов Passat B5.5 (3BG).
Сохраняет два листа:
  - .../scratch/qa_passat_tuning/dashboards.jpg
  - .../scratch/qa_passat_tuning/bumpers.jpg
Запускать: drivesim-run blender -- blender --background --python render_qa_sheets.py -- [dash] [bumpers]
"""
import math, os, sys
import bpy
from mathutils import Vector, Euler

_SITE = "/home/user/.local/lib/python3.13/site-packages"
if _SITE not in sys.path:
    sys.path.append(_SITE)
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
CLUSTERS_DIR = "/home/user/Documents/driving-simulator.cpp/web/game_assets/clusters"
BUMPERS_DIR = "/home/user/Documents/driving-simulator.cpp/web/game_assets/bumpers"
OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_passat_tuning"
TMP_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_passat_tuning/panels"
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ROOT_OFFSET_Y = 0.013150781393051147
CLUSTER_SHIFT_O = 0.015


def _font(sz):
    return ImageFont.truetype(FONT_BOLD, sz) if os.path.exists(FONT_BOLD) else ImageFont.load_default()


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_studio(bg_top=(0.56, 0.61, 0.68), bg_bot=(0.14, 0.16, 0.19), bg_strength=0.9, exposure=0.15):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 32
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    vt_items = [e.identifier for e in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    if "AgX" in vt_items:
        scene.view_settings.view_transform = "AgX"
        look_items = [e.identifier for e in scene.view_settings.bl_rna.properties["look"].enum_items]
        for pref in ("AgX - Medium High Contrast", "AgX - Punchy", "AgX - Base Contrast"):
            if pref in look_items:
                scene.view_settings.look = pref
                break
    else:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = exposure
    world = bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*bg_bot, 1.0)
    ramp.color_ramp.elements[-1].position = 0.85
    ramp.color_ramp.elements[-1].color = (*bg_top, 1.0)
    bg.inputs["Strength"].default_value = bg_strength
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    cam_d = bpy.data.cameras.new("QACam")
    cam_o = bpy.data.objects.new("QACam", cam_d)
    cam_d.clip_start = 0.01
    cam_d.clip_end = 100.0
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    return scene, cam_o


def add_area_light(name, loc, target, energy, sx, sy, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(lo)
    return lo


def add_floor(z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0, 0, z))
    fl = bpy.context.active_object
    fl.name = "QA_Floor"
    mat = bpy.data.materials.new("QA_Floor_Mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.195, 0.22, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.10
    bsdf.inputs["Roughness"].default_value = 0.34
    fl.data.materials.append(mat)
    return fl


def render_cam(cam_o, loc, target, filepath, w, h, lens=65.0):
    cam_o.location = Vector(loc)
    cam_o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam_o.data.type = "PERSP"
    cam_o.data.lens = lens
    bpy.context.scene.render.resolution_x = w
    bpy.context.scene.render.resolution_y = h
    bpy.context.scene.render.resolution_percentage = 100
    bpy.context.scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)


def assemble_sheet(panels, labels, out_path, cols=2, panel_w=960, panel_h=540):
    rows = (len(panels) + cols - 1) // cols
    pad = 8
    header_h = 34
    W = cols * panel_w + (cols + 1) * pad
    H = rows * (panel_h + header_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (16, 19, 24))
    dr = ImageDraw.Draw(sheet)
    font = _font(20)
    for idx, (p_file, lbl) in enumerate(zip(panels, labels)):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (panel_w + pad)
        y0 = pad + r * (panel_h + header_h + pad)
        dr.rectangle([x0, y0, x0 + panel_w, y0 + header_h], fill=(26, 32, 42))
        dr.text((x0 + 12, y0 + 6), lbl, fill=(235, 242, 252), font=font)
        im = Image.open(p_file).convert("RGB")
        if im.size != (panel_w, panel_h):
            im = im.resize((panel_w, panel_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0 + header_h))
    sheet.save(out_path, quality=93)
    print(f"[QA-SHEET] {out_path} {sheet.size}")


def remove_objects(objs):
    for o in list(objs):
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass


def holder_to_bl(x, y_gltf, z_gltf):
    return Vector((x, -z_gltf, y_gltf))


def tint_body_paint_qa(rgba=(0.30, 0.39, 0.52, 1.0), metallic=0.72, roughness=0.20):
    for m in bpy.data.materials:
        if m.name == "body_paint" or m.name.startswith("body_paint"):
            if m.use_nodes and m.node_tree:
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if bsdf:
                    bsdf.inputs["Base Color"].default_value = rgba
                    bsdf.inputs["Metallic"].default_value = metallic
                    bsdf.inputs["Roughness"].default_value = roughness
    bpy.context.view_layer.update()


def compose_dash_sheet(wide_panels, grid_panels, out_path, grid_panel_w=960, grid_panel_h=480):
    """Собирает лист дашбордов: широкие панели (1920px) + сетка 2x2."""
    pad = 8
    header_h = 34
    W = 2 * grid_panel_w + 3 * pad
    # compute height
    y = pad
    for _ in wide_panels:
        y += 400 + header_h + pad
    rows = (len(grid_panels) + 1) // 2
    y += rows * (grid_panel_h + header_h + pad)
    sheet = Image.new("RGB", (W, max(y, 400)), (16, 19, 24))
    dr = ImageDraw.Draw(sheet)
    font = _font(20)
    cy = pad
    for path, lbl in wide_panels:
        im = Image.open(path).convert("RGB")
        ph = 400
        x0 = pad
        dr.rectangle([x0, cy, x0 + 2 * grid_panel_w + pad, cy + header_h], fill=(26, 32, 42))
        dr.text((x0 + 12, cy + 6), lbl, fill=(235, 242, 252), font=font)
        im = im.resize((2 * grid_panel_w + pad, ph), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, cy + header_h))
        cy += header_h + ph + pad
    for idx, (path, lbl) in enumerate(grid_panels):
        r = idx // 2
        c = idx % 2
        x0 = pad + c * (grid_panel_w + pad)
        y0 = cy + r * (grid_panel_h + header_h + pad)
        dr.rectangle([x0, y0, x0 + grid_panel_w, y0 + header_h], fill=(26, 32, 42))
        dr.text((x0 + 12, y0 + 6), lbl, fill=(235, 242, 252), font=font)
        im = Image.open(path).convert("RGB")
        if im.size != (grid_panel_w, grid_panel_h):
            im = im.resize((grid_panel_w, grid_panel_h), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0 + header_h))
    sheet.save(out_path, quality=93)
    print(f"[QA-SHEET] {out_path} {sheet.size}")


def render_dashboards():
    print("[QA] Rendering dashboards sheet...")
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.34, 0.40, 0.50), bg_bot=(0.07, 0.09, 0.13), bg_strength=0.72, exposure=0.06)
    cluster_bl = holder_to_bl(-0.360, 0.83904 + ROOT_OFFSET_Y, -0.57430)
    out_dir = Vector((0.0, -0.98384, 0.17903)).normalized()
    up_dir = Vector((0.0, 0.17903, 0.98384)).normalized()
    right_dir = Vector((1.0, 0.0, 0.0))

    def place_lights(center):
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(o, do_unlink=True)
        for nm, loc, en, sx, sy, col in [
            ("D_Key", center + right_dir * 0.28 + out_dir * 0.55 + up_dir * 0.32, 18.0, 0.50, 0.34, (1, 0.98, 0.95)),
            ("D_Fill", center - right_dir * 0.34 + out_dir * 0.48 + up_dir * 0.16, 10.0, 0.55, 0.38, (0.85, 0.92, 1.0)),
            ("D_Top", center + out_dir * 0.24 + up_dir * 0.52, 9.0, 0.58, 0.22, (0.95, 0.97, 1.0)),
            ("D_Low", center + out_dir * 0.46 - up_dir * 0.32, 5.0, 0.50, 0.20, (0.92, 0.95, 1.0)),
        ]:
            add_area_light(nm, loc, center, en, sx, sy, col)

    def render_cluster_panel(fn, out_name, target_u, cam_rel, lens, ndeg, w=960, h=480, target_v=0.0):
        fpath = os.path.join(CLUSTERS_DIR, fn)
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=fpath)
        added = [o for o in bpy.data.objects if o not in before]
        for nm, deg in ndeg.items():
            nd = bpy.data.objects.get(nm)
            if nd is not None:
                nd.rotation_mode = "XYZ"
                nd.rotation_euler = Euler((0.0, math.radians(deg), 0.0), "XYZ")
        bpy.context.view_layer.update()
        base = cluster_bl + out_dir * CLUSTER_SHIFT_O
        # target_u: локальная координата по X_bl (right_dir) относительно Cluster_Root
        tgt = base + right_dir * target_u + up_dir * target_v
        cam_pos = tgt + cam_rel[0] * right_dir + cam_rel[1] * out_dir + cam_rel[2] * up_dir
        place_lights(tgt)
        pfile = os.path.join(TMP_DIR, out_name)
        render_cam(cam_o, cam_pos, tgt, pfile, w, h, lens=lens)
        remove_objects(added)
        return pfile

    nd_stock = {"Needle_RPM": -52.0, "Needle_Speed": -48.0, "Needle_Temp": -28.0, "Needle_Fuel": -18.0}
    nd_sport = {"Needle_RPM": -68.0, "Needle_Speed": -55.0, "Needle_Temp": -35.0, "Needle_Fuel": -30.0}
    nd_dig = {"Needle_RPM": -45.0, "Needle_Speed": -50.0}
    nd_mot = {"Needle_RPM": -62.0, "Needle_Speed": -48.0, "Needle_Temp": -22.0, "Needle_Fuel": -20.0}

    # wide full-dashboard views (target_u=0.36 covers cowling + center/left/right vents)
    wide = []
    p = render_cluster_panel("passat3bg_stock.glb", "dash_stock_wide.png", 0.36,
                             (0.0, 1.65, 0.02), 34.0, nd_stock, w=1920, h=400, target_v=-0.035)
    wide.append((p, "1. Stock VW Passat B5.5 (3BG) Highline Full Dashboard — Cowling, 3 Air Vents, Chrome Cluster & Column Shroud"))
    p = render_cluster_panel("passat3bg_digital_cockpit.glb", "dash_digital_wide.png", 0.36,
                             (0.0, 1.65, 0.02), 34.0, nd_dig, w=1920, h=400, target_v=-0.035)
    wide.append((p, "2. Virtual Digital Cockpit OLED Full Dashboard — Widescreen 1024x272, 16 ShiftLEDs, Cowling, Vents & Shroud"))

    grid = []
    grid.append((render_cluster_panel("passat3bg_stock.glb", "dash_stock_macro.png", 0.0,
                                      (0.012, 0.57, 0.008), 60.0, nd_stock, w=960, h=480),
                 "Stock Highline Cluster Macro — Cobalt/Red Dials, Chrome Rings, Dome Glass, MFA & Red Needles"))
    grid.append((render_cluster_panel("passat3bg_sport_r36.glb", "dash_sport_macro.png", 0.0,
                                      (0.012, 0.57, 0.008), 60.0, nd_sport, w=960, h=480),
                 "Tuning Sport / R36 Cluster — Carbon Bezel, White Dials, R-Blue Needles, Dome Glass & MFA"))
    grid.append((render_cluster_panel("passat3bg_digital_cockpit.glb", "dash_digital_macro.png", 0.0,
                                      (0.012, 0.57, 0.008), 62.0, nd_dig, w=960, h=480),
                 "Virtual Digital Cockpit Macro — OLED Screen, Carbon/Dark-Chrome Bezel, ShiftLED Bar & Cyan Needles"))
    grid.append((render_cluster_panel("passat3bg_motorsport_race.glb", "dash_motorsport_macro.png", 0.0,
                                      (0.012, 0.57, 0.008), 60.0, nd_mot, w=960, h=480),
                 "Motorsport Carbon Triple-Pod Cluster — Central 9000 RPM Tach, Billet Bolts, LCD & Yellow Needles"))
    grid.append((render_cluster_panel("passat3bg_stock.glb", "dash_detail_vent.png", 0.36,
                                      (-0.01, 0.55, 0.04), 46.0, nd_stock, w=960, h=480, target_v=-0.040),
                 "Cabin Detail: Sculpted Soft-Touch Cowling Brow & Dual Center Air Vent (Louvres, Chrome Ring, Red LED)"))
    grid.append((render_cluster_panel("passat3bg_stock.glb", "dash_detail_shroud.png", 0.02,
                                      (-0.03, 0.56, 0.05), 38.0, nd_stock, w=960, h=480, target_v=-0.102),
                 "Cabin Detail: Sculpted Steering Column Shroud (Superellipse Shell, Seam & Collar) & Lower Cowl"))

    out_sheet = os.path.join(OUT_DIR, "dashboards.jpg")
    compose_dash_sheet(wide, grid, out_sheet)
    return out_sheet


def render_bumpers():
    print("[QA] Rendering bumpers sheet...")
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.58, 0.63, 0.70), bg_bot=(0.16, 0.18, 0.22), bg_strength=0.80, exposure=-0.15)
    add_floor(0.0)
    # 4 фронтальных + 4 задних в одной сетке 4x2 (front row, rear row)
    files = [
        ("passat3bg_stock_front.glb", "1F. Stock Highline Front — Rub Strip, Slat Grille, Fog Lamps, PDC x4, Tow Cover", True),
        ("passat3bg_sport_rline_front.glb", "2F. Sport R-Line Front — Honeycomb Mesh Grilles, Chin Lip, LED DRL, PDC x4", True),
        ("passat3bg_gt_aero_front.glb", "3F. GT / Street Aero Front — 3D FMIC + Carbon Splitter + Tie Rods + PDC x4", True),
        ("passat3bg_drift_bash_front.glb", "4F. Drift / Widebody Front — Oil-Cooler Duct, Tow Strap, QR Tabs, PDC x4", True),
        ("passat3bg_stock_rear.glb", "1R. Stock Highline Rear — Chrome Bar, Rub Strip, Twin Exhaust Recess, PDC x4", False),
        ("passat3bg_sport_rline_rear.glb", "2R. Sport R-Line Rear — Gloss Diffuser, Twin-Dual W8 Exhaust Cutouts, PDC x4", False),
        ("passat3bg_gt_aero_rear.glb", "3R. GT / Street Aero Rear — Multi-Fin Carbon Diffuser + Louvers + PDC x4", False),
        ("passat3bg_drift_bash_rear.glb", "4R. Drift / Widebody Rear — Cutaway + Tubular Bash Bar + Diffuser Fins, PDC x4", False),
    ]
    panels, labels = [], []
    for idx, (fn, lbl, is_front) in enumerate(files):
        # reset lights per side
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(o, do_unlink=True)
        if is_front:
            add_area_light("B_Key", (2.2, 3.6, 2.3), (0.0, 2.15, 0.40), 150.0, 2.4, 1.5, (1.0, 0.98, 0.94))
            add_area_light("B_Fill", (-2.4, 3.5, 1.9), (0.0, 2.15, 0.40), 90.0, 2.2, 1.4, (0.88, 0.94, 1.0))
            add_area_light("B_Top", (0.0, 2.2, 2.8), (0.0, 2.2, 0.35), 75.0, 2.8, 1.1, (1.0, 1.0, 1.0))
            add_area_light("B_Low", (1.2, 3.2, 0.25), (0.0, 2.25, 0.26), 35.0, 1.8, 0.4, (1.0, 0.99, 0.96))
            cam_loc = (1.62, 3.42, 0.96); cam_tgt = (0.0, 2.18, 0.41); lens = 52.0
        else:
            add_area_light("B_Key", (-2.2, -3.6, 2.3), (0.0, -2.15, 0.40), 150.0, 2.4, 1.5, (1.0, 0.98, 0.94))
            add_area_light("B_Fill", (2.4, -3.5, 1.9), (0.0, -2.15, 0.40), 90.0, 2.2, 1.4, (0.88, 0.94, 1.0))
            add_area_light("B_Top", (0.0, -2.2, 2.8), (0.0, -2.2, 0.35), 75.0, 2.8, 1.1, (1.0, 1.0, 1.0))
            add_area_light("B_Low", (-1.2, -3.2, 0.25), (0.0, -2.25, 0.26), 35.0, 1.8, 0.4, (1.0, 0.99, 0.96))
            cam_loc = (-1.58, -3.42, 0.98); cam_tgt = (0.0, -2.18, 0.41); lens = 52.0
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(BUMPERS_DIR, fn))
        added = [o for o in bpy.data.objects if o not in before]
        tint_body_paint_qa()
        pfile = os.path.join(TMP_DIR, f"bumper_{idx}.png")
        render_cam(cam_o, cam_loc, cam_tgt, pfile, 960, 540, lens=lens)
        panels.append(pfile); labels.append(lbl)
        remove_objects(added)
    # --- Макро-панели PDC / молдинги / решётки / выхлоп ---
    for macro_name, fn, cam_loc, cam_tgt, lens, lbl in [
        ("bumper_macro_front.png", "passat3bg_stock_front.glb", (0.55, 3.22, 0.60), (0.38, 2.35, 0.36), 62.0,
         "Macro: Stock Front PDC Rings x4, Fog Lamp, Slatted Lower Grille & Highline Rub Strip"),
        ("bumper_macro_rear.png", "passat3bg_stock_rear.glb", (-0.52, -3.30, 0.66), (-0.38, -2.35, 0.40), 58.0,
         "Macro: Stock Rear PDC Rings x4, Chrome Strip, Valance & Twin Exhaust Recess"),
    ]:
        for o in [o for o in bpy.data.objects if o.type == "LIGHT"]:
            bpy.data.objects.remove(o, do_unlink=True)
        add_area_light("M_Key", (1.6, 3.4 if "front" in macro_name else -3.4, 1.6),
                       (0.0, 2.25 if "front" in macro_name else -2.25, 0.38), 130.0, 2.2, 1.4, (1, 0.98, 0.95))
        add_area_light("M_Fill", (-1.4, 3.0 if "front" in macro_name else -3.0, 1.2),
                       (0.0, 2.25 if "front" in macro_name else -2.25, 0.38), 80.0, 2.0, 1.2, (0.86, 0.94, 1.0))
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(BUMPERS_DIR, fn))
        added = [o for o in bpy.data.objects if o not in before]
        tint_body_paint_qa()
        pfile = os.path.join(TMP_DIR, macro_name)
        render_cam(cam_o, cam_loc, cam_tgt, pfile, 960, 540, lens=lens)
        panels.append(pfile); labels.append(lbl)
        remove_objects(added)

    out_sheet = os.path.join(OUT_DIR, "bumpers.jpg")
    assemble_sheet(panels, labels, out_sheet, cols=2, panel_w=960, panel_h=540)
    return out_sheet


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sel = set(args) if args else {"dash", "bumpers"}
    if "dash" in sel:
        render_dashboards()
    if "bumpers" in sel:
        render_bumpers()
    print("=== QA PASSAT TUNING COMPLETE ===")


if __name__ == "__main__":
    main()
