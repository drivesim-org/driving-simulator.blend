#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Photorealistic Sunlit + Shadow + PBR QHD (2560x1440) QA Renderer for UF-1
(Big Eastern Roundabout & Hotel Scirocco, Baunatal Red Zone v3.0.0).

Imports live FSB terrain + PBR-shaded FSB asphalt roads + FSB lane/crosswalk markings +
both UF-1 GLBs + surrounding trimmed Z4 GLBs at exact groundAnchor coordinates, and renders:
  1. 01_uf1_side_by_side_scirocco.png      - 2560x1440 SIDE-BY-SIDE (LEFT: real step_103.png, RIGHT: exact-FOV 3D render)
     (+ 01b_uf1_full_scirocco_pov.png full-frame QHD)
  2. 02_uf1_closeup_scirocco_frontage.png  - 2560x1440 close-up of VW Scirocco II, ribs, portholes, brick wall, wrought-iron fence, lanterns, sidewalk, curb & gully
  3. 03_uf1_aerial_roundabout_square_meter.png - 2560x1440 oblique aerial over every square metre of roundabout & all 4 corner blocks
  4. 04_uf1_dusk_night_pbr.png             - 2560x1440 dusk/night proving glass-only THA7WindowAtlasDE warm glow (0 wall/spandrel glow!)

