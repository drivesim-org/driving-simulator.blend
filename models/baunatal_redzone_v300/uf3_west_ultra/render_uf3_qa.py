#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Realistic Sunlit + Side-by-Side Comparison QA Renderer for UF-3 West Baunatal.
Imports ALL 6 ACTUAL deployed UF-3 GLBs from docs/game_assets/landmarks/ over
Poly Haven PBR-textured live FSB terrain, asphalt roads, sidewalks & markings,
renders with crisp sun shadows + Ambient Occlusion + PBR normal/roughness shading,
and composes 4 mandatory QHD (2560x1440) inspection sheets into redzone_uf3_qa/:
  1. 01_uf3_side_by_side_beetle_roundabout.png
     - Top: LEFT = real step_21_shot_1.png, RIGHT = exact SW car-POV 3D render
     - Bottom: LEFT = close-up of 3 smooth sculpted 3D VW Beetles + board-formed concrete portal,
               RIGHT = NE Stone-Wall Roundabout + Altenritter Overpass
  2. 02_uf3_side_by_side_eks_busbay.png
     - Top: LEFT = real step_82_shot_1.png, RIGHT = exact EKS Bus Bay car-POV 3D render
     - Bottom: LEFT = Sporthalle (33 FEA) + EKS red/charcoal wings + grassy berm,
               RIGHT = Parkstadion South Gatehouse (red_brick_03 + white canopy + planters + turnstiles)
  3. 03_uf3_side_by_side_genohotel.png
     - Top: LEFT = real step_53_shot_1.png, RIGHT = exact Schulze-Delitzsch-Str car-POV 3D render
     - Bottom: LEFT = 4-Way Signalized Junction + GenoHotel SW Glass Curtain-Wall Pavilion,
               RIGHT = Glatzer Str. 2.2m Ivy-Draped Noise Barrier Wall
  4. 04_uf3_dusk_night_pbr.png
     - Full 2560x1440 dusk/night proving glass-only warm glow on THA7WindowAtlasDE
       while walls, spandrels, roofs & GarageDoorSteelDE stay 0.0 lit.

Run strictly via:
  /home/user/.local/bin/drivesim-run blender -- blender --background -t 2 --python-exit-code 1 \
      --python /home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300/uf3_west_ultra/render_uf3_qa.py
