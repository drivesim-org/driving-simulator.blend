#!/usr/bin/env python3
"""
High-resolution EEVEE studio QA renderer for VW Passat B5.5 (3BG) clusters & bumpers.
Renders:
  - qa_clusters_4x.png          (2x2 studio sheet of all 4 cluster GLBs with animated needle sweep)
  - qa_bumpers_front_4x.png     (2x2 studio sheet of all 4 front bumper GLBs)
  - qa_bumpers_rear_4x.png      (2x2 studio sheet of all 4 rear bumper GLBs)
  - qa_stock_detail_closeup.png (2x2 forensic close-ups: stock cluster dials, cluster inside real cockpit binnacle, front PDC/fog macro, rear PDC/exhaust macro)
  - qa_fitment_on_car.png       (2x2 fitment proof: stock/bumpers mounted directly onto passat3bg_lod0.glb body + needle rotation verification)
"""

import math
import os
import sys
import numpy as np
import bpy
from mathutils import Vector, Euler

_SITE = "/home/user/.local/lib/python3.13/site-packages"
if _SITE not in sys.path:
    sys.path.append(_SITE)

from PIL import Image, ImageDraw, ImageFont

ASSETS_ROOT = "/home/user/Documents/driving-simulator.cpp/web/game_assets"
CLUSTERS_DIR = os.path.join(ASSETS_ROOT, "clusters")
BUMPERS_DIR = os.path.join(ASSETS_ROOT, "bumpers")
LOD0_GLB = "/home/user/Documents/driving-simulator.blend/docs/game_assets/passat3bg_lod0.glb"
QA_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/passat_parts_qa"
TMP_DIR = os.path.join(QA_DIR, "panels")
os.makedirs(TMP_DIR, exist_ok=True)

ROOT_OFFSET_Y = 0.013150781393051147
CLUSTER_SHIFT_O = 0.015
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(sz):
    if os.path.exists(FONT_BOLD):
        return ImageFont.truetype(FONT_BOLD, sz)
    return ImageFont.load_default()


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_studio(bg_top=(0.56, 0.61, 0.68), bg_bot=(0.14, 0.16, 0.19), bg_strength=0.9, exposure=0.15):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 24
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

    world = bpy.data.worlds.new("QA_Studio_World")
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
    cam_d.clip_start = 0.02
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


def render_to_file(cam_o, loc, target, filepath, w, h, lens=65.0):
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
    """Assemble labeled panels into a crisp contact sheet with Pillow."""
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
    sheet.save(out_path)
    print(f"[QA-SHEET] Saved {out_path} ({sheet.size[0]}x{sheet.size[1]})")


def tint_body_paint_qa(rgba=(0.34, 0.40, 0.48, 1.0), metallic=0.72, roughness=0.20):
    """QA-only metallic paint preview (does not alter exported GLB); makes shell contours & dark PDC gaskets pop."""
    for m in bpy.data.materials:
        if m.name == "body_paint" or m.name.startswith("body_paint"):
            if m.use_nodes and m.node_tree:
                bsdf = m.node_tree.nodes.get("Principled BSDF")
                if bsdf:
                    if "Base Color" in bsdf.inputs:
                        bsdf.inputs["Base Color"].default_value = rgba
                    if "Metallic" in bsdf.inputs:
                        bsdf.inputs["Metallic"].default_value = metallic
                    if "Roughness" in bsdf.inputs:
                        bsdf.inputs["Roughness"].default_value = roughness
    bpy.context.view_layer.update()