Supports CLI arg: --only=1,2,3,4
Strictly English/German (ZERO Cyrillic).
"""

import gc
import math
import os
import sys
import numpy as np

import bmesh
import bpy
from mathutils import Vector

UF1_DIR = os.path.dirname(os.path.abspath(__file__))
REDZONE_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_redzone_v300"
V300_DIR = "/home/user/Documents/driving-simulator.blend/models/baunatal_v300"
GAME_LANDMARKS_DIR = "/home/user/Documents/driving-simulator.blend/docs/game_assets/landmarks"
QA_DIR = "/home/user/baunatal_sv_refs/08_prev_redzone_qa/redzone_uf1_qa"
REF_STEP103 = "/home/user/baunatal_sv_refs/04_northeast_scirocco_cineplex_altenbauna/step_103.png"
os.makedirs(QA_DIR, exist_ok=True)

for _sp in ("/home/user/.local/lib/python3.13/site-packages", "/usr/lib/python3/dist-packages"):
    if os.path.isdir(_sp) and _sp not in sys.path:
        sys.path.append(_sp)

for _p in (UF1_DIR, REDZONE_DIR, V300_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw, ImageFont
import redzone_common as rc
import baunatal_core_fsb_utils as fsu
import ultra_pbr_kit as upk

TILES = [(401, 398), (402, 398), (401, 399), (402, 399), (402, 400)]
SCENE_OX, SCENE_OZ, SCENE_Y0 = 1071.9, -341.35, 205.0

GLB_ANCHORS = {
    "uf1_hotel_scirocco_corners.glb":      (1098.0, -340.0),
    "uf1_east_roundabout_streetscape.glb": (1071.9, -341.35),
    "bz_z4_nordhoff_scirocco.glb":         (1135.0, -370.0),
    "bz_z4_streetscape_roundabouts.glb":   (1050.0, -490.0),
    "bz_z4_europaplatz_cineplex_aral.glb": (855.0, -355.0),
}


def w2b(wx, wz, wy):
    return Vector((wx - SCENE_OX, -(wz - SCENE_OZ), wy - SCENE_Y0))


def _solid_mat(name, rgb, rough=0.82, spec=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = spec
    return m


def build_fsb_context(roi):
    rx0, rx1, rz0, rz1 = roi
    # Real Poly Haven PBR asphalt & grass for realistic QA road context!
    m_asph = upk.make_polyhaven_pbr_mat(
        "QA_FSB_AsphaltPBR", "asphalt_02_diff.jpg", "asphalt_02_nor.jpg", "asphalt_02_rough.jpg",
        base_color_factor=(0.36, 0.37, 0.39, 1.0), roughness=0.78, normal_strength=0.65,
    )
    m_asph.use_backface_culling = False
    m_path = _solid_mat("QA_FSB_Sidewalk", (0.34, 0.33, 0.31), 0.88, 0.16)
    m_grass = upk.make_polyhaven_pbr_mat(
        "QA_FSB_GrassPBR", "park_grass_diff.jpg", "park_grass_nor.jpg", None,
        base_color_factor=(0.45, 0.56, 0.32, 1.0), roughness=0.92, normal_strength=0.65,
    )
    m_grass.use_backface_culling = False
    m_mark = _solid_mat("QA_FSB_Marking", (0.86, 0.86, 0.84), 0.70, 0.22)
    mats = [m_asph, m_path, m_grass, m_mark]

    ts_bg = fsu.FSBSurfaceSampler(TILES, SCENE_OX, SCENE_OZ, roi=roi, cell_size=4.5)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    nx = max(18, min(72, int((rx1 - rx0) / 8.0)))
    nz = max(18, min(72, int((rz1 - rz0) / 8.0)))
    gx = np.linspace(rx0, rx1, nx)
    gz = np.linspace(rz0, rz1, nz)
    gv = [[bm.verts.new(w2b(float(x), float(z), ts_bg.hgt_at(float(x), float(z)) - 0.08)) for x in gx] for z in gz]
    for j in range(nz - 1):
        for i in range(nx - 1):
            f = bm.faces.new((gv[j + 1][i], gv[j + 1][i + 1], gv[j][i + 1], gv[j][i]))
            f.material_index = 2
            for lp in f.loops:
                v = lp.vert.co
                lp[uv_layer].uv = (v.x / 5.0, v.y / 5.0)

    for ix, iz in TILES:
        p = os.path.join(rc.FSB_CACHE, f"{ix}_{iz}.fsb")
        if not os.path.exists(p):
            continue
        hdr, payload = fsu._read_fsb(p)
        secs = hdr["sections"]
        tcx, tcz, yb = float(hdr["cx"]), float(hdr["cz"]), float(hdr["yBase"])
        gp = fsu._decode_section(payload, secs["ground_pos"]).reshape(-1, 3)
        wx = tcx + gp[:, 0] * 0.02
        wy = yb + gp[:, 1] * 0.01
        wz = tcz + gp[:, 2] * 0.02
        gidx = fsu._decode_section(payload, secs["ground_idx"]).reshape(-1, 3)
        ga8 = fsu._decode_section(payload, secs["ground_a8"])
        mats_g = ga8[gidx[:, 0]]
        for k in range(len(gidx)):
            m = int(mats_g[k])
            if m not in (0, 2):
                continue
            tri = gidx[k]
            xs, ys, zs = wx[tri], wy[tri], wz[tri]
            if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                continue
            mi = 0 if m == 0 else 1
            zo = 0.0 if m == 0 else -0.02
            try:
                f = bm.faces.new((
                    bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]) + zo)),
                    bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]) + zo)),
                    bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]) + zo)),
                ))
                f.material_index = mi
                for lp in f.loops:
                    v = lp.vert.co
                    lp[uv_layer].uv = (v.x / 4.0, v.y / 4.0)
            except ValueError:
                pass

        if "mark_pos" in secs and "mark_idx" in secs:
            mp = fsu._decode_section(payload, secs["mark_pos"]).reshape(-1, 3)
            mi_arr = fsu._decode_section(payload, secs["mark_idx"]).reshape(-1, 3)
            if len(mi_arr) > 0:
                mwx = tcx + mp[:, 0] * 0.02
                mwy = yb + mp[:, 1] * 0.01 + 0.025
                mwz = tcz + mp[:, 2] * 0.02
                for tri in mi_arr:
                    xs, ys, zs = mwx[tri], mwy[tri], mwz[tri]
                    if xs.max() < rx0 or xs.min() > rx1 or zs.max() < rz0 or zs.min() > rz1:
                        continue
                    try:
                        f = bm.faces.new((
                            bm.verts.new(w2b(float(xs[0]), float(zs[0]), float(ys[0]))),
                            bm.verts.new(w2b(float(xs[1]), float(zs[1]), float(ys[1]))),
                            bm.verts.new(w2b(float(xs[2]), float(zs[2]), float(ys[2]))),
                        ))
                        f.material_index = 3
                    except ValueError:
                        pass

    mesh = bpy.data.meshes.new("FSB_Context_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("FSB_Context", mesh))
    return ts_bg


def import_glbs(ts, glb_list):
    for fname in glb_list:
        ax, az = GLB_ANCHORS[fname]
        p = os.path.join(GAME_LANDMARKS_DIR, fname)
        if not os.path.exists(p):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=p)
        new_objs = [o for o in bpy.data.objects if o not in before]
        wy = ts.hgt_at(ax, az)
        off = w2b(ax, az, wy)
        for o in new_objs:
            if o.parent is None:
                o.location += off


def setup_eevee(scene, res_x=2560, res_y=1440, exposure=-0.95, samples=32):
    engines = [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "shadow_pool_size"):
            try:
                scene.eevee.shadow_pool_size = "1024"
            except Exception:
                pass
        if hasattr(scene.eevee, "shadow_resolution_scale"):
            scene.eevee.shadow_resolution_scale = 1.0
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
        if hasattr(scene.eevee, "gtao_distance"):
            scene.eevee.gtao_distance = 1.4
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
        if hasattr(scene.eevee, "ray_tracing_options") and hasattr(scene.eevee.ray_tracing_options, "resolution_scale"):
            try:
                scene.eevee.ray_tracing_options.resolution_scale = "2"
            except Exception:
                pass
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    if scene.view_settings.view_transform == "AgX":
        try:
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            pass
    scene.view_settings.exposure = exposure


def setup_sunlit_day(scene, sun_elev_deg=29.0, sun_azim_deg=222.0):
    """Crisp afternoon raking sunlight casting dramatic real architectural shadows across Hotel Scirocco!"""
    world = bpy.data.worlds.new("UF1_SunlitDayWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.62
    sky = nt.nodes.new("ShaderNodeTexSky")
    if hasattr(sky, "sky_type"):
        sky_enums = [i.identifier for i in sky.bl_rna.properties["sky_type"].enum_items]
        for cand in ("NISHITA", "SINGLE_SCATTERING", "MULTIPLE_SCATTERING", "PREETHAM"):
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

    # Dedicated crisp physical SUN light (casts razor-sharp window reveal, rib, fence & curb shadows!)
    sun_d = bpy.data.lights.new("UF1_Sun", type="SUN")
    sun_d.energy = 4.6
    sun_d.color = (1.0, 0.95, 0.87)
    sun_d.angle = math.radians(1.1)
    if hasattr(sun_d, "use_shadow"):
        sun_d.use_shadow = True
    sun_o = bpy.data.objects.new("UF1_Sun", sun_d)
    bpy.context.collection.objects.link(sun_o)
    # Aim sun from SW-W raking across Hotel Scirocco's WNW facade so every rib, porthole & sill casts crisp shadow!
    elev = math.radians(sun_elev_deg)
    azim = math.radians(sun_azim_deg)
    sdir = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), -math.sin(elev)))
    sun_o.rotation_euler = sdir.to_track_quat("-Z", "Y").to_euler()


def setup_dusk_night_glass_glow(scene):
    """Dusk/night world + DriveSim's exact THA7WindowAtlasDE glass-only warm interior emission simulation."""
    world = bpy.data.worlds.new("UF1_DuskNightWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.025, 0.038, 0.075, 1.0)
    bg.inputs["Strength"].default_value = 0.52
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Soft cool twilight moon/sky directional light
    moon_d = bpy.data.lights.new("UF1_Twilight", type="SUN")
    moon_d.energy = 0.42
    moon_d.color = (0.58, 0.72, 1.0)
    moon_o = bpy.data.objects.new("UF1_Twilight", moon_d)
    bpy.context.collection.objects.link(moon_o)
    moon_o.rotation_euler = Vector((0.4, 0.3, -0.8)).to_track_quat("-Z", "Y").to_euler()

    # Subtle warm streetlamp point lights right under UF-1 streetlamp heads & garden lanterns!
    for lpos, energy in [
        ((1086.0, -315.5, 212.5), 1600.0),
        ((1099.5, -354.0, 212.5), 1600.0),
        ((1064.5, -365.0, 213.0), 1600.0),
        ((1092.5, -330.0, 206.6), 320.0),
    ]:
        pt_d = bpy.data.lights.new("UF1_LampGlow", type="POINT")
        pt_d.energy = energy
        pt_d.color = (1.0, 0.80, 0.48)
        pt_d.shadow_soft_size = 0.6
        pt_o = bpy.data.objects.new("UF1_LampGlow", pt_d)
        pt_o.location = w2b(lpos[0], lpos[1], lpos[2])
        bpy.context.collection.objects.link(pt_o)

    # Apply glass-only warm emission STRICTLY to THA7WindowAtlasDE (exact DriveSim LandmarkRenderer behavior!)
    for m in bpy.data.materials:
        if m.name.startswith("THA7WindowAtlasDE") and m.use_nodes:
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
            if bsdf and tex:
                # Mask out white PVC window frames (high brightness in atlas -> 0 glow!) so ONLY dark glass panes glow!
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
                inv = nt.nodes.new("ShaderNodeMapRange")
                inv.clamp = True
                inv.inputs["From Min"].default_value = 0.56
                inv.inputs["From Max"].default_value = 0.30
                inv.inputs["To Min"].default_value = 0.0
                inv.inputs["To Max"].default_value = 1.0
                nt.links.new(bw.outputs["Val"], inv.inputs["Value"])

                warm = nt.nodes.new("ShaderNodeMix")
                warm.data_type = "RGBA"
                warm.blend_type = "MULTIPLY"
                warm.inputs["Factor"].default_value = 1.0
                warm.inputs[6].default_value = (1.0, 0.68, 0.28, 1.0)
                nt.links.new(inv.outputs["Result"], warm.inputs[7])
                if "Emission Color" in bsdf.inputs:
                    nt.links.new(warm.outputs[2], bsdf.inputs["Emission Color"])
                    bsdf.inputs["Emission Strength"].default_value = 3.6


def set_camera(scene, cam_w, tgt_w, lens_mm=22.0):
    cam_d = bpy.data.cameras.new("QA_Cam")
    cam_d.lens = lens_mm
    cam_d.sensor_width = 36.0
    cam_d.clip_start = 0.2
    cam_d.clip_end = 1200.0
    cam_o = bpy.data.objects.new("QA_Cam", cam_d)
    bpy.context.collection.objects.link(cam_o)
    cam_o.location = w2b(*cam_w)
    direction = w2b(*tgt_w) - cam_o.location
    cam_o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_o


def make_side_by_side(ref_path, render_path, out_path):
    """Compose crisp 2560x1440 side-by-side comparison (LEFT = real Google Street View, RIGHT = our 3D render)."""
    W, H = 2560, 1440
    half_w = W // 2
    canvas = Image.new("RGB", (W, H), (22, 24, 28))

    def fit_cover(im, tw, th):
        sw, sh = im.size
        scale = max(tw / sw, th / sh)
        nw, nh = int(round(sw * scale)), int(round(sh * scale))
        im_r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0 = (nw - tw) // 2
        y0 = (nh - th) // 2
        return im_r.crop((x0, y0, x0 + tw, y0 + th))

    ref = Image.open(ref_path).convert("RGB")
    ren = Image.open(render_path).convert("RGB")
    # Crop Google UI top bar slightly only? No — keep full real step_103.png verbatim, cleanly fitted!
    canvas.paste(fit_cover(ref, half_w - 4, H), (0, 0))
    canvas.paste(fit_cover(ren, half_w - 4, H), (half_w + 4, 0))

    dr = ImageDraw.Draw(canvas)
    # Crisp vertical white divider + bottom labels
    dr.rectangle([half_w - 4, 0, half_w + 4, H], fill=(240, 240, 240))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    except Exception:
        font = ImageFont.load_default()
    for lx, txt, bg_col in [
        (28, "REAL GOOGLE STREET VIEW (step_103.png)", (24, 34, 52)),
        (half_w + 32, "UF-1 1:1 PBR 3D RENDER (Hotel Scirocco & Roundabout)", (24, 62, 42)),
    ]:
        dr.rounded_rectangle([lx - 12, H - 72, lx + 820, H - 16], radius=10, fill=bg_col)
        dr.text((lx, H - 62), txt, font=font, fill=(248, 248, 244))

    canvas.save(out_path, format="PNG")
    print("Wrote SIDE-BY-SIDE ->", out_path)


def render_shot(shot_id):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    roi = (935.0, 1210.0, -455.0, -225.0)
    ts = build_fsb_context(roi)
    import_glbs(ts, [
        "uf1_hotel_scirocco_corners.glb",
        "uf1_east_roundabout_streetscape.glb",
        "bz_z4_nordhoff_scirocco.glb",
        "bz_z4_streetscape_roundabouts.glb",
        "bz_z4_europaplatz_cineplex_aral.glb",
    ])

    if shot_id == 1:
        # EXACT step_103.png camera position (on circulating roundabout SE lane looking ESE at Hotel Scirocco!)
        # Camera at (1081.0, -337.2, y + 2.45m), wide-angle 18mm matching Street View!
        setup_eevee(scene, res_x=2560, res_y=1440, exposure=-0.85, samples=32)
        setup_sunlit_day(scene, sun_elev_deg=29.0, sun_azim_deg=224.0)
        y_cam = ts.surface_y(1081.0, -337.2, mode="max_ground") + 2.45
        y_tgt = ts.surface_y(1105.0, -330.0, mode="max_ground") + 5.2
        set_camera(scene, (1081.0, -337.2, y_cam), (1105.0, -330.0, y_tgt), lens_mm=18.5)
        full_out = os.path.join(QA_DIR, "01b_uf1_full_scirocco_pov.png")
        scene.render.filepath = full_out
        bpy.ops.render.render(write_still=True)
        print("Rendered", full_out)
        make_side_by_side(REF_STEP103, full_out, os.path.join(QA_DIR, "01_uf1_side_by_side_scirocco.png"))

    elif shot_id == 2:
        # Close-up inspecting Red VW Scirocco II, angled royal-blue portal ribs, circular portholes,
        # clinker brick wall, wrought-iron scrollwork, 4 lantern posts, SCIROCCO banner, sidewalk pavers, granite curb & gully!
        setup_eevee(scene, res_x=2560, res_y=1440, exposure=-0.85, samples=32)
        setup_sunlit_day(scene, sun_elev_deg=28.0, sun_azim_deg=226.0)
        y_cam = ts.surface_y(1084.2, -331.0, mode="max_ground") + 2.35
        y_tgt = ts.surface_y(1098.5, -327.8, mode="max_ground") + 3.65
        set_camera(scene, (1084.2, -331.0, y_cam), (1098.5, -327.8, y_tgt), lens_mm=26.0)
        out = os.path.join(QA_DIR, "02_uf1_closeup_scirocco_frontage.png")
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("Rendered", out)

    elif shot_id == 3:
        # Oblique aerial hovering SW-W above Big Eastern Roundabout proving every square metre!
        setup_eevee(scene, res_x=2560, res_y=1440, exposure=-0.90, samples=28)
        setup_sunlit_day(scene, sun_elev_deg=34.0, sun_azim_deg=212.0)
        y_g = ts.surface_y(1071.9, -341.35, mode="max_ground")
        set_camera(scene, (1012.0, -288.0, y_g + 46.0), (1092.0, -352.0, y_g + 2.0), lens_mm=26.0)
        out = os.path.join(QA_DIR, "03_uf1_aerial_roundabout_square_meter.png")
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("Rendered", out)

    elif shot_id == 4:
        # Dusk/night render proving warm glass-only THA7WindowAtlasDE glow (portholes, dining bays, hotel, shops, 10F tower!)
        setup_eevee(scene, res_x=2560, res_y=1440, exposure=-0.35, samples=32)
        setup_dusk_night_glass_glow(scene)
        y_cam = ts.surface_y(1062.0, -332.0, mode="max_ground") + 2.8
        y_tgt = ts.surface_y(1102.0, -336.0, mode="max_ground") + 6.5
        set_camera(scene, (1062.0, -332.0, y_cam), (1102.0, -336.0, y_tgt), lens_mm=21.0)
        out = os.path.join(QA_DIR, "04_uf1_dusk_night_pbr.png")
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print("Rendered", out)

    gc.collect()


def main():
    only = [1, 2, 3, 4]
    for a in sys.argv:
        if a.startswith("--only="):
            only = [int(x) for x in a.split("=", 1)[1].split(",") if x.strip()]
    for sid in only:
        render_shot(sid)


if __name__ == "__main__":
    main()