"""

import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import bmesh
import bpy
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = os.path.dirname(BASE_DIR)
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
for _p in (REDZONE_DIR, V300_DIR, BASE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

MANIFEST_JSON = os.path.join(BASE_DIR, "uf3_manifest.json")
SV_DIR = "/home/user/baunatal_sv_refs/01_west_parkstadion_genohotel_eks"
OUT_QA_DIR = "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_uf3_qa"
RAW_DIR = os.path.join(BASE_DIR, "qa_raw")
os.makedirs(OUT_QA_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)


def _clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _make_solid(name, rgb, rough=0.84, spec=0.20):
    m = bpy.data.materials.new(name)
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def _setup_eevee(scene, width=1280, height=720, samples=32, exposure=-1.25):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
        if hasattr(scene.eevee, "gtao_distance"):
            scene.eevee.gtao_distance = 1.6
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
        if hasattr(scene.eevee, "shadow_resolution_scale"):
            scene.eevee.shadow_resolution_scale = 1.0
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    if hasattr(scene.view_settings, "look"):
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = exposure


def _setup_sunlit_day(scene, sun_elev_deg=34.0, sun_azim_deg=145.0):
    world = bpy.data.worlds.new("UF3DayWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.65
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        sky_enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("NISHITA", "MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "PREETHAM"):
            if cand in sky_enums:
                sky.sky_type = cand
                break
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(sun_elev_deg)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(sun_azim_deg)
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Strong crisp directional sun with sharp shadows!
    sun_d = bpy.data.lights.new("SunKey", type="SUN")
    sun_d.energy = 6.2
    sun_d.color = (1.0, 0.96, 0.88)
    sun_d.angle = math.radians(0.8)
    if hasattr(sun_d, "use_shadow"):
        sun_d.use_shadow = True
    sun_o = bpy.data.objects.new("SunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(90.0 - sun_elev_deg), 0.0, math.radians(sun_azim_deg))
    return sun_o


def _setup_dusk_lighting(scene):
    world = bpy.data.worlds.new("UF3DuskWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.045, 0.068, 0.138, 1.0)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (0.010, 0.020, 0.052, 1.0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.72
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    moon_d = bpy.data.lights.new("MoonKey", type="SUN")
    moon_d.energy = 0.45
    moon_d.color = (0.58, 0.72, 1.0)
    moon_o = bpy.data.objects.new("MoonKey", moon_d)
    scene.collection.objects.link(moon_o)
    moon_o.rotation_euler = (math.radians(56.0), 0.0, math.radians(215.0))


def _apply_glass_only_night_shader():
    applied = 0
    for mat in bpy.data.materials:
        if not (mat.name == "THA7WindowAtlasDE" or mat.name.startswith("THA7WindowAtlasDE.")):
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        img_node = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if bsdf is None or img_node is None:
            continue
        bw = nt.nodes.new("ShaderNodeRGBToBW")
        nt.links.new(img_node.outputs["Color"], bw.inputs["Color"])
        glass_mask = nt.nodes.new("ShaderNodeMapRange")
        glass_mask.clamp = True
        glass_mask.inputs["From Min"].default_value = 0.40
        glass_mask.inputs["From Max"].default_value = 0.24
        glass_mask.inputs["To Min"].default_value = 0.0
        glass_mask.inputs["To Max"].default_value = 1.0
        nt.links.new(bw.outputs["Val"], glass_mask.inputs["Value"])

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 0.34
        vor.inputs["Randomness"].default_value = 0.15
        nt.links.new(geom.outputs["Position"], vor.inputs["Vector"])
        sep_c = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(vor.outputs["Color"], sep_c.inputs["Color"])
        occ = nt.nodes.new("ShaderNodeMath")
        occ.operation = "GREATER_THAN"
        occ.inputs[1].default_value = 0.35
        nt.links.new(sep_c.outputs["Red"], occ.inputs[0])

        m1 = nt.nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        nt.links.new(glass_mask.outputs["Result"], m1.inputs[0])
        nt.links.new(occ.outputs["Value"], m1.inputs[1])
        m_str = nt.nodes.new("ShaderNodeMath")
        m_str.operation = "MULTIPLY"
        m_str.inputs[1].default_value = 4.8
        nt.links.new(m1.outputs["Value"], m_str.inputs[0])

        col_ramp = nt.nodes.new("ShaderNodeValToRGB")
        col_ramp.color_ramp.elements[0].position = 0.0
        col_ramp.color_ramp.elements[0].color = (1.0, 0.68, 0.30, 1.0)
        col_ramp.color_ramp.elements[1].position = 1.0
        col_ramp.color_ramp.elements[1].color = (1.0, 0.84, 0.56, 1.0)
        nt.links.new(sep_c.outputs["Green"], col_ramp.inputs["Fac"])

        nt.links.new(col_ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(m_str.outputs["Value"], bsdf.inputs["Emission Strength"])
        applied += 1
    print(f"  Applied DriveSim glass-only night shader strictly to {applied} THA7WindowAtlasDE material(s).")


def _build_fsb_ground_pbr(scene, tiles, roi):
    """Build live FSB terrain, asphalt roads, sidewalks & markings using real Poly Haven PBR maps!"""
    rx0, rx1, rz0, rz1 = roi
    mat_grass = upk.make_polyhaven_pbr_mat(
        "FSB_GrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg",
        base_color_factor=(0.82, 0.90, 0.72, 1.0), roughness=0.92, normal_strength=0.95, max_dim=512,
    )
    mat_asph = upk.make_polyhaven_pbr_mat(
        "FSB_AsphaltPBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.76, 0.77, 0.79, 1.0), normal_strength=0.80, max_dim=512,
    )
    mat_side = upk.make_polyhaven_pbr_mat(
        "FSB_SidewalkPBR", "rectangular_paving_diff.jpg", "rectangular_paving_nor.jpg", "rectangular_paving_rough.jpg",
        base_color_factor=(0.88, 0.87, 0.85, 1.0), normal_strength=0.85, max_dim=512,
    )
    mat_mark = _make_solid("FSB_RoadMark", (0.90, 0.90, 0.87), rough=0.70, spec=0.22)
    for m in (mat_grass, mat_asph, mat_side):
        m.use_backface_culling = False

    def to_b(wx, wy, wz):
        return Vector((wx, -wz, wy))

    # 1. Terrain mesh with world-planar UVs
    bm_t = bmesh.new()
    uv_t = bm_t.loops.layers.uv.new("UVMap")
    for ix, iz in tiles:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz = float(hdr["cx"]), float(hdr["cz"])
        size = float(hdr.get("size", 500.0))
        ng = int(hdr.get("terrainN", 101))
        step = size / (ng - 1)
        tmin = float(hdr.get("terrainMin", hdr["yBase"]))
        tscale = float(hdr.get("terrainScale", 0.04))
        hgt = (tmin + fsu._decode_section(payload, secs["hgt"]).astype(np.float64) * tscale).reshape(ng, ng)
        tx0, tz0 = tcx - size * 0.5, tcz - size * 0.5
        i0 = max(0, int(math.floor((rx0 - tx0) / step)) - 1)
        i1 = min(ng - 1, int(math.ceil((rx1 - tx0) / step)) + 1)
        j0 = max(0, int(math.floor((rz0 - tz0) / step)) - 1)
        j1 = min(ng - 1, int(math.ceil((rz1 - tz0) / step)) + 1)
        if i1 <= i0 or j1 <= j0:
            continue
        vg = {}
        for j in range(j0, j1 + 1):
            wz = tz0 + j * step
            for i in range(i0, i1 + 1):
                wx = tx0 + i * step
                vg[(i, j)] = bm_t.verts.new(to_b(wx, float(hgt[j, i]) - 0.05, wz))
        for j in range(j0, j1):
            for i in range(i0, i1):
                f = bm_t.faces.new((vg[(i, j)], vg[(i + 1, j)], vg[(i + 1, j + 1)], vg[(i, j + 1)]))
                f.smooth = True
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uv_t].uv = (co.x * 0.22, co.y * 0.22)
    mt = bpy.data.meshes.new("FSB_Terrain")
    bm_t.to_mesh(mt)
    bm_t.free()
    mt.materials.append(mat_grass)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Terrain", mt))

    # 2. Roads & sidewalks with world-planar UVs
    bm_r = bmesh.new()
    uv_r = bm_r.loops.layers.uv.new("UVMap")
    bm_m = bmesh.new()
    for ix, iz in tiles:
        p = os.path.join(fsu.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        gi = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga = fsu._decode_section(payload, secs["ground_a8"])
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        for k in range(len(gi)):
            m = int(ga[gi[k, 0]])
            if m not in (0, 2, 8):
                continue
            tri = gi[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            dz_b = 0.02 if m == 0 else 0.0
            try:
                f = bm_r.faces.new((
                    bm_r.verts.new(to_b(float(xs[0]), float(ys[0]) + dz_b, float(zs[0]))),
                    bm_r.verts.new(to_b(float(xs[1]), float(ys[1]) + dz_b, float(zs[1]))),
                    bm_r.verts.new(to_b(float(xs[2]), float(ys[2]) + dz_b, float(zs[2]))),
                ))
                f.material_index = 0 if m in (0, 2) else 1
                uv_s = 0.18 if f.material_index == 0 else 0.34
                for lp in f.loops:
                    co = lp.vert.co
                    lp[uv_r].uv = (co.x * uv_s, co.y * uv_s)
            except ValueError:
                pass
        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            mwx = tcx + mp[:, 0] * 0.02
            mwy = yb + mp[:, 1] * 0.01
            mwz = tcz + mp[:, 2] * 0.02
            for tri in mi:
                xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                    continue
                try:
                    bm_m.faces.new((
                        bm_m.verts.new(to_b(float(xs[0]), float(ys[0]) + 0.036, float(zs[0]))),
                        bm_m.verts.new(to_b(float(xs[1]), float(ys[1]) + 0.036, float(zs[1]))),
                        bm_m.verts.new(to_b(float(xs[2]), float(ys[2]) + 0.036, float(zs[2]))),
                    ))
                except ValueError:
                    pass
    mr = bpy.data.meshes.new("FSB_Roads")
    bm_r.to_mesh(mr)
    bm_r.free()
    mr.materials.append(mat_asph)
    mr.materials.append(mat_side)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Roads", mr))

    mm = bpy.data.meshes.new("FSB_Marks")
    bm_m.to_mesh(mm)
    bm_m.free()
    mm.materials.append(mat_mark)
    scene.collection.objects.link(bpy.data.objects.new("FSB_Marks", mm))


def _import_deployed_uf3_glbs(manifest, ts):
    for sid, sec in manifest["sectors"].items():
        glb_path = os.path.join(rc.LANDMARKS_DIR, f"{sid}.glb")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=glb_path)
        after = set(bpy.data.objects) - before
        ax, az = float(sec["anchor"][0]), float(sec["anchor"][1])
        ay = ts.hgt_at(ax, az)
        for obj in after:
            if obj.parent is None:
                obj.location += Vector((ax, -az, ay))


def _render_cam(scene, cam_pos_world, tgt_pos_world, lens, out_path):
    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = lens
    cam_d.clip_start = 0.2
    cam_d.clip_end = 2500.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    c_b = Vector((cam_pos_world[0], -cam_pos_world[2], cam_pos_world[1]))
    t_b = Vector((tgt_pos_world[0], -tgt_pos_world[2], tgt_pos_world[1]))
    cam_o.location = c_b
    cam_o.rotation_euler = (t_b - c_b).normalized().to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam_o, do_unlink=True)
    print(f"  Rendered raw view: {os.path.basename(out_path)}")


def _load_font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _compose_2x2_sheet(out_path, title, panels):
    """
    Compose a crisp 2560x1440 comparison sheet:
      panels = [(img_path, label), (img_path, label), (img_path, label), (img_path, label)]
    Top row = Side-by-side REAL Google Street View vs EXACT SAME POV UF-3 3D Render!
    Bottom row = 2 close-up / adjacent landmark 3D detail renders!
    """
    W, H = 2560, 1440
    canvas = Image.new("RGB", (W, H), (18, 22, 28))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(28)
    f_lbl = _load_font(21)

    # Top banner (44px)
    draw.rectangle([0, 0, W - 1, 44], fill=(24, 30, 40))
    draw.text((22, 7), title, font=f_title, fill=(240, 244, 248))

    # 2x2 grid: each cell 1264 x 684 with 10px margin + 30px caption bar
    pw, ph = 1264, 650
    coords = [
        (10, 52), (1286, 52),
        (10, 746), (1286, 746),
    ]
    for (x0, y0), (img_p, lbl) in zip(coords, panels):
        # Caption strip
        draw.rectangle([x0, y0, x0 + pw - 1, y0 + 30], fill=(32, 40, 52))
        draw.text((x0 + 12, y0 + 4), lbl, font=f_lbl, fill=(235, 240, 246))
        # Fit image preserving aspect ratio cleanly (center crop to fill cleanly)
        im = Image.open(img_p).convert("RGB")
        iw, ih = im.size
        target_ar = pw / float(ph)
        src_ar = iw / float(ih)
        if src_ar > target_ar:
            new_w = int(round(ih * target_ar))
            off = (iw - new_w) // 2
            im = im.crop((off, 0, off + new_w, ih))
        else:
            new_h = int(round(iw / target_ar))
            off = (ih - new_h) // 2
            im = im.crop((0, off, iw, off + new_h))
        im = im.resize((pw, ph), Image.LANCZOS)
        canvas.paste(im, (x0, y0 + 32))
        draw.rectangle([x0, y0, x0 + pw - 1, y0 + 32 + ph - 1], outline=(72, 84, 102), width=2)

    canvas.save(out_path, format="PNG", optimize=True)
    print(f"SAVED QA SHEET: {out_path}")


def main():
    with open(MANIFEST_JSON, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    tiles = rc.ZONES["Z1"]["tiles"]
    roi = (-475.0, 175.0, -830.0, -100.0)
    ts = fsu.FSBSurfaceSampler(tiles, -200.0, -500.0, roi=roi)

    # --- DAYTIME SUNLIT SCENE (1280x660 panel renders for 2560x1440 side-by-side sheets) ---
    _clear_scene()
    scene = bpy.context.scene
    _setup_eevee(scene, width=1280, height=660, samples=28, exposure=-1.55)
    sun_o = _setup_sunlit_day(scene, sun_elev_deg=34.0, sun_azim_deg=155.0)
    _build_fsb_ground_pbr(scene, tiles, roi)
    _import_deployed_uf3_glbs(manifest, ts)

    # 1A. NW VW-Beetle Roundabout exact SW car POV (matching step_21_shot_1.png!)
    r1_cam = (-372.5, ts.surface_y(-372.5, -697.0, mode="road") + 1.55, -697.0)
    r1_tgt = (-358.0, ts.hgt_at(-358.0, -707.5) + 2.0, -707.5)
    p_beetle_pov = os.path.join(RAW_DIR, "uf3_beetle_pov.png")
    _render_cam(scene, r1_cam, r1_tgt, lens=22.0, out_path=p_beetle_pov)

    # 1B. Close-up of the 3 smooth sculpted 3D VW Beetles + Board-Formed Concrete Portal!
    r1c_cam = (-367.5, ts.hgt_at(-367.5, -699.8) + 2.45, -699.8)
    r1c_tgt = (-359.0, ts.hgt_at(-359.0, -707.0) + 2.15, -707.0)
    p_beetle_cu = os.path.join(RAW_DIR, "uf3_beetle_closeup.png")
    _render_cam(scene, r1c_cam, r1c_tgt, lens=30.0, out_path=p_beetle_cu)

    # 1C. NE Stone-Wall Roundabout + Altenritter Overpass
    r2_cam = (-134.0, ts.surface_y(-134.0, -673.0, mode="road") + 2.0, -673.0)
    r2_tgt = (-116.0, ts.hgt_at(-116.0, -676.8) + 1.4, -676.8)
    p_stone_rb = os.path.join(RAW_DIR, "uf3_ne_stone_rb.png")
    _render_cam(scene, r2_cam, r2_tgt, lens=26.0, out_path=p_stone_rb)

    # 2A. EKS Bus Bay exact car POV looking SOUTH (matching step_82_shot_1.png!)
    # Sun angled from SE so vertical-picket guardrail casts dramatic diagonal shadows across asphalt!
    sun_o.rotation_euler = (math.radians(52.0), 0.0, math.radians(125.0))
    e1_cam = (-230.2, ts.surface_y(-230.2, -347.5, mode="road") + 1.60, -347.5)
    e1_tgt = (-227.0, ts.hgt_at(-227.0, -304.0) + 4.2, -304.0)
    p_eks_bus = os.path.join(RAW_DIR, "uf3_eks_busbay.png")
    _render_cam(scene, e1_cam, e1_tgt, lens=20.0, out_path=p_eks_bus)

    # 2B. Sporthalle (33 FEA) + Grassy Berm + EKS Terracotta Red Wing behind (matching step_82.png!)
    e2_cam = (-92.0, ts.surface_y(-92.0, -356.5, mode="road") + 1.65, -356.5)
    e2_tgt = (-96.0, ts.hgt_at(-96.0, -310.0) + 5.0, -310.0)
    p_sporthalle = os.path.join(RAW_DIR, "uf3_sporthalle.png")
    _render_cam(scene, e2_cam, e2_tgt, lens=22.0, out_path=p_sporthalle)

    # 2C. Parkstadion South Gatehouse (red_brick_03 + white canopy soffit + turnstiles + 6-sided planters — matching step_93_shot_1.png!)
    sun_o.rotation_euler = (math.radians(54.0), 0.0, math.radians(195.0))
    e3_cam = (12.0, ts.surface_y(12.0, -352.0, mode="road") + 1.65, -352.0)
    e3_tgt = (16.0, ts.hgt_at(16.0, -384.0) + 3.2, -384.0)
    p_gatehouse = os.path.join(RAW_DIR, "uf3_parkstadion_gate.png")
    _render_cam(scene, e3_cam, e3_tgt, lens=23.0, out_path=p_gatehouse)

    # 3A. GenoHotel Baunatal exact Schulze-Delitzsch-Strasse car POV looking WEST (matching step_53_shot_1.png!)
    sun_o.rotation_euler = (math.radians(54.0), 0.0, math.radians(160.0))
    g1_cam = (-358.5, ts.surface_y(-358.5, -472.5, mode="road") + 1.65, -472.5)
    g1_tgt = (-406.0, ts.hgt_at(-406.0, -473.0) + 4.8, -473.0)
    p_geno_pov = os.path.join(RAW_DIR, "uf3_genohotel_pov.png")
    _render_cam(scene, g1_cam, g1_tgt, lens=22.0, out_path=p_geno_pov)

    # 3B. 4-Way Signalized Junction + GenoHotel SW Glass Curtain-Wall Pavilion (matching step_58_shot_1.png!)
    g2_cam = (-364.0, ts.surface_y(-364.0, -334.0, mode="road") + 1.65, -334.0)
    g2_tgt = (-395.0, ts.hgt_at(-395.0, -365.0) + 4.6, -365.0)
    p_junc_sw = os.path.join(RAW_DIR, "uf3_junc_sw_pavilion.png")
    _render_cam(scene, g2_cam, g2_tgt, lens=21.0, out_path=p_junc_sw)

    # 3C. Glatzer Strasse 2.2m Ivy-Draped Noise Barrier Wall (matching step_68_shot_2.png!)
    g3_cam = (-325.0, ts.surface_y(-325.0, -248.0, mode="road") + 1.60, -248.0)
    g3_tgt = (-338.0, ts.hgt_at(-338.0, -252.0) + 1.6, -252.0)
    p_noise_wall = os.path.join(RAW_DIR, "uf3_glatzer_ivy_wall.png")
    _render_cam(scene, g3_cam, g3_tgt, lens=24.0, out_path=p_noise_wall)

    # Compose the 3 Mandatory 2560x1440 SIDE-BY-SIDE Comparison Sheets!
    _compose_2x2_sheet(
        os.path.join(OUT_QA_DIR, "01_uf3_side_by_side_beetle_roundabout.png"),
        "UF-3 SIDE-BY-SIDE QA 01: NW VW-BEETLE ROUNDABOUT (51.2590, 9.3963) & NE STONE ROUNDABOUT",
        [
            (os.path.join(SV_DIR, "step_21_shot_1.png"), "REAL GOOGLE STREET VIEW (step_21_shot_1.png)"),
            (p_beetle_pov, "UF-3 3D ULTRA-FIDELITY RENDER (Exact SW Car POV, Poly Haven PBR + 3 Smooth Beetles)"),
            (p_beetle_cu, "UF-3 CLOSE-UP: 3 Smooth Sculpted VW Beetles + Board-Formed Concrete Portal + Grass Dome"),
            (p_stone_rb, "UF-3 DETAIL: NE Stone-Wall Roundabout (stone_wall_04 PBR + Organic Shrubs + Boulders)"),
        ],
    )
    _compose_2x2_sheet(
        os.path.join(OUT_QA_DIR, "02_uf3_side_by_side_eks_busbay.png"),
        "UF-3 SIDE-BY-SIDE QA 02: ERICH-KAESTNER-SCHULE BUS BAY, SPORTHALLE & PARKSTADION GATEHOUSE",
        [
            (os.path.join(SV_DIR, "step_82_shot_1.png"), "REAL GOOGLE STREET VIEW (step_82_shot_1.png)"),
            (p_eks_bus, "UF-3 3D ULTRA-FIDELITY RENDER (Brushed-Alu EKS Pylon, 3D Guardrails, Bike Racks, H & Z283)"),
            (p_sporthalle, "UF-3 DETAIL: Sporthalle 33 FEA (Dark Concrete PBR + White Corrugated Hall + Grass Berm)"),
            (p_gatehouse, "UF-3 DETAIL: Parkstadion South Gatehouse (red_brick_03 + Canopy Soffit + Planters + Turnstiles)"),
        ],
    )
    _compose_2x2_sheet(
        os.path.join(OUT_QA_DIR, "03_uf3_side_by_side_genohotel.png"),
        "UF-3 SIDE-BY-SIDE QA 03: GENOHOTEL BAUNATAL, 4-WAY SIGNALIZED JUNCTION & IVY NOISE BARRIER",
        [
            (os.path.join(SV_DIR, "step_53_shot_1.png"), "REAL GOOGLE STREET VIEW (step_53_shot_1.png)"),
            (p_geno_pov, "UF-3 3D ULTRA-FIDELITY RENDER (Rotunda + 2F Drum + Organic Hedges + Sign + Leitpfosten)"),
            (p_junc_sw, "UF-3 DETAIL: 4-Way Cantilevered Traffic Lights + GenoHotel SW Glass Curtain-Wall Pavilion"),
            (p_noise_wall, "UF-3 DETAIL: Glatzer Str. 2.2m Noise Wall (Concrete + Timber Slats + Alpha-MASK Ivy Curtains)"),
        ],
    )

    # --- SHOT 4: FULL QHD (2560x1440) DUSK / NIGHT GLASS-ONLY ILLUMINATION QA ---
    _clear_scene()
    scene = bpy.context.scene
    _setup_eevee(scene, width=2560, height=1440, samples=26, exposure=-0.35)
    _setup_dusk_lighting(scene)
    _build_fsb_ground_pbr(scene, tiles, roi)
    _import_deployed_uf3_glbs(manifest, ts)
    _apply_glass_only_night_shader()

    # Dusk POV framing GenoHotel Rotunda + Main Wing + SW Glass Curtain-Wall Pavilion + 4-way junction!
    n_cam = (-344.0, ts.surface_y(-344.0, -455.0, mode="road") + 4.2, -455.0)
    n_tgt = (-404.0, ts.hgt_at(-404.0, -430.0) + 4.5, -430.0)
    out_night = os.path.join(OUT_QA_DIR, "04_uf3_dusk_night_pbr.png")
    _render_cam(scene, n_cam, n_tgt, lens=24.0, out_path=out_night)
    print(f"SAVED DUSK QA: {out_night}")


if __name__ == "__main__":
    main()