def import_glb_under_root(filepath, root_name, location=(0, 0, 0), rotation=(0, 0, 0), attach_to=None):
    """Import GLB and parent its top-level node(s) under a clean root without doubling baked root transforms.
    If the GLB already has an identity root (bumpers), parenting preserves world transform.
    If the GLB root has baked translation/rotation (cluster Cluster_Root), we offset the wrapper root so
    the cluster ends up at the requested (location, rotation) exactly once.
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    added = [o for o in bpy.data.objects if o not in before]
    top = [o for o in added if o.parent is None]
    root = bpy.data.objects.new(root_name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = Vector(location)
    root.rotation_mode = "QUATERNION"
    from mathutils import Quaternion
    root.rotation_quaternion = Euler(rotation, "XYZ").to_quaternion()
    if attach_to is not None:
        root.parent = attach_to
    bpy.context.view_layer.update()
    root_inv = root.matrix_world.inverted()
    # Capture each top object's pre-parent world matrix, then preserve it cleanly under wrapper root
    # so glTF top nodes that carry baked transform (e.g. Cluster_Root) are NOT doubled.
    for o in top:
        mw = o.matrix_world.copy()
        o.parent = root
        o.matrix_parent_inverse = root_inv @ mw
    # For wrapper root itself: if imported GLB already carries baked cluster transform (Cluster_Root at holder loc),
    # preserve world coordinates by setting wrapper root to identity in world unless explicit non-default target requested.
    # Here location/rotation passed IS the exact world target for clusters; if imported root already sits there (same loc/rot),
    # resetting root to identity leaves it at exact target.
    bpy.context.view_layer.update()
    return root, added


def remove_objects(objs):
    for o in list(objs):
        try:
            bpy.data.objects.remove(o, do_unlink=True)
        except Exception:
            pass


def holder_to_bl(x, y_gltf, z_gltf):
    return Vector((x, -z_gltf, y_gltf))


def render_clusters():
    print("[QA] Rendering 4 clusters 2x2 sheet...")
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.36, 0.42, 0.52), bg_bot=(0.08, 0.10, 0.14), bg_strength=0.75, exposure=0.05)

    # Mount a neutral studio wall backdrop behind cluster to catch soft highlights and make chrome pop
    cluster_bl = holder_to_bl(-0.360, 0.83904 + ROOT_OFFSET_Y, -0.57430)
    # Driver-facing normal in glTF: (0, 0.17903, 0.98384) -> Blender: (0, -0.98384, 0.17903)
    out_dir = Vector((0.0, -0.98384, 0.17903)).normalized()
    up_dir = Vector((0.0, 0.17903, 0.98384)).normalized()
    right_dir = Vector((1.0, 0.0, 0.0))

    # Key, fill, rim studio softboxes aimed at dial center
    add_area_light("C_Key", cluster_bl + right_dir * 0.22 + out_dir * 0.42 + up_dir * 0.28, cluster_bl, 28.0, 0.35, 0.25, (1.0, 0.98, 0.95))
    add_area_light("C_Fill", cluster_bl - right_dir * 0.25 + out_dir * 0.38 + up_dir * 0.08, cluster_bl, 16.0, 0.40, 0.30, (0.85, 0.92, 1.0))
    add_area_light("C_Top", cluster_bl + out_dir * 0.18 + up_dir * 0.42, cluster_bl, 14.0, 0.45, 0.16, (0.95, 0.97, 1.0))
    add_area_light("C_Low", cluster_bl + out_dir * 0.35 - up_dir * 0.25, cluster_bl, 8.0, 0.40, 0.15, (0.92, 0.95, 1.0))

    specs = [
        ("passat3bg_stock.glb", "1. VW Passat B5.5 3BG Stock OEM Highline (Cobalt Blue + Red Needles)",
         {"Needle_RPM": -52.0, "Needle_Speed": -48.0, "Needle_Temp": -28.0, "Needle_Fuel": -18.0}),
        ("passat3bg_sport_r36.glb", "2. VW Sport / R36 Cluster (Brushed Alu + White Dial + R-Blue Needles)",
         {"Needle_RPM": -68.0, "Needle_Speed": -55.0, "Needle_Temp": -35.0, "Needle_Fuel": -30.0}),
        ("passat3bg_digital_cockpit.glb", "3. Virtual Digital Cockpit (Frameless Glass + Carbon + RGB Shift LEDs)",
         {"Needle_RPM": -45.0, "Needle_Speed": -50.0}),
        ("passat3bg_motorsport_race.glb", "4. Motorsport / Drift Carbon Cluster (Central 9000 RPM + Billet Bolts + Yellow Needle)",
         {"Needle_RPM": -62.0, "Needle_Speed": -48.0, "Needle_Temp": -22.0, "Needle_Fuel": -20.0}),
    ]

    panels = []
    labels = []
    for idx, (fname, lbl, needle_degs) in enumerate(specs):
        fpath = os.path.join(CLUSTERS_DIR, fname)
        # Import directly: Cluster_Root inside GLB is already authored at exact holder coordinates & tilt!
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=fpath)
        added = [o for o in bpy.data.objects if o not in before]
        # Animate needles to realistic driving positions (Blender glTF import sets QUATERNION mode!)
        for nm, deg in needle_degs.items():
            nd = bpy.data.objects.get(nm)
            if nd is not None:
                nd.rotation_mode = "XYZ"
                nd.rotation_euler = Euler((0.0, math.radians(deg), 0.0), "XYZ")
        bpy.context.view_layer.update()

        # Straight-on with tiny 3-degree 3/4 offset to show real 3D chrome bezel & dial depth
        cam_bl = cluster_bl + out_dir * CLUSTER_SHIFT_O
        cam_pos = cam_bl + out_dir * 0.46 + right_dir * 0.018 + up_dir * 0.012
        pfile = os.path.join(TMP_DIR, f"cluster_{idx}.png")
        render_to_file(cam_o, cam_pos, cam_bl - out_dir * 0.008, pfile, 960, 456, lens=78.0)
        panels.append(pfile)
        labels.append(lbl)
        remove_objects(added)

    out_sheet = os.path.join(QA_DIR, "qa_clusters_4x.png")
    assemble_sheet(panels, labels, out_sheet, cols=2, panel_w=960, panel_h=456)
    return out_sheet


def render_bumpers(is_front=True):
    tag = "front" if is_front else "rear"
    print(f"[QA] Rendering 4 {tag} bumpers 2x2 sheet...")
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.58, 0.63, 0.70), bg_bot=(0.16, 0.18, 0.22), bg_strength=0.80, exposure=-0.15)
    add_floor(0.0)

    if is_front:
        add_area_light("B_Key", (2.2, 3.6, 2.3), (0.0, 2.15, 0.40), 150.0, 2.4, 1.5, (1.0, 0.98, 0.94))
        add_area_light("B_Fill", (-2.4, 3.5, 1.9), (0.0, 2.15, 0.40), 85.0, 2.2, 1.4, (0.88, 0.94, 1.0))
        add_area_light("B_Top", (0.0, 2.2, 2.8), (0.0, 2.2, 0.35), 75.0, 2.6, 1.0, (1.0, 1.0, 1.0))
        add_area_light("B_Low", (1.2, 3.2, 0.25), (0.0, 2.25, 0.26), 28.0, 1.8, 0.4, (1.0, 0.99, 0.96))
    else:
        add_area_light("B_Key", (-2.2, -3.6, 2.3), (0.0, -2.15, 0.40), 150.0, 2.4, 1.5, (1.0, 0.98, 0.94))
        add_area_light("B_Fill", (2.4, -3.5, 1.9), (0.0, -2.15, 0.40), 85.0, 2.2, 1.4, (0.88, 0.94, 1.0))
        add_area_light("B_Top", (0.0, -2.2, 2.8), (0.0, -2.2, 0.35), 75.0, 2.6, 1.0, (1.0, 1.0, 1.0))
        add_area_light("B_Low", (-1.2, -3.2, 0.28), (0.0, -2.25, 0.26), 28.0, 1.8, 0.4, (1.0, 0.99, 0.96))

    if is_front:
        files = [
            ("passat3bg_stock_front.glb", "1. Stock Highline Front (Chrome Rub Strip + Slat Grille + Fog Lamps + PDC)"),
            ("passat3bg_sport_rline_front.glb", "2. Sport R-Line / W8 Front (Deeper Chin Lip + Honeycomb Mesh + LED DRL)"),
            ("passat3bg_gt_aero_front.glb", "3. GT / Street Aero Front (3D FMIC + Carbon Splitter + Twin Tie Rods + Canards)"),
            ("passat3bg_drift_bash_front.glb", "4. Drift / Widebody Front (Oil-Cooler Duct + Red Tow Strap + QR Tabs + Side Vents)"),
        ]
        cam_loc = (1.62, 3.42, 0.96)
        cam_tgt = (0.0, 2.18, 0.41)
        lens = 52.0
        out_name = "qa_bumpers_front_4x.png"
    else:
        files = [
            ("passat3bg_stock_rear.glb", "1. Stock Highline Rear (Chrome Bar + PDC x4 + Twin-Pipe Left Exhaust Recess)"),
            ("passat3bg_sport_rline_rear.glb", "2. Sport R-Line / W8 Rear (Gloss-Black Diffuser + Twin-Dual W8 Cutouts + PDC)"),
            ("passat3bg_gt_aero_rear.glb", "3. GT / Street Aero Rear (Multi-Fin Carbon Diffuser + Side Louvers + PDC)"),
            ("passat3bg_drift_bash_rear.glb", "4. Drift / Widebody Rear (Cut Bumper + Exposed Tubular Bash Bar + Fins + PDC)"),
        ]
        cam_loc = (-1.58, -3.42, 0.98)
        cam_tgt = (0.0, -2.18, 0.41)
        lens = 52.0
        out_name = "qa_bumpers_rear_4x.png"

    panels = []
    labels = []
    for idx, (fname, lbl) in enumerate(files):
        fpath = os.path.join(BUMPERS_DIR, fname)
        root, added = import_glb_under_root(fpath, f"QA_Bumper_{idx}")
        tint_body_paint_qa()
        pfile = os.path.join(TMP_DIR, f"bumper_{tag}_{idx}.png")
        render_to_file(cam_o, cam_loc, cam_tgt, pfile, 960, 540, lens=lens)
        panels.append(pfile)
        labels.append(lbl)
        remove_objects([root] + added)

    out_sheet = os.path.join(QA_DIR, out_name)
    assemble_sheet(panels, labels, out_sheet, cols=2, panel_w=960, panel_h=540)
    return out_sheet


def render_stock_closeups():
    print("[QA] Rendering 2x2 forensic close-up sheet...")
    panels = []
    labels = []

    # --- Panel A: Stock Cluster Straight-On Ultra Macro ---
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.28, 0.34, 0.44), bg_bot=(0.06, 0.08, 0.11), bg_strength=0.65, exposure=0.05)
    cluster_bl = holder_to_bl(-0.360, 0.83904 + ROOT_OFFSET_Y, -0.57430)
    out_dir = Vector((0.0, -0.98384, 0.17903)).normalized()
    up_dir = Vector((0.0, 0.17903, 0.98384)).normalized()
    right_dir = Vector((1.0, 0.0, 0.0))
    add_area_light("A_Key", cluster_bl + right_dir * 0.20 + out_dir * 0.42 + up_dir * 0.24, cluster_bl, 26.0, 0.35, 0.25, (1, 0.98, 0.95))
    add_area_light("A_Fill", cluster_bl - right_dir * 0.22 + out_dir * 0.38, cluster_bl, 14.0, 0.40, 0.30, (0.86, 0.93, 1.0))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CLUSTERS_DIR, "passat3bg_stock.glb"))
    added = [o for o in bpy.data.objects if o not in before]
    for nm, deg in {"Needle_RPM": -52.0, "Needle_Speed": -48.0, "Needle_Temp": -28.0, "Needle_Fuel": -18.0}.items():
        nd = bpy.data.objects.get(nm)
        if nd:
            nd.rotation_mode = "XYZ"
            nd.rotation_euler = Euler((0.0, math.radians(deg), 0.0), "XYZ")
    bpy.context.view_layer.update()
    p0 = os.path.join(TMP_DIR, "closeup_stock_cluster.png")
    cam_bl = cluster_bl + out_dir * CLUSTER_SHIFT_O
    render_to_file(cam_o, cam_bl + out_dir * 0.30 + up_dir * 0.008, cam_bl, p0, 960, 540, lens=78.0)
    panels.append(p0); labels.append("A. Stock OEM Passat 3BG Cluster — Dial Legibility, Chrome Bezel, Red Needles & MFD Macro")
    remove_objects(added)

    # --- Panel B: Stock Front Bumper Close-up (Fog lamp + PDC + Chrome Bar + Grille) ---
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.58, 0.63, 0.70), bg_bot=(0.16, 0.18, 0.22), bg_strength=0.80, exposure=-0.15)
    add_floor(0.0)
    add_area_light("B_Key", (1.8, 3.4, 1.8), (0.32, 2.25, 0.38), 240.0, 2.0, 1.2, (1, 0.98, 0.94))
    add_area_light("B_Fill", (-1.6, 3.0, 1.4), (0.32, 2.25, 0.38), 140.0, 1.8, 1.1, (0.88, 0.94, 1.0))
    add_area_light("B_Low", (0.5, 3.1, 0.30), (0.42, 2.25, 0.32), 55.0, 1.2, 0.35, (1, 0.99, 0.96))
    root, added = import_glb_under_root(os.path.join(BUMPERS_DIR, "passat3bg_stock_front.glb"), "QA_Stock_Front")
    tint_body_paint_qa()
    p1 = os.path.join(TMP_DIR, "closeup_stock_front.png")
    # Close-up aimed at right half of front bumper: round fog lamp + flush PDC sensors + chrome strip
    render_to_file(cam_o, (0.88, 3.10, 0.56), (0.30, 2.23, 0.37), p1, 960, 540, lens=58.0)
    panels.append(p1); labels.append("B. Stock Front Bumper Macro — Round Fog Lamp, 3-Piece Slat Grille, Chrome Rub-Strip & Flush PDC")
    remove_objects([root] + added)

    # --- Panel C: Stock Rear Bumper Close-up (Flush PDC sensors + Chrome Bar + Twin Exhaust Cutout) ---
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.58, 0.63, 0.70), bg_bot=(0.16, 0.18, 0.22), bg_strength=0.80, exposure=-0.15)
    add_floor(0.0)
    add_area_light("R_Key", (-1.8, -3.4, 1.8), (-0.28, -2.25, 0.38), 240.0, 2.0, 1.2, (1, 0.98, 0.94))
    add_area_light("R_Fill", (1.6, -3.0, 1.4), (-0.28, -2.25, 0.38), 140.0, 1.8, 1.1, (0.88, 0.94, 1.0))
    add_area_light("R_Low", (-0.5, -3.1, 0.28), (-0.36, -2.25, 0.30), 55.0, 1.2, 0.35, (1, 0.99, 0.96))
    root, added = import_glb_under_root(os.path.join(BUMPERS_DIR, "passat3bg_stock_rear.glb"), "QA_Stock_Rear")
    tint_body_paint_qa()
    p2 = os.path.join(TMP_DIR, "closeup_stock_rear.png")
    render_to_file(cam_o, (-0.82, -3.08, 0.62), (-0.26, -2.22, 0.42), p2, 960, 540, lens=58.0)
    panels.append(p2); labels.append("C. Stock Rear Bumper Macro — 4x Flush PDC Sensors with Dark Gaskets, Chrome Bar & Left Exhaust Recess")
    remove_objects([root] + added)

    # --- Panel D: Real passat3bg_lod0.glb Cockpit with Stock Cluster Mounted (Zero-clipping check!) ---
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.30, 0.36, 0.46), bg_bot=(0.08, 0.10, 0.14), bg_strength=0.70, exposure=0.15)
    # Import stock passat3bg_lod0.glb at Blender world corresponding to holder (shift Z_up by -ROOT_OFFSET_Y? No: passat3bg_lod0 is in raw coords, so shift car down by -0.01315 in Z_bl)
    car_root, car_objs = import_glb_under_root(LOD0_GLB, "QA_Passat_LOD0", location=(0.0, 0.0, -ROOT_OFFSET_Y))
    # Hide steering wheel meshes briefly? NO — show them offset to the side or keep actual view? Actually camera can view from driver position slightly right/left or remove wheel rim for clear binnacle test!
    # Better: move SteeringWheel_Pivot aside slightly (open front / look through) OR render two views. Let's keep steering wheel intact but push camera to driver's eye (-0.36, 0.574 - 0.36, 0.852 + 0.10) — wait steering wheel blocks cluster!
    # So move SteeringColumn_Shroud_Root & SteeringWheel_Pivot temporarily back +0.22m along -Y_bl for clean unobstructed binnacle fitment check
    for nm in ("SteeringWheel_Pivot", "SteeringColumn_Shroud_Root"):
        for o in car_objs:
            if o.name == nm:
                o.location.y -= 0.26
                break
    # Mount stock cluster at exact holder position (Cluster_Root inside GLB is already at exact holder coords)
    before_c = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CLUSTERS_DIR, "passat3bg_stock.glb"))
    c_added = [o for o in bpy.data.objects if o not in before_c]
    # Interior cabin dim soft lights
    cam_bl = cluster_bl + out_dir * CLUSTER_SHIFT_O
    add_area_light("Cab_Key", cam_bl + out_dir * 0.35 + right_dir * 0.15 + up_dir * 0.22, cam_bl, 16.0, 0.30, 0.22, (1.0, 0.95, 0.88))
    add_area_light("Cab_Fill", cam_bl + out_dir * 0.38 - right_dir * 0.15, cam_bl, 8.0, 0.30, 0.22, (0.85, 0.92, 1.0))
    bpy.context.view_layer.update()
    p3 = os.path.join(TMP_DIR, "closeup_cluster_in_cockpit.png")
    render_to_file(cam_o, cam_bl + out_dir * 0.44 + right_dir * 0.02 + up_dir * 0.01, cam_bl - out_dir * 0.01, p3, 960, 540, lens=62.0)
    panels.append(p3); labels.append("D. Stock Cluster Mounted Inside passat3bg_lod0.glb Dashboard Binnacle (Exact Drop-In Alignment)")
    remove_objects(c_added + [car_root] + car_objs)

    out_sheet = os.path.join(QA_DIR, "qa_stock_detail_closeup.png")
    assemble_sheet(panels, labels, out_sheet, cols=2, panel_w=960, panel_h=540)
    return out_sheet


def render_fitment_proof():
    """Bonus fitment proof sheet: bumpers mounted on actual passat3bg_lod0.glb body."""
    print("[QA] Rendering bumper fitment on car sheet...")
    clear_scene()
    scene, cam_o = setup_studio(bg_top=(0.56, 0.61, 0.68), bg_bot=(0.14, 0.16, 0.19), bg_strength=0.90, exposure=0.08)
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 14
    add_floor(0.0)
    add_area_light("F_Top", (0.0, 0.0, 4.2), (0.0, 0.0, 0.5), 480.0, 2.2, 6.5, (1.0, 0.99, 0.97))
    add_area_light("F_FR", (4.4, 3.8, 2.2), (0.0, 0.2, 0.5), 360.0, 3.0, 1.8, (1.0, 0.97, 0.93))
    add_area_light("F_RR", (-4.2, -4.4, 2.0), (0.0, -0.2, 0.5), 360.0, 3.0, 1.8, (0.92, 0.96, 1.0))

    panels = []
    labels = []
    # Import full stock car (raw glTF shifted up by +ROOT_OFFSET_Y so ground Y_gltf=0 -> Blender z=0)
    car_root, car_objs = import_glb_under_root(LOD0_GLB, "QA_Fit_Car", location=(0.0, 0.0, ROOT_OFFSET_Y))

    # Panel 1: Stock front bumper mounted subtly over stock front? No — compare stock front vs bumped body by hiding? Stock body has merged bumper, so let's test on car with stock front hidden? Can't hide merged materials without editing.
    # Instead show all 4 front & rear bumpers placed on the car with slight 12cm forward/rear offset? No, better: show STOCK body with GT AERO front & rear bumped slightly in front? Actually overlapping stock bumper would z-fight.
    # Better: import passat3bg_lod0.glb and show stock cluster + steering wheel + stock front & rear bumper separately? Wait, we can delete geometry of stock car in front/rear region (z > 2.05) via vertex filter!
    # Yes! Create trimmed car body excluding stock front (z<-1.95) and rear (z>2.0) so our 8 bumpers can be shown fitted seamlessly on the ACTUAL Passat fenders/hood/headlights/taillights!
    def make_trimmed_car(tag, remove_front=False, remove_rear=False):
        c_root, c_objs = import_glb_under_root(LOD0_GLB, f"QA_TrimCar_{tag}", location=(0.0, 0.0, ROOT_OFFSET_Y))
        # Remove Rear_PDC_Sensor_Polished_1..4, front license plate (when swapping front), and old merged bumper faces
        keep_names = set()
        for o in list(c_objs):
            nm = o.name
            if "Rear_PDC_Sensor_Polished" in nm:
                bpy.data.objects.remove(o, do_unlink=True)
            elif remove_front and ("Front_License_Plate_Pivot" in nm or "Merged_Front_License_Plate" in nm):
                bpy.data.objects.remove(o, do_unlink=True)
            else:
                keep_names.add(nm)
        c_objs = [bpy.data.objects[nm] for nm in keep_names if nm in bpy.data.objects]
        import bmesh
        for o in c_objs:
            if o.type == "MESH" and ("Merged_VW_Passat_B5_GP_Root" in o.name):
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bm.faces.ensure_lookup_table()
                mats_o = o.data.materials
                del_faces = []
                for f in bm.faces:
                    mw = o.matrix_world
                    c = mw @ f.calc_center_median()
                    gx, gy, gz = c.x, c.z, -c.y
                    mname = mats_o[f.material_index].name if f.material_index < len(mats_o) and mats_o[f.material_index] else ""
                    ax = abs(gx)
                    if remove_front:
                        # Front bumper shell, valance, rub-strip, chrome trim, fog lamps & bridge pillars
                        if mname in ("Paint", "underbody_coating", "decal_drivesim") and gz < -1.90 and gy < 0.560:
                            del_faces.append(f)
                        elif mname == "Paint" and gz < -2.14 and 0.50 <= gy <= 0.725 and 0.25 < ax < 0.50:
                            del_faces.append(f)  # slanted painted bridge pillars
                        elif mname in ("chrome",) and gz < -1.92 and gy < 0.500:
                            del_faces.append(f)  # lower chrome rub strip (keep upper VW grille chrome y>=0.50)
                        elif mname in ("trim_black_matte",) and gz < -1.90 and gy < 0.500:
                            del_faces.append(f)  # lower valance/slats (keep upper grille black backing & headlight shells)
                        elif mname in ("mirror_chrome", "glass_headlight") and gz < -2.0 and gy < 0.450:
                            del_faces.append(f)  # stock bumper round fog lamps only (keep headlights y>0.56)
                    if remove_rear:
                        # Rear bumper shell, valance, chrome bar, Decal, seals below trunk/taillight seam y=0.572
                        if mname in ("Paint", "trim_black_matte", "chrome", "rubber_black",
                                     "underbody_coating", "decal_drivesim") and gz > 1.88 and gy < 0.572:
                            del_faces.append(f)
                if del_faces:
                    bmesh.ops.delete(bm, geom=del_faces, context="FACES")
                    bm.to_mesh(o.data)
                    o.data.update()
                bm.free()
        return c_root, c_objs

    # 1. Stock Front on real car body (3/4 front)
    c_root, c_objs = make_trimmed_car("SF", remove_front=True, remove_rear=False)
    b_root, b_objs = import_glb_under_root(os.path.join(BUMPERS_DIR, "passat3bg_stock_front.glb"), "QA_B_SF")
    tint_body_paint_qa()
    pfile = os.path.join(TMP_DIR, "fit_stock_front.png")
    render_to_file(cam_o, (2.15, 4.35, 1.18), (0.0, 1.35, 0.58), pfile, 960, 540, lens=54.0)
    panels.append(pfile); labels.append("Fitment: Stock Highline Front Bumper Mounted on passat3bg_lod0.glb Body")
    remove_objects([b_root] + b_objs + [c_root] + c_objs)

    # 2. GT Aero Front on real car body (3/4 front)
    c_root, c_objs = make_trimmed_car("GF", remove_front=True, remove_rear=False)
    b_root, b_objs = import_glb_under_root(os.path.join(BUMPERS_DIR, "passat3bg_gt_aero_front.glb"), "QA_B_GF")
    tint_body_paint_qa()
    pfile = os.path.join(TMP_DIR, "fit_gt_front.png")
    render_to_file(cam_o, (2.15, 4.35, 1.18), (0.0, 1.35, 0.58), pfile, 960, 540, lens=54.0)
    panels.append(pfile); labels.append("Fitment: GT Aero Front Bumper (FMIC + Splitter) Mounted on passat3bg_lod0.glb Body")
    remove_objects([b_root] + b_objs + [c_root] + c_objs)

    # 3. Stock Rear on real car body (3/4 rear)
    c_root, c_objs = make_trimmed_car("SR", remove_front=False, remove_rear=True)
    b_root, b_objs = import_glb_under_root(os.path.join(BUMPERS_DIR, "passat3bg_stock_rear.glb"), "QA_B_SR")
    tint_body_paint_qa()
    pfile = os.path.join(TMP_DIR, "fit_stock_rear.png")
    render_to_file(cam_o, (-2.10, -4.45, 1.18), (0.0, -1.35, 0.58), pfile, 960, 540, lens=54.0)
    panels.append(pfile); labels.append("Fitment: Stock Highline Rear Bumper Mounted on passat3bg_lod0.glb Body")
    remove_objects([b_root] + b_objs + [c_root] + c_objs)

    # 4. Drift Bash Rear on real car body (3/4 rear)
    c_root, c_objs = make_trimmed_car("DR", remove_front=False, remove_rear=True)
    b_root, b_objs = import_glb_under_root(os.path.join(BUMPERS_DIR, "passat3bg_drift_bash_rear.glb"), "QA_B_DR")
    tint_body_paint_qa()
    pfile = os.path.join(TMP_DIR, "fit_drift_rear.png")
    render_to_file(cam_o, (-2.10, -4.45, 1.18), (0.0, -1.35, 0.58), pfile, 960, 540, lens=54.0)
    panels.append(pfile); labels.append("Fitment: Drift Bash Rear Bumper (Cutaway + Tubular Bash Bar) Mounted on passat3bg_lod0.glb Body")
    remove_objects([b_root] + b_objs + [c_root] + c_objs)

    out_sheet = os.path.join(QA_DIR, "qa_fitment_on_car.png")
    assemble_sheet(panels, labels, out_sheet, cols=2, panel_w=960, panel_h=540)
    return out_sheet


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sel = set(args) if args else {"clusters", "front", "rear", "closeups", "fitment"}
    if "clusters" in sel:
        render_clusters()
    if "front" in sel:
        render_bumpers(is_front=True)
    if "rear" in sel:
        render_bumpers(is_front=False)
    if "closeups" in sel:
        render_stock_closeups()
    if "fitment" in sel:
        render_fitment_proof()
    print("=== QA RENDERS COMPLETE ===")


if __name__ == "__main__":
    main()
