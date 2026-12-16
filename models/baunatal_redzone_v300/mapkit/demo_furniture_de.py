#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
demo_furniture_de.py -- Standalone showcase runner for mapkit/furniture_de.py.

Builds a spacious 2-row studio catalog scene containing all 8 museum-grade German
Street Furniture & Urban Props builders (both StVO bollard styles included),
exports a DriveSim-compliant test GLB (<= 3.45 MiB, baseline SOF0 JPEG / PNG,
0 WebP, 0 Draco, 0 SOF2, 0 Cyrillic, 0 baked 3D trees), verifies every hard gate,
imports the exported GLB into a fresh daytime studio scene, renders the catalog
sheet, and overlays non-overlapping callouts.

Outputs (under qa_furniture_de/):
  - furniture_de_catalog.glb        (test GLB)
  - catalog_sheet.jpg               (crisp labeled daytime studio catalog sheet)
  - furniture_de_catalog_raw.jpg    (unlabeled render)
  - furniture_de_manifest.json      (hard-gate audit report)

Run via:
  /home/user/.local/bin/drivesim-run blender -- blender --background --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/mapkit/demo_furniture_de.py

Strictly 0 Cyrillic anywhere in this module.
"""

import json
import math
import os
import struct
import sys

MAPKIT_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(MAPKIT_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages", MAPKIT_DIR, REDZONE_DIR, V300_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
from PIL import Image, ImageDraw

from mapkit.core import MapScene, _load_font, _save_baseline_jpeg
import mapkit.furniture_de as fde

OUT_DIR = "/home/user/.gemini/antigravity/brain/dc538804-6411-49e8-a859-3df201100547/scratch/qa_furniture_de"
OUT_GLB = os.path.join(OUT_DIR, "furniture_de_catalog.glb")
OUT_SHEET = os.path.join(OUT_DIR, "catalog_sheet.jpg")
OUT_RAW = os.path.join(OUT_DIR, "furniture_de_catalog_raw.jpg")
OUT_MANIFEST = os.path.join(OUT_DIR, "furniture_de_manifest.json")


# ==============================================================================
# Spacious 2-row studio showcase layout (Blender local XY ground, z_base = 0)
# ==============================================================================

def build_catalog_scene():
    scene = MapScene(
        name="furniture_de_catalog",
        tiles=[(401, 399)],
        anchor_xz=(702.0, -26.0),
        radius=40.0,
    )
    anchor_y = scene.anchor_y
    placements = []

    def add_item(key, label, lx, ly, yaw_deg, fn, row="back", **kw):
        wx = scene.anchor_x + lx
        wz = scene.anchor_z - ly
        res = fn(scene, (wx, wz), yaw_deg, base_y=anchor_y, add_collider=False, **kw)
        placements.append({
            "key": key,
            "label": label,
            "row": row,
            "lx": lx,
            "ly": ly,
            "yaw": yaw_deg,
            "height": res.get("height"),
            "tris": res.get("tris"),
            "min_z": res.get("min_z"),
            "result": {k: v for k, v in res.items() if k != "kind"},
        })
        return res

    # Back row (ly = +2.20): shelter, NVV H-stop pylon, 3-bin glass recycling bank
    add_item("bus_shelter", "Baunatal NVV Bus Shelter (2-bay)", -3.05, 2.20, 180.0,
             fde.add_baunatal_bus_shelter, row="back", bays=2, with_vitrine=True, with_bin=True)
    add_item("nvv_pylon", "NVV H-Stop Pylon", 1.05, 2.20, 180.0,
             fde.add_nvv_stop_pylon, row="back", with_timetable=True, with_bin=True)
    add_item("glass_bank", "Glass Recycling Bank (Weiss/Braun/Gruen)", 4.35, 2.10, 180.0,
             fde.add_glass_recycling_bank, row="back")

    # Front row (ly = -1.85): generous ~4 m depth gap & staggered X clearances
    add_item("post_box", "Deutsche Post Mailbox", -6.35, -1.85, 180.0,
             fde.add_deutsche_post_box, row="front")
    add_item("parking_meter", "Parkscheinautomat (Solar)", -4.95, -1.85, 182.0,
             fde.add_parking_meter_de, row="front")
    add_item("park_bench", "German Park Bench (Timber/Steel)", -2.45, -1.85, 180.0,
             fde.add_german_park_bench, row="front", length=1.80)
    add_item("hex_planter", "Hex Concrete Planter + Alpha Shrub", -0.10, -1.85, 180.0,
             fde.add_hex_concrete_planter, row="front", seed=42)
    add_item("drop_post", "StVO Drop-Post (Red/White)", 1.22, -1.85, 180.0,
             fde.add_stvo_bollard, row="front", style="drop_post")
    add_item("urban_bollard", "Urban Anthracite Bollard", 1.82, -1.85, 180.0,
             fde.add_stvo_bollard, row="front", style="urban_bollard")

    return scene, placements


# ==============================================================================
# GLB export, compaction & hard-gate validation
# ==============================================================================

def _parse_glb(raw):
    assert raw[:4] == b"glTF", "Invalid GLB magic"
    json_len, json_type = struct.unpack_from("<II", raw, 12)
    assert json_type == 0x4E4F534A
    gltf = json.loads(raw[20 : 20 + json_len].decode("utf-8", errors="replace"))
    bin_off = 20 + json_len
    bin_data = b""
    if bin_off + 8 <= len(raw):
        bin_len, bin_type = struct.unpack_from("<II", raw, bin_off)
        if bin_type == 0x004E4942:
            bin_data = raw[bin_off + 8 : bin_off + 8 + bin_len]
    return gltf, raw[20 : 20 + json_len], bin_data


def _has_cyrillic(text):
    return any("\u0400" <= ch <= "\u04FF" for ch in text)


def export_catalog_glb(scene, out_glb, max_mib=3.45):
    import bpy
    import baunatal_core_fsb_utils as fsu

    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = scene.mesh.to_blender_object(scene.name, scene.mat_bank)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    os.makedirs(os.path.dirname(os.path.abspath(out_glb)), exist_ok=True)
    raw_glb = out_glb + ".raw.glb"
    bpy.ops.export_scene.gltf(
        filepath=raw_glb,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_apply=True,
    )

    orig_sz = os.path.getsize(raw_glb)
    final_sz = None
    last_err = None
    for jq, max_op in ((86, 512), (82, 512), (78, 512), (74, 384), (68, 384)):
        try:
            _, final_sz = fsu.compact_and_validate_glb(
                raw_glb, out_glb, max_mb=max_mib,
                max_opaque_side=max_op, max_alpha_side=512, jpeg_quality=jq,
            )
            last_err = None
            break
        except AssertionError as e:
            last_err = e
            continue
    if last_err is not None:
        raise last_err
    try:
        os.remove(raw_glb)
    except OSError:
        pass
    return orig_sz, final_sz


def audit_glb(scene, out_glb, max_mib=3.45):
    with open(out_glb, "rb") as f:
        raw = f.read()
    size_mib = round(len(raw) / 1048576.0, 4)
    gltf, json_bytes, bin_data = _parse_glb(raw)
    json_str = json_bytes.decode("utf-8", errors="replace")

    errors = []
    if size_mib > max_mib:
        errors.append(f"GLB exceeds {max_mib} MiB: {size_mib} MiB")
    if _has_cyrillic(json_str):
        errors.append("Cyrillic detected in GLB JSON")

    exts = set(gltf.get("extensionsUsed", [])) | set(gltf.get("extensionsRequired", []))
    draco = "KHR_draco_mesh_compression" in exts
    if draco:
        errors.append("Draco forbidden")

    bvs = gltf.get("bufferViews", [])
    images = gltf.get("images", [])
    sof2_count = 0
    webp_count = 0
    png_count = 0
    jpg_count = 0
    for idx, img in enumerate(images):
        mime = img.get("mimeType", "")
        if "webp" in mime.lower():
            webp_count += 1
            errors.append(f"Image {idx} WebP mimeType")
            continue
        bvi = img.get("bufferView")
        if bvi is None:
            continue
        bv = bvs[bvi]
        off = int(bv.get("byteOffset", 0))
        ln = int(bv["byteLength"])
        chunk = bin_data[off : off + ln]
        if chunk[:8] == b"\x89PNG\r\n\x1a\n":
            png_count += 1
        elif chunk[:4] == b"RIFF" and chunk[8:12] == b"WEBP":
            webp_count += 1
            errors.append(f"Image {idx} WebP binary")
        elif chunk[:2] == b"\xff\xd8":
            jpg_count += 1
            pos = 2
            while pos + 4 <= len(chunk):
                if chunk[pos] != 0xFF:
                    pos += 1
                    continue
                while pos < len(chunk) and chunk[pos] == 0xFF:
                    pos += 1
                if pos >= len(chunk):
                    break
                marker = chunk[pos]
                pos += 1
                if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                    continue
                if marker == 0xC2:
                    sof2_count += 1
                    errors.append(f"Image {idx} progressive JPEG (SOF2)")
                    break
                if marker == 0xDA:
                    break
                if pos + 2 > len(chunk):
                    break
                seg_len = struct.unpack_from(">H", chunk, pos)[0]
                pos += seg_len

    alpha_mask = 0
    alpha_blend = 0
    normal_mats = 0
    bad_emissive = []
    baked_tree_mats = []
    glass_info = {}
    planter_shrub_ok = False
    baked_shrub_core = False

    for mat in gltf.get("materials", []):
        nm = mat.get("name", "")
        ef = mat.get("emissiveFactor", [0.0, 0.0, 0.0])
        if "SpandrelPanelDE" in nm or "GarageDoorSteelDE" in nm:
            if any(float(v) > 1e-4 for v in ef):
                bad_emissive.append(nm)
        if "normalTexture" in mat:
            normal_mats += 1
        if mat.get("alphaMode") == "MASK":
            alpha_mask += 1
            if nm == "FurnDE_PlanterShrub":
                planter_shrub_ok = True
        if mat.get("alphaMode") == "BLEND":
            alpha_blend += 1
            if nm == "BusShelterGlassDE":
                pbr = mat.get("pbrMetallicRoughness", {})
                glass_info = {
                    "alphaMode": mat.get("alphaMode"),
                    "doubleSided": bool(mat.get("doubleSided", False)),
                    "alpha": round(float(pbr.get("baseColorFactor", [1, 1, 1, 1])[3]), 3),
                    "roughness": round(float(pbr.get("roughnessFactor", 1.0)), 3),
                }
        if nm == "FurnDE_ShrubCore":
            baked_shrub_core = True
        lnm = nm.lower()
        if any(tok in lnm for tok in ("birchfoliage", "oakfoliage", "lindenfoliage", "maplefoliage", "tree_trunk")):
            baked_tree_mats.append(nm)

    if bad_emissive:
        errors.append(f"Forbidden emissive: {bad_emissive}")
    if baked_tree_mats:
        errors.append(f"Baked tree materials found: {baked_tree_mats}")
    if baked_shrub_core:
        errors.append("Legacy FurnDE_ShrubCore baked sphere material still present")
    if not planter_shrub_ok:
        errors.append("Expected alphaMode=MASK FurnDE_PlanterShrub material in hex planter")
    if not glass_info:
        errors.append("Missing BusShelterGlassDE translucent BLEND glass material")
    else:
        if glass_info["alphaMode"] != "BLEND":
            errors.append(f"BusShelterGlassDE must be BLEND, got {glass_info['alphaMode']}")
        if not glass_info["doubleSided"]:
            errors.append("BusShelterGlassDE must be doubleSided")
        if not (0.20 <= glass_info["alpha"] <= 0.36):
            errors.append(f"BusShelterGlassDE alpha {glass_info['alpha']} outside [0.20, 0.36]")
        if glass_info["roughness"] > 0.14:
            errors.append(f"BusShelterGlassDE roughness {glass_info['roughness']} too high (>0.14)")
    if normal_mats == 0:
        errors.append("Expected Poly Haven normalTexture materials")

    # Verify all prop anchors have zero levitation
    max_lev = 0.0
    for pa in scene.prop_anchors:
        lev = max(0.0, float(pa["bottom_y"]) - float(pa["min_ground_y"]))
        max_lev = max(max_lev, lev)
    if max_lev > 0.001:
        errors.append(f"Levitation detected: {max_lev:.4f} m")

    # Check zero vertices below local z = -0.002
    zs = [v[2] for v in scene.mesh.verts]
    min_z = float(min(zs)) if zs else 0.0
    max_z = float(max(zs)) if zs else 0.0
    if min_z < -0.002:
        errors.append(f"Geometry below local z=0 base: {min_z:.4f} m")

    # Explicitly assert no FurnDE_ShrubCore faces in scene mesh
    shrub_core_faces = sum(1 for m in scene.mesh.face_mats if m == "FurnDE_ShrubCore")
    if shrub_core_faces > 0:
        errors.append(f"Found {shrub_core_faces} legacy sphere-core faces")

    report = {
        "glb": out_glb,
        "size_mib": size_mib,
        "max_mib": max_mib,
        "ok": len(errors) == 0,
        "errors": errors,
        "verts": len(scene.mesh.verts),
        "faces": len(scene.mesh.faces),
        "tris": scene.mesh.triangle_count(),
        "materials": len(gltf.get("materials", [])),
        "images": len(images),
        "jpgs": jpg_count,
        "pngs": png_count,
        "sof2_count": sof2_count,
        "webp_count": webp_count,
        "draco_used": draco,
        "cyrillic": _has_cyrillic(json_str),
        "alpha_mask_mats": alpha_mask,
        "alpha_blend_mats": alpha_blend,
        "normal_mats": normal_mats,
        "bus_shelter_glass": glass_info,
        "planter_shrub_mask_ok": planter_shrub_ok,
        "baked_trees": len(baked_tree_mats),
        "max_levitation_m": round(max_lev, 5),
        "mesh_min_z_m": round(min_z, 5),
        "mesh_max_z_m": round(max_z, 5),
        "prop_anchors": len(scene.prop_anchors),
    }
    return report


# ==============================================================================
# Daytime Studio Render from the exported GLB + labeled catalog sheet
# ==============================================================================

def _rounded_rect(dr, box, radius, fill=None, outline=None, width=1):
    dr.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def _rects_overlap(a, b, pad=2):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def render_studio_catalog(scene, placements, glb_path, out_raw, out_sheet):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy_scene = bpy.context.scene
    engines = [i.identifier for i in bpy_scene.render.bl_rna.properties["engine"].enum_items]
    bpy_scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(bpy_scene, "eevee"):
        for attr, val in (("taa_render_samples", 36), ("use_shadows", True), ("use_gtao", True)):
            if hasattr(bpy_scene.eevee, attr):
                setattr(bpy_scene.eevee, attr, val)
    RES_X, RES_Y = 1920, 1000
    bpy_scene.render.resolution_x = RES_X
    bpy_scene.render.resolution_y = RES_Y
    bpy_scene.render.resolution_percentage = 100
    bpy_scene.render.image_settings.file_format = "PNG"
    bpy_scene.render.film_transparent = False

    vts = [i.identifier for i in bpy_scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    bpy_scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    bpy_scene.view_settings.exposure = -0.05

    # Bright daytime studio sky / world gradient (gives clear sky reflection in shelter safety glass)
    world = bpy.data.worlds.new("FurnStudioWorld")
    bpy_scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    bg = wnt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.05
    tc = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.80, 0.86, 0.92, 1.0)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.28, 0.52, 0.84, 1.0)
    e2 = ramp.color_ramp.elements.new(0.25)
    e2.color = (0.70, 0.82, 0.94, 1.0)
    wnt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    wnt.links.new(bg.outputs["Background"], wout.inputs["Surface"])

    def add_sun(name, energy, color, elev_deg, azim_deg, shadow=True, angle_deg=3.0):
        sd = bpy.data.lights.new(name, type="SUN")
        sd.energy = energy
        sd.color = color
        sd.angle = math.radians(angle_deg)
        if hasattr(sd, "use_shadow"):
            sd.use_shadow = shadow
        so = bpy.data.objects.new(name, sd)
        bpy.context.collection.objects.link(so)
        el, az = math.radians(elev_deg), math.radians(azim_deg)
        sdir = Vector((-math.cos(el) * math.cos(az), -math.cos(el) * math.sin(az), -math.sin(el)))
        so.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()
        return so

    add_sun("Studio_SunKey", 4.4, (1.0, 0.96, 0.90), 40.0, 232.0, shadow=True, angle_deg=3.5)
    add_sun("Studio_Fill", 1.5, (0.84, 0.92, 1.0), 26.0, 305.0, shadow=False)

    # Import the compacted GLB so we render exactly what was exported
    bpy.ops.import_scene.gltf(filepath=glb_path)

    # Bright clean studio floor at z = -0.018 (props sit exactly at z = 0.0)
    mat_floor = bpy.data.materials.new("StudioFloorMat")
    mat_floor.use_nodes = True
    bnt = mat_floor.node_tree
    bbsdf = bnt.nodes.get("Principled BSDF")
    bbsdf.inputs["Base Color"].default_value = (0.72, 0.73, 0.75, 1.0)
    bbsdf.inputs["Roughness"].default_value = 0.80
    if "Specular IOR Level" in bbsdf.inputs:
        bbsdf.inputs["Specular IOR Level"].default_value = 0.26
    bpy.ops.mesh.primitive_plane_add(size=52.0, location=(0.2, 0.5, -0.018))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(mat_floor)

    # Seamless sky-blue-grey backdrop wall behind back row (+Y north)
    mat_back = bpy.data.materials.new("StudioBackdropMat")
    mat_back.use_nodes = True
    bb = mat_back.node_tree.nodes.get("Principled BSDF")
    bb.inputs["Base Color"].default_value = (0.34, 0.52, 0.78, 1.0)
    bb.inputs["Roughness"].default_value = 0.92
    bb.inputs["Specular IOR Level"].default_value = 0.12
    bpy.ops.mesh.primitive_plane_add(size=46.0, location=(0.2, 7.5, 8.0), rotation=(math.radians(90.0), 0.0, 0.0))
    back_wall = bpy.context.active_object
    back_wall.name = "StudioBackdrop"
    back_wall.data.materials.append(mat_back)

    # Elevated 3/4 showcase camera showing both rows cleanly with zero occlusion
    cam_d = bpy.data.cameras.new("StudioCam")
    cam_d.lens = 34.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 250.0
    cam_o = bpy.data.objects.new("StudioCam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_pos = Vector((0.15, -16.8, 7.45))
    cam_tgt = Vector((0.15, 0.35, 1.15))
    cam_o.location = cam_pos
    cam_o.rotation_euler = (cam_tgt - cam_pos).to_track_quat("-Z", "Y").to_euler()
    bpy_scene.camera = cam_o

    os.makedirs(os.path.dirname(os.path.abspath(out_raw)), exist_ok=True)
    tmp_png = out_raw.replace(".jpg", "_tmp.png")
    bpy_scene.render.filepath = tmp_png
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)

    # Project prop top & base anchor points to 2D for exact callout targeting
    label_px = []
    for pl in placements:
        pt_top = Vector((pl["lx"], pl["ly"], float(pl["height"]) + 0.05))
        pt_base = Vector((pl["lx"], pl["ly"], 0.05))
        co_top = world_to_camera_view(bpy_scene, cam_o, pt_top)
        co_base = world_to_camera_view(bpy_scene, cam_o, pt_base)
        label_px.append({
            "key": pl["key"],
            "label": pl["label"],
            "row": pl["row"],
            "top_px": (int(round(co_top.x * RES_X)), int(round((1.0 - co_top.y) * RES_Y))),
            "base_px": (int(round(co_base.x * RES_X)), int(round((1.0 - co_base.y) * RES_Y))),
            "height": pl["height"],
        })

    raw_im = Image.open(tmp_png).convert("RGB")
    _save_baseline_jpeg(raw_im, out_raw, quality=92)

    W, H = raw_im.size
    header_h = 116
    footer_h = 78
    sheet = Image.new("RGB", (W, H + header_h + footer_h), (242, 244, 247))
    dr = ImageDraw.Draw(sheet)

    # Header bar
    dr.rectangle([0, 0, W, header_h], fill=(16, 26, 40))
    dr.rectangle([0, header_h - 6, W, header_h], fill=(146, 26, 28))
    dr.text((38, 18), "BAUNATAL RED ZONE v3.0  |  GERMAN STREET FURNITURE & URBAN PROPS",
            fill=(248, 249, 251), font=_load_font(34, bold=True))
    dr.text((38, 64), "MapKit Furniture DE Library (Round 2)  --  8 parametric builders, z=0 grounded base, translucent safety glass, 0 baked trees",
            fill=(176, 194, 214), font=_load_font(19, bold=False))

    # Paste studio render below header
    sheet.paste(raw_im, (0, header_h))

    # Helper: measure and draw clean caption pill; leaders are drawn FIRST so they never obscure pills
    def measure_pill(text, sub):
        font = _load_font(17, bold=True)
        sub_font = _load_font(13, bold=False)
        bb = dr.textbbox((0, 0), text, font=font)
        sbb = dr.textbbox((0, 0), sub, font=sub_font)
        pw = max(bb[2] - bb[0], sbb[2] - sbb[0]) + 24
        ph = 30 + 19
        return pw, ph

    def draw_pill(x_center, y_top, text, sub):
        font = _load_font(17, bold=True)
        sub_font = _load_font(13, bold=False)
        pw, ph = measure_pill(text, sub)
        x0 = int(round(x_center - pw * 0.5))
        x0 = max(16, min(W - pw - 16, x0))
        y0 = int(round(y_top))
        _rounded_rect(dr, [x0, y0, x0 + pw, y0 + ph], 8, fill=(16, 26, 40), outline=(230, 194, 74), width=2)
        dr.text((x0 + 12, y0 + 5), text, fill=(248, 249, 251), font=font)
        dr.text((x0 + 12, y0 + 26), sub, fill=(196, 212, 228), font=sub_font)
        return [x0, y0, x0 + pw, y0 + ph]

    by_key = {lp["key"]: lp for lp in label_px}

    # Back row callouts sit in clean upper studio whitespace above each back prop.
    # Front row callouts sit in 2 clean non-overlapping tiers in the foreground floor strip.
    callout_specs = [
        # (key, x_center_px, y_top_px, leader_side)
        ("bus_shelter", 430, header_h + 14, "above"),
        ("nvv_pylon", 1015, header_h + 14, "above"),
        ("glass_bank", 1575, header_h + 14, "above"),
        # Front row - upper caption tier (cleanly below prop bases at y~701+116=817)
        ("post_box", 185, header_h + 1000 - 190, "below"),
        ("parking_meter", 520, header_h + 1000 - 190, "below"),
        ("park_bench", 880, header_h + 1000 - 190, "below"),
        # Front row - lower caption tier
        ("hex_planter", 385, header_h + 1000 - 92, "below"),
        ("drop_post", 800, header_h + 1000 - 92, "below"),
        ("urban_bollard", 1175, header_h + 1000 - 92, "below"),
    ]

    # Precompute pill bboxes so all leader lines render behind pills
    pill_entries = []
    for key, cx, cy_top, side in callout_specs:
        lp = by_key[key]
        sub = f"H {lp['height']:.2f} m  |  base z = 0.00"
        pw, ph = measure_pill(lp["label"], sub)
        x0 = max(16, min(W - pw - 16, int(round(cx - pw * 0.5))))
        y0 = int(round(cy_top))
        bbox = [x0, y0, x0 + pw, y0 + ph]
        pill_entries.append((key, lp, sub, bbox, side))

    # Check zero overlap before drawing
    placed_boxes = []
    for key, lp, sub, bbox, side in pill_entries:
        for prev_key, prev in placed_boxes:
            if _rects_overlap(bbox, prev, pad=4):
                raise RuntimeError(f"Callout overlap detected for {key}: {bbox} vs {prev_key}:{prev}")
        placed_boxes.append((key, bbox))

    # Draw leader lines (elbow-routed vertically up from pill center to prop base)
    leader_lane_y = header_h + 742
    for key, lp, sub, bbox, side in pill_entries:
        px0, py0, px1, py1 = bbox
        cx_p = (px0 + px1) // 2
        if side == "above":
            tx, ty = lp["top_px"]
            ty_adj = ty - 8
            # from pill bottom center to prop top
            dr.line([(cx_p, py1), (cx_p, min(ty_adj, py1 + 36))], fill=(230, 194, 74), width=2)
            dr.line([(cx_p, min(ty_adj, py1 + 36)), (tx, ty_adj)], fill=(230, 194, 74), width=2)
            dr.ellipse([tx - 4, ty_adj - 4, tx + 4, ty_adj + 4], fill=(230, 194, 74))
        else:
            tx, ty = lp["base_px"]
            ty_adj = ty + 8
            # Route up from pill top center to lane_y, then to prop base with neat elbow
            if py0 > leader_lane_y + 10:
                dr.line([(cx_p, py0), (cx_p, leader_lane_y)], fill=(230, 194, 74), width=2)
                dr.line([(cx_p, leader_lane_y), (tx, leader_lane_y)], fill=(230, 194, 74), width=2)
                dr.line([(tx, leader_lane_y), (tx, ty_adj)], fill=(230, 194, 74), width=2)
            else:
                dr.line([(cx_p, py0), (cx_p, ty_adj)], fill=(230, 194, 74), width=2)
                dr.line([(cx_p, ty_adj), (tx, ty_adj)], fill=(230, 194, 74), width=2)
            dr.ellipse([tx - 4, ty_adj - 4, tx + 4, ty_adj + 4], fill=(230, 194, 74))

    # Draw all pills on top of leader lines
    for key, lp, sub, bbox, side in pill_entries:
        draw_pill((bbox[0] + bbox[2]) * 0.5, bbox[1], lp["label"], sub)

    # Footer bar
    fy = header_h + H
    dr.rectangle([0, fy, W, fy + footer_h], fill=(16, 26, 40))
    dr.rectangle([0, fy, W, fy + 4], fill=(146, 26, 28))
    dr.text((38, fy + 16),
            "Builders: Bus Shelter (BLEND glass) | NVV H-Pylon | Deutsche Post (Leerung) | Glass Bank 16-seg (Weiss/Braun/Gruen) | Park Bench | Hex Planter (Alpha Shrub) | StVO Bollards | Parkscheinautomat",
            fill=(214, 222, 232), font=_load_font(17, bold=False))
    dr.text((38, fy + 42),
            "Hard-gates: local z = 0.00 m  |  0 baked 3D trees  |  baseline SOF0 JPEG / PNG  |  0 WebP  |  0 Draco  |  0 SOF2  |  0 Cyrillic",
            fill=(234, 198, 88), font=_load_font(16, bold=True))

    _save_baseline_jpeg(sheet, out_sheet, quality=93)
    try:
        os.remove(tmp_png)
    except OSError:
        pass
    return label_px


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    scene, placements = build_catalog_scene()
    orig_sz, final_sz = export_catalog_glb(scene, OUT_GLB, max_mib=3.45)
    report = audit_glb(scene, OUT_GLB, max_mib=3.45)

    print("=" * 78)
    print("  FURNITURE DE CATALOG VERIFICATION REPORT (ROUND 2)")
    print("=" * 78)
    print(f"  GLB path          : {OUT_GLB}")
    print(f"  Size              : {report['size_mib']:.4f} MiB (<= 3.45 MiB, raw {orig_sz/1048576.0:.3f} MiB)")
    print(f"  Geometry          : {report['verts']} verts | {report['faces']} faces | {report['tris']} tris")
    print(f"  Materials/Images  : {report['materials']} mats | {report['images']} imgs ({report['pngs']} PNG, {report['jpgs']} JPG)")
    print(f"  Hard Gates        : SOF2={report['sof2_count']} WebP={report['webp_count']} Draco={report['draco_used']} Cyrillic={report['cyrillic']} baked_trees={report['baked_trees']}")
    print(f"  Material Checks   : alpha_MASK={report['alpha_mask_mats']} alpha_BLEND={report['alpha_blend_mats']} normal_mats={report['normal_mats']}")
    print(f"  BusShelterGlassDE : {report['bus_shelter_glass']}")
    print(f"  PlanterShrub MASK : {report['planter_shrub_mask_ok']}")
    print(f"  Grounding         : max_levitation={report['max_levitation_m']:.5f} m | mesh_z=[{report['mesh_min_z_m']:.4f}, {report['mesh_max_z_m']:.4f}]")
    print(f"  Props             : {report['prop_anchors']} anchors")
    for pl in placements:
        print(f"    - {pl['key']:<14s} tris={pl['tris']:<5d} min_z={pl['min_z']:.4f} height={pl['height']}")
    print(f"  OVERALL           : {'PASS' if report['ok'] else 'FAIL'}")
    if report["errors"]:
        for e in report["errors"]:
            print("    ERROR:", e)
    print("=" * 78)

    with open(OUT_MANIFEST, "w", encoding="utf-8") as f:
        json.dump({
            "report": report,
            "placements": placements,
        }, f, indent=2, ensure_ascii=True)

    if not report["ok"]:
        sys.exit(1)

    label_px = render_studio_catalog(scene, placements, OUT_GLB, OUT_RAW, OUT_SHEET)
    print(f"  Raw render JPEG   : {OUT_RAW}")
    print(f"  Catalog Sheet JPG : {OUT_SHEET}")
    print(f"  Projected labels  : {len(label_px)}")


if __name__ == "__main__":
    main()
